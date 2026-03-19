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
from ibapi.order import *
from datetime import datetime
import threading
import time
import math

today = str(date.today())

today = today.replace("-", "")
#print(today)
model = tf.keras.models.load_model(os.environ["MODEL_PATH"])

class TestApp(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        self.data = []

    def error(self, reqId, errorCode, errorString):
        #print("Error: ", reqId, " ", errorCode, " ", errorString)
        pass

    def historicalData(self, reqId, bar):
        self.min = []
        self.data.append([bar.open, bar.high, bar.low, bar.close, bar.volume])
        self.min.append([bar.open, bar.high, bar.low, bar.close, bar.volume])

    def nextValidId(self, orderId: int):
        super().nextValidId(orderId)
        self.nextorderId = orderId
        #print('The next valid order id is: ', self.nextorderId)

    def orderStatus(self, orderId, status, filled, remaining, avgFullPrice, permId, parentId, lastFillPrice, clientId,
                    whyHeld, mktCapPrice):
        print('orderStatus - orderid:', orderId, 'status:', status, 'filled', filled, 'remaining', remaining,
              'lastFillPrice', lastFillPrice)

    def openOrder(self, orderId, contract, order, orderState):
        print('openOrder id:', orderId, contract.symbol, contract.secType, '@', contract.exchange, ':', order.action,
              order.orderType, order.totalQuantity, orderState.status)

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

while True:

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
    contract.symbol = "TKAT"
    contract.secType = "STK"
    contract.currency = "USD"
    contract.exchange = "SMART"

    if first_time == True:
        first_time = False
        app.reqHistoricalData(2, contract,"", "1 D", "1 min", "TRADES", 0, 1, False, [])
        time.sleep(1)

        df = pd.DataFrame(app.data, columns=["Open", "High", "Low", 'Close', "Volume"])
        df["PV"] = (df["High"] + df["Low"] + df["Close"]) / 3
        df["Volume"] = df['Volume'].astype(float)
        df["Temp"] = df["Volume"] * df["PV"]
        df['Cumulative Volume'] = df['Volume'].cumsum()
        df['Cumulative Price'] = df['Temp'].cumsum()
        df["VWAP"] = df["Cumulative Price"] / df['Cumulative Volume']
        #df = df.drop(['Cumulative Volume', 'Cumulative Price', "PV", "Temp"], axis=1)
        df.loc[0, "9EMA"] = df["Close"][1]
        df.loc[0, "20EMA"] = df["Close"][1]
        smoothing9 = 2 / (9 + 1)
        smoothing20 = 2 / (20 + 1)
        for x in range(1, len(df)):
            df.loc[x, "9EMA"] = (df["Close"][x] - df["9EMA"][x - 1]) * smoothing9 + df["9EMA"][x - 1]
            df.loc[x, "20EMA"] = (df["Close"][x] - df["20EMA"][x - 1]) * smoothing20 + df["20EMA"][x - 1]
        app.disconnect()
    else:
        while True:
            now = str(datetime.now())
            min = now.split(":")[2]
            if round(float(min)) == 00:
                app.reqHistoricalData(1, contract, "", "30 S", "1 min", "TRADES", 0, 1, False, [])
                time.sleep(1)
                df1 = pd.DataFrame(app.min, columns=["Open", "High", "Low", 'Close', "Volume"])
                df = df.append(df1, ignore_index = True)
                df["PV"].values[-1] = (df["High"].values[-1] + df["Low"].values[-1] + df["Close"].values[-1]) / 3
                df["Volume"] = df['Volume'].astype(float)
                df["Temp"].values[-1] = df["Volume"].values[-1] * df["PV"].values[-1]
                df['Cumulative Volume'].values[-1] = df['Cumulative Volume'].values[-2]+df["Volume"].values[-1]
                df['Cumulative Price'].values[-1] = df['Cumulative Price'].values[-2]+df["Temp"].values[-1]
                df["VWAP"].values[-1] = df["Cumulative Price"].values[-1] / df['Cumulative Volume'].values[-1]
                df["9EMA"].values[-1] = (df["Close"].values[-1] - df["9EMA"].values[-2]) * smoothing9 + df["9EMA"].values[-2]
                df["20EMA"].values[-1] = (df["Close"].values[-1] - df["20EMA"].values[-2]) * smoothing20 + df["20EMA"].values[-2]
                df2 = df[["Open", "High", "Low", "Close", "Volume", "VWAP", "9EMA", "20EMA"]]
                predict = np.array(df2.tail(n=1))
                prediction = model.predict(predict)
                print("Close Price",df['Close'].values[-1], "Prediction", prediction[0][0])
                if df['Close'].values[-1] < (prediction[0][0]-0.05):
                    app.start()
                    #app.stop()
                    time.sleep(1)
                    while True:
                        now = str(datetime.now())
                        min = now.split(":")[2]
                        if round(float(min)) == 00:
                            app.reqHistoricalData(1, contract, "", "30 S", "1 min", "TRADES", 0, 1, False, [])
                            time.sleep(1)
                            df3 = pd.DataFrame(app.min, columns=["Open", "High", "Low", 'Close', "Volume"])
                            df = df.append(df3, ignore_index=True)

                            df["PV"].values[-1] = (df["High"].values[-1] + df["Low"].values[-1] + df["Close"].values[
                                -1]) / 3
                            df["Volume"] = df['Volume'].astype(float)
                            df["Temp"].values[-1] = df["Volume"].values[-1] * df["PV"].values[-1]
                            df['Cumulative Volume'].values[-1] = df['Cumulative Volume'].values[-2] + df["Volume"].values[
                                -1]
                            df['Cumulative Price'].values[-1] = df['Cumulative Price'].values[-2] + df["Temp"].values[-1]
                            df["VWAP"].values[-1] = df["Cumulative Price"].values[-1] / df['Cumulative Volume'].values[-1]
                            df["9EMA"].values[-1] = (df["Close"].values[-1] - df["9EMA"].values[-2]) * smoothing9 + \
                                                    df["9EMA"].values[-2]
                            df["20EMA"].values[-1] = (df["Close"].values[-1] - df["20EMA"].values[-2]) * smoothing20 + \
                                                     df["20EMA"].values[-2]
                            df2 = df[["Open", "High", "Low", "Close", "Volume", "VWAP", "9EMA", "20EMA"]]
                            predict = np.array(df2.tail(n=1))
                            prediction = model.predict(predict)
                            print("Close Price", df['Close'].values[-1], "Prediction", prediction[0][0])
                            if df['Close'].values[-1] > prediction[0][0]:
                                app.end()
                                time.sleep(1)
                                break