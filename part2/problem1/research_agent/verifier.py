"""The strict checker. It is separate from the part that has ideas, uses no LLM,
and tries to find a reason NOT to believe each result."""
import math
from dataclasses import dataclass

SUPPORTED, REJECTED, INCONCLUSIVE = "SUPPORTED", "REJECTED", "INCONCLUSIVE"


@dataclass
class Verdict:
    label: str
    reasons: list


def tried_to_peek(daily, at_once, warmup_days):
    """Did the code answer differently when it could see later prices?

    Scores only ever use the daily signals, so peeking cannot earn anything.
    This check is extra: it names code that tried.
    """
    for one_day, whole in list(zip(daily, at_once))[warmup_days - 1:]:
        same = (math.isnan(one_day) and math.isnan(whole)) or math.isclose(one_day, whole, rel_tol=1e-6, abs_tol=1e-6)
        if not same:
            return True
    return False


def recompute_sharpe(signal, close, returns_to_skip, start, end, config):
    """Work out the Sharpe ratio again in plain Python, sharing no code with tools.py."""
    earned, held_before = [], 0.0
    for day in range(end):
        held = 0.0
        if day > 0:
            wanted = signal[day - 1]
            held = 0.0 if math.isnan(wanted) else max(-1.0, min(1.0, wanted))
        if day >= start:
            move = 0.0 if day == 0 or day in returns_to_skip else close[day] / close[day - 1] - 1
            before = held_before if day > start else 0.0
            earned.append(held * move - abs(held - before) * config.cost_per_trade)
        held_before = held
    mean = math.fsum(earned) / len(earned)
    spread = math.sqrt(math.fsum((x - mean) ** 2 for x in earned) / (len(earned) - 1))
    return mean / spread * math.sqrt(config.periods_per_year)


def lost_to_buy_and_hold(score):
    """The baseline: buy on the first day, wait, sell on the last day of the same period."""
    if score["total_return"] > score["buy_and_hold_return"]:
        return None
    return (f"did not beat Buy & Hold on unseen data: made {score['total_return']:.1%}, "
            f"buying and waiting made {score['buy_and_hold_return']:.1%}")


def judge_seen_and_unseen(train, validation, config, ideas_tried):
    """First decision. Returns a Verdict, or None if it earned the final test."""
    # The more ideas we try, the more likely one is lucky, so the bar goes up.
    limit = config.luck_limit / max(config.max_experiments, ideas_tried)
    if min(train["active_days"], validation["active_days"]) < config.min_active_days:
        return Verdict(INCONCLUSIVE, ["too few days with a position to judge"])
    if train["sharpe"] <= 0 or train["luck_chance"] > config.luck_limit:
        return Verdict(REJECTED, [f"no clear effect even in the training data (luck chance {train['luck_chance']:.1%})"])
    if validation["sharpe"] <= 0:
        return Verdict(REJECTED, [
            f"looked good on old data (Sharpe {train['sharpe']:.2f}) but failed on unseen data "
            f"({validation['sharpe']:.2f})"])
    if lost := lost_to_buy_and_hold(validation):
        return Verdict(REJECTED, [lost])
    if validation["first_half_mean"] * validation["second_half_mean"] <= 0:
        return Verdict(INCONCLUSIVE, ["evidence conflicts: it worked in one half of the unseen data and not the other"])
    if validation["luck_chance"] > limit:
        return Verdict(INCONCLUSIVE, [
            f"positive on unseen data, but could be luck: {validation['luck_chance']:.2%} chance, "
            f"limit {limit:.2%} after allowing for the number of ideas"])
    return None


def judge_final(test, config, times_opened):
    """Second decision, on data nobody has used until now."""
    limit = config.luck_limit / times_opened
    if test["active_days"] < config.min_active_days:
        return Verdict(INCONCLUSIVE, ["too few days with a position in the final test to judge"])
    if test["sharpe"] <= 0:
        return Verdict(INCONCLUSIVE, [
            f"evidence conflicts: passed the first unseen period but lost in the final test ({test['sharpe']:.2f})"])
    if lost := lost_to_buy_and_hold(test):
        return Verdict(REJECTED, [lost])
    if test["luck_chance"] > limit:
        return Verdict(INCONCLUSIVE, [f"final test positive but could be luck ({test['luck_chance']:.2%}, limit {limit:.2%})"])
    return Verdict(SUPPORTED, [
        f"held up in training, unseen and final test data after costs (final Sharpe {test['sharpe']:.2f}). "
        "This is evidence from the past, not a promise about the future"])
