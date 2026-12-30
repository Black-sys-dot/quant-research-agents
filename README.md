# Quant research agents

AI agents that look for patterns in market prices, and check honestly whether those patterns are real. Work in progress.

| Folder | What it is |
|---|---|
| [`part2/problem1`](part2/problem1) | A broken AI research agent, reviewed, rebuilt and tested |
| [`part2/problem2`](part2/problem2) | An AI detective that decides whether a trading report can be trusted |
| [`part3`](part3) | An AI researcher that finds its own data, tests its own ideas and attacks its own results |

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

## Part 2, Problem 2 in short

**The task.** A report, QR-017, claims a trading strategy with a brilliant score. Build an agent that finds out whether to trust it, with at most 20 tool calls.

**What we built.** An AI detective with six tools: five tests of the strategy, and free questions to its makers. It picks its own tests, weighs every result from 0 to 10, and ends with trustworthy, not trustworthy or inconclusive. It cannot say "not trustworthy" without two tests as proof, or "trustworthy" without running all five.

The task gives no strategy code, so we also built a simulated lab with ten hidden stories, such as peeking at future prices, pure luck, ignored costs and an honest strategy. The detective is never told which one it faces.

### Results

The final detective, with a real AI (GLM), on ten stories, six rounds each:

| | Right verdict |
|---|---|
| Strategies with a real flaw (4 kinds, 5 stories) | **30 of 30** |
| Honest strategies | **12 of 12** |
| Records missing, so nobody can know | **12 of 12** |
| Worked before the report, then stopped | 0 of 6 |
| **Total** | **54 of 60** |

All six misses are the same story. The detective says "not trustworthy" where we expected "inconclusive", which is debatable. It also sometimes gives the right verdict but names the wrong cause: in 6 of the 30 flawed cases its proof did not include the test that shows the real one.

**More detail:** [investigation report on QR-017](part2/problem2/INVESTIGATION_REPORT.md), [design, results and known limits](part2/problem2/README.md), [every decision it made](part2/problem2/traces).

```bash
cd part2/problem2 && ../../.venv/bin/python -m unittest tests.test_investigator    # no AI, no key, no cost
```

## Part 3 in short

**The task.** Build an AI researcher that finds real market data by itself, comes up with ideas, writes the tools it is missing and finds out honestly whether each idea is real. It is not a trading bot.

**How it works.** The AI decides what to study, where to get the data and which idea to test. Code decides what may not be argued about: which days stay hidden, the numbers, the limits and the verdict. Every result is attacked by eight fixed checks and a second AI, which can only make the verdict stricter.

### Results

**Real studies.** The AI picked data from Kaggle and Binance for six markets, and tested ten ideas in two studies, for 9 cents in total:

| Verdict | Ideas |
|---|---|
| Supported | **1** |
| Inconclusive | 1 |
| Rejected | 8 |

The one that survived: in the Nifty 50, calm days follow calm times and wild days follow wild times. The model was 1.3% better than a simple guess on unseen days, and 2.0% on the locked final days. The effect is small and well known, and it tells how big tomorrow's move may be, not in which direction. All numbers can be repeated without an AI.

**Is it fooled?** On 12 made-up markets where we knew the truth, it never supported anything false. It found the real pattern in 3 of 8, so it is careful and misses weak effects.

**More detail:** [design, results and known limits](part3/README.md), [study 1](part3/runs/2026-12-29_19-47-18/REPORT.md), [study 2](part3/runs/2026-12-29_20-18-48/REPORT.md), [data report](part3/DATA_REPORT.md).

```bash
.venv/bin/pip install -r part3/requirements.txt
sh part3/run_tests.sh    # no AI, no key, no cost
```

It also runs in Docker; the steps are in its README.
