"""The trading rules. Later stages (signals, paper trading) use this same file."""
import math
from dataclasses import dataclass

import pandas as pd

ETFS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "VNQ"]


@dataclass(frozen=True)
class Config:
    cash: float = 1000.0
    trend_days: int = 200        # only buy above this average
    breakout_days: int = 50      # buy on a new high of this many days
    exit_days: int = 25          # sell on a new low of this many days
    atr_days: int = 20           # "normal daily movement" window
    atr_stop: float = 2.5        # stop distance in normal daily movements
    risk: float = 0.01           # lose at most about 1% per trade
    max_weight: float = 0.25     # at most 25% of the account in one ETF
    max_positions: int = 4
    max_month_loss: float = 0.06
    max_drawdown: float = 0.15
    slippage: float = 0.0005     # worse price than quoted, each side
    fee: float = 0.35            # dollars per order


def add_indicators(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Add each day's signals, using only that day and earlier."""
    df = df.copy()
    close, prev = df["close"], df["close"].shift(1)
    true_range = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev).abs(), (df["low"] - prev).abs()], axis=1
    ).max(axis=1)
    df["atr"] = true_range.rolling(cfg.atr_days).mean()
    df["trend"] = close.rolling(cfg.trend_days).mean()
    df["strength"] = close / df["trend"]
    df["buy"] = (close > df["trend"]) & (close > prev.rolling(cfg.breakout_days).max())
    df["sell"] = close < prev.rolling(cfg.exit_days).min()
    return df


def position_size(equity: float, cash: float, entry: float, stop: float, cfg: Config) -> float:
    """Shares to buy (fractions allowed), rounded down. 0 means skip the trade."""
    if stop >= entry or entry <= 0:
        return 0.0
    dollars = min(
        equity * cfg.risk / (entry - stop) * entry,
        equity * cfg.max_weight,
        cash - cfg.fee,
    )
    if dollars < 1:
        return 0.0
    return math.floor(dollars / entry * 1e6) / 1e6
