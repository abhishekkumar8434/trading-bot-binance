# Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI application for placing orders on the Binance USDT-M Futures Testnet.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC signing, retry, error handling)
│   ├── orders.py          # Order placement logic + display formatting
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created at runtime (sample included)
├── generate_sample_logs.py
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.9+
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account with API credentials

### 2. Clone & install

```bash
git clone <your-repo-url>
cd trading_bot
pip install -r requirements.txt
```

### 3. Configure API credentials

Set environment variables (never hard-code keys):

```bash
# Linux / macOS
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"

# Windows (PowerShell)
$env:BINANCE_API_KEY="your_testnet_api_key"
$env:BINANCE_API_SECRET="your_testnet_api_secret"
```

> **Testnet base URL** used by this bot: `https://testnet.binancefuture.com`

---

## How to Run

### Place a MARKET BUY order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01
```

**Output:**
```
──────────────────────────────────────────────────
  ORDER RESPONSE
──────────────────────────────────────────────────
  Order ID   : 4028257892
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Status     : FILLED
  Qty        : 0.01
  Executed   : 0.01
  Avg Price  : 67420.50
──────────────────────────────────────────────────

✅  Order placed successfully! orderId=4028257892  status=FILLED
```

### Place a LIMIT SELL order

```bash
python cli.py place --symbol ETHUSDT --side SELL --type LIMIT --qty 0.1 --price 3500
```

### Place a STOP_MARKET SELL order (bonus order type)

```bash
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 58000
```

### View account balance

```bash
python cli.py account
```

### List open orders

```bash
python cli.py orders
python cli.py orders --symbol BTCUSDT   # filter by symbol
```

### Cancel an order

```bash
python cli.py cancel --symbol BTCUSDT --order-id 4028257892
```

### View open positions

```bash
python cli.py positions
python cli.py positions --symbol ETHUSDT
```

### Adjust log verbosity

```bash
python cli.py --log-level DEBUG place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01
```

---

## CLI Reference

```
usage: trading_bot [-h] [--log-level {DEBUG,INFO,WARNING,ERROR}]
                   {place,account,orders,cancel,positions} ...

Subcommands:
  place       Place a new order
  account     Show account balance summary
  orders      List open orders
  cancel      Cancel an open order
  positions   Show open positions

place arguments:
  --symbol    SYMBOL        Trading pair, e.g. BTCUSDT (required)
  --side      BUY|SELL      Order side (required)
  --type      MARKET|LIMIT|STOP_MARKET  Order type (required)
  --qty       QTY           Order quantity (required)
  --price     PRICE         Limit price (required for LIMIT orders)
  --stop-price PRICE        Stop trigger price (required for STOP_MARKET)
  --tif       GTC|IOC|FOK   Time-in-force for LIMIT (default: GTC)
  --reduce-only             Mark as reduce-only order
```

---

## Logging

All activity is written to `logs/trading_bot.log` with rotating backup (max 5 MB × 3 files).

Log entries include:
- Timestamped, levelled lines in format: `TIMESTAMP | LEVEL | MODULE | MESSAGE`
- Every API **request** (params logged at DEBUG level, signatures excluded)
- Every API **response** (HTTP status + body snippet at DEBUG; summary at INFO)
- Validation **warnings** (bad input, missing fields)
- **Errors** with full context for API errors and network failures

Sample log excerpt:
```
2024-06-10T14:22:01 | INFO     | trading_bot.client   | Placing BUY MARKET order | symbol=BTCUSDT qty=0.01 price=None stopPrice=None
2024-06-10T14:22:01 | DEBUG    | trading_bot.client   | REQUEST  POST /fapi/v1/order | params={...}
2024-06-10T14:22:01 | DEBUG    | trading_bot.client   | RESPONSE POST /fapi/v1/order | http_status=200 ...
2024-06-10T14:22:01 | INFO     | trading_bot.client   | Order placed | orderId=4028257892 status=FILLED executedQty=0.01 avgPrice=67420.50
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing price for LIMIT order | Validation error printed; nothing sent to API |
| Negative / zero quantity | Validation error before API call |
| Invalid symbol (non-USDT) | Validation error with helpful message |
| Binance API error (e.g. -2019 insufficient margin) | Error code + message printed and logged |
| Network timeout / connection refused | `BinanceNetworkError` caught, message printed |
| Missing API credentials | Startup error with setup instructions |

---

## Assumptions

1. **USDT-M Futures only** — all symbols must end in `USDT`.
2. **One-way position mode** assumed (default on testnet). Hedge mode requires an additional `positionSide` parameter not included here.
3. Quantity precision is passed as entered; Binance will reject orders that don't meet the symbol's `LOT_SIZE` filter. Use `python cli.py --log-level DEBUG place ...` to see the exact error from Binance.
4. `STOP_MARKET` is the bonus third order type implemented.
5. Credentials are read from environment variables — no `.env` file or config file is used intentionally for security.

---

## Dependencies

```
requests>=2.31.0
urllib3>=2.0.0
```

No Binance SDK dependency — the bot talks to the REST API directly using `requests`, which makes the signing logic transparent and auditable.
