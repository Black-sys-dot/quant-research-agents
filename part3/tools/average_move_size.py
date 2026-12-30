"""Average size of the daily price change over the last 20 days, today included. Up and down count the same."""


def tool(df):
    return df["close"].pct_change().abs().rolling(20).mean()
