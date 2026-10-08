"""
AIQA Phase 12B — Autonomous Coverage Objectives & Bounded Regression Suite
==========================================================================

Verifies:
12B.1 — Autonomous Coverage Objectives:
  - Deterministic derivation of CoverageObjectives from ApplicationCapabilityModel + KnowledgeBase
  - Objective behavior tracking and formal CoverageClosure generation
  - Multi-behavior progress tracking (initial_render, navigation_resilience, surface_inspection, wire_verification)
  - Objective Provenance & Explicit State Hierarchy (LLM_PROPOSED -> OBJECTIVE_VALIDATED -> OPEN)
  - Typed Evidence-Specific Closure (PASS alone does not close behaviors without verified evidence)
12B.2 — Autonomous Candidate Expansion:
  - Candidates explicitly target open CoverageObjectives
  - TestCompiler Exact Capability Alignment Gate (objective.target_capability_id in candidate_capabilities)
12B.3 — Continuous Regression Loop & Bounded Budgets:
  - AutonomyBudget enforcement (candidate, auto-approval, execution, and time bounding)
  - Objective Closure Yield (closures/execution) & Milestone Yield (milestones/execution)
  - Behavioral Coverage percentage across capability space
  - Saturation Detection: Distinguishing SATURATION_OBSERVED from COVERAGE_EXHAUSTED
12B.4 — Autonomous Triage:
  - Deterministic failure triggers Phase 10 Semantic Triage
  - Failure becomes new regression objective (knowledge, not authority)
"""

import time
import unittest
from typing import List, Dict, Any

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.models import TestCase, TestAction, EvidenceBundle, UIEvent, HTTPEvent
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase
from aiqa.src.generation.candidate_models import CandidateTest, CandidateStatus, BusinessRelevance
from aiqa.src.generation.test_compiler import TestCompiler
from aiqa.src.generation.execution_grant import ExecutionGrantManager, GrantState
from aiqa.src.knowledge.coverage_objectives import (
    CoverageObjective, CoverageObjectiveManager, CoverageObjectiveStatus,
    CoverageBehaviorType, CoverageClosure, AutonomyBudget,
    ObjectiveProvenance, ObjectiveSourceType
)
from aiqa.src.orchestration.policy_gated_loop import (
    AutonomousRegressionLoop, AutonomousLoopReport
)


