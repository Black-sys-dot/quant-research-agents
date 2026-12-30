"""How the agent finds data by itself: search, open, load, compare.

These are only the hands. Which source to use, and why, is the agent's decision.
What the agent cannot do is fixed here: use another website, a licence that does
not clearly allow it, or a file that fails the checks.
"""
import json
import re
import urllib.parse
from datetime import datetime, timezone

import pandas as pd

import fetch_data
from fetch_data import DownloadError
from prepare_data import check, compare, read, read_csv, reasons_not_to_use

KAGGLE_API = "https://www.kaggle.com/api/v1/datasets"
BINANCE_LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/spot/monthly/klines/"
OPEN_LICENCES = ("CC0", "CC BY", "Attribution 4.0", "MIT", "Apache", "Open Database", "Database: Open")
BIGGEST_FILE = 100_000_000   # bytes
SOURCES_FILE = "loaded.json"


class DataProblem(Exception):
    """Told to the agent in words, so it can choose something else."""


def _json(url):
    content = fetch_data.download(url)
    if content is None:
        raise DataProblem("not found")
    return json.loads(content)


def search_sources(words):
    """Look for datasets on Kaggle and for a coin symbol, such as ETH, on Binance."""
    found = []
    for d in _json(f"{KAGGLE_API}/list?" + urllib.parse.urlencode({"search": words}))[:10]:
        found.append({"source": f"kaggle:{d['ref']}", "title": d["title"], "licence": d["licenseName"],
                      "allowed": _allowed(d["licenseName"]), "updated": d["lastUpdated"][:10], "votes": d["voteCount"]})
    for word in re.findall(r"\b[A-Za-z]{2,6}\b", words)[:3]:
        symbol = word.upper() + "USDT"
        if f"klines/{symbol}/<" in fetch_data.download(BINANCE_LIST + symbol).decode():
            found.append({"source": f"binance:{symbol}", "title": f"{symbol} daily trades on Binance",
                          "licence": "CC BY-NC-SA 4.0, research only", "allowed": True})
    return found


def _allowed(licence):
    return any(licence.startswith(name) for name in OPEN_LICENCES) and "NoDerivatives" not in licence


def _split(source):
    provider, _, name = source.partition(":")
    if not re.fullmatch(r"[A-Z0-9]+" if provider == "binance" else r"[\w-]+/[\w.-]+", name) or provider not in ("kaggle", "binance"):
        raise DataProblem("a source looks like kaggle:owner/dataset or binance:BTCUSDT")
    return provider, name


def open_source(source, file=None):
    """Read what a source says about itself. With a file name, also show its columns and first rows."""
    provider, name = _split(source)
    if provider == "binance":
        months = re.findall(r"1d-(\d{4}-\d\d)\.zip<", fetch_data.download(f"{BINANCE_LIST}{name}/1d/").decode())
        if not months:
            raise DataProblem(f"Binance has no daily prices for {name}")
        return {"what": f"{name} spot trades, one row a day, days end at midnight UTC", "first_month": months[0],
                "last_month": months[-1], "columns": "date, open, high, low, close, volume",
                "licence": "CC BY-NC-SA 4.0, research only"}
    about = _json(f"{KAGGLE_API}/view/{name}")
    files = {f["name"]: f["totalBytes"] for f in _json(f"{KAGGLE_API}/list/{name}")["datasetFiles"]}
    answer = {"title": about["title"], "licence": about["licenseName"], "allowed": _allowed(about["licenseName"]),
              "version": about["currentVersionNumber"], "updated": about["lastUpdated"][:10],
              "description": re.sub(r"\s+", " ", about.get("description") or "")[:1500], "files": dict(list(files.items())[:30])}
    if file:
        entry = _kaggle_file(name, file, answer, files)
        fetch_data.fetch_all([entry])
        table = read_csv(fetch_data.DATA / "raw" / "kaggle" / fetch_data.files_of(entry, None)[0][1])
        # Columns with few different values usually say which market a row belongs to.
        labels = {c: sorted(table[c].astype(str).unique())[:60] for c in table if 1 < table[c].nunique() <= 100 and table[c].dtype.kind not in "if"}
        answer |= {"rows": len(table), "columns": {c: str(table[c].dtype) for c in table}, "labels": labels,
                   "first_rows": table.head(3).astype(str).to_dict("records"), "last_row": table.tail(1).astype(str).to_dict("records")}
    return answer


def _kaggle_file(name, file, about, files):
    if not about["allowed"]:
        raise DataProblem(f"the licence is '{about['licence']}', which does not clearly allow this use")
    if file not in files:
        raise DataProblem(f"no file called {file}")
    if files[file] > BIGGEST_FILE:
        raise DataProblem(f"{file} is larger than {BIGGEST_FILE // 1_000_000} MB")
    return {"provider": "kaggle", "dataset": name, "file": file, "version": about["version"], "licence": about["licence"]}


def load_prices(name, source, file=None, columns=None, pick=None, day_first=False):
    """Download, turn into our table and check. Returns what the checks found."""
    if not re.fullmatch(r"[a-z0-9_]{2,40}", name):
        raise DataProblem("the name may only use small letters, digits and _")
    provider, its_name = _split(source)
    about = open_source(source)
    if provider == "binance":
        entry = {"provider": provider, "symbol": its_name, "first_month": about["first_month"], "licence": about["licence"]}
    else:
        entry = _kaggle_file(its_name, file, about, about["files"]) | {
            "columns": columns or {}, "pick": pick or {}, "day_first": day_first}
    try:
        fetch_data.fetch_all([entry])
        table = read(entry, fetch_data.DATA / "raw")
        found = check(table)
    except (ValueError, KeyError, TypeError) as error:   # the agent described the file wrongly
        raise DataProblem(f"could not read it that way: {error}") from error
    except DownloadError as error:
        raise DataProblem(str(error)) from error
    if reasons := reasons_not_to_use(found):
        raise DataProblem(f"not usable: {'; '.join(reasons)}")
    folder = fetch_data.DATA / "clean"
    folder.mkdir(parents=True, exist_ok=True)
    table.to_csv(folder / f"{name}.csv", index=False)
    saved = loaded()
    saved[name] = {"source": entry, "loaded": datetime.now(timezone.utc).isoformat(timespec="seconds"), "checks": found}
    (fetch_data.DATA / SOURCES_FILE).write_text(json.dumps(saved, indent=1))
    return found


def loaded():
    """Everything the agent has loaded so far: where it came from and what the checks found."""
    file = fetch_data.DATA / SOURCES_FILE
    return json.loads(file.read_text()) if file.exists() else {}


def compare_prices(first, second):
    """Do two loaded tables agree on the days they share?"""
    tables = []
    for name in (first, second):
        if name not in loaded():
            raise DataProblem(f"{name} is not loaded")
        tables.append(pd.read_csv(fetch_data.DATA / "clean" / f"{name}.csv", parse_dates=["date"]))
    return compare(*tables)
