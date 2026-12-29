"""Situation 2: incorrect mathematical output."""
import unittest

import numpy as np

from research_agent import tools
from research_agent.tools import MathError, Toolbox, standard_toolbox
from tests.helpers import MOMENTUM, AgentTest


class WrongMaths(AgentTest):
    def test_a_wrong_tool_cannot_be_registered(self):
        forgot_to_annualise = lambda earned, periods: np.mean(earned) / np.std(earned, ddof=1)
        with self.assertRaisesRegex(MathError, "failed"):
            Toolbox().register("sharpe", forgot_to_annualise, [(([0.02, 0.0] * 50, 252), 15.795)])

    def test_a_tool_without_checks_cannot_be_registered(self):
        with self.assertRaisesRegex(MathError, "no known-answer checks"):
            Toolbox().register("sharpe", tools.sharpe, [])

    def test_second_calculation_catches_a_tool_that_breaks_later(self):
        box = standard_toolbox()
        box._tools["sharpe"] = lambda earned, periods: tools.sharpe(earned, periods) * 1.1
        report = self.agent([MOMENTUM], toolbox=box).research()
        self.assertEqual(self.verdicts(report), ["NOT TESTED"])
        self.assertIn("two calculations disagree", report["findings"][0]["reasons"][0])

    def test_impossible_sharpe_is_refused_instead_of_nan(self):
        for values in ([0.01] * 100, [0.01, float("nan")] * 50, [0.01, 0.02]):
            with self.assertRaises(MathError):
                tools.sharpe(values, 252)

    def test_signal_earns_the_next_day_not_the_same_day(self):
        np.testing.assert_array_equal(tools.make_positions([1, 0, 1]), [0, 1, 0])

    def test_blank_signal_cannot_hide_a_loss(self):
        np.testing.assert_array_equal(tools.make_positions([float("nan"), 1, 1]), [0, 0, 1])

    def test_costs_are_charged(self):
        earned = tools.strategy_returns(np.array([0, 1.0, 0]), np.zeros(3), 0.001)
        np.testing.assert_allclose(earned, [0, -0.001, -0.001])


if __name__ == "__main__":
    unittest.main()
