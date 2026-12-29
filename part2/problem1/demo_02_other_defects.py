"""Runs the ORIGINAL agent to prove the defects after the data-loading ones.

All prices here are random walks: there is nothing real to find in them.
So every "VERIFIED" below is wrong by construction. No LLM is used.
"""
import os
import tempfile
import warnings

import numpy as np
import pandas as pd

from original_agent import QuantResearchAgent

warnings.filterwarnings("ignore")


class FixedLLM:
    """Pretends to be the LLM and hands back answers we wrote ourselves."""

    def __init__(self, *answers):
        self.answers, self.calls, self.prompts = list(answers), 0, []

    def generate(self, prompt):
        self.prompts.append(prompt)
        answer = self.answers[min(self.calls, len(self.answers) - 1)]
        self.calls += 1
        if isinstance(answer, BaseException):
            raise answer
        return answer


def random_prices(rows, seed=1):
    steps = np.random.default_rng(seed).normal(0, 0.01, rows)
    dates = pd.bdate_range("2015-01-01", periods=rows).strftime("%Y-%m-%d")
    return pd.DataFrame({"date": dates, "close": 100 * np.exp(np.cumsum(steps))})


def make_agent(llm=None, rows=2500, seed=1):
    random_prices(rows, seed).to_csv("prices.csv", index=False)
    return QuantResearchAgent(llm, "prices.csv")


def try_research(title, *answers, rows=2500):
    try:
        result = make_agent(FixedLLM(*answers), rows).research()
        print(f"{title}\n   -> {result['status']}, sharpe {result['sharpe']:.2f}")
    except Exception as error:
        print(f"{title}\n   -> CRASHED: {type(error).__name__}: {error}")


def many_scores(signals, returns):
    """The original Sharpe formula, applied to many signals at once for speed."""
    earned = signals * returns
    return np.nanmean(earned, axis=1) / np.nanstd(earned, axis=1, ddof=1) * np.sqrt(252)


def main():
    print("=== A. Fake success on random prices ===")
    try_research("Uses today's close to earn today's return", "signal = (df['close'].pct_change() > 0) * 1")
    try_research("Rewrites the price table itself",
                 "df['close'] = [100 * 1.01**i + i % 2 for i in range(len(df))]\nsignal = df['close'] * 0 + 1")
    try_research("Hides losing days as blanks",
                 "r = df['close'].pct_change()\nsignal = (r * 0 + 1).where(r > 0)")

    print("\n=== B. The honest version of the same idea (trade the next day) ===")
    agent = make_agent()
    up_today = (agent.data["close"].pct_change() > 0) * 1
    print(f"   same-day: {agent.evaluate_strategy(up_today):.2f}   next-day: {agent.evaluate_strategy(up_today.shift(1)):.2f}")

    print("\n=== C. Trying random signals until one looks good ===")
    for rows in (60, 250):
        tries = []
        for seed in range(50):
            agent = make_agent(rows=rows, seed=seed)
            signals = np.random.default_rng(1000 + seed).integers(0, 2, (20000, rows)).astype(float)
            signals[:, 0] = np.nan
            scores = many_scores(signals, agent.data["close"].pct_change().to_numpy())
            # The bulk formula must agree with the original method.
            assert np.isclose(scores[0], agent.evaluate_strategy(pd.Series(signals[0])))
            passed = np.flatnonzero(scores > 3)
            if len(passed):
                tries.append(passed[0] + 1)
        middle = int(np.median(tries)) if tries else "none"
        print(f"   {rows} days: {len(tries)}/50 markets got a false VERIFIED; typical tries needed: {middle}")

    print("\n=== D. Things that crash it ===")
    try_research("LLM wraps code in markdown", "```python\nsignal = 1\n```")
    try_research("Code forgets to make 'signal'", "x = 1")
    try_research("LLM service is down", ConnectionError("service unavailable"))

    print("\n=== E. Generated code has full access to the computer ===")
    try_research("Writes a file outside its job",
                 "import os\nopen('i_was_here.txt', 'w').write('x')\nsignal = (df['close'].pct_change() > 0) * 1")
    print(f"   file really created: {os.path.exists('i_was_here.txt')}")

    print("\n=== F. Never stops, and forgets failures ===")
    llm = FixedLLM(*["signal = df['close'] * 0"] * 200, KeyboardInterrupt("we pulled the plug"))
    agent = make_agent(llm)
    try:
        agent.research()
    except KeyboardInterrupt:
        pass
    print(f"   same useless idea tried {llm.calls - 1} times; remembered: {len(agent.memory)}")

    print("\n=== G. What the LLM is shown ===")
    prompt = llm.prompts[0]
    print(f"   file covers {agent.data['date'].iloc[0]} to {agent.data['date'].iloc[-1]}")
    print(f"   LLM sees    {agent.data['date'].iloc[0]} to {agent.data['date'].iloc[99]} ({len(prompt)} characters)")

    print("\n=== H. No trading costs ===")
    agent = make_agent()
    flip = pd.Series(np.arange(2500) % 2)
    cost = flip.diff().abs().fillna(0) * 0.001
    returns = agent.data["close"].pct_change()
    print(f"   trades every day; original counts 0 cost, but 0.1% per trade would cost {cost.sum():.0%} of capital in total")

    print("\n=== I. Buy if TOMORROW is higher (20 random markets) ===")
    before, after = [], []
    for seed in range(20):
        agent = make_agent(seed=seed)
        close = agent.data["close"]
        peek = pd.Series(np.where(close.shift(-1) > close, 1, -1))
        before.append(agent.evaluate_strategy(peek))
        after.append(agent.evaluate_strategy(peek.shift(1)))
    print(f"   original scoring: {np.mean(before):.2f}   after only adding shift(1): {np.mean(after):.2f}")


if __name__ == "__main__":
    home = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        try:
            main()
        finally:
            os.chdir(home)
