# 策略 2：動能輪動（先跑 download_data.py）
# 規則：每個月最後一個交易日收盤後，看 SPY、QQQ、TLT、GLD 過去 126 天（約 6 個月）誰漲最多，
#       下個月就全部持有那一個。參數在看結果之前就固定，之後不准改（避免 overfitting）。
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

LOOKBACK = 126  # 約 6 個月的交易日
COST = 0.0005   # 每次買或賣扣 0.05%（換一檔 = 賣一次＋買一次 = 0.1%）
START = "2006-01-01"  # 兩個策略都有足夠資料暖機之後才開始比

prices = pd.read_csv("data/prices.csv", index_col=0, parse_dates=True)
prices = prices[["SPY", "QQQ", "TLT", "GLD"]].dropna()
ret = prices.pct_change()

# --- 新觀念 1：過去 126 天的漲幅 ---
mom = prices.pct_change(LOOKBACK)

# --- 新觀念 2：只取每個月最後一個交易日，選出第一名 ---
month_end = mom.dropna().groupby(mom.dropna().index.to_period("M")).tail(1)
pick = month_end.idxmax(axis=1)  # 每列（每個月）數字最大的那一欄的名字，例如 "TLT"

# --- 新觀念 3：把每月的選擇攤到每一天，再 shift(1)：月底收盤決定，隔天才開始持有 ---
hold = pick.reindex(prices.index).ffill().shift(1)

weights = pd.get_dummies(hold).reindex(columns=prices.columns, fill_value=0).astype(float)
turnover = weights.diff().abs().sum(axis=1).fillna(0)  # 換一檔 = 2（賣＋買），第一次進場 = 1
momentum = ((weights * ret).sum(axis=1) - turnover * COST)[START:]

# 200MA 策略（跟 backtest_ma.py 一樣），放在同一段期間比較才公平
spy = prices["SPY"]
signal = (spy > spy.rolling(200).mean()).astype(int).shift(1).fillna(0)
ma200 = (ret["SPY"] * signal - signal.diff().abs().fillna(0) * COST)[START:]
buyhold = ret["SPY"][START:]


def metrics(r):
    r = r.dropna()
    equity = (1 + r).cumprod()
    years = len(r) / 252
    cagr = equity.iloc[-1] ** (1 / years) - 1
    vol = r.std() * np.sqrt(252)
    sharpe = r.mean() / r.std() * np.sqrt(252)
    mdd = (equity / equity.cummax() - 1).min()
    return cagr, vol, sharpe, mdd


strategies = [("動能輪動", momentum), ("200MA", ma200), ("買進持有 SPY", buyhold)]

print(f"期間 {START} 起，COST = {COST:.2%}，動能輪動換倉 {int((turnover[START:] == 2).sum())} 次")
for name, r in strategies:
    c, v, s, m = metrics(r)
    print(f"{name}: 年化報酬 {c:.1%} | 波動 {v:.1%} | Sharpe {s:.2f} | 最大回撤 {m:.1%}")

print("\n--- 訓練期 vs 測試期（動能輪動）---")
for label, r in [("2006-2018（訓練）", momentum[:"2018"]), ("2019 以後（測試）", momentum["2019":])]:
    c, v, s, m = metrics(r)
    print(f"{label}: 年化 {c:.1%} | Sharpe {s:.2f} | 最大回撤 {m:.1%}")

print("\n--- 特別的年份 ---")
for year in ["2008", "2020", "2022"]:
    row = " | ".join(f"{name} {(1 + r[year]).prod() - 1:+.1%}" for name, r in strategies)
    print(f"{year}: {row}")

print("\n--- 動能輪動持有每個 ETF 的時間 ---")
print(hold[START:].value_counts(normalize=True).map("{:.0%}".format).to_string())

print(f"\n截至 {pick.index[-1].date()} 的第一名: {pick.iloc[-1]}（要等月底最後一個交易日才算正式決定）")

# 上圖：1 美元變成多少；下圖：回撤（離之前最高點跌了幾 %）
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
for label, (_, r) in zip(["Momentum rotation", "200-day MA", "Buy & hold SPY"], strategies):
    equity = (1 + r).cumprod()
    ax1.plot(equity, label=label)
    ax2.plot(equity / equity.cummax() - 1, label=label)
ax1.set_title("Growth of $1 (from 2006, log scale)")
ax1.set_yscale("log")
ax1.legend()
ax2.set_title("Drawdown (drop from previous peak)")
ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
fig.tight_layout()
plt.savefig("result_momentum.png", dpi=120)
print("\n圖存到 result_momentum.png")
plt.show()
