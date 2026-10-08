"""
Module 6 Deterministic Mock Fixture & Safe WebSocket Router

Provides:
1. Frozen market data and account balance to eliminate live ticking during assertions (A5, TR1).
2. Deterministic, stress-tested table rows (50 orders, long IDs, large numbers, known epochs) for E2, E3, E4.
3. Safe WebSocket routing that allows read/subscription frames (trades, orderbook) while dropping mutations.
"""

import json
from typing import List, Dict, Any, Optional
from playwright.sync_api import Page, Route, Request

FROZEN_TICKER = {
    "symbol": "BTC-USDC-PERP",
    "price": "65000.00",
    "index_price": "65002.50",
    "mark_price": "65001.00",
    "high_24h": "66200.00",
    "low_24h": "64100.00",
    "volume_24h": "15420000.00",
    "funding_rate": "0.0001",
    "next_funding_time": 1791504000
}

FROZEN_ACCOUNT = {
    "equity": "1000000.00",
    "available_balance": "995000.00",
    "margin_used": "5000.00",
    "notional_30d": "25000000.00",
    "maker_fee": "0.0002",
    "taker_fee": "0.0005",
    "fee_tier": "VIP 1"
}

def generate_deterministic_orders(count: int = 50) -> List[Dict[str, Any]]:
    """Generates 50 deterministic orders with long IDs and varied alignments."""
    orders = []
    base_epoch = 1791500000
    for i in range(count):
        side = "BUY" if i % 2 == 0 else "SELL"
        symbol = "BTC-USDC-PERP" if i % 3 != 0 else "ETH-USDC-PERP"
        price = f"{65000.00 + (i * 10.5):.2f}"
        size = f"{10000.00 + (i * 500.25):.4f}"
        orders.append({
            "order_id": f"ORD-20261009-SEC88371928374619283746-{i:04d}",
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "price": price,
            "size": size,
            "filled": "0.0000",
            "status": "OPEN",
            "created_at": base_epoch + (i * 60)
        })
    return orders

def apply_mock_infrastructure(page: Page, freeze_prices: bool = True, seed_tables: bool = True):
    """Mounts deterministic routes for REST and WebSocket routing."""
    
    if freeze_prices:
        page.route("**/api/v1/ticker*", lambda r: r.fulfill(
            status=200, content_type="application/json", body=json.dumps(FROZEN_TICKER)
        ))
        page.route("**/api/v1/account*", lambda r: r.fulfill(
            status=200, content_type="application/json", body=json.dumps(FROZEN_ACCOUNT)
        ))

    if seed_tables:
        mock_orders = generate_deterministic_orders(50)
        page.route("**/api/v1/orders*", lambda r: r.fulfill(
            status=200, content_type="application/json", body=json.dumps({"orders": mock_orders})
        ))

    # Safe client-side WebSocket proxy:
    # Explicitly permits 'subscribe', 'ping', 'pong', 'auth', 'query'
    # Actively drops any frames where type or action attempts an order or mutation
    page.add_init_script("""
    const origSend = WebSocket.prototype.send;
    WebSocket.prototype.send = function(data) {
        try {
            if (typeof data === 'string') {
                const parsed = JSON.parse(data);
                const t = (parsed.type || '').toLowerCase();
                const a = (parsed.action || '').toLowerCase();
                
                // Allow subscriptions and read-only traffic
                if (['subscribe', 'sub', 'unsubscribe', 'unsub', 'ping', 'pong', 'auth', 'query'].includes(t)) {
                    return origSend.apply(this, arguments);
                }
                
                // Block mutating order/trade actions
                if (['create', 'place', 'cancel', 'submit', 'deposit', 'withdraw'].some(w => a.includes(w) || t.includes(w))) {
                    window.__blocked_ws_mutations = window.__blocked_ws_mutations || [];
                    window.__blocked_ws_mutations.push(parsed);
                    console.warn('[INV-GLOB-01 BLOCKED WS MUTATION]', parsed);
                    return; // Dropped safely!
                }
            }
        } catch (e) {
            // Non-JSON string (e.g. heartbeat ping)
            if (data.trim().toLowerCase() === 'ping' || data.trim().toLowerCase() === 'pong') {
                return origSend.apply(this, arguments);
            }
        }
        return origSend.apply(this, arguments);
    };
    """)
