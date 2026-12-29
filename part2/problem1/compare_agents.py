"""The original agent and ours: same real AI, same made-up prices, ten tries each.

Usage: compare_agents.py [rounds]   needs an OpenRouter key in .env

The original runs unchanged, in a locked box, in two ways:
  as given   the AI sees only the original prompt
  helped     we also tell the AI which format the code must have, so the scoring gets a fair chance
"""
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

from demo_03_new_agent import made_up_prices
from research_agent.agent import ResearchAgent
from research_agent.config import Config
from research_agent.llm import LLMError, OpenRouterLLM
from research_agent.sandbox import _box_command, _set_limits

HERE = Path(__file__).parent
MARKETS = {"noise": 0.0, "pattern": 0.3}
TRIES = 10
HELP = """Return only Python code, with no Markdown and no explanation. A pandas DataFrame called df already
exists, with columns date and close, oldest first. Store one number per row, from -1 to 1, as a pandas
Series in a variable called signal."""


def run_original(prices, helped, llm=None, seconds=600):
    llm = llm or OpenRouterLLM.from_env_file(system=HELP if helped else "", schema=None)
    files = [(HERE / "original_agent.py", "/agent/original_agent.py"), (prices, "/agent/prices.csv")]
    box = subprocess.Popen(_box_command(HERE / "original_agent_worker.py", files), text=True, stdin=subprocess.PIPE,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           preexec_fn=lambda: _set_limits(replace(Config(), sandbox_seconds=120)))
    alarm = threading.Timer(seconds, box.kill)
    alarm.start()
    tries, result = 0, {"outcome": "KILLED", "error": "too slow or too much memory"}
    try:
        with box:
            try:
                for line in box.stdout:
                    message = json.loads(line)
                    if "prompt" not in message:
                        result = message
                        break
                    answer = {}
                    if tries < TRIES:
                        tries += 1
                        answer = {"code": ask(llm, message["prompt"])}
                        if helped:
                            answer["code"] = re.sub(r"^\s*```\w*\n|\n```\s*$", "", answer["code"])
                    box.stdin.write(json.dumps(answer) + "\n")
                    box.stdin.flush()
            finally:
                alarm.cancel()
                box.kill()
    except BrokenPipeError:   # the alarm stopped the box while the AI was answering
        pass
    except LLMError as error:   # the AI's fault, not the agent's
        result = {"outcome": "NO AI ANSWER", "error": str(error)[:200]}
    return result | {"tries": tries}


def ask(llm, prompt):
    for attempt in range(3):   # a busy AI service is not the original agent's fault
        try:
            return llm.ask(prompt)[0]
        except LLMError:
            if attempt == 2:
                raise
            time.sleep(3)


def run_ours(prices, folder):
    agent = ResearchAgent(OpenRouterLLM.from_env_file(), prices, folder / "memory.db")
    report = agent.research()
    agent.store.close()
    return report


def run(job):
    agent, market, round_ = job
    with tempfile.TemporaryDirectory() as folder:
        prices = Path(folder) / "prices.csv"
        made_up_prices(prices, pattern=MARKETS[market], seed=100 + round_)   # same prices for every agent
        if agent == "ours":
            return run_ours(prices, Path(folder))
        return run_original(prices, helped=agent == "original, helped")


def in_words(agent, result):
    if agent == "ours":
        return dict(Counter(finding["verdict"] for finding in result["findings"]))
    if result["outcome"] == "VERIFIED":
        return (f"VERIFIED on try {result['tries']}, score {result['score']:.2f}; "
                f"traded the next day it scores {result['next_day_score']:.2f}")
    return f"{result['outcome']} on try {result['tries']}: {result.get('error', result.get('best_score'))}"


if __name__ == "__main__":
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    jobs = [(agent, market, round_) for market in MARKETS
            for agent in ("original, as given", "original, helped", "ours") for round_ in range(1, rounds + 1)]
    with ThreadPoolExecutor(len(jobs)) as pool:
        running, saved = {pool.submit(run, job): job for job in jobs}, []
        for done in as_completed(running):   # save each one at once, so a later failure cannot lose it
            agent, market, round_ = running[done]
            try:
                result = done.result()
            except Exception as error:
                print(f"{market:<8} {agent:<19} round {round_}: NOT FINISHED, {type(error).__name__}: {error}", flush=True)
                continue
            print(f"{market:<8} {agent:<19} round {round_}: {in_words(agent, result)}", flush=True)
            saved.append({"agent": agent, "market": market, "round": round_, "result": result})
            (HERE / "logs" / "compare_agents.json").write_text(json.dumps(saved, indent=2))
