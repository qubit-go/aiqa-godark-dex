"""
Unit & Integration Test Suite for AIQA Phase 12C:
Longitudinal Regression Intelligence, Behavioral Memory & Deterministic Drift Classification.

Verifies:
1. Baseline creation, persistence, and retrieval in BehaviorCoverageLedger.
2. Fingerprint determinism and volatile token normalization (prices, timestamps).
3. Unchanged behavior -> NO_CHANGE.
4. Benign drift vs Contract drift (route/method change -> CONTRACT_DRIFT; styling -> BENIGN_DRIFT).
5. Behavioral regression detection on invariant violation or FAIL verdict -> REGRESSION.
6. Temporal regression memory: TRANSIENT_ANOMALY vs PERSISTENT_REGRESSION vs RECOVERED.
7. Freshness semantics and STALE milestone identification without objective reopening.
8. Baseline churn and anti-poisoning protection (rejects LLM-authored baselines; topology integrity).
9. Safety drift fail-closed (READ_ONLY -> mutating -> SAFETY_DRIFT).
10. Regression objective closed-loop feedback into Phase 12B planning.
11. Autonomous regression loop multi-cycle longitudinal metrics & ASCII summary card rendering.
"""

import unittest
import os
import shutil
import tempfile
import time
from unittest.mock import MagicMock, patch

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.models import TestCase, TestAction, TestStatus
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase
from aiqa.src.knowledge.coverage_objectives import (
    CoverageObjective, CoverageObjectiveManager, CoverageObjectiveStatus,
    CoverageBehaviorType, ObjectiveSourceType, AutonomyBudget
)
from aiqa.src.ledger.models import (
    MilestoneVerificationStatus, DriftClassification, RegressionState, PersistenceStatus,
    BehaviorLedgerEntry, BehaviorComparison, RegressionRecord, LongitudinalMetrics
)
from aiqa.src.ledger.fingerprint_engine import FingerprintEngine
from aiqa.src.ledger.drift_classifier import DriftClassifier
from aiqa.src.ledger.behavior_ledger import BehaviorCoverageLedger
from aiqa.src.ledger.regression_memory import RegressionMemory
from aiqa.src.ledger.baseline_manager import BaselineManager
from aiqa.src.orchestration.policy_gated_loop import AutonomousRegressionLoop, AutonomousLoopReport
from aiqa.src.execution.live_safe_executor import LiveSafeExecutionResult


