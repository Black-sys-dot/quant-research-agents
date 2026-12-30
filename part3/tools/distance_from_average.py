"""Today's close divided by the average close of the last 50 days, today included, minus 1."""


def tool(df):
    return df["close"] / df["close"].rolling(50).mean() - 1
