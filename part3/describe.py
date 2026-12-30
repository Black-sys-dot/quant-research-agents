"""Measures an unfamiliar price table, so the researcher can look before it guesses.

Only the oldest 60% of days are measured, the ones the models learn from. The rest stays unseen, so an idea
that comes from these numbers is still tested on days that did not suggest it.
"""
import numpy as np

OPEN_SHARE = 0.6


def describe(table):
    seen = table.iloc[:int(len(table) * OPEN_SHARE)].reset_index(drop=True)
    move = seen["close"].pct_change()
    size, middle = move.abs(), len(seen) // 2
    volume = seen["volume"].where(seen["volume"] > 0)
    follows = {f"{lag} days later": round(float(move.corr(move.shift(lag))), 3) for lag in (1, 2, 5, 20)}
    biggest = size.nlargest(5).index
    return {
        "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
        "days_measured": len(seen), "from": str(seen["date"].iloc[0].date()), "to": str(seen["date"].iloc[-1].date()),
        "average_daily_move": _r(move.mean()), "typical_size_of_move": _r(size.median()), "spread_of_moves": _r(move.std()),
        "extreme_days": {"share_beyond_3_spreads": _r((size > 3 * move.std()).mean()), "a_bell_curve_would_give": 0.0027},
        "tilt": _r(move.skew()),
        "move_and_later_move": follows,
        "size_and_later_size": {f"{lag} days later": _r(size.corr(size.shift(lag))) for lag in (1, 2, 5, 20, 60)},
        "move_and_size_next_day": _r(move.corr(size.shift(-1))),
        "volume_and_size_same_day": _r(volume.corr(size)), "volume_change_and_size_next_day": _r(volume.pct_change().corr(size.shift(-1))),
        "days_without_volume": int(volume.isna().sum()),
        "high_low_range_and_size_next_day": _r((seen["high"] / seen["low"] - 1).corr(size.shift(-1))),
        "average_size_by_weekday": {day: _r(value) for day, value in size.groupby(seen["date"].dt.day_name()).mean().items()},
        "first_half_and_second_half": {"spread": [_r(move[:middle].std()), _r(move[middle:].std())],
                                       "average_move": [_r(move[:middle].mean()), _r(move[middle:].mean())]},
        "biggest_moves": {str(seen["date"][i].date()): _r(move[i]) for i in biggest},
        "chance_level_for_these_links": _r(2 / np.sqrt(len(seen))),
    }


def _r(number):
    return None if number != number else round(float(number), 5)
