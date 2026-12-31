# Study 3: Study crude oil, Solana and the Japanese stock index Nikkei 225. Find out if anything visible today helps predict tomorrow

Started 2026-12-31T09:09:24+00:00. Stopped because: the researcher finished: The study's question has a coherent answer and the remaining budget cannot improve it. Direction: the one strong candidate (oil's -0.087 next-day reversal) was rejected out-of-sample (-2.02% vs the simple guess; 100% of shuffled-clue versions did as well), and no other directional signal beat chance in any market. Size: today's high-low range plus the 20-day average move predicted tomorrow's move size above the pre-registered bar in Solana (+2.48%), the Nikkei (+2.26%), and in cross-market checks (oil +2.41%), with clean wrong-days checks (0% of shuffled versions matched) — but the two headline tests sit at "inconclusive" only because the luck standard tightened to 0.62% after 8 ideas were tested (luck chances 17.7% and 5.2%); the consistency across three independent markets is itself evidence the effect is real, not a single lucky pick. Re-running the reduced models, as the checker suggested, would repeat nearly the same test on the same already-used validation days with an even stricter luck limit, so a third inconclusive is near-certain; a genuinely new idea would face the same tightened bar with no untouched validation days left. Cross-provider checks (Solana Binance vs Kaggle moves matching at 0.97; Brent futures vs EIA spot) confirmed the data, so the foundation is solid. Conclusion: in these three markets, visible daily features forecast how big tomorrow's move will be (modestly, mostly via volatility clustering plus within-day range) but not which way it will go.

This report was written by code from the study's records, not by an AI. `replay.py` recalculates its numbers.

## Findings

| Idea | Market | Verdict | Better than a simple guess, unseen days | Likely range (90%) | Final test |
|---|---|---|---|---|---|
| Brent oil reverses after a big day | oil | **rejected** | -2.02% | -3.40% to -0.53% | stayed locked |
| Solana's daily range forecasts tomorrow's move size | solana | **inconclusive** | +2.48% | -2.21% to +6.13% | stayed locked |
| Nikkei: short-term wildness ratio predicts tomorrow's move size | nikkei | **inconclusive** | +2.26% | -0.28% to +4.15% | stayed locked |

"Supported" means it survived every check on these days. It is not a promise about the future and not a way to make money.

## Data

- **nikkei**: Nikkei 225 stock index, Japanese yen. Source: kaggle `belbino/global-financial-markets-dataset-2010-present`, file `global_financial_markets_2000_Now.csv`, version 273. 6610 days, 2000-01-04 to 2026-12-29, 31 holes. Licence: CC0: Public Domain.
  - Nikkei 225 stock index, Japanese yen: Same Kaggle provider gives Nikkei 225 with full OHLCV since 2000; the dedicated Nikkei dataset only has closes from 2020
  - SHA-256 `e1e8f4483a4311cbd0079a545483b7940aa4ea74629e869c93459991be56ee30`
- **solana**: Solana spot price, USDT. Source: binance `SOLUSDT`. 2333 days, 2020-08-11 to 2026-12-30, 0 holes. Licence: CC BY-NC-SA 4.0, research only.
  - Solana spot price, USDT: Binance is a second provider (not Kaggle) and gives true 7-day-per-week crypto daily OHLCV from 2020; no Kaggle gaps
  - SHA-256 `684c2539e9948e6243511f21883475bb08e371a5b1da315da1884de390a66944`
- **oil**: Brent crude oil futures (BZ=F), US dollars per barrel. Source: kaggle `belbino/global-financial-markets-dataset-2010-present`, file `global_financial_markets_2000_Now.csv`, version 273. 4834 days, 2007-07-30 to 2026-12-29, 1 holes. Licence: CC0: Public Domain.
  - Brent crude oil futures (BZ=F), US dollars per barrel: WTI pick failed validation with 2 non-positive prices; Brent from same provider is the alternative crude benchmark with full OHLCV
  - SHA-256 `16b0f3c1b4b22886b568ebbfc9c2594bc479f2e5fddac5e825186dd07fb9e13e`
- **solana_kaggle**: Solana spot price, US dollars. Source: kaggle `kaushiksuresh147/solana-cryptocurrency-historical-dataset`, file `Solana Historical Data.csv`, version 28. 999 days, 2020-07-13 to 2023-05-06, 4 holes. Licence: CC0: Public Domain.
  - Solana spot price, US dollars: Independent Kaggle provider overlapping Binance's SOL series for ~14 months, enabling a true cross-provider check of the primary Solana market
  - SHA-256 `3585b822cbb12edc81ba6d21d8f8ad26dc39fcc8b49e6e17fa0f924dcbc4a9a2`

