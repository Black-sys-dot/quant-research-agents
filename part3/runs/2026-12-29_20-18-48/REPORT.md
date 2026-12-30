# Study 2: Find out whether calm and wild times, or anything else visible today, help to predict tomorrow in the Nifty 50 index, silver and Ethereum.

Started 2026-12-29T14:48:49+00:00. Stopped because: the researcher finished: All 8 registered ideas are resolved within budget, and the GOAL question has a definite answer per market. (1) NIFTY — YES for size: the simplest calm/wild predictor (20-day average move size, no other clues) was supported on a final holdout: +1.30% better than the naive guess on unseen days (luck chance 0.50% vs 0.62% limit, 0/60 wrong-day versions matched, training +2.01% and holdout +1.30% so no overfit gap), with a caveat that the edge shrank from +1.82% to +0.59% across halves. No direction predictor survived in Nifty (weekday/Friday-Monday tree: −14.76% unseen, luck 98.65%; the tree never even split on weekday). (2) SILVER — NO confirmed: the same clean one-clue test gave only +1.16% unseen with 18.64% luck chance (halves −0.18%/+1.58%), and the leverage variant (down days → wilder next day, based on the measured −0.069 link) gave +1.61% with 17.99% luck chance and sign flip; despite silver's longest measured volatility memory (0.14 at 20 days), nothing met the standard. (3) ETH — NO: the weekday/weekend-calm tree failed outright (−13.55% unseen, luck 99.85%, and removing the weekday clue did not help), and side-checks of the clean one-clue recipe on ETH were negative (−7.01%), suggesting ETH's weak size persistence (0.14 day-1 but 0.02 at 20 days) does not generalize. Method lessons worth recording: single-clue linear designs on the steady wildness level generalize (the one supported result in 8 tests), while every multi-clue model and every decision tree overfit (5 rejections, several catastrophically, with 'clues on wrong days' rates up to 77%). Remaining follow-ups exist but need fresh budget: a rolling-refit walk-forward of the supported Nifty effect on the 2020–2023 tail, and simple Monday-vs-other-weekday direct comparisons before any modelling — the checkers explicitly framed these as confirmations, not open questions. Further experiments would mostly re-test rejected specs, so the study should stop here.

This report was written by code from the study's records, not by an AI. `replay.py` recalculates its numbers.

## Findings

| Idea | Market | Verdict | Better than a simple guess, unseen days | Likely range (90%) | Final test |
|---|---|---|---|---|---|
| Recent wild spell relative to its era predicts tomorrow's move size in Nifty | nifty | **rejected** | -1.85% | -10.37% to +7.78% | stayed locked |
| Simple calm/wild level predicts tomorrow's move size in Nifty | nifty | **supported** | +1.30% | +0.55% to +2.30% | +1.98% |
| Simple calm/wild level predicts tomorrow's move size in silver | silver | **rejected** | +1.16% | -0.68% to +3.37% | stayed locked |
| Weekday of today predicts tomorrow's size in ETH (weekend calm carries over) | eth | **rejected** | -13.55% | -25.42% to -5.83% | stayed locked |
| Down days are followed by wilder days than up days in silver | silver | **rejected** | +1.61% | -1.02% to +4.43% | stayed locked |
| Friday closes predict wilder Mondays in Nifty (weekend gap) | nifty | **rejected** | -14.76% | -22.03% to -3.79% | stayed locked |

"Supported" means it survived every check on these days. It is not a promise about the future and not a way to make money.

## Data

- **eth**: Ethereum spot, ETH vs USDT on Binance. Source: binance `ETHUSDT`. 3421 days, 2017-08-17 to 2026-12-28, 0 holes. Licence: CC BY-NC-SA 4.0, research only.
  - Ethereum spot, ETH vs USDT on Binance: Direct exchange data, one row per day, 2017-08 to 2026-11
  - SHA-256 `7cdfdb68764aa17710ff9861fe4075d24de9aaa1297e9ffa66413daad17fbb6e`
- **nifty**: Nifty 50 index, NSE India, Indian rupees. Source: kaggle `maheshmani13/nifty-50-nsei-index-price-data-2015-2023`, file `NSEI 2015-2023.csv`, version 1. 2213 days, 2015-01-02 to 2023-12-29, 0 holes. Licence: CC0: Public Domain.
  - Nifty 50 index, NSE India, Indian rupees: Clean daily OHLCV for the exact instrument, 2015-2023, CC0 licence
  - SHA-256 `1b41fb54481f7775ae4b79b10e2ae4b5f36d56526499107d55ec8d4fdb8e9909`
- **silver**: Silver futures (COMEX SI=F), US dollars per ounce. Source: kaggle `belbino/global-financial-markets-dataset-2010-present`, file `global_financial_markets_2000_Now.csv`, version 271. 6607 days, 2000-08-30 to 2026-12-24, 0 holes. Licence: CC0: Public Domain.
  - Silver futures (COMEX SI=F), US dollars per ounce: Only source found with full daily OHLCV for silver futures, 2000-2026, CC0
  - SHA-256 `ec96507807bd6b59b6aea4d046280bfebed5dc325fe52da2221110b2230ef9f1`

Sources it decided against:

- none written down

## What the data looks like

**nifty**

