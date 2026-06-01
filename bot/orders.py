"""
Order placement and formatting logic.

This module is the bridge between the CLI layer and the API client.
It handles:
- Calling validators
- Building clean order summaries for display
- Mapping domain objects to client calls
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from bot.validators import validate_all
from bot.logging_config import get_logger

logger = get_logger("orders")


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def _fmt(value: Optional[str | float | Decimal], default: str = "N/A") -> str:
    """Return a clean string representation, or default if falsy."""
    if value is None or value == "" or value == "0" or value == "0.00000000":
        return default
    return str(value)


def format_order_summary(params: dict) -> str:
    """Return a human-readable order request summary string."""
    lines = [
        "─" * 50,
        "  ORDER REQUEST SUMMARY",
        "─" * 50,
        f"  Symbol     : {params['symbol']}",
        f"  Side       : {params['side']}",
        f"  Type       : {params['order_type']}",
        f"  Quantity   : {params['quantity']}",
    ]
    if "price" in params:
        lines.append(f"  Price      : {params['price']}")
    if "stop_price" in params:
        lines.append(f"  Stop Price : {params['stop_price']}")
    lines.append("─" * 50)
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Return a human-readable order response summary string."""
    lines = [
        "─" * 50,
        "  ORDER RESPONSE",
        "─" * 50,
        f"  Order ID   : {_fmt(str(response.get('orderId')))}",
        f"  Client OID : {_fmt(response.get('clientOrderId'))}",
        f"  Symbol     : {_fmt(response.get('symbol'))}",
        f"  Side       : {_fmt(response.get('side'))}",
        f"  Type       : {_fmt(response.get('type'))}",
        f"  Status     : {_fmt(response.get('status'))}",
        f"  Qty        : {_fmt(response.get('origQty'))}",
        f"  Executed   : {_fmt(response.get('executedQty'))}",
        f"  Avg Price  : {_fmt(response.get('avgPrice'))}",
        f"  Price      : {_fmt(response.get('price'))}",
        f"  Time       : {_fmt(str(response.get('updateTime')))}",
        "─" * 50,
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Core order placement
# ---------------------------------------------------------------------------

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
    time_in_force: str = "GTC",
    reduce_only: bool = False,
) -> tuple[bool, dict | str]:
    """
    Validate inputs and place an order via the Binance client.

    Returns:
        (success: bool, result: dict | str)
        On success: (True, order_response_dict)
        On failure: (False, error_message_str)
    """
    # --- Validation ---
    try:
        clean = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        logger.warning("Validation failed: %s", exc)
        return False, f"Validation error: {exc}"

    # --- Log the request summary ---
    summary = format_order_summary(clean)
    logger.info("Placing order:\n%s", summary)

    # --- API call ---
    try:
        response = client.new_order(
            symbol=clean["symbol"],
            side=clean["side"],
            order_type=clean["order_type"],
            quantity=clean["quantity"],
            price=clean.get("price"),
            stop_price=clean.get("stop_price"),
            time_in_force=time_in_force,
            reduce_only=reduce_only,
        )
    except BinanceAPIError as exc:
        logger.error("API error placing order: %s", exc)
        return False, f"API error ({exc.code}): {exc.message}"
    except BinanceNetworkError as exc:
        logger.error("Network error placing order: %s", exc)
        return False, f"Network error: {exc}"
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error placing order")
        return False, f"Unexpected error: {exc}"

    logger.info("Order response:\n%s", format_order_response(response))
    return True, response
