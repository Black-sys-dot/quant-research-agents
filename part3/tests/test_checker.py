"""Checks that the checker catches each kind of false result, on made-up prices with known truth."""
import unittest

import numpy as np

import checker
from checker import INCONCLUSIVE, REJECTED, SUPPORTED, attack, strictest
from tests.test_experiment import made_up


def judge(prices, clues, model="linear_regression", ideas_tried=8, others=None, **changes):
    idea = {"market": "a", "clues": list(clues), "target": "next_move", "model": model, "reject_below": 0.01} | changes
    result, checks = attack(idea, {"a": prices} | (others or {}), lambda name, market: clues[name], 0.05, ideas_tried)
    return strictest([c["verdict"] for c in checks]), {c["check"]: c for c in checks}


class Checker(unittest.TestCase):
    def test_real_effects_pass(self):
        steady, ends = made_up(1, lambda c: 0.005 * c), made_up(2, lambda c: 0.01 * (c > 1))
        for data, model in ((steady, "linear_regression"), (ends, "decision_tree")):
            verdict, checks = judge(*data, model)
            self.assertEqual(verdict, SUPPORTED, checks)

    def test_noise_never_passes(self):
        for seed in range(10):
            for model in ("linear_regression", "decision_tree"):
                self.assertNotEqual(judge(*made_up(200 + seed), model)[0], SUPPORTED)

    def test_useless_clue_is_named(self):
        prices, clues = made_up(1, lambda c: 0.005 * c)
        clues["junk"] = np.random.default_rng(9).normal(size=len(prices))
        verdict, checks = judge(prices, clues)
        self.assertEqual(verdict, INCONCLUSIVE)
        self.assertIn("test again without junk", checks["useless clues"]["says"])

    def test_effect_that_stopped_is_not_supported(self):
        prices, clues = made_up(1, lambda c: 0.006 * c * (np.arange(len(c)) < 2000))   # stops inside the unseen days
        self.assertEqual(judge(prices, clues)[1]["different times"]["verdict"], INCONCLUSIVE)

    def test_more_ideas_need_better_proof(self):
        good = {"luck_chance": 0.004}
        self.assertEqual(checker.luck(good, 0.05, 10)[0], SUPPORTED)
        self.assertEqual(checker.luck(good, 0.05, 20)[0], INCONCLUSIVE)

    def test_wrong_calculation_is_rejected(self):
        original, checker.recalculate = checker.recalculate, lambda *a: 0.5
        self.addCleanup(setattr, checker, "recalculate", original)
        self.assertEqual(judge(*made_up(1, lambda c: 0.005 * c))[1]["second calculation"]["verdict"], REJECTED)

    def test_memorised_data_is_caught(self):
        self.assertEqual(checker.overfitting({"training": {"better_by": 0.3}, "validation": {"better_by": 0.02}})[0], INCONCLUSIVE)

    def test_two_programs_agree(self):
        for seed in range(5):
            prices, clues = made_up(seed, lambda c: 0.004 * c)
            clues["second"] = np.random.default_rng(seed + 50).normal(size=len(prices))
            for model in ("linear_regression", "decision_tree"):
                for target in ("next_move", "next_size"):
                    says = judge(prices, clues, model, target=target)[1]["second calculation"]
                    self.assertEqual(says["verdict"], SUPPORTED, says["says"])


if __name__ == "__main__":
    unittest.main()
