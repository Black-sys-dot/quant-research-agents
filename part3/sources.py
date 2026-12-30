"""The price files we downloaded ourselves first, and the places we decided not to use.

Each entry says what it is, where it comes from and what its licence allows.
The agent is not limited to this list: find_data.py lets it search both providers itself.
"""

KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/{dataset}/{file}?datasetVersionNumber={version}"
BINANCE = "https://data.binance.vision/data/spot"

MARKETS_FILE = {"provider": "kaggle", "dataset": "belbino/global-financial-markets-dataset-2010-present",
                "file": "global_financial_markets_2000_Now.csv", "version": 271, "licence": "CC0 public domain",
                "upstream": "not stated; the symbols are Yahoo Finance's, so probably Yahoo"}
BINANCE_TERMS = {"provider": "binance", "licence": "CC BY-NC-SA 4.0, non-commercial research only",
                 "upstream": "Binance's own trades"}

SOURCES = {
    "nifty50_kaggle": MARKETS_FILE | {
        "instrument": "nifty50", "what": "Nifty 50 index level, in rupees. Not a future.", "pick": {"symbol": "^NSEI"}},
    "gold_kaggle": MARKETS_FILE | {
        "instrument": "gold", "what": "Gold futures (GC=F), nearest contracts joined together, in US dollars. Not spot gold.",
        "pick": {"symbol": "GC=F"}},
    "bitcoin_kaggle": MARKETS_FILE | {
        "instrument": "bitcoin", "what": "Bitcoin price in US dollars", "pick": {"symbol": "BTC-USD"}},
    "nifty50_kaggle_2": {
        "provider": "kaggle", "dataset": "vinaymandal/nifty50-dataset-2000-2026", "file": "nifty50_cleaned.csv",
        "version": 1, "licence": "CC0 public domain", "upstream": "'public financial data', not named by the uploader",
        "instrument": "nifty50", "what": "Nifty 50 index level from another uploader, to compare with"},
    "gold_kaggle_2": {
        "provider": "kaggle", "dataset": "novandraanugrah/xauusd-gold-price-historical-data-2004-2024",
        "file": "XAU_1d_data.csv", "version": 11, "licence": "CC0 public domain", "upstream": "not stated by the uploader",
        "instrument": "gold", "what": "Spot gold (XAU/USD) from another uploader, to compare with"},
    "bitcoin_binance": BINANCE_TERMS | {
        "instrument": "bitcoin", "what": "Bitcoin traded against USDT, a coin meant to be worth one dollar",
        "symbol": "BTCUSDT", "first_month": "2017-08"},
    "gold_binance": BINANCE_TERMS | {
        "instrument": "gold", "what": "PAXG, a coin backed by one ounce of gold. Close to the gold price, not the same.",
        "symbol": "PAXGUSDT", "first_month": "2020-09"},
}

# Looked at and not used.
REJECTED = {
    "Yahoo Finance (yfinance)": "its terms forbid automated collection without permission",
    "NSE website": "its terms forbid automated collection",
    "FRED": "mostly economy data, and its terms appear to limit saving copies and AI use",
    "Indian brokers": "need a personal trading account",
}
