# Problem 2: Investigating report QR-017

An AI agent that decides whether the QR-017 report can be trusted, using at most 20 tool calls. It ends with **trustworthy**, **not trustworthy** or **inconclusive**.

## Architecture

```mermaid
flowchart LR
    R[Report QR-017] --> A[AI detective]
    M[(Memory = audit trail)] --> A
    A -->|runs a test or asks anything| L[Lab code: makes the numbers]
    L --> V[Lab AI: puts them into words]
    V -->|exact numbers + reply| M
    A -->|gives a verdict| P{Every answered test weighed, and enough tests behind it?}
    P -->|no: told what is missing| M
    P -->|yes| O[Final verdict]
```

| File | Job |
|---|---|
| `investigator.py` | The detective: prompt, memory loop and proof check |
| `lab.py` | The simulated lab: 5 tests, open questions, the hidden truth, the call counter and the lab AI's rules |
| `run_all.py` | Runs the chosen stories side by side and saves the records in `traces/`, or in `traces/<model>/` with `--model` |
| `tests/` | 27 automated tests with prepared AI answers (no key, no cost) |

Both AIs are GLM Flash through OpenRouter, using the connection from Problem 1. `--model` gives the detective another AI; we also tried DeepSeek Flash. The lab AI stays the same.

## How the detective decides

1. **The AI chooses.** Each turn it sees the report, the list of tools, its memory and the calls left. It asks one question or gives a verdict, and says why.
2. **Everything goes into memory,** including timeouts, unusable AI answers and refused verdicts. The same memory is the audit trail.
3. **It weighs the evidence.** Each turn, before it decides, it gives every answered test a weight from 0 to 10 for how much that result matters here, and says why. The AI picks the weights. The code refuses any verdict until every answered test has one.
4. **A verdict needs proof.** The AI judges what the results mean. The code only checks that the tests exist:

| Verdict | What the code requires, besides the weights |
|---|---|
| Not trustworthy | At least two of the five tests were answered and named by the AI as its proof, and it wrote down the cause and what else could explain the results |
| Trustworthy | All five tests were answered |
| Inconclusive | Nothing more. It is also the result if the AI never reaches a supported verdict |

The report's headline numbers and what the strategy's makers say can guide the AI, but never count as proof.

## The lab

The assignment gives no strategy code, so the lab invents the story behind the report. The detective is never told which one it is in.

- **Code makes every number.** Some are calculated from made-up daily returns that match the report. Others, such as the number of versions tried, are set for that story.
- **The lab AI only words them.** It gets the question and the numbers for that one test. It is never told the hidden truth, so it cannot give it away. A test checks this for every story and tool.
- **The detective always gets the exact numbers too,** in case the lab AI makes a mistake.

There are ten stories; the table under Results lists them.

| Tool | What it does | What it can catch |
|---|---|---|
| `rerun_backtest` | Repeats the same backtest | Wrong or made-up numbers |
| `delay_signal` | Makes every trade one day later | Use of future information |
| `read_trial_log` | Shows how many versions were tried, and the best score luck alone would give | The luckiest of many |
| `rerun_with_costs` | Repeats the backtest with trading costs | Profit that costs eat up |
| `test_fresh_data` | Runs it on later days, with costs | Anything that only worked on old data |
| `ask_anything` | Any question to the strategy's makers | Nothing by itself: it is a claim, not proof |

The descriptions say what a tool does, never how to judge its result. That is the detective's job.

A tool can also time out (a retry costs another call) or be unavailable.

## Results

**The final detective got 54 of 60 cases right with GLM:** ten stories, six rounds each. It never rejected an honest strategy (12 of 12), and never trusted a bad one. All six misses are one story, `stopped_working`, where the right answer is debatable (see below).

The two columns before it are earlier versions, on four other rounds. They show how the detective changed, but are not the same cases. In brackets: how often its proof included the one test that shows what is really wrong.

| Story | Hidden truth | Right verdict | First version | With the "name the cause" rule | **Final version** |
|---|---|---|---|---|---|
| `genuine` | The strategy really works | Trustworthy | 4 of 4 | 4 of 4 | **6 of 6** |
| `genuine_many_tries` | It really works, although about 300 versions were tried | Trustworthy | 4 of 4 | 4 of 4 | **6 of 6** |
| `leakage` | It used information it could not have had | Not trustworthy | 4 of 4 (4) | 4 of 4 (4) | **6 of 6 (6)** |
| `overfitting` | The luckiest of about 5,000 versions, tested on three months | Not trustworthy | 4 of 4 (0) | 4 of 4 (1) | **6 of 6 (3)** |
| `slow_luck` | The same, but it trades slowly, so trading a day later changes little | Not trustworthy | 4 of 4 (3) | 4 of 4 (4) | **6 of 6 (5)** |
| `costs_ignored` | Costs eat the profit | Not trustworthy | 4 of 4 (3) | 4 of 4 (3) | **6 of 6 (5)** |
| `misreported` | Repeating it does not give the reported numbers | Not trustworthy | 4 of 4 (4) | 4 of 4 (4) | **6 of 6 (5)** |
| `stopped_working` | It worked before the report, but not after | Inconclusive | 0 of 4 | 0 of 4 | **0 of 6** |
| `half_missing` | It works, but the log and newer data cannot be obtained | Inconclusive | 3 of 4 | 4 of 4 | **6 of 6** |
| `records_missing` | All records were deleted | Inconclusive | 4 of 4 | 4 of 4 | **6 of 6** |
| **Total** | | | 35 of 40 (14 of 20) | 36 of 40 (16 of 20) | **54 of 60 (24 of 30)** |

