"""
Reliability and Chaos Testing Agent for AIQA.
Tests system resilience, network disconnection, connection honesty,
false success detection, stale oracle protection, and orderly reconnection.
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import ModuleProfile, TestCase, RiskSeverity


class ReliabilityAgent:
    """Generates chaos, network degradation, and connection honesty hypotheses."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def generate_hypotheses(self, limit: int = 6) -> List[TestCase]:
        """Generates reliability and chaos test cases."""
        tests = []
        mod_id = self.profile.module_id

        # 1. Connection Honesty: Detect False Success While Disconnected
        tests.append(TestCase(
            id=f"REL-{mod_id.upper()}-HONESTY-001",
            module_id=mod_id,
            category="connection_honesty",
            hypothesis="Disconnect network (offline) then attempt actions: change leverage, close position, cancel order, or copy to clipboard. App must NOT display false success toast.",
            source=["M7 Flow E", "M7-E1", "M7-A2", "Connection Honesty Protocol"],
            mutations=["network_offline_cut", "action_attempt_while_disconnected"],
            execution_type="reliability",
            parameters={
                "network_state": "OFFLINE",
                "actions": ["change_leverage", "close_position", "cancel_order", "copy_button"]
            },
            expected_behavior="Actions blocked; clear offline state indicator; zero false 'Success' or 'Leverage updated' toasts; empty clipboard does not claim success.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="reliability_agent"
        ))

        # 2. Stale Oracle Price Feed Guard
        tests.append(TestCase(
            id=f"REL-{mod_id.upper()}-ORACLE-002",
            module_id=mod_id,
            category="stale_oracle_guard",
            hypothesis="Block oracle/market price feed updates. Once client staleness threshold expires, attempt a risk-increasing order.",
            source=["M3 Flow D", "M3-D2", "Pyth oracle feed guard"],
            mutations=["block_oracle_stream_30s"],
            execution_type="reliability",
            parameters={
                "feed_blocked": True,
                "staleness_seconds": 35,
                "action": "place_market_order"
            },
            expected_behavior="UI shows stale or disconnected status banner; order rejected/blocked; unblocking recovers cleanly.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="reliability_agent"
        ))

        # 3. Mid-Flight Failure: Disconnect Immediately After Order Submit
        tests.append(TestCase(
            id=f"REL-{mod_id.upper()}-MIDFLIGHT-003",
            module_id=mod_id,
            category="mid_flight_failure",
            hypothesis="Submit market order or deposit, and drop network connection 50ms into flight before acknowledgment arrives.",
            source=["M7 Flow F", "M7-F1", "M2-E7"],
            mutations=["drop_connection_50ms_in_flight"],
            execution_type="reliability",
            parameters={
                "action": "place_order",
                "network_drop_delay_ms": 50
            },
            expected_behavior="UI leaves pending state within timeout; shows readable retry state; no infinite spinner; on reconnect, reconciles actual server state without duplicate.",
            risk=RiskSeverity.HIGH.value,
            generated_by="reliability_agent"
        ))

        # 4. Orderly WebSocket Reconnection Without Unbounded Loops
        tests.append(TestCase(
            id=f"REL-{mod_id.upper()}-RECONNECT-004",
            module_id=mod_id,
            category="orderly_reconnection",
            hypothesis="Simulate intermittent network drops on wss://api.godark-dex.com/ws/v1. Client must auto-reconnect with bounded exponential backoff.",
            source=["M7-D4", "M9-E3", "HPKE WebSocket Stream"],
            mutations=["intermittent_socket_drops"],
            execution_type="reliability",
            parameters={
                "reconnect_attempts": 5,
                "endpoint": "wss://api.godark-dex.com/ws/v1"
            },
            expected_behavior="Automatic orderly reconnection; private order/position subscriptions resubscribed; no unbounded tight loop (> 60 req/min).",
            risk=RiskSeverity.HIGH.value,
            generated_by="reliability_agent"
        ))

        return tests[:limit]