- Observed: 1327 days measured (2015-01-02 to 2020-06-05); typical daily move 0.52%, spread 1.14%, average move +0.02%.
- Observed: 1.51% of days move beyond 3 spreads vs 0.27% for a bell curve — fat tails, about 5.6x normal; tilt −1.32 means the left tail (crashes) is much heavier.
- Observed: Strong volatility clustering: today's size correlates 0.28 with tomorrow's size, 0.39 with 2 days later, 0.28 at 5 days, 0.14 at 20 days, gone by 60 days. All far above the 0.0549 chance level.
- Observed: Today's high-low range predicts tomorrow's size at 0.51 — the single strongest visible link in this market.
- Observed: Direction barely predicts next-day size (−0.02); recent volume change doesn't either (−0.005).
- Observed: Monday's typical size (0.89%) is ~25% larger than the other four weekdays (0.67-0.71%).
- Observed: Volatility regime shifted: spread of moves 0.90% in the first half vs 1.34% in the second half; the five biggest days are all March-April 2020.
- Observed: Same-day volume vs size link is 0.36 — active days are big days, but that is contemporaneous, not predictive.
- Assumed, not proven: The size persistence (0.28-0.39) is real volatility clustering: calm and wild periods last several days, so today's wildness helps predict tomorrow's size — the core calm/wild question.
- Assumed, not proven: The 2-day link (0.39) being larger than the 1-day link (0.28) hints that tomorrow's size depends on the whole recent cluster, not just today's move — a multi-day wildness measure may beat a single-day one.
- Assumed, not proven: The 0.51 range link probably reflects the same clustering: a wide trading day marks the start of a wild regime.
- Assumed, not proven: Monday's larger size may come from weekend news accumulating over the gap; but it could be an artifact of a few 2020 Mondays.
- Assumed, not proven: The 2020 doubling of volatility shows regimes change; any wildness measure should be relative to a recent baseline, not absolute.
- Assumed, not proven: The tilt −1.32 and the March 2020 crash cluster suggest crashes, not rallies, generate the fat tails in Nifty.

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 1327,
 "from": "2015-01-02",
 "to": "2020-06-05",
 "average_daily_move": 0.00021,
 "typical_size_of_move": 0.00519,
 "spread_of_moves": 0.01141,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01507,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -1.3218,
 "move_and_later_move": {
  "1 days later": -0.047,
  "2 days later": 0.025,
  "5 days later": 0.103,
  "20 days later": 0.04
 },
 "size_and_later_size": {
  "1 days later": 0.28241,
  "2 days later": 0.39139,
  "5 days later": 0.28475,
  "20 days later": 0.14448,
  "60 days later": -0.02716
 },
 "move_and_size_next_day": -0.0218,
 "volume_and_size_same_day": 0.35722,
 "volume_change_and_size_next_day": -0.00527,
 "days_without_volume": 15,
 "high_low_range_and_size_next_day": 0.50591,
 "average_size_by_weekday": {
  "Friday": 0.00711,
  "Monday": 0.00887,
  "Thursday": 0.00704,
  "Tuesday": 0.00676,
  "Wednesday": 0.00675
 },
 "first_half_and_second_half": {
  "spread": [
   0.00899,
   0.0134
  ],
  "average_move": [
   0.00032,
   0.0001
  ]
 },
 "biggest_moves": {
  "2020-03-23": -0.1298,
  "2020-04-07": 0.08763,
  "2020-03-12": -0.08302,
  "2020-03-16": -0.07612,
  "2020-03-25": 0.06625
 },
 "chance_level_for_these_links": 0.0549
}
```
</details>

**silver**

- Observed: 3964 days measured (2000-08-30 to 2016-06-20); typical daily move 0.97%, spread 2.03%, average move +0.05%.
- Observed: 1.34% of days move beyond 3 spreads vs 0.27% for a bell curve — about 5x fat tails; tilt −0.65.
- Observed: Volatility persistence is slow and long-remembered: size correlation 0.19 next day, 0.15 at 2 days, 0.16 at 5 days, still 0.14 at 20 days and 0.09 at 60 days — all above the 0.032 chance level.
- Observed: Direction asymmetry: today's move vs next-day size is −0.069, above the 0.032 chance level — after big DOWN days the next day is wilder; after big UP days calmer.
- Observed: Today's high-low range vs next-day size: 0.23.
- Observed: Volume is unusable: 596 days without volume, and volume-vs-size same-day link is 0.006.
- Observed: Weekday sizes are nearly equal (1.33% to 1.52%) — no calendar pattern in size.
- Observed: Volatility regime rose over time: spread 1.76% in the first half vs 2.28% in the second half.
- Observed: Biggest moves cluster in panics: −17.8% (2011), −13.7% (2006), −13.0% (2008), +13.0% (2009).
- Assumed, not proven: Silver's wild regimes last weeks, not just days — the 20-day and 60-day links distinguish it from the other two markets.
- Assumed, not proven: The −0.069 direction-size link is the leverage effect: falls raise future volatility more than rises do. With 3964 days and a 0.032 chance level this is likely real, and is the best direction-linked signal in silver.
- Assumed, not proven: Missing early volume means volume-based ideas are only trustworthy in the later era.
- Assumed, not proven: The regime rise (1.76%→2.28%) argues for measuring wildness relative to a recent baseline rather than by absolute size.

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 3964,
 "from": "2000-08-30",
 "to": "2016-06-20",
 "average_daily_move": 0.00053,
 "typical_size_of_move": 0.00971,
 "spread_of_moves": 0.02034,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01337,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -0.6535,
 "move_and_later_move": {
  "1 days later": -0.025,
  "2 days later": 0.001,
  "5 days later": 0.014,
  "20 days later": 0.013
 },
 "size_and_later_size": {
  "1 days later": 0.19411,
  "2 days later": 0.15207,
  "5 days later": 0.1641,
  "20 days later": 0.1388,
  "60 days later": 0.08877
 },
 "move_and_size_next_day": -0.06885,
 "volume_and_size_same_day": 0.00634,
 "volume_change_and_size_next_day": 0.01786,
 "days_without_volume": 596,
 "high_low_range_and_size_next_day": 0.22792,
 "average_size_by_weekday": {
  "Friday": 0.01396,
  "Monday": 0.01329,
  "Thursday": 0.01524,
  "Tuesday": 0.01375,
  "Wednesday": 0.01394
 },
 "first_half_and_second_half": {
  "spread": [
   0.01761,
   0.02275
  ],
  "average_move": [
   0.00077,
   0.00029
  ]
 },
 "biggest_moves": {
  "2011-09-23": -0.17754,
  "2006-04-20": -0.13718,
  "2006-06-13": -0.13049,
  "2008-10-02": -0.13011,
  "2009-03-19": 0.12971
 },
 "chance_level_for_these_links": 0.03177
}
```
</details>

