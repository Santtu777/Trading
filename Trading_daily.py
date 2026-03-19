import os
import numpy as np
import pandas as pd
import tensorflow as tf
from datetime import date
from tensorflow import keras
from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.contract import Contract
from ibapi.ticktype import TickTypeEnum
from sklearn.preprocessing import MinMaxScaler
from ibapi.order import *
from datetime import datetime
import threading
import time
import math


today = str(date.today())

today = today.replace("-", "")
#print(today)
model = tf.keras.models.load_model(os.environ["DAILY_MODEL_PATH"])

class TestApp(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        self.data = []

    def error(self, reqId, errorCode, errorString):
        #print("Error: ", reqId, " ", errorCode, " ", errorString)
        pass

    def historicalData(self, reqId, bar):
        self.min = []
        self.data.append([bar.high, bar.low, bar.close, bar.volume])
        self.min.append([bar.high, bar.low, bar.close, bar.volume])

    def mou(self):
        self.reqAllOpenOrders()


    def nextValidId(self, orderId: int):
        super().nextValidId(orderId)
        self.nextorderId = orderId
        #print('The next valid order id is: ', self.nextorderId)

    def orderStatus(self, orderId, status, filled, remaining, avgFullPrice, permId, parentId, lastFillPrice, clientId,
                    whyHeld, mktCapPrice):
        print('orderStatus - orderid:', orderId, 'status:', status, 'filled', filled, 'remaining', remaining,
              'lastFillPrice', lastFillPrice)

    def openOrder(self, orderId, contract: Contract, order: Order,
                  orderState):
        print("toimii")
        super().openOrder(orderId, contract, order, orderState)
        print("OpenOrder. PermId: ", order.permId, "ClientId:", order.clientId, " OrderId:", orderId,
              "Account:", order.account, "Symbol:", contract.symbol, "SecType:", contract.secType,
              "Exchange:", contract.exchange, "Action:", order.action, "OrderType:", order.orderType,
              "TotalQty:", order.totalQuantity, "CashQty:", order.cashQty,
              "LmtPrice:", order.lmtPrice, "AuxPrice:", order.auxPrice, "Status:", orderState.status)

    def execDetails(self, reqId, contract, execution):
        print('Order Executed: ', reqId, contract.symbol, contract.secType, contract.currency, execution.execId,
              execution.orderId, execution.shares, execution.lastLiquidity)

    def start(self):
        global shares
        shares = math.ceil(1000 / df['Close'].values[-1])
        order = Order()
        order.action = 'BUY'
        order.totalQuantity = math.ceil(1000 / df['Close'].values[-1])
        order.orderType = 'LMT'
        order.lmtPrice = df['Close'].values[-1] + 0.02
        order.outsideRth = True

        self.placeOrder(self.nextorderId, contract, order)

    def stop(self):
        app.nextorderId += 1
        order = Order()
        order.action = "SELL"
        order.orderType = "STP LMT"
        order.totalQuantity = math.ceil(1000 / df['Close'].values[-1])
        order.lmtPrice = df['Low'].values[-1] - 0.03
        order.auxPrice = df['Low'].values[-1] - 0.02
        order.outsideRth = True


        self.placeOrder(self.nextorderId, contract, order)

    def end(self):
        app.nextorderId += 1
        order = Order()
        order.action = 'SELL'
        order.totalQuantity = shares
        order.orderType = 'LMT'
        order.lmtPrice = df['Close'].values[-1] - 0.02
        order.outsideRth = True

        self.placeOrder(self.nextorderId, contract, order)
        print("Sell")



def run_loop():
    app.run()

first_time = True


app = TestApp()
app.connect("127.0.0.1", 7497, 0)

app.nextorderId = None


api_thread = threading.Thread(target=run_loop, daemon=True)
api_thread.start()

while True:
    if isinstance(app.nextorderId, int):
        #print('connected')
        break
    else:
       #print('waiting for connection')
        time.sleep(1)

contract = Contract()
contract.symbol = "MSFT"
contract.secType = "STK"
contract.currency = "USD"
contract.exchange = "SMART"


app.reqHistoricalData(1, contract, "", "60 D", "1 day", "TRADES", 0, 1, False, [])
time.sleep(1)
df = pd.DataFrame(app.data, columns=["High", "Low", 'Close', "Volume"])
#df.drop(["High","Low"], inplace=True, axis=1)
df["Volume"] = df["Volume"].astype("float64")
#df.drop(df.tail(1).index,inplace=True)
dataset = df.values
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(dataset)
X_test = np.array(scaled_data)
X_test = np.reshape(X_test, (1, 60, 4))
dataset_close = np.reshape(dataset[:, 0], (len(dataset[:, 0]), 1))
scaler_predict = MinMaxScaler(feature_range=(0, 1))
scaler_predict.fit_transform(dataset_close)
prediction = model.predict(X_test)
prediction = scaler_predict.inverse_transform(prediction)
print("Close",df["Close"].values[-1],"Prediction",prediction[0][0])
openorders = True
if openorders == False:
    if prediction[0][0] > df["Close"].values[-1]:
        #app.mou()
        app.start()
        time.sleep(2)
    else:
        app.end()
        time.sleep(2)
app.disconnect()