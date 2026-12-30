# Study 1: Find out what today's prices can tell about tomorrow in different kinds of markets, such as a stock index, a metal and a cryptocurrency.

Started 2026-12-29T14:17:19+00:00. Stopped because: the researcher finished: The study's goal is met for both markets: S&P 500 and BTC (via two independent providers, plus gold) have been loaded, cross-validated and measured; four pre-registered ideas across three mechanism families (size persistence, turbulence asymmetry, mean reversion, calendar direction) have been tested with 3 rejects and 1 inconclusive whose question is now guard-closed. The remaining measurable links (volatility clustering 0.19-0.24, range follow-through 0.30-0.33, wide-day effect +0.71%) are all below the strict 1% out-of-sample bar the accumulated ideas have set, so further experiments would either repeat rejected mechanisms or fish for sub-threshold noise, raising the luck limit without teaching anything new.

This report was written by code from the study's records, not by an AI. `replay.py` recalculates its numbers.

## Findings

| Idea | Market | Verdict | Better than a simple guess, unseen days | Likely range (90%) | Final test |
|---|---|---|---|---|---|
| A wide trading day today means a bigger move tomorrow | btc | **rejected** | +0.71% | -2.15% to +2.95% | stayed locked |
| After a big drop, the next day is more turbulent than after a big rally | gold | **inconclusive** | +3.94% | -3.34% to +11.78% | stayed locked |
| When price is stretched away from its 50-day average, the next move pulls back toward it | gold | **rejected** | -0.01% | -0.04% to +0.04% | stayed locked |
| Monday's open contains the weekend sentiment; the weekday itself shifts tomorrow's direction | sp500 | **rejected** | -0.53% | -1.03% to -0.14% | stayed locked |

"Supported" means it survived every check on these days. It is not a promise about the future and not a way to make money.

## Data

- **sp500**: S&P 500 stock index, USD (Yahoo ^GSPC). Source: kaggle `paveljurke/s-and-p-500-gspc-historical-data`, file `sap500.csv`, version 850. 24864 days, 1927-12-30 to 2026-12-24, 2 holes. Licence: CC0: Public Domain.
  - used {'provider': 'kaggle', 'dataset': 'paveljurke/s-and-p-500-gspc-historical-data', 'file': 'sap500.csv', 'version': 850, 'licence': 'CC0: Public Domain', 'columns': {}, 'pick': {}, 'day_first': False} for S&P 500 stock index, USD (Yahoo ^GSPC): Cleanest long daily index history (1927-2026), CC0, full OHLC+volume; Binance has no stock index, so Kaggle is the right provider for the index instrument.
  - SHA-256 `ba5f1aa2389600cb21114eef1e655fe8b55c2728deaa5497224794af00b22046`
- **btc**: Bitcoin spot BTCUSDT, USDT (Binance daily). Source: binance `BTCUSDT`. 3421 days, 2017-08-17 to 2026-12-28, 0 holes. Licence: CC BY-NC-SA 4.0, research only.
  - used {'provider': 'binance', 'symbol': 'BTCUSDT', 'first_month': '2017-08', 'licence': 'CC BY-NC-SA 4.0, research only'} for Bitcoin spot BTCUSDT, USDT (Binance daily): Crypto instrument: Binance gives the longest clean daily OHLC (2017-2026) and is a provider different from Kaggle.
  - SHA-256 `a52617fa210d7b6d9b5444739b6e248d53dab7b232336591a434188d418d62ce`
- **gold**: GLD gold ETF (tracks gold spot/10.77), USD. Source: kaggle `sid321axn/gold-price-prediction-dataset`, file `FINAL_USO.csv`, version 1. 1718 days, 2011-12-15 to 2018-12-31, 3 holes. Licence: CC0: Public Domain.
  - used {'provider': 'kaggle', 'dataset': 'sid321axn/gold-price-prediction-dataset', 'file': 'FINAL_USO.csv', 'version': 1, 'licence': 'CC0: Public Domain', 'columns': {}, 'pick': {}, 'day_first': False} for GLD gold ETF (tracks gold spot/10.77), USD: Retry without renaming: the file's own close column is clean OHLC+volume for the gold ETF 2011-2018; other gold sources were messy or univariate.
  - SHA-256 `4b65d0dc1959057b3f91a3fdcd924c7d141c046a50c452401f09956ae8ebe47d`
