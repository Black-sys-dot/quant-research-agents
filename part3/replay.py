"""Recalculates every number of a study from its records. No AI, no key.

Usage: replay.py runs/FOLDER/records.json

It gets the same prices again (the saved copy, or a new download cut at the same day), runs the recorded
tools, experiments and fixed checks, and compares the results with what the study wrote down.
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

import fetch_data
from box import run_tool
from checker import attack
from experiment import run_experiment
from prepare_data import read

CLOSE_ENOUGH = 1e-6


def prices_of(name, entry):
    """The exact table the study used, proven by its checksum."""
    saved = fetch_data.DATA / "clean" / f"{name}.csv"
    if saved.exists() and hashlib.sha256(saved.read_bytes()).hexdigest() == entry["sha256"]:
        return pd.read_csv(saved, parse_dates=["date"])
    last = pd.Timestamp(entry["checks"]["last"])
    fetch_data.fetch_all([entry["source"]], today=(last + pd.Timedelta(days=1)).date())
    table = read(entry["source"], fetch_data.DATA / "raw")
    text = table[table["date"] <= last].to_csv(index=False)
    if hashlib.sha256(text.encode()).hexdigest() != entry["sha256"]:
        raise SystemExit(f"{name}: the source no longer gives the same prices, so its results cannot be repeated exactly")
    folder = fetch_data.DATA / "replay"
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.csv").write_text(text)
    return pd.read_csv(folder / f"{name}.csv", parse_dates=["date"])


def replay(data):
    """Returns the list of differences. An empty list means everything was reproduced."""
    markets = {}
    for note in data["notes"]:
        if note["kind"] == "data":
            markets[note["record"]["sha256"]] = (note["title"], note["record"])
    tables, answers, differences = {}, {}, []
    for note in data["notes"]:
        if note["kind"] != "verdict":
            continue
        idea = note["record"]
        sha, market = idea["data_sha256"], idea["market"]
        if sha not in tables:
            tables[sha] = prices_of(*markets[sha])

        def values(tool, _):
            key = (idea["tool_code"][tool], sha)
            if key not in answers:
                answers[key] = pd.Series(run_tool(key[0], tables[sha])[0], dtype=float).to_numpy()
            return answers[key]

        result, checks = attack(idea, {market: tables[sha]}, values, data["study"]["config"]["luck_limit"], idea["ideas_counted"])
        if "final" in idea["result"]["results"]:
            result = run_experiment(tables[sha], {c: values(c, market) for c in idea["clues"]}, idea["target"], idea["model"], open_final=True)
        found = [f"{idea['title']}, {period}, {name}: recorded {number}, now {result['results'][period][name]}"
                 for period, numbers in idea["result"]["results"].items() for name, number in numbers.items()
                 if abs(number - result["results"][period][name]) > CLOSE_ENOUGH]
        old = {c["check"]: c["verdict"] for c in idea["checks"]}
        found += [f"{idea['title']}, check '{c['check']}': recorded {old[c['check']]}, now {c['verdict']}" for c in checks if c["verdict"] != old[c["check"]]]
        print(f"{'same' if not found else 'DIFFERENT'}: {idea['title']} ({idea['verdict']})")
        differences += found
    return differences


if __name__ == "__main__":
    problems = replay(json.loads(Path(sys.argv[1]).read_text()))
    print("\n".join(problems) or "Every recorded number and check was reproduced.")
    sys.exit(bool(problems))
