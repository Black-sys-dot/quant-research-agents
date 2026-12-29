"""The maths tools. Each must pass sums with known answers before it can be used."""
import math

import numpy as np


class MathError(Exception):
    """A calculation is impossible or a tool gave a wrong answer."""


def make_positions(signal):
    """Turn a signal into what we actually hold.

    - Blank means "hold nothing", so losing days cannot be hidden as blanks.
    - Limited to -1..1, so nobody can borrow without limit.
    - Moved one day later: today's signal can only earn TOMORROW's return.
    """
    signal = np.asarray(signal, dtype=float)
    if np.isinf(signal).any():
        raise MathError("signal contains infinity")
    held = np.clip(np.nan_to_num(signal, nan=0.0), -1, 1)
    return np.concatenate([[0.0], held[:-1]])


def make_returns(close, dates=None, max_gap_days=None):
    """Daily % change. Moves across a long hole in the dates count as 0."""
    close = np.asarray(close, dtype=float)
    returns = np.concatenate([[0.0], close[1:] / close[:-1] - 1])
    if dates is not None and max_gap_days is not None:
        returns[(dates.diff().dt.days > max_gap_days).to_numpy()] = 0.0
    return returns


def strategy_returns(positions, returns, cost_per_trade):
    """What we earn each day, minus the cost of changing position."""
    traded = np.abs(np.diff(positions, prepend=0.0))
    return positions * returns - traded * cost_per_trade


def sharpe(earned, periods_per_year):
    """Average return divided by its bumpiness, scaled to one year."""
    earned = np.asarray(earned, dtype=float)
    if len(earned) < 30 or not np.isfinite(earned).all():
        raise MathError("not enough valid returns for a Sharpe ratio")
    bumpiness = earned.std(ddof=1)
    if bumpiness < 1e-12:
        raise MathError("returns never change, so a Sharpe ratio is meaningless")
    return float(earned.mean() / bumpiness * math.sqrt(periods_per_year))


def max_drawdown(earned):
    """Worst fall from a previous high, as a negative number."""
    wealth = np.concatenate([[1.0], np.cumprod(1 + np.asarray(earned, dtype=float))])
    return float((wealth / np.maximum.accumulate(wealth) - 1).min())


def luck_chance(positions, returns, cost_per_trade, skip=20):
    """How often would the same trades do as well at the WRONG times?

    Slides the positions along the calendar by every possible number of days.
    If wrong timing does as well as the real timing, there is no real skill.
    It is an exhaustive check, so it gives the same answer every time.
    """
    n = len(positions)
    if n <= 2 * skip:
        raise MathError("too few days for the luck test")
    shifts = np.concatenate([[0], np.arange(skip, n - skip)])
    rows = (np.arange(n)[None, :] - shifts[:, None]) % n
    moved = np.asarray(positions)[rows]
    traded = np.abs(np.diff(moved, axis=1, prepend=0.0))
    earned = moved * returns - traded * cost_per_trade
    spread = earned.std(axis=1, ddof=1)
    scores = np.divide(earned.mean(axis=1), spread, out=np.zeros(len(shifts)), where=spread > 1e-12)
    as_good = (scores[1:] >= scores[0] - 1e-12).sum()
    return float((1 + as_good) / len(shifts))


class Toolbox:
    """Only holds tools that passed their known-answer checks."""

    def __init__(self):
        self._tools = {}

    def register(self, name, function, checks):
        if not checks:
            raise MathError(f"tool '{name}' has no known-answer checks")
        for inputs, expected in checks:
            answer = function(*inputs)
            if not np.allclose(answer, expected, rtol=1e-9, atol=1e-12):
                raise MathError(f"tool '{name}' failed: expected {expected}, got {answer}")
        self._tools[name] = function

    def __getattr__(self, name):
        if name.startswith("_") or name not in self._tools:
            raise AttributeError(f"no validated tool called '{name}'")
        return self._tools[name]


def standard_toolbox():
    box = Toolbox()
    box.register("make_positions", make_positions, [
        (([1, float("nan"), 5, -9],), [0, 1, 0, 1]),   # one day late, blank = 0, limited
    ])
    box.register("make_returns", make_returns, [(([100, 110, 99],), [0, 0.10, -0.10])])
    box.register("strategy_returns", strategy_returns, [
        ((np.array([0, 1, 1, 0.0]), np.array([0, .02, -.01, .05]), 0.001), [0, .019, -.01, -.001]),
    ])
    # +2% and 0% alternating 50 times: mean 1%, spread 1% * sqrt(100/99)
    box.register("sharpe", sharpe, [(([0.02, 0.0] * 50, 252), math.sqrt(252 * 99 / 100))])
    box.register("max_drawdown", max_drawdown, [(([0.10, -0.50, 0.20],), -0.50)])
    # Always holding has no timing, so every shift ties and the chance is 100%.
    box.register("luck_chance", luck_chance, [((np.ones(100), np.tile([.01, -.01], 50), 0.0), 1.0)])
    return box
