"""Every limit and rule, fixed before the research starts."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    ai_calls: int = 70            # all AIs together
    tokens: int = 700_000
    seconds: int = 2400
    cost_dollars: float = 0.25
    tool_calls: int = 90
    experiments: int = 8
    wasted_turns: int = 4         # turns in a row without any action
    remembered_steps: int = 8     # only the latest steps are shown to the AI again
    longest_answer: int = 3500    # letters of one tool answer the AI gets to see

    luck_limit: float = 0.05      # divided by the number of ideas
    smallest_rule: float = 0.005  # an idea must ask for at least this much improvement

    markets_needed: int = 3       # what the assignment asks for, checked before the AI may finish
    providers_needed: int = 2
    rejected_sources_needed: int = 1
    ideas_needed: int = 3
    new_tools_needed: int = 1
