"""Measure a result and judge it against the pass mark set before testing."""
import pandas as pd

from .rules import Config


def metrics(equity: pd.Series, cash: float | None = None) -> dict:
    """`cash` is the starting money, so that first-day costs are counted too."""
    if cash is not None:
        before = equity.index[0] - pd.Timedelta(days=1)
        equity = pd.concat([pd.Series([cash], index=[before]), equity])
    daily = equity.pct_change().dropna()
    sd = daily.std()
    return {
        "return": equity.iloc[-1] / equity.iloc[0] - 1,
        "max_drawdown": float((1 - equity / equity.cummax()).max()),
        "sharpe": float(daily.mean() / sd * 252 ** 0.5) if sd > 0 else 0.0,
    }


def buy_and_hold(df: pd.DataFrame, cfg: Config, start=None, end=None) -> pd.Series:
    df = df.loc[start:end]
    qty = (cfg.cash - cfg.fee) / (df["open"].iloc[0] * (1 + cfg.slippage))
    return (qty * df["close"]).rename("buy and hold")


def verdict(strategy: dict, benchmark: dict) -> list[tuple[str, bool]]:
    return [
        ("Made money after costs", strategy["return"] > 0),
        ("Largest fall under 15%", strategy["max_drawdown"] < 0.15),
        ("Return for risk at least equal to buy and hold",
         strategy["sharpe"] >= benchmark["sharpe"]),
    ]
