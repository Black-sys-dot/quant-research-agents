"""Runs whole studies with prepared AI answers, on made-up prices, through MCP. No AI, no internet, no cost."""
import asyncio
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from mcp import Client

import evaluate
import fetch_data
from agent import Researcher
from config import Config
from llm import LLMError
from replay import replay
from report import as_text, records, write_report
from server import FOR_THE_RESEARCHER, build
from study import Refused, Study

EASY = replace(Config(), markets_needed=1, providers_needed=1, rejected_sources_needed=0, ideas_needed=1, new_tools_needed=0)
AGREE = {"strongest_doubt": "none", "other_explanation": "none", "verdict": "agree", "advice": "stop"}
RANGE = "def tool(df):\n    return df['high'].rolling(10).max() / df['low'].rolling(10).min() - 1"
IDEA = {"title": "Moves continue", "market": "m", "objective": "Does a move continue?", "reasoning": "r", "evidence": "e", "method_reason": "steady",
        "clues": ["last_move"], "target": "next_move", "model": "linear_regression", "reject_below": 0.01, "value": 5, "value_reason": "v"}
LOOK = [("describe_market", {"market": "m"}), ("write_understanding", {"market": "m", "observed": ["a"], "assumed": ["b"]})]


class PreparedAI:
    """Gives the prepared steps in order. Schema questions (the checker, the second programmer) get their own answers."""
    def __init__(self, steps, opinion=AGREE, program=RANGE):
        self.steps, self.opinion, self.program, self.seen = list(steps), opinion, program, []

    def chat(self, messages, tools=None, schema=None):
        self.seen.append(messages)
        usage = {"tokens": 100, "cost": 0.001}
        if schema:
            answer = {"code": self.program} if "code" in schema["properties"] else self.opinion
            if isinstance(answer, Exception):
                raise answer
            return {"content": json.dumps(answer)}, usage
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]
        if isinstance(step, Exception):
            raise step
        if isinstance(step, str):
            return {"content": step}, usage
        return {"content": "because", "tool_calls": [{"id": "1", "type": "function", "function": {"name": step[0], "arguments": json.dumps(step[1])}}]}, usage


def new_study(kind="momentum", config=EASY, memory=":memory:"):
    study = Study("goal", memory, config)
    table = evaluate.made_up(kind, 1)
    entry = {"instrument": "made-up index", "provider": "made up", "source": {"provider": "made up", "symbol": kind},
             "checks": {"rows": len(table), "first": "2010-01-01", "last": "2018-03-18", "holes": 0}, "sha256": "x"}
    study.add_market("m", table, entry, "test")
    return study


def run(steps, study=None, config=EASY, **answers):
    study, ai, events = study or new_study(config=config), PreparedAI(steps, **answers), []

    async def go():
        async with Client(build(study)) as client:
            return await Researcher("goal", ai, client, config, events.append).research()
    return asyncio.run(go()), study, ai, events


