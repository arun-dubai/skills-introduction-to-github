import numpy as np
import pandas as pd
import pytest
from bot import data
from bot.report import buy_and_hold, metrics, verdict
from bot.rules import Config
from tests.helpers import bars


@pytest.mark.parametrize("col,value", [("close", np.nan), ("open", 0), ("high", 1.0)])
def test_bad_prices_refused(col, value):
    df = bars([100.0] * 10)
    df.iloc[5, df.columns.get_loc(col)] = value
    with pytest.raises(ValueError, match="SPY"):
        data.validate("SPY", df)


def test_duplicate_days_refused():
    df = bars([100.0] * 10)
    with pytest.raises(ValueError, match="duplicate"):
        data.validate("SPY", pd.concat([df, df.iloc[-1:]]))


def test_csv_round_trip_and_missing_file(tmp_path):
    df = bars([100.0, 101.0])
    df.rename_axis("date").to_csv(tmp_path / "SPY.csv")
    assert data.load_csv_dir(tmp_path, ["SPY"])["SPY"]["close"].tolist() == [100.0, 101.0]
    with pytest.raises(FileNotFoundError, match="QQQ"):
        data.load_csv_dir(tmp_path, ["QQQ"])


def test_alpaca_follows_pages(monkeypatch):
    def bar(day, c):
        return {"t": f"2024-01-0{day}T05:00:00Z", "o": c, "h": c + 1, "l": c - 1, "c": c}
    pages = [{"bars": {"SPY": [bar(2, 10)]}, "next_page_token": "x"},
             {"bars": {"SPY": [bar(3, 11)]}, "next_page_token": None}]

    class Reply:
        status_code = 200
        def __init__(self, body): self.body = body
        def raise_for_status(self): pass
        def json(self): return self.body
    monkeypatch.setattr(data.requests, "get", lambda *a, **k: Reply(pages.pop(0)))
    df = data.load_alpaca(["SPY"], "2024-01-01", "2024-01-31")["SPY"]
    assert df["close"].tolist() == [10, 11]
    assert str(df.index[0].date()) == "2024-01-02"


def test_metrics_known_values():
    m = metrics(pd.Series([100.0, 120.0, 90.0, 110.0], index=pd.bdate_range("2024", periods=4)))
    assert m["return"] == pytest.approx(0.10)
    assert m["max_drawdown"] == pytest.approx(0.25)


def test_metrics_count_first_day_costs():
    eq = pd.Series([99.0, 99.0], index=pd.bdate_range("2024", periods=2))
    assert metrics(eq, 100.0)["return"] == pytest.approx(-0.01)


def test_buy_and_hold_tracks_price():
    df = bars([100.0, 100.0, 150.0])
    eq = buy_and_hold(df, Config(fee=0, slippage=0))
    assert eq.iloc[-1] == pytest.approx(1500)


def test_verdict_needs_all_three():
    good = {"return": 0.2, "max_drawdown": 0.1, "sharpe": 1.0}
    bench = {"return": 0.5, "max_drawdown": 0.3, "sharpe": 0.8}
    assert all(ok for _, ok in verdict(good, bench))
    for bad in ({"return": -0.1}, {"max_drawdown": 0.15}, {"sharpe": 0.7}):
        assert not all(ok for _, ok in verdict(good | bad, bench))
