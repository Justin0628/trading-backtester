# Trading Backtester

A rules-based ETF trading project: I backtest simple strategies on 20 years of daily data, check them out of sample, and paper-trade (then trade small real money) using the signal each day after the close.

## Strategies
| Strategy | CAGR | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|
| 200-day MA trend (SPY) | _fill in_ | | | |
| Buy & hold SPY | _fill in_ | | | |

![Growth of $1](result_ma.png)

## Avoiding common mistakes
- Signals use yesterday's close and trade the next day (`shift(1)`) to avoid look-ahead bias.
- Long only, 0.05% cost per trade.
- Parameters chosen on 2005–2018; 2019+ used only for testing.

## Live record
Paper trading on Interactive Brokers (TWS paper account) started 2026-11-26 (`paper_log.csv`).

## Limitations
Past results don't guarantee future returns; daily data only; no taxes modeled.

## How to run
```
pip install -r requirements.txt
python download_data.py
python backtest_ma.py
python daily_signal.py
```
