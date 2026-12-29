"""Runs the NEW agent on made-up prices, with prepared LLM answers.

The prices contain one real pattern on purpose (a rise tends to be followed by
a rise), so we know which answer is right. This shows the machinery working;
it says nothing about real markets.
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from research_agent.agent import ResearchAgent
from research_agent.config import Config
from research_agent.llm import ScriptedLLM


def made_up_prices(path, pattern=0.3, rows=2500, seed=7):
    noise = np.random.default_rng(seed).normal(0, 0.01, rows)
    returns = np.zeros(rows)
    for day in range(1, rows):
        returns[day] = pattern * returns[day - 1] + noise[day]
    dates = pd.bdate_range("2015-01-01", periods=rows).strftime("%Y-%m-%d")
    pd.DataFrame({"date": dates, "close": 100 * np.exp(np.cumsum(returns))}).to_csv(path, index=False)


def idea(title, body):
    return {"title": title, "reasoning": "demo", "reject_if": "no profit on unseen data after costs",
            "code": f"def signal(df):\n    {body}\n"}


ANSWERS = [
    idea("Rises follow rises", "return np.sign(df['close'].pct_change())"),
    idea("Rises follow rises, reworded", "r = df['close'] / df['close'].shift(1) - 1\n    return np.sign(r)"),
    idea("Buy tomorrow's winners", "return np.sign(df['close'].shift(-1) - df['close'])"),
    idea("Read the password file", "return open('/etc/passwd').read()"),
    "Sure! Here is a great strategy...",
    idea("Rises on Mondays", "return (df['date'].dt.dayofweek == 0) * 1.0"),
    idea("Always hold", "return np.ones(len(df))"),
]

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    with tempfile.TemporaryDirectory() as folder:
        prices = Path(folder) / "prices.csv"
        made_up_prices(prices)
        agent = ResearchAgent(ScriptedLLM(ANSWERS), prices, Path(folder) / "memory.db",
                              Config(llm_wait_seconds=0), say=print)
        report = agent.research()
        agent.store.close()
    print("\nVERDICTS")
    for finding in report["findings"]:
        print(f"  {finding['verdict']:<13} {finding['title']}: {finding['reasons'][0]}")
    if out:
        out.write_text(json.dumps(report, indent=2))
