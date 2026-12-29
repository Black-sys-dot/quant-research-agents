"""How often is the agent fooled, and how often does it find a real pattern?

Many made-up markets, ten simple ideas each, full decision process. The ideas
are our own trusted code, so the sandbox is skipped here for speed only.
"""
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np

from demo_03_new_agent import idea, made_up_prices
from original_agent import QuantResearchAgent
from research_agent import agent as module
from research_agent.config import Config
from research_agent.llm import ScriptedLLM

IDEAS = {f"follow the last {n} days": (lambda n: lambda t: np.sign(t["close"].pct_change(n)))(n) for n in (1, 2, 5, 10, 20)}
IDEAS |= {f"bet against the last {n} days": (lambda n: lambda t: -np.sign(t["close"].pct_change(n)))(n) for n in (1, 2, 5, 10, 20)}


def trusted_run(code, table, config):
    function = IDEAS[code.split('"')[1]]
    signal = function(table).tolist()   # these ideas only look backwards, so both lists are the same
    return [float("nan")] * (config.warmup_days - 1) + signal[config.warmup_days - 1:], signal


module.run_signal = trusted_run
module.check_box_works = lambda *_: None


def main(markets, only=None):
    answers = [idea(name, f'return "{name}"') for name in IDEAS]
    for label, pattern in (("PURE NOISE", 0.0), ("REAL BUT WEAK PATTERN", 0.1), ("REAL STRONG PATTERN", 0.3)):
        if only is not None and pattern != only:
            continue
        verdicts, any_supported, original_fooled = Counter(), 0, 0
        for seed in range(markets):
            with tempfile.TemporaryDirectory() as folder:
                prices = Path(folder) / "p.csv"
                made_up_prices(prices, pattern, rows=2500, seed=10_000 + seed)
                agent = module.ResearchAgent(ScriptedLLM(answers), prices, ":memory:", Config(llm_wait_seconds=0))
                found = Counter(f["verdict"] for f in agent.research()["findings"])
                agent.store.close()
                verdicts += found
                any_supported += found["SUPPORTED"] > 0
                old = QuantResearchAgent(None, prices)
                original_fooled += any(old.evaluate_strategy(f(old.data)) > 3 for f in IDEAS.values())
        print(f"{label}: {markets} markets, {dict(verdicts)}")
        print(f"   new agent supported something in {any_supported}/{markets} markets; original said VERIFIED in {original_fooled}/{markets}")


if __name__ == "__main__":
    # Usage: evaluate_agent.py [markets] [pattern strength: 0, 0.1 or 0.3]
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 60, float(sys.argv[2]) if len(sys.argv) > 2 else None)
