"""
Binance Futures Testnet REST client.

Handles:
- HMAC-SHA256 request signing
- Session management with retry logic
- Raw HTTP interaction (no third-party SDK dependency)
- Structured logging of every request/response
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from decimal import Decimal
from typing import Any, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from bot.logging_config import get_logger

logger = get_logger("client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW = 5000  # ms


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str, status_code: int = 200):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(f"Binance API error {code}: {message} (HTTP {status_code})")


class BinanceNetworkError(Exception):
    """Raised for connectivity / timeout issues."""


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API (testnet).

    Usage::

        client = BinanceFuturesClient(api_key="...", api_secret="...")
        response = client.new_order(symbol="BTCUSDT", side="BUY",
                                    order_type="MARKET", quantity=Decimal("0.01"))
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
        max_retries: int = 3,
    ):
        self.api_key = api_key or os.environ.get("BINANCE_API_KEY", "")
        self.api_secret = api_secret or os.environ.get("BINANCE_API_SECRET", "")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        if not self.api_key or not self.api_secret:
            raise ValueError(
                "API key and secret are required. "
                "Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables "
                "or pass them directly."
            )

        self._session = self._build_session(max_retries)
        logger.info("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_session(self, max_retries: int) -> requests.Session:
        session = requests.Session()
        session.headers.update({"X-MBX-APIKEY": self.api_key})
        retry = Retry(
            total=max_retries,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "DELETE"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def _sign(self, params: dict) -> dict:
        """Append HMAC-SHA256 signature to params dict (mutates in-place and returns it)."""
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request and return the parsed JSON response.

        Args:
            method:   HTTP verb (GET / POST / DELETE)
            endpoint: API path, e.g. "/fapi/v1/order"
            params:   Query / body parameters
            signed:   Whether to add timestamp + signature

        Returns:
            Parsed JSON (dict or list)

        Raises:
            BinanceAPIError: API returned an error payload
            BinanceNetworkError: Connection / timeout failure
        """
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = DEFAULT_RECV_WINDOW
            self._sign(params)

        log_params = {k: v for k, v in params.items() if k != "signature"}
        logger.debug("REQUEST  %s %s | params=%s", method.upper(), endpoint, log_params)

        try:
            if method.upper() in ("GET", "DELETE"):
                resp = self._session.request(
                    method, url, params=params, timeout=self.timeout
                )
            else:  # POST
                resp = self._session.request(
                    method, url, data=params, timeout=self.timeout
                )
        except requests.exceptions.Timeout as exc:
            logger.error("TIMEOUT  %s %s after %ss", method, endpoint, self.timeout)
            raise BinanceNetworkError(f"Request timed out after {self.timeout}s: {exc}") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("CONN_ERR %s %s | %s", method, endpoint, exc)
            raise BinanceNetworkError(f"Connection error: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("REQ_ERR  %s %s | %s", method, endpoint, exc)
            raise BinanceNetworkError(f"Request failed: {exc}") from exc

        logger.debug(
            "RESPONSE %s %s | http_status=%s body=%s",
            method.upper(), endpoint, resp.status_code, resp.text[:500],
        )

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (status=%s): %s", resp.status_code, resp.text[:200])
            raise BinanceAPIError(-1, f"Non-JSON response: {resp.text[:200]}", resp.status_code)

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error envelopes have negative codes
            if data["code"] < 0:
                logger.error(
                    "API_ERROR code=%s msg=%s (http=%s)",
                    data["code"], data.get("msg"), resp.status_code,
                )
                raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"), resp.status_code)

        if resp.status_code >= 400:
            code = data.get("code", resp.status_code) if isinstance(data, dict) else resp.status_code
            msg = data.get("msg", resp.text[:200]) if isinstance(data, dict) else resp.text[:200]
            logger.error("HTTP_ERR  http_status=%s code=%s msg=%s", resp.status_code, code, msg)
            raise BinanceAPIError(code, msg, resp.status_code)

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Test connectivity. Returns True if reachable."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Ping successful")
            return True
        except (BinanceAPIError, BinanceNetworkError) as exc:
            logger.warning("Ping failed: %s", exc)
            return False

    def get_server_time(self) -> int:
        """Return server time in milliseconds."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self, symbol: Optional[str] = None) -> dict:
        """Fetch exchange info (symbols, filters, etc.)."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def new_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> dict:
        """
        Place a new futures order.

        Args:
            symbol:        Trading pair, e.g. "BTCUSDT"
            side:          "BUY" or "SELL"
            order_type:    "MARKET", "LIMIT", or "STOP_MARKET"
            quantity:      Order quantity
            price:         Limit price (required for LIMIT)
            stop_price:    Stop trigger price (required for STOP_MARKET)
            time_in_force: "GTC" | "IOC" | "FOK" (ignored for MARKET)
            reduce_only:   Whether the order can only reduce a position

        Returns:
            Raw order response dict from Binance
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders")
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stopPrice is required for STOP_MARKET orders")
            params["stopPrice"] = str(stop_price)

        if reduce_only:
            params["reduceOnly"] = "true"

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s stopPrice=%s",
            side, order_type, symbol, quantity, price, stop_price,
        )

        response = self._request("POST", "/fapi/v1/order", params=params, signed=True)

        logger.info(
            "Order placed | orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
            response.get("avgPrice"),
        )

        return response

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        params = {"symbol": symbol, "orderId": order_id}
        logger.info("Cancelling orderId=%s for %s", order_id, symbol)
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a specific order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)

    def get_account(self) -> dict:
        """Return account information including balances."""
        return self._request("GET", "/fapi/v2/account", params={}, signed=True)

    def get_position_risk(self, symbol: Optional[str] = None) -> list:
        """Return current position information."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v2/positionRisk", params=params, signed=True)
