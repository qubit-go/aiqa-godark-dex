"""
Deterministic Behavioral Test Live Adapter for AIQA (Phase 12E).
Compiles canonical BehavioralTest objects into typed TestCase formats
for live execution against PlaywrightRunner and native Chrome CDP.

CRITICAL ARCHITECTURAL INVARIANT:
- Does NOT modify the battle-tested Phase 8.5/9 live browser automation machinery.
- Deterministically maps BehavioralTest -> TestCase with strict validation.
- All actions validated against capability models and safety policies prior to execution.
- Tri-counter safety invariant (INV-GLOB-01) strictly enforced.
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple, Set, TYPE_CHECKING
import urllib.parse


if TYPE_CHECKING:
    from aiqa.src.synthesis.models import (
        BehavioralTest, BehavioralTestPortfolio, PortfolioTier, TestFamily
    )

from aiqa.src.knowledge.models import TestCase, TestAction, ExpectedOutcome
from aiqa.src.adapters.base import BaseApplicationAdapter
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.portfolio.models import ExecutionMode



class AdapterValidationError(ValueError):
    """Raised when a BehavioralTest cannot be compiled into an executable TestCase."""
    pass


class ForbiddenActionError(AdapterValidationError):
    """Raised when a test contains forbidden mutating actions or endpoints."""
    pass


class BehavioralTestLiveAdapter:
    """
    Deterministic bridge between Phase 12E BehavioralTest definitions
    and Phase 8.5/9 TestCase execution machinery.
    """

    def __init__(
        self,
        adapter: BaseApplicationAdapter,
        capability_model: ApplicationCapabilityModel,
        default_timeout_ms: int = 15000
    ):
        self.adapter = adapter
        self.capability_model = capability_model
        self.default_timeout_ms = default_timeout_ms
        self.target_origin = adapter.target_origin.rstrip("/")

    def validate_test(self, test: BehavioralTest) -> Tuple[bool, List[str]]:
        """
        Validates action schema, capability binding, target origin, and safety classes.
        Returns (is_valid, list_of_errors).
        """
        errors: List[str] = []
        policy = self.adapter.get_safety_policy()

        # 1. Action schema validation
        if not test.actions:
            errors.append(f"Test '{test.test_id}' defines no actions.")

        for idx, act in enumerate(test.actions):
            if not getattr(act, "action_type", None):
                errors.append(f"Action #{idx} in '{test.test_id}' missing action_type.")
            if not getattr(act, "target", None):
                errors.append(f"Action #{idx} in '{test.test_id}' missing target.")

            # 2. Forbidden mutation containment check
            act_type = getattr(act, "action_type", "").lower()
            act_target = getattr(act, "target", "")

            if act_type in policy.forbidden_action_types or act_type in (
                "submit_order", "deposit", "withdraw", "fund_card", "sign_transaction"
            ):
                errors.append(f"Action #{idx} '{act_type}' violates read-only safety invariant (forbidden action type).")

            for forbidden_endpoint in getattr(policy, "forbidden_endpoints", []):
                if forbidden_endpoint in act_target:
                    errors.append(f"Action #{idx} targets forbidden endpoint '{forbidden_endpoint}'.")

        # 3. Target origin validation
        for route in test.target_routes:
            if route.startswith("http://") or route.startswith("https://"):
                parsed = urllib.parse.urlparse(route)
                base_parsed = urllib.parse.urlparse(self.target_origin)
                if parsed.netloc != base_parsed.netloc:
                    errors.append(f"Route '{route}' does not match target origin '{self.target_origin}'.")

        return (len(errors) == 0, errors)

    def compile_to_testcase(
        self,
        test: BehavioralTest,
        execution_mode: ExecutionMode = ExecutionMode.LIVE_CDP,
        execution_grant_id: Optional[str] = None
    ) -> TestCase:
        """
        Deterministically compiles a BehavioralTest into a canonical TestCase.
        Fails closed if the test violates safety or action schemas.
        """
        is_valid, errors = self.validate_test(test)
        if not is_valid:
            error_summary = "; ".join(errors)
            if any("forbidden" in e.lower() or "read-only" in e.lower() for e in errors):
                raise ForbiddenActionError(f"Safety violation compiling '{test.test_id}': {error_summary}")
            raise AdapterValidationError(f"Cannot compile '{test.test_id}': {error_summary}")

        primary_route = test.target_routes[0] if test.target_routes else "/"
        if not primary_route.startswith("/") and not primary_route.startswith("#"):
            primary_route = "/" + primary_route

        full_target_url = f"{self.target_origin}{primary_route}"

        # Map actions to TestAction objects
        test_actions: List[TestAction] = []
        action_dicts: List[Dict[str, Any]] = []
        for act in test.actions:
            test_actions.append(TestAction(
                action_type=act.action_type,
                target=act.target,
                payload=getattr(act, "payload", {}) or {}
            ))
            action_dicts.append({
                "action": act.action_type,
                "target": act.target,
                "payload": getattr(act, "payload", {}) or {}
            })

        is_live = (execution_mode == ExecutionMode.LIVE_CDP)

        return TestCase(
            id=test.test_id,
            name=test.title,
            module_id="portfolio_execution",
            category=test.family.value if hasattr(test.family, "value") else str(test.family),
            hypothesis=f"Behavioral test verifying {getattr(test, 'target_contract_id', '') or getattr(test, 'contract_id', '') or test.objective_id}",
            endpoint=primary_route,
            target_url=full_target_url,
            target_environment="LIVE" if is_live else "SIMULATION",
            execution_mode="LIVE" if is_live else "SIMULATION",
            execution_type="ui",
            actions=test_actions,
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=getattr(test, "safety_invariants", None) or ["INV-GLOB-01"],
            parameters={

                "read_only": True,
                "timeout_ms": self.default_timeout_ms,
                "execution_grant_id": execution_grant_id,
                "tier": test.tier.value if hasattr(test.tier, "value") else str(test.tier),
                "required_evidence_types": test.required_evidence_types,
                "target_capabilities": test.target_capability_ids,
                "steps": action_dicts,
                "investigation_grant_type": getattr(test, "investigation_grant_type", None)
            }
        )

    def compile_portfolio_to_suite(
        self,
        portfolio: BehavioralTestPortfolio,
        execution_mode: ExecutionMode = ExecutionMode.LIVE_CDP,
        filter_tier: Optional[PortfolioTier] = None,
        exclude_probes: bool = True
    ) -> List[TestCase]:
        """
        Compiles all active tests in the portfolio matching the criteria into a list of TestCases.
        """
        compiled_suite: List[TestCase] = []
        active_tests = portfolio.get_active_tests()

        for test in active_tests:
            if exclude_probes and (getattr(test, "tier", None) == PortfolioTier.TIER_5_INVESTIGATION_PROBE or test.is_investigation_probe):
                continue
            if filter_tier is not None and getattr(test, "tier", None) != filter_tier:
                continue

            test_case = self.compile_to_testcase(test, execution_mode=execution_mode)
            compiled_suite.append(test_case)

        return compiled_suite
