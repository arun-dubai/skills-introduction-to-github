import numpy as np
import pandas as pd
import pytest
from bot.backtest import run_backtest
from bot.rules import Config
from tests.helpers import bars, random_walk

FREE = Config(fee=0, slippage=0)


def breakout(after):
    """Flat for 250 days, breakout on day 250, then `after`."""
    return bars([100.0] * 250 + [101.0] + list(after))


def gap_down(df, day, price):
    """Open far below the previous close, so the stop cannot fill at its own price."""
    df.iloc[day, df.columns.get_loc("open")] = price
    df.iloc[day, df.columns.get_loc("high")] = price + 0.5
    return df


def test_buys_at_next_open_not_signal_close():
    df = breakout([102.0] * 5)
    df.iloc[251, df.columns.get_loc("open")] = 101.5
    t = run_backtest({"A": df}, FREE).open_trades[0]
    assert t.entry_date == df.index[251]
    assert t.entry == 101.5


def test_stop_fills_at_stop_price():
    df = breakout([101.0, 101.0, 90.0])
    t = run_backtest({"A": df}, FREE).trades[0]
    assert t.reason == "stop"
    assert t.exit == pytest.approx(t.stop)
    assert t.pnl < 0


def test_gap_below_stop_fills_at_open():
    df = breakout([101.0, 101.0, 80.0])
    df.iloc[253, df.columns.get_loc("open")] = 82.0
    df.iloc[253, df.columns.get_loc("high")] = 82.5
    t = run_backtest({"A": df}, FREE).trades[0]
    assert t.exit == 82.0 < t.stop


def test_stop_is_active_on_entry_day():
    df = breakout([90.0])
    t = run_backtest({"A": df}, FREE).trades[0]
    assert t.exit_date == t.entry_date and t.reason == "stop"


@pytest.mark.parametrize("cut", [700, 1000, 1300])
def test_future_data_cannot_change_the_past(cut):
    full = {s: random_walk(i) for i, s in enumerate("ABCDE")}
    short = {s: d.iloc[:cut] for s, d in full.items()}
    a, b = run_backtest(full, Config()).equity, run_backtest(short, Config()).equity
    pd.testing.assert_series_equal(a.iloc[: len(b)], b)


def test_money_adds_up_and_limits_hold():
    prices = {s: random_walk(i) for i, s in enumerate("ABCDEFGH")}
    r = run_backtest(prices, Config(fee=1))
    assert len(r.trades) > 20
    assert 1000 + sum(t.pnl for t in r.trades) == pytest.approx(r.equity.iloc[-1])
    assert r.min_cash >= 0
    assert r.max_positions <= 4


def test_halts_after_15_percent_drawdown():
    cfg = Config(fee=0, slippage=0, risk=0.5, max_weight=1.0, max_month_loss=1.0)
    rally = [101.0 + i for i in range(200)]
    df = gap_down(breakout([101.0, 50.0] + rally), 252, 50.0)
    r = run_backtest({"A": df}, cfg)
    assert r.halted_on == df.index[252]
    assert len(r.trades) == 1 and not r.open_trades   # ignores the later rally
    assert r.equity.loc[r.halted_on:].nunique() == 1


def test_halt_sells_what_is_still_held():
    # B keeps rising while A's gap trips the account stop.
    cfg = Config(fee=0, slippage=0, risk=0.5, max_weight=0.5, max_month_loss=1.0)
    a = gap_down(breakout([101.0, 50.0] + [50.0] * 20), 252, 50.0)
    r = run_backtest({"A": a, "B": breakout([101.0] * 22)}, cfg)
    sold = {t.symbol: t for t in r.trades}
    assert sold["B"].reason == "account stop"
    assert sold["B"].exit_date == a.index[253]
    assert not r.open_trades


def test_monthly_loss_blocks_new_trades_until_next_month():
    # A >6% loss on a gap, then a new breakout in the same month.
    df = gap_down(breakout([101.0, 90.0] + [102.0 + i for i in range(60)]), 252, 90.0)
    base = dict(fee=0, slippage=0, risk=0.5, max_weight=1.0, max_drawdown=0.99)

    def second_entry(**limit):
        r = run_backtest({"A": df}, Config(**base, **limit))
        assert r.trades[0].pnl < -60
        return r.trades[0].exit_date, (r.trades + r.open_trades)[1].entry_date

    lost, again = second_entry()
    assert again.to_period("M") > lost.to_period("M")
    lost, again = second_entry(max_month_loss=1.0)
    assert again.to_period("M") == lost.to_period("M")


def test_too_little_history_is_refused():
    with pytest.raises(ValueError, match="history"):
        run_backtest({"A": bars(np.linspace(100, 120, 150))}, FREE)
