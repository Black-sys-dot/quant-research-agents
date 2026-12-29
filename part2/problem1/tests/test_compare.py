"""The original agent in the locked box, with prepared AI answers. No key, no cost."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from compare_agents import TRIES, run_original
from demo_03_new_agent import made_up_prices
from research_agent.llm import LLMError

SAME_DAY_TRICK = "signal = (df['close'].pct_change() > 0) * 1.0"


class Prepared:
    def __init__(self, answer):
        self.answer = answer

    def ask(self, prompt):
        return self.answer, 0


class BoxedOriginalTest(unittest.TestCase):
    def run_with(self, answer, helped=False):
        with tempfile.TemporaryDirectory() as folder:
            made_up_prices(Path(folder) / "p.csv", pattern=0.0)
            return run_original(Path(folder) / "p.csv", helped, Prepared(answer), seconds=60)

    def test_verifies_the_same_day_trick_on_random_prices(self):
        result = self.run_with(SAME_DAY_TRICK)
        self.assertEqual((result["outcome"], result["tries"]), ("VERIFIED", 1))
        self.assertLess(result["next_day_score"], 1)

    def test_markdown_crashes_it_unless_helped(self):
        fenced = f"```python\n{SAME_DAY_TRICK}\n```"
        self.assertEqual(self.run_with(fenced)["outcome"], "CRASHED")
        self.assertEqual(self.run_with(fenced, helped=True)["outcome"], "VERIFIED")

    def test_a_cut_off_ai_answer_is_not_blamed_on_the_agent(self):
        class CutOff:
            def ask(self, prompt):
                raise LLMError("LLM stopped early: length")
        with tempfile.TemporaryDirectory() as folder, mock.patch("compare_agents.time.sleep"):
            made_up_prices(Path(folder) / "p.csv", pattern=0.0)
            result = run_original(Path(folder) / "p.csv", False, CutOff(), seconds=60)
        self.assertEqual(result["outcome"], "NO AI ANSWER")

    def test_time_limit_while_the_ai_is_answering(self):
        class Slow(Prepared):
            def ask(self, prompt):
                time.sleep(4)
                return super().ask(prompt)
        with tempfile.TemporaryDirectory() as folder:
            made_up_prices(Path(folder) / "p.csv", pattern=0.0)
            result = run_original(Path(folder) / "p.csv", False, Slow(SAME_DAY_TRICK), seconds=2)
        self.assertEqual(result["outcome"], "KILLED")

    def test_stops_after_the_allowed_tries(self):
        result = self.run_with("signal = df['close'] * 0 + 1 - 2 * (df.index % 2)")
        self.assertEqual((result["outcome"], result["tries"]), ("STOPPED", TRIES))

    def test_ai_code_has_no_network_and_no_key(self):
        for code in ("import socket; socket.create_connection(('1.1.1.1', 53), 3)",
                     f"open({str(Path(__file__).parent.parent / '.env')!r})"):
            self.assertEqual(self.run_with(code)["outcome"], "CRASHED")


if __name__ == "__main__":
    unittest.main()
