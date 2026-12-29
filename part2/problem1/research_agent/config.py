"""Every limit and rule in one place, fixed BEFORE research starts."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # Scoring
    periods_per_year: int = 252      # trading days; use 365 for crypto
    cost_per_trade: float = 0.0005   # 0.05% of the amount traded
    # Data checks
    min_rows: int = 500
    max_gap_days: int = 10           # a longer hole in the dates is not scored
    # Splits, in time order. The remainder is the locked final test.
    train_share: float = 0.6
    validation_share: float = 0.2
    # Verdict rules
    luck_limit: float = 0.05         # accepted chance of being fooled by luck
    min_active_days: int = 30
    # Research budget
    max_llm_calls: int = 20
    max_experiments: int = 10
    max_tokens: int = 100_000
    max_seconds: float = 600
    max_wasted_turns: int = 3        # stop after this many useless turns in a row
    llm_attempts: int = 3            # tries per question if the LLM service fails
    llm_wait_seconds: float = 1.0    # doubles after each failed try
    # Sandbox
    warmup_days: int = 60            # history given before the first signal is asked for
    sandbox_seconds: int = 30
    sandbox_memory_mb: int = 1024
