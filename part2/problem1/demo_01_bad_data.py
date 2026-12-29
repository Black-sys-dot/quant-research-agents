"""Shows what the ORIGINAL agent does with bad price files and with a saved memory file.

Signal is 1 every day, meaning "always hold". No LLM is used.
"""
import os
import tempfile

import pandas as pd

from original_agent import QuantResearchAgent

DAYS = ["2025-01-01", "2025-01-02", "2025-01-03", "2025-01-04", "2025-01-05", "2025-01-06"]
GOOD = [100, 102, 101, 104, 106, 110]


def run(name, days, prices):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "prices.csv")
        pd.DataFrame({"date": days, "close": prices}).to_csv(path, index=False)
        agent = QuantResearchAgent(llm=None, data_path=path)
    always_hold = pd.Series(1, index=agent.data.index)
    returns = (agent.data["close"].pct_change() * 100).round(1).tolist()
    score = agent.evaluate_strategy(always_hold)
    print(f"\n{name}\n  prices : {prices}\n  returns: {returns} (%)\n  sharpe : {score:.2f}")
    print(f"  beats best score of 0? {score > agent.best_score}")
    return agent


run("GOOD FILE", DAYS, GOOD)
run("ONE WRONG PRICE (0)", DAYS, [100, 102, 0, 104, 106, 110])
run("NEWEST DAY FIRST", DAYS[::-1], GOOD[::-1])
run("MISSING DAYS (3rd to 5th)", [DAYS[0], DAYS[1], DAYS[5]], [100, 102, 110])

# A saved memory.json is never read back.
with tempfile.TemporaryDirectory() as folder:
    home = os.getcwd()
    os.chdir(folder)
    try:
        with open("memory.json", "w") as f:
            f.write('[{"code": "old idea", "sharpe": 1.5}]')
        pd.DataFrame({"close": GOOD}).to_csv("prices.csv", index=False)
        agent = QuantResearchAgent(llm=None, data_path="prices.csv")
        print("\nRESTART TEST\n  memory.json on disk has 1 old idea")
        print(f"  agent.memory after restart: {agent.memory}")
    finally:
        os.chdir(home)
