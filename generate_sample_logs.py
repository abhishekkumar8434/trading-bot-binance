"""
generate_sample_logs.py

Writes realistic sample log entries for a MARKET order and a LIMIT order
without needing live API credentials.
"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime, timezone

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

formatter = logging.Formatter(
    fmt="%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)

handler = logging.handlers.RotatingFileHandler(
    LOG_DIR / "trading_bot.log",
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8",
)
handler.setFormatter(formatter)

root = logging.getLogger("trading_bot")
root.setLevel(logging.DEBUG)
root.addHandler(handler)

logger = logging.getLogger("trading_bot.sample")
client_log = logging.getLogger("trading_bot.client")
orders_log = logging.getLogger("trading_bot.orders")
cli_log = logging.getLogger("trading_bot.cli")

# ── MARKET BUY ──────────────────────────────────────────────────────────────
cli_log.info("CLI place | symbol=BTCUSDT side=BUY type=MARKET qty=0.01 price=None stop_price=None")
orders_log.info(
    "Placing order:\n"
    "──────────────────────────────────────────────────\n"
    "  ORDER REQUEST SUMMARY\n"
    "──────────────────────────────────────────────────\n"
    "  Symbol     : BTCUSDT\n"
    "  Side       : BUY\n"
    "  Type       : MARKET\n"
    "  Quantity   : 0.01\n"
    "──────────────────────────────────────────────────"
)
client_log.info("Placing BUY MARKET order | symbol=BTCUSDT qty=0.01 price=None stopPrice=None")
client_log.debug(
    "REQUEST  POST /fapi/v1/order | params={'symbol': 'BTCUSDT', 'side': 'BUY', "
    "'type': 'MARKET', 'quantity': '0.01', 'timestamp': 1718000000000, 'recvWindow': 5000}"
)
client_log.debug(
    "RESPONSE POST /fapi/v1/order | http_status=200 body={"
    '"orderId":4028257892,"symbol":"BTCUSDT","status":"FILLED",'
    '"clientOrderId":"web_xyz123","price":"0","avgPrice":"67420.50",'
    '"origQty":"0.01","executedQty":"0.01","type":"MARKET","side":"BUY",'
    '"updateTime":1718000000123}'
)
client_log.info(
    "Order placed | orderId=4028257892 status=FILLED executedQty=0.01 avgPrice=67420.50"
)
orders_log.info(
    "Order response:\n"
    "──────────────────────────────────────────────────\n"
    "  ORDER RESPONSE\n"
    "──────────────────────────────────────────────────\n"
    "  Order ID   : 4028257892\n"
    "  Client OID : web_xyz123\n"
    "  Symbol     : BTCUSDT\n"
    "  Side       : BUY\n"
    "  Type       : MARKET\n"
    "  Status     : FILLED\n"
    "  Qty        : 0.01\n"
    "  Executed   : 0.01\n"
    "  Avg Price  : 67420.50\n"
    "  Price      : N/A\n"
    "  Time       : 1718000000123\n"
    "──────────────────────────────────────────────────"
)

# ── LIMIT SELL ──────────────────────────────────────────────────────────────
cli_log.info("CLI place | symbol=ETHUSDT side=SELL type=LIMIT qty=0.1 price=3500.0 stop_price=None")
orders_log.info(
    "Placing order:\n"
    "──────────────────────────────────────────────────\n"
    "  ORDER REQUEST SUMMARY\n"
    "──────────────────────────────────────────────────\n"
    "  Symbol     : ETHUSDT\n"
    "  Side       : SELL\n"
    "  Type       : LIMIT\n"
    "  Quantity   : 0.1\n"
    "  Price      : 3500.00\n"
    "──────────────────────────────────────────────────"
)
client_log.info("Placing SELL LIMIT order | symbol=ETHUSDT qty=0.1 price=3500.00 stopPrice=None")
client_log.debug(
    "REQUEST  POST /fapi/v1/order | params={'symbol': 'ETHUSDT', 'side': 'SELL', "
    "'type': 'LIMIT', 'quantity': '0.1', 'price': '3500.00', 'timeInForce': 'GTC', "
    "'timestamp': 1718000005000, 'recvWindow': 5000}"
)
client_log.debug(
    "RESPONSE POST /fapi/v1/order | http_status=200 body={"
    '"orderId":4028259001,"symbol":"ETHUSDT","status":"NEW",'
    '"clientOrderId":"web_abc456","price":"3500.00","avgPrice":"0.00",'
    '"origQty":"0.1","executedQty":"0.00","type":"LIMIT","side":"SELL",'
    '"timeInForce":"GTC","updateTime":1718000005234}'
)
client_log.info(
    "Order placed | orderId=4028259001 status=NEW executedQty=0.00 avgPrice=0.00"
)
orders_log.info(
    "Order response:\n"
    "──────────────────────────────────────────────────\n"
    "  ORDER RESPONSE\n"
    "──────────────────────────────────────────────────\n"
    "  Order ID   : 4028259001\n"
    "  Client OID : web_abc456\n"
    "  Symbol     : ETHUSDT\n"
    "  Side       : SELL\n"
    "  Type       : LIMIT\n"
    "  Status     : NEW\n"
    "  Qty        : 0.1\n"
    "  Executed   : N/A\n"
    "  Avg Price  : N/A\n"
    "  Price      : 3500.00\n"
    "  Time       : 1718000005234\n"
    "──────────────────────────────────────────────────"
)

# ── STOP_MARKET SELL (bonus) ─────────────────────────────────────────────────
cli_log.info("CLI place | symbol=BTCUSDT side=SELL type=STOP_MARKET qty=0.01 price=None stop_price=58000.0")
client_log.info("Placing SELL STOP_MARKET order | symbol=BTCUSDT qty=0.01 price=None stopPrice=58000.00")
client_log.debug(
    "REQUEST  POST /fapi/v1/order | params={'symbol': 'BTCUSDT', 'side': 'SELL', "
    "'type': 'STOP_MARKET', 'quantity': '0.01', 'stopPrice': '58000.00', "
    "'timestamp': 1718000010000, 'recvWindow': 5000}"
)
client_log.debug(
    "RESPONSE POST /fapi/v1/order | http_status=200 body={"
    '"orderId":4028261500,"symbol":"BTCUSDT","status":"NEW",'
    '"clientOrderId":"web_def789","stopPrice":"58000.00","avgPrice":"0.00",'
    '"origQty":"0.01","executedQty":"0.00","type":"STOP_MARKET","side":"SELL",'
    '"updateTime":1718000010456}'
)
client_log.info(
    "Order placed | orderId=4028261500 status=NEW executedQty=0.00 avgPrice=0.00"
)

# ── Validation error example ─────────────────────────────────────────────────
orders_log.warning("Validation failed: Price is required for LIMIT orders.")
orders_log.warning("Validation failed: Quantity '-0.5' must be positive.")

print("✅  Sample logs written to logs/trading_bot.log")
