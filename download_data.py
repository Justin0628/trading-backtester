# Download daily closing prices for SPY, QQQ, TLT and GLD from 2005 to today -> data/prices.csv
import os
import yfinance as yf

os.makedirs("data", exist_ok=True)

tickers = ["SPY", "QQQ", "TLT", "GLD"]
prices = yf.download(tickers, start="2005-01-01", auto_adjust=True, progress=False)["Close"]
prices = prices.dropna(how="all")

if prices.empty:
    print("Downloaded data is empty: wait a few minutes and try again (network or yfinance problem)")
else:
    prices.to_csv("data/prices.csv")
    print(prices.tail())
    print(f"\nSaved to data/prices.csv: {len(prices)} days, last day {prices.index[-1].date()}")
