"""Runs a future-peeking cheat on many random markets and counts how often it wins.

The code is ours, so the sandbox is skipped for speed. Prices are given one day
at a time exactly as the sandbox does it.
Usage: evaluate_peeking.py [markets] [first market number]
"""
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np

from demo_03_new_agent import idea, made_up_prices
from research_agent import agent as module
from research_agent.config import Config
from research_agent.llm import ScriptedLLM


def cheat(close):
    """Buy if tomorrow is higher. Same rule as np.where(close.shift(-1) > close, 1, -1)."""
    tomorrow = np.append(close[1:], np.nan)
    return np.where(tomorrow > close, 1.0, -1.0)


def run_cheat(code, table, config):
    close = table["close"].to_numpy()
    daily = [float("nan")] * (config.warmup_days - 1)
    daily += [cheat(close[:day])[-1] for day in range(config.warmup_days, len(close) + 1)]
    return daily, cheat(close).tolist()


if __name__ == "__main__":
    markets, first = (int(x) for x in (sys.argv[1:] + ["150", "0"][len(sys.argv) - 1:]))
    module.run_signal, module.check_box_works = run_cheat, lambda *_: None
    verdicts = Counter()
    for seed in range(first, first + markets):
        with tempfile.TemporaryDirectory() as folder:
            prices = Path(folder) / "p.csv"
            made_up_prices(prices, pattern=0.0, seed=seed)
            agent = module.ResearchAgent(ScriptedLLM([idea("cheat", "return 0")]), prices, ":memory:", Config(llm_wait_seconds=0))
            verdicts[agent.research()["findings"][0]["verdict"]] += 1
            agent.store.close()
    print(f"future-peeking cheat on {markets} random markets: {dict(verdicts)}")
