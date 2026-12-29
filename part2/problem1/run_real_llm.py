"""Runs the agent with a REAL LLM (through OpenRouter) on made-up prices.

Usage: run_real_llm.py pattern   prices contain one real pattern, so something can be found
       run_real_llm.py noise     random prices, so nothing should be supported

The key is read from the .env file next to this script. Each run starts with empty memory.
"""
import json
import sys
import tempfile
from pathlib import Path

from demo_03_new_agent import made_up_prices
from research_agent.agent import ResearchAgent
from research_agent.llm import OpenRouterLLM

HERE = Path(__file__).parent
PATTERNS = {"pattern": 0.3, "noise": 0.0}


if __name__ == "__main__":
    market = sys.argv[1] if len(sys.argv) > 1 else "pattern"
    if market not in PATTERNS:
        sys.exit("choose: pattern or noise")
    llm = OpenRouterLLM.from_env_file()
    with tempfile.TemporaryDirectory() as folder:
        prices = Path(folder) / "prices.csv"
        made_up_prices(prices, pattern=PATTERNS[market])
        agent = ResearchAgent(llm, prices, Path(folder) / "memory.db", say=lambda text: print(text, flush=True))
        report = agent.research()
        agent.store.close()
    report["model"] = llm.model
    print(f"\nVERDICTS ({market})")
    for finding in report["findings"]:
        print(f"  {finding['verdict']:<13} {finding['title']}: {finding['reasons'][0]}")
    print(f"  spent: {report['spent']}")
    (HERE / "logs" / f"real_llm_{market}.json").write_text(json.dumps(report, indent=2))
