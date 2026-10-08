"""
Scenario Generator for AIQA.
Generates multi-step end-to-end integration scenarios connecting multiple modules:
Onboarding -> Funding -> Market Data -> Order Entry -> Position Management -> Settings/Withdrawal.
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import TestCase, RiskSeverity


class ScenarioGenerator:
    """Creates cross-module end-to-end user workflows and complex failure scenarios."""

    @classmethod
    def generate_e2e_trading_lifecycle(cls) -> TestCase:
        """Complete lifecycle scenario: Onboard -> Faucet -> Deposit -> Trade -> Position -> Close -> Withdraw."""
        return TestCase(
            id="SCENARIO-E2E-TRADING-001",
            module_id="m4_order_entry",
            category="end_to_end_lifecycle",
            hypothesis="Complete trader lifecycle from onboarding to deposit, trading with leverage, closing position and withdrawing with 2FA succeeds with exact accounting reconciliation.",
            source=["M1 Flow A", "M2 Flow A", "M4 Flow D", "M5 Flow E", "M5 Flow F", "M2 Flow E"],
            mutations=["full_cross_module_flow"],
            execution_type="api",
            parameters={
                "steps": [
                    {"step": "onboard", "action": "create_session"},
                    {"step": "faucet", "action": "request_funds", "amount": 1000.0},
                    {"step": "deposit", "action": "deposit_funds", "amount": 500.0},
                    {"step": "trade", "action": "place_limit_buy", "symbol": "ETH-PERP", "price": 3000.0, "size": 0.5, "leverage": 5},
                    {"step": "fill", "action": "simulate_matching_fill"},
                    {"step": "verify_position", "action": "check_upl_and_margin"},
                    {"step": "close", "action": "close_market_position"},
                    {"step": "withdraw", "action": "request_withdrawal", "amount": 200.0, "two_factor": "123456"}
                ]
            },
            expected_behavior="All lifecycle steps transition cleanly; available balance accurately reflects margin reserves, fees, and realized PnL; withdrawal verifies 2FA.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="scenario_generator"
        )
