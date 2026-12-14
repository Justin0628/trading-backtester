# Step 4 + 5：200 日均線策略回測（先跑 download_data.py）
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

COST = 0.0005  # 11/28 改成 0.0005（每次換倉扣 0.05% 手續費＋滑價），看結果差多少

prices = pd.read_csv("data/prices.csv", index_col=0, parse_dates=True)
spy = prices["SPY"].dropna()

ret = spy.pct_change()              # 每天漲跌幅
ma200 = spy.rolling(200).mean()     # 200 日均線
# 用「昨天收盤」的訊號決定「今天」持不持有，避免偷看未來（look-ahead bias）
signal = (spy > ma200).astype(int).shift(1).fillna(0)  # 只做多：1＝持有，0＝現金

trades = signal.diff().abs().fillna(0)          # 換倉那天 = 1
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


print(f"交易成本 COST = {COST:.2%}，換倉次數 {int(trades.iloc[200:].sum())}")
for name, r in [("200MA 策略", strategy), ("買進持有 SPY", buyhold)]:
    c, v, s, m = metrics(r)
    print(f"{name}: 年化報酬 {c:.1%} | 波動 {v:.1%} | Sharpe {s:.2f} | 最大回撤 {m:.1%}")

# Step 5：訓練期／測試期（2019 以後只驗證，不准回頭調參數）
print("\n--- 訓練期 vs 測試期 ---")
for label, r in [("2005-2018（訓練）", strategy[:"2018"]), ("2019 以後（測試）", strategy["2019":])]:
    c, v, s, m = metrics(r)
    print(f"{label}: 年化 {c:.1%} | Sharpe {s:.2f} | 最大回撤 {m:.1%}")

(1 + strategy).cumprod().plot(label="200MA strategy")
(1 + buyhold).cumprod().plot(label="Buy & hold SPY")
plt.legend()
plt.title("Growth of $1")
plt.savefig("result_ma.png")
print("\n圖存到 result_ma.png")
plt.show()
