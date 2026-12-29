# Tasks 2.2 and 2.3: The redesigned agent

## How it works

```mermaid
flowchart TD
    P[Price file] --> D[Data checks]
    D -->|broken| X[Refuse and explain]
    D -->|usable| S[Summary of training period only]
    S --> C[Short briefing]
    M[(Memory: SQLite)] --> C
    C --> L[LLM suggests one idea]
    L --> R{Already tried?}
    R -->|yes| C
    R -->|no| B[Locked box runs the code]
    B -->|unsafe or crashes| M
    B -->|signals only| T[Checked maths tools]
    T --> V[Verifier attacks the result]
    V -->|passes the unseen data| F[Open the locked final test]
    F --> V
    V -->|supported, rejected or inconclusive| M
    M --> Q{Budget left?}
    Q -->|yes| C
    Q -->|no| O[Final report]
```

| File in `research_agent/` | Job |
|---|---|
| `config.py` | All limits and rules, fixed before research starts |
| `data.py` | Checks the price file |
| `context.py` | Builds the short briefing for the LLM |
| `llm.py` | Asks for an idea and checks the answer's shape |
| `sandbox.py`, `sandbox_worker.py` | Run AI-written code in a locked box |
| `tools.py` | Maths tools that must pass known-answer checks first |
| `verifier.py` | Tries to disprove results and gives the verdict |
| `store.py` | Permanent memory and diary |
| `agent.py` | The loop that connects them |

## Why this is better than the original

1. **The LLM only has ideas.** It does not calculate scores or decide verdicts, so a confident wrong answer cannot become a result.
2. **Checking is separate from creating.** The verifier uses fixed rules and works out the Sharpe ratio a second time with different code.
3. **Rules are set in advance.** The pass marks cannot be bent after seeing a result.
4. **It can say "I don't know".** The original only knew success or keep trying.
5. **Every step is saved.** After a crash it continues, without paying the LLM twice for the same idea.

## How an idea gets its verdict

| Step | Question | If not |
|---|---|---|
| 1 | Does the code answer the same when it cannot see later prices? | Rejected: tried to use the future |
| 2 | Is there an effect in the training data after costs? | Rejected |
| 3 | Does it still make money on unseen data? | Rejected |
| 4 | Does it beat Buy & Hold on the same unseen dates? | Rejected |
| 5 | Do both halves of the unseen data agree? | Inconclusive |
| 6 | Is luck unlikely, allowing for the number of ideas? | Inconclusive |
| 7 | Does it pass the final test, opened only now? | Inconclusive, or rejected if it loses to Buy & Hold |
| 8 | All passed | Supported |

An idea must also hold a position on at least 30 days in each period, or it is inconclusive: a few lucky days prove nothing. The 30 is our choice (`min_active_days` in `config.py`).

**How future peeking is stopped.** The code gets the prices one day at a time, as in real life. Tuesday's price is sent into the box only after the code has given its signal for Monday, and that answer is kept. Later prices are not in the box at all, so there is nothing to peek at. Afterwards we also show it the whole table once: if its answers change, it tried to peek and is rejected.

`evaluate_peeking.py` runs a peeking cheat on 150 random markets: none was supported. An earlier version kept the full table inside the box, and code written to cheat could dig it out. That is why prices now go in day by day.

**The luck test.** We keep the same trades but slide them to every other position in the calendar. If trades at the wrong times do as well as at the right times, the strategy has no timing skill. The "luck chance" is the share of shifts that did as well. The pass mark is 5% divided by the number of ideas allowed (10), so 0.5%.

## Results

**How often is it fooled?** `evaluate_agent.py` ran ten simple ideas on 60 made-up markets of each type (output in `logs/`):

| Made-up market | New agent supported something | Original said VERIFIED |
|---|---|---|
| Pure noise: nothing to find | **0 of 60** | 60 of 60 |
| Weak real pattern | 3 of 60 | 60 of 60 |
| Strong real pattern | **58 of 60** | 60 of 60 |

The original always says yes, so its yes means nothing. The new agent is careful, and the price of that is missing most weak patterns.

**With a real LLM.** GLM Flash (through OpenRouter) wrote ten ideas for each of two made-up markets. Full output is in `logs/real_llm_*`:

