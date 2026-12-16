# Run once a day after the US close (05:00 Taiwan time in winter): prints whether to hold SPY or cash
# tomorrow, and appends the result to paper_log.csv.
# The file is not called signal.py on purpose: "signal" is a built-in Python module and the names would clash.
import csv
import os
import yfinance as yf

LOG = "paper_log.csv"

close = yf.download("SPY", period="2y", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
ma200 = close.rolling(200).mean()
day, last, ma = close.index[-1].date(), float(close.iloc[-1]), float(ma200.iloc[-1])
signal = "HOLD_SPY" if last > ma else "CASH"

# Read the previous entry to see whether the position has to change
prev = None
if os.path.exists(LOG):
    with open(LOG, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if rows:
        prev = rows[-1]

print("Date:", day)
print(f"SPY close {last:.2f} | 200-day MA {ma:.2f} | gap {(last / ma - 1):+.1%}")
print("Signal:", "hold SPY" if signal == "HOLD_SPY" else "cash")

if prev and prev["date"] == str(day):
    print("\nAlready logged today, not writing again.")
else:
    if prev is None:
        action = "FIRST_ENTRY" if signal == "HOLD_SPY" else "NO_CHANGE"  # account starts in cash
    else:
        action = "SWITCH" if prev["signal"] != signal else "NO_CHANGE"
    if action == "NO_CHANGE":
        print("Action: no change -> no order today")
    else:
        todo = "BUY SPY" if signal == "HOLD_SPY" else "SELL all SPY"
        print(f"Action: {action} -> {todo} in the TWS paper account (market order, fills at the next open)")
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "signal", "SPY_close", "MA200", "action", "note"])
        w.writerow([day, signal, f"{last:.2f}", f"{ma:.2f}", action, ""])
    print(f"Logged to {LOG} (add fill price / notes in the note column)")
