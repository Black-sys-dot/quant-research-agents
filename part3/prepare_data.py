"""Turns every saved original into the same simple table, checks it and compares the sources.

It never changes, fills in or removes a price. Problems are counted and reported.
Tables go to data/clean/<source>.csv, results to data/quality.json.
"""
import csv
import io
import json
import zipfile
from pathlib import Path

import pandas as pd

from sources import SOURCES

DATA = Path(__file__).parent / "data"
PRICES = ["open", "high", "low", "close"]
COLUMNS = ["date", *PRICES, "volume"]


def read(source, raw=DATA / "raw"):
    """source: where the file is and how it is laid out.

    columns: what the file calls our columns, for example {"close": "Price"}. Same names need no entry.
    pick:    which rows to keep when one file holds many markets, for example {"symbol": "GC=F"}.
    """
    if source["provider"] == "binance":
        table = read_binance(sorted((raw / "binance").glob(f"{source['symbol']}-1d-*.zip")))
    else:
        file = raw / "kaggle" / f"{source['dataset'].replace('/', '__')}__v{source['version']}__{source['file'].replace('/', '__')}"
        table = read_csv(file)
        for column, value in source.get("pick", {}).items():
            table = table[table[column.lower()].astype(str) == str(value)]
        names = {theirs.lower(): ours for ours, theirs in source.get("columns", {}).items()}
        table = table.rename(columns=names)
        missing = {"date", *PRICES} - set(table.columns)
        if missing:
            raise ValueError(f"no column for {sorted(missing)}; the file has {list(table.columns)}")
        if "volume" not in table:
            table["volume"] = float("nan")   # said to be missing, never made up
        table["date"] = read_dates(table["date"], source.get("day_first", False))
        table[COLUMNS[1:]] = table[COLUMNS[1:]].apply(pd.to_numeric, errors="coerce")
    return make_daily(table[COLUMNS].sort_values("date", kind="stable").reset_index(drop=True))


def read_csv(file, rows=None):
    content = io.BytesIO(file.read_bytes())
    if zipfile.is_zipfile(content):
        with zipfile.ZipFile(content) as box:
            content = io.BytesIO(box.read(box.namelist()[0]))
    content.seek(0)
    table = pd.read_csv(content, sep=None, engine="python", nrows=rows)   # finds out by itself if it is , or ;
    table.columns = table.columns.astype(str).str.strip().str.lower()
    return table


def read_dates(dates, day_first=False):
    """Text dates, or seconds / milliseconds / microseconds since 1970. All are read as UTC."""
    if pd.api.types.is_numeric_dtype(dates) and dates.min() > 1e8:
        for limit, unit in ((1e11, "s"), (1e14, "ms"), (float("inf"), "us")):
            if dates.max() < limit:
                return pd.to_datetime(dates, unit=unit)
    text = dates.astype(str).str.replace(".", "-", n=2)
    return pd.to_datetime(text, dayfirst=day_first, utc=True, format="mixed").dt.tz_localize(None)


def make_daily(table):
    """Files with several rows a day become one row a day. Daily files keep their rows, even repeated ones."""
    day = table["date"].dt.normalize()
    if table["date"].nunique() > 1.5 * day.nunique():
        return table.groupby(day).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).reset_index()
    return table.assign(date=day)


def read_binance(files):
    rows = []
    for file in files:
        with zipfile.ZipFile(file) as box:
            rows += [r[:6] for r in csv.reader(io.TextIOWrapper(box.open(box.namelist()[0]))) if r[0].isdigit()]
    table = pd.DataFrame(rows, columns=COLUMNS).astype(float)
    # Binance counted in thousandths of a second until 2024 and in millionths since 2025.
    seconds = table["date"].where(table["date"] < 1e14, table["date"] / 1000) / 1000
    table["date"] = pd.to_datetime(seconds.round().astype("int64"), unit="s").dt.normalize()
    return table.drop_duplicates()   # the monthly and daily files can hold the same day


def check(table):
    """Counts every problem. A market that trades at weekends never closes, so any missing date is a hole."""
    weekend = table["date"].dt.day_of_week > 4
    every_day = bool(weekend.mean() > 0.2)
    gaps = table["date"].diff().dt.days
    body = table[["open", "close"]]
    wrong = (table["high"] < body.max(axis=1) - 1e-6) | (table["low"] > body.min(axis=1) + 1e-6)
    moves = table["close"].pct_change().abs()
    same = (table[["close", "volume"]].diff() == 0).all(axis=1) & (table["volume"] > 0)
    return {
        "rows": len(table), "first": str(table["date"].min().date()), "last": str(table["date"].max().date()),
        "duplicate_dates": int(table["date"].duplicated().sum()), "empty_cells": int(table[PRICES].isna().sum().sum()),
        "prices_not_above_zero": int((table[PRICES] <= 0).any(axis=1).sum()),
        "impossible_high_or_low": int(wrong.sum()), "last_impossible": str(table["date"][wrong].max())[:10] if wrong.any() else None,
        "zero_or_missing_volume": int((~(table["volume"] > 0)).sum()), "same_close_and_volume_as_day_before": int(same.sum()),
        "weekend_rows": 0 if every_day else int(weekend.sum()),
        "longest_gap_days": int(gaps.max()), "holes": int((gaps > (1 if every_day else 5)).sum()),
        "biggest_daily_move": round(float(moves.max()), 3), "biggest_move_on": str(table["date"][moves.idxmax()].date()),
    }


def reasons_not_to_use(found):
    """Problems that make a table unusable. Everything else is only a warning."""
    reasons = [f"{found[p]} {p.replace('_', ' ')}" for p in ("duplicate_dates", "empty_cells", "prices_not_above_zero") if found[p]]
    if found["rows"] < 500:
        reasons.append(f"only {found['rows']} days, at least 500 are needed")
    return reasons


def compare(a, b):
    """Do two sources tell the same story? Uses only the dates both have."""
    both = a.merge(b, on="date", suffixes=("_a", "_b"))
    difference = (both["close_b"] / both["close_a"] - 1).abs()
    move_a, move_b = both["close_a"].pct_change(), both["close_b"].pct_change()
    return {
        "shared_days": len(both), "from": str(both["date"].min().date()), "to": str(both["date"].max().date()),
        "typical_difference": round(float(difference.median()), 5), "days_over_1_percent": int((difference > 0.01).sum()),
        "biggest_difference": round(float(difference.max()), 3), "on": str(both["date"][difference.idxmax()].date()),
        # If the moves match better one day apart, the two sources cut their days at different times.
        "moves_match": {when: round(float(move_a.corr(move_b.shift(shift))), 3)
                        for when, shift in {"same day": 0, "second one day earlier": 1, "second one day later": -1}.items()},
    }


if __name__ == "__main__":
    (DATA / "clean").mkdir(exist_ok=True)
    tables = {name: read(source) for name, source in SOURCES.items()}
    for name, table in tables.items():
        table.to_csv(DATA / "clean" / f"{name}.csv", index=False)
    checks = {name: check(table) for name, table in tables.items()}
    pairs = {}
    for instrument in ("nifty50", "gold", "bitcoin"):
        first, *others = [n for n in SOURCES if SOURCES[n]["instrument"] == instrument]
        pairs |= {f"{first} vs {other}": compare(tables[first], tables[other]) for other in others}
    (DATA / "quality.json").write_text(json.dumps({"checks": checks, "comparisons": pairs}, indent=1))
    print(pd.DataFrame(checks).to_string(), "\n")
    print(json.dumps(pairs, indent=1))
