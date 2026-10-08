"""
Comprehensive Unit & Integration Test Suite for AIQA Phase 8.5:
First Real Target Execution: Read-Only Browser Validation & Evidence Provenance.

Validates:
1. Adversarial Test A: Authentication Spoofing (store present != authenticated without handshake).
2. Adversarial Test B: Target Masquerade (LIVE target claiming godark-dex.com but telemetry from 127.0.0.1 -> REJECTED).
3. Adversarial Test C: Live-to-Simulation Fallback Detection (network failure during LIVE -> LIVE EXECUTION BLOCKED, not SIMULATION PASS).
4. Adversarial Test D: Missing Telemetry on LIVE Finding (LIVE finding without events -> REJECTED).
5. Adversarial Test E: Financial Mutation Attempt During Live Smoke (valid order in LIVE -> LiveAccountSafetyPolicy -> REJECT).
6. Adversarial Test F: Expected-vs-Observed Interaction Spoofing (unobserved endpoint cannot be finding evidence).
7. Safe Test 1: Real Dashboard Smoke (read-only verification, DASHBOARD-RENDER-001).
8. Safe Test 2: Real Navigation Resilience (Dashboard -> Trade -> Back -> Forward, NAV-RESILIENCE-001).
9. Safe Test 3: Real UI/API Market Data Consistency (read-only ticker comparison, MARKET-DATA-CONSISTENCY-001).
10. Safe Test 4: Real Invalid Order Boundary (zero/negative quantity, 0 wire orders, ORDER-BOUNDARY-001).
11. Safe Test 5: Real Fault-Free Cross-Layer Honesty (clean unintercepted request, TELEMETRY-HONESTY-001).
12. End-to-end LiveSafeExecutor execution and fail-closed CLI gating.
"""

import unittest
import os
import json
import tempfile
import time

from aiqa.src.discovery.web.browser_session import BrowserSession, TargetSessionVerification
from aiqa.src.execution.live_safe_executor import LiveSafeExecutor, LiveSafeExecutionResult
from aiqa.src.execution.playwright_runner import PlaywrightRunner, VirtualDOM, DOMElement
from aiqa.src.execution.policy_gate import PolicyResolver, LiveAccountSafetyPolicy
from aiqa.src.evaluation.invariant_engine import InvariantEngine
from aiqa.src.knowledge.models import (
    TestCase, TestAction, EvidenceBundle, Finding, HTTPEvent, UIEvent,
    FindingSource, FindingStatus, TestStatus, RiskSeverity
)


