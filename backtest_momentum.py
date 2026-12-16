# Strategy 2: momentum rotation (run download_data.py first)
# Rule: after the close on the last trading day of each month, find which of SPY, QQQ, TLT, GLD rose the most
#       over the past 126 trading days (about 6 months) and hold only that one next month.
#       The parameters were fixed before looking at any results and are not changed afterwards (avoids overfitting).
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

LOOKBACK = 126  # about 6 months of trading days
COST = 0.0005   # 0.05% per buy or sell (switching ETFs = one sell + one buy = 0.1%)
START = "2006-01-01"  # start comparing once both strategies have enough warm-up data

prices = pd.read_csv("data/prices.csv", index_col=0, parse_dates=True)
prices = prices[["SPY", "QQQ", "TLT", "GLD"]].dropna()
ret = prices.pct_change()

# --- New idea 1: return over the past 126 days ---
mom = prices.pct_change(LOOKBACK)

# --- New idea 2: keep only the last trading day of each month and pick the winner ---
month_end = mom.dropna().groupby(mom.dropna().index.to_period("M")).tail(1)
pick = month_end.idxmax(axis=1)  # name of the column with the largest value in each row (month), e.g. "TLT"

# --- New idea 3: spread each monthly pick over every day, then shift(1): decide at the close, hold from the next day ---
hold = pick.reindex(prices.index).ffill().shift(1)

weights = pd.get_dummies(hold).reindex(columns=prices.columns, fill_value=0).astype(float)
turnover = weights.diff().abs().sum(axis=1).fillna(0)  # switching = 2 (sell + buy), first entry = 1
momentum = ((weights * ret).sum(axis=1) - turnover * COST)[START:]

# 200-day MA strategy (same as backtest_ma.py), over the same period so the comparison is fair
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


strategies = [("Momentum rotation", momentum), ("200-day MA", ma200), ("Buy & hold SPY", buyhold)]

print(f"From {START}, COST = {COST:.2%}, momentum switches {int((turnover[START:] == 2).sum())}")
for name, r in strategies:
    c, v, s, m = metrics(r)
    print(f"{name}: CAGR {c:.1%} | volatility {v:.1%} | Sharpe {s:.2f} | max drawdown {m:.1%}")

print("\n--- Training vs test (momentum rotation) ---")
for label, r in [("2006-2018 (training)", momentum[:"2018"]), ("2019+ (test)", momentum["2019":])]:
    c, v, s, m = metrics(r)
    print(f"{label}: CAGR {c:.1%} | Sharpe {s:.2f} | max drawdown {m:.1%}")

print("\n--- Crisis years ---")
for year in ["2008", "2020", "2022"]:
    row = " | ".join(f"{name} {(1 + r[year]).prod() - 1:+.1%}" for name, r in strategies)
    print(f"{year}: {row}")

print("\n--- Share of time in each ETF (momentum rotation) ---")
print(hold[START:].value_counts(normalize=True).map("{:.0%}".format).to_string())

print(f"\nLeader as of {pick.index[-1].date()}: {pick.iloc[-1]} (only official on the last trading day of the month)")

# Top: growth of $1; bottom: drawdown (how far below the previous peak)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
for name, r in strategies:
    equity = (1 + r).cumprod()
    ax1.plot(equity, label=name)
    ax2.plot(equity / equity.cummax() - 1, label=name)
ax1.set_title("Growth of $1 (from 2006, log scale)")
ax1.set_yscale("log")
ax1.legend()
ax2.set_title("Drawdown (drop from previous peak)")
ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
fig.tight_layout()
plt.savefig("result_momentum.png", dpi=120)
print("\nChart saved to result_momentum.png")
plt.show()
