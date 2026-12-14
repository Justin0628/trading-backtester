# Trading Backtester

A rules-based ETF trading project: I backtest simple strategies on 20 years of daily data, check them out of sample, and paper-trade (then trade small real money) using the signal each day after the close.

## Strategies
Daily data from late 2005 to 2026-12-11 (the first 200 days are used to warm up the moving average). The strategy includes a 0.05% cost on each of its 128 trades.

| Strategy | CAGR | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|
| 200-day MA trend (SPY) | 8.1% | 11.7% | 0.72 | -21.5% |
| Buy & hold SPY | 10.8% | 19.2% | 0.63 | -55.2% |

The trend rule earned less than simply holding SPY, but its worst drop was about 21% instead of 55% (2008), so return per unit of risk (Sharpe) was higher.

**In-sample vs out-of-sample (200-day MA, with costs)**

| Period | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| 2005–2018 (training) | 6.6% | 0.62 | -21.5% |
| 2019–2026 (test, never used for tuning) | 10.7% | 0.88 | -20.7% |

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
