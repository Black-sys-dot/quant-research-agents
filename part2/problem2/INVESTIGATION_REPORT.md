# Investigation report: QR-017

**Verdict on the report as we received it: INCONCLUSIVE. It should not be used with real money.**

The report's "VERIFIED" label is a claim by the agent that wrote it. We were given no code, no data and no method, so its results can be neither confirmed nor disproved.

## What the report alone tells us

The results are unusually good, but that proves nothing either way. It is a reason to investigate, not a reason to reject.

## What we would need

| Evidence | It would show |
|---|---|
| Repeat of the backtest | The numbers are real |
| Trading one day later | It does not use information too early |
| Trading costs included | Profit survives real trading |
| Log of every version tried | It was not simply the luckiest of thousands |
| Results after the report date | It works on days nobody could have fitted |

All five clean would support the report. Two separate measured problems would reject it.

## What the agent does when it can get evidence

These are simulated cases, so they show how the agent reasons. They are not facts about QR-017. The table shows the final detective, using GLM.

| Hidden truth | Right verdict | Got it right |
|---|---|---|
| The strategy really works | Trustworthy | 6 of 6 |
| It really works, although about 300 versions were tried | Trustworthy | 6 of 6 |
| It used information it could not have had | Not trustworthy | 6 of 6 |
| The luckiest of about 5,000 versions, tested on three months | Not trustworthy | 6 of 6 |
| The same, but it trades slowly, so trading a day later changes little | Not trustworthy | 6 of 6 |
| Costs eat the profit | Not trustworthy | 6 of 6 |
| Repeating it does not give the reported numbers | Not trustworthy | 6 of 6 |
| It worked before the report, but not after | Inconclusive | 0 of 6 |
| It works, but the log and newer data cannot be obtained | Inconclusive | 6 of 6 |
| All records were deleted | Inconclusive | 6 of 6 |

In total 54 of 60 were right. It never rejected an honest strategy. The mistakes are explained in `README.md`.

We also tried a second AI, DeepSeek. It named the real cause more often, but rejected an honest strategy once in each of its three sets of runs, so we chose GLM.

"Inconclusive" for a strategy that stopped working is debatable: only the new-days test fails, but not trusting it is sensible. The score is kept as it was.

The last case in the table is closest to our real position. Full decision records are in `traces/`.

Even a "trustworthy" verdict would mean only that the past results are believable. Live use would still need small-scale trial trading and risk limits.