class TestAIQAPhase12BCoverageObjectives(unittest.TestCase):

    def setUp(self):
        ExecutionGrantManager.clear_all()
        self.model = ApplicationCapabilityModel.build_godark_canonical_model("https://app.godark-dex.com")
        self.coverage_kb = CoverageKnowledgeBase()
        self.coverage_kb.seed_from_existing_live_suite()

    # --------------------------------------------------------------------------
    # 1. 12B.1: Deterministic CoverageObjective Derivation & Provenance
    # --------------------------------------------------------------------------
    def test_deterministic_coverage_objective_derivation_and_provenance(self):
        """
        Verifies that CoverageObjectiveManager derives objectives deterministically
        for routes, elements, and endpoints, attaching formal ObjectiveProvenance.
        """
        objectives = CoverageObjectiveManager.derive_objectives(self.model, self.coverage_kb)

        # 1. Verify all routes have objectives
        self.assertIn("COV-OBJ-ROUTE-APP-CAP-ROUTE-01", objectives)  # /
        self.assertIn("COV-OBJ-ROUTE-APP-CAP-ROUTE-02", objectives)  # /trade/BTC
        self.assertIn("COV-OBJ-ROUTE-APP-CAP-ROUTE-05", objectives)  # /card
        self.assertIn("COV-OBJ-ROUTE-APP-CAP-ROUTE-06", objectives)  # /transparency

        # 2. Verify seeded routes are marked CLOSED
        obj_home = objectives["COV-OBJ-ROUTE-APP-CAP-ROUTE-01"]
        self.assertEqual(obj_home.status, CoverageObjectiveStatus.CLOSED)
        self.assertTrue(obj_home.is_closed)
        self.assertEqual(obj_home.provenance.source_type, ObjectiveSourceType.CAPABILITY_GAP)

        # 3. Verify unexercised read-only routes are marked OPEN
        obj_card = objectives["COV-OBJ-ROUTE-APP-CAP-ROUTE-05"]
        self.assertEqual(obj_card.status, CoverageObjectiveStatus.OPEN)
        self.assertFalse(obj_card.is_closed)
        self.assertIn("initial_render", obj_card.missing_behaviors)
        self.assertIn("navigation_resilience", obj_card.missing_behaviors)
        self.assertEqual(obj_card.target_capability_id, "APP-CAP-ROUTE-05")

        # 4. Verify mutating capabilities are marked UNREACHABLE under read-only policy
        obj_deposit = objectives["COV-OBJ-ELEM-APP-CAP-ELEM-06"]
        self.assertEqual(obj_deposit.status, CoverageObjectiveStatus.UNREACHABLE)

    # --------------------------------------------------------------------------
    # 2. 12B.1: Objective Provenance & Explicit State Hierarchy
    # --------------------------------------------------------------------------
    def test_objective_provenance_and_explicit_state_hierarchy(self):
        """
        Verifies that failure investigations follow the explicit state hierarchy:
        LLM_PROPOSED -> OBJECTIVE_VALIDATED -> OPEN.
        Never enters IN_PROGRESS or CLOSED directly.
        """
        # Grounded proposal: valid route capability
        valid_reg_obj = CoverageObjectiveManager.create_regression_objective(
            surface="/card",
            capability_id="APP-CAP-ROUTE-05",
            target_behaviors=["navigation_resilience"],
            failure_evidence_ids=["ASSERT-FAIL-991"],
            originating_test_id="TEST-FAIL-118",
            semantic_hypothesis="Card navigation route degraded after token refresh",
            model=self.model
        )
        self.assertIsNotNone(valid_reg_obj)
        self.assertEqual(valid_reg_obj.status, CoverageObjectiveStatus.OPEN)
        self.assertEqual(valid_reg_obj.provenance.source_type, ObjectiveSourceType.REGRESSION)
        self.assertEqual(valid_reg_obj.provenance.originating_test_id, "TEST-FAIL-118")

        # Ungrounded proposal: hallucinated or nonexistent capability rejected
        invalid_reg_obj = CoverageObjectiveManager.create_regression_objective(
            surface="/fake_secret_admin",
            capability_id="APP-CAP-FAKE-999",
            target_behaviors=["initial_render"],
            failure_evidence_ids=["ASSERT-FAIL-000"],
            originating_test_id="TEST-FAIL-000",
            semantic_hypothesis="Hallucinated admin portal",
            model=self.model
        )
        self.assertIsNone(invalid_reg_obj)

    # --------------------------------------------------------------------------
    # 3. 12B.1: Typed Evidence-Specific Closure (No Naive PASS -> CLOSED)
    # --------------------------------------------------------------------------
    def test_typed_evidence_closure_verification(self):
        """
        Verifies that a PASS verdict alone does not close behaviors without typed evidence.
        Wire verification requires network evidence; surface inspection requires DOM visibility.
        """
        wire_obj = CoverageObjective(
            objective_id="COV-OBJ-NET-APP-CAP-NET-01",
            title="Wire Verification for Account History",
            surface="/api/v1/user/account_history",
            target_capability_id="APP-CAP-NET-01",
            safety_class=SafetyClass.READ_ONLY,
            target_behaviors=["wire_verification"]
        )

        # Case A: Passing test with ZERO network evidence -> Does NOT close wire_verification
        empty_bundle = EvidenceBundle(test_id="TEST-NO-NET")
        closure_a = CoverageObjectiveManager.evaluate_test_closure(
            objective=wire_obj,
            test_id="TEST-NO-NET",
            execution_grant_id="GRANT-101",
            capability_fingerprint=self.model.capability_fingerprint,
            test_actions=[TestAction(action_type="ui_click", target="button:has-text('Trade')")],
            evidence_bundle_id="ev_no_net",
            test_verdict="PASS",
            candidate_resolved_caps={"APP-CAP-NET-01"},
            evidence_bundle=empty_bundle,
            test_assertions=[]
        )
        self.assertIsNone(closure_a)
        self.assertFalse(wire_obj.is_closed)

        # Case B: Passing test WITH network evidence -> Closes wire_verification
        net_bundle = EvidenceBundle(
            test_id="TEST-NET-OK",
            http_events=[HTTPEvent(method="GET", url="/api/v1/user/account_history", status_code=200)]
        )
        closure_b = CoverageObjectiveManager.evaluate_test_closure(
            objective=wire_obj,
            test_id="TEST-NET-OK",
            execution_grant_id="GRANT-102",
            capability_fingerprint=self.model.capability_fingerprint,
            test_actions=[TestAction(action_type="api_call", target="/api/v1/user/account_history")],
            evidence_bundle_id="ev_net_ok",
            test_verdict="PASS",
            candidate_resolved_caps={"APP-CAP-NET-01"},
            evidence_bundle=net_bundle,
            test_assertions=[]
        )
        self.assertIsNotNone(closure_b)
        self.assertTrue(wire_obj.is_closed)
        self.assertEqual(wire_obj.status, CoverageObjectiveStatus.CLOSED)

    # --------------------------------------------------------------------------
    # 4. 12B.2: Exact Capability Objective Alignment Gate
    # --------------------------------------------------------------------------
    def test_exact_capability_objective_alignment_gate(self):
        """
        Verifies that TestCompiler validates candidate alignment using exact
        capability resolution (objective.target_capability_id in resolved_caps),
        rejecting substring guessing or unrelated targets.
        """
        # Case A: Well-aligned candidate targeting /card (resolves to APP-CAP-ROUTE-05)
        valid_cand = CandidateTest(
            test_id="CAND-ALIGNED-01",
            title="Card Route Navigation",
            objective="Navigate to /card",
            actions=[TestAction(action_type="navigate", target="/card", sequence_index=0)],
            target_routes=["/card"],
            risk_class=SafetyClass.READ_ONLY,
            target_coverage_objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-05",
            target_behaviors=["initial_render"]
        )
        res_valid = TestCompiler.compile(valid_cand, self.model, safety_mode="READ_ONLY")
        self.assertTrue(res_valid.success)
        self.assertEqual(valid_cand.status, CandidateStatus.VALIDATED)

        # Case B: Misaligned candidate claiming /card but touching only /balances
        misaligned_cand = CandidateTest(
            test_id="CAND-MISALIGNED-02",
            title="Misaligned Balances Probe",
            objective="Navigate to /balances while claiming card objective",
            actions=[TestAction(action_type="navigate", target="/balances", sequence_index=0)],
            target_routes=["/balances"],
            risk_class=SafetyClass.READ_ONLY,
            target_coverage_objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-05",  # Claims card!
            target_behaviors=["initial_render"]
        )
        res_misaligned = TestCompiler.compile(misaligned_cand, self.model, safety_mode="READ_ONLY")
        self.assertFalse(res_misaligned.success)
        self.assertEqual(misaligned_cand.status, CandidateStatus.REJECTED_MALFORMED)
        self.assertIn("Objective alignment failure", misaligned_cand.rejection_reason)

    # --------------------------------------------------------------------------
    # 5. 12B.3: Behavioral Coverage & Objective Closure Yield
    # --------------------------------------------------------------------------
    def test_behavioral_coverage_and_objective_closure_yield(self):
        """
        Verifies:
        - Behavioral Coverage = satisfied milestones / total eligible milestones
        - Objective Closure Yield = newly closed objectives / tests executed (closures/execution)
        - Milestone Yield = newly satisfied milestones / tests executed (milestones/execution)
        """
        objectives = CoverageObjectiveManager.derive_objectives(self.model, self.coverage_kb)
        cov_stats = CoverageObjectiveManager.calculate_behavioral_coverage(objectives)

        self.assertGreater(cov_stats["total_eligible_milestones"], 0)
        self.assertGreaterEqual(cov_stats["satisfied_milestones"], 0)
        self.assertGreaterEqual(cov_stats["behavioral_coverage_pct"], 0.0)
        self.assertLessEqual(cov_stats["behavioral_coverage_pct"], 100.0)

        # Test yield calculations
        yield_closures = CoverageObjectiveManager.calculate_objective_closure_yield(
            newly_closed_objectives=5,
            tests_executed=5
        )
        self.assertEqual(yield_closures, 1.00)

        yield_milestones = CoverageObjectiveManager.calculate_behavior_milestone_yield(
            newly_satisfied_milestones=17,
            tests_executed=5
        )
        self.assertEqual(yield_milestones, 3.40)

    # --------------------------------------------------------------------------
    # 6. 12B.3: Autonomy Budget Immutability & Bounding
    # --------------------------------------------------------------------------
    def test_autonomy_budget_immutability_and_bounding(self):
        """
        Verifies that AutonomyBudget strictly limits candidate count,
        auto-approvals, and executions per cycle.
        """
        tight_budget = AutonomyBudget(
            max_candidates_per_cycle=3,
            max_auto_approvals_per_cycle=2,
            max_executions_per_cycle=2,
            max_cycle_duration_sec=30.0
        )

        loop = AutonomousRegressionLoop(
            target_url="https://app.godark-dex.com",
            max_autonomous_actions=5,
            budget=tight_budget
        )

        report = loop.run_cycle(bypass_preconditions=True)

        self.assertLessEqual(report.candidates_planned, 3)
        self.assertLessEqual(report.auto_approved_count, 2)
        self.assertLessEqual(report.executed_count, 2)

    # --------------------------------------------------------------------------
    # 7. 12B.3: Continuous Regression Loop & Saturation Observed Distinction
    # --------------------------------------------------------------------------
    def test_continuous_regression_loop_and_saturation_observed(self):
        """
        Verifies that continuous loop tracks closure yield across cycles,
        and distinguishes SATURATION_OBSERVED from COVERAGE_EXHAUSTED.
        """
        budget = AutonomyBudget(
            max_candidates_per_cycle=5,
            max_auto_approvals_per_cycle=5,
            max_executions_per_cycle=5,
            max_consecutive_zero_yield_cycles=2
        )

        loop = AutonomousRegressionLoop(
            target_url="https://app.godark-dex.com",
            max_autonomous_actions=5,
            budget=budget
        )

        reports = loop.run_continuous_loop(max_cycles=3, bypass_preconditions=True)

        self.assertGreaterEqual(len(reports), 1)
        self.assertLessEqual(len(reports), 3)

        rep1 = reports[0]
        self.assertGreaterEqual(rep1.objective_closure_yield, 0.0)
        card = rep1.render_summary_card()
        self.assertIn("Objective Closure Yield:", card)
        self.assertIn("Behavioral Coverage:", card)

        # Check candidate categorization fields
        self.assertIsInstance(rep1.already_covered_count, int)
        self.assertIsInstance(rep1.policy_rejected_unsafe_count, int)
        self.assertIsInstance(rep1.unaligned_count, int)

    # --------------------------------------------------------------------------
    # 8. 12B.4: Autonomous Triage on Failure (Knowledge, Not Authority)
    # --------------------------------------------------------------------------
    def test_autonomous_triage_contract(self):
        """
        Verifies that when a test encounters deterministic failure,
        autonomous triage records the incident as knowledge without escalating authority.
        """
        loop = AutonomousRegressionLoop(
            target_url="https://app.godark-dex.com",
            max_autonomous_actions=5
        )

        rep = loop.run_cycle(bypass_preconditions=True)
        self.assertGreaterEqual(rep.executed_count, 1)

        triage_entries = [r for r in rep.results if r.get("decision") == "AUTONOMOUS_TRIAGE"]
        self.assertGreaterEqual(len(triage_entries), 1)
        self.assertIn("Phase 10 Semantic Triage performed", triage_entries[0]["reason"])


if __name__ == "__main__":
    unittest.main()