class Agent(unittest.TestCase):
    def test_a_whole_study(self):
        stopped, study, _, _ = run([*LOOK, ("propose_idea", IDEA), ("run_next_experiment", {}), ("finish", {"why": "done"})])
        self.assertIn("done", stopped)
        verdict = study.memory.notes(kind="verdict")[0]["record"]
        self.assertEqual(verdict["verdict"], "supported", verdict["reason"])
        self.assertIn("final", verdict["result"]["results"])

    def test_nothing_is_supported_where_nothing_is(self):
        _, study, _, _ = run([*LOOK, ("propose_idea", IDEA), ("run_next_experiment", {}), ("finish", {"why": "done"})], new_study("nothing"))
        verdict = study.memory.notes(kind="verdict")[0]["record"]
        self.assertEqual(verdict["verdict"], "rejected")
        self.assertNotIn("final", verdict["result"]["results"])   # the last days stay locked

    def test_checker_ai_can_only_be_stricter(self):
        steps = [*LOOK, ("propose_idea", IDEA), ("run_next_experiment", {}), ("finish", {"why": "done"})]
        for kind, opinion, expected in (("momentum", AGREE | {"verdict": "reject"}, "rejected"), ("nothing", AGREE, "rejected"),
                                        ("momentum", LLMError("down"), "inconclusive"), ("momentum", {"verdict": "agree"}, "inconclusive")):
            _, study, _, _ = run(steps, new_study(kind), opinion=opinion)
            self.assertEqual(study.memory.notes(kind="verdict")[0]["record"]["verdict"], expected)

    def test_every_limit_stops_the_study(self):
        for limit in ({"ai_calls": 3}, {"tokens": 250}, {"tool_calls": 3}, {"seconds": 0}, {"cost_dollars": 0.002}):
            stopped, study, _, _ = run([LOOK[0]], config=replace(EASY, **limit))
            self.assertIn("used up", stopped)
            self.assertEqual(study.memory.db.execute("SELECT stopped FROM studies").fetchone()[0], stopped)

    def test_no_action_or_no_ai_stops_the_study(self):
        self.assertIn("without an action", run(["I am thinking"])[0])
        self.assertIn("could not be used", run([LLMError("OpenRouter said 402")])[0])

    def test_finish_needs_the_work_first(self):
        stopped, _, ai, _ = run([("finish", {"why": "lazy"})], config=replace(EASY, tool_calls=3, rejected_sources_needed=1))
        self.assertIn("used up", stopped)
        told = ai.seen[-1][-1]["content"]
        self.assertIn("1 tested ideas", told)
        self.assertIn("a source you decided against", told)

    def test_wrong_calls_are_answered_in_words(self):
        steps = [("no_such_tool", {}), ("status", {}), ("describe_market", {"market": "moon"}), ("load_prices", {}), ("propose_idea", IDEA), "end"]
        _, _, ai, _ = run(steps)
        told = "\n".join(m["content"] for m in ai.seen[5] if m["role"] == "tool")
        for words in ("no tool called no_such_tool", "no tool called status", "no market called moon", "Field required", "first use describe_market"):
            self.assertIn(words, told)

    def test_new_tool_needs_a_matching_second_program(self):
        make = ("create_tool", {"name": "ten_day_range", "about": "a", "code": RANGE, "missing": "ranges"})
        _, study, _, events = run([make, "end"])
        self.assertEqual(study.new_tools, ["ten_day_range"])
        _, study, _, events = run([make, "end"], program="def tool(df):\n    return df['close'].pct_change()")
        self.assertEqual(study.new_tools, [])
        self.assertTrue(any("gives other numbers" in e.get("answer", "") for e in events))

    def test_ai_never_sees_the_second_program_or_old_steps(self):
        _, _, ai, _ = run([LOOK[0]], config=replace(EASY, ai_calls=20, remembered_steps=3))
        self.assertEqual(len(ai.seen[-1]), 2 + 3 * 2)

        async def tools():
            async with Client(build(new_study())) as client:
                return [Researcher._for_the_ai(t) for t in (await client.list_tools()).tools if t.name in FOR_THE_RESEARCHER]
        self.assertNotIn("second_program", json.dumps(asyncio.run(tools())))


