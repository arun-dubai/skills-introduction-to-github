# Backtester (Stage 1) Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Steps use checkboxes.

**Goal:** test the spec's rules on past prices, honestly, after costs.
**Architecture:** `rules.py` holds pure trading rules (shared with later stages);
`backtest.py` simulates days; `data.py` loads prices; `report.py` measures and judges.
**Tech stack:** Python 3.11+, pandas, requests, pytest.
**Spec:** `docs/superpowers/specs/2027-01-01-trading-bot-design.md`

## Global constraints
- Every number comes from the spec and lives in `Config`.
- Decide at the close, trade at the next open. No future data. No keys in the repo.

## Review focus (each has a test)
1. Future data leaking into decisions: cutting off later data must not change earlier results.
2. Price gapping below the stop: fill at the open, not the stop.
3. Bad or missing prices: refuse with a clear message.
4. Too little history for a 200-day average: refuse, don't report zero trades.
5. Fees on a small account: cash never goes negative.

## Tasks
- [x] **1. Rules** `add_indicators(df, cfg)`, `position_size(equity, cash, entry, stop, cfg) -> float`
- [x] **2. Simulation** `run_backtest(prices, cfg, start, end) -> Result(equity, trades, halted_on)`
- [x] **3. Prices** `load_csv_dir(path, symbols)`, `load_alpaca(symbols, start, end)`, `validate(symbol, df)`
- [x] **4. Report** `metrics(equity)`, `buy_and_hold(df, cfg, start, end)`, `verdict(strategy, benchmark)`, command line
