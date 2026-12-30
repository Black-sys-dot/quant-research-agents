"""One experiment: do these clues, known today, help to predict something about tomorrow?

The researcher picks the clues (answers from its tools), what to predict and one of two models.
The model learns from the oldest 60% of days, is judged on the next 20%, and the newest 20%
stay locked until an idea has passed. Its score is how much it beats a simple guess.
"""
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor, export_text

TARGETS = {
    "next_move": "tomorrow's price change, up or down",
    "next_size": "how big tomorrow's price change is, whichever way it goes",
}
MODELS = {
    "linear_regression": "Gives each clue one weight and adds them up. For effects that grow steadily with a clue.",
    "decision_tree": "Asks up to three yes/no questions about the clues. For effects that start at some level "
                     "or need two clues together. Its rules can be printed.",
}
PERIODS = {"training": (0.0, 0.6), "validation": (0.6, 0.8), "final": (0.8, 1.0)}
LONGEST_GAP = 7      # days; a price change across a longer hole in the data is not used
FEWEST_DAYS = 200    # usable days needed in every period
BLOCK, REPEATS = 20, 2000
DEPTH, SMALLEST_GROUP = 3, 100   # the tree asks 3 questions at most, and every answer covers 100 days or more


class ExperimentError(Exception):
    """Why the experiment could not be run."""


def run_experiment(prices, clues, target, model, open_final=False):
    """clues: {name: one number per day}. Returns the results of each period, and what the model learned."""
    periods, simple_guess, fitted = fit_and_predict(prices, clues, target, model, open_final)
    return {"target": target, "model": model, "clues": list(clues), "simple_guess": simple_guess,
            "results": {name: _compare(*lists) for name, lists in periods.items()}, "learned": _explain(fitted, list(clues))}


def fit_and_predict(prices, clues, target, model, open_final=False):
    """Returns ({period: (truth, the model's predictions, the simple guess)}, name of the simple guess, the model)."""
    if target not in TARGETS or model not in MODELS or not clues:
        raise ExperimentError(f"choose a target from {list(TARGETS)}, a model from {list(MODELS)} and at least one clue")
    x = np.column_stack(list(clues.values()))
    today = prices["close"].pct_change()
    if target == "next_size":
        today = today.abs()
    recent = today.rolling(20).mean().to_numpy()
    tomorrow = today.shift(-1).to_numpy()
    gap = prices["date"].diff().dt.days.shift(-1).to_numpy()
    usable = np.isfinite(x).all(axis=1) & np.isfinite(tomorrow) & np.isfinite(recent) & (gap <= LONGEST_GAP)

    days = {}
    for name, (start, end) in PERIODS.items():
        if name == "final" and not open_final:
            continue
        inside = np.zeros(len(prices), dtype=bool)
        inside[int(start * len(prices)):int(end * len(prices)) - 1] = True   # the last day's tomorrow is in the next period
        days[name] = inside & usable
        if days[name].sum() < FEWEST_DAYS:
            raise ExperimentError(f"only {days[name].sum()} usable days in the {name} period, {FEWEST_DAYS} are needed")

    learn = days["training"]
    if x.shape[1] > 1 and np.abs(np.corrcoef(x[learn].T) - np.eye(x.shape[1])).max() > 0.999:
        raise ExperimentError("two of the clues say the same thing; use only one of them")
    fitted = LinearRegression() if model == "linear_regression" else \
        DecisionTreeRegressor(max_depth=DEPTH, min_samples_leaf=SMALLEST_GROUP, random_state=0)
    fitted.fit(x[learn], tomorrow[learn])
    guesses = {"the training average": np.full(len(prices), tomorrow[learn].mean()), "the last 20 days' average": recent}
    best = min(guesses, key=lambda name: np.mean((tomorrow - guesses[name])[learn] ** 2))
    return {name: (tomorrow[chosen], fitted.predict(x[chosen]), guesses[best][chosen]) for name, chosen in days.items()}, best, fitted


def better_by(truth, predicted, guess):
    """How much smaller the model's squared errors are than the simple guess's. 0.05 means 5% smaller."""
    return float(1 - np.mean((truth - predicted) ** 2) / np.mean((truth - guess) ** 2))


def _compare(truth, predicted, guess):
    """The score, its likely range, and the chance that luck alone did as well.

    Wild days come in groups, so for the luck chance we redraw blocks of 20 days, not single days.
    """
    gain, base = (truth - guess) ** 2 - (truth - predicted) ** 2, (truth - guess) ** 2
    rng, blocks = np.random.default_rng(0), int(np.ceil(len(truth) / BLOCK))
    starts = rng.integers(0, len(truth) - BLOCK + 1, size=(REPEATS, blocks))
    picks = (starts[:, :, None] + np.arange(BLOCK)).reshape(REPEATS, -1)[:, :len(truth)]
    redrawn = gain[picks].mean(axis=1)
    low, high = np.quantile(redrawn / base[picks].mean(axis=1), [0.05, 0.95])
    return {"days": len(truth), "better_by": better_by(truth, predicted, guess), "low": float(low), "high": float(high),
            "luck_chance": float((1 + np.sum(redrawn - gain.mean() >= gain.mean())) / (1 + REPEATS))}


def _explain(fitted, names):
    if isinstance(fitted, DecisionTreeRegressor):
        return export_text(fitted, feature_names=names, decimals=4)
    return " + ".join([f"{fitted.intercept_:.6f}"] + [f"{weight:.4f} x {name}" for name, weight in zip(names, fitted.coef_)])
