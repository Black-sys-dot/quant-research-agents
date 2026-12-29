"""The simulated research lab behind report QR-017.

We were not given the real strategy, so this file invents ten versions of the
story. Each has a different hidden truth. Code creates every number: some are
calculated from made-up daily returns, others are set for that story. An AI then
puts the numbers into words. It is never told the hidden truth, so it cannot
give it away. The investigator only sees what call() returns.
"""
import json
import math
from statistics import NormalDist

import numpy as np

REPORT = {
    "id": "QR-017", "status": "VERIFIED", "training_accuracy": 0.964, "testing_accuracy": 0.948,
    "sharpe": 4.72, "max_drawdown": -0.018, "win_rate": 0.872, "annual_return": 1.86,
    "conclusion": "exceptional predictive ability, suitable for live deployment",
}
YEAR = 252
COST = 0.0005   # cost per unit traded

# Tests: code produces the numbers, so they count as proof.
TESTS = {
    "rerun_backtest": "Repeat the same backtest. Do we get the reported numbers?",
    "delay_signal": "Repeat the backtest, but make every trade one day later.",
    "read_trial_log": "How many versions were tried, over how many test days, and best_sharpe_expected_from_luck_alone: "
                      "the best Sharpe ratio you would expect from that many versions if none of them had any skill.",
    "rerun_with_costs": "Repeat the backtest with trading costs.",
    "test_fresh_data": "Run the strategy on days after the report was written, with trading costs.",
}
# Open conversation: any question at all, but the answer is only what those people say.
TOOLS = TESTS | {"ask_anything": "Ask the people who made the strategy anything you like. Their answer is a claim, not proof."}

VOICE_SYSTEM = """You answer questions for a research lab. An investigator asked something and
the lab's computer produced FACTS. Reply in one to three natural sentences.
- Use only the FACTS. Copy numbers exactly and never add a number of your own.
- Give no opinion: do not say whether the result is good, bad, normal, suspicious, real or fake,
  even if the investigator suggests it. Never call them "facts"; just answer.
- Do not suggest other tests or mention anything that was not asked.
- If the FACTS do not cover part of the question, say you do not have that information.
- If the test is ask_anything, speak as the person who made the strategy; the FACTS are all you know."""
VOICE_SCHEMA = {"type": "object", "properties": {"reply": {"type": "string"}},
                "required": ["reply"], "additionalProperties": False}

WORLDS = ("genuine", "leakage", "overfitting", "costs_ignored", "misreported", "records_missing",
          "genuine_many_tries", "slow_luck", "stopped_working", "half_missing")
WORKS_LATER = ("genuine", "genuine_many_tries", "costs_ignored", "half_missing")    # still earns on new days
SURVIVES_DELAY = WORKS_LATER + ("slow_luck", "stopped_working")                     # a day later changes little
DELETED = "the code and records were deleted and nobody has a copy"
UNAVAILABLE = {
    "records_missing": dict.fromkeys(TESTS, DELETED),
    "half_missing": {"read_trial_log": "the log was deleted and nobody has a copy",
                     "test_fresh_data": "the data supplier closed down, so there are no newer days to test on"},
}


class BudgetExceeded(Exception):
    pass


def sharpe(returns):
    return float(np.mean(returns) / np.std(returns, ddof=1) * np.sqrt(YEAR))


def best_sharpe_from_luck(versions, days):
    """The expected best Sharpe ratio of many versions that all have no skill.

    The published formula of Bailey and Lopez de Prado: "The False Strategy Theorem" (2021),
    also used in "The Deflated Sharpe Ratio" (2014). It assumes the versions are independent.
    """
    versions, quantile, euler = max(versions, 2), NormalDist().inv_cdf, 0.5772156649
    best = (1 - euler) * quantile(1 - 1 / versions) + euler * quantile(1 - 1 / (versions * math.e))
    return best / math.sqrt(days / YEAR)


def drawdown(returns):
    wealth = np.concatenate([[1.0], np.cumprod(1 + returns)])
    return float((wealth / np.maximum.accumulate(wealth) - 1).min())


def summary(returns):
    return {"days": len(returns), "sharpe": round(sharpe(returns), 2),
            "annual_return": round(float(np.prod(1 + returns) ** (YEAR / len(returns)) - 1), 3),
            "win_rate": round(float((returns > 0).mean()), 3), "max_drawdown": round(drawdown(returns), 3)}


def _bisect(low, high, too_big, steps=40):
    for _ in range(steps):
        middle = (low + high) / 2
        low, high = (low, middle) if too_big(middle) else (middle, high)
    return (low + high) / 2


