# Trading Backtester

A rules-based ETF trading project: I backtest simple strategies on 20 years of daily data, check them out of sample, and paper-trade the winner using the signal each day after the close.

## Strategy 1: 200-day moving average (SPY)
Hold SPY when yesterday's close is above its 200-day average; otherwise hold cash.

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

## Strategy 2: momentum rotation (SPY, QQQ, TLT, GLD)
On the last trading day of each month, rank the four ETFs by their return over the past 126 trading days (about 6 months) and hold only the top one next month. The lookback, the monthly schedule and the "top 1" rule were fixed **before** I looked at any results, and I did not change them afterwards.

Same period for all three (2006-01-01 to 2026-12-11), 0.05% cost per buy or sell:

| Strategy | CAGR | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|
| Momentum rotation | 9.3% | 19.6% | 0.55 | -42.0% |
| 200-day MA (SPY) | 8.1% | 11.7% | 0.73 | -21.5% |
| Buy & hold SPY | 10.6% | 19.2% | 0.62 | -55.2% |

**In-sample vs out-of-sample (momentum rotation)**

| Period | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| 2006–2018 (training) | 10.7% | 0.64 | -25.6% |
| 2019–2026 (test) | 7.2% | 0.43 | -33.6% |

**Crisis years**

| Year | Momentum rotation | 200-day MA | Buy & hold SPY |
|---|---|---|---|
| 2008 (financial crisis) | +19.1% | -4.1% | -36.8% |
| 2020 (COVID crash) | +1.2% | +9.6% | +18.3% |
| 2022 (stocks and bonds fell together) | -30.2% | -15.5% | -18.2% |

Time spent in each ETF: QQQ 46%, GLD 27%, TLT 15%, SPY 11%.

![Momentum vs 200-day MA vs buy & hold, with drawdowns](result_momentum.png)

## Findings
1. **I guessed wrong about 2008.** I expected the 200-day MA to do best in the crash. Momentum rotation did much better (+19% vs -4%). It held gold (GLD) from January to July (+9%), switched to QQQ just before the September crash (-14%), then moved to long-term Treasuries (TLT) for October to December (+27%) as investors fled to safety. Going to cash only avoids losses; rotating can also profit from the asset people flee to, but it reacts with a delay, as the QQQ months show.
2. **The same idea failed badly in 2022.** That year stocks and bonds fell together, so there was no safe asset to rotate into, and momentum lost 30%.
3. **Momentum looked better in training than in testing.** Its CAGR fell from 10.7% to 7.2% and its Sharpe from 0.64 to 0.43 after 2018, while the 200-day MA held up (6.6% to 10.7%). This is why I paper-trade the 200-day MA, not the strategy with the higher full-period return.
4. **Real trading is noisier than a backtest.** In my first two weeks of paper trading, SPY crossed above its 200-day average on 2026-11-30 and fell back below on 2026-12-04, a whipsaw that would have lost roughly 0.7% (close to close) plus two trading costs.

## Avoiding common mistakes
- Signals use yesterday's close and trade the next day (`shift(1)`) to avoid look-ahead bias.
- Long only, no leverage, 0.05% cost per trade.
- Rules and parameters were fixed on 2005–2018; 2019+ is used only for testing.

## Live record
- **Paper trading:** Interactive Brokers (TWS paper account), 200-day MA signal, logged in `paper_log.csv` from 2026-11-25. I did not run the signal from 2026-11-28 to 2026-12-13 (exams), so the 11/30–12/04 whipsaw above was found afterwards and was not traded. The paper account was in cash, which matched the signal again from 12/04.
- **Real account (in progress):** `schwab_trade.py` will trade the same signal in a small Schwab account through the Schwab Trader API, which still needs approval. It defaults to `DRY_RUN = True` (prints the order without sending it). Even with dry run off, it requires typing `YES` before any order and refuses to trade if any check fails: SPY only, buys paid from cash only (no margin), never sells more than it owns (no shorting), a dollar cap per order, and at most one order per day. Keys live in `.env`, which is never uploaded.

## Limitations
- Past results don't guarantee future returns; daily closing prices only (trades are assumed to fill at the close); no taxes modeled.
- **Selection bias:** I picked SPY, QQQ, TLT and GLD knowing they are well-known today. An investor in 2005 might not have chosen QQQ, which the momentum strategy held 46% of the time, so its backtest is probably better than it would have been in real time.
- Only one parameter set was tested for each strategy, on purpose; a different lookback could give different results.

## How to run
```
pip install -r requirements.txt
python download_data.py
python backtest_ma.py          # strategy 1
python backtest_momentum.py    # strategy 2 vs strategy 1 vs buy & hold
python daily_signal.py         # today's 200-day MA signal, logged to paper_log.csv
python schwab_trade.py         # Schwab order (dry run by default; needs .env, see .env.example)
```
