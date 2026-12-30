# Part 3: an AI researcher for market prices

An AI agent that looks for mathematical relationships in daily prices and finds out honestly whether they are real. It finds its own data, has its own ideas, writes the tools it is missing, tests everything, and lets a separate checker attack every result. It is not a trading bot: it places no orders and gives no advice.

## Architecture

```mermaid
flowchart TB
    R[Researcher AI: decides every next step] -->|MCP| S[server.py: the actions it may take]
    S --> D[Data: search, open, load, compare]
    D --> K[(Kaggle, Binance)]
    S --> T[Toolbox: exam for every new tool]
    P[Second programmer AI: sees only the description] --> T
    T --> B[Locked box: gets prices one day at a time]
    S --> E[Experiment: linear regression or decision tree]
    E --> C{Checker: 8 fixed checks}
    C -->|results only| A[Checker AI: can only be stricter]
    A --> V[Supported, rejected or inconclusive]
    V --> M[(Notebook: memory.sqlite)]
    M -->|only the notes that fit| R
    M --> O[REPORT.md and records.json]
    O --> Y[replay.py: every number again, without AI]
```

| File | Job |
|---|---|
| `agent.py` | The researcher's loop, its prompt and its budget |
| `server.py`, `study.py` | The MCP server, and the rules behind each action |
| `find_data.py`, `fetch_data.py`, `prepare_data.py` | Searching, downloading and checking data |
| `describe.py` | Measures an unfamiliar market |
| `toolbox.py`, `box.py`, `box_worker.py`, `tools/` | The starting tools, the exam and the locked box |
| `experiment.py` | One experiment: learn on old days, judge on newer ones |
| `checker.py`, `recalculate.py` | The checker, and a second calculation that shares no code with the first |
| `memory.py` | The notebook that lasts between studies |
| `report.py`, `replay.py` | The report, and the proof that its numbers can be repeated |
| `evaluate.py` | Tests the AI itself on made-up markets where we know the truth |
| `config.py` | All limits |

## What the AI decides, and what code decides

**The AI decides** what to investigate, which data to use and why, which clues and which model fit, which tool is missing, which idea is worth testing first, and when to stop.

**Code decides** what may not be argued about: the split of the days, the numbers, the checks, the budget and the final verdict. The AI can call an idea good, but it cannot make it pass.

## How one idea is tested

1. **Written down first.** Each idea needs an objective, a mathematical reason, the evidence it needs, a method with a reason, and a rule that would prove it wrong. None of it can be changed after the test.
2. **Learn on the oldest 60% of days.** The AI's own look at the data uses only these days too.
3. **Judge on the next 20%.** The score says how much smaller the model's squared errors are than those of a simple guess (the average so far, or the average of the last 20 days, whichever was better on the old days).
4. **Attack the result** with the checks below.
5. **Open the last 20% once,** and only for an idea that survived everything.

| Check | Catches |
|---|---|
| Second calculation in plain Python | Calculation mistakes |
| The idea's own rejection rule | Moving the goalposts |
| Clues moved to the wrong days, 60 times | Data leakage, and patterns that are not about tomorrow |
| Luck chance, with a limit that gets stricter with every idea | Random chance |
| Old days against unseen days | Overfitting |
| Each clue left out once | Clues that add nothing |
| Both halves of the unseen days | A market that changed |
| Same test in the other markets | Nothing by itself: it shows how widely the claim holds |

The strictest check wins. Then a separate AI, which sees the claim and the results but not the researcher's arguments, looks for doubts the checks cannot see, such as an unsuitable method. It can make a verdict stricter, never softer.

**The statistics.** The luck chance comes from redrawing the unseen days 2,000 times in blocks of 20, because wild days come in groups. The limit of 5% is divided by the number of ideas (Bonferroni). Ideas from earlier studies on the same data count too.

## New tools

The researcher starts with three simple tools. When an idea needs more, it writes one, and the tool must pass an exam before it can be used:

1. The code may only do calculations: no files, no internet, no other modules.
2. It runs in a locked box that gets prices one day at a time, so later prices are not there to peek at. The answers must not change when later prices are shown.
3. It must not repeat a tool we already have.
4. A second AI writes the same tool from the description alone. Both programs must give the same numbers. This proves that the tool does what it says.

## Memory

Everything is written to one SQLite file as it happens. The AI never gets the whole history: each turn it sees the state of the study, its latest eight steps and the five old notes that fit best. A test that was already done, under any name, is refused. Tools that passed the exam can be used in later studies.

## Limits

`config.py` sets the limits for AI calls, tokens, seconds, money, tool calls and experiments. When one is reached, the study stops, and the report is written from what is there. The idea with the highest value for the effort is always tested first.

## Results

### Is it fooled? An exam on made-up markets

We hid a known truth in made-up prices and let the whole system work on them, with the real AI.

| Market | First exam | Second exam, new markets |
|---|---|---|
| Nothing to find | 2 of 2 | 2 of 2 |
| Moves that continue the next day | 1 of 2 | 2 of 2 |
| Calm and wild times | 0 of 2 | 0 of 2 |
| **Total** | **3 of 6** | **4 of 6** |

- **It never supported anything false.** Every miss is a real effect that it did not dare to support.
- **Between the exams we changed one thing.** The checker AI had turned down two real effects with wrong arguments, so we explained in its prompt how the tests work. The second exam used new markets.
- **Calm and wild times are missed** because the effect is small next to the simple guess, which already follows the last 20 days. The strict luck limit or the AI's own rejection rule stops it.

