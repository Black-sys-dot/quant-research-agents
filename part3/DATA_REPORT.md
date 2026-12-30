# Data report

Daily prices for three very different markets, downloaded on 29 December 2026 by `fetch_data.py`.

This is the data we chose ourselves while building. The agent finds its own data: what it picked, why, and what the checks said is in the report of each study, for example [study 1](runs/2026-12-29_19-47-18/REPORT.md).

## What we have

| Source name | What it is | Dates | Rows | Provider | Licence |
|---|---|---|---|---|---|
| `nifty50_kaggle` | Nifty 50 index level, rupees | Sep 2007 to 24 Dec 2026 | 4,728 | Kaggle | CC0 |
| `gold_kaggle` | Gold **futures** (GC=F), dollars | Aug 2000 to 24 Dec 2026 | 6,606 | Kaggle | CC0 |
| `bitcoin_kaggle` | Bitcoin, dollars | Sep 2014 to 27 Dec 2026 | 4,485 | Kaggle | CC0 |
| `nifty50_kaggle_2` | Nifty 50, another uploader | Sep 2007 to May 2026 | 4,585 | Kaggle | CC0 |
| `gold_kaggle_2` | Spot gold (XAU/USD), another uploader | Jun 2004 to Jan 2026 | 5,531 | Kaggle | CC0 |
| `bitcoin_binance` | Bitcoin against USDT | Aug 2017 to 28 Dec 2026 | 3,421 | Binance | CC BY-NC-SA 4.0 |
| `gold_binance` | PAXG, a coin backed by gold, against USDT | Sep 2020 to 28 Dec 2026 | 2,310 | Binance | CC BY-NC-SA 4.0 |

Every table has the same columns: date, open, high, low, close, volume. Exact addresses, times and checksums are in `data/manifest.json`.

**Why daily prices and these three?** An Indian share index, a metal and a crypto coin behave very differently, so a pattern found in one can be tested on the others. Daily data gives many years for free. It cannot show what happens within a day, or who was buying and selling.

## Where it really comes from

- The main Kaggle file does not name its source. Its symbols (`^NSEI`, `GC=F`, `BTC-USD`) are Yahoo Finance's, so it is probably Yahoo data. The uploader marked it as public domain; we cannot confirm they had the right to.
- Binance publishes its own trades and a checksum for every file. All 243 files matched.

**Not used:**

| Source | Why |
|---|---|
| Yahoo Finance directly | Its terms forbid automated collection without permission |
| NSE website | Its terms forbid automated collection |
| FRED | Mostly economy data, and its terms appear to limit saving copies and AI use |
| Indian brokers | Need a personal trading account |

## Problems found

Nothing was changed, filled in or removed. No table has repeated dates, empty cells or prices of zero.

| Data | Problem | What to do |
|---|---|---|
| Nifty 50 | No volume before 21 January 2013 (1,333 rows) | Use volume only after that |
| Nifty 50 | 11 days are missing on which the Sensex, India's other main index, has a price (last: 1 January 2018). Some special weekend sessions are missing too, such as budget day, 1 February 2020 | Too few to matter; leave the gaps, never fill them in |
| Gold futures | 1 day is missing on which silver, copper and oil all have a price (27 November 2006) | Leave it |
| Gold futures | 441 rows have a high or low that cannot be right, the last on 14 November 2011 | Use highs and lows only from 2012 |
| Gold futures | Many joined contracts, so changing from one to the next can cause small false jumps | Be careful with small effects |
| Gold futures | Volume on 24 December 2026 repeats the day before | Do not trust the newest volume |
| Spot gold | 33 days missing before 15 October 2025, and 9 before 22 January 2026 | Only for comparing |
| PAXG | A coin, not gold itself; trades at weekends | Only for comparing |

Bitcoin has no missing days in either source. Known events show up on the right dates: the falls of March 2020 (Nifty 13%, Bitcoin 37%) and Nifty's 5.9% fall on election day, 4 June 2024.

Two things look like errors but fit known events: Nifty's 17.7% jump on 18 May 2009 (election result), and its one Saturday, 1 February 2025 (budget day).

## Do the sources agree?

| Compared | Shared days | Typical difference | Days over 1% apart | Daily moves match |
|---|---|---|---|---|
| Bitcoin: Kaggle and Binance | 3,420 | 0.09% | 221, nearly all before 2020 | 0.99 |
| Gold futures and spot gold | 5,393 | 0.18% | 255 | 0.90 |
| Gold futures and PAXG | 1,590 | 0.58% | 463 | 0.83 |
| Nifty 50: two uploaders | 4,585 | 0% | 0 | 1.00 |

(1.00 would be a perfect match.)

- **Bitcoin is confirmed** by two separate providers. USDT is not exactly a dollar, and the two measure prices differently.
- **Gold agrees only roughly,** as expected: futures, spot gold and a coin are different things, and their days end at different times.
- **Nifty is not confirmed.** The two files are identical, so they almost certainly share one origin. That shows neither uploader changed it, not that it is right.

## Repeating this

```bash
../.venv/bin/python fetch_data.py       # downloads only what is missing
../.venv/bin/python prepare_data.py     # makes the tables, the checks and the comparison
../.venv/bin/python -m unittest tests.test_data
```

The Kaggle versions are fixed, so the same files come back. Prices stay out of GitHub because Binance limits sharing; the manifest lets anyone fetch and verify the same files.
