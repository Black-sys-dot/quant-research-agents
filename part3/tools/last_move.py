"""Today's price change: today's close divided by yesterday's close, minus 1."""


def tool(df):
    return df["close"].pct_change()