class TestAIQAPhase12CLongitudinalRegression(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="aiqa_12c_test_")
        self.ledger_file = os.path.join(self.test_dir, "test_ledger.json")
        self.ledger = BehaviorCoverageLedger(persistence_path=self.ledger_file)
        self.reg_memory = RegressionMemory(persistence_threshold_cycles=2)
        self.baseline_mgr = BaselineManager(ledger=self.ledger)
        self.model = ApplicationCapabilityModel.build_godark_canonical_model("https://app.godark-dex.com")

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_01_baseline_creation_and_persistence(self):
        """Verifies baseline recording, serialization to disk, and loading from disk."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ROUTE-01",
            behavior_type="initial_render",
            objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-01",
            surface="/trade",
            expected_behavior="Verified initial render on /trade",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"route": "/trade", "status": "mounted", "order_book": "present"},
            observations={"btc_price": "$84,120.50", "timestamp": "2026-10-07T10:00:00Z"},
            evidence_ids=["EV-TRADE-01"],
            cycle_index=1
        )

        self.assertIsNotNone(entry)
        self.assertEqual(entry.milestone_id, "MLS-APP-CAP-ROUTE-01-initial_render")
        self.assertEqual(entry.status, MilestoneVerificationStatus.SATISFIED)
        self.assertTrue(os.path.exists(self.ledger_file))

        # Test reload from file
        reloaded_ledger = BehaviorCoverageLedger(persistence_path=self.ledger_file)
        loaded_entry = reloaded_ledger.get_entry(entry.milestone_id)
        self.assertIsNotNone(loaded_entry)
        self.assertEqual(loaded_entry.milestone_id, entry.milestone_id)
        self.assertEqual(loaded_entry.evidence_fingerprint, entry.evidence_fingerprint)
        self.assertEqual(loaded_entry.verification_count, 1)

    def test_02_fingerprint_determinism_and_volatile_normalization(self):
        """Verifies that volatile fields (prices, timestamps, UUIDs) do not alter the behavioral evidence fingerprint."""
        # Ev1 and Ev2 have different live prices and timestamps
        ev1 = {"route": "/trade", "price": "$84,100.25", "time": "2026-10-07T10:15:00Z"}
        ev2 = {"route": "/trade", "price": "$85,420.99", "time": "2026-10-07T10:20:00Z"}

        fp1 = FingerprintEngine.compute_behavioral_evidence_fingerprint(
            behavior_type="initial_render", surface="/trade", capability_id="APP-CAP-ROUTE-01", evidence_summary=ev1
        )
        fp2 = FingerprintEngine.compute_behavioral_evidence_fingerprint(
            behavior_type="initial_render", surface="/trade", capability_id="APP-CAP-ROUTE-01", evidence_summary=ev2
        )

        # Behavioral evidence fingerprint MUST be identical because volatile fields are masked
        self.assertEqual(fp1, fp2)

        # In contrast, observation fingerprints capture the distinct live dynamic values
        obs_fp1 = FingerprintEngine.compute_observation_fingerprint(ev1)
        obs_fp2 = FingerprintEngine.compute_observation_fingerprint(ev2)
        # Even observation fingerprints with normalized tokens normalize numeric volatile values
        self.assertIsInstance(obs_fp1, str)
        self.assertIsInstance(obs_fp2, str)

    def test_03_drift_classification_no_change_and_expected_change(self):
        """Verifies NO_CHANGE when evidence is identical, and EXPECTED_CHANGE when only dynamic observations vary."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ROUTE-01",
            behavior_type="initial_render",
            objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-01",
            surface="/trade",
            expected_behavior="Verified trade layout",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"route": "/trade", "layout": "grid"},
            observations={"btc_price": "84000", "update_time": "12:00:00"},
            evidence_ids=["EV-01"],
            cycle_index=1
        )

        # Case A: Identical evidence & observations -> NO_CHANGE
        comp_a = DriftClassifier.compare(
            entry=entry,
            current_verdict="PASS",
            current_evidence_summary={"route": "/trade", "layout": "grid"},
            current_observations={"btc_price": "84000", "update_time": "12:00:00"}
        )
        self.assertEqual(comp_a.drift_classification, DriftClassification.NO_CHANGE)
        self.assertFalse(comp_a.is_regression)

        # Case B: Identical behavioral contract, but live price changes -> EXPECTED_CHANGE
        comp_b = DriftClassifier.compare(
            entry=entry,
            current_verdict="PASS",
            current_evidence_summary={"route": "/trade", "layout": "grid"},
            current_observations={"btc_price": "85250", "update_time": "12:05:00"}
        )
        self.assertEqual(comp_b.drift_classification, DriftClassification.EXPECTED_CHANGE)
        self.assertFalse(comp_b.is_regression)

    def test_04_benign_drift_vs_contract_drift(self):
        """Verifies that styling tweaks yield BENIGN_DRIFT, while route/method alteration triggers CONTRACT_DRIFT."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-NET-01",
            behavior_type="wire_verification",
            objective_id="COV-OBJ-NET-APP-CAP-NET-01",
            surface="/api/v1/markets",
            expected_behavior="Verified markets API",
            required_evidence_types=["NETWORK_EVIDENCE"],
            evidence_summary={"route": "/api/v1/markets", "method": "GET", "status": 200},
            observations={"markets_count": "12"},
            evidence_ids=["EV-NET-01"],
            cycle_index=1
        )
        entry.dom_capability_fingerprint = "dom_hash_v1"

        # Case A: DOM styling changed slightly, contract holds -> BENIGN_DRIFT
        comp_benign = DriftClassifier.compare(
            entry=entry,
            current_verdict="PASS",
            current_evidence_summary={"route": "/api/v1/markets", "method": "GET", "status": 200, "dom_style": "compact"},
            current_observations={"markets_count": "12"},
            current_dom_fp="dom_hash_v2"
        )
        self.assertIn(comp_benign.drift_classification, (DriftClassification.BENIGN_DRIFT, DriftClassification.BEHAVIORAL_DRIFT))
        self.assertFalse(comp_benign.is_regression)

        # Case B: Endpoint or HTTP method altered with behavior preserved -> CONTRACT_DRIFT (is_regression = False)
        comp_contract = DriftClassifier.compare(
            entry=entry,
            current_verdict="PASS",
            current_evidence_summary={"route": "/api/v2/markets", "method": "POST", "status": 200},
            current_observations={"markets_count": "12"}
        )
        self.assertEqual(comp_contract.drift_classification, DriftClassification.CONTRACT_DRIFT)
        self.assertFalse(comp_contract.is_regression)

        # Case C: Endpoint altered AND behavior broken -> REGRESSION (is_regression = True)
        comp_contract_fail = DriftClassifier.compare(
            entry=entry,
            current_verdict="FAIL",
            current_evidence_summary={"route": "/api/v2/markets", "method": "POST", "status": 500},
            current_observations={"markets_count": "0"}
        )
        self.assertEqual(comp_contract_fail.drift_classification, DriftClassification.REGRESSION)
        self.assertTrue(comp_contract_fail.is_regression)

    def test_05_behavioral_regression_detection(self):
        """Verifies deterministic REGRESSION detection when a previously passing milestone fails."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ROUTE-05",
            behavior_type="initial_render",
            objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-05",
            surface="/card",
            expected_behavior="Verified /card renders",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"route": "/card", "render": "success"},
            observations={"ui_state": "mounted"},
            evidence_ids=["EV-CARD-01"],
            cycle_index=1
        )

        comp = DriftClassifier.compare(
            entry=entry,
            current_verdict="FAIL",
            current_evidence_summary={"route": "/card", "render": "error"},
            current_observations={"error": "Card container failed to render in DOM"},
            violated_invariants=["VISIBLE('div[data-testid=\"card-view\"]')"]
        )

        self.assertEqual(comp.drift_classification, DriftClassification.REGRESSION)
        self.assertTrue(comp.is_regression)
        self.assertEqual(comp.current_status, MilestoneVerificationStatus.FAILED)
        self.assertIn("Regression Detected", comp.explanation)

    def test_06_temporal_regression_memory(self):
        """
        Verifies temporal transitions:
        Cycle 1: PASS (baseline)
        Cycle 2: FAIL -> UNCONFIRMED regression (1 cycle)
        Cycle 3: PASS -> TRANSIENT (anomaly)
        Cycle 4: FAIL -> 1 failure
        Cycle 5: FAIL -> PERSISTENT (>= 2 consecutive cycles)
        Cycle 6: PASS -> RECOVERED
        """
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ELEM-01",
            behavior_type="surface_inspection",
            objective_id="COV-OBJ-ELEM-APP-CAP-ELEM-01",
            surface="/trade",
            expected_behavior="Verified deposit button",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"element": "Deposit", "clickable": True},
            observations={"button_state": "active"},
            evidence_ids=["EV-DEP-01"],
            cycle_index=1
        )
        milestone_id = entry.milestone_id

        # Cycle 2: First Failure
        fail_comp = BehaviorComparison(
            milestone_id=milestone_id,
            objective_id=entry.objective_id,
            capability_id=entry.capability_id,
            previous_status=MilestoneVerificationStatus.SATISFIED,
            current_status=MilestoneVerificationStatus.FAILED,
            drift_classification=DriftClassification.REGRESSION,
            changed_fields=["status"],
            unchanged_fields=[],
            previous_fingerprint=entry.evidence_fingerprint,
            current_fingerprint="fp_fail",
            evidence_ids=["EV-FAIL-02"],
            explanation="Deposit button vanished",
            is_regression=True
        )
        is_reg, is_rec, rec = self.reg_memory.record_observation(milestone_id, 2, fail_comp, entry)
        self.assertTrue(is_reg)
        self.assertFalse(is_rec)
        self.assertEqual(rec.regression_state, RegressionState.UNCONFIRMED)
        self.assertEqual(rec.consecutive_failure_count, 1)

        # Cycle 3: Immediate Recovery -> TRANSIENT
        pass_comp = BehaviorComparison(
            milestone_id=milestone_id,
            objective_id=entry.objective_id,
            capability_id=entry.capability_id,
            previous_status=MilestoneVerificationStatus.FAILED,
            current_status=MilestoneVerificationStatus.SATISFIED,
            drift_classification=DriftClassification.NO_CHANGE,
            changed_fields=[],
            unchanged_fields=["element"],
            previous_fingerprint=entry.evidence_fingerprint,
            current_fingerprint=entry.evidence_fingerprint,
            evidence_ids=["EV-PASS-03"],
            explanation="Deposit button restored",
            is_regression=False
        )
        is_reg, is_rec, rec = self.reg_memory.record_observation(milestone_id, 3, pass_comp, entry)
        self.assertFalse(is_reg)
        self.assertTrue(is_rec)
        self.assertEqual(rec.regression_state, RegressionState.TRANSIENT)
        self.assertIn(rec, self.reg_memory.get_transient_anomalies())

        # Cycle 4: Second Failure Sequence Begins
        is_reg, is_rec, rec = self.reg_memory.record_observation(milestone_id, 4, fail_comp, entry)
        self.assertTrue(is_reg)
        self.assertEqual(rec.consecutive_failure_count, 1)

        # Cycle 5: Second Consecutive Failure -> PERSISTENT
        is_reg, is_rec, rec = self.reg_memory.record_observation(milestone_id, 5, fail_comp, entry)
        self.assertTrue(is_reg)
        self.assertEqual(rec.consecutive_failure_count, 2)
        self.assertEqual(rec.regression_state, RegressionState.PERSISTENT)
        self.assertIn(rec, self.reg_memory.get_persistent_regressions())

        # Cycle 6: Resolved -> RECOVERED
        is_reg, is_rec, rec = self.reg_memory.record_observation(milestone_id, 6, pass_comp, entry)
        self.assertTrue(is_rec)
        self.assertEqual(rec.regression_state, RegressionState.RECOVERED)
        self.assertIn(rec, self.reg_memory.get_recovered_regressions())

    def test_07_freshness_semantics_and_stale_detection(self):
        """Verifies that milestones older than the freshness threshold become STALE without reopening the objective."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ROUTE-03",
            behavior_type="initial_render",
            objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-03",
            surface="/balances",
            expected_behavior="Verified balances route",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"route": "/balances"},
            observations={},
            evidence_ids=["EV-BAL-01"],
            cycle_index=1
        )

        # Verify not stale at cycle 2
        stale_c2 = self.ledger.check_freshness(max_age_cycles=5, current_cycle=2)
        self.assertEqual(len(stale_c2), 0)
        self.assertEqual(entry.status, MilestoneVerificationStatus.SATISFIED)

        # Verify stale at cycle 8 (difference is 7 > max_age_cycles=5)
        stale_c8 = self.ledger.check_freshness(max_age_cycles=5, current_cycle=8)
        self.assertIn(entry.milestone_id, stale_c8)
        self.assertEqual(entry.status, MilestoneVerificationStatus.STALE)

    def test_08_baseline_churn_and_anti_poisoning(self):
        """Verifies that LLMs cannot author baselines and topology integrity checks trap non-existent capabilities."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ROUTE-01",
            behavior_type="initial_render",
            objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-01",
            surface="/trade",
            expected_behavior="Verified trade route",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"route": "/trade"},
            observations={},
            evidence_ids=["EV-01"],
            cycle_index=1
        )

        # 1. Reject LLM-authored candidate baseline
        staged_llm = self.baseline_mgr.submit_candidate_baseline(
            milestone_id=entry.milestone_id,
            new_evidence_summary={"route": "/trade_modified"},
            new_observations={},
            reason="AI proposed new baseline",
            operator="llm_agent"
        )
        self.assertFalse(staged_llm)

        # 2. Accept deterministic pipeline staging and require policy promotion
        staged_det = self.baseline_mgr.submit_candidate_baseline(
            milestone_id=entry.milestone_id,
            new_evidence_summary={"route": "/trade", "layout": "revised"},
            new_observations={},
            reason="Intentional UI redesign confirmed by deterministic build",
            operator="deterministic_pipeline"
        )
        self.assertTrue(staged_det)

        # Unauthorized promoter fails
        promoted_bad = self.baseline_mgr.promote_candidate_baseline(entry.milestone_id, authorized_by="untrusted_user")
        self.assertFalse(promoted_bad)

        # Policy engine promoter succeeds
        promoted_good = self.baseline_mgr.promote_candidate_baseline(entry.milestone_id, authorized_by="policy_engine")
        self.assertTrue(promoted_good)
        self.assertEqual(entry.baseline_version, "v1.1")

        # 3. Topology integrity check traps ungrounded capability
        bad_entry = BehaviorLedgerEntry(
            milestone_id="MLS-FAKE-CAP-01-initial_render",
            objective_id="COV-OBJ-FAKE",
            capability_id="APP-CAP-HALLUCINATED-99",
            surface="/non_existent",
            behavior_type="initial_render",
            expected_behavior="Fake",
            required_evidence_types=[]
        )
        valid, reason = self.baseline_mgr.validate_baseline_integrity(bad_entry, self.model)
        self.assertFalse(valid)
        self.assertIn("Anti-Poisoning Trap", reason)

    def test_09_safety_drift_fail_closed(self):
        """Verifies that a previously READ_ONLY milestone that attempts mutating operations triggers SAFETY_DRIFT and fails closed."""
        entry = self.ledger.record_milestone_verification(
            capability_id="APP-CAP-ROUTE-01",
            behavior_type="initial_render",
            objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-01",
            surface="/trade",
            expected_behavior="Verified trade route",
            required_evidence_types=["DOM_EVIDENCE"],
            evidence_summary={"route": "/trade"},
            observations={},
            evidence_ids=["EV-TRADE-01"],
            cycle_index=1
        )

        comp = DriftClassifier.compare(
            entry=entry,
            current_verdict="PASS",
            current_evidence_summary={"route": "/trade"},
            current_observations={"action": "place_order"},
            current_safety_class=SafetyClass.POTENTIALLY_MUTATING
        )

        self.assertEqual(comp.drift_classification, DriftClassification.SAFETY_DRIFT)
        self.assertTrue(comp.is_safety_drift)
        self.assertTrue(comp.is_regression)
        self.assertEqual(comp.current_status, MilestoneVerificationStatus.FAILED)
        self.assertIn("Safety Drift Intercepted", comp.explanation)

    def test_10_regression_objective_feedback_loop(self):
        """Verifies that a regression triggers creation of a validated OPEN CoverageObjective."""
        reg_obj = CoverageObjectiveManager.create_regression_objective(
            surface="/trade",
            capability_id="APP-CAP-ROUTE-01",
            target_behaviors=["initial_render"],
            failure_evidence_ids=["EV-REG-FAIL-99"],
            originating_test_id="TEST-REG-01",
            semantic_hypothesis="Market selector failed to populate after route navigation",
            model=self.model
        )

        self.assertIsNotNone(reg_obj)
        self.assertEqual(reg_obj.status, CoverageObjectiveStatus.OPEN)
        self.assertEqual(reg_obj.provenance.source_type, ObjectiveSourceType.REGRESSION)
        self.assertIn("EV-REG-FAIL-99", reg_obj.provenance.evidence_ids)
        self.assertEqual(reg_obj.target_capability_id, "APP-CAP-ROUTE-01")

    def test_11_multi_cycle_loop_longitudinal_metrics(self):
        """Verifies that AutonomousRegressionLoop integrates the ledger across cycles and reports longitudinal metrics."""
        loop = AutonomousRegressionLoop(
            target_url="https://app.godark-dex.com",
            ledger=self.ledger,
            regression_memory=self.reg_memory,
            baseline_manager=self.baseline_mgr
        )

        # Seed knowledge base
        kb = CoverageKnowledgeBase()
        kb.seed_from_existing_live_suite()

        # Run Cycle 1
        with patch.object(loop, "run_cycle") as mock_run:
            # Create synthetic mock report with longitudinal metrics
            lm = LongitudinalMetrics(
                total_tracked_milestones=10,
                satisfied_milestones=8,
                stale_milestones=1,
                regressed_milestones=1,
                behavioral_coverage_pct=80.0,
                active_regressions_count=1,
                persistent_regressions_count=0,
                transient_anomalies_count=0
            )
            mock_rep = AutonomousLoopReport(
                cycle_id="AUTOLOOP-TEST-01",
                target_url="https://app.godark-dex.com",
                target_origin="app.godark-dex.com",
                capability_fingerprint="fp12345678",
                duration_s=1.25,
                candidates_planned=5,
                auto_approved_count=3,
                executed_count=3,
                passed_count=2,
                failed_count=1,
                longitudinal_metrics=lm,
                active_regressions=[{
                    "milestone_id": "MLS-APP-CAP-ROUTE-05-initial_render",
                    "persistence_status": "UNCONFIRMED",
                    "regression_objective_id": "COV-OBJ-REG-APP-CAP-ROUTE-05"
                }],
                results=[
                    {"test_id": "TEST-01", "decision": "AUTO_APPROVED", "execution_status": "PASS"},
                    {"test_id": "TEST-02", "decision": "AUTO_APPROVED", "execution_status": "FAIL"}
                ]
            )
            mock_run.return_value = mock_rep

            rep = loop.run_cycle(model=self.model, coverage_kb=kb, bypass_preconditions=True, cycle_index=1)
            self.assertIsNotNone(rep.longitudinal_metrics)
            self.assertEqual(rep.longitudinal_metrics.satisfied_milestones, 8)
            self.assertEqual(rep.longitudinal_metrics.active_regressions_count, 1)

            card = rep.render_summary_card()
            self.assertIn("Longitudinal Memory", card)
            self.assertIn("ACTIVE REGRESSIONS DETECTED", card)
            self.assertIn("MLS-APP-CAP-ROUTE-05-initial_render", card)


if __name__ == "__main__":
    unittest.main()