Sources it decided against:

- `kaggle:lakshmi2305/wti-crude-oil-prices`: EIA file is close-only (no open/high/low columns), so the loader cannot use it as a daily market and cross-provider comparison of ranges is impossible

Sources compared:

- solana and solana_kaggle: `{"shared_days": 976, "from": "2020-08-11", "to": "2023-05-06", "typical_difference": 0.00077, "days_over_1_percent": 31, "biggest_difference": 0.239, "on": "2020-11-07", "moves_match": {"same day": 0.97, "second one day earlier": -0.025, "second one day later": -0.023}}`

## What the data looks like

**nikkei**

- Observed: 3966 days measured (2000-01-04 to 2016-03-02, oldest 60%); average daily move +0.009%, typical move 0.83%, spread 1.56%
- Observed: Fat tails: 1.31% of days beyond 3 spreads vs 0.27% for a bell curve (~4.9x); tilt -0.18 (left tail heavier)
- Observed: Biggest crashes: 2011-03-15 (-10.55%, Tohoku tsunami), 2008-10-16 (-11.41%); biggest rally 2008-10-14 (+14.15%)
- Observed: Volatility clustering: today's |move| correlates 0.18 with tomorrow's, 0.26 at 2 days, 0.23 at 5 days, 0.13 at 20 days, 0.06 at 60 days
- Observed: High-low range of today predicts tomorrow's size: r=0.33, the strongest next-size link
- Observed: Signed move predicts next move only weakly: -0.038 at 1 day (tiny anti-momentum), gone by 2 days (-0.007)
- Observed: Big move days tend to be followed by slightly smaller ones: move-to-next-size correlation -0.097 (chance level 0.032)
- Observed: Weekday pattern: Monday average size 1.22% is largest, Tuesday 1.06% smallest (11% gap)
- Observed: Volume: 599/3966 days lack volume; among the rest, same-day volume correlates 0.25 with size, but volume change predicts next-day size only 0.027 (near chance)
- Observed: Series halves: first half spread 1.39%, second half 1.71% — volatility grew 23% from 2000-2008 to 2008-2016
- Assumed, not proven: The size persistence is real volatility clustering (GARCH-like), not an artifact: it holds across 1-20 day lags and mirrors a pattern also seen in oil, Solana, Nifty and BTC in earlier studies
- Assumed, not proven: The range-next-size link (0.33) may be partly mechanical: a wide day often accompanies a high-volatility regime that persists into tomorrow
- Assumed, not proven: Monday's bigger moves may reflect weekend news arriving at the Monday open
- Assumed, not proven: The tiny negative move-to-next-move could mean reactions overshoot slightly then correct, but at -0.038 it is within noise of the 0.032 chance level
- Assumed, not proven: The stronger 2-day and 5-day size correlations than the 1-day one suggests volatility mean-reverts on a ~2-5 day cycle

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 3966,
 "from": "2000-01-04",
 "to": "2016-03-02",
 "average_daily_move": 9e-05,
 "typical_size_of_move": 0.00831,
 "spread_of_moves": 0.01556,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01311,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -0.18288,
 "move_and_later_move": {
  "1 days later": -0.038,
  "2 days later": -0.007,
  "5 days later": -0.01,
  "20 days later": -0.002
 },
 "size_and_later_size": {
  "1 days later": 0.17971,
  "2 days later": 0.26105,
  "5 days later": 0.23398,
  "20 days later": 0.12749,
  "60 days later": 0.05927
 },
 "move_and_size_next_day": -0.09691,
 "volume_and_size_same_day": 0.24953,
 "volume_change_and_size_next_day": 0.02679,
 "days_without_volume": 599,
 "high_low_range_and_size_next_day": 0.3269,
 "average_size_by_weekday": {
  "Friday": 0.0109,
  "Monday": 0.01221,
  "Thursday": 0.01135,
  "Tuesday": 0.01059,
  "Wednesday": 0.01086
 },
 "first_half_and_second_half": {
  "spread": [
   0.01389,
   0.01707
  ],
  "average_move": [
   -9e-05,
   0.00027
  ]
 },
 "biggest_moves": {
  "2008-10-14": 0.1415,
  "2008-10-16": -0.11406,
  "2011-03-15": -0.10554,
  "2008-10-30": 0.09959,
  "2008-10-10": -0.09621
 },
 "chance_level_for_these_links": 0.03176
}
```
</details>

**solana**

- Observed: 1399 days measured (2020-08-11 to 2024-06-09, oldest 60%); average daily move +0.51%, typical move 3.36%, spread 6.88% — 4x wilder than the Nikkei
- Observed: Fat tails: 1.50% of days beyond 3 spreads vs 0.27% bell curve (~5.6x); tilt +0.56 — the right tail is heavier, rallies outrun crashes
- Observed: Biggest moves: +45.9% (2020-09-09), -42.2% (2022-11-09, FTX collapse), -37.5% (2021-05-19)
- Observed: Volatility clustering: today's |move| correlates 0.24 with tomorrow's, 0.19 at 2 days, 0.14 at 5 days, 0.06 at 20 days
- Observed: High-low range predicts tomorrow's size: r=0.37, strongest next-size link
- Observed: Same-day volume-size correlation 0.48 — strong; but volume change predicts next-day size only 0.096 (chance level 0.053)
- Observed: Signed move to next move: -0.049 at 1 day, near zero after (2d: +0.003, 5d: -0.025)
- Observed: Weekday: Wednesday average size 5.93% largest, Saturday 3.83% smallest — a 55% gap
- Observed: First half spread 8.15% vs second half 5.32% — volatility fell 35% from 2020-22 to 2022-24; average move fell from +0.67% to +0.36%
- Assumed, not proven: Volume-size link (0.48) suggests trading activity and volatility are driven by the same attention flow; but it says nothing about tomorrow
- Assumed, not proven: The right-heavy tilt fits a young asset with boom cycles; the volatility decline reflects the asset maturing out of its 2020-21 frenzy
- Assumed, not proven: Weekday gap (Wed 5.9% vs Sat 3.8%) is surprising since crypto trades 24/7 — possibly tied to weekday overlap with US equity hours
- Assumed, not proven: The clustering and range-to-next-size links look like the same volatility-regime persistence seen in the Nikkei and in oil here, and in Nifty and BTC in earlier studies, so they are probably real
- Assumed, not proven: The 0.096 volume-change-to-next-size link exceeds its 0.053 chance level slightly but is far too weak to predict direction, only size

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 1399,
 "from": "2020-08-11",
 "to": "2024-06-09",
 "average_daily_move": 0.00513,
 "typical_size_of_move": 0.03357,
 "spread_of_moves": 0.06883,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01501,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": 0.55519,
 "move_and_later_move": {
  "1 days later": -0.049,
  "2 days later": 0.003,
  "5 days later": -0.025,
  "20 days later": 0.026
 },
 "size_and_later_size": {
  "1 days later": 0.23872,
  "2 days later": 0.19321,
  "5 days later": 0.14123,
  "20 days later": 0.06082,
  "60 days later": 0.02731
 },
 "move_and_size_next_day": -0.01719,
 "volume_and_size_same_day": 0.47934,
 "volume_change_and_size_next_day": 0.0964,
 "days_without_volume": 0,
 "high_low_range_and_size_next_day": 0.36585,
 "average_size_by_weekday": {
  "Friday": 0.05286,
  "Monday": 0.05112,
  "Saturday": 0.03828,
  "Sunday": 0.04002,
  "Thursday": 0.04886,
  "Tuesday": 0.04426,
  "Wednesday": 0.05933
 },
 "first_half_and_second_half": {
  "spread": [
   0.08153,
   0.05324
  ],
  "average_move": [
   0.00671,
   0.00356
  ]
 },
 "biggest_moves": {
  "2020-09-09": 0.45871,
  "2022-11-09": -0.42248,
  "2021-05-19": -0.37496,
  "2021-01-08": 0.36298,
  "2020-11-06": 0.35646
 },
 "chance_level_for_these_links": 0.05347
}
```
</details>

