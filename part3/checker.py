"""The checker. It is separate from the researcher and tries to break every result.

attack() runs fixed checks in code. They decide. Then a second AI, which never sees the
researcher's arguments beyond the claim itself, may make the verdict stricter, never softer.
"""
import numpy as np

from experiment import better_by, fit_and_predict, run_experiment
from recalculate import recalculate

SUPPORTED, INCONCLUSIVE, REJECTED = "supported", "inconclusive", "rejected"
STRICTNESS = {SUPPORTED: 0, INCONCLUSIVE: 1, REJECTED: 2}
SHIFTS = 60

OPINION_SYSTEM = """You are the checker in a quantitative research team. A researcher claims that some clues, known today,
help to predict something about tomorrow in one market. Your job is to find reasons NOT to believe it.
You see the claim, the results and what our fixed checks found. Think about data leakage, overfitting, chance,
clues that say the same thing, structural changes in the market, wrong statistics, and simpler explanations.
- strongest_doubt: the most serious weakness, with the number that shows it
- other_explanation: what else could produce this result
- verdict: "agree" if no serious doubt is left, "inconclusive" if a serious doubt remains, "reject" if the claim is wrong.
  You cannot rescue a claim that a fixed check has failed.
- advice: the one experiment that would teach the researcher most next, in one sentence
Use only the numbers you are given. How our tests work, so you do not doubt the wrong things:
- Every clue is calculated at the end of today from today and earlier. The target is tomorrow. So a clue that includes today's
  price does not leak the answer, and "big moves follow big moves" is itself a real effect, not an artefact.
- better_by compares with a simple guess, which for sizes already follows the average of the last 20 days.
- A score that differs between two periods but is clearly above zero in both is normal. Below zero in one of them is a doubt.
- Results in other markets, or having none, only limit how widely the claim holds. The claim is about one market.
- A small but real effect is still real: do not reject it for being small.
A doubt counts as serious only if a number you were given supports it."""

OPINION_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["strongest_doubt", "other_explanation", "verdict", "advice"],
    "properties": {"strongest_doubt": {"type": "string"}, "other_explanation": {"type": "string"},
                   "verdict": {"type": "string", "enum": ["agree", "inconclusive", "reject"]}, "advice": {"type": "string"}},
}


def attack(idea, prices, values, luck_limit, ideas_tried):
    """idea: {market, clues, target, model, reject_below}. values(tool, market) gives a tool's numbers.

    Returns the experiment's result and a list of {check, verdict, says}. The strictest verdict counts.
    """
    table = prices[idea["market"]]
    clues = {name: values(name, idea["market"]) for name in idea["clues"]}
    result = run_experiment(table, clues, idea["target"], idea["model"])
    validation = result["results"]["validation"]

    def score(some_clues):
        periods, _, _ = fit_and_predict(table, some_clues, idea["target"], idea["model"])
        return better_by(*periods["validation"])

    checks = {
        "second calculation": second_calculation(idea, table, clues, validation),
        "own rejection rule": own_rule(idea, validation),
        "clues on the wrong days": wrong_days(clues, score, validation, len(table)),
        "luck": luck(validation, luck_limit, ideas_tried),
        "overfitting": overfitting(result["results"]),
        "useless clues": useless_clues(clues, score, validation),
        "different times": different_times(idea, table, clues),
        "other markets": other_markets(idea, prices, values),
    }
    return result, [{"check": name, "verdict": verdict, "says": says} for name, (verdict, says) in checks.items()]


def strictest(verdicts):
    return max(verdicts, key=STRICTNESS.get)


def second_calculation(idea, table, clues, validation):
    again = recalculate(table["date"].tolist(), table["close"].tolist(), [c.tolist() for c in clues.values()],
                        idea["target"], idea["model"])
    return (SUPPORTED if abs(again - validation["better_by"]) < 0.002 else REJECTED,
            f"first program {validation['better_by']:.2%}, second program {again:.2%}")


def own_rule(idea, validation):
    return (SUPPORTED if validation["better_by"] >= idea["reject_below"] else REJECTED,
            f"{validation['better_by']:+.2%} better than the simple guess on unseen days; at least "
            f"{idea['reject_below']:.2%} was required before the test")


def wrong_days(clues, score, validation, days):
    """The clues stay the same, only their link with tomorrow is broken. A real effect must disappear."""
    shifts = np.random.default_rng(0).integers(100, days - 100, SHIFTS)
    fake = [score({name: np.roll(clue, shift) for name, clue in clues.items()}) for shift in shifts]
    as_good = float(np.mean([f >= validation["better_by"] for f in fake]))
    return SUPPORTED if as_good <= 0.05 else REJECTED, f"{as_good:.0%} of {SHIFTS} versions with the clues on wrong days did as well"


def luck(validation, luck_limit, ideas_tried):
    limit = luck_limit / ideas_tried
    return (SUPPORTED if validation["luck_chance"] <= limit else INCONCLUSIVE,
            f"luck chance {validation['luck_chance']:.2%}, limit {limit:.2%} because {ideas_tried} ideas count")


def overfitting(results):
    old, new = results["training"]["better_by"], results["validation"]["better_by"]
    return SUPPORTED if new >= old / 2 else INCONCLUSIVE, f"{old:+.2%} on the days it learned from, {new:+.2%} on unseen days"


def useless_clues(clues, score, validation):
    if len(clues) == 1:
        return SUPPORTED, "only one clue"
    without = {name: score({n: c for n, c in clues.items() if n != name}) for name in clues}
    useless = [name for name, value in without.items() if value >= validation["better_by"] * 0.95]
    says = ", ".join(f"without {name}: {value:+.2%}" for name, value in without.items())
    return (INCONCLUSIVE, f"test again without {' or '.join(useless)}, it adds nothing ({says})") if useless else (SUPPORTED, says)


def different_times(idea, table, clues):
    """Does it hold in both halves of the unseen days? If not, the market may have changed."""
    periods, _, _ = fit_and_predict(table, clues, idea["target"], idea["model"])
    lists = periods["validation"]
    middle = len(lists[0]) // 2
    first, second = better_by(*(x[:middle] for x in lists)), better_by(*(x[middle:] for x in lists))
    return SUPPORTED if min(first, second) > 0 else INCONCLUSIVE, f"first half {first:+.2%}, second half {second:+.2%}"


def other_markets(idea, prices, values):
    """Never changes the verdict. It says how widely the claim may be stated."""
    says = []
    for market in prices:
        if market != idea["market"]:
            try:
                clues = {name: values(name, market) for name in idea["clues"]}
                periods, _, _ = fit_and_predict(prices[market], clues, idea["target"], idea["model"])
                says.append(f"{market} {better_by(*periods['validation']):+.2%}")
            except Exception as error:   # a tool may not work there, for example without trading volume
                says.append(f"{market} not possible ({str(error)[:80]})")
    return SUPPORTED, "same test elsewhere: " + (", ".join(says) or "no other market loaded")
