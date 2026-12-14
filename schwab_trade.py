# 用 Schwab API 照 200 日均線訊號下單（真錢帳戶！）
# 預設 DRY_RUN = True：只印出「會下什麼單」，不會真的送出。
# 要下真單：Justin 明確說「可以下真單」之後才改成 False，而且送出前還要親手打 YES。
#
# 第一次使用：
#   1. 在 developer.schwab.com 建 App，狀態要是 "Ready for use"
#   2. 把 .env.example 複製成 .env，填入 App Key / Secret（.env 不會上傳 GitHub）
#   3. python schwab_trade.py → 會打開瀏覽器登入 Schwab，登入資料存在 schwab_token.json（也不會上傳）
import csv
import math
import os
from datetime import date

import yfinance as yf
from dotenv import load_dotenv

# ===== 安全設定 =====
DRY_RUN = True               # True = 只印出，不送出
SYMBOL = "SPY"               # 只准交易這一檔
MAX_ORDER_USD = 1000         # 單筆買進金額上限（美元）——要跟爸媽一起決定這個數字
MAX_ORDERS_PER_DAY = 1       # 每天最多送出幾筆
LOG = "live_log.csv"         # 真實帳戶紀錄（不上傳 GitHub）
TOKEN_PATH = "schwab_token.json"


def get_signal():
    """跟 daily_signal.py 一樣：最新收盤價 > 200 日均線 → 持有，否則現金。"""
    close = yf.download(SYMBOL, period="2y", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    ma = close.rolling(200).mean()
    return close.index[-1].date(), float(close.iloc[-1]), float(ma.iloc[-1])


def orders_today():
    if not os.path.exists(LOG):
        return 0
    with open(LOG, newline="", encoding="utf-8") as f:
        return sum(1 for r in csv.DictReader(f) if r["run_date"] == str(date.today()) and r["status"] == "SENT")


def write_log(row):
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def connect():
    load_dotenv()
    key, secret = os.getenv("SCHWAB_APP_KEY"), os.getenv("SCHWAB_APP_SECRET")
    if not key or not secret:
        return None
    from schwab.auth import easy_client
    callback = os.getenv("SCHWAB_CALLBACK_URL", "https://127.0.0.1:8182")
    return easy_client(key, secret, callback, TOKEN_PATH)


def account_state(client):
    """回傳 (account_hash, 帳號末 3 碼, 持有股數, 可用現金)。"""
    accounts = client.get_account_numbers().json()
    wanted = os.getenv("SCHWAB_ACCOUNT_LAST3")  # 有好幾個帳戶時，用末 3 碼指定
    if wanted:
        accounts = [a for a in accounts if a["accountNumber"].endswith(wanted)]
    if len(accounts) != 1:
        raise SystemExit(f"找到 {len(accounts)} 個帳戶，請在 .env 設定 SCHWAB_ACCOUNT_LAST3 指定一個")
    acct = accounts[0]
    data = client.get_account(acct["hashValue"], fields=client.Account.Fields.POSITIONS).json()["securitiesAccount"]
    shares = sum(p.get("longQuantity", 0) for p in data.get("positions", [])
                 if p.get("instrument", {}).get("symbol") == SYMBOL)
    bal = data.get("currentBalances", {})
    cash = bal.get("cashAvailableForTrading", bal.get("availableFunds", bal.get("cashBalance", 0)))
    return acct["hashValue"], acct["accountNumber"][-3:], int(shares), float(cash)


def main():
    day, last, ma = get_signal()
    signal = "HOLD_SPY" if last > ma else "CASH"
    print(f"{day} {SYMBOL} 收盤 {last:.2f} | 200 日均線 {ma:.2f} | 訊號: {'持有' if signal == 'HOLD_SPY' else '現金'}")
    print(f"模式: {'DRY RUN（只印出，不送出）' if DRY_RUN else '⚠️ 真單'}")

    client = connect()
    if client is None:
        print("還沒設定 .env 的 SCHWAB_APP_KEY / SCHWAB_APP_SECRET，只顯示訊號。")
        return

    account_hash, last3, shares, cash = account_state(client)
    price = float(client.get_quote(SYMBOL).json()[SYMBOL]["quote"]["lastPrice"])
    print(f"帳戶 ...{last3} | 持有 {SYMBOL} {shares} 股 | 可用現金 ${cash:,.2f} | 報價 {price:.2f}")

    # ===== 決定動作 =====
    if signal == "HOLD_SPY" and shares == 0:
        side = "BUY"
        qty = math.floor(min(cash, MAX_ORDER_USD) / price)  # 只用現金、不超過上限
    elif signal == "CASH" and shares > 0:
        side, qty = "SELL", shares  # 只賣自己有的，不會放空
    else:
        print("動作: 不動（帳戶狀態已經符合訊號）")
        return

    # ===== 安全檢查：任何一條不過就停 =====
    problems = []
    if qty <= 0:
        problems.append(f"可買股數是 0（現金 ${cash:,.2f}、上限 ${MAX_ORDER_USD}、股價 {price:.2f}）")
    if side == "BUY" and qty * price > MAX_ORDER_USD:
        problems.append("超過單筆金額上限")
    if side == "BUY" and qty * price > cash:
        problems.append("現金不夠（不准融資）")
    if side == "SELL" and qty > shares:
        problems.append("賣出數量超過持有（不准放空）")
    if orders_today() >= MAX_ORDERS_PER_DAY:
        problems.append(f"今天已經送出 {MAX_ORDERS_PER_DAY} 筆")
    if problems:
        print("❌ 安全檢查沒過，不下單：", "；".join(problems))
        return

    print(f"計畫: {side} {qty} 股 {SYMBOL}（市價單，約 ${qty * price:,.2f}）")

    row = {"run_date": str(date.today()), "signal_date": str(day), "signal": signal, "side": side,
           "qty": qty, "price": f"{price:.2f}", "dry_run": DRY_RUN, "status": "DRY_RUN"}
    if DRY_RUN:
        print("DRY RUN：沒有送出。")
        write_log(row)
        return

    if input("真的要送出這張真錢的單嗎？輸入 YES 確認：").strip() != "YES":
        print("取消，沒有送出。")
        return
    from schwab.orders.equities import equity_buy_market, equity_sell_market
    order = equity_buy_market(SYMBOL, qty) if side == "BUY" else equity_sell_market(SYMBOL, qty)
    resp = client.place_order(account_hash, order)
    row["status"] = "SENT" if resp.status_code in (200, 201) else f"ERROR {resp.status_code}"
    write_log(row)
    print("結果:", row["status"], "→ 到 Schwab App 確認有沒有成交")


if __name__ == "__main__":
    main()
