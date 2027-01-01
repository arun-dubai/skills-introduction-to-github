# Trading bot

A learning project. It tests a simple trend strategy on ETFs, on past prices.
It cannot place orders yet, and will never have a live-money option.

## Run it
```
pip install -r requirements.txt
python -m pytest                  # check the bot's own logic
python -m bot                     # practice years, up to the end of 2021
python -m bot --fee 1             # same, with a $1 fee per order
python -m bot --unseen            # final exam, 2022 onwards: run ONCE
```
Prices come from Alpaca (set `ALPACA_KEY_ID` and `ALPACA_SECRET_KEY`), or from
your own files with `--csv FOLDER` (`SPY.csv` with date,open,high,low,close).
Never put keys in a file in this repo: it is public.

## The rules
| | |
|---|---|
| Buy | Close above the 200-day average and above the highest close of the last 50 days |
| Stop | 2.5 x the ETF's normal daily movement below the entry |
| Sell | Close below the lowest close of the last 25 days |
| Size | Risk 1% of the account, at most 25% in one ETF, at most 4 ETFs |
| Brakes | Down 6% in a month: no new trades that month. Down 15% from the peak: stop |

Change them in `Config` in `bot/rules.py`. Changing rules after seeing the
unseen years makes that exam worthless.

## What the backtest leaves out
- Idle cash earns no interest, and dividend tax is ignored.
- A stop can fill worse than modelled in a fast market.
- These ETFs were picked today, knowing that they survived.
