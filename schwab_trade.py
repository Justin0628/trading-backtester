# Trade the 200-day MA signal in a Schwab account through the Schwab Trader API (REAL MONEY!)
# Defaults to DRY_RUN = True: prints the order it would place and sends nothing.
# DRY_RUN is only switched to False after the account owner explicitly approves real orders,
# and even then every order needs YES typed by hand before it is sent.
#
# First-time setup:
#   1. Create an app on developer.schwab.com; its status must be "Ready for use"
#   2. Copy .env.example to .env and fill in the App Key / Secret (.env is never uploaded to GitHub)
#   3. python schwab_trade.py -> opens a browser to log in to Schwab; the login token is saved in
#      schwab_token.json (also never uploaded)
import csv
import math
import os
from datetime import date

import yfinance as yf
from dotenv import load_dotenv

# ===== Safety settings =====
DRY_RUN = True               # True = print only, never send
SYMBOL = "SPY"               # the only symbol this script may trade
MAX_ORDER_USD = 1000         # max dollars per buy order (to be decided with parents)
MAX_ORDERS_PER_DAY = 1       # max orders sent per day
LOG = "live_log.csv"         # real-account log (not uploaded to GitHub)
TOKEN_PATH = "schwab_token.json"


def get_signal():
    """Same as daily_signal.py: latest close > 200-day MA -> hold SPY, otherwise cash."""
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
    """Return (account_hash, last 3 digits of the account number, shares held, cash available)."""
    accounts = client.get_account_numbers().json()
    wanted = os.getenv("SCHWAB_ACCOUNT_LAST3")  # pick one account by its last 3 digits if there are several
    if wanted:
        accounts = [a for a in accounts if a["accountNumber"].endswith(wanted)]
    if len(accounts) != 1:
        raise SystemExit(f"Found {len(accounts)} accounts; set SCHWAB_ACCOUNT_LAST3 in .env to choose one")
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
    print(f"{day} {SYMBOL} close {last:.2f} | 200-day MA {ma:.2f} | signal: {'hold SPY' if signal == 'HOLD_SPY' else 'cash'}")
    print(f"Mode: {'DRY RUN (print only, nothing sent)' if DRY_RUN else 'LIVE ORDERS'}")

    client = connect()
    if client is None:
        print("SCHWAB_APP_KEY / SCHWAB_APP_SECRET not set in .env yet; showing the signal only.")
        return

    account_hash, last3, shares, cash = account_state(client)
    price = float(client.get_quote(SYMBOL).json()[SYMBOL]["quote"]["lastPrice"])
    print(f"Account ...{last3} | {SYMBOL} shares {shares} | cash available ${cash:,.2f} | quote {price:.2f}")

    # ===== Decide what to do =====
    if signal == "HOLD_SPY" and shares == 0:
        side = "BUY"
        qty = math.floor(min(cash, MAX_ORDER_USD) / price)  # cash only, never above the cap
    elif signal == "CASH" and shares > 0:
        side, qty = "SELL", shares  # only sell what we own, never short
    else:
        print("Action: no change (account already matches the signal)")
        return

    # ===== Safety checks: stop if any one fails =====
    problems = []
    if qty <= 0:
        problems.append(f"0 shares affordable (cash ${cash:,.2f}, cap ${MAX_ORDER_USD}, price {price:.2f})")
    if side == "BUY" and qty * price > MAX_ORDER_USD:
        problems.append("over the per-order dollar cap")
    if side == "BUY" and qty * price > cash:
        problems.append("not enough cash (no margin allowed)")
    if side == "SELL" and qty > shares:
        problems.append("selling more than we own (no shorting allowed)")
    if orders_today() >= MAX_ORDERS_PER_DAY:
        problems.append(f"already sent {MAX_ORDERS_PER_DAY} order(s) today")
    if problems:
        print("BLOCKED by safety checks, no order:", "; ".join(problems))
        return

    print(f"Plan: {side} {qty} {SYMBOL} (market order, about ${qty * price:,.2f})")

    row = {"run_date": str(date.today()), "signal_date": str(day), "signal": signal, "side": side,
           "qty": qty, "price": f"{price:.2f}", "dry_run": DRY_RUN, "status": "DRY_RUN"}
    if DRY_RUN:
        print("DRY RUN: nothing sent.")
        write_log(row)
        return

    if input("Send this REAL-MONEY order? Type YES to confirm: ").strip() != "YES":
        print("Cancelled, nothing sent.")
        return
    from schwab.orders.equities import equity_buy_market, equity_sell_market
    order = equity_buy_market(SYMBOL, qty) if side == "BUY" else equity_sell_market(SYMBOL, qty)
    resp = client.place_order(account_hash, order)
    row["status"] = "SENT" if resp.status_code in (200, 201) else f"ERROR {resp.status_code}"
    write_log(row)
    print("Result:", row["status"], "-> check the Schwab app to see whether it filled")


if __name__ == "__main__":
    main()
