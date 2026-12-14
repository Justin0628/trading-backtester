# Step 6：每天美股收盤後（太平洋時間 13:00 後）跑一次，印出明天該持有還是空手，並記進 paper_log.csv
# 檔名故意不叫 signal.py：signal 是 Python 內建模組的名字，會衝突
import csv
import os
import yfinance as yf

LOG = "paper_log.csv"

close = yf.download("SPY", period="2y", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
ma200 = close.rolling(200).mean()
day, last, ma = close.index[-1].date(), float(close.iloc[-1]), float(ma200.iloc[-1])
signal = "HOLD_SPY" if last > ma else "CASH"

# 讀上一筆紀錄，看要不要換倉
prev = None
if os.path.exists(LOG):
    with open(LOG, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if rows:
        prev = rows[-1]

print("日期:", day)
print(f"SPY 收盤 {last:.2f} | 200 日均線 {ma:.2f} | 差距 {(last / ma - 1):+.1%}")
print("訊號:", "持有 SPY" if signal == "HOLD_SPY" else "空手（現金）")

if prev and prev["date"] == str(day):
    print("\n今天已經記過了，不重複寫入。")
else:
    if prev is None:
        action = "首次進場" if signal == "HOLD_SPY" else "不動"  # 一開始就是現金，空手不用下單
    else:
        action = "換倉" if prev["signal"] != signal else "不動"
    if action == "不動":
        print("動作: 不動 → 今天不用下單")
    else:
        todo = "買進 SPY" if signal == "HOLD_SPY" else "賣出全部 SPY"
        print(f"動作: {action} → 在 TWS 模擬帳戶{todo}（市價單，下一個交易日開盤成交）")
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "signal", "SPY_close", "MA200", "action", "note"])
        w.writerow([day, signal, f"{last:.2f}", f"{ma:.2f}", action, ""])
    print(f"已記進 {LOG}（note 欄可以自己補：下單價格、成交了沒）")