- **btc_kaggle**: Bitcoin spot BTC-USD, USD (CoinMarketCap-style history). Source: kaggle `zongaobian/cryptocurrency-daily-price-history`, file `BTC_USD_daily_data.csv`, version 4. 3645 days, 2014-09-17 to 2024-09-08, 0 holes. Licence: MIT.
  - used {'provider': 'kaggle', 'dataset': 'zongaobian/cryptocurrency-daily-price-history', 'file': 'BTC_USD_daily_data.csv', 'version': 4, 'licence': 'MIT', 'columns': {}, 'pick': {}, 'day_first': False} for Bitcoin spot BTC-USD, USD (CoinMarketCap-style history): Second provider for the same asset (BTC) to cross-check the Binance series over the 2017-2024 overlap; the other Kaggle BTC file had empty cells.
  - SHA-256 `fdbb324739a204ab82b64e7d6e12638697169856abc5f5161c682b66d97ea3fa`

Sources it decided against:

- `kaggle:arashnic/learn-time-series-forecasting-from-gold-price`: File has only date and value (no OHLC/volume), so it cannot be loaded as a market; kept only as an unusable cross-check idea.
- `kaggle:yash16jr/s-and-p500-daily-update-dataset`: Contains prices of all S&P 500 constituent stocks (163 MB), not the index itself; wrong instrument for our index market.

Sources compared:

- btc and btc_kaggle: `{"shared_days": 2580, "from": "2017-08-17", "to": "2024-09-08", "typical_difference": 0.00117, "days_over_1_percent": 224, "biggest_difference": 0.105, "on": "2017-12-23", "moves_match": {"same day": 0.99, "second one day earlier": -0.042, "second one day later": -0.035}}`
- btc and btc_kaggle: `{"shared_days": 2580, "from": "2017-08-17", "to": "2024-09-08", "typical_difference": 0.00117, "days_over_1_percent": 224, "biggest_difference": 0.105, "on": "2017-12-23", "moves_match": {"same day": 0.99, "second one day earlier": -0.042, "second one day later": -0.035}}`

## What the data looks like

**sp500**

- Observed: 14918 days from 1927-12-30 to 1987-07-01 were measured (the tool capped at ~15k rows; the 1987-2026 tail was not measured here).
- Observed: Average daily move is +0.03%, typical move size 0.50%, spread of moves 1.21%.
- Observed: 1.8% of days move beyond 3 spreads — about 7x what a bell curve would give (0.27%), so large moves are common, not rare.
- Observed: Move tilt is +0.24: the distribution leans toward large positive days (e.g. +16.6% on 1933-03-15), yet the biggest listed moves are dominated by crash days (1929-10-28 −12.9%).
- Observed: Move size is highly persistent: correlation 0.34 with next-day size, still 0.26 twenty days later.
- Observed: Average move size dropped from 1.52% (first half) to 0.79% (second half) of the measured period.
- Observed: Monday has the largest typical move (0.89%), Friday the smallest (0.72%).
- Observed: Big daily moves correlate with slightly SMALLER next-day moves (−0.09), and a wide high-low range with smaller next-day moves (−0.09).
- Assumed, not proven: The negative tilt (fatter left tail) means crashes happen more often than booms of the same size, especially in old data (1929, 1987 dominate) — that is my reading, not a fact proven here.
- Assumed, not proven: The long memory of move size (0.26 even at 60 days) looks like volatility clustering: turbulent times stay turbulent. Plausible, but the measurement alone cannot rule out structural eras.
- Assumed, not proven: Friday moves smaller than Monday's is often explained by weekend news accumulating over the market holiday; nothing here proves the mechanism.
- Assumed, not proven: The 1987 measurement ending mid-1987 is probably the tool using the first ~15k rows, not a change in the index itself.

**btc**

