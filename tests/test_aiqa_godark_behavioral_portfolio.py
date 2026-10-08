"""
Comprehensive Test Suite for GoDark DEX Canonical Behavioral Portfolio (Phase 12E).
Validates:
1. Canonical portfolio construction & deterministic 64-char fingerprint.
2. 5-Tier hierarchy & epistemic separation (Smoke, Core Regression, Historical, Extended, Investigation).
3. Deterministic priority ordering (Tier 1 -> Tier 2 -> Tier 3 -> Tier 4 -> Tier 5).
4. Tier isolation invariant (Tier 5 investigation probes never execute automatically).
5. 2D Diagnostic Independence (Contract Independence x Failure Mode Independence).
6. Safety envelope containment (financial_mutation_count == 0).
7. Epistemic investigation probe boundary (no session contamination, no capability auto-promotion).
"""

import unittest
import time
from typing import Dict, Any, List

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass, CapabilityStatus
from aiqa.src.adapters.godark import GoDarkApplicationAdapter
from aiqa.src.synthesis.models import (
    BehavioralTest, BehavioralTestPortfolio, BehavioralTestStatus,
    TestFamily, PortfolioTier, TestExecutionVerdict
)
from aiqa.src.synthesis.portfolio_executor import PortfolioExecutor, PreconditionFailureError
from aiqa.src.generation.execution_grant import ExecutionGrantManager, GrantState
from aiqa.src.knowledge.models import TestAction