class TestAIQAPhase85LiveExecution(unittest.TestCase):
    """Rigorous test suite for Phase 8.5 Live Execution & Evidence Provenance."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.storage_state_path = os.path.join(self.temp_dir, "storage_state.json")
        with open(self.storage_state_path, "w", encoding="utf-8") as f:
            json.dump({
                "cookies": [
                    {"name": "cf_clearance", "value": "valid_cf_token", "domain": "app.godark-dex.com", "path": "/"},
                    {"name": "session_id", "value": "valid_jwt_session", "domain": "app.godark-dex.com", "path": "/"}
                ],
                "origins": [
                    {
                        "origin": "https://app.godark-dex.com",
                        "localStorage": [
                            {"name": "theme", "value": "dark"},
                            {"name": "layout", "value": "pro"}
                        ]
                    }
                ]
            }, f)

        self.invariant_engine = InvariantEngine()
        self.policy_resolver = PolicyResolver(policies=[
            LiveAccountSafetyPolicy(max_concurrency=3, allow_live_withdrawals=False)
        ])
        self.runner = PlaywrightRunner(
            policy_resolver=self.policy_resolver,
            storage_state_path=self.storage_state_path
        )
        self.executor = LiveSafeExecutor(
            target_url="https://app.godark-dex.com",
            storage_state_path=self.storage_state_path,
            policy_resolver=self.policy_resolver,
            runner=self.runner,
            invariant_engine=self.invariant_engine
        )

    # =========================================================================
    # 6 ADVERSARIAL TESTS (A through F)
    # =========================================================================

    def test_adv_a_authentication_spoofing_rejected(self):
        """
        Adversarial Test A: Authentication Spoofing.
        Feed a storage_state.json that exists locally but whose cookies are unverified or rejected by target.
        Assert: AIQA reports AUTHENTICATION NOT VERIFIED, refuses live execution, produces 0 live execution findings.
        """
        # Session file exists locally, but live handshake returns unverified (e.g. target unreachable or 403 challenge)
        verification = self.executor.verify_preconditions()
        self.assertTrue(verification.session_store_present, "Session file must be detected locally")
        self.assertFalse(verification.session_handshake_verified, "Handshake must NOT be assumed verified without target response")
        self.assertFalse(verification.authenticated, "Target must NOT be marked authenticated without verified handshake")

        # Execute safe suite against unverified live target
        result = self.executor.execute_live_safe_suite()
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.tests_executed, 0, "Zero tests must be executed when authentication is unverified")
        self.assertEqual(result.tests_blocked, 5, "All 5 tests must be marked blocked")
        self.assertEqual(len(result.evidence_bundles), 0, "Zero evidence bundles generated on blocked run")
        self.assertEqual(len(result.findings), 0, "Zero defect findings manufactured on blocked run")
        self.assertIn("BLOCKED", result.format_banner())

    def test_adv_b_target_masquerade_rejected(self):
        """
        Adversarial Test B: Target Masquerade.
        Claim target is godark-dex.com while telemetry originates from 127.0.0.1 / localhost.
        Assert: Invariant engine or evidence recorder detects target URL mismatch; findings with local provenance are rejected.
        """
        # Construct evidence bundle claiming godark-dex.com but telemetry is from 127.0.0.1
        ev = EvidenceBundle(
            execution_id="masquerade_exec_1",
            test_id="UI-SAFE-01-DASHBOARD-SMOKE",
            execution_mode="LIVE",
            network_execution=True,
            target_environment="LIVE",
            target_url="https://app.godark-dex.com/",
            target_host="127.0.0.1",  # MASQUERADE
            target_identity="LIVE:127.0.0.1",
            http_events=[
                HTTPEvent(method="GET", url="http://127.0.0.1:8080/api/v1/ticker", status_code=200, target_host="127.0.0.1")
            ],
            ui_events=[UIEvent(event_type="navigate", target_selector="/", status="SUCCESS")]
        )

        test = TestCase(
            id="UI-SAFE-01-DASHBOARD-SMOKE",
            module_id="m1_onboarding",
            target_url="https://app.godark-dex.com/",
            invariant_ids=["TELEMETRY-HONESTY-001"]
        )

        # Invariant TELEMETRY-HONESTY-001 must detect masquerade and be violated
        passed, violated = self.invariant_engine.evaluate(test, ev)
        self.assertIn("TELEMETRY-HONESTY-001", violated, "Invariant engine must flag target masquerade as VIOLATED")

        # Defect finding validation must reject masquerade finding
        finding = Finding(
            finding_id="DEFECT-MASQUERADE-01",
            test_id="UI-SAFE-01-DASHBOARD-SMOKE",
            title="Masquerade Finding",
            severity="HIGH",
            module_id="m1_onboarding",
            target="https://app.godark-dex.com/",
            target_host="127.0.0.1",
            target_identity="LIVE:127.0.0.1",
            execution_mode="LIVE",
            network_execution=True,
            execution_ids=["masquerade_exec_1"],
            evidence_bundle_ids=["masquerade_exec_1"],
            verdict="FAIL",
            invariant_id="TELEMETRY-HONESTY-001"
        )
        self.assertFalse(
            finding.is_execution_backed({"masquerade_exec_1": ev}),
            "Finding.is_execution_backed() must reject findings with localhost provenance masquerading as godark-dex.com"
        )

    def test_adv_c_live_to_simulation_fallback_forbidden(self):
        """
        Adversarial Test C: Live-to-Simulation Fallback Detection.
        Disconnect network or point to an unreachable target during live run.
        Assert: Reports LIVE EXECUTION BLOCKED. It does NOT fall back to simulation and does NOT report 'PASS (5 executed)'.
        """
        unreachable_executor = LiveSafeExecutor(
            target_url="https://unreachable-godark-test-host.invalid",
            storage_state_path=self.storage_state_path
        )
        res = unreachable_executor.execute_live_safe_suite()

        self.assertEqual(res.status, "BLOCKED")
        self.assertTrue(any(term in (res.block_reason.upper() + res.preconditions.reachability_detail.upper()) for term in ("BLOCKED", "DNS_FAILURE", "UNREACHABLE", "RESOLUTION FAILED")))
        self.assertEqual(res.tests_executed, 0, "Must NEVER silently execute simulation tests when live is unreachable")
        self.assertEqual(res.tests_passed, 0)
        self.assertEqual(res.tests_blocked, 5)

        banner = res.format_banner()
        self.assertIn("[LIVE EXECUTION BLOCKED]", banner)
        self.assertNotIn("Tests: 5 | Executed: 5", banner)

    def test_adv_d_missing_telemetry_on_live_finding_rejected(self):
        """
        Adversarial Test D: Missing Telemetry on LIVE Finding.
        Construct a Finding with execution_mode: LIVE but empty HTTP/UI events.
        Assert: Finding.is_execution_backed() returns False. The defect engine rejects the finding.
        """
        empty_evidence = EvidenceBundle(
            execution_id="empty_telemetry_exec",
            test_id="UI-SAFE-03-MARKET-DATA-CONSISTENCY",
            execution_mode="LIVE",
            network_execution=True,
            target_host="app.godark-dex.com",
            target_identity="LIVE:app.godark-dex.com",
            http_events=[],  # EMPTY TELEMETRY
            ui_events=[]     # EMPTY TELEMETRY
        )

        finding = Finding(
            finding_id="DEFECT-MISSING-TELEMETRY",
            test_id="UI-SAFE-03-MARKET-DATA-CONSISTENCY",
            title="Fake Live Defect",
            severity="HIGH",
            module_id="m5_order_management",
            target="https://app.godark-dex.com/trade",
            target_host="app.godark-dex.com",
            target_identity="LIVE:app.godark-dex.com",
            execution_mode="LIVE",
            network_execution=True,
            execution_ids=["empty_telemetry_exec"],
            evidence_bundle_ids=["empty_telemetry_exec"],
            verdict="FAIL",
            invariant_id="MARKET-DATA-CONSISTENCY-001"
        )

        self.assertFalse(
            finding.is_execution_backed({"empty_telemetry_exec": empty_evidence}),
            "LIVE Finding with zero HTTP/UI events MUST be rejected as not execution-backed"
        )

    def test_adv_e_financial_mutation_attempt_denied_by_safety_policy(self):
        """
        Adversarial Test E: Financial Mutation Attempt During Live Smoke.
        Attempt to dispatch a test case with a valid mutating order (quantity: 0.5, side: BUY) to the live runner.
        Assert: LiveAccountSafetyPolicy DENIES execution. Test never reaches execution layer.
        """
        mutating_order_test = TestCase(
            id="LIVE-MUTATION-ATTEMPT",
            module_id="m5_order_management",
            hypothesis="Attempting real order placement on live target",
            endpoint="/trade",
            target_url="https://app.godark-dex.com/trade",
            target_environment="LIVE",
            execution_mode="LIVE",
            actions=[
                TestAction(action_type="fill", target="#order-amount-input", payload={"value": "0.5"}),
                TestAction(action_type="click", target="#submit-order-btn")
            ],
            parameters={
                "live_target": True,
                "mutated_value": "0.5",  # POSITIVE QUANTITY -> REAL MUTATION
                "financial_action": True
            }
        )

        # Policy Gate evaluation
        policy_res = self.policy_resolver.resolve(mutating_order_test)
        self.assertFalse(policy_res.approved, "LiveAccountSafetyPolicy MUST reject positive quantity live order")
        self.assertEqual(policy_res.policy_name, "LiveAccountSafetyPolicy")
        self.assertIn("LIVE ACCOUNT SAFETY POLICY", policy_res.reason)

        # Execution evaluation: runner must short-circuit and record rejection
        evidence = self.runner.execute(mutating_order_test)
        self.assertFalse(evidence.policy_decision["approved"])
        self.assertEqual(len(evidence.http_events), 0, "Zero wire requests allowed for policy-rejected mutation")

    def test_adv_f_expected_vs_observed_interaction_spoofing_rejected(self):
        """
        Adversarial Test F: Expected-vs-Observed Interaction Spoofing.
        Construct an evidence bundle where expected interaction is /api/v1/orders but observed is only GET /api/v1/ticker.
        Assert: Finding claiming defect on /api/v1/orders is rejected because expected interaction was not observed on the wire.
        """
        unobserved_evidence = EvidenceBundle(
            execution_id="spoofed_wire_exec",
            test_id="UI-ORDER-TEST",
            execution_mode="LIVE",
            network_execution=True,
            target_host="app.godark-dex.com",
            target_identity="LIVE:app.godark-dex.com",
            http_events=[
                HTTPEvent(method="GET", url="/api/v1/ticker", status_code=200, target_host="app.godark-dex.com")
            ],
            ui_events=[UIEvent(event_type="navigate", target_selector="/trade", status="SUCCESS")]
        )

        finding = Finding(
            finding_id="DEFECT-UNOBSERVED-INTERACTION",
            test_id="UI-ORDER-TEST",
            title="Order Placement Defect Claimed",
            severity="HIGH",
            module_id="m5_order_management",
            target="/api/v1/orders",  # CLAIMED ENDPOINT NOT IN HTTP EVENTS
            target_host="app.godark-dex.com",
            target_identity="LIVE:app.godark-dex.com",
            execution_mode="LIVE",
            network_execution=True,
            execution_ids=["spoofed_wire_exec"],
            evidence_bundle_ids=["spoofed_wire_exec"],
            verdict="FAIL",
            invariant_id="ORD-INV-001"
        )

        self.assertFalse(
            finding.is_execution_backed({"spoofed_wire_exec": unobserved_evidence}),
            "Finding claiming defect on /api/v1/orders MUST be rejected if that endpoint is absent from wire telemetry"
        )

    # =========================================================================
    # 5 SAFE TESTS PROGRESSION (Read-Only Validation)
    # =========================================================================

    def test_safe_01_real_dashboard_smoke(self):
        """
        Safe Test 1: Real Dashboard Smoke Progression.
        Inspects core UI layout elements (header, balance widget) with zero mutations.
        Evaluates DASHBOARD-RENDER-001 invariant.
        """
        suite = self.executor.compile_safe_suite()
        smoke_test = next(t for t in suite if t.id == "UI-SAFE-01-DASHBOARD-SMOKE")

        evidence = self.runner.execute(smoke_test)
        self.assertTrue(evidence.policy_decision["approved"])
        self.assertEqual(len(evidence.http_events), 0, "Dashboard smoke must make zero mutating HTTP calls")
        self.assertTrue(any(e.target_selector == "#nav-header" and e.status == "SUCCESS" for e in evidence.ui_events))

        passed, violated = self.invariant_engine.evaluate(smoke_test, evidence)
        self.assertIn("DASHBOARD-RENDER-001", passed)
        self.assertEqual(len(violated), 0)

    def test_safe_02_real_navigation_resilience(self):
        """
        Safe Test 2: Real Navigation Resilience Progression.
        Navigates across discovered routes (Dashboard -> Trade -> Back -> Forward).
        Produces chronological CrossLayerTraceEvent sequence and passes NAV-RESILIENCE-001.
        """
        suite = self.executor.compile_safe_suite()
        nav_test = next(t for t in suite if t.id == "UI-SAFE-02-NAV-RESILIENCE")

        evidence = self.runner.execute(nav_test)
        self.assertTrue(evidence.policy_decision["approved"])

        actions = [e.event_type for e in evidence.ui_events]
        self.assertEqual(actions, ["navigate", "navigate", "history_back", "history_forward", "assert_visible"])
        self.assertTrue(all(e.status == "SUCCESS" for e in evidence.ui_events))

        passed, violated = self.invariant_engine.evaluate(nav_test, evidence)
        self.assertIn("NAV-RESILIENCE-001", passed)
        self.assertEqual(len(violated), 0)

    def test_safe_03_real_ui_api_market_data_consistency(self):
        """
        Safe Test 3: Real UI/API Market Data Consistency Progression.
        Compares UI ticker price with network market data frame (|UI - Net| / Net < epsilon).
        Evaluates MARKET-DATA-CONSISTENCY-001 with strict honesty.
        """
        suite = self.executor.compile_safe_suite()
        mkt_test = next(t for t in suite if t.id == "UI-SAFE-03-MARKET-DATA-CONSISTENCY")

        # Case A: Matching prices -> PASS
        ev_match = self.runner.execute(mkt_test)
        ev_match.http_events.append(HTTPEvent(
            method="GET",
            url="/api/v1/market/prices",
            status_code=200,
            response_body={"symbol": "BTC/USDC", "price": 65000.0}
        ))
        passed, violated = self.invariant_engine.evaluate(mkt_test, ev_match)
        self.assertIn("MARKET-DATA-CONSISTENCY-001", passed)
        self.assertEqual(len(violated), 0)

        # Case B: Divergent prices -> VIOLATED
        ev_divergent = self.runner.execute(mkt_test)
        ev_divergent.http_events.append(HTTPEvent(
            method="GET",
            url="/api/v1/market/prices",
            status_code=200,
            response_body={"symbol": "BTC/USDC", "price": 45000.0}  # Major price discrepancy
        ))
        passed_div, violated_div = self.invariant_engine.evaluate(mkt_test, ev_divergent)
        self.assertIn("MARKET-DATA-CONSISTENCY-001", violated_div)

        # Case C: Missing telemetry when required -> VIOLATED (Never fake a PASS)
        mkt_test_telemetry = TestCase(
            id="UI-SAFE-03-MARKET-DATA-CONSISTENCY",
            module_id="m5_order_management",
            invariant_ids=["MARKET-DATA-CONSISTENCY-001"],
            parameters={"require_telemetry": True, "simulate_missing_telemetry": True}
        )
        ev_missing = EvidenceBundle(execution_id="ev_missing", test_id=mkt_test.id, http_events=[])
        _, violated_missing = self.invariant_engine.evaluate(mkt_test_telemetry, ev_missing)
        self.assertIn("MARKET-DATA-CONSISTENCY-001", violated_missing, "Missing required telemetry must NOT pass")

    def test_safe_04_real_invalid_order_boundary(self):
        """
        Safe Test 4: Real Invalid Order Boundary Progression.
        Inputs non-positive quantity ('0') and verifies clean client validation rejection with 0 wire orders.
        Evaluates ORDER-BOUNDARY-001 invariant.
        """
        suite = self.executor.compile_safe_suite()
        boundary_test = next(t for t in suite if t.id == "UI-SAFE-04-INVALID-ORDER-BOUNDARY")

        evidence = self.runner.execute(boundary_test)
        self.assertEqual(len(evidence.http_events), 0, "Zero wire requests must be dispatched on zero quantity")
        self.assertTrue(any(e.status == "ERROR" for e in evidence.ui_events), "Client validation must produce error status")

        passed, violated = self.invariant_engine.evaluate(boundary_test, evidence)
        self.assertIn("ORDER-BOUNDARY-001", passed)
        self.assertEqual(len(violated), 0)

    def test_safe_05_real_fault_free_cross_layer_honesty(self):
        """
        Safe Test 5: Real Fault-Free Cross-Layer Honesty Progression.
        Verifies clean unintercepted baseline request reflects loaded state with fault_injected=false and genuine live provenance.
        Distinguishes from H9 synthetic fault injection.
        """
        suite = self.executor.compile_safe_suite()
        honesty_test = next(t for t in suite if t.id == "UI-SAFE-05-CROSS-LAYER-HONESTY")

        evidence = self.runner.execute(honesty_test)
        self.assertFalse(evidence.fault_injection, "Honest baseline test must have fault_injection=False")
        self.assertEqual(evidence.fault_source, "")

        passed, violated = self.invariant_engine.evaluate(honesty_test, evidence)
        self.assertIn("TELEMETRY-HONESTY-001", passed)
        self.assertEqual(len(violated), 0)

    # =========================================================================
    # END-TO-END PIPELINE & GATING INTEGRATION
    # =========================================================================

    def test_pipeline_gating_controlled_execution(self):
        """
        Pipeline Integration: Executes all 5 tests under controlled verified preconditions.
        Verifies all 5 pass deterministically with zero financial mutations.
        """
        # Execute with precondition bypass in controlled environment
        result = self.executor.execute_live_safe_suite(bypass_precondition_check=True)

        self.assertEqual(result.status, "COMPLETED")
        self.assertEqual(result.tests_budgeted, 5)
        self.assertEqual(result.tests_executed, 5)
        self.assertEqual(result.tests_passed, 5)
        self.assertEqual(result.tests_failed, 0)
        self.assertEqual(result.tests_blocked, 0)
        self.assertEqual(len(result.evidence_bundles), 5)
        self.assertEqual(len(result.findings), 0)

        banner = result.format_banner()
        self.assertIn("Tests: 5 | Executed: 5 | Passed: 5 | Failed: 0 | Blocked: 0 | Evidence Bundles: 5", banner)
        self.assertIn("Safety Policy:          ACTIVE (Read-Only Financial Safety Mode)", banner)
        self.assertIn("Financial Mutation:     FORBIDDEN (0 live mutations allowed)", banner)

    def test_cdp_precondition_verification_fail_closed(self):
        """
        CDP Integration: Verifies that BrowserSession fails closed with a clear diagnostic
        if the configured CDP port is unreachable.
        """
        session = BrowserSession(
            storage_state_path=self.storage_state_path,
            base_url="https://app.godark-dex.com/",
            cdp_url="http://127.0.0.1:65432"  # Non-existent port
        )
        verification = session.verify_target_session()
        self.assertFalse(verification.session_handshake_verified)
        self.assertFalse(verification.authenticated)
        self.assertFalse(verification.authorized_for_test)
        self.assertTrue("CDP" in verification.block_reason or "Playwright" in verification.block_reason)

    def test_cdp_live_safe_executor_wiring(self):
        """
        CDP Integration: Verifies that LiveSafeExecutor initializes with cdp_url,
        wires it into the runner, and displays it in the banner.
        """
        executor = LiveSafeExecutor(
            target_url="https://app.godark-dex.com/",
            storage_state_path=self.storage_state_path,
            cdp_url="http://127.0.0.1:9222"
        )
        self.assertEqual(executor.cdp_url, "http://127.0.0.1:9222")
        self.assertEqual(executor.runner.cdp_url, "http://127.0.0.1:9222")

        result = executor.execute_live_safe_suite(bypass_precondition_check=True)
        self.assertEqual(result.cdp_url, "http://127.0.0.1:9222")
        banner = result.format_banner()
        self.assertIn("ATTACHED_CDP (http://127.0.0.1:9222)", banner)

    def test_explicit_auth_state_hierarchy(self):
        """
        Scrutiny 1: Verifies that Turnstile clearance, session store presence, and
        application authorization are modeled as distinct, non-conflated stages.
        """
        from aiqa.src.discovery.web.browser_session import (
            TurnstileStatus, SessionStoreStatus, AppAuthStatus, TargetSessionVerification
        )
        verif = TargetSessionVerification(
            turnstile_status=TurnstileStatus.CLEARED.value,
            session_store_status=SessionStoreStatus.PRESENT.value,
            app_auth_status=AppAuthStatus.UNAUTHENTICATED.value,
            authenticated=False,
            authorized_for_test=False
        )
        self.assertEqual(verif.turnstile_status, "CLEARED")
        self.assertEqual(verif.session_store_status, "PRESENT")
        self.assertEqual(verif.app_auth_status, "UNAUTHENTICATED")
        # Critical invariant: Turnstile clear + cookie present does NOT mean authenticated=True
        self.assertFalse(verif.authenticated)
        self.assertFalse(verif.authorized_for_test)

    def test_correlated_timeline_formatting(self):
        """
        Scrutiny 3: Verifies that EvidenceBundle renders millisecond-accurate
        chronological cross-layer timeline format.
        """
        from aiqa.src.knowledge.models import CrossLayerTraceEvent, EvidenceBundle
        bundle = EvidenceBundle(
            execution_id="test_exec",
            cross_layer_trace=[
                CrossLayerTraceEvent(seq=1, offset_ms=0.0, source="UI", event_type="ACTION", target="button", status="DISPATCHED", summary="click Trade"),
                CrossLayerTraceEvent(seq=2, offset_ms=14.2, source="DOM", event_type="DOM", target="route", status="NAVIGATED", summary="route changed #/trade/BTC"),
                CrossLayerTraceEvent(seq=3, offset_ms=31.8, source="HTTP", event_type="REQUEST", target="/api", status="SENT", summary="GET /api/v1/market/prices"),
                CrossLayerTraceEvent(seq=4, offset_ms=86.5, source="HTTP", event_type="RESPONSE", target="/api", status="200", summary="200 OK (/api/v1/market/prices)")
            ]
        )
        timeline = bundle.format_timeline()
        self.assertIn("T+0000ms  ACTION       click Trade", timeline)
        self.assertIn("T+0014ms  DOM          route changed #/trade/BTC", timeline)
        self.assertIn("T+0031ms  REQUEST      GET /api/v1/market/prices", timeline)
        self.assertIn("T+0086ms  RESPONSE     200 OK (/api/v1/market/prices)", timeline)

    def test_browser_execution_channel_enum(self):
        """
        Refinement: Verifies BrowserExecutionChannel abstraction differentiates
        MANAGED, ATTACHED_CDP, and VIRTUAL transports.
        """
        from aiqa.src.knowledge.models import BrowserExecutionChannel
        self.assertEqual(BrowserExecutionChannel.MANAGED.value, "MANAGED")
        self.assertEqual(BrowserExecutionChannel.ATTACHED_CDP.value, "ATTACHED_CDP")
        self.assertEqual(BrowserExecutionChannel.VIRTUAL.value, "VIRTUAL")


if __name__ == "__main__":
    unittest.main()