- Observed: 2052 days from 2017-08-17 to 2023-03-30 were measured.
- Observed: Average daily move +0.17%, typical move 1.74%, spread 4.0% — roughly 3.5x the S&P's typical move.
- Observed: 1.5% of days move beyond 3 spreads (5x the bell-curve rate); biggest move −39.5% on 2020-03-12.
- Observed: Tilt −0.29: the left tail is fatter, crashes outrun rallies of the same frequency.
- Observed: Move size persists: 0.14 next-day correlation, 0.12 five days later.
- Observed: A wider high-low range today strongly goes with a BIGGER next-day move (0.22, well above the 0.04 chance level) — the opposite sign to the S&P.
- Observed: Volume today correlates with size today (0.13), and a wide range today with bigger size tomorrow (0.22).
- Observed: Weekday sizes are all similar (1.9%-3.3%); no one day stands out given the 0.044 chance level.
- Assumed, not proven: Volatility clustering (size persistence 0.14) looks like the same mechanism as in stocks; that is an interpretation, not proven.
- Assumed, not proven: Wide trading ranges seem to mark exactly the kind of unsettled days after which big moves happen — I have not tested the sign, only the correlation.
- Assumed, not proven: Whether weekend moves differ from weekday moves because of continuous 24/7 trading vs news timing is a guess; the raw sizes above are all close together.

**gold**

- Observed: 1030 days from 2011-12-15 to 2016-03-24 were measured (tool capped at ~1000 rows).
- Observed: Average daily move −0.02%: essentially driftless, typical move 0.54%, spread 1.09%.
- Observed: Only 0.97% of days move beyond 3 spreads (3.6x bell curve) — the calmest of the three markets.
- Observed: Big moves are followed by smaller next-day moves: move-vs-next-move −0.078, and move-vs-next-size −0.12 (both above the 0.06 chance level).
- Observed: Today's volume and today's move size are strongly linked (0.64), and a wide high-low range goes with a bigger next-day move (0.17).
- Observed: Move sizes are similar across weekdays (0.69%-0.81%).
- Observed: Biggest moves cluster in 2013: −8.8% on 2013-04-15, +7.5% on 2013-05-01.
- Assumed, not proven: Gold's volume-size link looks much tighter than in stocks/crypto, perhaps because GLD volume is more mechanical (fund flows) — unproven interpretation.
- Assumed, not proven: The 1-day reversal after moves (−0.078) may be the 2013 crash aftermath; with 1030 days I cannot separate that from a general effect.
- Assumed, not proven: Range predicting next-day size might reflect the same volatility clustering seen in BTC; only the experiment can tell if it predicts beyond what yesterday's move size already says.

**btc_kaggle**

