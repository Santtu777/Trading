# Trading Bots

Two algorithmic trading bots that connect to Interactive Brokers (IB) and use TensorFlow ML models to make buy/sell decisions.

## Bots

### `Trading_bot.py` — Intraday Bot
- Trades **TKAT** on 1-minute bars
- Computes VWAP, 9-EMA, and 20-EMA as features
- Every minute, feeds the latest bar into the model and compares the prediction to the current close price
- Buys when `close < prediction - 0.05`, sells when `close > prediction`
- Runs continuously in a loop

### `Trading_daily.py` — Daily Bot
- Trades **MSFT** on daily bars
- Fetches 60 days of OHLCV data and scales it with MinMaxScaler
- Feeds the full 60-day sequence into an LSTM model
- Buys if the predicted next-day close is above the current close, sells otherwise
- Runs once and exits — intended to be scheduled (e.g. Task Scheduler or cron)

## Requirements

### Python dependencies

```bash
pip install -r requirements.txt
```

### Interactive Brokers API

The `ibapi` package must be installed manually from the [IB API download page](https://www.interactivebrokers.com/en/trading/ib-api.php):

1. Download the Python API client
2. Navigate to the `IBJts/source/pythonclient` directory
3. Run `python setup.py install`

### Interactive Brokers TWS / IB Gateway

One of the following must be running and accepting connections on `127.0.0.1:7497`:
- [Trader Workstation (TWS)](https://www.interactivebrokers.com/en/trading/tws.php)
- [IB Gateway](https://www.interactivebrokers.com/en/trading/ib-gateway.php)

Enable API access in TWS/Gateway: **Edit → Global Configuration → API → Settings → Enable ActiveX and Socket Clients**

## Setup

1. Clone the repository
2. Install dependencies (see above)
3. Copy `.env.example` to `.env` and fill in your model paths:

```bash
cp .env.example .env
```

```env
MODEL_PATH=/path/to/your/intraday_model
DAILY_MODEL_PATH=/path/to/your/daily_model
```

4. Export the environment variables before running:

```bash
# Linux/macOS
export MODEL_PATH=/path/to/your/model
export DAILY_MODEL_PATH=/path/to/your/daily_model

# Windows (Command Prompt)
set MODEL_PATH=C:\path\to\your\model
set DAILY_MODEL_PATH=C:\path\to\your\daily_model
```

## Usage

**Intraday bot** (runs continuously):
```bash
python Trading_bot.py
```

**Daily bot** (run once, e.g. before market open):
```bash
python Trading_daily.py
```

## Disclaimer

This software is for educational purposes only. Use at your own risk. Automated trading involves significant financial risk.