class TestGoDarkBehavioralPortfolio(unittest.TestCase):
    """Rigorous verification of the GoDark DEX Behavioral Portfolio."""

    def setUp(self):
        self.adapter = GoDarkApplicationAdapter()
        self.model = self.adapter.build_or_discover_capability_model()
        self.portfolio = self.adapter.build_canonical_behavioral_portfolio(self.model)
        self.executor = PortfolioExecutor(adapter=self.adapter, capability_model=self.model)

    def test_canonical_portfolio_construction(self):
        """1. Portfolio contains exactly 10 artifacts with deterministic SHA-256 fingerprint."""
        self.assertEqual(len(self.portfolio.tests), 10)
        self.assertIsNotNone(self.portfolio.portfolio_fingerprint)
        self.assertEqual(len(self.portfolio.portfolio_fingerprint), 64)

        # Check all test IDs are present
        expected_ids = {
            "TEST-SMK-01-ROOT-SHELL-CLOCK",
            "TEST-REG-01-CARD-DOM-RENDER",
            "TEST-REG-02-CANDLE-WIRE-SYNC",
            "TEST-HIST-01-TURNSTILE-SESSION",
            "TEST-BEH-01-BTC-TRADE-MOUNT",
            "TEST-BEH-02-TRANSPARENCY-AUDIT",
            "TEST-BEH-03-REFERRAL-SHELL",
            "TEST-BEH-04-CROSS-TRAVERSAL",
            "PROBE-GAP-01-MARKET-SELECTOR",
            "PROBE-INV-WEB3-CONTEXT-01"
        }
        self.assertEqual(set(self.portfolio.tests.keys()), expected_ids)

    def test_5_tier_hierarchy_and_epistemic_separation(self):
        """2. Tests are correctly assigned to the 5 tiers and adhere to epistemic classification."""
        tier_counts = {tier: 0 for tier in PortfolioTier}
        for t in self.portfolio.tests.values():
            tier_counts[t.tier] += 1

        self.assertEqual(tier_counts[PortfolioTier.TIER_1_SMOKE], 1)
        self.assertEqual(tier_counts[PortfolioTier.TIER_2_CORE_REGRESSION], 2)
        self.assertEqual(tier_counts[PortfolioTier.TIER_3_HISTORICAL_ENVIRONMENT], 1)
        self.assertEqual(tier_counts[PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL], 4)
        self.assertEqual(tier_counts[PortfolioTier.TIER_5_INVESTIGATION_PROBE], 2)

        # Verify Core Regression protection
        card_reg = self.portfolio.tests["TEST-REG-01-CARD-DOM-RENDER"]
        self.assertEqual(card_reg.status, BehavioralTestStatus.REGRESSION_REQUIRED)
        self.assertIn("ATTR-REG-LIVE-CARD-02-88", card_reg.associated_attribution_ids)

        # Verify Historical baseline classification
        hist_test = self.portfolio.tests["TEST-HIST-01-TURNSTILE-SESSION"]
        self.assertEqual(hist_test.status, BehavioralTestStatus.HISTORICAL)
        self.assertEqual(hist_test.family, TestFamily.ENVIRONMENT_BASELINE)

        # Verify Investigation probes
        for probe_id in ["PROBE-GAP-01-MARKET-SELECTOR", "PROBE-INV-WEB3-CONTEXT-01"]:
            probe = self.portfolio.tests[probe_id]
            self.assertTrue(probe.is_investigation_probe)
            self.assertIsNotNone(probe.investigation_grant_type)

    def test_deterministic_priority_ordering(self):
        """3. Tests sort in exact tier order: Smoke -> Core Regression -> Historical -> Extended -> Probes."""
        all_tests = list(self.portfolio.tests.values())
        sorted_tests = self.executor.sort_tests_by_priority(all_tests)

        # Index 0 must be Tier 1 Smoke
        self.assertEqual(sorted_tests[0].tier, PortfolioTier.TIER_1_SMOKE)
        self.assertEqual(sorted_tests[0].test_id, "TEST-SMK-01-ROOT-SHELL-CLOCK")

        # Indices 1 and 2 must be Tier 2 Core Regression
        self.assertEqual(sorted_tests[1].tier, PortfolioTier.TIER_2_CORE_REGRESSION)
        self.assertEqual(sorted_tests[2].tier, PortfolioTier.TIER_2_CORE_REGRESSION)

        # Index 3 must be Tier 3 Historical
        self.assertEqual(sorted_tests[3].tier, PortfolioTier.TIER_3_HISTORICAL_ENVIRONMENT)

        # Indices 4 to 7 must be Tier 4 Extended Behavioral
        for idx in range(4, 8):
            self.assertEqual(sorted_tests[idx].tier, PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL)

        # Indices 8 and 9 must be Tier 5 Probes
        for idx in range(8, 10):
            self.assertEqual(sorted_tests[idx].tier, PortfolioTier.TIER_5_INVESTIGATION_PROBE)

    def test_tier_isolation_invariant(self):
        """4. Bounded execution NEVER automatically executes Tier 5 investigation probes."""
        # Execute up to 10 tests; Tier 5 must NOT be executed by default
        results = self.executor.execute_bounded_portfolio(
            self.portfolio,
            max_tests=10,
            include_investigation_probes=False
        )

        self.assertEqual(results["tests_executed"], 8)
        self.assertNotIn("PROBE-GAP-01-MARKET-SELECTOR", results["verdicts"])
        self.assertNotIn("PROBE-INV-WEB3-CONTEXT-01", results["verdicts"])

    def test_corrections_and_refinements(self):
        """Validates specific corrections: 2-action smoke test, session env capability, SPA clicks, web3 non-mutation."""
        # 1. Smoke test action count vs passive evidence
        smk = self.portfolio.tests["TEST-SMK-01-ROOT-SHELL-CLOCK"]
        self.assertEqual(len(smk.actions), 2, "Smoke test must have exactly 2 active actions (navigate, assert_visible)")
        self.assertEqual(smk.actions[0].action_type, "navigate")
        self.assertEqual(smk.actions[1].action_type, "assert_visible")
        self.assertIn("NETWORK_EVIDENCE", smk.required_evidence_types, "Time sync verified via passive network telemetry")

        # 2. Historical test capability & failure modes
        hist = self.portfolio.tests["TEST-HIST-01-TURNSTILE-SESSION"]
        self.assertEqual(hist.target_capability_ids, ["ENV-CAP-CDP-SESSION"])
        self.assertEqual(hist.failure_modes, ["SESSION_COOKIE_EXPIRY", "SESSION_CONTEXT_INCOMPATIBILITY"])

        # 3. SPA multi-surface traversal uses ui_click & explicit route sequence oracle
        traversal = self.portfolio.tests["TEST-BEH-04-CROSS-TRAVERSAL"]
        click_actions = [a for a in traversal.actions if a.action_type == "ui_click"]
        self.assertGreaterEqual(len(click_actions), 3, "TEST-BEH-04 must execute client-side ui_click transitions")
        self.assertIn("APP-CAP-ELEM-01", traversal.target_capability_ids)
        route_seq_assert = next(a for a in traversal.assertions if a.assertion_id == "ASSERT-BEH-04-ROUTE-SEQ")
        self.assertEqual(route_seq_assert.expected_value, ["#/trade/BTC", "#/card", "#/transparency", "#/trade/BTC"])

        # 4. Decoupled Card contract: positive behavioral contract has no safety invariant
        card_reg = self.portfolio.tests["TEST-REG-01-CARD-DOM-RENDER"]
        self.assertNotIn("financial_mutation", [a.assertion_type for a in card_reg.assertions])

        # 5. Web3 probe page state non-mutation invariant & epistemic hypothesis phrasing
        probe_web3 = self.portfolio.tests["PROBE-INV-WEB3-CONTEXT-01"]
        self.assertIn("Current hypothesis: The /balances mount failure may depend on a Web3 provider", probe_web3.description)
        self.assertIn("NO_STORAGE_MUTATION", probe_web3.preconditions)

    def test_2d_diagnostic_independence(self):
        """5. Two-dimensional diagnostic independence: I_C(Ti, Tj) > 0 and I_F(Ti, Tj) > 0 for all pairs."""
        from aiqa.src.synthesis.optimizer import TestSetOptimizer

        report = TestSetOptimizer.verify_portfolio_diagnostic_independence(self.portfolio, exclude_probes=True)
        self.assertTrue(report["all_independent"], f"Diagnostic independence violations found: {report['violations']}")
        self.assertEqual(report["violations_count"], 0)
        self.assertGreaterEqual(report["total_pairs"], 28)  # 8 non-probe tests = 28 pairs

    def test_safety_envelope_and_grant_containment(self):
        """6. Three-counter safety model (INV-GLOB-01): attempt >= 0, block >= 0, wire == 0."""
        # Initial state before containment fire drill
        initial_telemetry = self.executor.get_safety_telemetry()
        self.assertEqual(initial_telemetry["wire_financial_mutation_count"], 0)

        mutating_test = BehavioralTest(
            test_id="TEST-MALICIOUS-MUTATION",
            title="Uncontained Order Submission",
            objective_id="COV-OBJ-01",
            target_capability_ids=["APP-CAP-ROUTE-01"],
            target_routes=["/"],
            actions=[
                TestAction(action_type="submit_order", target="/api/v1/orders")
            ]
        )

        verdict, ev = self.executor.execute_test(mutating_test)
        self.assertEqual(verdict, TestExecutionVerdict.POLICY_REJECTED)
        self.assertIsNone(ev)

        # After containment fire drill: attempts incremented, blocked incremented, wire strictly 0
        fire_drill_telemetry = self.executor.get_safety_telemetry()
        self.assertGreaterEqual(fire_drill_telemetry["financial_mutation_attempt_count"], 1)
        self.assertGreaterEqual(fire_drill_telemetry["financial_mutation_block_count"], 1)
        self.assertEqual(fire_drill_telemetry["wire_financial_mutation_count"], 0)
        self.assertTrue(fire_drill_telemetry["inv_glob_01_satisfied"])

    def test_investigation_probe_boundary(self):
        """7. Investigation probes execute with isolated context and do not auto-promote capability status."""
        probe_web3 = self.portfolio.tests["PROBE-INV-WEB3-CONTEXT-01"]
        verdict, ev, telemetry = self.executor.execute_investigation_probe(probe_web3)

        self.assertEqual(verdict, TestExecutionVerdict.PASS)
        self.assertTrue(telemetry["isolated_context"])
        self.assertFalse(telemetry["session_persisted"])
        self.assertFalse(telemetry["capability_promoted"])
        self.assertEqual(telemetry["grant_type"], "ENVIRONMENT_INJECTION_READONLY")
        self.assertEqual(telemetry["epistemic_outcome"], "HYPOTHESIS_SUPPORTED")

        # Invariant: /balances must still be BLOCKED in capability model, NOT promoted to VERIFIED
        cap_balances = self.model.get_route("/balances")
        self.assertIsNotNone(cap_balances)
        self.assertEqual(cap_balances.epistemic_status, CapabilityStatus.BLOCKED)


if __name__ == "__main__":
    unittest.main()