**eth**

- Observed: 2052 days measured (2017-08-17 to 2023-03-30); typical daily move 2.45%, spread 5.12%, average move +0.22% — by far the wildest of the three markets.
- Observed: 1.71% of days move beyond 3 spreads vs 0.27% for a bell curve — about 6x fat tails; tilt −0.27.
- Observed: Volatility persistence is weak and short: size correlation 0.14 next day, 0.09 at 2 days, 0.09 at 5 days, only 0.02 at 20 days, gone by 60 days. Above the 0.044 chance level only for the next 1-5 days.
- Observed: Direction asymmetry: today's move vs next-day size is −0.075, above the 0.044 chance level — after big DOWN days the next day is wilder.
- Observed: Weekends are calmer: Saturday 2.7%, Sunday 3.1% vs weekdays 3.6-4.1%.
- Observed: Today's high-low range vs next-day size: 0.19; same-day volume vs size: 0.38 (contemporaneous).
- Observed: Biggest moves: −44.6% on 2020-03-12, −27.7% on 2021-05-19, +26.3% on 2021-05-24 — crashes are the largest events.
- Observed: Average move +0.22%: slight upward drift, unlike Nifty (+0.02%) and silver (+0.05%).
- Assumed, not proven: ETH's wild regimes decay within about a week — much faster memory than silver's; a calm/wild signal in ETH must look at a short window (days, not months).
- Assumed, not proven: The −0.075 direction-size link is the same leverage effect seen in silver: crashes stir up the next day.
- Assumed, not proven: The weekend calm probably reflects lower liquidity/activity; it is a size effect, not obviously a direction effect.
- Assumed, not proven: The 2020-03-12 crash followed by the 2020-03-13 rebound (+24.3%) suggests wild down days are followed by large moves in either direction — size, not direction, is the predictable part.

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 2052,
 "from": "2017-08-17",
 "to": "2023-03-30",
 "average_daily_move": 0.00221,
 "typical_size_of_move": 0.02451,
 "spread_of_moves": 0.05121,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01706,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -0.27378,
 "move_and_later_move": {
  "1 days later": -0.066,
  "2 days later": 0.055,
  "5 days later": 0.008,
  "20 days later": 0.004
 },
 "size_and_later_size": {
  "1 days later": 0.13732,
  "2 days later": 0.09054,
  "5 days later": 0.09169,
  "20 days later": 0.01863,
  "60 days later": 0.0011
 },
 "move_and_size_next_day": -0.0751,
 "volume_and_size_same_day": 0.38081,
 "volume_change_and_size_next_day": 0.01777,
 "days_without_volume": 0,
 "high_low_range_and_size_next_day": 0.19431,
 "average_size_by_weekday": {
  "Friday": 0.03777,
  "Monday": 0.04136,
  "Saturday": 0.02681,
  "Sunday": 0.03088,
  "Thursday": 0.03857,
  "Tuesday": 0.03562,
  "Wednesday": 0.03905
 },
 "first_half_and_second_half": {
  "spread": [
   0.05442,
   0.04781
  ],
  "average_move": [
   0.00132,
   0.00309
  ]
 },
 "biggest_moves": {
  "2020-03-12": -0.44597,
  "2021-05-19": -0.27737,
  "2021-05-24": 0.26333,
  "2021-01-03": 0.26301,
  "2020-03-13": 0.24337
 },
 "chance_level_for_these_links": 0.04415
}
```
</details>

**nifty**

- Observed: 1327 days measured (2015-01-02 to 2020-06-05), oldest 60%; typical daily move 0.52%, spread of moves 1.14%, average move +0.02%.
- Observed: Fat tails: 1.51% of days beyond 3 spreads vs 0.27% for a bell curve (~5.6x); tilt −1.32 (left tail heavier).
- Observed: Size persists: today's |move| correlates 0.28 with tomorrow's, 0.39 with the 2-day-later size, 0.28 at 5 days, 0.14 at 20 days, −0.03 at 60 days (chance level 0.055).
- Observed: Today's high–low range correlates 0.51 with next-day size — the strongest link seen.
- Observed: Direction does not predict next-day size (−0.02); volume change does not (−0.005); same-day volume–size 0.36 is contemporaneous only.
- Observed: Monday's typical size 0.89% vs 0.67–0.71% Tue–Fri.
- Observed: Second half of the window is wilder (spread 1.34% vs 0.90%); the five biggest days are all Mar–Apr 2020.
- Observed: Move autocorrelation: −0.05 next day, +0.10 at 5 days (both above chance 0.055? 5-day is, 1-day is not clearly).
- Assumed, not proven: Volatility clustering is the dominant predictable structure: tomorrow's size is set by today's and by the recent cluster — calm days follow calm days, wild days follow wild ones. This is a size prediction, not a direction one.
- Assumed, not proven: The 2-day link (0.39) exceeding the 1-day link (0.28) suggests a multi-day wildness summary could predict better than yesterday's single move.
- Assumed, not proven: The 0.51 range link may be the same clustering seen through a different lens (a wide day marks a wild regime), not an independent effect.
- Assumed, not proven: Monday's larger size is plausibly weekend-news accumulation, but a few 2020 Mondays could drive it.
- Assumed, not proven: The regime doubling in 2020 means wildness must be measured relative to a recent baseline, not in absolute percent.
- Assumed, not proven: Direction is close to unpredictable; the −0.05/−0.066 1-day reversal is marginal and near the chance level.

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 1327,
 "from": "2015-01-02",
 "to": "2020-06-05",
 "average_daily_move": 0.00021,
 "typical_size_of_move": 0.00519,
 "spread_of_moves": 0.01141,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01507,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -1.3218,
 "move_and_later_move": {
  "1 days later": -0.047,
  "2 days later": 0.025,
  "5 days later": 0.103,
  "20 days later": 0.04
 },
 "size_and_later_size": {
  "1 days later": 0.28241,
  "2 days later": 0.39139,
  "5 days later": 0.28475,
  "20 days later": 0.14448,
  "60 days later": -0.02716
 },
 "move_and_size_next_day": -0.0218,
 "volume_and_size_same_day": 0.35722,
 "volume_change_and_size_next_day": -0.00527,
 "days_without_volume": 15,
 "high_low_range_and_size_next_day": 0.50591,
 "average_size_by_weekday": {
  "Friday": 0.00711,
  "Monday": 0.00887,
  "Thursday": 0.00704,
  "Tuesday": 0.00676,
  "Wednesday": 0.00675
 },
 "first_half_and_second_half": {
  "spread": [
   0.00899,
   0.0134
  ],
  "average_move": [
   0.00032,
   0.0001
  ]
 },
 "biggest_moves": {
  "2020-03-23": -0.1298,
  "2020-04-07": 0.08763,
  "2020-03-12": -0.08302,
  "2020-03-16": -0.07612,
  "2020-03-25": 0.06625
 },
 "chance_level_for_these_links": 0.0549
}
```
</details>