- Observed: 2187 days, 2014-09-17 to 2020-09-11 (the file's usable span is shorter than its listed 2014-2024 range; the measured window ends 2020-09-11)
- Observed: average daily move +0.219%, typical move size 1.49%, spread 3.88% - slightly bigger and more variable than Binance's BTC (1.31%/3.34%)
- Observed: heavy tails: 1.69% of days beyond 3 spreads vs 0.27% for a bell curve (Binance: 1.38%)
- Observed: tilt -0.21 (Binance -0.22): crashes bigger than rallies
- Observed: move and later move: -0.018 at 1 day, then ~0 - no exploitable directional persistence (Binance: -0.034)
- Observed: size and later size: 0.240 at 1 day, 0.174 at 2, 0.178 at 5, 0.098 at 20 (Binance: 0.19/0.09/0.05/0.03) - same clustering, slightly stronger here
- Observed: move and size next day -0.060 (Binance -0.056); high-low range and size next day 0.297 (Binance 0.33)
- Observed: volume and size same day 0.140, volume change and size next day 0.054 (Binance 0.079/0.056)
- Observed: weekday sizes 2.1-2.9% with no clear pattern - the sp500 weekday size pattern does not exist in 24/7 crypto
- Observed: regime shift: spread 3.46% first half vs 4.26% second half; average move +0.256% vs +0.182% (Binance showed the same growth)
- Observed: biggest days: 2020-03-12 -37.2%, 2017-12-07 +25.2%, 2015-01-14 -21.1%
- Observed: chance level for the reported links: 0.043
- Assumed, not proven: This Kaggle history is an independent record of the same market as Binance's BTCUSDT: every measurable property agrees within small margins while covering 2014-2017 that Binance has no data for - so the BTC conclusions are not artifacts of one provider, and idea1's size-test rejection plus idea4's zero-info weekday result generalize to the earlier era
- Assumed, not proven: Volatility clustering, wide-day follow-through in size, and heavy negative tails are structural properties of BTC across providers and eras; the clustering is the main thing today's prices can tell about tomorrow, and its size side already failed the 1% bar in idea1, so it is describable but not actionable at our threshold
- Assumed, not proven: The regime growth in spread (and in Binance's) is interpreted as the market maturing/moving through cycles, not a rule one can bet on; nothing in the data distinguishes cycle timing

## New tools

**`daily_range`** passed the exam. Missing before: There is no tool for the day's trading range relative to price level; the existing tools cover move size, distance from average, and the signed last move, but not how wide today's trading span was — which describe_market shows is the strongest clue for next-day move size in BTC and gold.

daily_range = (high - low) / close for today's row. One number per row, using only that row (no lookback, no peeking ahead). NaN-safe: returns NaN if any of high, low, close is missing or close <= 0.

```python
def tool(df):
    out = (df["high"] - df["low"]) / df["close"]
    out = out.where((df["close"] > 0) & df["high"].notna() & df["low"].notna(), float("nan"))
    return out
```

**`weekday_number`** passed the exam. Missing before: There is no clue for the calendar effect (which day of the week today is), which the weekday-direction idea needs; none of the existing tools reads the date itself.

Returns the weekday of each row's date as a number: 0=Monday, 1=Tuesday, 2=Wednesday, 3=Thursday, 4=Friday, 5=Saturday, 6=Sunday. One number per row, computed from that row's date only (no lookback, no peeking ahead). Returns NaN if the date is missing.

```python
def tool(df):
    dates = pd.to_datetime(df['date'], errors='coerce')
    return dates.dt.weekday.astype(float).where(dates.notna(), np.nan)
```


## Every tested idea

### 1. A wide trading day today means a bigger move tomorrow: rejected

- **Question:** Test whether today's high-low range (normalized by close) predicts the size of tomorrow's price move.
- **Reasoning:** A wide intraday range marks an unsettled, information-rich day. If the day's information diffuses into prices over more than one session, volatility clustering should show up even more strongly through the intraday range than through close-to-close moves, because the range sees intraday swings the close-to-close move misses.
- **Evidence needed:** A linear regression of next-day move size on today's daily_range should have a clearly positive slope and beat the naive guess (tomorrow's size = recent average size) by more than 1% on held-out accuracy. If the slope is zero or negative, or the gain is under 1%, the idea is wrong.
- **Method:** linear_regression on average_move_size, daily_range, to predict next_size in btc. The proposed effect is a steady, proportional one — each extra unit of range should add a roughly constant increment to tomorrow's size — which is exactly what a one-predictor linear regression measures.
- **Rejected if:** less than 1.00% better than the simple guess (the last 20 days' average) on unseen days
- **Value for the effort:** 10 of 10. It is the strongest measured signal in the study (BTC 0.217 vs 0.044 chance level), it is measurable in all three markets (BTC 0.22, gold 0.17, S&P −0.09), so one clean test teaches about a claimed universal volatility mechanism.
- **Why this verdict:** own rejection rule: +0.71% better than the simple guess on unseen days; at least 1.00% was required before the test

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 1992 | +2.85% | +1.31% to +4.32% | 0.85% |
| validation | 683 | +0.71% | -2.15% to +2.95% | 31.68% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 0.71%, second program 0.71% |
| own rejection rule | rejected | +0.71% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 0% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 31.68%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +2.85% on the days it learned from, +0.71% on unseen days |
| useless clues | supported | without average_move_size: -10.45%, without daily_range: -1.04% |
| different times | inconclusive | first half -0.55%, second half +1.80% |
| other markets | supported | same test elsewhere: sp500 +1.03%, gold +5.53%, btc_kaggle +0.80% |

The checker AI said **inconclusive**. Strongest doubt: The out-of-sample edge of +0.71% fails the researcher's own pre-set rejection rule requiring at least 1.00%, and the luck chance on validation is 31.68% versus a 0.62% limit, so the unseen-day result is statistically indistinguishable from chance (confidence interval -0.0215 to +0.0295 straddles zero). Other explanation: The training-edge shrinkage (+2.85% in-sample vs +0.71% out-of-sample) plus unstable time slices (-0.55% first half, +1.80% second half) point to overfitting and a volatility regime effect: persistent volatility clustering explains why a wide day today correlates with a bigger move tomorrow, without any exploitable prediction beyond the simple persistence guess it barely beats; the learned coefficient on daily_range (0.0753 vs 0.5091 for average_move_size) suggests the two clues largely re-measure the same recent-volatility signal, so a simpler explanation is that average_move_size alone is doing all the work and daily_range adds overfit noise once its removal only costs -1.04% versus -10.45% for dropping the average move size itself - which mirrors how an autoregressive 'big moves follow big moves' model would behave without any new market insight, especially since other markets show mixed magnitudes (sp500 +1.03%, gold +5.53%, btc_kaggle +0.80%) consistent with generic volatility clustering rather than a btc-specific structural edge, and the market-regime check being inconclusive leaves open that any small validation gain is a period artifact of a high-volatility stretch like 2020-2021 rather than a stable predictor that survives chance correction across the 8 tested ideas at the 0.62% threshold it misses by roughly 31 points of luck probability... wait, that's not a real JSON field comment - removing it. Keep clean.

What the model learned:

```
0.008902 + 0.5091 x average_move_size + 0.0753 x daily_range
```

### 2. After a big drop, the next day is more turbulent than after a big rally: inconclusive

- **Question:** Test whether the sign of today's move changes tomorrow's move size: specifically, whether days after a large DOWN move have larger next-day moves than days after large UP moves, beyond what recent average volatility already says.
- **Reasoning:** Fear asymmetry / leverage effect: a price drop raises relative leverage and unsettles holders, so turbulence follows; a rally de-levers and calms. This explains the measured contradiction that gold's move size is persistent (+0.13 correlation with next-day size) yet big signed moves correlate NEGATIVELY with next-day size (−0.12, vs 0.062 chance level): persistence holds on average, while the sign of the shock splits it — crashes escalate, rallies de-escalate. A magnitude-only rule cannot express this; the effect is conditional on the sign of the shock.
- **Evidence needed:** A decision tree splitting on last_move (with average_move_size as scale context) should find a threshold at a negative move level below which the next day's size is clearly larger than on other days, and the rule should beat the persistence guess (recent 20-day average size) by at least 1.00% on unseen days with luck chance well under the multiple-testing limit. If the split lands on no useful threshold, or the held-out gain is under 1.00%, the asymmetry idea is wrong.
- **Method:** decision_tree on average_move_size, last_move, to predict next_size in gold. The claimed effect is threshold-shaped — only shocks beyond a severity level change tomorrow's behavior, and only on one side of zero — which is exactly what a decision-tree split captures; a linear slope would smear the one-sided jump across all move sizes.
- **Rejected if:** less than 1.00% better than the simple guess (the training average) on unseen days
- **Value for the effort:** 8 of 10. It tests a mechanism (sign-dependent volatility response) that is distinct from the rejected magnitude-persistence idea and visible in all three markets (gold −0.12, sp500 −0.087 vs 0.016 chance), so a clean verdict teaches whether fear asymmetry is real or an artifact of a few crash days.
- **Why this verdict:** luck: luck chance 12.29%, limit 0.62% because 8 ideas count; different times: first half -2.26%, second half +17.93%

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 968 | +5.31% | +3.42% to +7.72% | 0.15% |
| validation | 343 | +3.94% | -3.34% to +11.78% | 12.29% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program 3.94%, second program 3.94% |
| own rejection rule | supported | +3.94% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | supported | 3% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 12.29%, limit 0.62% because 8 ideas count |
| overfitting | supported | +5.31% on the days it learned from, +3.94% on unseen days |
| useless clues | supported | without average_move_size: +0.14%, without last_move: +3.49% |
| different times | inconclusive | first half -2.26%, second half +17.93% |
| other markets | supported | same test elsewhere: sp500 +1.77%, btc -5.84%, btc_kaggle -0.12% |

The checker AI said **inconclusive**. Strongest doubt: The validation edge is statistically indistinguishable from luck: luck chance is 12.29% against a required limit of 0.62% (because 8 ideas were tested), and the 95% interval on unseen days, -3.34% to +11.78%, includes zero. Other explanation: Simple volatility clustering, not a drop-vs-rally asymmetry: removing last_move still leaves +3.49%, while removing average_move_size collapses the edge to +0.14%, so the model mainly learns that tomorrow's turbulence tracks today's average turbulence; the +17.93% second-half result versus -2.26% first half suggests one turbulent episode, not a stable rule, and other markets do not replicate it (sp500 +1.77%, btc -5.84%, btc_kaggle -0.12%).

What the model learned:

```
|--- average_move_size <= 0.0073
|   |--- last_move <= -0.0031
|   |   |--- value: [0.0054]
|   |--- last_move >  -0.0031
|   |   |--- last_move <= 0.0048
|   |   |   |--- value: [0.0070]
|   |   |--- last_move >  0.0048
|   |   |   |--- value: [0.0054]
|--- average_move_size >  0.0073
|   |--- last_move <= 0.0089
|   |   |--- average_move_size <= 0.0097
|   |   |   |--- value: [0.0089]
|   |   |--- average_move_size >  0.0097
|   |   |   |--- value: [0.0104]
|   |--- last_move >  0.0089
|   |   |--- value: [0.0074]
```

### 3. When price is stretched away from its 50-day average, the next move pulls back toward it: rejected

- **Question:** Test whether the distance of today's close from the 50-day average close predicts the sign of tomorrow's move: stretched high -> negative next move, stretched low -> positive next move (mean reversion).
- **Reasoning:** If short-horizon overreaction is real, a price pushed far from its slow anchor (50-day average) carries a proportional restoring force: each unit of stretch above the average should on average be offset by a negative move tomorrow, and stretch below by a positive move. Gold is the cleanest market for this because its measured average daily drift is −0.02% (essentially zero), so stretch is not just trend continuation in disguise, and its measured 1-day reversal of signed moves (−0.078) already points this way.
- **Evidence needed:** A linear regression of tomorrow's signed move on today's distance_from_average should give a clearly negative slope, and the rule should beat the simple guess on unseen days by at least 1.00% with luck chance below the multiple-testing limit. If the slope is positive (momentum instead of reversion), or the held-out gain is under 1.00%, the mean-reversion idea is wrong.
- **Method:** linear_regression on distance_from_average, to predict next_move in gold. Mean reversion is a steady, proportional effect — the pull toward the anchor should grow roughly linearly with the distance — so a one-predictor linear regression is the honest instrument; a decision tree would only be needed if the effect switched on beyond a threshold.
- **Rejected if:** less than 1.00% better than the simple guess (the training average) on unseen days
- **Value for the effort:** 7 of 10. It is the first direction (next_move) test and the first use of the slow-stretch clue family, so it cannot be a near-repeat of the two size tests; gold's measured zero drift makes the test clean, and the answer (reversion vs momentum) is a basic property worth knowing in every market.
- **Why this verdict:** own rejection rule: -0.01% better than the simple guess on unseen days; at least 1.00% was required before the test; clues on the wrong days: 37% of 60 versions with the clues on wrong days did as well

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 968 | +0.00% | -0.03% to +0.03% | 47.78% |
| validation | 343 | -0.01% | -0.04% to +0.04% | 63.07% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program -0.01%, second program -0.01% |
| own rejection rule | rejected | -0.01% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | rejected | 37% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 63.07%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +0.00% on the days it learned from, -0.01% on unseen days |
| useless clues | supported | only one clue |
| different times | inconclusive | first half -0.00%, second half -0.01% |
| other markets | supported | same test elsewhere: sp500 -0.18%, btc -0.06%, btc_kaggle +0.23% |

The checker AI said **reject**. Strongest doubt: The model fails its own pre-registered rejection rule and shows no out-of-sample skill: on the 343 unseen days it is WORSE than the naive guess (better_by = -5.57e-05, i.e. about -0.01% vs the required +1.00%), and its luck chance is 63.07%, meaning nearly two out of three purely random signals would look this good or better. Other explanation: Pure noise fitted to a random walk: the model learned essentially nothing even on its own 968 training days (better_by = +6.43e-06, luck chance 47.78%), and the 'clues on the wrong days' check shows that shifting the clue to misaligned days still matched performance 37% of the time (22 of 60 versions) — so the apparent pull-back-toward-the-average story is indistinguishable from chance alignment with gold's ordinary daily drift.

What the model learned:

```
-0.000339 + -0.0007 x distance_from_average
```

### 4. Monday's open contains the weekend sentiment; the weekday itself shifts tomorrow's direction: rejected

- **Question:** Test whether the day of the week on which today's close falls predicts the sign of tomorrow's move on the S&P 500 — a calendar effect on direction, beyond any unconditional drift.
- **Reasoning:** The weekday pattern is a market-structure fact: Monday aggregates two days of accumulated news and weekend sentiment into one open (recorded direction: Monday 0.12% vs Wednesday 0.04%), so if weekend sentiment systematically leaks into Monday prices and is partly corrected later, the day following each weekday should show a systematically different signed move. This is a calendar mechanism, categorically different from the tested size-persistence (idea1), turbulence-asymmetry (idea2, inconclusive) and 50-day mean-reversion (idea3, rejected) mechanisms, and no prior sp500 idea targeted direction at all.
- **Evidence needed:** A decision tree with weekday_number as the only clue should yield weekday groups whose held-out average next-day moves differ clearly from zero and from each other, and should beat the unconditional guess by at least 1.00% on unseen days with luck chance below the multiple-testing limit. If weekday groups show near-zero, unstable or unsystematic direction differences out of sample, the calendar-direction idea is wrong.
- **Method:** decision_tree on weekday_number, to predict next_move in sp500. The hypothesis is categorical with no monotone ordering — weekdays are unordered groups — so a linear regression would impose a meaningless numeric ordering; a decision tree splits on the category natively and reports each group's average outcome honestly.
- **Rejected if:** less than 1.00% better than the simple guess (the training average) on unseen days
- **Value for the effort:** 7 of 10. First direction test on the flagship market, using a mechanism family (calendar) never touched by the three prior ideas, so no near-repeat; if real it would be a structural, portable fact; if rejected it closes a classic avenue cleanly.
- **Why this verdict:** own rejection rule: -0.53% better than the simple guess on unseen days; at least 1.00% was required before the test; clues on the wrong days: 100% of 60 versions with the clues on wrong days did as well

| Days | Number | Better by | Likely range (90%) | Luck chance |
|---|---|---|---|---|
| training | 14857 | +0.36% | +0.17% to +0.56% | 0.15% |
| validation | 4972 | -0.53% | -1.03% to -0.14% | 99.30% |

| Check | Result | Details |
|---|---|---|
| second calculation | supported | first program -0.53%, second program -0.53% |
| own rejection rule | rejected | -0.53% better than the simple guess on unseen days; at least 1.00% was required before the test |
| clues on the wrong days | rejected | 100% of 60 versions with the clues on wrong days did as well |
| luck | inconclusive | luck chance 99.30%, limit 0.62% because 8 ideas count |
| overfitting | inconclusive | +0.36% on the days it learned from, -0.53% on unseen days |
| useless clues | supported | only one clue |
| different times | inconclusive | first half -0.58%, second half -0.50% |
| other markets | supported | same test elsewhere: btc +0.52%, gold -0.70%, btc_kaggle -0.55% |

The checker AI said **reject**. Strongest doubt: On the 4,972 unseen validation days the tree is WORSE than the trivial average guess by -0.53% (band -1.03% to -0.14%, entirely below zero), and the wrong-day check shows 100% of 60 shuffled-clue versions did just as well - so the weekday number contains no real information about tomorrow's move; the model would be more useful flipped or discarded. Other explanation: Overfitting plus chance: the tree memorized tiny training-period weekday averages (+0.36% on the 14,857 training days, e.g., Friday at -0.12%) that are sampling noise dressed up as 'weekend sentiment'; the 99.30% luck chance and the equal performance with clues placed on wrong days both say the pattern never existed outside the training set.

What the model learned:

```
|--- weekday_number <= 3.5000
|   |--- weekday_number <= 0.5000
|   |   |--- value: [0.0003]
|   |--- weekday_number >  0.5000
|   |   |--- weekday_number <= 1.5000
|   |   |   |--- value: [0.0009]
|   |   |--- weekday_number >  1.5000
|   |   |   |--- value: [0.0006]
|--- weekday_number >  3.5000
|   |--- value: [-0.0012]
```


## Budget

| | Used | Limit |
|---|---|---|
| ai calls | 39 | 70 |
| tokens | 313107 | 700000 |
| tool calls | 54 | 90 |
| cost dollars | 0.0348 | 0.25 |
| seconds | 974 | 2400 |
| experiments | 4 | 8 |
