# Read-only check of the IBKR paper account through TWS (TWS must be open and logged in, API port 7497)
from ib_async import IB, Stock

ib = IB()
ib.connect("127.0.0.1", 7497, clientId=1)  # 127.0.0.1 = this computer, 7497 = TWS paper port
print("Connected:", ib.isConnected())

for item in ib.accountSummary():
    if item.tag in ("NetLiquidation", "TotalCashValue"):
        print(item.tag, item.value, item.currency)

print("Positions:", ib.positions())

ib.reqMarketDataType(3)  # 3 = delayed quotes (free); real-time quotes need a paid subscription
spy = Stock("SPY", "SMART", "USD")
ib.qualifyContracts(spy)
ticker = ib.reqTickers(spy)[0]
print("SPY bid", ticker.bid, "ask", ticker.ask, "last", ticker.last, "prev close", ticker.close)

ib.disconnect()
