# Trading bot: short design

**Why:** take emotion out of trading. A beginner with a small account ($1,000)
gets a bot that sizes every trade, always sets a stop, and explains itself.

**Goal:** find out honestly and cheaply whether a simple trend strategy works.
**Not goals:** day trading, gold, crypto, leverage, short selling, price prediction.
**Would be a failure:** a good-looking backtest that is wrong, or any path to live money.

## Approaches
- **A. Small Python bot (chosen):** every rule is readable; the backtest and
  paper trading share the same rules. Fewer features.
- B. Ready-made framework: more features, harder to learn and debug.
- C. TradingView/MT5: quick charts, less control, pulls towards leveraged gold.

## Rules (fixed before seeing results)
- ETFs: SPY, QQQ, IWM, EFA, EEM, TLT, IEF, VNQ. Daily prices, adjusted for dividends.
- Decide after the close; trade at the next open.
- Buy: close above its 200-day average AND above the highest close of the prior 50 days.
- Stop: 2.5 x ATR(20) below the entry price. If price gaps past it, fill at the open.
- Trend exit: close below the lowest close of the prior 25 days.
- Size: risk 1% of equity, at most 25% of equity per position, 4 positions, never more than cash.
- Down 6% from the start of the month: no new trades until next month.
- Down 15% from the peak: sell everything and stop.
- Costs: 0.05% slippage per side plus a configurable fee per order (default $0.35).

## Pass mark (on unseen years, from 2022-01-01)
All three, after costs:
1. Positive total return.
2. Maximum drawdown under 15%.
3. Return-to-risk (Sharpe) at least equal to buying and holding SPY.

Otherwise the strategy is changed or dropped. Once the unseen years have been
looked at, they no longer count as unseen for a changed strategy.

## Stages
1. Backtester. 2. Daily signals. 3. Automatic paper orders (Alpaca paper address only).
There is no live trading option. API keys are never stored in the repo.

## Builder's calls
Python with pandas; code in `trading-bot/`; prices from Alpaca, or from CSV files.
The exact stop, exit, ETF list, costs and pass mark above are proposals the owner can change.
