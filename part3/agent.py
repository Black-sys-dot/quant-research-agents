"""The researcher: an AI that decides every step itself, inside limits it cannot change.

Usage: agent.py "what to investigate"

It talks to its tools through MCP (server.py). Two more AIs work separately from it:
the checker, which attacks results, and the second programmer, which rewrites a new tool
from its description alone. The run and the notebook (memory.sqlite) are written to runs/.
"""
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from mcp import Client, StdioServerParameters

from checker import OPINION_SCHEMA, OPINION_SYSTEM
from config import Config
from llm import LLM, LLMError
from server import FOR_THE_RESEARCHER

HERE = Path(__file__).parent

SYSTEM = """You are a careful quantitative researcher. You look for mathematical relationships in daily prices and find out
honestly whether they are real. You do not trade and give no trading advice. You decide every step yourself, by calling tools.

What good work looks like:
- Data: search, open and compare sources yourself. Load different instruments from different providers. If a second source
  exists for the same thing, compare them. Use reject_source for sources you decide against. Never invent data. If a source
  fails, choose another one.
- Understanding: measure a market before you have ideas about it. Keep facts apart from what you think they mean.
- Ideas: let the measurements lead you. Each idea needs a mathematical reason and a rule that would prove it wrong, written
  before the test. Try different kinds of ideas, and learn from the checker's answers.
- Tools: the clues you start with are few and simple. When an idea needs a measurement you do not have, create the tool.
- Most ideas are wrong. A rejected idea is a good result if the test was fair. Never repeat a test with tiny changes until
  one passes: every idea makes the luck limit stricter for all.
- Stop when more experiments would teach little. Call finish and say why.

In your message, say in one or two sentences why you do the next step. Then call exactly one tool."""

PROGRAMMER = """Write a Python function def tool(df) from the description. df has the columns date, open, high, low, close, volume,
oldest row first. Return one number per row (a pandas Series or numpy array of the same length), using only that row and
earlier rows. np, pd and math are already there; do not import anything else, open files or use the internet.
Follow the description exactly. Return NaN where there is not enough history."""

FINISH = {"type": "function", "function": {
    "name": "finish", "description": "End the study. Refused while something required is still missing.",
    "parameters": {"type": "object", "required": ["why"], "properties": {
        "why": {"type": "string", "description": "why more research would teach little now"}}}}}


class Budget:
    def __init__(self, config):
        self.config, self.started = config, time.monotonic()
        self.used = {"ai_calls": 0, "tokens": 0, "tool_calls": 0, "cost_dollars": 0.0}

    def ai(self, usage):
        self.used["ai_calls"] += 1
        self.used["tokens"] += usage["tokens"]
        self.used["cost_dollars"] += usage["cost"]

    def spent(self):
        return self.used | {"seconds": round(time.monotonic() - self.started), "cost_dollars": round(self.used["cost_dollars"], 4)}

    def left(self):
        spent = self.spent()
        return {name: getattr(self.config, name) - spent[name] for name in ("ai_calls", "tokens", "tool_calls", "seconds", "cost_dollars")}

    def used_up(self):
        return next((f"the limit for {name.replace('_', ' ')} is used up" for name, left in self.left().items() if left <= 0), None)


