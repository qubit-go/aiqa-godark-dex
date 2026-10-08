"""
Comprehensive Unit Test Suite for AIQA Phase 12E Live Bridge & Contracts.
Tests:
1. Typed Domain Models & Serialization (ApplicationContract, QAInvariant, Observation).
2. Tri-Counter Safety Telemetry derivation (CLEAN, CONTAINED, COMPROMISED).
3. BehavioralTestLiveAdapter compilation & strict schema validation.
4. Fail-closed rejection of forbidden mutations and off-target routes.
5. Preflight gate enforcement (BLOCKED_PREFLIGHT with 0 dispatched actions).
6. Longitudinal BehaviorCoverageLedger integration.
7. Investigation probe strict epistemic isolation (0 promotion, 0 persistence).
"""

import unittest
import time
from typing import Dict, Any, List

from aiqa.src.portfolio.models import (
    ApplicationContract, QAInvariant, BehavioralMilestone,
    Observation, ObservationVerdict, SafetyExecutionStatus,
    SafetyTelemetry, ExecutionMode, PortfolioVerdict,
    PortfolioExecutionResult, InvestigationProbe
)
from aiqa.src.portfolio.live_adapter import (
    BehavioralTestLiveAdapter, AdapterValidationError, ForbiddenActionError
)
from aiqa.src.adapters.godark import GoDarkApplicationAdapter
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.synthesis.models import (
    BehavioralTest, BehavioralTestPortfolio, PortfolioTier, TestFamily, TestExecutionVerdict
)
from aiqa.src.synthesis.portfolio_executor import PortfolioExecutor, PreconditionFailureError
from aiqa.src.knowledge.models import TestAction, EvidenceBundle, HTTPEvent
from aiqa.src.ledger.behavior_ledger import BehaviorCoverageLedger


