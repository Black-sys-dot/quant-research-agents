"""This file runs INSIDE the locked box. It only returns numbers.

Each day's prices are sent into the box only after the tool has answered for the day before.
Later prices are not in the box at all, so there is nothing to peek at.
"""
import contextlib
import io
import json
import math
import sys

import numpy as np
import pandas as pd

out = sys.stdout
job = json.loads(sys.stdin.readline())
total = job["days"]
prices = {name: np.full(total, np.nan) for name in job["columns"]}   # filled in day by day
prices["date"] = np.full(total, np.datetime64("NaT", "us"))
space = {"np": np, "pd": pd, "math": math}


def answers(days):
    values = np.asarray(space["tool"](pd.DataFrame({name: column[:days] for name, column in prices.items()})), dtype=float)
    if values.shape != (days,):
        raise ValueError(f"the tool must return one number per row: expected {days}, got shape {values.shape}")
    return [float(v) if math.isfinite(v) else None for v in values]


def send(answer):
    print(json.dumps(answer), file=out, flush=True)


with contextlib.redirect_stdout(io.StringIO()):
    exec(job["code"], space)
    for day in range(1, total + 1):
        for name, value in zip(job["columns"], json.loads(sys.stdin.readline())):
            prices[name][day - 1] = np.nan if value is None and name != "date" else value
        if day >= job["first_day"]:
            send(answers(day)[-1])
    send(answers(total))   # all prices at once: only used to catch a tool that tries to peek
