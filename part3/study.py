"""The researcher's workspace: every action it can take, with the rules that code enforces.

server.py offers these actions through MCP. Nothing here asks an AI anything.
A Refused error is an answer for the researcher in words, so it can do something else.
"""
import hashlib
import json
import re

import pandas as pd

import find_data
from box import BoxError
from checker import INCONCLUSIVE, REJECTED, SUPPORTED, attack, strictest
from config import Config
from describe import describe
from experiment import ExperimentError, run_experiment
from fetch_data import DATA, DownloadError
from memory import Memory
from toolbox import Toolbox, ToolRefused, fingerprint


class Refused(Exception):
    pass


def numbers_never_measured(texts, measured):
    """Every number with a decimal point must be a measured one, rounded, or as a percentage. "3.5x" is a comparison and is left out."""
    known = [abs(float(n)) for n in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", json.dumps(measured))]
    wrong = []
    for number, unit in re.findall(r"(?<![\w.])(\d+\.\d+)\s*([x×%]?)", " ".join(texts)):
        rounding = 10.0 ** -len(number.split(".")[1])
        if unit not in ("x", "×") and not any(abs(k * scale - float(number)) <= rounding for k in known for scale in (1, 100)):
            wrong.append(number + unit)
    return wrong


class Study:
    def __init__(self, goal, memory_file, config=Config()):
        self.config, self.memory = config, Memory(memory_file)
        self.id = self.memory.start_study(goal, config.__dict__)
        self.markets, self.prices, self.ideas = {}, {}, {}
        self.measured, self.understood = {}, set()
        self.toolbox = Toolbox(self.prices)
        for note in self.memory.notes(kind="tool"):   # tools that passed the exam in earlier studies
            self.toolbox.tools[note["title"]] = note["record"]
        self.new_tools = []

    # ---- 1. data ----
    def search_sources(self, words: str) -> list:
        """Search Kaggle datasets and Binance coins. words: a few words, or a coin symbol such as ETH."""
        return self._data(find_data.search_sources, words)

    def open_source(self, source: str, file: str = None) -> dict:
        """Read a source's description, licence and files. With file, also its columns, labels and first rows.
        source: as given by search_sources, like kaggle:owner/dataset or binance:BTCUSDT."""
        return self._data(find_data.open_source, source, file)

    def load_prices(self, name: str, source: str, why: str, instrument: str, file: str = None, columns: dict[str, str] = None,
                    pick: dict[str, str] = None, day_first: bool = False) -> dict:
        """Download daily prices, check them and keep them as a market.
        name: a short new name like gold. instrument: what it is exactly, e.g. "gold futures, US dollars" (do not call an index a future).
        why: why this source and not another. file: which file (Kaggle only).
        columns: only if the file uses other headings, {our name: its heading} for date, open, high, low, close, volume.
        pick: for files with several markets, {column: value}, e.g. {"symbol": "GC=F"}. day_first: dates like 31/12/2020."""
        found = self._data(find_data.load_prices, name, source, file, columns, pick, day_first)
        path = DATA / "clean" / f"{name}.csv"
        entry = {"instrument": instrument, "provider": source.split(":")[0], "source": find_data.loaded()[name]["source"],
                 "checks": found, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        self.add_market(name, pd.read_csv(path, parse_dates=["date"]), entry, why)
        return found

    def add_market(self, name, table, entry, why):
        self.markets[name], self.prices[name] = entry, table
        self.toolbox.forget(name)
        self.memory.note(self.id, "data", name, f"{entry['instrument']}: {why}", entry)

    def reject_source(self, source: str, why: str) -> str:
        """Write down that you decided not to use a source, and the reason."""
        self.memory.note(self.id, "rejected source", source, why)
        return "noted"

    def compare_prices(self, first: str, second: str) -> dict:
        """Compare two loaded markets that should show the same thing, for example from two providers."""
        self._market(first), self._market(second)   # refuses a market that is not loaded in this study
        answer = self._data(find_data.compare_prices, first, second)
        self.memory.note(self.id, "comparison", f"{first} and {second}", json.dumps(answer), answer)
        return answer

    def _data(self, action, *arguments):
        try:
            return action(*arguments)
        except (find_data.DataProblem, DownloadError) as error:
            raise Refused(str(error)) from error

    # ---- 2. understanding ----
    def describe_market(self, market: str) -> dict:
        """Measure a loaded market: moves, extreme days, what follows what, volume, weekdays, change over time."""
        self.measured[market] = describe(self._market(market))
        return self.measured[market]

    def write_understanding(self, market: str, observed: list[str], assumed: list[str]) -> str:
        """After describe_market. observed: facts with their numbers. assumed: what you think they mean, which is not proven."""
        self._market(market)
        if market not in self.measured:
            raise Refused("use describe_market first")
        if invented := numbers_never_measured(observed, self.measured):
            raise Refused(f"these numbers were never measured: {', '.join(invented)}. Copy them from 'measured' in the state of the study")
        if not observed or not assumed:
            raise Refused("give at least one observed fact and one assumed meaning")
        self.understood.add(market)
        self.memory.note(self.id, "understanding", market, "observed: " + "; ".join(observed) + " | assumed: " + "; ".join(assumed),
                         {"observed": observed, "assumed": assumed, "measured": self.measured[market]})
        return "noted"

    def _market(self, name):
        if name not in self.prices:
            raise Refused(f"no market called {name}; loaded: {list(self.prices)}")
        return self.prices[name]

    # ---- 3. tools ----
    def create_tool(self, name: str, about: str, code: str, missing: str, second_program: str = "") -> str:
        """Write a new tool when the ones you have cannot measure what your idea needs.
        missing: what cannot be measured yet. about: exactly what the tool calculates, so somebody else could write it from this text
        alone: columns, window lengths, whether today is included, how blanks are handled.
        code: Python with def tool(df). df has date, open, high, low, close, volume, oldest first. Return one number per row,
        using only that row and earlier rows. np, pd and math are ready to use. No files, no internet.
        The exam: it must not peek at later days, must not copy another tool, and must match its description."""
        if not self.prices:
            raise Refused("load a market first; the exam needs prices")
        try:
            self.toolbox.examine(name, about, code, lambda _: second_program)
        except ToolRefused as error:
            self.memory.note(self.id, "problem", f"tool {name}", f"refused: {error}", {"about": about, "code": code})
            raise Refused(f"the tool did not pass: {error}") from error
        self.new_tools.append(name)
        self.memory.note(self.id, "tool", name, about, self.toolbox.tools[name] | {"missing": missing})
        return f"{name} passed the exam and can be used as a clue"

    # ---- 4. ideas and experiments ----
    def propose_idea(self, title: str, market: str, objective: str, reasoning: str, evidence: str, method_reason: str,
                     clues: list[str], target: str, model: str, reject_below: float, value: int, value_reason: str) -> str:
        """Write down one testable idea before any test.
        objective: what we want to learn. reasoning: the mathematical reason it could be true. evidence: what we need to see.
        clues: names of tools, known at the end of today. target: next_move (tomorrow's price change) or next_size (how big it is).
        model: linear_regression (steady effects) or decision_tree (effects from some level on, or two clues together).
        method_reason: why that model fits. reject_below: the idea is wrong if it beats the simple guess by less than this,
        e.g. 0.01 for 1%. value: 1 to 10, how much we would learn for the effort."""
        table = self._market(market)
        if market not in self.understood:
            raise Refused(f"first use describe_market and write_understanding for {market}")
        if unknown := [c for c in clues if c not in self.toolbox.tools]:
            raise Refused(f"no tool called {unknown}; you have {list(self.toolbox.tools)}")
        if not self.config.smallest_rule <= reject_below < 1:
            raise Refused(f"reject_below must be at least {self.config.smallest_rule}")
        if not 1 <= value <= 10:
            raise Refused("value goes from 1 to 10")
        idea = {"title": title, "market": market, "objective": objective, "reasoning": reasoning, "evidence": evidence,
                "method_reason": method_reason, "clues": sorted(set(clues)), "target": target, "model": model,
                "reject_below": reject_below, "value": value, "value_reason": value_reason}
        same = self._fingerprint(idea)
        for old in list(self.ideas.values()) + [n["record"] for n in self.memory.notes(kind="verdict")]:
            if old["fingerprint"] == same:
                raise Refused(f"this exact test already exists: '{old['title']}' ({old.get('verdict', 'waiting')})")
        try:   # a trial fit, so an impossible request is refused now
            run_experiment(table, {c: self.toolbox.values(c, market) for c in idea["clues"]}, target, model)
        except (ExperimentError, BoxError) as error:   # for example a tool that needs volume where there is none
            raise Refused(str(error)) from error
        number = f"idea{len(self.ideas) + 1}"
        self.ideas[number] = idea | {"fingerprint": same}
        self.memory.note(self.id, "idea", title, f"{objective} {reasoning}", self.ideas[number])
        return f"written down as {number}"

    def change_value(self, idea: str, value: int, why: str) -> str:
        """Change how valuable a waiting idea is, after learning something new."""
        if idea not in self.ideas or "verdict" in self.ideas[idea] or not 1 <= value <= 10:
            raise Refused("choose a waiting idea and a value from 1 to 10")
        self.ideas[idea] |= {"value": value, "value_reason": why}
        return "changed"

    def run_next_experiment(self) -> dict:
        """Test the waiting idea with the highest value. The checker then attacks the result."""
        waiting = {number: idea for number, idea in self.ideas.items() if "verdict" not in idea}
        if not waiting:
            raise Refused("no idea is waiting; use propose_idea")
        if len(self.ideas) - len(waiting) >= self.config.experiments:
            raise Refused("the experiment budget is used up")
        number = max(waiting, key=lambda n: waiting[n]["value"])
        idea = self.ideas[number]
        # Every idea ever tried on this data counts, also those from earlier studies.
        tried = 1 + sum(n["record"]["data"] == self._data_id(idea["market"]) for n in self.memory.notes(kind="verdict"))
        others = {m: self.prices[m] for m in self.prices}
        result, checks = attack(idea, others, self.toolbox.values, self.config.luck_limit, max(self.config.experiments, tried))
        verdict = strictest([c["verdict"] for c in checks])
        idea |= {"result": result, "checks": checks, "ideas_counted": max(self.config.experiments, tried),
                 "data": self._data_id(idea["market"]), "data_sha256": self.markets[idea["market"]]["sha256"],
                 "tool_code": {c: self.toolbox.tools[c]["code"] for c in idea["clues"]}, "rules_say": verdict, "verdict": "waiting for the checker"}
        return {"idea": number, "title": idea["title"], "result": result, "checks": checks, "rules_say": verdict}

    def record_opinion(self, idea: str, opinion: dict) -> dict:
        """The checker AI's opinion. It can only make the verdict stricter. Only now may the final days be opened."""
        chosen = self.ideas.get(idea)
        if not chosen or chosen["verdict"] != "waiting for the checker":
            raise Refused("this idea is not waiting for the checker")
        said = {"agree": SUPPORTED, "inconclusive": INCONCLUSIVE, "reject": REJECTED}[opinion["verdict"]]
        verdict, reason = strictest([chosen["rules_say"], said]), ""
        if verdict != SUPPORTED:
            failed = [f"{c['check']}: {c['says']}" for c in chosen["checks"] if c["verdict"] == verdict]
            reason = "; ".join(failed) or f"the checker AI: {opinion['strongest_doubt']}"
        else:
            opened = 1 + sum("final" in n["record"]["result"]["results"] for n in self.memory.notes(kind="verdict")
                             if n["record"]["data"] == chosen["data"])
            market, limit = chosen["market"], self.config.luck_limit / opened
            clues = {c: self.toolbox.values(c, market) for c in chosen["clues"]}
            chosen["result"] = run_experiment(self.prices[market], clues, chosen["target"], chosen["model"], open_final=True)
            final = chosen["result"]["results"]["final"]
            reason = (f"final test, opened for the first time for this idea: {final['better_by']:+.2%} better, "
                      f"luck chance {final['luck_chance']:.2%}, limit {limit:.2%}")
            if final["better_by"] <= 0:
                verdict = REJECTED
            elif final["luck_chance"] > limit or final["better_by"] < chosen["reject_below"]:
                verdict = INCONCLUSIVE
        chosen |= {"opinion": opinion, "verdict": verdict, "reason": reason}
        self.memory.note(self.id, "verdict", chosen["title"], f"{verdict} in {chosen['market']}: {chosen['objective']} "
                         f"clues {', '.join(chosen['clues'])}, {chosen['target']}, {chosen['model']}. {reason}", chosen)
        return {"verdict": verdict, "reason": reason, "advice": opinion["advice"]}

    def _data_id(self, market):
        source = self.markets[market]["source"]
        return json.dumps({k: source.get(k) for k in ("provider", "dataset", "file", "pick", "symbol")}, sort_keys=True)

    def _fingerprint(self, idea):
        parts = [self._data_id(idea["market"]), idea["target"], idea["model"],
                 sorted(fingerprint(self.toolbox.tools[c]["code"]) for c in idea["clues"])]
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

    # ---- 5. memory and overview ----
    def recall(self, words: str) -> list:
        """Search the notebook of all earlier work: verdicts, tools and problems."""
        return [f"{n['kind']} | {n['title']}: {n['text'][:400]}" for n in self.memory.recall(words)]

    def status(self) -> dict:
        """A short overview for the briefing, instead of the whole history."""
        c, done = self.config, [i for i in self.ideas.values() if "verdict" in i]
        missing = [text for enough, text in (
            (len({m["instrument"] for m in self.markets.values()}) >= c.markets_needed, f"{c.markets_needed} different instruments"),
            (len({m["provider"] for m in self.markets.values()}) >= c.providers_needed, f"{c.providers_needed} providers"),
            (len(self.memory.notes(self.id, "rejected source")) >= c.rejected_sources_needed, "a source you decided against, with the reason (reject_source)"),
            (len(self.new_tools) >= c.new_tools_needed, f"{c.new_tools_needed} new tool that passed the exam"),
            (len(done) >= c.ideas_needed, f"{c.ideas_needed} tested ideas")) if not enough]
        return {
            "markets": {n: f"{m['instrument']}, {m['provider']}, {m['checks'].get('first')} to {m['checks'].get('last')}, "
                           f"{'understood' if n in self.understood else 'not described yet'}" for n, m in self.markets.items()},
            "measured": {n: m for n, m in self.measured.items()},
            "compared": [f"{n['title']}: {n['text']}" for n in self.memory.notes(self.id, "comparison")],
            "tools": {n: t["about"][:300] for n, t in self.toolbox.tools.items()},
            "ideas": {n: f"{i['title']} | {i['market']}, {', '.join(i['clues'])} -> {i['target']}, {i['model']} | "
                         + (f"{i['verdict']}: {i.get('reason', '')[:250]}" if "verdict" in i else f"waiting, value {i['value']}")
                      for n, i in self.ideas.items()},
            "still_needed_before_you_may_finish": missing, "experiments_left": c.experiments - len(done),
        }

    def close(self, spent: dict, stopped: str) -> str:
        """Write down what was spent and why the study ended."""
        self.memory.end_study(self.id, spent, stopped)
        return f"study {self.id}"
