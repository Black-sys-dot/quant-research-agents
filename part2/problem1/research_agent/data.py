"""Loads a price file and refuses to continue if it cannot be trusted."""
import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


class DataError(Exception):
    """The data is missing or too broken to use."""


@dataclass
class PriceData:
    table: pd.DataFrame            # columns: date, close (oldest first)
    sha256: str                    # fingerprint of the exact file used
    warnings: list = field(default_factory=list)


def load_prices(path, config):
    path = Path(path)
    if not path.is_file():
        raise DataError(f"file not found: {path.name}")
    raw = path.read_bytes()
    try:
        table = pd.read_csv(path)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
        raise DataError(f"cannot read the file: {error}") from error
    missing = {"date", "close"} - set(table.columns)
    if missing:
        raise DataError(f"missing columns: {sorted(missing)}")

    table = table[["date", "close"]].copy()
    warnings = []

    if pd.api.types.is_numeric_dtype(table["date"]):   # pandas would read 20150101 as a moment in 1970
        raise DataError("dates are numbers; write them like 2015-01-31")
    table["date"] = pd.to_datetime(table["date"], errors="coerce", utc=True)
    if table["date"].isna().any():
        raise DataError(f"{int(table['date'].isna().sum())} unreadable dates")

    # Blank prices are dropped and reported. We never fill in invented prices.
    was_blank = table["close"].isna()
    table["close"] = pd.to_numeric(table["close"], errors="coerce")
    if (table["close"].isna() & ~was_blank).any():
        raise DataError("some prices are not numbers")
    if was_blank.any():
        share = was_blank.mean()
        if share > 0.05:
            raise DataError(f"{share:.0%} of prices are blank")
        warnings.append(f"dropped {int(was_blank.sum())} rows with blank prices")
        table = table[~was_blank]

    bad = ~((table["close"] > 0) & (table["close"] < float("inf")))
    if bad.any():
        raise DataError(f"{int(bad.sum())} prices are zero, negative or infinite")

    copies = table.duplicated().sum()
    if copies:
        warnings.append(f"dropped {int(copies)} exact duplicate rows")
        table = table.drop_duplicates()
    if table["date"].duplicated().any():
        raise DataError("the same date has two different prices")

    if not table["date"].is_monotonic_increasing:
        warnings.append("rows were out of order; sorted oldest first")
        table = table.sort_values("date")
    table = table.reset_index(drop=True)

    if len(table) < config.min_rows:
        raise DataError(f"only {len(table)} rows; need at least {config.min_rows}")

    gaps = int((table["date"].diff().dt.days > config.max_gap_days).sum())
    if gaps:
        warnings.append(f"{gaps} holes longer than {config.max_gap_days} days; moves across them are not scored")
    jumps = int((table["close"].pct_change().abs() > 0.5).sum())
    if jumps:
        warnings.append(f"{jumps} daily moves above 50%; check for splits or wrong prices")

    return PriceData(table, hashlib.sha256(raw).hexdigest(), warnings)
