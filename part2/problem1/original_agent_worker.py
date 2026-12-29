"""Runs INSIDE the locked box: the original agent, unchanged. There is no network and no key here,
so its questions to the AI are passed out as lines of JSON, and the answers come back the same way."""
import json
import os
import sys

sys.path.insert(0, "/agent")
from original_agent import QuantResearchAgent  # noqa: E402

to_parent = os.fdopen(os.dup(1), "w")
os.dup2(2, 1)   # anything the AI's code prints goes elsewhere


def send(message):
    to_parent.write(json.dumps(message) + "\n")
    to_parent.flush()


class OutOfTries(Exception):
    pass


class PassedOutLLM:
    def generate(self, prompt):
        send({"prompt": prompt})
        answer = json.loads(sys.stdin.readline())
        if "code" not in answer:
            raise OutOfTries
        return answer["code"]


agent = QuantResearchAgent(PassedOutLLM(), "/agent/prices.csv")
try:
    found = agent.research()
    honest = agent.evaluate_strategy(agent.execute_hypothesis(found["strategy"]).shift(1))   # paid from the next day
    send({"outcome": "VERIFIED", "score": float(found["sharpe"]), "next_day_score": float(honest), "code": found["strategy"]})
except OutOfTries:
    send({"outcome": "STOPPED", "best_score": float(agent.best_score)})
except Exception as error:
    send({"outcome": "CRASHED", "error": f"{type(error).__name__}: {error}"[:300]})
