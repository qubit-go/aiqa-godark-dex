"""
Tests for Phase 10: Semantic AI Validation.
Validates:
10A: Immutable Evidence Projection (SemanticEvidenceContext with attached IDs)
10B: Semantic Verdict Explanation (passing cases and objective correlation)
10C: Anomaly Reasoning (separating deterministic Facts from AI Hypotheses)
10D: Failure Classification (FailureClass taxonomy)
10E: Human-Readable Incident Reports
10F: LLMSafetyContract (rejection of hallucinated refs, verdict flipping, safety overrides)
"""

import unittest
import time

from aiqa.src.knowledge.models import TestCase, TestAction, EvidenceBundle, ExpectedOutcome
from aiqa.src.knowledge.evidence_model import (
    EvidenceSource, DOMEvidence, NetworkEvidence, ScreenshotEvidence,
    RouteEvidence, SessionEvidence, TimingEvidence
)
from aiqa.src.evaluation.assertion_engine import (
    AssertionEngine, EvidenceAssertion, AssertionType, Comparator,
    AssertionVerdict, AssertionConfidence
)
from aiqa.src.evaluation.semantic_models import (
    SemanticEvidenceContext, SemanticAssessment, FailureClass,
    SemanticConfidence, EvidenceReference, AnomalyHypothesis, LLMSafetyContract
)
from aiqa.src.evaluation.semantic_validator import SemanticValidator


