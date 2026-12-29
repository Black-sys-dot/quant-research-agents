"""The detective: an AI that asks questions, remembers the answers and decides.

The AI chooses every question, reads every answer and gives the verdict.
The code only keeps the memory and refuses a verdict that has no tests behind it.
"""
import json
import time

from lab import REPORT, TESTS, TOOLS, BudgetExceeded

TRUST, DISTRUST, UNKNOWN = "TRUSTWORTHY", "NOT TRUSTWORTHY", "INCONCLUSIVE"
VERDICTS = (TRUST, DISTRUST, UNKNOWN)
MAX_TURNS = 30   # more than the 20 lab calls, to leave room for unusable AI answers

SYSTEM = f"""You investigate whether a research report can be trusted. You cannot see the strategy.
Each turn, either ask ONE question or give your verdict. You can run a test, or use ask_anything
to ask whatever you want to know. What people say can guide you, but only tests are proof.
- why: ONE short sentence, based on what your memory shows
- weights: every test answered so far, how much its result matters for THIS report from 0 to 10, and why in a few words.
  You decide the weights yourself. Weigh each test on what it really showed here, good or bad.
- cause: what you now think is really wrong, in a few words, or "nothing found"
- other: what else could explain the same results, and whether a test has ruled it out; one short sentence
- action: the exact name of one question, or one verdict
- question: your question in your own words, one or two sentences; never leave it blank unless this is a verdict
- proof: for a verdict, the names of the tests it rests on; otherwise an empty list

Choose the question that would tell you the most now. Calls are limited, so stop when you have enough.
If a question timed out you may ask it again. If it is unavailable, it stays unavailable.
The "numbers" in an answer are exact. The "reply" is only somebody's words about them.
A high Sharpe ratio or accuracy is not proof of anything, good or bad.
Two different causes can fail the same test. If a test you have not run could tell them apart, run it before your verdict.

{DISTRUST}: at least two tests measured a serious problem, and you can name the cause that fits all the results.
{TRUST}: all {len(TESTS)} tests ({", ".join(TESTS)}) were answered and none shows a serious problem.
{UNKNOWN}: the evidence you would need cannot be obtained."""

SCHEMA = {
    "type": "object",
    "properties": {
        "why": {"type": "string"},
        # The next three come before the action, so the AI thinks about them first.
        "weights": {"type": "array", "items": {
            "type": "object",
            "properties": {"test": {"type": "string", "enum": list(TESTS)}, "weight": {"type": "integer"},
                           "why": {"type": "string"}},
            "required": ["test", "weight", "why"], "additionalProperties": False}},
        "cause": {"type": "string"},
        "other": {"type": "string"},
        "action": {"type": "string", "enum": [*TOOLS, *VERDICTS]},
        "question": {"type": "string"},
        "proof": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["why", "weights", "cause", "other", "action", "question", "proof"],
    "additionalProperties": False,
}


def investigate(lab, llm, wait=2):
    memory = []   # everything that happened; also the audit trail
    for _ in range(MAX_TURNS):
        try:
            step = json.loads(llm.ask(build_prompt(memory, lab))[0])
            why, weights, cause, other, action, question, proof = (step[name] for name in SCHEMA["required"])
            if action not in SCHEMA["properties"]["action"]["enum"]:
                raise ValueError(f"no action called {action}")
            weighed = {w["test"] for w in weights}
        except Exception as error:   # AI service down, or an answer we cannot read: note it and ask again
            memory.append({"why": "", "weights": [], "cause": "", "other": "", "action": "unusable AI answer", "question": "",
                           "answer": {"status": "error", "message": str(error)[:300]}})
            time.sleep(wait)
            continue
        if action in VERDICTS:
            missing = missing_proof(action, cause, other, proof, memory, weighed)
            if missing is None:
                return report(action, why, proof, memory, lab, cause, other, weights)
            answer = {"status": "refused", "message": missing}
        else:
            try:
                answer = lab.call(action, question)
            except BudgetExceeded as error:
                answer = {"status": "refused", "message": f"{error}; give a verdict"}
        memory.append({"why": why, "weights": weights, "cause": cause, "other": other, "action": action,
                       "question": question, "answer": answer})
    return report(UNKNOWN, "the AI did not reach a verdict that its evidence supports", [], memory, lab)


def build_prompt(memory, lab):
    questions = "\n".join(f"- {name}: {text}" for name, text in TOOLS.items())
    past = "\n".join(f"{n}. {m['action']} -> {json.dumps(m['answer'])}" for n, m in enumerate(memory, 1))
    return (f"REPORT\n{json.dumps(REPORT)}\n\nQUESTIONS YOU CAN ASK\n{questions}\n\n"
            f"YOUR MEMORY\n{past or 'empty'}\n\nCalls left: {lab.max_calls - lab.calls_used}")


def missing_proof(verdict, cause, other, proof, memory, weighed):
    """What is still needed before this verdict can be accepted, or None."""
    answered = {m["action"] for m in memory if m["answer"]["status"] == "ok"} & set(TESTS)
    if not answered <= weighed:
        return f"give a weight first to: {', '.join(t for t in TESTS if t in answered - weighed)}"
    if verdict == DISTRUST and len(answered & set(proof)) < 2:
        return "name at least two answered tests that found a problem"
    if verdict == DISTRUST and not (cause.strip() and other.strip()):
        return "name the cause, and say what else could explain the results"
    if verdict == TRUST and not answered.issuperset(TESTS):
        return f"not answered yet: {', '.join(t for t in TESTS if t not in answered)}"
    return None


def report(verdict, reason, proof, memory, lab, cause="", other="", weights=()):
    return {"report": REPORT["id"], "verdict": verdict, "reason": reason, "weights": list(weights), "cause": cause,
            "other": other, "proof": proof, "calls_used": lab.calls_used, "audit_trail": memory}
