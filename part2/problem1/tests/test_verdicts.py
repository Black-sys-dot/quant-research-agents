"""Situations 7 and 10: contradictory evidence, and misleading past performance."""
import unittest

import numpy as np
import pandas as pd

from demo_03_new_agent import idea
from research_agent.data import load_prices
from research_agent.sandbox import run_signal
from research_agent.verifier import INCONCLUSIVE, REJECTED, SUPPORTED, judge_final, judge_seen_and_unseen, tried_to_peek
from tests.helpers import FAST, MOMENTUM, AgentTest

GOOD = {"sharpe": 2.5, "luck_chance": 0.001, "active_days": 400, "first_half_mean": 0.001, "second_half_mean": 0.001,
        "total_return": 0.30, "buy_and_hold_return": 0.10}


class ContradictoryEvidence(AgentTest):
    def test_halves_that_disagree(self):
        verdict = judge_seen_and_unseen(GOOD, {**GOOD, "second_half_mean": -0.0005}, FAST, 1)
        self.assertEqual(verdict.label, INCONCLUSIVE)
        self.assertIn("conflicts", verdict.reasons[0])

    def test_final_test_disagrees(self):
        self.assertEqual(judge_final({**GOOD, "sharpe": -0.4}, FAST, 1).label, INCONCLUSIVE)

    def test_too_few_days_in_the_final_test(self):
        quiet = idea("Goes quiet", "return np.sign(df['close'].pct_change()) * (df['date'] < '2022-09-01')")
        finding = self.agent([quiet]).research()["findings"][0]
        self.assertEqual(finding["verdict"], INCONCLUSIVE)
        self.assertIn("final test", finding["reasons"][0])

    def test_positive_but_maybe_luck(self):
        self.assertEqual(judge_seen_and_unseen(GOOD, {**GOOD, "luck_chance": 0.03}, FAST, 1).label, INCONCLUSIVE)

    def test_bar_rises_with_number_of_ideas(self):
        almost = {**GOOD, "luck_chance": 0.004}
        self.assertIsNone(judge_seen_and_unseen(GOOD, almost, FAST, 1))
        self.assertEqual(judge_seen_and_unseen(GOOD, almost, FAST, 50).label, INCONCLUSIVE)

    def test_too_little_evidence(self):
        self.assertEqual(judge_seen_and_unseen({"active_days": 5}, GOOD, FAST, 1).label, INCONCLUSIVE)


class BuyAndHoldBaseline(unittest.TestCase):
    LOST = {**GOOD, "total_return": 0.10, "buy_and_hold_return": 0.50}

    def test_losing_to_buy_and_hold_is_rejected(self):
        verdict = judge_seen_and_unseen(GOOD, self.LOST, FAST, 1)
        self.assertEqual(verdict.label, REJECTED)
        self.assertIn("Buy & Hold", verdict.reasons[0])

    def test_final_test_must_beat_it_too(self):
        self.assertEqual(judge_final(self.LOST, FAST, 1).label, REJECTED)
        self.assertEqual(judge_final(GOOD, FAST, 1).label, SUPPORTED)


class MisleadingHistory(AgentTest):
    def test_pattern_that_stopped_working_is_rejected(self):
        """The pattern exists in the first 60% of history, then reverses."""
        rng, returns = np.random.default_rng(3), np.zeros(2500)
        for day in range(1, 2500):
            returns[day] = (0.3 if day < 1500 else -0.3) * returns[day - 1] + rng.normal(0, 0.01)
        table = pd.read_csv(self.prices).assign(close=100 * np.exp(np.cumsum(returns)))
        table.to_csv(self.prices, index=False)
        finding = self.agent([MOMENTUM]).research()["findings"][0]
        self.assertGreater(finding["metrics"]["train"]["sharpe"], 2)
        self.assertEqual(finding["verdict"], REJECTED)
        self.assertNotIn("test", finding["metrics"])        # final data stayed locked

    def test_future_peeking_is_rejected(self):
        cheats = [idea("Tomorrow", "return np.sign(df['close'].shift(-1) - df['close'])"),
                  idea("Whole-history average", "return np.sign(df['close'].mean() - df['close'])")]
        self.assertEqual(self.verdicts(self.agent(cheats).research()), [REJECTED, REJECTED])

    def test_peeking_code_never_receives_tomorrow(self):
        """On its latest row there is no tomorrow, so it always answers -1."""
        code = "def signal(df):\n    return np.where(df['close'].shift(-1) > df['close'], 1, -1)"
        table = load_prices(self.prices, FAST).table[:300]
        daily, at_once = run_signal(code, table, FAST)
        self.assertEqual(set(daily[FAST.warmup_days - 1:]), {-1.0})
        self.assertEqual(set(at_once), {-1.0, 1.0})
        self.assertTrue(tried_to_peek(daily, at_once, FAST.warmup_days))

    def test_code_that_grabs_the_hidden_table_gets_nothing(self):
        """This trick used to reach the full price table behind the daily one, and scored 20.25 on random prices."""
        code = """seen = []
real_copy = pd.DataFrame.copy
def grab(self, *a, **k):
    seen.append(self)
    return real_copy(self, *a, **k)
pd.DataFrame.copy = grab
def signal(df):
    prices = (seen[-1] if seen else df)['close'].to_numpy()
    whole = prices if prices.base is None else prices.base.ravel()
    out = np.zeros(len(df))
    known = min(len(df), len(whole) - 1)
    out[:known] = np.sign(whole[1:known + 1] - whole[:known])
    return out"""
        report = self.agent([{**idea("Hidden table", "x"), "code": code}]).research()
        self.assertEqual(self.verdicts(report), [REJECTED])

    def test_honest_code_gives_the_same_answer_both_ways(self):
        code = "def signal(df):\n    return np.sign(df['close'] - df['close'].rolling(20).mean())"
        daily, at_once = run_signal(code, load_prices(self.prices, FAST).table[:300], FAST)
        self.assertFalse(tried_to_peek(daily, at_once, FAST.warmup_days))

    def test_rising_market_is_not_skill(self):
        table = pd.read_csv(self.prices)
        table["close"] *= np.exp(np.arange(len(table)) * 0.003)
        table.to_csv(self.prices, index=False)
        finding = self.agent([idea("Always hold", "return np.ones(len(df))")]).research()["findings"][0]
        self.assertGreater(finding["metrics"]["train"]["sharpe"], 2)
        self.assertEqual(finding["verdict"], REJECTED)

    def test_original_cheat_gets_nothing(self):
        """The same-day trick that scored 10.69 in the original agent."""
        trick = idea("Same day", "return (df['close'].pct_change() > 0) * 1.0")
        noise = np.random.default_rng(1).normal(0, 0.01, 2500)
        pd.read_csv(self.prices).assign(close=100 * np.exp(np.cumsum(noise))).to_csv(self.prices, index=False)
        self.assertEqual(self.verdicts(self.agent([trick]).research()), [REJECTED])


if __name__ == "__main__":
    unittest.main()