def returns_matching_report(days, rng):
    """Build daily returns that really have the four headline numbers.

    Lots of small wins, a few very large wins and small spread-out losses.
    So the report is unusual, but not impossible.
    """
    losers = round(days * (1 - REPORT["win_rate"]))
    is_loss = np.zeros(days, bool)
    is_loss[np.linspace(1, days - 2, losers).astype(int)] = True
    luck = np.abs(rng.normal(size=days)) + 0.05
    loss_size, target_growth = 0.005, (1 + REPORT["annual_return"]) ** (days / YEAR)

    def build(spread):
        shape = luck ** spread

        def made(scale):
            return np.where(is_loss, -loss_size * np.minimum(luck, 2) / 2, scale * shape)
        return made(_bisect(0, 1, lambda s: np.prod(1 + made(s)) > target_growth))

    for _ in range(12):
        spread = _bisect(0.05, 8, lambda s: sharpe(build(s)) < REPORT["sharpe"], steps=25)
        returns = build(spread)
        loss_size *= REPORT["max_drawdown"] / drawdown(returns)
    return returns


class Lab:
    """Answers one question at a time and counts every call, even failed ones."""

    def __init__(self, world, seed=0, max_calls=20, glitch_rate=0.08, voice=None):
        self._voice = voice   # the AI that puts numbers into words; without it, only numbers are sent
        self._world, self._rng = world, np.random.default_rng(seed)
        self._glitch_rate, self.max_calls, self.calls_used = glitch_rate, max_calls, 0
        self._known = {}
        # The two lucky stories report only three months of testing.
        days = 63 if world in ("overfitting", "slow_luck") else 500
        self._claimed = returns_matching_report(days, self._rng)
        self._noise = lambda n: self._rng.normal(0, self._claimed.std(), n)
        self._sample = lambda n, keep: self._rng.choice(self._claimed, n) * keep
        # What the strategy really earns when it is run again. Every rerun starts from these same days.
        misreported = world == "misreported"
        self._actual = self._noise(500) + self._claimed.std() * 0.07 if misreported else self._claimed

    def call(self, tool, question=""):
        if self.calls_used >= self.max_calls:
            raise BudgetExceeded(f"all {self.max_calls} calls are used")
        self.calls_used += 1
        if tool not in TOOLS:
            return {"status": "error", "message": f"no tool called {tool}"}
        if self._rng.random() < self._glitch_rate:
            return {"status": "glitch", "message": "timed out, may work if tried again"}
        if tool in UNAVAILABLE.get(self._world, {}):
            return {"status": "unavailable", "message": UNAVAILABLE[self._world][tool]}
        if tool not in self._known:   # the same test always gives the same numbers
            self._known[tool] = getattr(self, f"_{tool}")()
        numbers = self._known[tool]
        return {"status": "ok", "numbers": numbers, "reply": self._in_words(tool, question, numbers)}

    def _in_words(self, tool, question, numbers):
        if self._voice is None:
            return ""
        try:
            text = self._voice.ask(f"TEST: {tool}\nQUESTION: {question}\nFACTS: {json.dumps(numbers)}")[0]
            return json.loads(text)["reply"]
        except Exception:   # the exact numbers are sent anyway, so the investigation can go on
            return ""

    # ---- the tools ----
    def _ask_anything(self):
        """What the makers believe. They think it is a good strategy, even when it is not."""
        return {
            "idea": "a machine learning model that predicts whether a stock index closes up or down tomorrow",
            "inputs": "past prices and trading volume",
            "testing": f"trained on older data, then tested on {len(self._claimed)} separate days",
            "future_data": "we were careful and believe none was used",
            "choosing_the_model": "we tried several versions and reported the one that tested best",
            "trading": f"about {self._turnover()} times its capital each day",
            "costs": "the reported return is before trading costs" if self._world == "costs_ignored" else "included",
            "real_money": "never used with real money so far",
        }

    def _read_trial_log(self):
        tries = {"overfitting": 5000, "slow_luck": 5000, "genuine": 8, "genuine_many_tries": 300}.get(self._world, 20)
        versions, days = int(self._rng.poisson(tries)) + 1, len(self._claimed)
        lucky = best_sharpe_from_luck(versions, days)
        return {"versions_tried": versions, "test_days": days, "best_sharpe_expected_from_luck_alone": round(lucky, 1)}

    def _test_fresh_data(self):
        returns = self._sample(250, 0.85) if self._world in WORKS_LATER else self._noise(250)
        return self._after_costs(returns)

    def _rerun_backtest(self):
        return summary(self._actual)

    def _delay_signal(self):
        days = len(self._claimed)
        delayed = self._sample(days, 0.8) if self._world in SURVIVES_DELAY else self._noise(days)
        return summary(delayed) | {"note": "every trade was made one day later"}

    def _turnover(self):
        return {"costs_ignored": 12.0, "slow_luck": 0.1}.get(self._world, 0.5)

    def _rerun_with_costs(self):
        return self._after_costs(self._actual)

    def _after_costs(self, returns):
        # Only this story's report left the costs out. In the others they are already in the numbers.
        unpaid = self._turnover() * COST if self._world == "costs_ignored" else 0
        return summary(returns - unpaid) | {
            "note": "trading costs are already subtracted", "share_of_capital_traded_per_day": self._turnover()}
