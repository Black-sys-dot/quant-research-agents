# Task 2.1: Code review of QuantResearchAgent

The reviewed code is in `original_agent.py`, copied unchanged from the assignment. Line numbers refer to that file.

**Conclusion: nothing this agent marks "VERIFIED" can be believed.** On random prices with nothing to find, it verified a strategy with a Sharpe ratio of 10.69. The same idea, traded one day later as it would be in real life, scored 0.05.

Numbers come from running the original code with `demo_01_bad_data.py` and `demo_02_other_defects.py` (output in `logs/`). Points marked *by reading* were found by inspection only.

**Severity**
- **Critical:** gives false results or endangers the computer
- **High:** breaks research or seriously misleads
- **Medium:** wastes money, loses work or hides problems

| # | Issue | Lines | Severity |
|---|---|---|---|
| 1 | Look-ahead bias (uses future prices) | 21, 25–26 | Critical |
| 2 | Overfitting and p-hacking (no train/test split) | 24–50 | Critical |
| 3 | Zero transaction costs | 26 | High |
| 4 | Data corruption (AI code can change the prices) | 21, 25 | Critical |
| 5 | Division by zero in the Sharpe ratio | 27–31 | High |
| 6 | Unsafe `exec()` | 22 | Critical |
| 7 | One bad AI answer crashes it (no `try/except`) | 19, 22, 23, 34 | High |
| 8 | Infinite `while True` loop that never learns from failures | 33, 37–42 | High |
| 9 | AI sees only the oldest 100 rows (`head(100)`) | 15 | High |
| 10 | `NaN` signals hide losing days | 26–28 | High |
| 11 | No benchmark comparison (Buy & Hold) | 24–31 | High |
| 12 | No limit on bet size (unclipped signals) | 26 | Medium |
| 13 | `memory.json` gets wiped on restart | 8, 43–44 | High |

---

### 1. Look-ahead bias (uses future prices): Critical
- **Where:** lines 21 and 25–26
- **Root cause:** there are two leaks. `signal * returns` has no `signal.shift(1)`, so a signal made from today's close is paid today's move, which has already happened. The AI's code also gets the whole price table, so it can cheat with `shift(-1)` and read tomorrow's price.
- **Consequence:** "hold on days that went up" scored **10.69** on random prices. Traded the next day, it scored **0.05**.
- **Fix:** use `signal.shift(1)`, and run the AI's code one day at a time so later prices are not in its table. Both are needed: with only `shift(1)` added, the `shift(-1)` cheat averaged **21.01** over 20 random markets.

### 2. Overfitting and p-hacking (no train/test split): Critical
- **Where:** lines 24–50
- **Root cause:** ideas are tested on the same data they came from, and the agent keeps trying until one passes.
- **Consequence:** luck looks like a discovery. Purely random signals got a false VERIFIED in **49 of 50** markets with 60 days of data, typically after 16 tries.
- **Fix:** split the data by date into training, validation and a locked final test. Limit the number of ideas, and make the pass mark stricter to match.

### 3. Zero transaction costs: High
- **Where:** line 26
- **Root cause:** nothing is subtracted for fees or slippage when the position changes.
- **Consequence:** strategies that trade constantly look best. At 0.1% per trade, switching every day for 2,500 days would cost about **250%** of capital in total. The original counts zero.
- **Fix:** charge a cost on every change of position.

### 4. Data corruption (AI code can change the prices): Critical
- **Where:** lines 21 and 25
- **Root cause:** `self.data` is passed directly instead of `self.data.copy()`.
- **Consequence:** code that rewrote the prices scored **111.20**. The damage also stays for every later idea.
- **Fix:** give the AI's code a copy, and calculate the score from our own table.

### 5. Division by zero in the Sharpe ratio: High
- **Where:** lines 27–31
- **Root cause:** if the strategy never trades, `mean()` and `std()` are both 0, and 0 ÷ 0 gives `NaN`.
- **Consequence:** `NaN > 3` is always false, so the agent carries on without noticing that the score is broken.
- **Fix:** check for `std() == 0` before dividing, and treat the result as "no valid score".

### 6. Unsafe `exec()`: Critical
- **Where:** line 22
- **Root cause:** `exec(code, namespace)` runs AI-written code with the user's own permissions, and with no time or memory limit.
- **Consequence:** the code can read or delete files, use the network or freeze the program. The demo's code created a file on disk and still got VERIFIED. The risk is much smaller if the agent already runs in an isolated VM or container, but nothing in the code ensures that.
- **Fix:** run the code in a sandbox with no network, no personal files, and time and memory limits.

### 7. One bad AI answer crashes it (no `try/except`): High
- **Where:** lines 19, 22, 23 and 34
- **Root cause:** there is no error handling, and no step to extract the code from Markdown.
- **Consequence:** three ordinary problems each ended the program: code wrapped in Markdown (`SyntaxError`), no `signal` variable (`KeyError`) and the AI service being down (`ConnectionError`).
- **Fix:** ask for a fixed answer format and check it, catch errors, retry, then record the failure and move on.

### 8. Infinite `while True` loop that never learns from failures: High
- **Where:** lines 33 and 37–42
- **Root cause:** the loop ends only on a score above 3, and only new best scores are saved, never failures.
- **Consequence:** unlimited cost. The same useless idea was tried **200 times** until we stopped it, and the memory was still **empty**.
- **Fix:** set a budget for AI calls, experiments and time. Save every attempt, including failures, and skip repeats.

### 9. AI sees only the oldest 100 rows (`head(100)`): High
- **Where:** line 15
- **Root cause:** `head(100)` puts the first 100 rows of the file into the prompt.
- **Consequence:** with data from January 2015 to July 2024, the prompt showed only January to May 2015.
- **Fix:** send a short summary of the whole training period instead of raw rows.

### 10. `NaN` signals hide losing days: High
- **Where:** lines 26–28
- **Root cause:** in pandas, `.mean()` and `.std()` silently ignore `NaN`. If the AI's code outputs `NaN` instead of `0`, those days are left out of the Sharpe calculation.
- **Consequence:** the score is inflated. Code that returned `NaN` on losing days scored **20.88** on random prices.
- **Fix:** `signal = signal.fillna(0)`.

### 11. No benchmark comparison (Buy & Hold): High (*by reading*)
- **Where:** lines 24–31
- **Root cause:** the score is never compared with simply buying and holding.
- **Consequence:** if the stock went up 50% and the strategy made 10%, the strategy is useless, but the agent does not notice.
- **Fix:** calculate Buy & Hold over the same dates and check whether the strategy beat it.

### 12. No limit on bet size (unclipped signals): Medium (*by reading*)
- **Where:** line 26
- **Root cause:** nothing stops the AI's code from outputting `signal = 1000` (1000x leverage) instead of `1`, `0` or `-1`.
- **Consequence:** the Sharpe ratio is the same for any constant bet size, so a strategy that could lose everything looks as safe as a normal one. If the bet size changes from day to day, a few huge bets decide the whole score.
- **Fix:** `signal = signal.clip(-1, 1)`, and track Max Drawdown alongside Sharpe.

### 13. `memory.json` gets wiped on restart: High
- **Where:** lines 8 and 43–44
- **Root cause:** `self.memory = []` always starts empty, and `open("memory.json", "w")` overwrites the file when a new best score is found.
- **Consequence:** after a restart, the agent does not know its earlier ideas (confirmed in demo 1), and the next save destroys them.
- **Fix:** load the saved memory in `__init__` if it exists.
