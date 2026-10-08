"""
Tests for Phase 9: Evidence-Driven AIQA Validation.
Validates:
9A: Canonical Evidence Model (DOM, Network, Screenshot, Route, Session, Timing)
9B: Deterministic Assertion Engine (zero-LLM facts, explicit assertions)
9C: Cross-Layer Assertions (UI ↔ API price consistency, UI ↔ Route, 0 mutations safety)
9D: Causal Evidence Lineage Graph (DAG, reverse lineage traversal, Mermaid export)
9E: Evidence Validation Cards and Reports
"""

import unittest
import time
from aiqa.src.knowledge.models import TestCase, TestAction, EvidenceBundle, ExpectedOutcome
from aiqa.src.knowledge.evidence_model import (
    EvidenceSource, DOMEvidence, NetworkEvidence, ScreenshotEvidence,
    RouteEvidence, SessionEvidence, TimingEvidence, synthesize_structured_evidence
)
from aiqa.src.evaluation.assertion_engine import (
    AssertionEngine, EvidenceAssertion, AssertionType, Comparator,
    AssertionVerdict, AssertionConfidence
)
from aiqa.src.evaluation.evidence_graph import EvidenceGraph, EvidenceNode, EvidenceEdge
from aiqa.src.evaluation.evidence_report import EvidenceReportGenerator


