"""This file runs INSIDE the box. It only returns signals.

It works like real life. Each day's price is sent into the box only after the
code has answered for the day before. Later prices are not in the box at all,
so there is nothing to peek at, however clever the code is.

Scores are worked out outside, on our own copy of the prices, so generated
code cannot improve its score by changing the data it was given.
"""
import contextlib
import io
import json
import math
import sys

import numpy as np
import pandas as pd

answers = sys.stdout
job = json.loads(sys.stdin.readline())
total = job["days"]
dates, closes = np.full(total, np.datetime64("NaT", "us")), np.full(total, np.nan)   # filled in day by day
space = {"np": np, "pd": pd, "math": math}


def ask(days):
    """Give the code the first `days` rows and return its signals."""
    table = pd.DataFrame({"date": dates[:days], "close": closes[:days]})
    values = np.asarray(space["signal"](table), dtype=float)
    if values.shape != (days,):
        raise ValueError(f"signal must be {days} numbers, got shape {values.shape}")
    return [None if math.isnan(v) else float(v) for v in values]


def send(answer):
    print(json.dumps(answer), file=answers, flush=True)


with contextlib.redirect_stdout(io.StringIO()):
    exec(job["code"], space)
    for day in range(1, total + 1):
        dates[day - 1], closes[day - 1] = json.loads(sys.stdin.readline())
        if day >= job["warmup"]:   # before that there is too little history, so we hold nothing
            send(ask(day)[-1])
    # Last of all, the whole table at once. Only used to catch code that TRIED to peek.
    send(ask(total))
