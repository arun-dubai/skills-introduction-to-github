"""Load daily prices from CSV files or Alpaca, and refuse bad data."""
import os
from pathlib import Path

import pandas as pd
import requests

COLUMNS = ["open", "high", "low", "close"]
URL = "https://data.alpaca.markets/v2/stocks/bars"


def validate(symbol: str, df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError(f"{symbol}: no prices")
    if df.index.has_duplicates:
        raise ValueError(f"{symbol}: duplicate days")
    df = df.sort_index()[COLUMNS].astype(float)
    bad = (df.isna().any(axis=1) | (df <= 0).any(axis=1)
           | (df["high"] < df[["open", "close"]].max(axis=1) * 0.9999)
           | (df["low"] > df[["open", "close"]].min(axis=1) * 1.0001))
    if bad.any():
        raise ValueError(f"{symbol}: bad or missing prices on {df.index[bad][0].date()}")
    return df


def load_csv_dir(path, symbols: list[str]) -> dict[str, pd.DataFrame]:
    """Read SPY.csv etc. with columns date,open,high,low,close (dividend-adjusted)."""
    out = {}
    for s in symbols:
        file = Path(path) / f"{s}.csv"
        if not file.exists():
            raise FileNotFoundError(f"{s}: {file} not found")
        out[s] = validate(s, pd.read_csv(file, index_col="date", parse_dates=True))
    return out


def load_alpaca(symbols: list[str], start: str, end: str) -> dict[str, pd.DataFrame]:
    """Download split- and dividend-adjusted daily bars.

    Keys come from ALPACA_KEY_ID and ALPACA_SECRET_KEY. In a cloud session with
    network secrets, leave them unset: the proxy fills in the real values.
    """
    headers = {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID", "not-set"),
               "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY", "not-set")}
    params = {"symbols": ",".join(symbols), "timeframe": "1Day", "start": start, "end": end,
              "adjustment": "all", "feed": "sip", "limit": 10000}
    raw: dict[str, list] = {s: [] for s in symbols}
    while True:
        r = requests.get(URL, headers=headers, params=params, timeout=30)
        if r.status_code in (401, 403):
            raise PermissionError(f"Alpaca refused the request ({r.status_code}): check your API keys")
        r.raise_for_status()
        body = r.json()
        for s, bars in (body.get("bars") or {}).items():
            raw[s] += bars
        if not body.get("next_page_token"):
            break
        params["page_token"] = body["next_page_token"]
    out = {}
    for s, bars in raw.items():
        df = pd.DataFrame(bars, columns=["t", "o", "h", "l", "c"])
        df.index = pd.to_datetime(df["t"], utc=True).dt.tz_convert("America/New_York") \
            .dt.normalize().dt.tz_localize(None)
        df.index.name = "date"
        out[s] = validate(s, df.rename(columns=dict(o="open", h="high", l="low", c="close")))
    return out