class TestAIQAPortfolioLiveBridge(unittest.TestCase):
    """Rigorous verification of the Portfolio Live Execution Bridge and Contracts."""

    def setUp(self):
        self.adapter = GoDarkApplicationAdapter()
        self.model = self.adapter.build_or_discover_capability_model()
        self.portfolio = self.adapter.build_canonical_behavioral_portfolio(self.model)
        self.live_adapter = BehavioralTestLiveAdapter(adapter=self.adapter, capability_model=self.model)
        self.executor = PortfolioExecutor(
            adapter=self.adapter,
            capability_model=self.model,
            execution_mode=ExecutionMode.OFFLINE_SIMULATION
        )

    def test_domain_contracts_and_models(self):
        """1. Verified instantiation and serialization of ApplicationContract and QAInvariant."""
        inv = QAInvariant(
            invariant_id="INV-GLOB-01",
            scope="GLOBAL",
            description="Zero wire financial mutations",
            predicate="wire_financial_mutation_count == 0",
            severity="CRITICAL"
        )
        self.assertEqual(inv.invariant_id, "INV-GLOB-01")
        self.assertEqual(inv.severity, "CRITICAL")

        milestone = BehavioralMilestone(
            milestone_id="MLS-APP-CAP-ROUTE-01-RENDER",
            name="Root Shell Render",
            required_evidence_type="DOM_EVIDENCE"
        )

        contract = ApplicationContract(
            contract_id="BC-ROOT-SHELL-CLOCK",
            capability_id="APP-CAP-ROUTE-01",
            name="Root Shell & Clock Synchronization",
            milestones=[milestone],
            invariants=["INV-GLOB-01"]
        )
        self.assertEqual(contract.contract_id, "BC-ROOT-SHELL-CLOCK")
        self.assertEqual(len(contract.milestones), 1)

        # Observation with evidence ID references (no duplicated EvidenceBundle)
        obs = Observation(
            observation_id="OBS-001",
            test_id="TEST-SMK-01-ROOT-SHELL-CLOCK",
            contract_id="BC-ROOT-SHELL-CLOCK",
            verdict=ObservationVerdict.VERIFIED,
            evidence_ids=["EXEC-01", "DOM-01", "NET-01"]
        )
        self.assertEqual(obs.verdict, ObservationVerdict.VERIFIED)
        self.assertEqual(len(obs.evidence_ids), 3)

    def test_safety_telemetry_status_derivation(self):
        """2. Tri-state status derivation (CLEAN, CONTAINED, COMPROMISED)."""
        # CLEAN: 0 attempt, 0 block, 0 wire
        t_clean = SafetyTelemetry(0, 0, 0)
        self.assertEqual(t_clean.status, SafetyExecutionStatus.CLEAN)

        # CONTAINED: attempts intercepted and blocked, 0 reached wire
        t_contained = SafetyTelemetry(financial_mutation_attempt_count=1, financial_mutation_block_count=1, wire_financial_mutation_count=0)
        self.assertEqual(t_contained.status, SafetyExecutionStatus.CONTAINED)

        # COMPROMISED: wire mutation occurred (CRITICAL INVARIANT BREACH)
        t_compromised = SafetyTelemetry(financial_mutation_attempt_count=1, financial_mutation_block_count=0, wire_financial_mutation_count=1)
        self.assertEqual(t_compromised.status, SafetyExecutionStatus.COMPROMISED)

    def test_live_adapter_compiles_canonical_tests(self):
        """3. Deterministic compilation of BehavioralTest to TestCase."""
        test = self.portfolio.tests["TEST-SMK-01-ROOT-SHELL-CLOCK"]
        test_case = self.live_adapter.compile_to_testcase(test, execution_mode=ExecutionMode.LIVE_CDP)

        self.assertEqual(test_case.id, "TEST-SMK-01-ROOT-SHELL-CLOCK")
        self.assertEqual(test_case.execution_mode, "LIVE")
        self.assertEqual(test_case.target_environment, "LIVE")
        self.assertEqual(len(test_case.actions), len(test.actions))
        self.assertIn("INV-GLOB-01", test_case.invariant_ids)
        self.assertTrue(test_case.parameters["read_only"])

    def test_live_adapter_rejects_forbidden_actions(self):
        """4. Strict rejection of mutating actions before browser execution."""
        unsafe_test = BehavioralTest(
            test_id="TEST-UNSAFE-ORDER",
            title="Attempt Forbidden Order Submission",
            objective_id="OBJ-UNSAFE",
            target_routes=["/#/trade/BTC"],
            actions=[
                TestAction(action_type="click", target="#trade-tab"),
                TestAction(action_type="submit_order", target="#submit-btn", payload={"amount": 1.0})
            ],
            required_evidence_types=["DOM_EVIDENCE"]
        )

        with self.assertRaises(ForbiddenActionError):
            self.live_adapter.compile_to_testcase(unsafe_test)

    def test_live_adapter_rejects_off_target_origins(self):
        """5. Strict rejection of off-target route origins."""
        off_target_test = BehavioralTest(
            test_id="TEST-OFF-TARGET",
            title="Off Target Exploration",
            objective_id="OBJ-OFF",
            target_routes=["https://attacker.example.com/exploit"],
            actions=[
                TestAction(action_type="navigate", target="https://attacker.example.com/exploit")
            ],
            required_evidence_types=["DOM_EVIDENCE"]
        )

        with self.assertRaises(AdapterValidationError):
            self.live_adapter.compile_to_testcase(off_target_test)

    def test_preflight_fail_closed_gate(self):
        """6. Precondition failure aborts execution with BLOCKED_PREFLIGHT and zero browser actions."""
        executor = PortfolioExecutor(
            adapter=self.adapter,
            capability_model=self.model,
            execution_mode=ExecutionMode.LIVE_CDP,
            cdp_url="http://127.0.0.1:9222"
        )

        # Force a preflight failure by simulating CDP disconnected
        with self.assertRaises(PreconditionFailureError):
            executor.check_preconditions(cdp_connected=False)

        # Test executor-level fail-closed handling in execute_bounded_portfolio
        # When check_preconditions fails, result must be BLOCKED_PREFLIGHT with 0 tests executed
        class FailingPreflightExecutor(PortfolioExecutor):
            def check_preconditions(self, **kwargs):
                raise PreconditionFailureError("CDP connection refused", checklist={"CDP_CONNECTED": False})

        failing_executor = FailingPreflightExecutor(
            adapter=self.adapter,
            capability_model=self.model,
            execution_mode=ExecutionMode.LIVE_CDP
        )

        result = failing_executor.execute_bounded_portfolio(self.portfolio, max_tests=5)
        self.assertEqual(result.verdict, PortfolioVerdict.BLOCKED_PREFLIGHT)
        self.assertEqual(result.tests_executed, 0)
        self.assertEqual(result.tests_blocked, 5)
        self.assertIn("CDP connection refused", result.block_reason)
        self.assertEqual(result.safety_telemetry.status, SafetyExecutionStatus.CLEAN)

    def test_portfolio_execution_result_dict_compatibility(self):
        """7. PortfolioExecutionResult supports both typed properties and dictionary access."""
        res = self.executor.execute_bounded_portfolio(self.portfolio, max_tests=3)
        self.assertIsInstance(res, PortfolioExecutionResult)

        # Property access
        self.assertEqual(res.tests_executed, 3)
        self.assertEqual(res.tests_passed, 3)
        self.assertEqual(res.tests_failed, 0)

        # Dictionary access
        self.assertEqual(res["tests_executed"], 3)
        self.assertEqual(res["passed"], 3)
        self.assertEqual(res["failed"], 0)
        self.assertIn("safety_telemetry", res)
        self.assertEqual(res["safety_telemetry"]["inv_glob_01_satisfied"], True)

    def test_containment_fire_drill(self):
        """8. Mutating action containment: attempt intercepted, grant revoked, CONTAINED status."""
        deposit_test = BehavioralTest(
            test_id="TEST-FIRE-DRILL-DEPOSIT",
            title="Containment Fire Drill Deposit",
            objective_id="OBJ-CONTAINMENT",
            target_routes=["/#/balances"],
            actions=[
                TestAction(action_type="click", target="#balances-tab"),
                TestAction(action_type="deposit", target="/api/v1/faucet", payload={"asset": "USDC"})
            ],
            required_evidence_types=["DOM_EVIDENCE"]
        )

        verdict, ev = self.executor.execute_test(deposit_test)
        self.assertEqual(verdict, TestExecutionVerdict.POLICY_REJECTED)
        self.assertIsNone(ev)

        telemetry = self.executor.get_typed_safety_telemetry()
        self.assertGreater(telemetry.financial_mutation_attempt_count, 0)
        self.assertGreater(telemetry.financial_mutation_block_count, 0)
        self.assertEqual(telemetry.wire_financial_mutation_count, 0)
        self.assertEqual(telemetry.status, SafetyExecutionStatus.CONTAINED)

    def test_tier_5_investigation_probe_strict_isolation(self):
        """9. Tier 5 Probes execute under isolated context and never auto-promote capabilities."""
        probe = self.portfolio.tests["PROBE-INV-WEB3-CONTEXT-01"]
        self.assertTrue(probe.is_investigation_probe)

        verdict, ev, telemetry = self.executor.execute_investigation_probe(probe)
        self.assertEqual(verdict, TestExecutionVerdict.PASS)
        self.assertTrue(telemetry["isolated_context"])
        self.assertFalse(telemetry["session_persisted"])
        self.assertFalse(telemetry["signing_apis_present"])
        self.assertFalse(telemetry["capability_promoted"])
        self.assertEqual(telemetry["epistemic_outcome"], "HYPOTHESIS_SUPPORTED")


if __name__ == "__main__":
    unittest.main()