class Rules(unittest.TestCase):
    def ready(self, **kwargs):
        study = new_study(**kwargs)
        study.describe_market("m")
        study.write_understanding("m", ["a"], ["b"])
        return study

    def test_observed_numbers_must_be_measured_ones(self):
        study = new_study()
        with self.assertRaisesRegex(Refused, "describe_market first"):
            study.write_understanding("m", ["a"], ["b"])
        spread = study.describe_market("m")["spread_of_moves"]
        study.write_understanding("m", [f"spread {100 * spread:.2f}%, 4.5x something, from 2010-01-01"], ["b"])
        with self.assertRaisesRegex(Refused, "7.77%"):
            study.write_understanding("m", ["the spread is 7.77%"], ["b"])

    def test_only_loaded_markets_can_be_compared(self):
        with self.assertRaisesRegex(Refused, "no market called other"):
            new_study().compare_prices("m", "other")

    def test_bad_ideas_are_refused(self):
        study = self.ready()
        for change in ({"clues": ["nope"]}, {"reject_below": 0.0}, {"value": 11}, {"target": "next_year"}, {"clues": []}):
            with self.subTest(change), self.assertRaises(Refused):
                study.propose_idea(**IDEA | change)
        study.propose_idea(**IDEA)
        with self.assertRaises(Refused):
            study.propose_idea(**IDEA | {"title": "New name, same test"})

    def test_tool_that_fails_on_a_market_is_explained(self):
        study = self.ready()
        study.toolbox.tools["broken"] = {"about": "", "code": "def tool(df):\n    return df['nothing']"}
        with self.assertRaisesRegex(Refused, "the code failed"):
            study.propose_idea(**IDEA | {"clues": ["broken"]})

    def test_most_valuable_idea_goes_first(self):
        study = self.ready()
        study.propose_idea(**IDEA)
        study.propose_idea(**IDEA | {"title": "Better", "target": "next_size", "value": 9})
        self.assertEqual(study.run_next_experiment()["title"], "Better")

    def test_memory_and_tools_last_between_studies(self):
        with tempfile.TemporaryDirectory() as folder:
            first = self.ready(memory=f"{folder}/m.sqlite")
            first.create_tool("ten_day_range", "range of ten days", RANGE, "ranges", RANGE)
            first.propose_idea(**IDEA)
            first.record_opinion(first.run_next_experiment()["idea"], AGREE)
            second = self.ready(memory=f"{folder}/m.sqlite")
            self.assertIn("ten_day_range", second.toolbox.tools)
            self.assertIn("Moves continue", " ".join(second.recall("does a move continue")))
            with self.assertRaisesRegex(Refused, "already exists"):
                second.propose_idea(**IDEA)


class ReportAndReplay(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, original = Path(folder.name), fetch_data.DATA
        self.addCleanup(setattr, fetch_data, "DATA", original)
        fetch_data.DATA = self.folder
        (self.folder / "clean").mkdir()

    def finished(self):
        import hashlib
        study = new_study(memory=str(self.folder / "m.sqlite"))
        file = self.folder / "clean" / "m.csv"
        study.prices["m"].to_csv(file, index=False)
        study.memory.db.execute("DELETE FROM notes")
        import pandas as pd
        study.add_market("m", pd.read_csv(file, parse_dates=["date"]), study.markets["m"] | {"sha256": hashlib.sha256(file.read_bytes()).hexdigest()}, "test")
        run([*LOOK, ("propose_idea", IDEA), ("run_next_experiment", {}), ("finish", {"why": "done"})], study)
        return records(self.folder / "m.sqlite")

    def test_replay_gives_the_same_numbers(self):
        self.assertEqual(replay(self.finished()), [])

    def test_replay_notices_a_changed_number(self):
        data = self.finished()
        next(n for n in data["notes"] if n["kind"] == "verdict")["record"]["result"]["results"]["validation"]["better_by"] += 0.01
        self.assertEqual(len(replay(data)), 1)

    def test_report_has_every_part(self):
        self.finished()
        text = write_report(self.folder / "m.sqlite", self.folder / "out").read_text()
        for part in ("**supported**", "made-up index", "Assumed, not proven", "second calculation", "tool calls", "Luck chance"):
            self.assertIn(part, text)

    def test_report_of_an_empty_study(self):
        Study("goal", self.folder / "m.sqlite", EASY)
        self.assertIn("No idea was tested", as_text(records(self.folder / "m.sqlite")))


if __name__ == "__main__":
    unittest.main()