| Made-up market | Supported | Inconclusive | Rejected | Crashed |
|---|---|---|---|---|
| Hidden pattern: a rise tends to follow a rise | 5 | 2 | 3 | 0 |
| Pure noise: nothing to find | 0 | 0 | 10 | 0 |

The first supported idea, "bet that yesterday's move repeats", is the hidden pattern itself. If the code crashes or is refused, the error and the code go back to the LLM for one more try. No code crashed in this run, but the comparison below used that retry.

**Original and new agent with the same real LLM.** `compare_agents.py` gave both agents the same LLM and the same made-up prices, on three markets of each type, with up to ten tries each. The original's code was not changed. It ran in the locked box, because it runs whatever the LLM writes. Results are in `logs/compare_agents.*`:

| | Pure noise | Real pattern |
|---|---|---|
| Original, as given | 2 crashed, 1 had no usable LLM answer | 3 crashed |
| Original, with the code format explained to the LLM | **2 false VERIFIED**, 1 had no usable LLM answer | 3 VERIFIED |
| New agent | **0 supported in all 3** | Supported 4, 2 and 5 ideas; the first was the hidden pattern itself each time |

- As given, it crashes because the LLM explains its code in normal text and the agent tries to run all of it.
- Its two verified strategies on noise scored 4.79 and 3.19. Paid from the next day, as in real trading, both score −0.14.
- On the real pattern its strategies do earn something, but its scores of 3.25, 3.90 and 6.54 shrink to 1.31, 1.20 and 1.81.
- "No usable LLM answer" means the LLM's reply was cut off. That is not counted against the original.
- In the new agent, the code of 5 ideas was at first too slow, crashed or used something that is not allowed. After a second try, 4 of them were tested. One was never tested.

**The ten required situations.** All 68 tests pass:

| Situation | What happens | Test file |
|---|---|---|
| Missing financial data | Refuses broken files, reports small problems, never invents prices | `test_data.py` |
| Incorrect mathematical output | Wrong tools cannot be registered; a second calculation catches later faults | `test_maths.py` |
| Failed LLM response | Retries, then stops safely | `test_agent_loop.py` |
| Repeated hypothesis | Skipped if the code or signals match, even in a later run | `test_agent_loop.py` |
| Invalid generated code | Recorded as not tested, and research continues | `test_sandbox.py` |
| Exhausted research budget | Stops with a report, for all four budgets | `test_agent_loop.py` |
| Contradictory evidence | Inconclusive | `test_verdicts.py` |
| Application interruption | The process is killed mid-experiment, then finishes that experiment on restart | `test_agent_loop.py` |
| Unauthorised operation | Blocked by the code check, and by the box alone with the check switched off | `test_sandbox.py` |
| Misleading historical performance | A pattern that stopped working, future peeking and a rising market are all rejected | `test_verdicts.py` |

## Running it

Needs Linux with `bubblewrap`, and Python with `pandas` and `numpy`.

```bash
sh run_tests.sh
../../.venv/bin/python demo_03_new_agent.py
../../.venv/bin/python evaluate_agent.py 60
../../.venv/bin/python evaluate_peeking.py 150
../../.venv/bin/python run_real_llm.py pattern   # needs an OpenRouter key in .env
../../.venv/bin/python compare_agents.py 3        # same; original and new agent side by side
```

## Known limits

- **Few runs with a real LLM so far:** four per type of market for the new agent and three for the original in each setup. That shows it works from start to finish, not how good the LLM's ideas usually are.
- **Only made-up prices so far.** This shows the machinery works; it says nothing about real markets.
- **Few verdicts of "supported" are possible for weak effects.** With 10 years of daily data, weak patterns mostly end as rejected or inconclusive.
- **The luck test has a finest step.** With 500 unseen days the smallest luck chance is about 0.2%, so after roughly 20 ideas nothing new could pass.
- **Costs are one flat rate.** Real costs change with size and market conditions.
- **The box is strong but not perfect.** It relies on the Linux kernel, and it has no limit on the number of processes. Docker or a virtual machine would add another layer.
- **Signals need 60 days of history** before the first one is used.
- **Running one day at a time is slower,** so very heavy code can hit the 30-second limit.
- **The AI may already know history.** An LLM trained on past markets could suggest ideas because it remembers what happened. Only data newer than its training can fully rule that out.
- **One price series at a time.** Several instruments come in Part 3.
- **Split-adjusted prices are assumed.** Huge jumps are only flagged.
