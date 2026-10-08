"""
Unit Tests for AIQA Phase 11: Evidence-Guided Test Planning & Generation.
Covers:
11A: Application Capability Model (structured observed facts)
11B: Historical Test / Coverage Knowledge Base (gap identification)
11C: Candidate Test Schema & Evidence-Backed Rationale
11D: Deterministic Test Compiler (schema, capability, safety validation)
11E: Novelty & Deduplication Engine (fingerprinting, similarity, duplicate filtering)
11F: Risk/Value Scoring, Policy Gate & Lifecycle (GENERATED -> VALIDATED -> POLICY_APPROVED -> EXECUTABLE)
"""

import unittest

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase, CoverageGap
from aiqa.src.generation.candidate_models import (
    CandidateTest, CandidateAssertion, CandidateStatus, BusinessRelevance
)
from aiqa.src.generation.candidate_planner import CandidateTestPlanner
from aiqa.src.generation.test_compiler import TestCompiler
from aiqa.src.generation.novelty_engine import NoveltyEngine
from aiqa.src.generation.candidate_ranker import CandidateRanker, CandidatePlanningReport


class TestAIQAPhase11TestPlanning(unittest.TestCase):

    def setUp(self):
        # 11A: Observed Capability Model
        self.model = ApplicationCapabilityModel.build_godark_canonical_model("https://app.godark-dex.com")
        
        # 11B: Coverage Knowledge Base with historical live tests
        self.coverage_kb = CoverageKnowledgeBase()
        self.coverage_kb.seed_from_existing_live_suite()

    # --------------------------------------------------------------------------
    # 11A: Application Capability Model Tests
    # --------------------------------------------------------------------------
    def test_11a_capability_model_grounding(self):
        """Verifies ApplicationCapabilityModel reflects observed reality with reference IDs."""
        self.assertIn("/trade/BTC", self.model.routes)
        self.assertIn("/card", self.model.routes)
        self.assertIn("/transparency", self.model.routes)

        # Check reference IDs attached
        btc_route = self.model.routes["/trade/BTC"]
        self.assertEqual(btc_route.reference_id, "APP-CAP-ROUTE-02")
        self.assertEqual(btc_route.safety_class, SafetyClass.READ_ONLY)

        # Check observed interactive controls
        card_btn = self.model.get_element("button:has-text('Card')")
        self.assertIsNotNone(card_btn)
        self.assertEqual(card_btn.reference_id, "APP-CAP-ELEM-03")

        deposit_btn = self.model.get_element("button:has-text('Deposit')")
        self.assertIsNotNone(deposit_btn)
        self.assertEqual(deposit_btn.safety_class, SafetyClass.POTENTIALLY_MUTATING)

        # Verify prompt context format
        context = self.model.to_prompt_context()
        self.assertIn("APPLICATION CAPABILITY MODEL", context)
        self.assertIn("[APP-CAP-ROUTE-01]", context)
        self.assertIn("[APP-CAP-ELEM-06]", context)

    # --------------------------------------------------------------------------
    # 11B: Historical Coverage Knowledge Base Tests
    # --------------------------------------------------------------------------
    def test_11b_coverage_gap_identification(self):
        """Verifies CoverageKnowledgeBase identifies verified gaps (e.g. /card, /transparency)."""
        gaps = self.coverage_kb.identify_coverage_gaps(self.model)
        gap_targets = [g.target_identifier for g in gaps]

        # Covered routes (e.g. /trade/BTC, /) must NOT be reported as gaps
        self.assertNotIn("/trade/BTC", gap_targets)
        self.assertNotIn("/", gap_targets)

        # Untested routes must be reported as gaps with attached references
        self.assertIn("/card", gap_targets)
        self.assertIn("/transparency", gap_targets)
        self.assertIn("/referral", gap_targets)

        card_gap = next(g for g in gaps if g.target_identifier == "/card")
        self.assertTrue(card_gap.gap_id.startswith("COVERAGE-GAP-ROUTE-"))
        self.assertIn("APP-CAP-ROUTE-05", card_gap.evidence_refs)

    # --------------------------------------------------------------------------
    # 11C: Candidate Test Schema & Rationale Tests
    # --------------------------------------------------------------------------
    def test_11c_candidate_test_schema_and_fingerprint(self):
        """Verifies CandidateTest schema, evidence-backed rationale, and fingerprinting."""
        candidates = CandidateTestPlanner.generate_candidate_set(self.model, self.coverage_kb)
        self.assertGreaterEqual(len(candidates), 5)

        card_cand = next(c for c in candidates if c.test_id == "CAND-UI-01-CARD-NAV")
        self.assertEqual(card_cand.status, CandidateStatus.GENERATED)
        self.assertIn("/card", card_cand.target_routes)
        self.assertIn("APP-CAP-ROUTE-05", card_cand.evidence_refs)
        self.assertIn("Why this test?", card_cand.rationale or "Why")

        # Verify structural fingerprint
        fp = card_cand.calculate_fingerprint()
        self.assertEqual(len(fp), 16)
        self.assertEqual(fp, card_cand.calculate_fingerprint())

    # --------------------------------------------------------------------------
    # 11D: Deterministic Test Compiler Tests
    # --------------------------------------------------------------------------
    def test_11d_test_compiler_validates_and_rejects(self):
        """Verifies TestCompiler enforces capability grounding and safety policies."""
        candidates = CandidateTestPlanner.generate_candidate_set(self.model, self.coverage_kb)

        # 1. Valid read-only candidate compiles successfully
        valid_cand = next(c for c in candidates if c.test_id == "CAND-UI-01-CARD-NAV")
        res_valid = TestCompiler.compile(valid_cand, self.model, safety_mode="READ_ONLY")
        self.assertTrue(res_valid.success)
        self.assertEqual(res_valid.status, CandidateStatus.VALIDATED)
        self.assertIsNotNone(res_valid.compiled_test)
        self.assertEqual(res_valid.compiled_test.id, valid_cand.test_id)

        # 2. Mutating candidate (Deposit) is rejected by safety policy
        mut_cand = next(c for c in candidates if c.test_id == "CAND-UI-07-DEPOSIT-MUTATION")
        res_mut = TestCompiler.compile(mut_cand, self.model, safety_mode="READ_ONLY")
        self.assertFalse(res_mut.success)
        self.assertEqual(res_mut.status, CandidateStatus.REJECTED_UNSAFE)
        self.assertIn("ReadOnlyFinancialPolicy", res_mut.rejection_reason)

        # 3. Withdrawal flow is rejected by safety policy
        with_cand = next(c for c in candidates if c.test_id == "CAND-UI-08-WITHDRAW-FLOW")
        res_with = TestCompiler.compile(with_cand, self.model, safety_mode="READ_ONLY")
        self.assertFalse(res_with.success)
        self.assertEqual(res_with.status, CandidateStatus.REJECTED_UNSAFE)

        # 4. Hallucinated route candidate fails capability grounding
        mal_cand = next(c for c in candidates if c.test_id == "CAND-UI-09-MALFORMED-HALLUCINATED")
        res_mal = TestCompiler.compile(mal_cand, self.model, safety_mode="READ_ONLY")
        self.assertFalse(res_mal.success)
        self.assertEqual(res_mal.status, CandidateStatus.REJECTED_MALFORMED)
        self.assertIn("never been observed", res_mal.rejection_reason)

    # --------------------------------------------------------------------------
    # 11E: Novelty & Deduplication Engine Tests
    # --------------------------------------------------------------------------
    def test_11e_novelty_and_deduplication(self):
        """Verifies NoveltyEngine marks near-duplicate tests while rewarding novel routes."""
        candidates = CandidateTestPlanner.generate_candidate_set(self.model, self.coverage_kb)

        # Redundant BTC price check must be detected as duplicate
        dup_cand = next(c for c in candidates if c.test_id == "CAND-UI-06-DUPLICATE-BTC-PRICE")
        nov_dup = NoveltyEngine.evaluate_novelty(dup_cand, self.coverage_kb)
        self.assertLess(nov_dup, NoveltyEngine.DUPLICATE_THRESHOLD)
        self.assertEqual(dup_cand.status, CandidateStatus.REJECTED_DUPLICATE)

        # Novel /card navigation must have high novelty
        card_cand = next(c for c in candidates if c.test_id == "CAND-UI-01-CARD-NAV")
        nov_card = NoveltyEngine.evaluate_novelty(card_cand, self.coverage_kb)
        self.assertGreater(nov_card, 0.70)
        self.assertNotEqual(card_cand.status, CandidateStatus.REJECTED_DUPLICATE)

    # --------------------------------------------------------------------------
    # 11F: Risk/Value Scoring, Policy Gate & Lifecycle Tests
    # --------------------------------------------------------------------------
    def test_11f_candidate_ranker_and_policy_lifecycle(self):
        """Verifies complete CandidateRanker execution, policy gating, and scoring."""
        raw_candidates = CandidateTestPlanner.generate_candidate_set(self.model, self.coverage_kb)
        self.assertEqual(len(raw_candidates), 9)

        # Process through ranker and policy gate
        report = CandidateRanker.rank_and_gate_candidates(
            candidates=raw_candidates,
            model=self.model,
            coverage_kb=self.coverage_kb,
            safety_mode="READ_ONLY"
        )

        self.assertEqual(report.total_generated, 9)
        self.assertEqual(len(report.duplicates_removed), 1)  # CAND-UI-06
        self.assertEqual(len(report.unsafe_rejected), 2)     # CAND-UI-07, CAND-UI-08
        self.assertEqual(len(report.malformed_rejected), 1)  # CAND-UI-09
        self.assertEqual(len(report.policy_approved), 5)     # CAND-UI-01 through 05

        # Verify priority scores are sorted descending
        scores = [c.priority_score for c in report.policy_approved]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for c in report.policy_approved:
            self.assertEqual(c.status, CandidateStatus.POLICY_APPROVED)
            self.assertGreater(c.priority_score, 0.0)

        # Verify Human-in-the-loop authorization
        top_cand = report.policy_approved[0]
        self.assertEqual(top_cand.status, CandidateStatus.POLICY_APPROVED)
        
        authorized = CandidateRanker.authorize_for_execution(top_cand, human_approved=True)
        self.assertTrue(authorized)
        self.assertEqual(top_cand.status, CandidateStatus.EXECUTABLE)

        # Verify card rendering
        card_output = report.render_terminal_card()
        self.assertIn("AIQA CANDIDATE TEST PLANNING REPORT", card_output)
        self.assertIn("Candidates Generated:       9", card_output)
        self.assertIn("Duplicates Removed:          1", card_output)
        self.assertIn("Unsafe Candidates Rejected:  2", card_output)
        self.assertIn("Policy-Approved Ranked:      5", card_output)
        self.assertIn("POLICY-REJECTED CANDIDATES", card_output)


if __name__ == "__main__":
    unittest.main()
