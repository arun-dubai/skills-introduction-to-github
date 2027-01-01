"""Replay history one day at a time: decide at the close, trade at the next open."""
from dataclasses import dataclass, field

import pandas as pd

from .rules import Config, add_indicators, position_size


@dataclass
class Trade:
    symbol: str
    entry_date: pd.Timestamp
    entry: float
    qty: float
    stop: float
    last: float
    exit_date: pd.Timestamp | None = None
    exit: float | None = None
    reason: str = ""
    pnl: float = 0.0


@dataclass
class Result:
    equity: pd.Series
    trades: list[Trade] = field(default_factory=list)   # closed trades
    open_trades: list[Trade] = field(default_factory=list)
    halted_on: pd.Timestamp | None = None
    min_cash: float = 0.0
    max_positions: int = 0


def run_backtest(prices: dict[str, pd.DataFrame], cfg: Config,
                 start: str | None = None, end: str | None = None) -> Result:
    for s, df in prices.items():
        before = df if start is None else df.loc[df.index < pd.Timestamp(start)]
        if len(before) < cfg.trend_days:
            raise ValueError(f"{s}: not enough history, need {cfg.trend_days} days"
                             f"{' before ' + str(start) if start else ''}, got {len(before)}")
    rows = {s: add_indicators(df, cfg).to_dict("index") for s, df in prices.items()}
    days = pd.DatetimeIndex(sorted(set().union(*(df.index for df in prices.values()))))
    if start:
        days = days[days >= pd.Timestamp(start)]
    if end:
        days = days[days <= pd.Timestamp(end)]
    if days.empty:
        raise ValueError("no trading days in the chosen dates")

    cash = equity = peak = month_start = min_cash = cfg.cash
    month, month_locked, halted_on, most_held = None, False, None, 0
    held: dict[str, Trade] = {}
    closed: list[Trade] = []
    to_sell: dict[str, str] = {}
    to_buy: list[tuple[str, float]] = []     # symbol, atr at the decision
    curve = []

    def sell(symbol, day, price, reason):
        nonlocal cash
        t = held.pop(symbol)
        t.exit_date, t.exit, t.reason = day, price * (1 - cfg.slippage), reason
        cash += t.qty * t.exit - cfg.fee
        t.pnl = t.qty * (t.exit - t.entry) - 2 * cfg.fee
        closed.append(t)

    for day in days:
        today = {s: r[day] for s, r in rows.items() if day in r}
        if day.to_period("M") != month:
            month, month_start, month_locked = day.to_period("M"), equity, False

        # 1. At the open: yesterday's decisions. Sells first, to free up cash.
        for s in [s for s in to_sell if s in today]:
            sell(s, day, today[s]["open"], to_sell.pop(s))
        for s, atr in to_buy:
            if s not in today or month_locked or len(held) >= cfg.max_positions:
                continue
            entry = today[s]["open"] * (1 + cfg.slippage)
            stop = entry - cfg.atr_stop * atr
            qty = position_size(equity, cash, entry, stop, cfg)
            if qty > 0:
                cash -= qty * entry + cfg.fee
                held[s] = Trade(s, day, entry, qty, stop, last=entry)
        to_buy = []
        most_held, min_cash = max(most_held, len(held)), min(min_cash, cash)

        # 2. During the day: stops. A gap below the stop fills at the open.
        for s in [s for s in held if s in today and today[s]["low"] <= held[s].stop]:
            sell(s, day, min(today[s]["open"], held[s].stop), "stop")
            to_sell.pop(s, None)

        # 3. At the close: value the account, check limits, decide for tomorrow.
        for s, t in held.items():
            if s in today:
                t.last = today[s]["close"]
        equity = cash + sum(t.qty * t.last for t in held.values())
        curve.append(equity)
        peak = max(peak, equity)
        if equity <= month_start * (1 - cfg.max_month_loss):
            month_locked = True
        if halted_on is None and equity <= peak * (1 - cfg.max_drawdown):
            halted_on = day
            to_sell = {s: "account stop" for s in held}
        if halted_on is not None:
            continue
        for s in held:
            if s in today and today[s]["sell"]:
                to_sell[s] = "trend ended"
        picks = [s for s, r in today.items() if r["buy"] and s not in held]
        picks.sort(key=lambda s: -today[s]["strength"])      # strongest trend first
        to_buy = [(s, today[s]["atr"]) for s in picks]

    return Result(pd.Series(curve, index=days, name="equity"), closed,
                  list(held.values()), halted_on, min_cash, most_held)
