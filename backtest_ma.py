# Strategy 1: 200-day moving average backtest (run download_data.py first)
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

COST = 0.0005  # 0.05% per trade (commission + slippage); was 0.0 before 11/28

prices = pd.read_csv("data/prices.csv", index_col=0, parse_dates=True)
spy = prices["SPY"].dropna()

ret = spy.pct_change()              # daily return
ma200 = spy.rolling(200).mean()     # 200-day moving average
# Use yesterday's close to decide today's position, so we never peek at the future (look-ahead bias)
signal = (spy > ma200).astype(int).shift(1).fillna(0)  # long only: 1 = hold SPY, 0 = cash

trades = signal.diff().abs().fillna(0)          # 1 on days the position changes
strategy = (ret * signal - trades * COST).iloc[200:]
buyhold = ret.iloc[200:]


def metrics(r):
    r = r.dropna()
    equity = (1 + r).cumprod()
    years = len(r) / 252
    cagr = equity.iloc[-1] ** (1 / years) - 1
    vol = r.std() * np.sqrt(252)
    sharpe = r.mean() / r.std() * np.sqrt(252)
    mdd = (equity / equity.cummax() - 1).min()
    return cagr, vol, sharpe, mdd


print(f"Trading cost COST = {COST:.2%}, trades {int(trades.iloc[200:].sum())}")
for name, r in [("200-day MA", strategy), ("Buy & hold SPY", buyhold)]:
    c, v, s, m = metrics(r)
    print(f"{name}: CAGR {c:.1%} | volatility {v:.1%} | Sharpe {s:.2f} | max drawdown {m:.1%}")

# Training vs test period (2019+ is only for testing, never for tuning)
print("\n--- Training vs test ---")
for label, r in [("2005-2018 (training)", strategy[:"2018"]), ("2019+ (test)", strategy["2019":])]:
    c, v, s, m = metrics(r)
    print(f"{label}: CAGR {c:.1%} | Sharpe {s:.2f} | max drawdown {m:.1%}")

(1 + strategy).cumprod().plot(label="200MA strategy")
(1 + buyhold).cumprod().plot(label="Buy & hold SPY")
plt.legend()
plt.title("Growth of $1")
plt.savefig("result_ma.png")
print("\nChart saved to result_ma.png")
plt.show()
