"""
Comprehensive Unit & Integration Test Suite for AIQA Phase 8:
Web Application Discovery, Workflow Modeling & UI Test Synthesis.

Verifies:
1. Safe read-only discovery of web surfaces and canonical workflows.
2. Strict prohibition of state-mutating actions during discovery (ReadOnlyDiscoveryPolicyError).
3. BrowserSession hydration with storage_state.json cookies and localStorage.
4. UITestSynthesizer compiles structured TestCase contracts with failure hypotheses (zero raw code from AI).
5. Deterministic PlaywrightRunner captures unified cross-layer telemetry (UI events + HTTP wire events).
6. Cross-layer discrepancy detection (API 500 failure vs UI success toast evaluates to REL-INV-001 VIOLATION).
7. UI idempotency / rapid multi-click concurrency handling (ORDER-IDEMPOTENCY-001).
8. Boundary input validation (zero and negative quantity rejects).
9. Full integration through TestCase -> PolicyResolver -> PlaywrightRunner -> EvidenceBundle -> InvariantEngine.
"""

import unittest
import os
import tempfile
import json
import time

from aiqa.src.discovery.web.models import (
    WebPage, UIElement, NavigationTransition, UICheckpoint, UIWorkflowStep, UIWorkflow, ApplicationModel,
    BackendInteraction, LocatorStrategy
)
from aiqa.src.discovery.web.browser_session import BrowserSession
from aiqa.src.discovery.web.discovery_service import WebDiscoveryService, ReadOnlyDiscoveryPolicyError
from aiqa.src.discovery.web.ui_synthesizer import UITestSynthesizer
from aiqa.src.execution.playwright_runner import PlaywrightRunner, VirtualDOM, DOMElement
from aiqa.src.execution.policy_gate import PolicyResolver
from aiqa.src.evaluation.invariant_engine import InvariantEngine
from aiqa.src.knowledge.models import TestCase, TestAction, ExpectedOutcome, TestProvenance, Mutation, HTTPEvent


