"""Checks how the agent searches and loads data, with a pretend internet. No downloads."""
import json
import tempfile
import unittest
from pathlib import Path

import fetch_data
import find_data
from evaluate import made_up
from find_data import DataProblem

VIEW = {"title": "Gold", "licenseName": "CC0: Public Domain", "currentVersionNumber": 3, "lastUpdated": "2026-01-01", "description": "daily gold"}


class FindData(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(setattr, fetch_data, "DATA", fetch_data.DATA)
        self.addCleanup(setattr, fetch_data, "download", fetch_data.download)
        fetch_data.DATA, fetch_data.download = Path(folder.name), self.pretend
        self.view, self.table = dict(VIEW), made_up("nothing", 1)
        self.file = self.table.rename(columns={"close": "Last"})

    def pretend(self, url, *_):
        if "/view/" in url:
            return json.dumps(self.view).encode()
        if "/list/" in url:
            return json.dumps({"datasetFiles": [{"name": "gold.csv", "totalBytes": 1000}, {"name": "huge.csv", "totalBytes": 10 ** 9}]}).encode()
        if "/list?" in url:
            return json.dumps([{"ref": "a/gold", "voteCount": 1} | self.view, {"ref": "b/gold", "voteCount": 9} | self.view | {"licenseName": "Unknown"}]).encode()
        if "prefix=" in url:
            return b"klines/GOLDUSDT/<" if url.endswith("GOLDUSDT") else b""
        return self.file.to_csv(index=False).encode()

    def load(self, **changes):
        return find_data.load_prices(**{"name": "gold", "source": "kaggle:a/gold", "file": "gold.csv", "columns": {"close": "Last"}} | changes)

    def test_search_shows_which_licences_are_allowed(self):
        found = {f["source"]: f["allowed"] for f in find_data.search_sources("gold prices")}
        self.assertEqual(found, {"kaggle:a/gold": True, "kaggle:b/gold": False, "binance:GOLDUSDT": True})

    def test_open_shows_columns_without_loading(self):
        answer = find_data.open_source("kaggle:a/gold", "gold.csv")
        self.assertIn("last", answer["columns"])   # headings are read in small letters
        self.assertEqual(find_data.loaded(), {})

    def test_load_with_other_headings(self):
        self.assertEqual(self.load()["rows"], len(self.table))
        self.assertEqual(find_data.loaded()["gold"]["source"]["version"], 3)

    def test_what_is_refused(self):
        for changes in ({"columns": None}, {"name": "../up"}, {"source": "http://evil.example"}, {"file": "other.csv"}, {"file": "huge.csv"}):
            with self.subTest(changes), self.assertRaises(DataProblem):
                self.load(**changes)
        self.view["licenseName"] = "Unknown"
        with self.assertRaisesRegex(DataProblem, "licence"):
            self.load()
        self.assertEqual(find_data.loaded(), {})

    def test_bad_prices_are_refused(self):
        self.file.loc[5, "Last"] = -1
        with self.assertRaisesRegex(DataProblem, "not usable"):
            self.load()


if __name__ == "__main__":
    unittest.main()
