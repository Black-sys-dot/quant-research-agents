"""Situations 3, 4, 6 and 8: LLM failure, repeats, budget, interruption."""
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path

from demo_03_new_agent import idea
from research_agent.llm import LLMError
from research_agent.store import Store
from tests.helpers import FAST, MOMENTUM, AgentTest

HOLD = idea("Always hold", "return np.ones(len(df))")
MONDAY = idea("Mondays", "return (df['date'].dt.dayofweek == 0) * 1.0")
PROJECT = Path(__file__).parent.parent


class FailedLLM(AgentTest):
    def test_recovers_after_failures(self):
        report = self.agent([LLMError("down"), "not json", MOMENTUM]).research()
        self.assertEqual(self.verdicts(report), ["SUPPORTED"])

    def test_stops_safely_if_it_never_recovers(self):
        report = self.agent([]).research()
        self.assertEqual(report["findings"], [])
        self.assertIn("gave nothing new", report["stopped_because"])
        self.assertEqual(report["spent"]["llm_calls"], 9)   # 3 turns x 3 attempts

    def test_unreadable_character_is_refused(self):
        broken = {**MOMENTUM, "code": "def signal(df):\n    x = '\ud800'\n    return df['close']"}
        self.assertEqual(self.verdicts(self.agent([broken, MOMENTUM]).research()), ["SUPPORTED"])

    def test_wrong_shape_is_refused(self):
        half = {"title": "No code"}
        report = self.agent([half, {**MOMENTUM, "extra": "x"}, {**MOMENTUM, "code": 5}]).research()
        self.assertEqual(report["findings"], [])


class CrashedCode(AgentTest):
    BROKEN = {**MOMENTUM, "code": "def signal(df):\n    return df['no such column']\n"}

    def test_llm_sees_the_error_and_can_fix_its_code(self):
        agent = self.agent([self.BROKEN, MOMENTUM])
        self.assertEqual(self.verdicts(agent.research()), ["NOT TESTED", "SUPPORTED"])
        self.assertIn("no such column", agent.llm.contexts[1])
        self.assertIn("send the same idea again", agent.llm.contexts[1])

    def test_only_one_extra_try(self):
        still_broken = {**self.BROKEN, "code": "def signal(df):\n    return df['also missing']\n"}
        agent = self.agent([self.BROKEN, still_broken, HOLD])
        agent.research()
        self.assertIn("Move on to a different idea", agent.llm.contexts[2])


class RepeatedIdea(AgentTest):
    def test_same_code_is_not_run_twice(self):
        spaced = {**MOMENTUM, "title": "New name", "code": MOMENTUM["code"] + "\n# a comment\n"}
        agent = self.agent([MOMENTUM, spaced])
        report = agent.research()
        self.assertEqual(len(report["findings"]), 1)
        self.assertIn("repeat skipped", [e["kind"] for e in agent.store.events(agent.run_id)])

    def test_same_signals_from_different_code_are_spotted(self):
        reworded = idea("Reworded", "r = df['close'] / df['close'].shift(1) - 1\n    return np.sign(r)")
        self.assertEqual(self.verdicts(self.agent([MOMENTUM, reworded]).research()), ["SUPPORTED", "REPEAT"])

    def test_remembered_in_a_later_run(self):
        self.agent([MOMENTUM]).research()
        self.assertEqual(self.agent([MOMENTUM]).research()["findings"], [])

    def test_llm_is_told_what_was_tried_but_not_everything(self):
        agent = self.agent([MOMENTUM, HOLD])
        agent.research()
        last = agent.llm.contexts[-1]
        self.assertIn("Rises follow rises", last)
        self.assertNotIn("def signal", last)       # no old code
        self.assertLess(len(last), 3000)           # and no raw price rows


class Budget(AgentTest):
    def check(self, config, reason, tested):
        report = self.agent([MOMENTUM, HOLD, MONDAY], config).research()
        self.assertEqual(report["stopped_because"], reason)
        self.assertEqual(len(report["findings"]), tested)

    def test_llm_calls(self):
        self.check(replace(FAST, max_llm_calls=2), "LLM call budget used up", 2)

    def test_experiments(self):
        self.check(replace(FAST, max_experiments=1), "experiment budget used up", 1)

    def test_tokens(self):
        self.check(replace(FAST, max_tokens=10), "token budget used up", 1)

    def test_time(self):
        self.check(replace(FAST, max_seconds=0), "time budget used up", 0)


CRASH = """
import os, sys
from research_agent import agent as module
from tests.helpers import FAST, MOMENTUM, ScriptedLLM
from tests.test_agent_loop import HOLD
real, runs = module.run_signal, []
def die_on_second_idea(code, *rest):
    if code == HOLD["code"]:
        os._exit(9)              # like pulling the power cable
    return real(code, *rest)
module.run_signal = die_on_second_idea
module.ResearchAgent(ScriptedLLM([MOMENTUM, HOLD]), sys.argv[1], sys.argv[2], FAST).research()
"""


class Interruption(AgentTest):
    def test_work_survives_a_crash(self):
        memory = self.folder / "memory.db"
        crashed = subprocess.run([sys.executable, "-c", CRASH, self.prices, memory], cwd=PROJECT)
        self.assertEqual(crashed.returncode, 9)

        agent = self.agent([])                     # the LLM has nothing more to offer
        self.assertEqual(agent.llm_calls, 2)       # spending before the crash still counts
        report = agent.research()
        self.assertEqual(self.verdicts(report), ["SUPPORTED", "REJECTED"])
        kinds = [e["kind"] for e in agent.store.events(agent.run_id)]
        self.assertIn("resumed", kinds)
        self.assertIn("recovered", kinds)

    def test_finished_run_is_not_reopened(self):
        self.agent([MOMENTUM]).research()
        store = Store(self.folder / "memory.db")
        self.addCleanup(store.close)
        self.assertEqual(store.db.execute("SELECT COUNT(*) FROM runs WHERE status='running'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