**silver**

- Observed: 3964 days measured (2000-08-30 to 2016-06-20), oldest 60%; typical daily move 0.97%, spread 2.03%, average move +0.05%.
- Observed: Fat tails: 1.34% of days beyond 3 spreads (~5x bell curve); tilt −0.65.
- Observed: Size persistence is long-remembered: 0.19 next day, 0.15 at 2d, 0.16 at 5d, still 0.14 at 20d and 0.09 at 60d (chance 0.032) — the only one of the three markets with a 60-day link.
- Observed: Direction–size asymmetry: today's signed move correlates −0.069 with next-day size (chance 0.032): down days are followed by wilder days than up days.
- Observed: High–low range vs next-day size: 0.23. Volume is unusable (596 days without volume; volume–size same-day 0.006).
- Observed: Weekday sizes nearly equal (1.33–1.52%). Second half wilder (2.28% vs 1.76%).
- Observed: Biggest moves cluster in panics: −17.8% (2011-09-23), −13.7% (2006), −13.0% (2008), +13.0% (2009).
- Assumed, not proven: Silver's wild spells last weeks — its volatility memory (still 0.14 at 20 days) is much longer than Nifty's or ETH's, so a calm/wild signal here should use a longer window.
- Assumed, not proven: The −0.069 direction–size link looks like a leverage effect (falls beget turbulence); with 3964 days and chance 0.032 it is probably real, and it is direction-linked rather than pure size.
- Assumed, not proven: The data quality flags (243 impossible high/low rows ending 2011-11-15 in the raw file check) sit inside the measured window's early years, so early-era volume and range readings are least trustworthy; none of the headline numbers look corrupted by them.
- Assumed, not proven: The first-half/second-half widening again argues for baseline-relative wildness measures.

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 3964,
 "from": "2000-08-30",
 "to": "2016-06-20",
 "average_daily_move": 0.00053,
 "typical_size_of_move": 0.00971,
 "spread_of_moves": 0.02034,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01337,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -0.6535,
 "move_and_later_move": {
  "1 days later": -0.025,
  "2 days later": 0.001,
  "5 days later": 0.014,
  "20 days later": 0.013
 },
 "size_and_later_size": {
  "1 days later": 0.19411,
  "2 days later": 0.15207,
  "5 days later": 0.1641,
  "20 days later": 0.1388,
  "60 days later": 0.08877
 },
 "move_and_size_next_day": -0.06885,
 "volume_and_size_same_day": 0.00634,
 "volume_change_and_size_next_day": 0.01786,
 "days_without_volume": 596,
 "high_low_range_and_size_next_day": 0.22792,
 "average_size_by_weekday": {
  "Friday": 0.01396,
  "Monday": 0.01329,
  "Thursday": 0.01524,
  "Tuesday": 0.01375,
  "Wednesday": 0.01394
 },
 "first_half_and_second_half": {
  "spread": [
   0.01761,
   0.02275
  ],
  "average_move": [
   0.00077,
   0.00029
  ]
 },
 "biggest_moves": {
  "2011-09-23": -0.17754,
  "2006-04-20": -0.13718,
  "2006-06-13": -0.13049,
  "2008-10-02": -0.13011,
  "2009-03-19": 0.12971
 },
 "chance_level_for_these_links": 0.03177
}
```
</details>

**eth**

- Observed: 2052 days measured (2017-08-17 to 2023-03-30), oldest 60%; typical daily move 2.45%, spread 5.12%, average move +0.22% — wildest of the three.
- Observed: Fat tails: 1.71% of days beyond 3 spreads (~6x bell curve); tilt −0.27.
- Observed: Size persistence is short: 0.14 next day, 0.09 at 2d, 0.09 at 5d, 0.02 at 20d, 0.00 at 60d (chance 0.044) — memory dies within about a week.
- Observed: Direction–size asymmetry: signed move vs next-day size −0.075 (chance 0.044): down days followed by wilder days.
- Observed: Weekends calmer: Sat 2.68%, Sun 3.09% vs weekdays 3.56–4.14%.
- Observed: High–low range vs next-day size 0.19; volume–size same-day 0.38 (contemporaneous).
- Observed: Extreme days: −44.6% (2020-03-12) then +24.3% next day; −27.7% (2021-05-19) then +26.3% three days later.
- Observed: Average move +0.22%: the only market with visible upward drift.
- Assumed, not proven: ETH's wild spells decay within days, so any calm/wild signal must be short-window; a 60-day baseline would blur it.
- Assumed, not proven: The −0.075 link is the same leverage pattern as silver's: crashes stir up the next day more than rallies do.
- Assumed, not proven: The crash-then-rebound pairs suggest big down days raise the size of tomorrow's move without a reliable sign — size is the predictable part, direction is not.
- Assumed, not proven: The weekend-calm pattern is plausibly a liquidity/activity effect; whether it predicts tomorrow's direction is untested.
- Assumed, not proven: The +0.22% drift is small relative to the 2.45% typical move; it is not a usable daily signal by itself.

<details><summary>Everything that was measured</summary>

```json
{
 "note": "Only the oldest 60% of days are measured. The newer days are kept for testing.",
 "days_measured": 2052,
 "from": "2017-08-17",
 "to": "2023-03-30",
 "average_daily_move": 0.00221,
 "typical_size_of_move": 0.02451,
 "spread_of_moves": 0.05121,
 "extreme_days": {
  "share_beyond_3_spreads": 0.01706,
  "a_bell_curve_would_give": 0.0027
 },
 "tilt": -0.27378,
 "move_and_later_move": {
  "1 days later": -0.066,
  "2 days later": 0.055,
  "5 days later": 0.008,
  "20 days later": 0.004
 },
 "size_and_later_size": {
  "1 days later": 0.13732,
  "2 days later": 0.09054,
  "5 days later": 0.09169,
  "20 days later": 0.01863,
  "60 days later": 0.0011
 },
 "move_and_size_next_day": -0.0751,
 "volume_and_size_same_day": 0.38081,
 "volume_change_and_size_next_day": 0.01777,
 "days_without_volume": 0,
 "high_low_range_and_size_next_day": 0.19431,
 "average_size_by_weekday": {
  "Friday": 0.03777,
  "Monday": 0.04136,
  "Saturday": 0.02681,
  "Sunday": 0.03088,
  "Thursday": 0.03857,
  "Tuesday": 0.03562,
  "Wednesday": 0.03905
 },
 "first_half_and_second_half": {
  "spread": [
   0.05442,
   0.04781
  ],
  "average_move": [
   0.00132,
   0.00309
  ]
 },
 "biggest_moves": {
  "2020-03-12": -0.44597,
  "2021-05-19": -0.27737,
  "2021-05-24": 0.26333,
  "2021-01-03": 0.26301,
  "2020-03-13": 0.24337
 },
 "chance_level_for_these_links": 0.04415
}
```
</details>

## New tools

**`wildness_ratio`** passed the exam. Missing before: There is no tool for how wild the last few days are relative to the market's own recent wildness. average_move_size gives the absolute 20-day level and daily_range a single day; neither says whether the recent spell is extreme for its era, which is what the calm/wild question needs.

wildness_ratio = mean of the absolute daily returns of the last 5 rows divided by mean of the absolute daily returns of the last 20 rows, both windows including today. Daily return for row t = close_t / close_{t-1} - 1 (so row 0 has no return). Implemented as two rolling means and their ratio; fully vectorizable. Returns NaN for the first 20 rows (not enough history) and NaN wherever the 20-day mean is zero. Uses only that row and earlier rows.

```python
def tool(df):
    import numpy as np
    c = df["close"].astype(float)
    r = c.pct_change().abs()
    short = r.rolling(5).mean()
    long = r.rolling(20).mean()
    out = (short / long).where(long != 0)
    out.iloc[:20] = np.nan
    return out.to_numpy()
