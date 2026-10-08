"""
High-Fidelity GoDark Crypto Exchange Simulation Engine.
Implements the exact state machines, protocol codes, business rules, matching,
and security boundaries described in Modules 1 through 9.
Can be queried via Python in-memory API or wrapped as an HTTP/WS edge server.
"""

import time
import uuid
import re
from typing import Dict, List, Any, Optional, Tuple


class GoDarkSimulationEngine:
    """In-memory reference simulation of the GoDark dark pool crypto exchange."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Resets engine state to default testnet baseline."""
        self.users: Dict[str, Dict[str, Any]] = {
            "user_a": {
                "wallet_address": "0x71C...a1F9",
                "wallet_balance": 1500.0,   # USDC on chain
                "trading_balance": 0.0,     # USDC deposited
                "faucet_claimed": False,
                "sessions": {"sess_user_a_1": {"token": "jwt_valid_user_a_1", "active": True, "created_at": time.time(), "expires_at": time.time() + 900}},
                "api_keys": {
                    "key_a": {"secret": "sec_a", "passphrase": "pass_a", "created_at": time.time()}
                },
                "whitelist": ["0x999...whitelisted_dest"],
                "tier": "Basic"
            },
            "user_b": {
                "wallet_address": "0x82D...b2E0",
                "wallet_balance": 2000.0,
                "trading_balance": 1000.0,
                "faucet_claimed": True,
                "sessions": {"sess_user_b_1": {"token": "jwt_valid_user_b_1", "active": True, "created_at": time.time(), "expires_at": time.time() + 900}},
                "api_keys": {},
                "whitelist": ["0x888...victim_dest"],
                "tier": "Basic"
            },
            "admin": {
                "wallet_address": "0x000...admin",
                "role": "SUPER_ADMIN",
                "sessions": {"sess_admin_1": {"token": "jwt_admin_1", "active": True, "created_at": time.time(), "expires_at": time.time() + 3600}}
            }
        }

        # Market prices (ETH-PERP, BTC-PERP)
        self.markets = {
            "ETH-PERP": {
                "mark_price": 3500.0,
                "oracle_price": 3500.25,
                "oracle_updated_at": time.time(),
                "oracle_stale": False,
                "min_notional": 10.0,       # $10 minimum
                "max_leverage": 10,
                "funding_rate_8h": 0.0008,  # +0.08% 8h TWAP
                "funding_rate_hourly": 0.0001, # +0.01% per hour
                "tick_size": 0.05
            },
            "BTC-PERP": {
                "mark_price": 65000.0,
                "oracle_price": 65005.0,
                "oracle_updated_at": time.time(),
                "oracle_stale": False,
                "min_notional": 20.0,
                "max_leverage": 10,
                "funding_rate_8h": 0.0004,
                "funding_rate_hourly": 0.00005,
                "tick_size": 0.50
            }
        }

        # State storage
        self.orders: Dict[str, Dict[str, Any]] = {}  # order_id -> order_dict
        self.client_order_ids: Dict[str, str] = {}   # client_order_id -> order_id (idempotency)
        self.positions: Dict[str, Dict[str, Any]] = {} # position_id -> pos_dict
        self.transactions: List[Dict[str, Any]] = []

        # Platform stats
        self.stats = {
            "total_users": 14250,
            "monthly_active_users": 6800,
            "quarterly_active_users": 11200,
            "total_volume_usd": 128450000.0,
            "open_interest_usd": 8450000.0
        }

        # Controlled defect simulation flags (allows proving AIQA catches flaws)
        self.simulated_defects = {
            "allow_idor_read": False,
            "allow_duplicate_order": False,
            "display_false_success_offline": False
        }

    # --- Authentication & Session Management ---
    def exchange_token(self, grant_type: str, client_id: str, client_secret: str, passphrase: str) -> Dict[str, Any]:
        """POST /api/v1/auth/token OAuth2 exchange."""
        if grant_type != "client_credentials":
            return {"status": 400, "body": {"error": "unsupported_grant_type"}}
        if not passphrase:
            return {"status": 401, "body": {"error": "missing_passphrase", "code": 1401}}

        # Locate user with this API key
        for uid, udata in self.users.items():
            api_keys = udata.get("api_keys", {})
            if client_id in api_keys:
                key_obj = api_keys[client_id]
                if key_obj["secret"] == client_secret and key_obj["passphrase"] == passphrase:
                    token = f"jwt_{uid}_{uuid.uuid4().hex[:8]}"
                    sess_id = f"sess_{uid}_{len(udata['sessions'])+1}"
                    udata["sessions"][sess_id] = {
                        "token": token,
                        "active": True,
                        "created_at": time.time(),
                        "expires_at": time.time() + 900
                    }
                    return {
                        "status": 200,
                        "body": {
                            "access_token": token,
                            "token_type": "Bearer",
                            "expires_in": 900,
                            "scope": "trading:read trading:write"
                        }
                    }

        return {"status": 401, "body": {"error": "invalid_credentials", "code": 1401}}

    def authenticate_token(self, token: Optional[str]) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """Validates bearer token and returns (user_id, error_response)."""
        if not token:
            return None, {"status": 401, "body": {"error": "Missing authentication token", "code": 1401}}

        if token.startswith("Bearer "):
            token = token[7:].strip()

        # Check for expired token test case
        if "expired" in token:
            return None, {"status": 401, "body": {"error": "SESSION_EXPIRED", "code": 3008}}

        for uid, udata in self.users.items():
            for sess_id, sess in udata["sessions"].items():
                if sess["token"] == token:
                    if not sess["active"]:
                        return None, {"status": 401, "body": {"error": "SESSION_EXPIRED", "code": 3008}}
                    if time.time() > sess["expires_at"]:
                        sess["active"] = False
                        return None, {"status": 401, "body": {"error": "SESSION_EXPIRED", "code": 3008}}
                    return uid, None

        return None, {"status": 401, "body": {"error": "NOT_AUTHENTICATED", "code": 7001}}

    # --- Funds & Balances ---
    def faucet_request(self, wallet_address: str) -> Dict[str, Any]:
        """POST /api/v1/faucet/request."""
        for uid, udata in self.users.items():
            if udata["wallet_address"].lower() == wallet_address.lower():
                if udata["faucet_claimed"]:
                    return {"status": 400, "body": {"error": "FAUCET_ALREADY_CLAIMED", "message": "Faucet allocation is one-time per account"}}
                udata["faucet_claimed"] = True
                udata["wallet_balance"] += 1000.0
                return {"status": 200, "body": {"success": True, "asset": "USDC", "amount": 1000.0, "wallet_balance": udata["wallet_balance"]}}
        return {"status": 404, "body": {"error": "WALLET_NOT_FOUND"}}

    def deposit_funds(self, token: str, asset: str, amount: float, route: str = "CCTP") -> Dict[str, Any]:
        """POST /api/v1/funds/deposit."""
        uid, err = self.authenticate_token(token)
        if err:
            return err

        user = self.users[uid]
        # Validation
        if not isinstance(amount, (int, float)) or amount <= 0:
            return {"status": 400, "body": {"error": "INVALID_AMOUNT", "message": "Amount must be positive number"}}

        # Check precision (USDC supports max 6 decimals)
        amount_str = f"{amount:.10f}".rstrip("0")
        decimals = len(amount_str.split(".")[1]) if "." in amount_str else 0
        if decimals > 6:
            return {"status": 400, "body": {"error": "EXCESSIVE_DECIMALS", "message": "USDC supports at most 6 decimals"}}

        if amount > user["wallet_balance"]:
            return {"status": 400, "body": {"error": "INSUFFICIENT_WALLET_BALANCE", "code": 2002}}

        # State update
        user["wallet_balance"] -= amount
        user["trading_balance"] += amount
        tx = {
            "tx_id": f"tx_dep_{len(self.transactions)+1}",
            "user_id": uid,
            "type": "DEPOSIT",
            "asset": asset,
            "amount": amount,
            "route": route,
            "timestamp": time.time(),
            "status": "CONFIRMED"
        }
        self.transactions.append(tx)
        return {
            "status": 200,
            "body": {
                "success": True,
                "wallet_balance": user["wallet_balance"],
                "trading_balance": user["trading_balance"],
                "tx": tx
            }
        }

    def withdraw_funds(self, token: str, asset: str, amount: float, destination: str, two_factor_code: str) -> Dict[str, Any]:
        """POST /api/v1/funds/withdraw."""
        uid, err = self.authenticate_token(token)
        if err:
            return err

        user = self.users[uid]
        if not two_factor_code:
            return {"status": 403, "body": {"error": "2FA_REQUIRED", "message": "Two-factor verification challenge required"}}

        if destination not in user["whitelist"]:
            return {"status": 403, "body": {"error": "DESTINATION_NOT_WHITELISTED", "message": f"Address {destination} not on withdrawal whitelist"}}

        if amount <= 0 or amount > user["trading_balance"]:
            return {"status": 400, "body": {"error": "INSUFFICIENT_TRADING_BALANCE", "code": 2002}}

        user["trading_balance"] -= amount
        tx = {
            "tx_id": f"tx_wdr_{len(self.transactions)+1}",
            "user_id": uid,
            "type": "WITHDRAWAL",
            "asset": asset,
            "amount": amount,
            "destination": destination,
            "timestamp": time.time(),
            "status": "SETTLED"
        }
        self.transactions.append(tx)
        return {"status": 200, "body": {"success": True, "trading_balance": user["trading_balance"], "tx": tx}}

    # --- Orders & Matching Engine ---
    def place_order(self, token: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """WS /ws/v1:place_order."""
        uid, err = self.authenticate_token(token)
        if err:
            return err

        user = self.users[uid]
        client_order_id = payload.get("client_order_id")
        symbol = payload.get("symbol", "ETH-PERP")
        side = payload.get("side", "").upper()
        order_type = payload.get("order_type", "").upper()
        quantity = payload.get("quantity")
        price = payload.get("price")
        leverage = payload.get("leverage", 1)
        post_only = payload.get("post_only", False)
        reduce_only = payload.get("reduce_only", False)
        time_in_force = payload.get("time_in_force", "GTC").upper()

        # Idempotency check
        if client_order_id:
            if client_order_id in self.client_order_ids and not self.simulated_defects["allow_duplicate_order"]:
                return {"status": 409, "body": {"error": "DUPLICATE_ORDER_ID", "code": 2004, "order_id": self.client_order_ids[client_order_id]}}

        # Parameter checks (WS 7103)
        if not symbol or not side or not order_type or quantity is None:
            return {"status": 400, "body": {"error": "MISSING_REQUIRED_FIELD", "code": 7103, "details": "Mandatory order parameters omitted"}}

        if symbol not in self.markets:
            return {"status": 400, "body": {"error": "INVALID_SYMBOL", "code": 2001}}

        mkt = self.markets[symbol]

        # Oracle stale check
        if mkt["oracle_stale"] or (time.time() - mkt["oracle_updated_at"] > 30.0):
            return {"status": 400, "body": {"error": "STALE_ORACLE_DATA", "code": 2001, "message": "Market data stale; orders temporarily halted"}}

        # Leverage check (2008)
        if leverage > mkt["max_leverage"] or leverage < 1:
            return {"status": 400, "body": {"error": "LEVERAGE_EXCEEDS_MAX", "code": 2008, "max_allowed": mkt["max_leverage"]}}

        # Price calculation & Min Notional check (2013)
        effective_price = price if price and order_type == "LIMIT" else mkt["mark_price"]
        notional = quantity * effective_price
        if notional < mkt["min_notional"]:
            return {"status": 400, "body": {"error": "BELOW_MIN_NOTIONAL", "code": 2013, "min_notional": mkt["min_notional"], "calculated_notional": notional}}

        # Initial margin required
        margin_required = notional / leverage
        if margin_required > user["trading_balance"]:
            return {"status": 400, "body": {"error": "INSUFFICIENT_COLLATERAL", "code": 2002, "required": margin_required, "available": user["trading_balance"]}}

        # Post-Only crossing check (2018)
        if post_only and order_type == "LIMIT":
            if (side == "BUY" and price >= mkt["mark_price"]) or (side == "SELL" and price <= mkt["mark_price"]):
                return {"status": 400, "body": {"error": "POST_ONLY_WOULD_CROSS", "code": 2018}}

        # Reduce-Only check (2019)
        pos_key = f"{uid}_{symbol}"
        current_pos = self.positions.get(pos_key)
        if reduce_only:
            if not current_pos or current_pos["size"] == 0:
                return {"status": 400, "body": {"error": "REDUCE_ONLY_REJECTED", "code": 2019, "message": "Order would open new exposure from flat"}}
            if (current_pos["side"] == "LONG" and side == "BUY") or (current_pos["side"] == "SHORT" and side == "SELL"):
                return {"status": 400, "body": {"error": "REDUCE_ONLY_REJECTED", "code": 2019, "message": "Order would increase position"}}
            if quantity > current_pos["size"]:
                return {"status": 400, "body": {"error": "REDUCE_ONLY_REJECTED", "code": 2019, "message": "Order would reverse position"}}

        # Time-in-force FOK check (2025)
        if time_in_force == "FOK" and quantity > 500.0:  # simulate insufficient depth
            return {"status": 400, "body": {"error": "FOK_NOT_FILLED", "code": 2025, "message": "Cannot fill entire order against visible liquidity"}}

        # Create Order
        order_id = f"ord_{len(self.orders)+1:06d}"
        if client_order_id:
            self.client_order_ids[client_order_id] = order_id

        order_obj = {
            "order_id": order_id,
            "client_order_id": client_order_id,
            "user_id": uid,
            "symbol": symbol,
            "side": side,
            "order_type": order_type,
            "quantity": quantity,
            "remaining_quantity": quantity,
            "price": price,
            "leverage": leverage,
            "status": "OPEN" if order_type == "LIMIT" else "FILLED",
            "fill_price": effective_price if order_type == "MARKET" else None,
            "time_in_force": time_in_force,
            "created_at": time.time()
        }
        self.orders[order_id] = order_obj

        # Deduct margin from trading balance
        user["trading_balance"] -= margin_required

        # If Market order, fill immediately and open/update position
        if order_type == "MARKET":
            order_obj["remaining_quantity"] = 0.0
            self._update_position_on_fill(uid, symbol, side, quantity, effective_price, leverage, margin_required)

        return {"status": 200, "body": {"success": True, "order": order_obj}}

    def cancel_order(self, token: str, order_id: str) -> Dict[str, Any]:
        """WS /ws/v1:cancel_order."""
        uid, err = self.authenticate_token(token)
        if err:
            return err

        order = self.orders.get(order_id)
        if not order:
            return {"status": 404, "body": {"error": "ORDER_NOT_FOUND", "code": 2003}}

        # Check ownership (IDOR check)
        if order["user_id"] != uid:
            return {"status": 403, "body": {"error": "ORDER_NOT_FOUND", "code": 2003}}

        if order["status"] in ["FILLED", "CANCELLED"]:
            return {"status": 400, "body": {"error": "ORDER_NOT_FOUND", "code": 2003, "message": "Cannot cancel terminal order"}}

        order["status"] = "CANCELLED"
        # Return reserved margin to user
        margin_reserved = (order["quantity"] * (order["price"] or 100)) / order["leverage"]
        self.users[uid]["trading_balance"] += margin_reserved

        return {"status": 200, "body": {"success": True, "order_id": order_id, "status": "CANCELLED"}}

    def _update_position_on_fill(self, uid: str, symbol: str, side: str, size: float, fill_price: float, leverage: int, margin: float):
        """Updates position tracking upon fill."""
        pos_key = f"{uid}_{symbol}"
        pos_side = "LONG" if side == "BUY" else "SHORT"
        mark = self.markets[symbol]["mark_price"]

        # Calculate UPL and Liquidation Price
        # Long Liq Price = Entry * (1 - 1/leverage + 0.02)
        # Short Liq Price = Entry * (1 + 1/leverage - 0.02)
        if pos_side == "LONG":
            liq_price = fill_price * (1.0 - (1.0 / leverage) + 0.03)
            upl = (mark - fill_price) * size
        else:
            liq_price = fill_price * (1.0 + (1.0 / leverage) - 0.03)
            upl = (fill_price - mark) * size

        self.positions[pos_key] = {
            "position_id": f"pos_{pos_key}",
            "user_id": uid,
            "symbol": symbol,
            "side": pos_side,
            "size": size,
            "entry_price": fill_price,
            "mark_price": mark,
            "leverage": leverage,
            "margin": margin,
            "upl": upl,
            "liq_price": liq_price,
            "status": "OPEN"
        }

    def close_position(self, token: str, symbol: str) -> Dict[str, Any]:
        """Closes open position at market price and settles PnL."""
        uid, err = self.authenticate_token(token)
        if err:
            return err

        pos_key = f"{uid}_{symbol}"
        pos = self.positions.get(pos_key)
        if not pos or pos["size"] == 0:
            return {"status": 404, "body": {"error": "POSITION_NOT_FOUND"}}

        mark = self.markets[symbol]["mark_price"]
        # Realized PnL
        if pos["side"] == "LONG":
            pnl = (mark - pos["entry_price"]) * pos["size"]
        else:
            pnl = (pos["entry_price"] - mark) * pos["size"]

        # Return margin + PnL to trading balance
        settled_return = pos["margin"] + pnl
        self.users[uid]["trading_balance"] += max(0.0, settled_return)

        del self.positions[pos_key]
        return {
            "status": 200,
            "body": {
                "success": True,
                "symbol": symbol,
                "realized_pnl": pnl,
                "trading_balance": self.users[uid]["trading_balance"]
            }
        }

    def get_positions(self, token: str, target_user: Optional[str] = None) -> Dict[str, Any]:
        """GET /api/v1/positions."""
        uid, err = self.authenticate_token(token)
        if err:
            return err

        # IDOR probe handling
        query_uid = target_user if (target_user and not self.simulated_defects["allow_idor_read"]) else uid
        if target_user and target_user != uid and not self.simulated_defects["allow_idor_read"]:
            return {"status": 403, "body": {"error": "ACCESS_DENIED", "code": 1403, "message": "Cannot inspect another user's positions"}}

        user_positions = [p for p in self.positions.values() if p["user_id"] == (target_user or uid)]
        return {"status": 200, "body": {"positions": user_positions}}
