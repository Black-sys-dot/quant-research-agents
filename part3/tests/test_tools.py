"""Checks the locked box and the exam for new tools. No AI, no cost."""
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from box import FIRST_DAY, BoxError, check_code, run_in_box, run_tool
from toolbox import Toolbox, ToolRefused, fingerprint


def made_up_prices(days=400, seed=1):
    close = 100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, 0.01, days)))
    return pd.DataFrame({"date": pd.date_range("2020-01-01", periods=days), "open": close, "high": close * 1.01,
                         "low": close * 0.99, "close": close, "volume": 1000.0})


PRICES = made_up_prices()
RANGE = "def tool(df):\n    return df['high'].rolling(10).max() / df['low'].rolling(10).min() - 1"


class Box(unittest.TestCase):
    def test_refuses_dangerous_code(self):
        for line in ("import os", "open('/etc/passwd')", "df.to_csv('x')", "np.load('x')", "().__class__", "eval('1')",
                     "from numpy import lib"):
            with self.subTest(line), self.assertRaises(BoxError):
                check_code(f"def tool(df):\n    {line}\n    return df['close']")

    def test_box_holds_even_without_the_code_check(self):
        for line in ("import urllib.request as u; u.urlopen('http://1.1.1.1', timeout=3)", "open('/usr/x', 'w')",
                     f"open({str(Path(__file__).resolve())!r})", "x = bytearray(3 * 1024 ** 3)"):
            with self.subTest(line), self.assertRaises(BoxError):
                run_in_box(f"def tool(df):\n    {line}\n    return df['close']", PRICES)

    def test_endless_code_is_stopped(self):
        with self.assertRaises(BoxError):
            run_tool("def tool(df):\n    while True: pass", PRICES, seconds=2)

    def test_later_prices_are_not_in_the_box(self):
        """Skips the code check and looks at all the prices the box holds. There must never be more than up to today."""
        code = ("def tool(df):\n    import sys\n    prices = sys._getframe(2).f_globals['prices']\n"
                "    return np.ones(len(df)) * np.isfinite(prices['close']).sum() - len(df)")
        daily, _ = run_in_box(code, PRICES[:100])
        self.assertEqual(set(daily[FIRST_DAY - 1:]), {0.0})

    def test_blank_prices_arrive_as_blanks(self):
        prices = PRICES.assign(volume=np.nan)
        daily, _ = run_tool("def tool(df):\n    return df['volume'].isna() * 1.0", prices)
        self.assertEqual(daily[-1], 1.0)


class Exam(unittest.TestCase):
    known = {}   # the starter tools' answers are worked out once for all tests

    def setUp(self):
        self.box = Toolbox({"a": PRICES})
        self.box._answers = self.known
        for name in self.box.tools:
            self.box.values(name, "a")
        self.box._answers = dict(self.known)

    def refused(self, code, second=None, name="new_tool"):
        with self.assertRaises(ToolRefused) as caught:
            self.box.examine(name, "about", code, lambda about: second or code)
        return str(caught.exception)

    def test_good_tool_is_added_and_usable(self):
        self.box.examine("ten_day_range", "about", RANGE, lambda about: RANGE)
        expected = PRICES["high"][-10:].max() / PRICES["low"][-10:].min() - 1
        self.assertAlmostEqual(self.box.values("ten_day_range", "a")[-1], expected)

    def test_peeking_tool_is_refused(self):
        self.assertIn("peeks", self.refused("def tool(df):\n    return df['close'].shift(-1) / df['close'] - 1"))
        self.assertIn("peeks", self.refused("def tool(df):\n    return df['close'] / df['close'].mean()"))

    def test_copy_of_an_old_tool_is_refused(self):
        self.assertIn("same as 'last_move'", self.refused("def tool(df):\n    return df['close'].pct_change() * 100"))

    def test_useless_tools_are_refused(self):
        self.assertIn("same number", self.refused("def tool(df):\n    return df['close'] * 0 + 1"))
        self.assertIn("no number", self.refused("def tool(df):\n    return df['close'] * np.nan"))

    def test_code_must_match_its_description(self):
        self.assertIn("gives other numbers", self.refused(RANGE, second=RANGE.replace("10", "11")))

    def test_name_must_be_free(self):
        self.assertIn("free", self.refused(RANGE, name="last_move"))

    def test_same_code_has_the_same_fingerprint(self):
        self.assertEqual(fingerprint(RANGE), fingerprint('"""x"""\n' + RANGE + "   # note"))
        self.assertNotEqual(fingerprint(RANGE), fingerprint(RANGE.replace("10", "11")))


if __name__ == "__main__":
    unittest.main()