The right verdicts were written down before the runs. The full output of the final version is in `logs/rounds_1_to_6.txt`, and its records are in `traces/`. To keep this folder small, the records of the older versions and of DeepSeek below are not included. The older version also got all 30 of its first runs right, on the six easier stories.

**Naming the cause helped very little.** A gain of one or two cases can be luck. The rule stays because the record now shows what the detective believed, and that explains GLM's mistakes, which the final version still makes:

- **`overfitting`: often blames future information** (5 of the final 6, alone or next to luck). It believes only that can fail the one-day delay. In fact a lucky strategy fails it too. It considers other causes, but rules them out with this wrong argument.
- **`stopped_working`: always wrong.** Only the fresh-data test fails. The detective needs two problems, so it also calls 10 to 25 tried versions a problem, although the log shows that luck cannot explain the result. Not using that strategy is sensible, but the second proof is wrong.
- **It can still name a wrong cause next to the right proof.** In `misreported`, five of the final six proofs include the test that shows the numbers do not repeat, but three of those five also blame future information.

### Another AI, and weighing the evidence

We ran DeepSeek Flash on the same 40 cases, then added the weights and ran it again on 30 of them.

| Detective | Weights | All 40 cases | The same 30 cases |
|---|---|---|---|
| GLM | No | 36 | 26 |
| DeepSeek | No | 35 | 25 |
| DeepSeek | Yes | not run | 25 |

The 30 cases were chosen to include every failure so far, so they are harder than average and not a fair sample. GLM with weights was run later, on other rounds: the 54 of 60 above.

- **Weighing did not raise the score.** It did help in `misreported`: all four causes now say that the reported numbers cannot be reproduced. Without weights, one of four did. They still also blame the 18 to 23 versions tried.
- **All five misses with weights share one mistake:** four `stopped_working` and one `genuine_many_tries`. Each uses the number of versions tried as proof of luck. But the log says luck alone would give a Sharpe ratio of only 1.2 to 1.9, far below 4.72.
- **DeepSeek rejected an honest strategy once in each set.** Both times it was `genuine_many_tries`. GLM never did.
- **DeepSeek is better at finding the real cause.** The key test was in its proof every time (20 of 20 without weights, 15 of 15 with), against 16 of 20 for GLM.

### Explaining the luck score

`read_trial_log` always returned the best Sharpe ratio that luck alone would give, but its description never said so. We added that, and ran 20 of the 30 cases again with DeepSeek.

| Cases | Before | After |
|---|---|---|
| `stopped_working` (4) | 0 | 1 |
| `genuine_many_tries` (4) | 3 | 3 |
| 12 others, including 6 where luck is the real cause | 12 | 12 |

- **It helped a little.** The log was misread as proof of luck in 5 of the first 8 cases before, and in 3 of 8 after. One more right verdict can be chance.
- **It did no harm.** The lucky strategies were still caught every time.
- **It is not solved.** In three cases the AI still sees "luck gives 1.3, the report says 4.72" and calls that proof of luck, which is backwards.

**Where the luck score comes from.** It is the published formula of Bailey and López de Prado ("The False Strategy Theorem", 2021; "The Deflated Sharpe Ratio", 2014). Until this run we used a shortened version that came out slightly low: 1.2 instead of 1.35 for 20 versions over 500 days. A test compares the formula with many made-up strategies that have no skill. It assumes the versions are independent; similar versions would make the real luck score lower.

**The right answer for `stopped_working` is debatable.** We expect "inconclusive" because only the new-days test fails. But not trusting a strategy that stopped working is sensible too. We kept the score as it was.

## Running it

```bash
../../.venv/bin/python -m unittest tests.test_investigator
../../.venv/bin/python run_all.py 5   # five rounds of every story; needs an OpenRouter key in .env
../../.venv/bin/python run_all.py leakage_7 genuine_6 --model NAME   # chosen cases with another AI
```

A run with a real AI needs a file `.env` in this folder with `OPENROUTER_API_KEY=...` and `OPENROUTER_MODEL=~z-ai/glm-flash-latest`. It is never committed.

## Known limits

- **Few runs:** the final version has 60 with GLM and 20 with DeepSeek, all on ten stories we wrote.
- **The two-test rule is our choice,** not the assignment's. It stops quick rejections, but pushes the AI to find a second problem.
- **It rarely asks its own questions.** GLM used `ask_anything` 5 times in the final 60 runs.
- **We wrote the lab.** Its problems are clear-cut, and real reports would be messier.
- **There is no real strategy behind the lab.** What happens in each test was decided per story.
- **The proof check is simple.** It checks that the named tests were run, that each has a weight and that a cause was written, not that the AI read them correctly or that they show separate problems.
- **The AIs are sometimes untidy.** The detective can ramble until its answer is cut off, which wastes a turn but no lab call. The lab AI once wrote its own thinking into a reply. The exact numbers kept the investigation correct.
- **Runs differ.** The AI may choose other questions next time.
