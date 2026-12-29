"""Situation 1: missing or broken financial data."""
import unittest

import pandas as pd

from research_agent.data import DataError, load_prices
from tests.helpers import FAST, AgentTest


class MissingData(AgentTest):
    def change(self, edit):
        table = pd.read_csv(self.prices)
        edit(table).to_csv(self.prices, index=False)

    def refuse(self, message):
        with self.assertRaisesRegex(DataError, message):
            load_prices(self.prices, FAST)

    def test_missing_file_is_refused(self):
        self.prices.unlink()
        self.refuse("file not found")

    def test_missing_column_is_refused(self):
        self.change(lambda t: t.drop(columns="close"))
        self.refuse("missing columns")

    def test_many_blank_prices_are_refused(self):
        self.change(lambda t: t.assign(close=t["close"].where(t.index % 5 != 0)))
        self.refuse("20% of prices are blank")

    def test_few_blank_prices_are_reported_and_never_invented(self):
        original = set(pd.read_csv(self.prices)["close"])
        self.change(lambda t: t.assign(close=t["close"].where(~t.index.isin([10, 11]))))
        data = load_prices(self.prices, FAST)
        self.assertEqual(len(data.table), 2498)
        self.assertIn("dropped 2 rows", data.warnings[0])
        self.assertLessEqual(set(data.table["close"]), original)

    def test_dates_written_as_numbers_are_refused(self):
        self.change(lambda t: t.assign(date=t["date"].str.replace("-", "").astype(int)))
        self.refuse("dates are numbers")

    def test_zero_price_is_refused(self):
        self.change(lambda t: t.assign(close=t["close"].where(t.index != 50, 0)))
        self.refuse("zero, negative or infinite")

    def test_two_prices_for_one_day_are_refused(self):
        self.change(lambda t: pd.concat([t, t.iloc[[5]].assign(close=1.0)]))
        self.refuse("two different prices")

    def test_newest_first_file_is_put_in_order(self):
        right = load_prices(self.prices, FAST).table
        self.change(lambda t: t.iloc[::-1])
        data = load_prices(self.prices, FAST)
        pd.testing.assert_frame_equal(data.table, right)
        self.assertIn("out of order", data.warnings[0])

    def test_move_across_a_long_hole_is_not_scored(self):
        self.change(lambda t: t.drop(index=range(100, 150)))
        agent = self.agent([])
        self.assertIn("holes longer than", agent.data.warnings[0])
        self.assertEqual(agent.returns[100], 0.0)


if __name__ == "__main__":
    unittest.main()
