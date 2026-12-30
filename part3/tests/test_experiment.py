"""Checks the experiment on made-up prices where the right answer is known."""
import unittest

import numpy as np
import pandas as pd

from experiment import ExperimentError, run_experiment

DAYS = 3000


def made_up(seed, effect=lambda clue: 0 * clue):
    """Prices whose move tomorrow is noise plus effect(today's clue)."""
    rng = np.random.default_rng(seed)
    clue = rng.normal(size=DAYS)
    moves = rng.normal(0, 0.01, DAYS)
    moves[1:] += effect(clue[:-1])
    return pd.DataFrame({"date": pd.date_range("2010-01-01", periods=DAYS), "close": 100 * np.cumprod(1 + moves)}), {"clue": clue}


def judged(prices, clues, model, target="next_move", **more):
    return run_experiment(prices, clues, target, model, **more)["results"]["validation"]


class Experiment(unittest.TestCase):
    def test_linear_regression_finds_a_steady_effect(self):
        result = run_experiment(*made_up(1, lambda c: 0.005 * c), "next_move", "linear_regression")
        self.assertAlmostEqual(result["results"]["validation"]["better_by"], 0.2, delta=0.06)   # 0.005² / (0.005² + 0.01²)
        self.assertLess(result["results"]["validation"]["luck_chance"], 0.01)
        self.assertAlmostEqual(float(result["learned"].split("+ ")[1].split(" x")[0]), 0.005, delta=0.001)

    def test_only_the_tree_finds_an_effect_at_both_ends(self):
        prices, clues = made_up(2, lambda c: 0.01 * (np.abs(c) > 1))
        self.assertGreater(judged(prices, clues, "decision_tree")["better_by"], 0.1)
        self.assertLess(judged(prices, clues, "linear_regression")["better_by"], 0.02)

    def test_noise_rarely_looks_real(self):
        for model in ("linear_regression", "decision_tree"):
            lucky = sum(judged(*made_up(seed), model)["luck_chance"] < 0.05 for seed in range(100, 160))
            self.assertLessEqual(lucky, 6, model)   # about 3 of 60 would be normal

    def test_final_days_stay_locked(self):
        prices, clues = made_up(3, lambda c: 0.005 * c)
        before = run_experiment(prices, clues, "next_move", "decision_tree")
        self.assertNotIn("final", before["results"])
        prices.loc[int(DAYS * 0.8):, "close"] *= np.linspace(1, 9, DAYS - int(DAYS * 0.8))
        self.assertEqual(run_experiment(prices, clues, "next_move", "decision_tree"), before)
        self.assertIn("final", run_experiment(prices, clues, "next_move", "decision_tree", open_final=True)["results"])

    def test_validation_days_are_not_learned_from(self):
        prices, clues = made_up(4, lambda c: 0.005 * c)
        learned = run_experiment(prices, clues, "next_move", "linear_regression")["learned"]
        prices.loc[int(DAYS * 0.6):, "close"] *= 2
        self.assertEqual(run_experiment(prices, clues, "next_move", "linear_regression")["learned"], learned)

    def test_impossible_requests_are_refused(self):
        prices, clues = made_up(5)
        for bad in (("next_year", "decision_tree", clues), ("next_move", "magic", clues), ("next_move", "decision_tree", {}),
                    ("next_move", "decision_tree", {"blank": np.full(DAYS, np.nan)}),
                    ("next_move", "linear_regression", clues | {"copy": 2 * clues["clue"]})):
            with self.subTest(bad[:2]), self.assertRaises(ExperimentError):
                run_experiment(prices, bad[2], bad[0], bad[1])


if __name__ == "__main__":
    unittest.main()
