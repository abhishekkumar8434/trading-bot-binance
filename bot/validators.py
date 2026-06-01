"""
Input validation for order parameters.
All validation raises ValueError with a human-readable message.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}

# Minimum notional / quantity guard (conservative defaults; real limits vary per symbol)
MIN_QUANTITY = Decimal("0.001")
MIN_PRICE = Decimal("0.01")


def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise a futures symbol.

    Rules:
    - Non-empty string
    - Uppercase only
    - Must end with USDT (USDT-M futures)
    """
    if not symbol or not symbol.strip():
        raise ValueError("Symbol cannot be empty.")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Use alphanumeric only (e.g. BTCUSDT).")
    if not symbol.endswith("USDT"):
        raise ValueError(f"Symbol '{symbol}' must end with USDT for USDT-M futures (e.g. BTCUSDT, ETHUSDT).")
    return symbol


def validate_side(side: str) -> str:
    """Validate order side: must be BUY or SELL (case-insensitive)."""
    if not side or not side.strip():
        raise ValueError("Side cannot be empty.")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}.")
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type: MARKET, LIMIT, or STOP_MARKET."""
    if not order_type or not order_type.strip():
        raise ValueError("Order type cannot be empty.")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float | Decimal) -> Decimal:
    """
    Validate order quantity.

    - Must be a positive number
    - Must be >= MIN_QUANTITY
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    if qty < MIN_QUANTITY:
        raise ValueError(f"Quantity {qty} is below the minimum allowed ({MIN_QUANTITY}).")
    return qty


def validate_price(price: str | float | Decimal | None, order_type: str) -> Optional[Decimal]:
    """
    Validate order price.

    - Required for LIMIT and STOP_MARKET orders
    - Must be a positive number if provided
    - Should be None / omitted for MARKET orders
    """
    order_type = order_type.upper()

    if order_type in ("MARKET", "STOP_MARKET"):
        # Price not used for MARKET or STOP_MARKET orders
        return None

    if price is None or str(price).strip() == "":
        raise ValueError(f"Price is required for {order_type} orders.")

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")

    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")
    if p < MIN_PRICE:
        raise ValueError(f"Price {p} is below the minimum allowed ({MIN_PRICE}).")
    return p


def validate_stop_price(stop_price: str | float | Decimal | None, order_type: str) -> Optional[Decimal]:
    """Validate stop price (required for STOP_MARKET orders)."""
    if order_type.upper() != "STOP_MARKET":
        return None

    if stop_price is None or str(stop_price).strip() == "":
        raise ValueError("Stop price is required for STOP_MARKET orders.")

    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")

    if sp <= 0:
        raise ValueError(f"Stop price must be positive, got {sp}.")
    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """
    Run all validations and return a cleaned parameter dict.
    Raises ValueError on the first failure encountered.
    """
    cleaned_symbol = validate_symbol(symbol)
    cleaned_side = validate_side(side)
    cleaned_type = validate_order_type(order_type)
    cleaned_qty = validate_quantity(quantity)
    cleaned_price = validate_price(price, cleaned_type)
    cleaned_stop = validate_stop_price(stop_price, cleaned_type)

    result = {
        "symbol": cleaned_symbol,
        "side": cleaned_side,
        "order_type": cleaned_type,
        "quantity": cleaned_qty,
    }
    if cleaned_price is not None:
        result["price"] = cleaned_price
    if cleaned_stop is not None:
        result["stop_price"] = cleaned_stop

    return result
