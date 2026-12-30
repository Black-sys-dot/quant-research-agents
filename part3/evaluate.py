"""Tests the AI researcher itself, on made-up markets where we know the truth.

Usage: evaluate.py [how many of each market] [number of the first one]     needs a key and costs a little

The same agent, checker and limits as in a real study, only the data step is done for it. We count two things:
did it support something where there is nothing to find, and did it find what we hid?
"""
import asyncio
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from mcp import Client

from agent import Researcher
from config import Config
from llm import LLM
from server import build
from study import Study

DAYS = 3000
GOAL = "Find out whether today's prices tell anything about tomorrow in the market called 'market'. It is already loaded."
LIMITS = replace(Config(), markets_needed=1, providers_needed=1, rejected_sources_needed=0, new_tools_needed=0, ideas_needed=2, experiments=4, ai_calls=20, tokens=200_000)
HIDDEN = {
    "nothing": None,                                    # pure luck
    "momentum": ("next_move", "a move tends to continue the next day"),
    "calm and wild times": ("next_size", "big moves come in groups"),
}


def made_up(kind, seed):
    rng = np.random.default_rng(seed)
    noise, moves, spread = rng.normal(size=DAYS), np.zeros(DAYS), 0.01
    for day in range(1, DAYS):
        if kind == "calm and wild times":
            spread = np.sqrt(0.000004 + 0.15 * moves[day - 1] ** 2 + 0.81 * spread ** 2)
        moves[day] = spread * noise[day] + (0.3 * moves[day - 1] if kind == "momentum" else 0)
    close = 100 * np.exp(np.cumsum(moves))
    first = np.concatenate([[100], close[:-1]])
    wide = np.abs(rng.normal(0, spread / 2, (2, DAYS)))
    return pd.DataFrame({"date": pd.date_range("2010-01-01", periods=DAYS), "open": first, "high": np.maximum(first, close) * (1 + wide[0]),
                         "low": np.minimum(first, close) * (1 - wide[1]), "close": close, "volume": rng.uniform(900, 1100, DAYS)})


def judge(kind, verdicts):
    """Right means: nothing supported where nothing is hidden, and the hidden effect supported where there is one."""
    supported = {v["target"] for v in verdicts if v["verdict"] == "supported"}
    return not supported if HIDDEN[kind] is None else supported == {HIDDEN[kind][0]}


async def one(kind, seed, llm, log):
    study = Study(GOAL, ":memory:", LIMITS)
    table = made_up(kind, seed)
    study.add_market("market", table, {"instrument": "unknown", "provider": "made up", "source": {"provider": "made up", "symbol": f"{kind} {seed}"},
                                       "checks": {"first": "2010-01-01", "last": str(table["date"].iloc[-1].date())}, "sha256": ""}, "evaluation")
    async with Client(build(study)) as client:
        researcher = Researcher(GOAL, llm, client, LIMITS, log)
        stopped = await researcher.research()
    verdicts = [n["record"] for n in study.memory.notes(study.id, "verdict")]
    return {"market": kind, "seed": seed, "right": judge(kind, verdicts), "stopped": stopped, "spent": researcher.budget.spent(),
            "ideas": [{k: v[k] for k in ("title", "clues", "target", "model", "verdict", "reason")} for v in verdicts]}


def main(repeats, first):
    folder, llm = Path(__file__).parent / "runs" / f"evaluation_from_{first}", LLM.from_settings()
    folder.mkdir(parents=True, exist_ok=True)

    def study(job):
        kind, seed = job
        with (folder / f"{kind.replace(' ', '_')}_{seed}.jsonl").open("w") as file:
            r = asyncio.run(one(kind, seed, llm, lambda event: print(json.dumps(event), file=file, flush=True)))
        print(f"{'right' if r['right'] else 'WRONG'} | {kind} {seed} | {[(i['target'], i['verdict']) for i in r['ideas']]} | ${r['spent']['cost_dollars']}", flush=True)
        return r

    with ThreadPoolExecutor(3) as pool:   # three studies at a time
        results = list(pool.map(study, [(kind, seed) for seed in range(first, first + repeats) for kind in HIDDEN]))
    (folder / "results.json").write_text(json.dumps(results, indent=1))
    print(f"{sum(r['right'] for r in results)} of {len(results)} right")


if __name__ == "__main__":
    numbers = [int(a) for a in sys.argv[1:]]
    main(*(numbers + [1, 0][len(numbers):]))