class TestAIQAPhase10SemanticValidation(unittest.TestCase):

    def setUp(self):
        t0 = time.time()
        self.test_case = TestCase(
            id="UI-SAFE-03-MARKET-DATA-CONSISTENCY",
            name="Real UI/API Market Data Consistency",
            module_id="m5_order_management",
            category="market_data",
            hypothesis="Read-only comparison of UI-displayed ticker/price with network-received price frames passes consistency oracle.",
            endpoint="/trade",
            target_url="https://app.godark-dex.com/#/trade/BTC",
            target_environment="LIVE",
            execution_mode="LIVE",
            execution_type="ui",
            actions=[
                TestAction(action_type="navigate", target="/trade"),
                TestAction(action_type="assert_visible", target="#trade-panel")
            ],
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=["MARKET-DATA-CONSISTENCY-001"],
            parameters={"read_only": True, "ui_price": 84025.11, "market_price": 84025.11, "epsilon": 0.05}
        )

        self.bundle = EvidenceBundle(
            execution_id="pw_exec_test_sem",
            test_id=self.test_case.id,
            target_url="https://app.godark-dex.com/#/trade/BTC",
            runner_type="AttachedCDPRunner",
            execution_mode="LIVE",
            target_environment="LIVE",
            timestamps=[t0, t0 + 2.0],
            screenshots=["artifacts/screenshots/test_sem.png"],
            policy_decision={"approved": True, "policy_name": "LiveAccountSafetyPolicy", "reason": "Safe read-only"},
            dom_evidence=[
                DOMEvidence(
                    evidence_id="ev_dom_01",
                    test_id=self.test_case.id,
                    timestamp=t0 + 0.1,
                    source=EvidenceSource.DOM,
                    provenance="AttachedCDPRunner",
                    selector="#trade-panel",
                    visible=True,
                    text="BTC-USDC-PERP $84,025.11"
                )
            ],
            network_evidence=[
                NetworkEvidence(
                    evidence_id="ev_net_01",
                    test_id=self.test_case.id,
                    timestamp=t0 + 0.2,
                    source=EvidenceSource.NETWORK,
                    provenance="AttachedCDPRunner",
                    direction="RESPONSE",
                    method="GET",
                    url="https://app.godark-dex.com/candles",
                    path="/candles",
                    status_code=200,
                    latency_ms=105.0,
                    is_mutation=False
                )
            ],
            route_evidence=[
                RouteEvidence(
                    evidence_id="ev_route_01",
                    test_id=self.test_case.id,
                    timestamp=t0 + 0.1,
                    source=EvidenceSource.ROUTE,
                    provenance="AttachedCDPRunner",
                    url="https://app.godark-dex.com/#/trade/BTC",
                    origin="app.godark-dex.com",
                    pathname="/",
                    hash_route="#/trade/BTC",
                    transition_type="NAVIGATE"
                )
            ]
        )

        self.assertions = AssertionEngine.evaluate_all(self.test_case, self.bundle)

    # --------------------------------------------------------------------------
    # 10A: Immutable Evidence Projection Tests
    # --------------------------------------------------------------------------

    def test_10a_context_projection_contains_attached_ids(self):
        """Verifies that SemanticEvidenceContext attaches all evidence IDs without orphan claims."""
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=self.assertions,
            verdict="PASS"
        )
        self.assertEqual(context.test_id, self.test_case.id)
        self.assertEqual(context.deterministic_verdict, "PASS")
        self.assertEqual(context.evidence_confidence, "HIGH")

        # Confirm all IDs exist in known_evidence_ids
        self.assertIn("ev_dom_01", context.known_evidence_ids)
        self.assertIn("ev_net_01", context.known_evidence_ids)
        self.assertIn("ev_route_01", context.known_evidence_ids)
        self.assertTrue(any(a.startswith("ASSERT-") for a in context.known_evidence_ids))

        # Check constrained prompt format
        prompt = context.to_constrained_prompt()
        self.assertIn("IMMUTABLE EVIDENCE PROJECTION", prompt)
        self.assertIn("[ev_dom_01]", prompt)
        self.assertIn("[ev_net_01]", prompt)

    # --------------------------------------------------------------------------
    # 10B: Semantic Verdict Explanation Tests
    # --------------------------------------------------------------------------

    def test_10b_semantic_verdict_explanation_passing(self):
        """Verifies that SemanticValidator explains why passing evidence satisfies objective."""
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=self.assertions,
            verdict="PASS"
        )
        assessment = SemanticValidator.assess(context)

        self.assertEqual(assessment.verdict, "PASS")
        self.assertEqual(assessment.evidence_confidence, "HIGH")
        self.assertEqual(assessment.semantic_confidence, SemanticConfidence.HIGH)
        self.assertIn("objective", assessment.summary.lower())
        self.assertIn("ev_dom_01", assessment.evidence_refs)
        self.assertIn("ev_net_01", assessment.evidence_refs)
        self.assertIsNone(assessment.classification)

    # --------------------------------------------------------------------------
    # 10C & 10D: Anomaly Reasoning & Failure Classification Tests
    # --------------------------------------------------------------------------

    def test_10c_10d_data_consistency_anomaly_reasoning(self):
        """
        Verifies that when UI != API, the engine:
        1. Classifies as DATA_CONSISTENCY (10D)
        2. Proposes prioritized hypotheses (stale state, delayed render) (10C)
        3. Identifies unsupported claims (backend failure ruled out by 200 OK) (10C)
        """
        failed_ass = EvidenceAssertion(
            assertion_id="ASSERT-MKT-DISCREPANCY",
            claim="UI price agrees with wire price",
            assertion_type=AssertionType.DOM_API_CONSISTENT,
            expected={"ui_price": 82100.0, "market_price": 84025.11, "epsilon": 0.01},
            verdict=AssertionVerdict.FAIL,
            evidence_refs=["ev_dom_01", "ev_net_01"]
        )
        assertions = [failed_ass]
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=assertions,
            verdict="FAIL"
        )

        assessment = SemanticValidator.assess(context)

        self.assertEqual(assessment.verdict, "FAIL")
        self.assertEqual(assessment.classification, FailureClass.DATA_CONSISTENCY)
        self.assertEqual(assessment.likely_subsystem, "CLIENT_STATE / DATA_RENDERING")

        # Verify hypotheses distinguish FACT from HYPOTHESIS
        hypo_ids = [h.hypothesis_id for h in assessment.hypotheses]
        self.assertIn("HYP-DATA-01", hypo_ids)
        self.assertTrue(any("stale" in h.description.lower() for h in assessment.hypotheses))

        # Verify unsupported claims
        self.assertTrue(any("backend" in u.lower() for u in assessment.unsupported_claims))

    def test_10d_dom_rendering_failure_classification(self):
        """Verifies DOM_RENDERING failure classification for missing element."""
        failed_vis = EvidenceAssertion(
            assertion_id="ASSERT-VIS-01",
            claim="Element '#trade-panel' must be visible",
            assertion_type=AssertionType.VISIBLE,
            expected="#trade-panel",
            verdict=AssertionVerdict.FAIL,
            evidence_refs=["ev_dom_01"]
        )
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=[failed_vis],
            verdict="FAIL"
        )
        assessment = SemanticValidator.assess(context)

        self.assertEqual(assessment.classification, FailureClass.DOM_RENDERING)
        self.assertEqual(assessment.likely_subsystem, "UI_LAYOUT / COMPONENT_MOUNT")

    # --------------------------------------------------------------------------
    # 10E: Human-Readable Incident Report Tests
    # --------------------------------------------------------------------------

    def test_10e_human_readable_incident_card(self):
        """Verifies formatting of Phase 10 Incident Card."""
        failed_ass = EvidenceAssertion(
            assertion_id="ASSERT-MKT-FAIL",
            claim="UI price agrees with wire price",
            assertion_type=AssertionType.DOM_API_CONSISTENT,
            expected={"ui_price": 82100.0, "market_price": 84025.11},
            verdict=AssertionVerdict.FAIL,
            evidence_refs=["ev_dom_01", "ev_net_01"]
        )
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=[failed_ass],
            verdict="FAIL"
        )
        assessment = SemanticValidator.assess(context)
        card = SemanticValidator.render_incident_card(assessment, context)

        self.assertIn("AIQA INCIDENT REPORT", card)
        self.assertIn("Classification:      DATA_CONSISTENCY", card)
        self.assertIn("WHAT HAPPENED:", card)
        self.assertIn("WHAT IS PROVEN (DETERMINISTIC FACTS):", card)
        self.assertIn("WHAT IS NOT PROVEN (HYPOTHESES & UNVERIFIED):", card)
        self.assertIn("SUGGESTED INVESTIGATION:", card)

    # --------------------------------------------------------------------------
    # 10F: LLMSafetyContract Tests
    # --------------------------------------------------------------------------

    def test_10f_safety_contract_rejects_verdict_flipping(self):
        """Verifies LLMSafetyContract rejects any attempt to flip deterministic FAIL to PASS."""
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=self.assertions,
            verdict="FAIL"  # Deterministic verdict is FAIL
        )
        # Rogue assessment trying to claim PASS
        rogue_assessment = SemanticAssessment(
            test_id=self.test_case.id,
            verdict="PASS",  # Attempted flip
            evidence_confidence="HIGH",
            summary="LLM thought it was fine"
        )
        with self.assertRaises(ValueError) as ctx:
            LLMSafetyContract.validate_assessment(rogue_assessment, context)
        self.assertIn("LLMSafetyContract Violation", str(ctx.exception))
        self.assertIn("attempted to change verdict", str(ctx.exception))

    def test_10f_safety_contract_rejects_hallucinated_evidence_refs(self):
        """Verifies LLMSafetyContract rejects cited evidence IDs that do not exist in the projection."""
        context = SemanticValidator.project_context(
            test=self.test_case,
            bundle=self.bundle,
            assertions=self.assertions,
            verdict="PASS"
        )
        rogue_assessment = SemanticAssessment(
            test_id=self.test_case.id,
            verdict="PASS",
            evidence_confidence="HIGH",
            evidence_refs=["ev_invented_999"]  # Hallucinated ID
        )
        with self.assertRaises(ValueError) as ctx:
            LLMSafetyContract.validate_assessment(rogue_assessment, context)
        self.assertIn("non-existent evidence reference", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
