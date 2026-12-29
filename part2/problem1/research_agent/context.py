"""Builds the short briefing the LLM sees, instead of raw rows and full history."""
import numpy as np


def describe_training_data(train, config):
    """Facts from the TRAINING period only, so nothing leaks from the test data."""
    returns = train["close"].pct_change().dropna()
    follow = returns.autocorr(1)
    wild = returns.abs().autocorr(1)
    return "\n".join([
        f"Period: {train['date'].iloc[0].date()} to {train['date'].iloc[-1].date()}, {len(train)} rows",
        f"Average daily move: {returns.mean():.4%}; typical size: {returns.std():.4%}",
        f"Biggest fall: {returns.min():.2%}; biggest rise: {returns.max():.2%}",
        f"Link between one day and the next: {follow:.3f} (0 = none)",
        f"Do wild days follow wild days: {wild:.3f} (0 = no)",
        f"Cost of trading: {config.cost_per_trade:.3%} of the amount traded",
    ])


def build_context(data_summary, experiments, last_problem=None, show=6):
    """Every past title in one line, and details for only the latest few."""
    parts = ["DATA", data_summary]
    finished = [e for e in experiments if e["status"] in ("done", "failed")]
    tested = [e["title"][:80] for e in finished if e["status"] == "done"]   # a crashed idea may be sent again
    if tested:
        parts.append("\nIDEAS ALREADY TRIED (do not repeat)")
        parts.append("; ".join(tested[-50:]))
    if finished:
        parts.append("\nLATEST RESULTS")
        for e in finished[-show:]:
            score = e["metrics"].get("validation", {}).get("sharpe")
            score = f", unseen-data Sharpe {score:.2f}" if score is not None and np.isfinite(score) else ""
            why = e["reasons"][0][:200] if e["reasons"] else ""
            parts.append(f"- {e['title'][:80]}: {e['verdict']}{score}. {why}")
    if last_problem:
        parts.append(f"\nYOUR LAST ANSWER HAD A PROBLEM: {last_problem[:6000]}")
    else:
        parts.append("\nSuggest the next idea.")
    return "\n".join(parts)