class Researcher:
    def __init__(self, goal, llm, client, config=Config(), log=lambda event: None):
        self.goal, self.llm, self.client, self.config, self.log = goal, llm, client, config, log
        self.budget, self.steps = Budget(config), []

    async def research(self):
        """Runs until the AI finishes or a limit is reached. Returns why it stopped."""
        offered = [self._for_the_ai(t) for t in (await self.client.list_tools()).tools if t.name in FOR_THE_RESEARCHER] + [FINISH]
        self.earlier = (await self._tool("recall", {"words": self.goal}))[0]
        wasted, stopped = 0, None
        while not stopped:
            if stopped := self.budget.used_up():
                break
            try:
                message = self._ask([{"role": "system", "content": SYSTEM}, {"role": "user", "content": await self._briefing()},
                                     *[m for step in self.steps[-self.config.remembered_steps:] for m in step]], tools=offered)
            except LLMError as error:
                stopped = f"the AI could not be used: {error}"
                break
            calls = message.get("tool_calls") or []
            self.log({"event": "researcher", "says": message.get("content"), "calls": [c["function"] for c in calls]})
            if not calls:
                wasted += 1
                self.steps.append([{"role": "assistant", "content": message["content"]},
                                   {"role": "user", "content": "Call one tool, or finish."}])
                if wasted >= self.config.wasted_turns:
                    stopped = f"{wasted} turns in a row without an action"
                continue
            wasted, step = 0, [{"role": "assistant", "content": message.get("content") or "", "tool_calls": calls}]
            for call in calls:
                answer, finished = await self._do(call["function"])
                step.append({"role": "tool", "tool_call_id": call["id"], "content": answer[:self.config.longest_answer]})
                stopped = stopped or finished
            self.steps.append(step)
        await self._tool("close", {"spent": self.budget.spent(), "stopped": stopped})
        self.log({"event": "stopped", "why": stopped, "spent": self.budget.spent()})
        return stopped

    async def _briefing(self):
        """Everything the AI needs to know now. Older steps are not repeated, only their results are here."""
        status = json.loads((await self._tool("status", {}))[0])
        return (f"GOAL: {self.goal}\n\nSTATE OF THE STUDY:\n{json.dumps(status, indent=1)}\n\nLIMITS LEFT: {json.dumps(self.budget.left())}"
                f"\n\nNOTES FROM EARLIER STUDIES THAT FIT THE GOAL:\n{self.earlier}\n\nYour latest steps follow, if there are any.")

    async def _do(self, call):
        """Carry out one action. Returns (answer, why the study is finished or None)."""
        name = call["name"]
        try:
            arguments = json.loads(call["arguments"] or "{}")
        except ValueError:
            return "the arguments were not valid JSON", None
        self.budget.used["tool_calls"] += 1
        if name == "finish":
            missing = json.loads((await self._tool("status", {}))[0])["still_needed_before_you_may_finish"]
            if missing:
                return f"not yet, still needed: {', '.join(missing)}", None
            return "finished", f"the researcher finished: {arguments.get('why', '')}"
        if name not in FOR_THE_RESEARCHER:
            return f"there is no tool called {name}", None
        if name == "create_tool":
            try:
                arguments["second_program"] = self._second_program(str(arguments.get("about")))
            except LLMError as error:
                return f"the second programmer could not be reached: {error}", None
        answer, failed = await self._tool(name, arguments)
        self.log({"event": "tool", "name": name, "arguments": arguments, "failed": failed, "answer": answer})
        if name == "run_next_experiment" and not failed:
            answer = await self._check(json.loads(answer), answer)
        return answer, None

    def _second_program(self, about):
        code = {"type": "object", "additionalProperties": False, "required": ["code"], "properties": {"code": {"type": "string"}}}
        message = self._ask([{"role": "system", "content": PROGRAMMER}, {"role": "user", "content": about}], schema=code)
        try:
            return json.loads(message["content"])["code"]
        except (ValueError, KeyError, TypeError) as error:
            raise LLMError("unreadable program") from error

    async def _check(self, result, answer):
        """Give the result to the checker AI. Without a usable opinion the result cannot be supported."""
        status = json.loads((await self._tool("status", {}))[0])
        claim = {"claim": status["ideas"][result["idea"]], "clues": {c: status["tools"][c] for c in result["result"]["clues"]},
                 "result": result["result"], "fixed_checks": result["checks"], "fixed_checks_say": result["rules_say"]}
        try:
            message = self._ask([{"role": "system", "content": OPINION_SYSTEM}, {"role": "user", "content": json.dumps(claim)}],
                                schema=OPINION_SCHEMA)
            opinion = json.loads(message["content"])
            if set(opinion) != set(OPINION_SCHEMA["required"]) or opinion["verdict"] not in ("agree", "inconclusive", "reject"):
                raise ValueError("wrong shape")
        except (LLMError, ValueError, TypeError) as error:
            opinion = {"strongest_doubt": f"the checker AI gave no usable opinion ({error})", "other_explanation": "",
                       "verdict": "inconclusive", "advice": ""}
        final, _ = await self._tool("record_opinion", {"idea": result["idea"], "opinion": opinion})
        self.log({"event": "checker", "idea": result["idea"], "opinion": opinion, "final": final})
        return f"VERDICT: {final}\nCHECKER: {json.dumps(opinion)}\nRESULT: {answer}"

    def _ask(self, messages, **options):
        message, usage = self.llm.chat(messages, **options)
        self.budget.ai(usage)
        return message

    async def _tool(self, name, arguments):
        reply = await self.client.call_tool(name, arguments)
        return "\n".join(part.text for part in reply.content), bool(reply.is_error)

    @staticmethod
    def _for_the_ai(tool):
        """The AI must not know about the second program, or it could write it itself."""
        schema = json.loads(json.dumps(tool.input_schema))
        schema["properties"].pop("second_program", None)
        return {"type": "function", "function": {"name": tool.name, "description": tool.description, "parameters": schema}}


async def main(goal):
    llm = LLM.from_settings()   # first, so a missing key stops here with a clear message
    folder = HERE / "runs" / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    folder.mkdir(parents=True)
    log_file = (folder / "log.jsonl").open("a")

    def log(event):
        log_file.write(json.dumps({"at": datetime.now().isoformat(timespec="seconds")} | event) + "\n")
        log_file.flush()
        text = event.get("says") or event.get("why") or event.get("final") or f"{event.get('name')}: {event.get('answer')}"
        print(f"[{event['event']}] {str(text)[:300]}", flush=True)

    server = StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py"), str(HERE / "runs" / "memory.sqlite"), goal])
    async with Client(server, read_timeout_seconds=600) as client:
        await Researcher(goal, llm, client, Config(), log).research()
    from report import write_report
    print("report:", write_report(HERE / "runs" / "memory.sqlite", folder))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Find out what today's prices can tell about tomorrow in different kinds of markets."))