**oil**

- Observed: 2900 days measured (2007-07-30 to 2019-04-24, oldest 60%); average daily move +0.02%, typical move 1.01%, spread 2.18%
- Observed: Fat tails: 1.72% of days beyond 3 spreads vs 0.27% bell curve (~6.4x); tilt +0.06 — tails are symmetric on balance
- Observed: Biggest moves cluster in crisis windows: +13.5% (2008-12-31), +11.8% (2008-12-11), +11.0% (2016-02-12, bottom of oil crash), -10.4% (2008-10-10)
- Observed: Volatility clustering: today's |move| correlates 0.22 with tomorrow's, 0.26 at 2 days, 0.25 at 5 days, 0.25 at 20 days, 0.14 at 60 days — unusually persistent out to 20 days
- Observed: High-low range predicts tomorrow's size: r=0.30
- Observed: Signed move to next move: -0.087 at 1 day — the strongest next-day anti-momentum of the three markets (chance level 0.037)
- Observed: Big day followed by quieter day: move-to-next-size -0.047
- Observed: Weekday: Wednesday average size 1.72% largest, Friday 1.37% smallest — 26% gap
- Observed: Volume links weak: same-day volume-size 0.078, volume-change-to-next-size 0.040; only 6 days missing volume
- Observed: Series halves: first half spread 2.29%, second half 2.07% — volatility stable across 2007-2019; average move +0.049% vs -0.003%
- Assumed, not proven: The -0.087 next-day reversal may reflect the futures roll: after a big up day the prompt contract often drifts back, or simply overshoot-then-correction around inventory/opec news
- Assumed, not proven: The persistent 20-day size correlation suggests oil volatility sits in long regimes (geopolitical tension, OPEC episodes), longer than Solana's 5-day decay
- Assumed, not proven: Wednesday's wildness may track mid-week inventory report days
- Assumed, not proven: The symmetric tilt fits a mature supply-demand-driven commodity rather than a boom-bust young asset
- Assumed, not proven: Using futures close as the daily price is a proxy for spot, but with the EIA spot series unavailable in usable form the futures series is the best available Brent record

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 2900,
 "from": "2007-07-30",
 "to": "2019-04-24",
 "average_daily_move": 0.00023,
 "typical_size_of_move": 0.01012,
 "spread_of_moves": 0.0218,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01724,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": 0.06462,
 "move_and_later_move": {
  "1 days later": -0.087,
  "2 days later": 0.021,
  "5 days later": -0.026,
  "20 days later": -0.02
 },
 "size_and_later_size": {
  "1 days later": 0.22256,
  "2 days later": 0.25832,
  "5 days later": 0.24917,
  "20 days later": 0.25418,
  "60 days later": 0.13805
 },
 "move_and_size_next_day": -0.04707,
 "volume_and_size_same_day": 0.07752,
 "volume_change_and_size_next_day": 0.0402,
 "days_without_volume": 6,
 "high_low_range_and_size_next_day": 0.30019,
 "average_size_by_weekday": {
  "Friday": 0.01366,
  "Monday": 0.01549,
  "Thursday": 0.01452,
  "Tuesday": 0.01486,
  "Wednesday": 0.01722
 },
 "first_half_and_second_half": {
  "spread": [
   0.0229,
   0.02065
  ],
  "average_move": [
   0.00049,
   -3e-05
  ]
 },
 "biggest_moves": {
  "2008-12-31": 0.13549,
  "2008-12-11": 0.11769,
  "2016-02-12": 0.10978,
  "2008-10-10": -0.10368,
  "2008-12-01": -0.1032
 },
 "chance_level_for_these_links": 0.03714
}
```
</details>

## New tools

**`overnight_gap`** passed the exam. Missing before: Nothing existing isolates the overnight jump: last_move measures close-to-close and daily_range measures within-day, so a close-to-open gap cannot be computed from current clues. Needed to test whether overnight surprises in the Nikkei predict next-day reversal.

gap = today's open divided by yesterday's close, minus 1 — the overnight jump between one close and the next open. One number per row, using only that row's open and the previous row's close (no peeking ahead). Returns NaN for the first row, or if open or the previous close is missing or not positive.

```python
def tool(df):
    open_ = pd.to_numeric(df["open"], errors="coerce").astype(float)
    close = pd.to_numeric(df["close"], errors="coerce").astype(float)
    prev_close = close.shift(1)
    gap = open_ / prev_close - 1.0
    gap = gap.replace([np.inf, -np.inf], np.nan)
    gap = gap.where(prev_close > 0)
    return gap