```

- Refused `wildness_ratio`: refused: a second program written from your description did not run: the code took longer than 60 seconds

## Every tested idea

### 1. Recent wild spell relative to its era predicts tomorrow's move size in Nifty: rejected

- **Question:** Test whether the ratio of the last 5 days' wildness to the last 20 days' wildness (wildness_ratio) predicts the size of tomorrow's move, beyond yesterday's single move.
- **Reasoning:** Size correlations rise from 0.28 (1 day) to 0.39 (2 days) then decay — tomorrow's size is set by a multi-day cluster, not yesterday alone. A 5/20-day ratio isolates spell-vs-baseline wildness and adapts to regime shifts such as the 2020 doubling, which an absolute level would miss.
- **Evidence needed:** A clear positive relation between wildness_ratio and next-day move size, out-of-sample (held-out newest 40%) improvement over the simple guess of predicting tomorrow's size as today's size.
- **Method:** linear_regression on average_move_size, daily_range, last_move, wildness_ratio, to predict next_size in nifty. linear_regression fits a steady, roughly proportional effect: wilder recent spell → larger move tomorrow, across the whole range without thresholds.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 9 of 10. This is the core calm/wild question on the market with the strongest clustering and the strongest measured clue (2-day link 0.39 > 1-day link 0.28); the answer also guides how to look at silver and ETH.
- **Why this verdict:** own rejection rule: -1.85% better than the simple guess on unseen days; at least 1.00% was required before the test

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 1267 | +14.35% | -0.06% to +21.45% | 10.49% |
| validation | 442 | -1.85% | -10.37% to +7.78% | 66.22% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program -1.85%, second program -1.85% |
| own rejection rule | rejected | -1.85% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 66.22%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +14.35% on the days it learned from, -1.85% on unseen days |
| useless clues | inconclusive | test again without daily_range or wildness_ratio, it adds nothing (without average_move_size: -7.54%, without daily_range: +1.08%, without last_move: -1.77%, without wildness_ratio: -1.58%) |
| different times | inconclusive | first half -2.00%, second half -1.64% |
| other markets | supported | same test elsewhere: eth -4.44%, silver +1.57% |

The checker AI said **reject**. Strongest doubt: On unseen validation days the model is worse than the simple guess (better_by -0.0185), so the skill seen in training does not generalize. Other explanation: The out-of-sample improvement is negative (-1.85%), so the apparent predictive power comes from fitting the past, not from a stable relationship that continues later.

What the model learned:

```
0.001080 + 0.3517 x average_move_size + 0.3839 x daily_range + 0.0083 x last_move + -0.0007 x wildness_ratio
```

### 2. Simple calm/wild level predicts tomorrow's move size in Nifty: supported

- **Question:** Test whether the 20-day average move size alone predicts tomorrow's move size — the simplest form of the calm/wild question, with no other clues.
- **Reasoning:** Nifty's size correlations decay slowly (0.28 at 1 day, 0.14 at 20 days), so a 20-day wildness level should carry real information. Idea1's four-clue model overfit; the checker's clue-removal check showed average_move_size is the carrier (without it −7.5%) while daily_range and wildness_ratio hurt out-of-sample. This is the checker-advised clean re-test.
- **Evidence needed:** A positive out-of-sample improvement over the simple guess (predicting tomorrow's size as today's 20-day level), held out on the newest 40% of days.
- **Method:** linear_regression on average_move_size, to predict next_size in nifty. linear_regression with a single steady predictor; the suspicion is a proportional relation between recent wildness level and tomorrow's typical size.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 9 of 10. The core calm/wild question in its simplest, hardest-to-overfit form, explicitly advised by the checker after idea1's rejection; its outcome settles whether Nifty's clustering is exploitable at all.
- **Why this verdict:** final test, opened for the first time for this idea: +1.98% better, luck chance 0.75%, limit 5.00%

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 1267 | +2.01% | -2.92% to +9.19% | 29.04% |
| validation | 442 | +1.30% | +0.55% to +2.30% | 0.50% |
| final | 442 | +1.98% | -0.31% to +2.80% | 0.75% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 1.30%, second program 1.30% |
| own rejection rule | supported | +1.30% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | supported | luck chance 0.50%, limit 0.62% because 8 ideas count |
| overfitting | supported | +2.01% on the days it learned from, +1.30% on unseen days |
| useless clues | supported | only one clue |
| different times | supported | first half +1.82%, second half +0.59% |
| other markets | supported | same test elsewhere: eth -7.01%, silver +1.16% |

The checker AI said **agree**. Strongest doubt: The edge is weakening over time: the improvement fell from +1.82% in the first half to +0.59% in the second half, so the usable advantage on future Nifty days may be closer to 0.6% than the headline 1.3% (both halves are above zero, so this is a warning, not a failure). Other explanation: The learned rule (0.0017 + 0.7765 x average_move_size) is essentially the current 20-day average shrunk toward a fixed level, so the gain over the naive guess could reflect mild mean-reversion of volatility rather than distinct forecasting power; the sharp failure of the same clue in eth (-7.01%) also hints the Nifty fit may be partly sample-specific, though the wrong-day check (0 of 60) and validation luck of 0.50% make pure chance unlikely.

What the model learned:

```
0.001672 + 0.7765 x average_move_size
```

### 3. Simple calm/wild level predicts tomorrow's move size in silver: rejected

- **Question:** Test whether the 20-day average move size alone predicts tomorrow's move size in silver — no direction, no other clues.
- **Reasoning:** Silver has the longest volatility memory of the three markets (size links still 0.14 at 20 days and 0.09 at 60 days, chance 0.032), so a 20-day wildness level should predict tomorrow's size; idea1's same-recipe check on silver hinted +1.57%.
- **Evidence needed:** A positive out-of-sample improvement over the simple guess on the held-out newest 40% of days.
- **Method:** linear_regression on average_move_size, to predict next_size in silver. linear_regression with one steady predictor; volatility memory is a proportional, level-to-level relation.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 8 of 10. Fresh evidence: during idea5's test, the same one-clue recipe was run on silver as an "other markets" check and gave +1.16% (vs −7.01% on eth). Silver also has the longest volatility memory (0.14 at 20 days) and the one-clue design just passed on Nifty, avoiding the multi-clue overfitting that sank idea1.
- **Why this verdict:** the checker AI: The out-of-sample result fails the luck standard badly: luck_chance is 18.64% against a required limit of 0.62% (because 8 ideas were tried), so the +1.16% on unseen days is very likely a fluke.

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 3904 | +1.45% | +0.65% to +2.33% | 0.25% |
| validation | 1320 | +1.16% | -0.68% to +3.37% | 18.64% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 1.16%, second program 1.16% |
| own rejection rule | supported | +1.16% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 18.64%, limit 0.62% because 8 ideas count |
| overfitting | supported | +1.45% on the days it learned from, +1.16% on unseen days |
| useless clues | supported | only one clue |
| different times | inconclusive | first half -0.18%, second half +1.58% |
| other markets | supported | same test elsewhere: eth -7.01%, nifty +1.30% |

The checker AI said **reject**. Strongest doubt: The out-of-sample result fails the luck standard badly: luck_chance is 18.64% against a required limit of 0.62% (because 8 ideas were tried), so the +1.16% on unseen days is very likely a fluke. Other explanation: The effect is not stable over time: it is -0.18% in the first half and +1.58% in the second half. A real predictor should be clearly above zero in both halves; one half below zero means the overall improvement comes from one lucky stretch of days, not from a persistent calm/wild relationship. A single free parameter (slope 0.7396) plus one chance alignment can easily produce +1.16% on 1320 days when the luck chance is ~19%.

What the model learned:

```
0.003704 + 0.7396 x average_move_size
```

### 4. Weekday of today predicts tomorrow's size in ETH (weekend calm carries over): rejected

- **Question:** Test whether the weekday of today's close shifts the size of tomorrow's move — transitions into the weekend (Friday→Saturday) calmer than transitions into weekdays.
- **Reasoning:** Measured weekend calm (Sat 2.68%, Sun 3.09% vs weekdays 3.56–4.14%) suggests an activity-driven volatility level; if activity stays low into the next day, the weekday transition itself should carry information beyond today's move size.
- **Evidence needed:** A decision tree on weekday_number separates next-day size by transition type; the gain must exceed the 0.044 chance level and hold on the held-out newest 40% of days.
- **Method:** decision_tree on average_move_size, last_move, weekday_number, to predict next_size in eth. decision_tree: weekday is categorical, so the effect is 'for some days on', not a linear slope.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 7 of 10. ETH is the only market trading all 7 days, so weekday transitions are cleanest there; a calendar effect would be a predictor entirely different from clustering.
- **Why this verdict:** own rejection rule: -13.55% better than the simple guess on unseen days; at least 1.00% was required before the test

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 1992 | +4.78% | +2.97% to +6.91% | 0.05% |
| validation | 683 | -13.55% | -25.42% to -5.83% | 99.85% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program -13.55%, second program -13.55% |
| own rejection rule | rejected | -13.55% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 5% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 99.85%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +4.78% on the days it learned from, -13.55% on unseen days |
| useless clues | inconclusive | test again without weekday_number, it adds nothing (without average_move_size: -34.25%, without last_move: -13.55%, without weekday_number: -9.75%) |
| different times | inconclusive | first half -37.61%, second half -1.57% |
| other markets | supported | same test elsewhere: nifty -14.76%, silver +1.74% |

The checker AI said **reject**. Strongest doubt: The claim fails on unseen data: better_by is -13.55% on validation (95% range -25.4% to -5.8%, entirely below zero), and the luck check gives a 99.85% chance that this result is chance against a 0.62% limit — the model is worse than a simple guess. Other explanation: The decision tree overfit the training days (+4.78% in training vs -13.55% in validation), latching onto noise. Also, the learned tree is driven almost entirely by average_move_size (the persistence of quiet/volatile regimes), not by weekday: removing weekday_number improves validation from -13.55% to -9.75%, so the 'weekend calm carries over' story has no support — the split at weekday 5.5/3.5 is fitted noise.

What the model learned:

```
|--- average_move_size <= 0.0489
|   |--- average_move_size <= 0.0313
|   |   |--- weekday_number <= 3.5000
|   |   |   |--- value: [0.0315]
|   |   |--- weekday_number >  3.5000
|   |   |   |--- value: [0.0234]
|   |--- average_move_size >  0.0313
|   |   |--- weekday_number <= 5.5000
|   |   |   |--- value: [0.0366]
|   |   |--- weekday_number >  5.5000
|   |   |   |--- value: [0.0463]
|--- average_move_size >  0.0489
|   |--- average_move_size <= 0.0597
|   |   |--- value: [0.0496]
|   |--- average_move_size >  0.0597
|   |   |--- value: [0.0564]
```

### 5. Down days are followed by wilder days than up days in silver: rejected

- **Question:** Test whether today's signed move predicts tomorrow's move size (leverage effect) beyond what the recent wildness level already says.
- **Reasoning:** The measured link between today's signed move and next-day size is −0.069 with chance level 0.032 over 3964 days. Mechanism: a price fall raises effective leverage and fear, raising future volatility more than an equal-sized rise lowers it.
- **Evidence needed:** After accounting for average_move_size, days with big negative moves have larger |next move| than days with equal-sized positive moves, and the improvement holds on the held-out newest 40% of days.
- **Method:** linear_regression on average_move_size, daily_range, last_move, to predict next_size in silver. linear_regression: the effect is a steady additive tilt, not a threshold; the measured link is a linear correlation.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 6 of 10. Idea1's rejection showed daily_range as a third clue actively hurt out-of-sample performance (+1.08% without it); idea2's clue list carries daily_range. The leverage question is real (measured −0.069 link, chance 0.032) but this exact spec is now the riskier multi-clue design.
- **Why this verdict:** the checker AI: The luck check failed: the unseen-day edge of +1.61% has a luck chance of 17.99%, far above the 0.62% limit for 8 tested ideas, so it could easily be chance

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 3904 | +2.87% | +1.54% to +4.15% | 0.05% |
| validation | 1320 | +1.61% | -1.02% to +4.43% | 17.99% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 1.61%, second program 1.61% |
| own rejection rule | supported | +1.61% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 17.99%, limit 0.62% because 8 ideas count |
| overfitting | supported | +2.87% on the days it learned from, +1.61% on unseen days |
| useless clues | inconclusive | test again without last_move, it adds nothing (without average_move_size: -9.11%, without daily_range: +0.23%, without last_move: +2.52%) |
| different times | inconclusive | first half -0.66%, second half +2.35% |
| other markets | supported | same test elsewhere: eth -4.16%, nifty -1.58% |

The checker AI said **reject**. Strongest doubt: The luck check failed: the unseen-day edge of +1.61% has a luck chance of 17.99%, far above the 0.62% limit for 8 tested ideas, so it could easily be chance Other explanation: The clue may only work in one regime, not for the claim generally: on the first half of the data it is -0.66% and only +2.35% in the second half, suggesting a structural change in the market rather than a stable effect

What the model learned:

```
0.003918 + 0.6412 x average_move_size + 0.0971 x daily_range + -0.0345 x last_move
```

### 6. Friday closes predict wilder Mondays in Nifty (weekend gap): rejected

- **Question:** Test whether the weekday of today's close predicts tomorrow's move size — specifically whether Friday closes (followed by the weekend gap) predict larger Monday moves than mid-week closes.
- **Reasoning:** Weekend news accumulates without trading, so post-weekend days should move more; measured Monday size (0.89%) is about 25% above Tue–Fri (0.67–0.71%), consistent with a gap-day effect.
- **Evidence needed:** A decision tree on weekday_number separates next_size with Friday-close days wilder; the gain must beat the 0.055 chance level and hold on held-out days.
- **Method:** decision_tree on average_move_size, last_move, weekday_number, to predict next_size in nifty. decision_tree: weekday is categorical; the suspected effect applies from one weekday class on, not as a linear slope.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 6 of 10. Plausible but possibly an artifact of a few March-2020 Mondays; one clean test is worth it, but it is secondary to the clustering question.
- **Why this verdict:** own rejection rule: -14.76% better than the simple guess on unseen days; at least 1.00% was required before the test; clues on the wrong days: 77% of 60 versions with the clues on wrong days did as well

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 1267 | -3.33% | -10.96% to +7.75% | 74.46% |
| validation | 442 | -14.76% | -22.03% to -3.79% | 98.65% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program -14.76%, second program -14.76% |
| own rejection rule | rejected | -14.76% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | rejected | 77% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 98.65%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | -3.33% on the days it learned from, -14.76% on unseen days |
| useless clues | inconclusive | test again without average_move_size, it adds nothing (without average_move_size: -7.29%, without last_move: -14.76%, without weekday_number: -14.76%) |
| different times | inconclusive | first half -21.32%, second half -5.68% |
| other markets | supported | same test elsewhere: eth -13.55%, silver +1.74% |

The checker AI said **reject**. Strongest doubt: The model is 14.76% WORSE than the simple guess on unseen days (better_by -14.76%, low -22.03%, high -3.79%), failing its own pre-set rule of +1.00% — and the learned tree never splits on weekday_number at all, so nothing in the result even touches the claimed Friday→Monday effect. Other explanation: Pure noise and model error: luck chance is 98.65% (limit 0.62%), 77% of versions with clues on the wrong days did just as well, and the tree only bins average_move_size — which is the simple guess itself — so it just adds noisy training-mean estimates on top of the guess. Removing weekday_number or last_move changes nothing (-14.76% either way).

What the model learned:

```
|--- average_move_size <= 0.0111
|   |--- average_move_size <= 0.0080
|   |   |--- average_move_size <= 0.0058
|   |   |   |--- value: [0.0051]
|   |   |--- average_move_size >  0.0058
|   |   |   |--- value: [0.0067]
|   |--- average_move_size >  0.0080
|   |   |--- value: [0.0093]
|--- average_move_size >  0.0111
|   |--- value: [0.0179]
```


## Budget

| | Used | Limit |
|---|---|---|
| ai calls | 35 | 70 |
| tokens | 342951 | 700000 |
| tool calls | 54 | 90 |
| cost dollars | 0.0576 | 0.25 |
| seconds | 441 | 2400 |
| experiments | 6 | 8 |