class TestAIQAPhase9EvidenceValidation(unittest.TestCase):

    def setUp(self):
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
            parameters={
                "read_only": True,
                "ui_price": 84025.11,
                "market_price": 84025.11,
                "epsilon": 0.05
            }
        )

        # Mock rich EvidenceBundle
        t0 = time.time()
        self.bundle = EvidenceBundle(
            execution_id="pw_exec_test_01",
            test_id=self.test_case.id,
            target_url="https://app.godark-dex.com/#/trade/BTC",
            runner_type="AttachedCDPRunner",
            execution_mode="LIVE",
            target_environment="LIVE",
            timestamps=[t0, t0 + 2.5],
            screenshots=["artifacts/screenshots/sample.png"],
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
                ),
                DOMEvidence(
                    evidence_id="ev_dom_02",
                    test_id=self.test_case.id,
                    timestamp=t0 + 0.2,
                    source=EvidenceSource.DOM,
                    provenance="AttachedCDPRunner",
                    selector="#nav-header",
                    visible=True,
                    text="GoDark"
                )
            ],
            network_evidence=[
                NetworkEvidence(
                    evidence_id="ev_net_01",
                    test_id=self.test_case.id,
                    timestamp=t0 + 0.3,
                    source=EvidenceSource.NETWORK,
                    provenance="AttachedCDPRunner",
                    direction="REQUEST",
                    method="GET",
                    url="https://app.godark-dex.com/candles",
                    path="/candles"
                ),
                NetworkEvidence(
                    evidence_id="ev_net_02",
                    test_id=self.test_case.id,
                    timestamp=t0 + 0.5,
                    source=EvidenceSource.NETWORK,
                    provenance="AttachedCDPRunner",
                    direction="RESPONSE",
                    method="GET",
                    url="https://app.godark-dex.com/candles",
                    path="/candles",
                    status_code=200,
                    response_body={"symbol": "BTC-USDC", "close": 84025.11},
                    latency_ms=120.5,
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
            ],
            screenshot_evidence=[
                ScreenshotEvidence(
                    evidence_id="ev_shot_01",
                    test_id=self.test_case.id,
                    timestamp=t0 + 2.0,
                    source=EvidenceSource.SCREENSHOT,
                    provenance="AttachedCDPRunner",
                    file_path="artifacts/screenshots/sample.png",
                    visual_hash="abc123hash",
                    byte_size=204800,
                    route_at_capture="https://app.godark-dex.com/#/trade/BTC"
                )
            ],
            session_evidence=[
                SessionEvidence(
                    evidence_id="ev_sess_01",
                    test_id=self.test_case.id,
                    timestamp=t0,
                    source=EvidenceSource.SESSION,
                    provenance="AttachedCDPRunner",
                    turnstile_status="CLEARED",
                    session_store_status="PRESENT",
                    app_auth_status="VERIFIED",
                    total_cookies=48,
                    has_cf_clearance=True,
                    has_session_cookie=True
                )
            ],
            timing_evidence=[
                TimingEvidence(
                    evidence_id="ev_time_01",
                    test_id=self.test_case.id,
                    timestamp=t0,
                    source=EvidenceSource.TIMING,
                    provenance="AttachedCDPRunner",
                    event_name="execution_lifecycle",
                    start_time=t0,
                    end_time=t0 + 2.5,
                    duration_ms=2500.0,
                    offset_ms=0.0
                )
            ]
        )

    # --------------------------------------------------------------------------
    # 9A: Evidence Model Tests
    # --------------------------------------------------------------------------

    def test_9a_evidence_model_provenance_and_integrity(self):
        """Verifies that all evidence items have non-null id, test_id, source, and provenance."""
        for dom in self.bundle.dom_evidence:
            self.assertTrue(dom.evidence_id.startswith("ev_dom_"))
            self.assertEqual(dom.test_id, self.test_case.id)
            self.assertEqual(dom.source, EvidenceSource.DOM)
            self.assertEqual(dom.provenance, "AttachedCDPRunner")

        for net in self.bundle.network_evidence:
            self.assertTrue(net.evidence_id.startswith("ev_net_"))
            self.assertEqual(net.test_id, self.test_case.id)
            self.assertEqual(net.source, EvidenceSource.NETWORK)

        self.assertEqual(len(self.bundle.screenshot_evidence), 1)
        self.assertEqual(self.bundle.screenshot_evidence[0].source, EvidenceSource.SCREENSHOT)

    def test_9a_synthesize_structured_evidence_from_raw(self):
        """Verifies that raw bundles automatically synthesize typed evidence items."""
        raw_bundle = EvidenceBundle(
            test_id="UI-RAW-TEST",
            target_url="https://app.godark-dex.com/#/trade",
            screenshots=["shot1.png"]
        )
        self.assertTrue(len(raw_bundle.screenshot_evidence) > 0)
        self.assertTrue(len(raw_bundle.route_evidence) > 0)
        self.assertTrue(len(raw_bundle.session_evidence) > 0)
        self.assertEqual(raw_bundle.screenshot_evidence[0].file_path, "shot1.png")

    # --------------------------------------------------------------------------
    # 9B: Deterministic Assertion Engine Tests
    # --------------------------------------------------------------------------

    def test_9b_visible_assertion(self):
        """Verifies VISIBLE deterministic assertion."""
        ass = EvidenceAssertion(
            assertion_id="ASS-01",
            claim="Trade panel must be visible",
            assertion_type=AssertionType.VISIBLE,
            expected="#trade-panel"
        )
        res = AssertionEngine.evaluate_assertion(ass, self.bundle)
        self.assertEqual(res.verdict, AssertionVerdict.PASS)
        self.assertEqual(res.confidence, AssertionConfidence.HIGH)
        self.assertIn("ev_dom_01", res.evidence_refs)

    def test_9b_http_status_assertion(self):
        """Verifies HTTP_STATUS deterministic assertion."""
        ass = EvidenceAssertion(
            assertion_id="ASS-02",
            claim="Candles endpoint returns 200",
            assertion_type=AssertionType.HTTP_STATUS,
            expected=200
        )
        res = AssertionEngine.evaluate_assertion(ass, self.bundle)
        self.assertEqual(res.verdict, AssertionVerdict.PASS)
        self.assertEqual(res.confidence, AssertionConfidence.HIGH)

    def test_9b_request_not_occurred_assertion(self):
        """Verifies REQUEST_NOT_OCCURRED prevents mutating order placement."""
        ass = EvidenceAssertion(
            assertion_id="ASS-03",
            claim="Orders endpoint was NOT called",
            assertion_type=AssertionType.REQUEST_NOT_OCCURRED,
            expected="/api/v1/orders"
        )
        res = AssertionEngine.evaluate_assertion(ass, self.bundle)
        self.assertEqual(res.verdict, AssertionVerdict.PASS)
        self.assertEqual(res.confidence, AssertionConfidence.HIGH)

    # --------------------------------------------------------------------------
    # 9C: Cross-Layer Assertions
    # --------------------------------------------------------------------------

    def test_9c_dom_api_consistency_pass(self):
        """Verifies UI ↔ API market data consistency assertion passes when values agree."""
        ass = EvidenceAssertion(
            assertion_id="ASS-MKT-01",
            claim="UI price agrees with API price within 5%",
            assertion_type=AssertionType.DOM_API_CONSISTENT,
            expected={"ui_price": 84025.11, "market_price": 84025.11, "epsilon": 0.05}
        )
        res = AssertionEngine.evaluate_assertion(ass, self.bundle)
        self.assertEqual(res.verdict, AssertionVerdict.PASS)
        self.assertEqual(res.confidence, AssertionConfidence.HIGH)

    def test_9c_dom_api_consistency_fail_on_discrepancy(self):
        """Verifies UI ↔ API market data consistency assertion detects discrepancies."""
        ass = EvidenceAssertion(
            assertion_id="ASS-MKT-02",
            claim="UI price agrees with API price",
            assertion_type=AssertionType.DOM_API_CONSISTENT,
            expected={"ui_price": 84025.11, "market_price": 50000.0, "epsilon": 0.05}  # Severe mismatch
        )
        res = AssertionEngine.evaluate_assertion(ass, self.bundle)
        self.assertEqual(res.verdict, AssertionVerdict.FAIL)
        self.assertIn("Discrepancy detected", res.rationale)

    def test_9c_financial_safety_invariant(self):
        """Verifies FINANCIAL_SAFETY_INVARIANT strictly confirms 0 mutations."""
        ass = EvidenceAssertion(
            assertion_id="ASS-SAFE-01",
            claim="0 financial mutations occurred",
            assertion_type=AssertionType.FINANCIAL_SAFETY_INVARIANT,
            expected=0
        )
        res = AssertionEngine.evaluate_assertion(ass, self.bundle)
        self.assertEqual(res.verdict, AssertionVerdict.PASS)
        self.assertEqual(res.confidence, AssertionConfidence.HIGH)

    # --------------------------------------------------------------------------
    # 9D: Causal Evidence Graph Tests
    # --------------------------------------------------------------------------

    def test_9d_evidence_graph_construction_and_lineage(self):
        """Verifies construction of causal DAG and reverse lineage traversal."""
        assertions = AssertionEngine.evaluate_all(self.test_case, self.bundle)
        graph = EvidenceGraph.build_from_bundle(self.bundle, assertions, verdict="PASS")

        self.assertTrue(len(graph.nodes) > 5)
        self.assertTrue(len(graph.edges) > 5)
        self.assertIn("verdict_final", graph.nodes)

        # Reverse lineage test: Why did verdict pass?
        lineage = graph.get_lineage("verdict_final")
        self.assertTrue(len(lineage) > 0)
        node_types = {n.node_type for n in lineage}
        self.assertIn("VERDICT", node_types)
        self.assertIn("ASSERTION", node_types)

        # Test ASCII lineage representation
        ascii_tree = graph.format_ascii_lineage()
        self.assertIn("USER / RUNNER ACTIONS", ascii_tree)
        self.assertIn("FINAL VERDICT: PASS", ascii_tree)

        # Test Mermaid syntax
        mermaid = graph.to_mermaid()
        self.assertTrue(mermaid.startswith("```mermaid"))

    # --------------------------------------------------------------------------
    # 9E: Evidence Report Card Tests
    # --------------------------------------------------------------------------

    def test_9e_evidence_report_card_rendering(self):
        """Verifies Phase 9 Evidence Validation Card formatting."""
        assertions = AssertionEngine.evaluate_all(self.test_case, self.bundle)
        card = EvidenceReportGenerator.render_test_card(
            test=self.test_case,
            bundle=self.bundle,
            assertions=assertions,
            verdict="PASS",
            confidence="HIGH",
            duration_s=2.5
        )
        self.assertIn("┌──────────────────────────────────────────────────────────────────┐", card)
        self.assertIn("UI-SAFE-03-MARKET-DATA-CONSISTENCY", card)
        self.assertIn("Verdict:    PASS", card)
        self.assertIn("Confidence: HIGH", card)
        self.assertIn("ASSERTIONS", card)
        self.assertIn("EVIDENCE", card)
        self.assertIn("✓", card)
        self.assertIn("└──────────────────────────────────────────────────────────────────┘", card)


if __name__ == "__main__":
    unittest.main()
