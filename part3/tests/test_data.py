"""Checks the downloader and the data checks. Uses prepared answers, no internet."""
import hashlib
import io
import tempfile
import unittest
import urllib.error
import zipfile
from datetime import date
from pathlib import Path
from unittest import mock

import pandas as pd

import fetch_data
import prepare_data
from sources import SOURCES


class Answers:
    """Stands in for the internet: gives the prepared answers in order."""

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), 0

    def __call__(self, request, timeout):
        self.asked += 1
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer)


def http_error(code):
    return urllib.error.HTTPError("http://x", code, "", {}, None)


class Download(unittest.TestCase):
    def get(self, *answers):
        internet = Answers(*answers)
        with mock.patch("urllib.request.urlopen", internet):
            try:
                return fetch_data.download("http://x", wait=0), internet.asked
            except fetch_data.DownloadError as error:
                return error, internet.asked

    def test_tries_again_when_busy_or_offline(self):
        self.assertEqual(self.get(http_error(429), OSError("offline"), b"prices"), (b"prices", 3))

    def test_gives_up_after_four_tries(self):
        error, asked = self.get(*[http_error(503)] * 4)
        self.assertIsInstance(error, fetch_data.DownloadError)
        self.assertEqual(asked, 4)

    def test_does_not_repeat_a_refused_request(self):
        self.assertEqual(self.get(http_error(403))[1], 1)

    def test_missing_file_is_not_an_error(self):
        self.assertEqual(self.get(http_error(404)), (None, 1))


class SavedCopies(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(fetch_data, "DATA", Path(folder.name))
        patch.start()
        self.addCleanup(patch.stop)

    def fetch(self, manifest, *answers, provider="kaggle"):
        with mock.patch("urllib.request.urlopen", Answers(*answers)):
            return fetch_data.fetch(provider, "http://x", "f.csv", manifest, again=False)

    def test_second_time_uses_the_saved_copy(self):
        key, entry = self.fetch({}, b"prices")
        self.assertTrue(self.fetch({key: entry})[1]["reused"])   # no answers prepared: it must not ask

    def test_notices_a_changed_copy(self):
        key, entry = self.fetch({}, b"prices")
        (fetch_data.DATA / "raw" / key).write_bytes(b"other prices")
        with self.assertRaises(fetch_data.DownloadError):
            self.fetch({key: entry})

    def test_refuses_a_file_with_the_wrong_checksum(self):
        good = hashlib.sha256(b"prices").hexdigest().encode() + b"  f.csv"
        self.assertTrue(self.fetch({}, b"prices", good, provider="binance")[1])
        (fetch_data.DATA / "raw/binance/f.csv").unlink()
        with self.assertRaises(fetch_data.DownloadError):
            self.fetch({}, b"damaged", good, provider="binance")
        self.assertFalse((fetch_data.DATA / "raw/binance/f.csv").exists())

    def test_binance_files_cover_every_day_once(self):
        names = [n for _, n in fetch_data.files_of(SOURCES["bitcoin_binance"] | {"first_month": "2026-10"}, date(2026, 12, 3))]
        self.assertEqual([n[11:-4] for n in names], ["2026-10", "2026-11", "2026-12-01", "2026-12-02"])


def table(*rows):
    made = pd.DataFrame(rows, columns=prepare_data.COLUMNS)
    made["date"] = pd.to_datetime(made["date"])
    return made


class Checks(unittest.TestCase):
    def test_clean_table_has_no_problems(self):
        found = prepare_data.check(table(["2026-01-01", 10, 12, 9, 11, 5], ["2026-01-02", 11, 13, 10, 12, 6]))
        for problem in ("duplicate_dates", "empty_cells", "prices_not_above_zero", "impossible_high_or_low", "zero_or_missing_volume", "holes"):
            self.assertEqual(found[problem], 0, problem)

    def test_finds_every_planted_problem(self):
        found = prepare_data.check(table(
            ["2026-01-01", 10, 12, 9, 11, 5], ["2026-01-01", 10, 12, 9, 11, 5],     # same day twice, same numbers
            ["2026-01-03", 10, 9, 8, 11, 0],                                        # high below close, hole, no volume
            ["2026-01-04", 10, 12, -1, None, 5]))
        for problem in ("duplicate_dates", "empty_cells", "prices_not_above_zero", "impossible_high_or_low", "zero_or_missing_volume",
                        "holes", "same_close_and_volume_as_day_before"):
            self.assertEqual(found[problem], 1, problem)

    def test_comparison_notices_days_that_are_one_off(self):
        closes = [10, 11, 10.5, 12, 11, 13, 12.5, 14]
        a = table(*[[f"2026-01-{d:02}", c, c, c, c, 1] for d, c in enumerate(closes, 1)])
        b = table(*[[f"2026-01-{d:02}", c, c, c, c, 1] for d, c in enumerate(closes, 2)])
        matches = prepare_data.compare(a, b)["moves_match"]
        self.assertEqual(max(matches, key=matches.get), "second one day later")

    def test_binance_time_in_both_units(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, stamp in (("a", 1733011200000), ("b", 1793491200000000)):   # 2024 style, 2026 style
                with zipfile.ZipFile(Path(folder) / f"{name}.zip", "w") as box:
                    box.writestr("x.csv", f"{stamp},1,2,0.5,1.5,9,0,0,0,0,0,0\n")
            dates = prepare_data.read_binance(sorted(Path(folder).glob("*.zip")))["date"]
        self.assertEqual([str(d.date()) for d in dates], ["2024-12-01", "2026-11-01"])


if __name__ == "__main__":
    unittest.main()