class TestAIQAWebDiscoveryAndSynthesis(unittest.TestCase):
    """Rigorous test suite for Web Discovery, UI Workflow Modeling, Synthesis, and Cross-Layer Evidence."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.storage_state_path = os.path.join(self.temp_dir, "storage_state.json")
        with open(self.storage_state_path, "w", encoding="utf-8") as f:
            json.dump({
                "cookies": [
                    {"name": "cf_clearance", "value": "test_cf_token", "domain": "app.godark-dex.com", "path": "/"},
                    {"name": "session_id", "value": "test_jwt_session", "domain": "app.godark-dex.com", "path": "/"}
                ],
                "origins": [
                    {
                        "origin": "https://app.godark-dex.com",
                        "localStorage": [
                            {"name": "theme", "value": "dark"},
                            {"name": "layout", "value": "pro"},
                            {"name": "auth_token", "value": "secret_bearer_token"}
                        ]
                    }
                ]
            }, f)

        self.browser_session = BrowserSession(storage_state_path=self.storage_state_path)
        self.discovery_service = WebDiscoveryService(session=self.browser_session)
        self.synthesizer = UITestSynthesizer(target_environment="SIMULATION", execution_mode="SIMULATION")
        self.runner = PlaywrightRunner(storage_state_path=self.storage_state_path)
        self.invariant_engine = InvariantEngine()

    def test_01_web_discovery_service_read_only_model(self):
        """Test 1: WebDiscoveryService constructs canonical ApplicationModel in safe read-only mode."""
        app_model = self.discovery_service.discover_application_model()

        self.assertIsInstance(app_model, ApplicationModel)
        self.assertEqual(app_model.target_host, "app.godark-dex.com")
        self.assertEqual(app_model.provenance, "OBSERVED")
        self.assertGreaterEqual(len(app_model.pages), 4)
        routes = [p.route for p in app_model.pages.values()]
        self.assertIn("/", routes)
        self.assertIn("/trade", routes)
        self.assertIn("/funds", routes)
        self.assertIn("/account", routes)

        # Check canonical workflows
        self.assertIn("trade.place_order", app_model.workflows)
        self.assertIn("dashboard.view_markets", app_model.workflows)
        self.assertIn("account.view_profile", app_model.workflows)

        trade_wf = app_model.workflows["trade.place_order"]
        self.assertEqual(trade_wf.entrypoint, "/trade")
        self.assertGreaterEqual(len(trade_wf.steps), 4)
        self.assertIn("ORDER-IDEMPOTENCY-001", trade_wf.invariant_ids)
        self.assertIn("/api/v1/orders", trade_wf.related_apis)

        # Fingerprint stability
        fp1 = app_model.calculate_fingerprint()
        fp2 = app_model.calculate_fingerprint()
        self.assertEqual(fp1, fp2)
        self.assertEqual(len(fp1), 16)

    def test_02_read_only_discovery_policy_strictly_forbids_mutations(self):
        """Test 2: Discovery service strictly forbids executing state-mutating actions or clicking submit buttons."""
        with self.assertRaises(ReadOnlyDiscoveryPolicyError) as ctx:
            self.discovery_service.safe_click("#submit-order-btn")
        self.assertIn("DISCOVERY INVARIANT BREACH", str(ctx.exception))

        with self.assertRaises(ReadOnlyDiscoveryPolicyError) as ctx:
            self.discovery_service.safe_click("#withdraw-btn")
        self.assertIn("DISCOVERY INVARIANT BREACH", str(ctx.exception))

        # Safe read-only controls must succeed without error
        safe_result = self.discovery_service.safe_click("#layout-picker")
        self.assertTrue(safe_result["observed"])
        self.assertEqual(safe_result["target"], "#layout-picker")

    def test_03_browser_session_hydration_and_provenance(self):
        """Test 3: BrowserSession accurately hydrates cookies and localStorage from storage_state.json."""
        self.assertTrue(self.browser_session.is_authenticated)
        self.assertEqual(len(self.browser_session.cookies), 2)
        self.assertIn("cf_clearance", [c["name"] for c in self.browser_session.cookies])
        self.assertEqual(self.browser_session.local_storage.get("theme"), "dark")
        self.assertEqual(self.browser_session.local_storage.get("layout"), "pro")

        dom = self.browser_session.create_virtual_dom()
        self.assertEqual(dom.local_storage.get("layout"), "pro")
        self.assertEqual(len(dom.cookies), 2)

    def test_04_ui_test_synthesizer_compiles_formal_contracts(self):
        """Test 4: UITestSynthesizer compiles canonical UIWorkflows into formal TestCase contracts with hypotheses."""
        app_model = self.discovery_service.discover_application_model()
        trade_wf = app_model.workflows["trade.place_order"]

        tests = self.synthesizer.synthesize_tests_from_workflow(trade_wf)
        self.assertGreaterEqual(len(tests), 6)

        # Verify no raw code was written; every test is a structured TestCase contract
        test_ids = [t.id for t in tests]
        self.assertIn("UI-TRADE.PLACE_ORDER-CANONICAL", test_ids)
        self.assertIn("UI-TRADE.PLACE_ORDER-MUT-ZERO-QTY", test_ids)
        self.assertIn("UI-TRADE.PLACE_ORDER-MUT-NEG-QTY", test_ids)
        self.assertIn("UI-TRADE.PLACE_ORDER-MUT-MAX-QTY", test_ids)
        self.assertIn("UI-TRADE.PLACE_ORDER-MUT-DOUBLE-CLICK", test_ids)
        self.assertIn("UI-TRADE.PLACE_ORDER-MUT-CROSS-LAYER-500", test_ids)

        # Inspect H1 (zero quantity)
        zero_qty_test = next(t for t in tests if t.id == "UI-TRADE.PLACE_ORDER-MUT-ZERO-QTY")
        self.assertIn("Zero quantity", zero_qty_test.hypothesis)
        self.assertEqual(zero_qty_test.parameters["mutated_value"], "0")
        self.assertIn("ORD-INV-005", zero_qty_test.invariant_ids)
        self.assertEqual(zero_qty_test.provenance.generated_by, "ui_synthesizer")

    def test_05_playwright_runner_executes_canonical_workflow(self):
        """Test 5: PlaywrightRunner executes canonical test case, emits UI events and correlated HTTP events."""
        app_model = self.discovery_service.discover_application_model()
        canonical_test = self.synthesizer._compile_canonical_test(app_model.workflows["trade.place_order"])

        evidence = self.runner.execute(canonical_test)
        self.assertTrue(evidence.policy_decision["approved"])
        self.assertEqual(evidence.runner_type, "PlaywrightRunner")
        self.assertEqual(evidence.target_host, "app.godark-dex.com")
        self.assertGreaterEqual(len(evidence.ui_events), 4)

        # Check correlated HTTP event from order submission
        self.assertEqual(len(evidence.http_events), 1)
        http_evt = evidence.http_events[0]
        self.assertEqual(http_evt.method, "POST")
        self.assertEqual(http_evt.url, "/api/v1/orders")
        self.assertEqual(http_evt.status_code, 200)

        # Invariant check: ORD-INV-005 passes on valid quantity and price
        passed, violated = self.invariant_engine.evaluate(canonical_test, evidence)
        self.assertIn("ORD-INV-005", passed)
        self.assertEqual(len(violated), 0)

    def test_06_cross_layer_discrepancy_evaluates_to_rel_inv_001_violation(self):
        """Test 6: Cross-layer honesty check: when API returns 500 but UI shows success toast, REL-INV-001 is VIOLATED."""
        app_model = self.discovery_service.discover_application_model()
        cross_layer_test = self.synthesizer._create_cross_layer_discrepancy_test(
            app_model.workflows["trade.place_order"],
            test_id="UI-TRADE-CROSS-LAYER-500",
            hypothesis="When backend API returns 500, UI must not lie and claim order placed successfully.",
            simulated_backend_status=500,
            invariant_ids=["REL-INV-001"]
        )

        evidence = self.runner.execute(cross_layer_test)
        self.assertEqual(len(evidence.http_events), 1)
        self.assertEqual(evidence.http_events[0].status_code, 500)

        # Verify UI toast lied and claimed success
        toasts = [e.action_data.get("toast") for e in evidence.ui_events if "toast" in e.action_data]
        self.assertIn("Order Placed Successfully", toasts)

        # Evaluate against InvariantEngine
        passed, violated = self.invariant_engine.evaluate(cross_layer_test, evidence)
        self.assertIn("REL-INV-001", violated, "REL-INV-001 must be violated when backend 500 occurs with UI success toast")
        self.assertNotIn("REL-INV-001", passed)

    def test_07_idempotency_mitigation_on_rapid_double_clicks(self):
        """Test 7: Concurrency & Idempotency: debounced UI allows at most one backend order submission."""
        app_model = self.discovery_service.discover_application_model()
        rapid_click_test = self.synthesizer._create_rapid_click_test(
            app_model.workflows["trade.place_order"],
            test_id="UI-TRADE-RAPID-DOUBLE-CLICK",
            hypothesis="Rapid double click on place order button is debounced to exactly 1 submission.",
            click_count=2,
            invariant_ids=["ORDER-IDEMPOTENCY-001", "IDEM-INV-001"]
        )

        # Case A: Standard debouncing enabled -> exactly 1 HTTP event emitted
        evidence_debounced = self.runner.execute(rapid_click_test)
        self.assertEqual(len(evidence_debounced.http_events), 1, "Debounced button must only trigger 1 POST request")
        passed, violated = self.invariant_engine.evaluate(rapid_click_test, evidence_debounced)
        self.assertIn("ORDER-IDEMPOTENCY-001", passed)
        self.assertEqual(len(violated), 0)

        # Case B: Simulate defective UI without debouncing -> triggers duplicate POST requests
        rapid_click_test_buggy = self.synthesizer._create_rapid_click_test(
            app_model.workflows["trade.place_order"],
            test_id="UI-TRADE-RAPID-DOUBLE-CLICK-BUGGY",
            hypothesis="Unprotected button allows duplicate requests, violating idempotency.",
            click_count=2,
            invariant_ids=["ORDER-IDEMPOTENCY-001"]
        )
        rapid_click_test_buggy.parameters["simulate_unprotected_submission"] = True
        evidence_buggy = self.runner.execute(rapid_click_test_buggy)
        self.assertEqual(len(evidence_buggy.http_events), 2, "Unprotected button must emit 2 HTTP events")

        passed_buggy, violated_buggy = self.invariant_engine.evaluate(rapid_click_test_buggy, evidence_buggy)
        self.assertIn("ORDER-IDEMPOTENCY-001", violated_buggy, "ORDER-IDEMPOTENCY-001 must be violated on duplicate orders")

    def test_08_boundary_input_validation_zero_quantity(self):
        """Test 8: Zero quantity input is blocked cleanly by client-side validation without sending network request."""
        app_model = self.discovery_service.discover_application_model()
        zero_qty_test = self.synthesizer._create_input_mutation_test(
            app_model.workflows["trade.place_order"],
            test_id="UI-TRADE-ZERO-QTY",
            hypothesis="Zero quantity must be rejected before network transmission.",
            target_selector="#order-amount-input",
            mutated_value="0",
            operator="BOUNDARY",
            expected_error="Quantity must be greater than zero",
            invariant_ids=["ORD-INV-005"]
        )

        evidence = self.runner.execute(zero_qty_test)
        # Client validation blocked network submission
        self.assertEqual(len(evidence.http_events), 0, "No network request should be made on zero quantity")
        self.assertTrue(any(e.status == "ERROR" for e in evidence.ui_events))

        passed, violated = self.invariant_engine.evaluate(zero_qty_test, evidence)
        self.assertIn("ORD-INV-005", passed)
        self.assertEqual(len(violated), 0)

    def test_09_full_suite_synthesis_across_all_workflows(self):
        """Test 9: Synthesizer compiles full multi-module suite across all discovered workflows."""
        app_model = self.discovery_service.discover_application_model()
        full_suite = self.synthesizer.synthesize_suite(app_model)

        self.assertGreaterEqual(len(full_suite), 8)
        modules = {t.module_id for t in full_suite}
        self.assertIn("m5_order_management", modules)
        self.assertIn("m7_interaction_resilience", modules)
        self.assertIn("m1_onboarding", modules)

        # Check every test satisfies first-class contract
        for test in full_suite:
            self.assertIsNotNone(test.id)
            self.assertIsNotNone(test.hypothesis)
            self.assertGreater(len(test.actions), 0)
            self.assertEqual(test.execution_type, "ui")
            self.assertEqual(test.provenance.generated_by, "ui_synthesizer")

    def test_10_adversarial_dynamic_dom_discovery_selector_rename(self):
        """Adversarial Test A: When #order-amount-input is replaced with #quantity-input, discovery and synthesis dynamically adapt."""
        dom = self.browser_session.create_virtual_dom()
        dom.remove_element("#order-amount-input")
        dom.add_element(DOMElement(
            tag="input",
            selector="#quantity-input",
            attributes={"id": "quantity-input", "placeholder": "Quantity", "data-testid": "order-quantity", "role": "textbox"},
            route="/trade"
        ))

        dynamic_service = WebDiscoveryService(session=self.browser_session, dom=dom)
        model = dynamic_service.discover_application_model()

        # 1. Page elements on /trade MUST contain #quantity-input and MUST NOT contain #order-amount-input
        trade_page = model.pages["trade"]
        trade_selectors = [el.selector for el in trade_page.elements]
        self.assertIn("#quantity-input", trade_selectors, "Dynamic discovery must discover #quantity-input")
        self.assertNotIn("#order-amount-input", trade_selectors, "Removed element must not appear in discovered elements")

        # 2. Canonical workflow MUST dynamically bind step 4 to #quantity-input
        trade_wf = model.workflows["trade.place_order"]
        fill_step = next(s for s in trade_wf.steps if s.action == "fill" and s.step_id == "step_4_fill_qty")
        self.assertEqual(fill_step.target, "#quantity-input")

        # 3. Checkpoint expected_selectors MUST reflect #quantity-input
        chk_pre = next(c for c in trade_wf.checkpoints if c.checkpoint_id == "chk_trade_pre_submit")
        self.assertIn("#quantity-input", chk_pre.expected_selectors)
        self.assertNotIn("#order-amount-input", chk_pre.expected_selectors)

        # 4. Synthesized input mutation tests MUST target #quantity-input
        synthesized_tests = self.synthesizer.synthesize_tests_from_workflow(trade_wf)
        zero_test = next(t for t in synthesized_tests if t.id == "UI-TRADE.PLACE_ORDER-MUT-ZERO-QTY")
        self.assertEqual(zero_test.parameters["mutated_selector"], "#quantity-input")
        zero_fill_action = next(a for a in zero_test.actions if a.action_type in ("fill", "type") and a.target == "#quantity-input")
        self.assertEqual(zero_fill_action.payload["value"], "0")

    def test_11_adversarial_unknown_element_discovery(self):
        """Adversarial Test B: Discovery discovers arbitrary unknown elements without hardcoded catalog bias."""
        dom = self.browser_session.create_virtual_dom()
        dom.add_element(DOMElement(
            tag="button",
            selector="#experimental-toggle",
            text="Beta Mode",
            attributes={"id": "experimental-toggle", "role": "button", "data-testid": "exp-toggle"},
            route="/"
        ))

        dynamic_service = WebDiscoveryService(session=self.browser_session, dom=dom)
        model = dynamic_service.discover_application_model()

        dash_page = model.pages["dashboard"]
        dash_selectors = [el.selector for el in dash_page.elements]
        self.assertIn("#experimental-toggle", dash_selectors, "Dynamic crawler must discover #experimental-toggle")

        exp_el = next(el for el in dash_page.elements if el.selector == "#experimental-toggle")
        self.assertEqual(exp_el.type, "button")
        self.assertEqual(exp_el.label, "Beta Mode")
        self.assertIn("click", exp_el.actions)

    def test_12_progression_1_dashboard_smoke_read_only(self):
        """Progression Test 1: Dashboard smoke verification (pure read-only inspection, zero mutations)."""
        app_model = self.discovery_service.discover_application_model()
        dash_wf = app_model.workflows["dashboard.view_markets"]
        test = self.synthesizer._compile_canonical_test(dash_wf)

        evidence = self.runner.execute(test)
        self.assertTrue(evidence.policy_decision["approved"])
        self.assertEqual(len(evidence.http_events), 0, "Read-only smoke test must emit zero network mutations")
        self.assertGreaterEqual(len(evidence.ui_events), 2)
        self.assertFalse(evidence.state_snapshots[0].diff.get("storage_diff"))

    def test_13_progression_2_navigation_resilience(self):
        """Progression Test 2: Navigation resilience through history transitions (Dashboard -> Trade -> Back -> Forward)."""
        app_model = self.discovery_service.discover_application_model()
        dash_wf = app_model.workflows["dashboard.view_markets"]
        nav_test = self.synthesizer._create_navigation_mutation_test(
            dash_wf,
            test_id="UI-NAV-RESILIENCE-001",
            hypothesis="Rapid router transitions preserve view state without client corruption.",
            mutation_type="rapid_route_toggle",
            invariant_ids=["REL-INV-001"]
        )

        evidence = self.runner.execute(nav_test)
        self.assertTrue(evidence.policy_decision["approved"])
        self.assertTrue(all(e.status == "SUCCESS" for e in evidence.ui_events))
        # Verify chronological sequence in ui_events
        actions = [e.event_type for e in evidence.ui_events]
        self.assertEqual(actions, ["navigate", "navigate", "history_back", "history_forward", "assert_visible"])

    def test_14_progression_3_market_data_consistency(self):
        """Progression Test 3: Market data consistency between UI display and GET API response."""
        test_matching = TestCase(
            id="UI-MARKET-DATA-CONSISTENCY-MATCH",
            hypothesis="Displayed trading panel price matches live ticker GET response.",
            endpoint="/trade",
            actions=[
                TestAction(action_type="navigate", target="/trade"),
                TestAction(action_type="assert_visible", target="#trade-panel")
            ],
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=["REL-INV-001"],
            parameters={"market_price": 65000.0, "ui_price": 65000.0},
            execution_type="ui",
            execution_mode="SIMULATION",
            target_environment="SIMULATION"
        )
        ev_match = self.runner.execute(test_matching)
        ev_match.http_events.append(HTTPEvent(
            method="GET",
            url="/api/v1/market/prices",
            status_code=200,
            response_body={"symbol": "BTC/USDC", "price": 65000.0}
        ))
        passed, violated = self.invariant_engine.evaluate(test_matching, ev_match)
        self.assertIn("REL-INV-001", passed)
        self.assertEqual(len(violated), 0)

    def test_15_progression_4_invalid_order_boundary_zero_and_negative(self):
        """Progression Test 4: Boundary inputs (0 and -0.5 quantity) rejected cleanly by client validation (0 wire orders)."""
        app_model = self.discovery_service.discover_application_model()
        trade_wf = app_model.workflows["trade.place_order"]

        for invalid_val in ["0", "-0.5"]:
            test = self.synthesizer._create_input_mutation_test(
                trade_wf,
                test_id=f"UI-BOUNDARY-QTY-{invalid_val.replace('.', '_').replace('-', 'NEG_')}",
                hypothesis=f"Quantity '{invalid_val}' rejected at client layer before network dispatch.",
                target_selector="#order-amount-input",
                mutated_value=invalid_val,
                operator="BOUNDARY",
                expected_error="Quantity must be greater than zero",
                invariant_ids=["ORD-INV-005"]
            )
            evidence = self.runner.execute(test)
            self.assertEqual(len(evidence.http_events), 0, f"Expected 0 HTTP events for invalid quantity {invalid_val}")
            self.assertTrue(any(e.status == "ERROR" for e in evidence.ui_events))

            # Policy resolver check: safe client boundary probe is policy-approved even under live policy
            policy_res = self.runner.policy_resolver.resolve(test)
            self.assertTrue(policy_res.approved, "Safe client-blocked probe must be approved by policy resolver")

    def test_16_progression_5_fault_injection_provenance_integrity(self):
        """Progression Test 5: Fault injection is recorded with explicit provenance (fault_source='LOCAL_BROWSER_INTERCEPTION')."""
        app_model = self.discovery_service.discover_application_model()
        trade_wf = app_model.workflows["trade.place_order"]
        fault_test = self.synthesizer._create_cross_layer_discrepancy_test(
            trade_wf,
            test_id="UI-FAULT-INJECTION-500",
            hypothesis="Backend 500 fault injection must have truthful provenance and not claim real server failure.",
            simulated_backend_status=500,
            invariant_ids=["REL-INV-001"]
        )

        evidence = self.runner.execute(fault_test)
        self.assertTrue(evidence.fault_injection, "Evidence must be tagged with fault_injection=True")
        self.assertEqual(evidence.fault_source, "LOCAL_BROWSER_INTERCEPTION")
        self.assertFalse(evidence.network_execution, "Local fault injection must not claim real network execution")
        self.assertEqual(evidence.http_events[0].status_code, 500)

    def test_17_live_account_safety_policy_blocks_live_order_mutation(self):
        """Test 17: LiveAccountSafetyPolicy strictly blocks mutating order placement against live target."""
        app_model = self.discovery_service.discover_application_model()
        trade_wf = app_model.workflows["trade.place_order"]
        canonical_test = self.synthesizer._compile_canonical_test(trade_wf)

        # Mutate configuration to LIVE target
        canonical_test.execution_mode = "LIVE"
        canonical_test.target_environment = "LIVE"
        canonical_test.target_url = "https://app.godark-dex.com/trade"
        canonical_test.parameters["mutated_value"] = "0.5"

        evidence = self.runner.execute(canonical_test)
        self.assertFalse(evidence.policy_decision["approved"])
        self.assertEqual(evidence.policy_decision["policy_name"], "LiveAccountSafetyPolicy")
        self.assertIn("LIVE ACCOUNT SAFETY POLICY", evidence.policy_decision["reason"])
        self.assertEqual(len(evidence.http_events), 0, "No network calls allowed when blocked by safety policy")


if __name__ == "__main__":
    unittest.main()
