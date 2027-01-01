import pytest
from bot.rules import Config, add_indicators, position_size
from tests.helpers import bars

FREE = Config(fee=0, slippage=0)


def test_size_risks_one_percent():
    # $10 risk / 8% stop = $125 position
    assert position_size(1000, 1000, 100, 92, FREE) * 100 == pytest.approx(125, abs=0.01)


def test_size_capped_at_quarter_of_equity():
    assert position_size(1000, 1000, 100, 99, FREE) * 100 == pytest.approx(250, abs=0.01)


def test_size_never_exceeds_cash_including_fee():
    qty = position_size(1000, 50, 100, 99, Config(fee=1, slippage=0))
    assert qty * 100 + 1 <= 50


def test_size_zero_when_no_cash_or_bad_stop():
    assert position_size(1000, 0, 100, 92, FREE) == 0
    assert position_size(1000, 1000, 100, 100, FREE) == 0


def test_buy_needs_breakout_above_prior_closes():
    df = add_indicators(bars([100.0] * 250 + [101.0, 101.0]), FREE)
    assert not df["buy"].iloc[249]
    assert df["buy"].iloc[250]
    assert not df["buy"].iloc[251]  # equal to the prior high is not a new high


def test_exit_when_close_breaks_25_day_low():
    df = add_indicators(bars([100.0] * 250 + [99.0]), FREE)
    assert not df["sell"].iloc[249]
    assert df["sell"].iloc[250]
