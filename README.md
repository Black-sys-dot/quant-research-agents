# Quant research agents

AI agents that look for patterns in market prices, and check honestly whether those patterns are real. Work in progress: more parts will be added.

| Folder | What it is |
|---|---|
| [`part2/problem1`](part2/problem1) | A broken AI research agent, reviewed, rebuilt and tested |

## Part 2, Problem 1 in short

**The task.** We were given an AI agent that invents trading ideas, tests them on past prices and marks the good ones "VERIFIED". It was broken. We had to find out why, rebuild it and prove that the new one works.

**What was wrong.** We found [13 issues](part2/problem1/CODE_REVIEW.md). The worst ones:

- It used future prices, so useless ideas looked brilliant.
- It tested ideas on the same data they came from, and kept trying until one got lucky.
- It ran AI-written code with full access to the computer.

**What the new agent does.** The AI only suggests ideas. Its code runs in a locked box that gets prices one day at a time. Fixed rules then try to disprove each idea: unseen data, trading costs, Buy & Hold, a luck test and a locked final test. The verdict is supported, rejected or inconclusive.

### Results

**Test 1: how often is it fooled?** Ten simple ideas on 60 made-up markets of each type, without an AI:

| Made-up market | Original agent said VERIFIED | New agent supported something |
|---|---|---|
| Random prices, nothing to find | 60 of 60 (all wrong) | **0 of 60** |
| Weak real pattern | 60 of 60 | 3 of 60 |
| Strong real pattern | 60 of 60 | **58 of 60** |

The original always says yes, so its yes means nothing. The new agent is careful, and the price is that it misses most weak patterns.

**Test 2: both agents with the same real AI,** on three markets of each type:

| | Random prices | Real pattern |
|---|---|---|
| Original, as given | 2 crashed, 1 got no usable AI answer | 3 crashed |
| Original, with the answer format explained to the AI | 2 false VERIFIED, 1 got no usable AI answer | 3 VERIFIED, with inflated scores |
| New agent | **Supported nothing** | **Found the pattern in all 3** |

**Test 3: a cheat that peeks at tomorrow's price,** on 150 random markets: the new agent rejected it every time.

**Test 4: 68 automated tests** cover the ten situations in the task, such as missing data, a failed AI answer, a crash in the middle of work and dangerous code. All pass.

These are made-up prices. They show that the checking works, not that any strategy makes money.

**More detail:** [code review](part2/problem1/CODE_REVIEW.md), [design, results and known limits](part2/problem1/DESIGN.md), [logs](part2/problem1/logs).

### Running it

Needs Linux with `bubblewrap`, and Python 3.13 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install pandas numpy
sh part2/problem1/run_tests.sh    # no AI, no key, no cost
```

Only `run_real_llm.py` and `compare_agents.py` call a real AI. They need `part2/problem1/.env` with `OPENROUTER_API_KEY=...` and `OPENROUTER_MODEL=...`. That file is never committed.
