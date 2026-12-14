# Step 3：下載 SPY、QQQ、TLT、GLD 從 2005 年到今天的每日收盤價
import os
import yfinance as yf

os.makedirs("data", exist_ok=True)

tickers = ["SPY", "QQQ", "TLT", "GLD"]
prices = yf.download(tickers, start="2005-01-01", auto_adjust=True, progress=False)["Close"]
prices = prices.dropna(how="all")

if prices.empty:
    print("下載到的資料是空的：等幾分鐘再試一次（網路或 yfinance 暫時出問題）")
else:
    prices.to_csv("data/prices.csv")
    print(prices.tail())
    print(f"\n已存到 data/prices.csv，共 {len(prices)} 天，最後一天 {prices.index[-1].date()}")
