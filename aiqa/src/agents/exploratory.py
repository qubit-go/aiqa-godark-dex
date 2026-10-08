"""
Exploratory Testing Agent for AIQA.
Finds surprising ways a human user could break the feature.
Reasons across 12 human failure vectors:
1. Boundary values
2. Invalid sequences
3. Unexpected state transitions
4. Contradictory inputs
5. Missing prerequisites
6. Repeated operations
7. Concurrency
8. Interrupted workflows
9. Stale state
10. Weird navigation
11. Malformed data
12. Partial completion
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import ModuleProfile, TestCase, RiskSeverity


class ExploratoryAgent:
    """Generates creative exploratory test hypotheses mimicking human behavior and edge mistakes."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def generate_hypotheses(self, limit: int = 10) -> List[TestCase]:
        """Generates exploratory test hypotheses tailored to the module's domain."""
        tests = []
        mod_id = self.profile.module_id

        if "m2_funds" in mod_id:
            # 1. Interrupted workflow + repeated operation
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-001",
                module_id=mod_id,
                category="interrupted_workflows",
                hypothesis="User initiates deposit, closes browser tab mid-flight while confirmation is pending, reopens and clicks confirm deposit again.",
                source=["M2 Flow A", "funds_deposit_modal", "StateTransition TR_FUNDS_1"],
                mutations=["tab_close_mid_flight", "repeat_action"],
                execution_type="ui",
                parameters={
                    "workflow": ["open_deposit", "enter_amount", "click_confirm", "kill_tab", "reopen_tab", "click_confirm"],
                    "amount": 500.0,
                    "asset": "USDC"
                },
                expected_behavior="Single debit on wallet; no duplicate balance credit; idempotency held.",
                risk=RiskSeverity.CRITICAL.value,
                generated_by="exploratory_agent"
            ))

            # 2. Boundary values + precision
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-002",
                module_id=mod_id,
                category="boundary_values",
                hypothesis="User enters deposit amount with 7 to 18 decimals (USDC only supports 6) or negative zero (-0.000000).",
                source=["M2-A3", "API POST /funds/deposit"],
                mutations=["excessive_precision", "negative_zero"],
                execution_type="api",
                parameters={"endpoint": "/api/v1/funds/deposit", "payload": {"asset": "USDC", "amount": 10.1234567}},
                expected_behavior="HTTP 400 rejection; UI disables submit button; no truncation or silent rounding up.",
                risk=RiskSeverity.HIGH.value,
                generated_by="exploratory_agent"
            ))

            # 3. Repeated rapid operation (double click / spam click)
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-003",
                module_id=mod_id,
                category="repeated_operations",
                hypothesis="Rapid repeated double-click on withdrawal button within 50ms before UI disable state locks.",
                source=["M2 Flow E", "M5-C1", "funds_withdrawal_modal"],
                mutations=["rapid_double_click", "race_ui_disable"],
                execution_type="ui",
                parameters={"action": "double_click", "target": "btn_confirm_withdraw", "interval_ms": 20},
                expected_behavior="Button disables immediately after first click; exactly one withdrawal initiated.",
                risk=RiskSeverity.CRITICAL.value,
                generated_by="exploratory_agent"
            ))

        elif "m4_order_entry" in mod_id or "m5_order_management" in mod_id:
            # 4. Invalid sequence: cancel while filling
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-004",
                module_id=mod_id,
                category="invalid_sequences",
                hypothesis="User places limit order close to market, then cancels exactly as incoming match arrives.",
                source=["M5-B3", "StateTransition TR_ORD_3", "StateTransition TR_ORD_4"],
                mutations=["concurrent_fill_and_cancel"],
                execution_type="api",
                parameters={"order_type": "LIMIT", "side": "BUY", "simulate_race": "fill_vs_cancel"},
                expected_behavior="Deterministic resolution: either filled or cancelled; never orphaned margin or stuck working order.",
                risk=RiskSeverity.HIGH.value,
                generated_by="exploratory_agent"
            ))

            # 5. Unexpected state transition: reduce-only position reversal
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-005",
                module_id=mod_id,
                category="unexpected_state_transitions",
                hypothesis="User with Long 0.5 ETH position places Reduce-Only Sell of 1.5 ETH trying to flip to Short 1.0 ETH.",
                source=["M4 Flow D", "M5-F4", "M9-B8", "Rule 2019 REDUCE_ONLY_REJECTED"],
                mutations=["oversized_reduce_only"],
                execution_type="api",
                parameters={"current_position": {"side": "LONG", "size": 0.5}, "order": {"side": "SELL", "size": 1.5, "reduce_only": True}},
                expected_behavior="Server clamps execution to 0.5 ETH or rejects with 2019 REDUCE_ONLY_REJECTED; never creates reverse short.",
                risk=RiskSeverity.CRITICAL.value,
                generated_by="exploratory_agent"
            ))

            # 6. Concurrency: duplicate client_order_id across parallel threads
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-006",
                module_id=mod_id,
                category="concurrency",
                hypothesis="Two concurrent placement requests fire with identical client_order_id in parallel async coroutines.",
                source=["M5-C1", "API /ws/v1:place_order", "Rule 2004 DUPLICATE_ORDER_ID"],
                mutations=["parallel_duplicate_client_order_id"],
                execution_type="api",
                parameters={"client_order_id": "c9a0f44b-1111-2222-3333-abcdef123456", "concurrency": 2},
                expected_behavior="Exactly one order accepted; second returns 2004 DUPLICATE_ORDER_ID; margin locked once.",
                risk=RiskSeverity.CRITICAL.value,
                generated_by="exploratory_agent"
            ))

        elif "m1_onboarding" in mod_id or "m7_interaction_resilience" in mod_id:
            # 7. Stale state + weird navigation
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-007",
                module_id=mod_id,
                category="stale_state",
                hypothesis="User logs out in tab A, switches to tab B, and clicks Place Order without refreshing.",
                source=["M1-A4", "M7-D5", "StateTransition TR_AUTH_3"],
                mutations=["multi_tab_stale_session"],
                execution_type="ui",
                parameters={"action": "place_order_from_stale_tab"},
                expected_behavior="Action blocked; 7001 NOT_AUTHENTICATED or 3008 SESSION_EXPIRED; no order submitted.",
                risk=RiskSeverity.HIGH.value,
                generated_by="exploratory_agent"
            ))

            # 8. Contradictory inputs & false success
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-008",
                module_id=mod_id,
                category="contradictory_inputs",
                hypothesis="Network connection dropped (offline); user edits leverage or clicks close position; UI toasts 'Success'.",
                source=["M7-E1", "Connection Honesty Protocol"],
                mutations=["offline_mutation", "false_success_assertion"],
                execution_type="reliability",
                parameters={"network_status": "OFFLINE", "action": "change_leverage"},
                expected_behavior="Action refused with offline banner; NO false 'Leverage updated' toast; state unchanged.",
                risk=RiskSeverity.HIGH.value,
                generated_by="exploratory_agent"
            ))

        # Generic exploratory templates for remaining capacity
        categories = ["missing_prerequisites", "partial_completion", "weird_navigation", "malformed_data"]
        for i, cat in enumerate(categories):
            if len(tests) >= limit:
                break
            tests.append(TestCase(
                id=f"EXP-{mod_id.upper()}-{len(tests)+1:03d}",
                module_id=mod_id,
                category=cat,
                hypothesis=f"Exploratory probing for {cat.replace('_', ' ')} in {self.profile.name}.",
                source=[self.profile.module_id, cat],
                mutations=[f"mutate_{cat}"],
                execution_type="exploratory",
                parameters={"scope": cat, "module": mod_id},
                expected_behavior="Clean graceful failure or bounded handling per specification.",
                risk=RiskSeverity.MEDIUM.value,
                generated_by="exploratory_agent"
            ))

        return tests[:limit]