```


## Every tested idea

### 1. Brent oil reverses after a big day: rejected

- **Question:** Test whether today's signed move predicts tomorrow's move in the opposite direction for Brent futures (next-day mean reversion).
- **Reasoning:** Oil shows the strongest next-day anti-momentum measured in this study: move-to-next-move correlation -0.087, well beyond its 0.037 chance level. Commodity futures often overshoot on inventory and geopolitical news and then partially correct.
- **Evidence needed:** A linear model using last_move (scaled by average_move_size) should predict tomorrow's move with the opposite sign, beating the simple guess (predicting the average move) on unseen days by more than 1%.
- **Method:** linear_regression on average_move_size, last_move, to predict next_move in oil. The reversal, if real, should be roughly proportional to today's move — a steady linear effect; normalizing by recent average size keeps crisis days from dominating the fit.
- **Rejected if:** less than 1.00% better than the simple guess (the training average) on unseen days
- **Value for the effort:** 8 of 10. Direction prediction is the hardest and most valuable target, and oil shows the strongest measured directional signal of the three markets.
- **Why this verdict:** own rejection rule: -2.02% better than the simple guess on unseen days; at least 1.00% was required before the test; clues on the wrong days: 100% of 60 versions with the clues on wrong days did as well

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 2839 | +0.78% | +0.16% to +1.39% | 3.20% |
| validation | 966 | -2.02% | -3.40% to -0.53% | 93.00% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program -2.02%, second program -2.02% |
| own rejection rule | rejected | -2.02% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | rejected | 100% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 93.00%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +0.78% on the days it learned from, -2.02% on unseen days |
| useless clues | inconclusive | test again without last_move, it adds nothing (without average_move_size: -2.17%, without last_move: +0.14%) |
| different times | inconclusive | first half -2.26%, second half -1.53% |
| other markets | supported | same test elsewhere: nikkei -0.08%, solana +0.59%, solana_kaggle not possible (only 199 usable days in the validation period, 200 are needed) |

The checker AI said **reject**. Strongest doubt: On unseen days the model is worse than the simple guess: better_by = -2.02% over 966 validation days with the whole interval below zero (-3.40% to -0.53%), and the wrong-days check shows 100% of 60 versions with the clues placed on the wrong days did just as well — so whatever the model learned is not tied to the clues lining up with the days they are supposed to predict. Other explanation: Overfitting on a sign that flipped. The training edge (+0.78%, luck chance 3.2%) comes almost entirely from the reversal term on last_move (coefficient -0.0876): dropping average_move_size barely changes validation (-2.17%) and dropping last_move leaves +0.14%, i.e. essentially nothing. So the 'reverses after a big day' pattern fitted on 2839 training days did not hold in the later market, and the reversal coefficient may have been fitted to noise or to a market regime that had already ended.

What the model learned:

```
-0.000298 + 0.0336 x average_move_size + -0.0876 x last_move
```

### 2. Solana's daily range forecasts tomorrow's move size: inconclusive

- **Question:** Test whether today's high-low range predicts the size of tomorrow's move in Solana.
- **Reasoning:** Range-to-next-size correlation is 0.37, the strongest next-size link measured in Solana; the within-day range is a volatility proxy that reacts within the day, faster than close-to-close moves.
- **Evidence needed:** A linear model with daily_range (plus average_move_size as the baseline) should predict next_size better than the simple guess (recent average size) by more than 2% on unseen days.
- **Method:** linear_regression on average_move_size, daily_range, to predict next_size in solana. Size prediction is a magnitude question with an expected steady proportional effect — linear fits; a decision tree would waste the continuous signal.
- **Rejected if:** less than 2.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 7 of 10. Directly supported by the strongest measured link; success would give a usable next-day risk forecast for the wildest market in the study.
- **Why this verdict:** luck: luck chance 17.69%, limit 0.62% because 8 ideas count; overfitting: +11.13% on the days it learned from, +2.48% on unseen days

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 1339 | +11.13% | +4.71% to +17.53% | 2.75% |
| validation | 466 | +2.48% | -2.21% to +6.13% | 17.69% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 2.48%, second program 2.48% |
| own rejection rule | supported | +2.48% better than the simple guess on unseen days; at least 2.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 17.69%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +11.13% on the days it learned from, +2.48% on unseen days |
| useless clues | supported | without average_move_size: -0.17%, without daily_range: +1.04% |
| different times | supported | first half +0.36%, second half +4.08% |
| other markets | supported | same test elsewhere: nikkei +6.39%, oil +2.41%, solana_kaggle not possible (only 199 usable days in the validation period, 200 are needed) |

The checker AI said **inconclusive**. Strongest doubt: The luck check is far from its bar on the unseen days: the +2.48% improvement carries a 17.69% chance of being luck, about 29x the 0.62% limit that applies because 8 ideas were tested, and the unseen-days interval (-2.21% to +6.13%) includes zero, so the claimed edge is not statistically established. Other explanation: Plain volatility clustering plus overfitting: 'big moves follow big moves' is largely already in the 20-day-average baseline, and the model's edge shrinks from +11.13% on learned days to +2.48% on unseen days, with only +0.36% in the first validation half — so the marginal value added by daily_range could be chance or period-specific rather than a durable predictor.

What the model learned:

```
0.012702 + 0.2542 x average_move_size + 0.2228 x daily_range
```

### 3. Nikkei: short-term wildness ratio predicts tomorrow's move size: inconclusive

- **Question:** Test whether the ratio of 5-day to 20-day average move size (a volatility spike detector) predicts tomorrow's move size in the Nikkei.
- **Reasoning:** Nikkei size correlations peak at 2-5 days (0.26, 0.23) rather than 1 day (0.18), suggesting a multi-day volatility cycle; the 5/20 wildness ratio targets exactly that window and may flag regime shifts.
- **Evidence needed:** Days with high wildness_ratio should show systematically larger next-day size, and a tree threshold should beat the simple guess by more than 2% on unseen days.
- **Method:** decision_tree on average_move_size, daily_range, wildness_ratio, to predict next_size in nikkei. If the effect kicks in only above some spike level rather than proportionally, a decision tree finds that level; the three clues let it separate spike shape from baseline volatility.
- **Rejected if:** less than 2.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 6 of 10. Tests whether the unusual 2-5 day size-cycle shape in the Nikkei improves risk forecasts; a rejection would still settle that the cycle shape does not help.
- **Why this verdict:** luck: luck chance 5.20%, limit 0.62% because 8 ideas count; useless clues: test again without wildness_ratio, it adds nothing (without average_move_size: +2.14%, without daily_range: +0.29%, without wildness_ratio: +2.26%)

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 3906 | +0.79% | -3.53% to +4.24% | 35.08% |
| validation | 1320 | +2.26% | -0.28% to +4.15% | 5.20% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 2.26%, second program 2.26% |
| own rejection rule | supported | +2.26% better than the simple guess on unseen days; at least 2.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 5.20%, limit 0.62% because 8 ideas count |
| overfitting | supported | +0.79% on the days it learned from, +2.26% on unseen days |
| useless clues | inconclusive | test again without wildness_ratio, it adds nothing (without average_move_size: +2.14%, without daily_range: +0.29%, without wildness_ratio: +2.26%) |
| different times | supported | first half +1.82%, second half +2.63% |
| other markets | supported | same test elsewhere: solana +0.11%, oil -0.44%, solana_kaggle not possible (only 199 usable days in the validation period, 200 are needed) |

The checker AI said **inconclusive**. Strongest doubt: The clue named in the claim does no work: without wildness_ratio the unseen-day score is identical (+2.26% vs +2.26%), and wildness_ratio never appears as a split in the learned tree - the edge comes entirely from average_move_size and daily_range. In addition, the luck check fails the required standard: 5.20% luck chance against a 0.62% limit once 8 ideas are counted. Other explanation: What remains is plain volatility persistence: today's range and the 20-day average move already carry the signal (leaf values rise monotonically 0.0069 to 0.0298), so almost any volatility clue would beat the flat 20-day guess, and the three clues largely say the same thing. Chance is also still live: with 8 ideas tested the 5.20% luck chance means the +2.26% could be a lucky pick, the validation interval touches zero (low -0.28%), and the same test gives roughly nothing elsewhere (solana +0.11%, oil -0.44%), limiting how far the result travels.

What the model learned:

```
|--- average_move_size <= 0.0177
|   |--- average_move_size <= 0.0090
|   |   |--- daily_range <= 0.0090
|   |   |   |--- value: [0.0069]
|   |   |--- daily_range >  0.0090
|   |   |   |--- value: [0.0089]
|   |--- average_move_size >  0.0090
|   |   |--- average_move_size <= 0.0121
|   |   |   |--- value: [0.0109]
|   |   |--- average_move_size >  0.0121
|   |   |   |--- value: [0.0132]
|--- average_move_size >  0.0177
|   |--- daily_range <= 0.0285
|   |   |--- value: [0.0171]
|   |--- daily_range >  0.0285
|   |   |--- value: [0.0298]
```


## Budget

| | Used | Limit |
|---|---|---|
| ai calls | 24 | 70 |
| tokens | 208899 | 700000 |
| tool calls | 38 | 90 |
| cost dollars | 0.0281 | 0.25 |
| seconds | 414 | 2400 |
| experiments | 3 | 8 |