Twelve studies are few. They show how the system behaves, not an exact success rate. All steps are in `runs/evaluation_from_0` and `runs/evaluation_from_2`.

### Real studies

Two studies with the real AI (GLM Flash). It found all the data itself. `replay.py` repeated every number of both without an AI.

| Study | Its idea | Verdict | Gain on unseen days | Final test |
|---|---|---|---|---|
| [1](runs/2026-12-29_19-47-18/REPORT.md) | Bitcoin: a day with a wide price range means a bigger move tomorrow | Rejected | +0.71% | locked |
| 1 | Gold: a big drop makes the next day wilder than a big rise does | Inconclusive | +3.94% | locked |
| 1 | Gold: a price far from its average pulls back | Rejected | -0.01% | locked |
| 1 | S&P 500: the weekday tells which way tomorrow goes | Rejected | -0.53% | locked |
| [2](runs/2026-12-29_20-18-48/REPORT.md) | Nifty 50: how wild the last days were, compared with their era, tells the size of tomorrow's move | Rejected | -1.85% | locked |
| **2** | **Nifty 50: calm days follow calm times, wild days follow wild times** | **Supported** | **+1.30%** | **+1.98%** |
| 2 | Silver: the same | Rejected | +1.16% | locked |
| 2 | Ethereum: the weekday tells the size of tomorrow's move | Rejected | -13.55% | locked |
| 2 | Silver: falling days are followed by wilder days than rising ones | Rejected | +1.61% | locked |
| 2 | Nifty 50: Fridays are followed by wilder Mondays | Rejected | -14.76% | locked |

- **One of ten ideas survived.** It is small and well known: volatility comes in clusters. It says how big tomorrow's move may be, not in which direction. The gain also shrank from 1.82% to 0.59% within the unseen days.
- **Nothing predicted the direction** of tomorrow's price.
- **The second study used the first one's memory.** Two tools written in study 1 were available and used again.
- **They cost** 3.5 and 5.8 cents, and took 16 and 7 minutes.

**What the first study taught us.** The AI wrote down a few Bitcoin numbers from memory, and they were wrong. That report is kept as it was. Now the measurements stay in view, and code refuses an "observed" number that was never measured. In study 2 the AI did not write down which sources it turned down, so that is now needed before it may finish.

## Running it

Needs Linux with `bubblewrap`, and Python 3.13 or newer. From this folder:

```bash
python3 -m venv ../.venv && ../.venv/bin/pip install -r requirements.txt
sh run_tests.sh                                       # no AI, no internet, no cost
../.venv/bin/python agent.py "What to investigate"    # a real study: about 15 minutes and 4 cents
../.venv/bin/python replay.py runs/FOLDER/records.json   # repeats every number without an AI
../.venv/bin/python evaluate.py 2                     # tests the AI on made-up markets
```

A real study needs a file `.env` here with `OPENROUTER_API_KEY=...` and `OPENROUTER_MODEL=~z-ai/glm-flash-latest`. It is never committed, and the server that runs the tools never reads it.

### In Docker

```bash
docker build -t researcher .

# the tests, without internet
docker run --rm --network none --security-opt seccomp=unconfined --security-opt systempaths=unconfined \
  --security-opt apparmor=unconfined --entrypoint sh researcher run_tests.sh

# a real study; data and reports land in the folders data and runs here
docker run --rm --security-opt seccomp=unconfined --security-opt systempaths=unconfined \
  --security-opt apparmor=unconfined --user "$(id -u):$(id -g)" --env-file .env \
  -v "$PWD/data:/app/data" -v "$PWD/runs:/app/runs" researcher agent.py "What to investigate"
```

To replay a study, end the last command with `replay.py runs/FOLDER/records.json` and leave out `--env-file .env`.

The three `--security-opt` settings are there because the locked box for AI-written tools is built inside the container, and Docker normally forbids that. They make the container's own wall weaker, but the box stays closed: no internet, no files, limited time and memory. Without them the AI's tools are refused, never run unprotected.

Tested on 29 December 2026: all 65 tests of that day passed (one more was added since), both real studies replay with the same numbers from freshly downloaded prices, and the AI starts and finds data. A full study was only run outside Docker.

## What we assume, and what this cannot do

- **Daily prices only.** Nothing here sees what happens within a day, the news, or who is trading.
- **Two places to get data:** Kaggle, only with an open licence, and Binance. We trust what uploaders say about their files. The checks catch broken prices, not a wrong label.
- **It asks two kinds of questions:** tomorrow's price change, and how big it will be. It uses two simple models.
- **The checks are strict, so weak real effects are often missed.** In 120 made-up cases with a weak effect, only 18 were supported, and in 120 with a clear one, 88. In 120 with nothing to find, none was. These cases tested the fixed checks alone, without an AI.
- **"Supported" is about the past.** Trading costs are not part of the test, because it does not trade.
- **Three small choices are ours:** the 60/20/20 split, blocks of 20 days, and the 5% luck limit.
- **The "other markets" check depends on which markets were loaded,** so `replay.py` does not repeat that one. It never changes a verdict.
- **An old source can disappear.** `replay.py` proves with a checksum that it has the same prices, and stops if it cannot get them.
