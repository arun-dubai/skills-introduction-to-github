"""Run with: python -m bot [--csv FOLDER] [--unseen]"""
import argparse
from datetime import date, timedelta

from .backtest import run_backtest
from .data import load_alpaca, load_csv_dir
from .report import buy_and_hold, metrics, verdict
from .rules import ETFS, Config

UNSEEN_START = "2022-01-01"


def main():
    p = argparse.ArgumentParser(prog="python -m bot", description="Backtest the trading rules")
    p.add_argument("--csv", help="folder of SPY.csv etc. (default: download from Alpaca)")
    p.add_argument("--symbols", nargs="+", default=ETFS, help="first one is the benchmark")
    p.add_argument("--start", help="first day to trade")
    p.add_argument("--end", help="last day to trade (default: the day before the unseen years)")
    p.add_argument("--fee", type=float, default=Config.fee, help="dollars per order")
    p.add_argument("--unseen", action="store_true",
                   help=f"final exam from {UNSEEN_START}: use once, after the rules are fixed")
    a = p.parse_args()
    cfg = Config(fee=a.fee)
    if a.unseen and (a.start or a.end):
        p.error("--unseen sets its own dates")

    yesterday = str(date.today() - timedelta(days=1))
    prices = load_csv_dir(a.csv, a.symbols) if a.csv else load_alpaca(a.symbols, "2016-01-01", yesterday)
    if a.unseen:
        start, end = UNSEEN_START, None
    else:
        end = a.end or "2021-12-31"
        # Skip the warm-up so the bot and buy-and-hold start on the same day.
        start = a.start or str(max(df.index[Config.trend_days] for df in prices.values()).date())

    r = run_backtest(prices, cfg, start, end)
    bench = metrics(buy_and_hold(prices[a.symbols[0]], cfg, start, end), cfg.cash)
    m = metrics(r.equity, cfg.cash)
    print(f"\n{r.equity.index[0].date()} to {r.equity.index[-1].date()}, "
          f"${cfg.cash:,.0f} start, ${cfg.fee:.2f} per order\n")
    print(f"{'':18}{'Bot':>10}{'Hold ' + a.symbols[0]:>12}")
    for label, key, fmt in [("Total return", "return", ".1%"), ("Largest fall", "max_drawdown", ".1%"),
                            ("Return for risk", "sharpe", ".2f")]:
        print(f"{label:18}{m[key]:>10{fmt}}{bench[key]:>12{fmt}}")
    wins = sum(t.pnl > 0 for t in r.trades)
    print(f"\nClosed trades: {len(r.trades)}, winners: {wins}, still open: {len(r.open_trades)}")
    print(f"Fees paid: ${cfg.fee * (2 * len(r.trades) + len(r.open_trades)):.2f}")
    if r.halted_on is not None:
        print(f"Account stop hit on {r.halted_on.date()}: no trading after that")
    print("\nPass mark" + ("" if a.unseen else " (practice years, doesn't count)"))
    for label, ok in verdict(m, bench):
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")


if __name__ == "__main__":
    try:
        main()
    except (PermissionError, FileNotFoundError, ValueError) as e:
        raise SystemExit(f"Stopped: {e}")
