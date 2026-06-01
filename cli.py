#!/usr/bin/env python3
"""
Binance Futures Testnet Trading Bot — CLI Entry Point

Usage examples:
    # Market BUY
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01

    # Limit SELL
    python cli.py place --symbol ETHUSDT --side SELL --type LIMIT --qty 0.1 --price 3500

    # Stop-Market SELL (bonus order type)
    python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 58000

    # Account info
    python cli.py account

    # Open orders
    python cli.py orders --symbol BTCUSDT

    # Cancel order
    python cli.py cancel --symbol BTCUSDT --order-id 123456
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional

from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order, format_order_summary, format_order_response, _fmt

# Initialise logging before anything else
setup_logging("INFO")
logger = get_logger("cli")


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def _print_success(message: str) -> None:
    print(f"\n✅  {message}\n")


def _print_error(message: str) -> None:
    print(f"\n❌  {message}\n", file=sys.stderr)


def _print_section(title: str, body: str) -> None:
    print(f"\n{body}")


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_place(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'place' sub-command."""
    logger.info(
        "CLI place | symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        args.symbol, args.side, args.type, args.qty, args.price, args.stop_price,
    )

    success, result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.qty,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.tif,
        reduce_only=args.reduce_only,
    )

    if success:
        _print_section("ORDER RESPONSE", format_order_response(result))
        _print_success(
            f"Order placed successfully! "
            f"orderId={result.get('orderId')}  "
            f"status={result.get('status')}"
        )
        return 0
    else:
        _print_error(str(result))
        return 1


def cmd_account(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'account' sub-command."""
    try:
        info = client.get_account()
    except (BinanceAPIError, BinanceNetworkError) as exc:
        _print_error(str(exc))
        return 1

    print("\n" + "─" * 50)
    print("  ACCOUNT SUMMARY")
    print("─" * 50)
    print(f"  Total Wallet Balance : {_fmt(info.get('totalWalletBalance'))} USDT")
    print(f"  Available Balance    : {_fmt(info.get('availableBalance'))} USDT")
    print(f"  Unrealised PnL       : {_fmt(info.get('totalUnrealizedProfit'))} USDT")
    print(f"  Margin Balance       : {_fmt(info.get('totalMarginBalance'))} USDT")
    print("─" * 50 + "\n")
    return 0


def cmd_orders(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'orders' sub-command — list open orders."""
    try:
        orders = client.get_open_orders(symbol=args.symbol or None)
    except (BinanceAPIError, BinanceNetworkError) as exc:
        _print_error(str(exc))
        return 1

    if not orders:
        print("\nNo open orders found.\n")
        return 0

    print(f"\n{'─' * 70}")
    print(f"  OPEN ORDERS  ({len(orders)} total)")
    print(f"{'─' * 70}")
    for o in orders:
        print(
            f"  orderId={o.get('orderId'):<12} "
            f"{o.get('symbol'):<12} "
            f"{o.get('side'):<5} "
            f"{o.get('type'):<15} "
            f"qty={o.get('origQty'):<10} "
            f"price={_fmt(o.get('price')):<12} "
            f"status={o.get('status')}"
        )
    print(f"{'─' * 70}\n")
    return 0


def cmd_cancel(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'cancel' sub-command."""
    try:
        result = client.cancel_order(symbol=args.symbol, order_id=args.order_id)
    except (BinanceAPIError, BinanceNetworkError) as exc:
        _print_error(str(exc))
        return 1

    _print_success(
        f"Order cancelled! orderId={result.get('orderId')}  status={result.get('status')}"
    )
    return 0


def cmd_positions(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'positions' sub-command."""
    try:
        positions = client.get_position_risk(symbol=args.symbol or None)
    except (BinanceAPIError, BinanceNetworkError) as exc:
        _print_error(str(exc))
        return 1

    active = [p for p in positions if float(p.get("positionAmt", 0)) != 0]

    if not active:
        print("\nNo open positions.\n")
        return 0

    print(f"\n{'─' * 70}")
    print(f"  OPEN POSITIONS  ({len(active)} total)")
    print(f"{'─' * 70}")
    for p in active:
        pnl = float(p.get("unRealizedProfit", 0))
        pnl_str = f"+{pnl:.4f}" if pnl >= 0 else f"{pnl:.4f}"
        print(
            f"  {p.get('symbol'):<12} "
            f"amt={p.get('positionAmt'):<12} "
            f"entryPrice={p.get('entryPrice'):<12} "
            f"markPrice={p.get('markPrice'):<12} "
            f"PnL={pnl_str} USDT"
        )
    print(f"{'─' * 70}\n")
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging verbosity (default: INFO)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ---- place ----
    place_parser = subparsers.add_parser("place", help="Place a new order")
    place_parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    place_parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        type=str.upper, help="Order side: BUY or SELL"
    )
    place_parser.add_argument(
        "--type", required=True, dest="type",
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper, help="Order type"
    )
    place_parser.add_argument("--qty", required=True, type=float, help="Order quantity")
    place_parser.add_argument("--price", type=float, default=None, help="Limit price (required for LIMIT)")
    place_parser.add_argument("--stop-price", dest="stop_price", type=float, default=None,
                              help="Stop trigger price (required for STOP_MARKET)")
    place_parser.add_argument(
        "--tif", default="GTC", choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)"
    )
    place_parser.add_argument(
        "--reduce-only", dest="reduce_only", action="store_true",
        help="Mark order as reduce-only"
    )

    # ---- account ----
    subparsers.add_parser("account", help="Show account balance summary")

    # ---- orders ----
    orders_parser = subparsers.add_parser("orders", help="List open orders")
    orders_parser.add_argument("--symbol", default=None, help="Filter by symbol")

    # ---- cancel ----
    cancel_parser = subparsers.add_parser("cancel", help="Cancel an open order")
    cancel_parser.add_argument("--symbol", required=True, help="Symbol of the order")
    cancel_parser.add_argument("--order-id", dest="order_id", required=True, type=int,
                               help="Order ID to cancel")

    # ---- positions ----
    positions_parser = subparsers.add_parser("positions", help="Show open positions")
    positions_parser.add_argument("--symbol", default=None, help="Filter by symbol")

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # Re-init logging with user-supplied level
    setup_logging(args.log_level)
    logger.debug("Parsed args: %s", args)

    # Build client (reads env vars BINANCE_API_KEY / BINANCE_API_SECRET)
    try:
        client = BinanceFuturesClient()
    except ValueError as exc:
        _print_error(str(exc))
        return 2

    # Connectivity check
    if not client.ping():
        _print_error(
            "Cannot reach Binance Futures Testnet. "
            "Check your internet connection or the testnet status."
        )
        return 2

    dispatch = {
        "place":     cmd_place,
        "account":   cmd_account,
        "orders":    cmd_orders,
        "cancel":    cmd_cancel,
        "positions": cmd_positions,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        return 2

    return handler(args, client)


if __name__ == "__main__":
    sys.exit(main())
