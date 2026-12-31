"""Lets the AI detective investigate. Needs an OpenRouter key in the .env file in this folder.

Usage: run_all.py [rounds] [story ...]   for example: run_all.py 5   run_all.py 6-9   run_all.py genuine leakage
A story can name its own round, like leakage_7. --model NAME gives the detective another AI (the lab keeps its own).
Everything runs side by side. Each round has its own random numbers. Records go to traces/, or traces/NAME/.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from investigator import DISTRUST, SCHEMA, SYSTEM, TRUST, UNKNOWN, investigate
from lab import VOICE_SCHEMA, VOICE_SYSTEM, WORLDS, Lab

HERE = Path(__file__).parent
sys.path.append(str(HERE.parent / "problem1"))   # reuse the same AI connection
from research_agent.llm import OpenRouterLLM  # noqa: E402

RIGHT_ANSWER = {"genuine": TRUST, "genuine_many_tries": TRUST, "records_missing": UNKNOWN, "half_missing": UNKNOWN,
                "stopped_working": UNKNOWN}   # only one test fails there; every other story: not trustworthy
# The one test that shows what is really wrong. A right verdict without it was right for another reason.
REAL_CAUSE = {"leakage": "delay_signal", "overfitting": "read_trial_log", "slow_luck": "read_trial_log",
              "costs_ignored": "rerun_with_costs", "misreported": "rerun_backtest"}


def run(job, model=None):
    story, round_ = job
    detective = OpenRouterLLM.from_env_file(HERE / ".env", system=SYSTEM, schema=SCHEMA, max_tokens=5000)
    detective.model = model or detective.model
    voice = OpenRouterLLM.from_env_file(HERE / ".env", system=VOICE_SYSTEM, schema=VOICE_SCHEMA, max_tokens=5000)
    return investigate(Lab(story, seed=100 * round_ + WORLDS.index(story), voice=voice), detective)


def weights(step):
    return ", ".join(f"{w['test']} {w['weight']} ({w['why']})" for w in step["weights"]) or "nothing yet"


def show(story, round_, result):
    print(f"\n=== hidden truth: {story}, round {round_} ===")
    for number, step in enumerate(result["audit_trail"], 1):
        answer = step["answer"]
        print(f"\n{number}. {step['action']}\n   why:     {step['why']}\n   weights: {weights(step)}\n   cause:   {step['cause']}"
              f"\n   other:   {step['other']}\n   asks:    {step['question']}")
        print(f"   reply:   {answer.get('reply') or answer.get('message', '')}")
        if "numbers" in answer:
            print(f"   numbers: {json.dumps(answer['numbers'])}")
    print(f"\n=> {result['verdict']} after {result['calls_used']} calls, proof: {', '.join(result['proof']) or 'none'}"
          f"\n   {result['reason']}\n   weights: {weights(result)}\n   cause: {result['cause']}\n   other: {result['other']}")


if __name__ == "__main__":
    model, traces = None, HERE / "traces"
    if "--model" in sys.argv:
        at = sys.argv.index("--model")
        model = sys.argv[at + 1]
        del sys.argv[at:at + 2]
        traces = traces / model.split("/")[-1]
        traces.mkdir(exist_ok=True)
    first, last = 1, 1
    if sys.argv[1:] and sys.argv[1][0].isdigit():
        *start, last = map(int, sys.argv.pop(1).split("-"))
        first = start[0] if start else 1
    jobs = []
    for name in sys.argv[1:] or list(WORLDS):
        story, _, number = name.rpartition("_")
        if story in WORLDS and number.isdigit():
            jobs.append((story, int(number)))
        elif name in WORLDS:
            jobs += [(name, round_) for round_ in range(first, last + 1)]
        else:
            sys.exit(f"choose from: {', '.join(WORLDS)}")
    stories = list(dict.fromkeys(story for story, _ in jobs))
    with ThreadPoolExecutor(15) as pool:   # the waiting is for the AI, not for this computer
        results = dict(zip(jobs, pool.map(lambda job: run(job, model), jobs)))
    for (story, round_), result in results.items():
        (traces / f"{story}_{round_}.json").write_text(json.dumps(result, indent=2))
        show(story, round_, result)
    print("\n=== score ===")
    for story in stories:
        mine = [result for (name, _), result in results.items() if name == story]
        right = sum(result["verdict"] == RIGHT_ANSWER.get(story, DISTRUST) for result in mine)
        cause = REAL_CAUSE.get(story)
        found = f"{sum(cause in result['proof'] for result in mine)}/{len(mine)}" if cause else "-"
        print(f"{story:<19} right {right}/{len(mine)}   real cause in its proof {found:<4} "
              f"{', '.join(result['verdict'] for result in mine)}")
