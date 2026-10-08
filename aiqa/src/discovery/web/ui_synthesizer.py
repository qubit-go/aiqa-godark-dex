"""
UI Test Synthesis & Workflow Mutation Engine for AIQA.
Transforms canonical UIWorkflows and ApplicationModels into formal TestCase candidates.
Generates structured failure hypotheses and deterministically mutates UI interaction workflows.

ARCHITECTURAL INVARIANT:
AI synthesizes hypotheses and compiles them into TestCase contracts.
It does NOT write raw Playwright scripts.
Test execution is strictly governed by:
TestCase -> PolicyResolver -> PlaywrightRunner -> EvidenceBundle -> VerdictEngine.
"""

from typing import List, Dict, Any, Optional
import copy
import time
import hashlib

from aiqa.src.knowledge.models import (
    TestCase, TestAction, ExpectedOutcome, TestProvenance, Mutation, ExecutionMode, TargetEnvironment
)
from aiqa.src.discovery.web.models import UIWorkflow, UIWorkflowStep, ApplicationModel


class UITestSynthesizer:
    """
    Synthesizes first-class TestCase objects from discovered UIWorkflows.
    Generates hypotheses covering boundary inputs, rapid multi-clicks, timing, navigation,
    and cross-layer UI/API consistency.
    """

    def __init__(self, target_environment: str = "SIMULATION", execution_mode: str = "SIMULATION"):
        self.target_environment = target_environment
        self.execution_mode = execution_mode

    def synthesize_tests_from_workflow(self, workflow: UIWorkflow) -> List[TestCase]:
        """
        Takes a canonical UIWorkflow and generates a comprehensive suite of mutated TestCase candidates.
        """
        tests: List[TestCase] = []

        # 1. Base Canonical Happy Path Test
        base_test = self._compile_canonical_test(workflow)
        tests.append(base_test)

        # 2. Boundary / Input Mutation Hypotheses (H1, H2, H3)
        if "trade" in workflow.workflow_id or "order" in workflow.workflow_id:
            # Extract target quantity selector dynamically from workflow steps
            qty_selector = "#order-amount-input"
            for s in workflow.steps:
                if s.action in ("fill", "type") and any(k in s.target.lower() for k in ("quantity", "qty", "amount", "size")):
                    qty_selector = s.target
                    break

            tests.append(self._create_input_mutation_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-ZERO-QTY",
                hypothesis="Zero quantity in order entry must be rejected cleanly by client validation without network submission.",
                target_selector=qty_selector,
                mutated_value="0",
                operator="BOUNDARY",
                expected_error="Quantity must be greater than zero",
                invariant_ids=["ORD-INV-005"]
            ))

            tests.append(self._create_input_mutation_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-NEG-QTY",
                hypothesis="Negative quantity in order entry must be strictly blocked by input validation.",
                target_selector=qty_selector,
                mutated_value="-0.5",
                operator="BOUNDARY",
                expected_error="Negative quantity prohibited",
                invariant_ids=["ORD-INV-005", "FUNDS-INV-001"]
            ))

            tests.append(self._create_input_mutation_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-MAX-QTY",
                hypothesis="Extreme quantity overflow exceeding balance must disable order submission.",
                target_selector=qty_selector,
                mutated_value="999999999",
                operator="BOUNDARY",
                expected_error="Insufficient balance for order",
                invariant_ids=["ORD-INV-001"]
            ))

            # 3. Concurrency / Timing Hypotheses (H4, H5)
            tests.append(self._create_rapid_click_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-DOUBLE-CLICK",
                hypothesis="Rapid double-clicking the Buy/Submit button must be idempotent and submit at most one order.",
                click_count=2,
                invariant_ids=["ORDER-IDEMPOTENCY-001", "IDEM-INV-001"]
            ))

            tests.append(self._create_rapid_click_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-BURST-10X",
                hypothesis="High-frequency burst clicking (10 clicks) on order submit must not trigger race conditions or multiple backend calls.",
                click_count=10,
                invariant_ids=["ORDER-IDEMPOTENCY-001", "IDEM-INV-001"]
            ))

            # 4. Navigation & State Persistence Hypotheses (H6, H7)
            tests.append(self._create_navigation_mutation_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-NAV-BACK",
                hypothesis="Browser back navigation after order entry form completion must preserve entered input state without premature execution.",
                mutation_type="history_back",
                invariant_ids=["ORD-INV-005"]
            ))

            # 5. Cross-Layer API Discrepancy Hypothesis (H9)
            tests.append(self._create_cross_layer_discrepancy_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-CROSS-LAYER-500",
                hypothesis="When backend API returns 500 server crash on order submission, UI must NOT display success toast or deduct local balance.",
                simulated_backend_status=500,
                invariant_ids=["REL-INV-001", "FUNDS-INV-001"]
            ))

        elif "dashboard" in workflow.workflow_id:
            tests.append(self._create_navigation_mutation_test(
                workflow,
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-RAPID-NAV",
                hypothesis="Rapid back-and-forth route navigation between Dashboard and Trade must not crash the single-page application router.",
                mutation_type="rapid_route_toggle",
                invariant_ids=["REL-INV-001"]
            ))

        elif "account" in workflow.workflow_id:
            tests.append(TestCase(
                id=f"UI-{workflow.workflow_id.upper()}-MUT-UNAUTH-REDIRECT",
                test_id=f"UI-{workflow.workflow_id.upper()}-MUT-UNAUTH-REDIRECT",
                module_id="m1_onboarding",
                perspective="SECURITY",
                hypothesis="Unauthenticated navigation to account profile surface must redirect to login without leaking user data in DOM.",
                actions=[
                    TestAction(action_type="navigate", target="/account", payload={"strip_auth": True}),
                    TestAction(action_type="assert_visible", target="#root")
                ],
                expected_outcomes=[
                    ExpectedOutcome(description="Redirected or unauthenticated indicator displayed", status_code=200)
                ],
                invariant_ids=["AUTH-INV-003"],
                parameters={"strip_auth": True, "endpoint": "/account"},
                execution_type="ui",
                execution_mode=self.execution_mode,
                target_environment=self.target_environment,
                endpoint="/account",
                risk="HIGH",
                provenance=TestProvenance(
                    generated_by="ui_synthesizer",
                    generation_reason="unauthenticated_boundary_test",
                    source_module="m1_onboarding"
                )
            ))

        return tests

    def synthesize_suite(self, app_model: ApplicationModel) -> List[TestCase]:
        """Synthesizes comprehensive test suite across all discovered workflows in the application model."""
        all_tests = []
        for wf_id, wf in app_model.workflows.items():
            wf_tests = self.synthesize_tests_from_workflow(wf)
            all_tests.extend(wf_tests)
        return all_tests

    def _compile_canonical_test(self, workflow: UIWorkflow) -> TestCase:
        """Compiles canonical happy-path TestCase from workflow steps."""
        actions = []
        for s in workflow.steps:
            actions.append(TestAction(
                action_type=s.action,
                target=s.target,
                payload=s.payload,
                description=s.description
            ))

        return TestCase(
            id=f"UI-{workflow.workflow_id.upper()}-CANONICAL",
            test_id=f"UI-{workflow.workflow_id.upper()}-CANONICAL",
            module_id="m5_order_management" if "trade" in workflow.workflow_id else "m1_onboarding",
            perspective="UI",
            hypothesis=f"Canonical user workflow '{workflow.name}' completes successfully through deterministic UI interaction.",
            preconditions=list(workflow.preconditions),
            actions=actions,
            expected_outcomes=[
                ExpectedOutcome(description="All workflow steps executed without DOM error or unhandled crash", status_code=200)
            ],
            invariant_ids=list(workflow.invariant_ids),
            parameters={"steps": [s.to_dict() for s in workflow.steps], "workflow_id": workflow.workflow_id},
            execution_type="ui",
            execution_mode=self.execution_mode,
            target_environment=self.target_environment,
            endpoint=workflow.entrypoint,
            risk="MEDIUM",
            provenance=TestProvenance(
                generated_by="ui_synthesizer",
                generation_reason="canonical_workflow_seed",
                source_module="web_discovery"
            )
        )

    def _create_input_mutation_test(
        self,
        workflow: UIWorkflow,
        test_id: str,
        hypothesis: str,
        target_selector: str,
        mutated_value: Any,
        operator: str,
        expected_error: str,
        invariant_ids: List[str]
    ) -> TestCase:
        """Mutates an input field within the workflow steps."""
        actions = []
        for s in workflow.steps:
            payload = dict(s.payload)
            if s.target == target_selector and s.action in ("fill", "type"):
                payload["value"] = mutated_value
            actions.append(TestAction(
                action_type=s.action,
                target=s.target,
                payload=payload,
                description=s.description
            ))

        mut = Mutation(
            operator=operator,
            description=f"Mutated field {target_selector} to '{mutated_value}'",
            target_field=target_selector,
            original_value="0.1",
            mutated_value=mutated_value
        )

        return TestCase(
            id=test_id,
            test_id=test_id,
            module_id="m5_order_management",
            perspective="UI",
            hypothesis=hypothesis,
            preconditions=list(workflow.preconditions),
            actions=actions,
            expected_outcomes=[
                ExpectedOutcome(description=expected_error, status_code=200)
            ],
            invariant_ids=invariant_ids,
            mutations=[mut],
            parameters={
                "steps": [{"action": a.action_type, "target": a.target, "payload": a.payload} for a in actions],
                "mutated_selector": target_selector,
                "mutated_value": mutated_value
            },
            execution_type="ui",
            execution_mode=self.execution_mode,
            target_environment=self.target_environment,
            endpoint=workflow.entrypoint,
            risk="HIGH",
            provenance=TestProvenance(
                generated_by="ui_synthesizer",
                generation_reason="input_boundary_mutation",
                source_module="m5_order_management"
            )
        )

    def _create_rapid_click_test(
        self,
        workflow: UIWorkflow,
        test_id: str,
        hypothesis: str,
        click_count: int,
        invariant_ids: List[str]
    ) -> TestCase:
        """Creates a timing/concurrency mutation with multiple rapid clicks on submission control."""
        actions = []
        submit_target = "#submit-order-btn"
        for s in workflow.steps:
            if s.action == "click" and any(k in s.target.lower() for k in ("submit", "order", "place")):
                submit_target = s.target
                break

        for s in workflow.steps:
            if s.action == "click" and s.target == submit_target:
                for i in range(click_count):
                    actions.append(TestAction(
                        action_type="click",
                        target=s.target,
                        payload={"burst_index": i, "rapid": True},
                        description=f"Rapid click #{i+1} on {s.target}"
                    ))
            else:
                actions.append(TestAction(
                    action_type=s.action,
                    target=s.target,
                    payload=s.payload,
                    description=s.description
                ))

        mut = Mutation(
            operator="CONCURRENCY",
            description=f"Injected {click_count} rapid consecutive clicks on submission control",
            target_field=submit_target,
            original_value=1,
            mutated_value=click_count
        )

        return TestCase(
            id=test_id,
            test_id=test_id,
            module_id="m5_order_management",
            perspective="RELIABILITY",
            hypothesis=hypothesis,
            preconditions=list(workflow.preconditions),
            actions=actions,
            expected_outcomes=[
                ExpectedOutcome(description="At most one order submitted despite rapid duplicate clicks", status_code=200)
            ],
            invariant_ids=invariant_ids,
            mutations=[mut],
            parameters={
                "steps": [{"action": a.action_type, "target": a.target, "payload": a.payload} for a in actions],
                "click_concurrency": click_count
            },
            execution_type="ui",
            execution_mode=self.execution_mode,
            target_environment=self.target_environment,
            endpoint=workflow.entrypoint,
            risk="HIGH",
            provenance=TestProvenance(
                generated_by="ui_synthesizer",
                generation_reason="rapid_click_concurrency_mutation",
                source_module="m5_order_management"
            )
        )

    def _create_navigation_mutation_test(
        self,
        workflow: UIWorkflow,
        test_id: str,
        hypothesis: str,
        mutation_type: str,
        invariant_ids: List[str]
    ) -> TestCase:
        """Injects browser navigation mutations (history back, forward, route toggling)."""
        actions = []
        if mutation_type == "history_back":
            for s in workflow.steps:
                actions.append(TestAction(action_type=s.action, target=s.target, payload=s.payload, description=s.description))
            # Inject history back and forward
            actions.append(TestAction(action_type="history_back", target="window.history", description="Browser back navigation"))
            actions.append(TestAction(action_type="history_forward", target="window.history", description="Browser forward navigation"))
        elif mutation_type == "rapid_route_toggle":
            actions = [
                TestAction(action_type="navigate", target="/", description="Navigate to dashboard"),
                TestAction(action_type="navigate", target="/trade", description="Navigate to trade"),
                TestAction(action_type="history_back", target="window.history", description="Browser back to dashboard"),
                TestAction(action_type="history_forward", target="window.history", description="Browser forward to trade"),
                TestAction(action_type="assert_visible", target="#trade-panel", description="Verify trade panel intact")
            ]

        return TestCase(
            id=test_id,
            test_id=test_id,
            module_id="m7_interaction_resilience",
            perspective="RELIABILITY",
            hypothesis=hypothesis,
            actions=actions,
            expected_outcomes=[
                ExpectedOutcome(description="Navigation completes cleanly without client crash or corrupt state", status_code=200)
            ],
            invariant_ids=invariant_ids,
            parameters={"steps": [{"action": a.action_type, "target": a.target, "payload": a.payload} for a in actions]},
            execution_type="ui",
            execution_mode=self.execution_mode,
            target_environment=self.target_environment,
            endpoint=workflow.entrypoint,
            risk="MEDIUM",
            provenance=TestProvenance(
                generated_by="ui_synthesizer",
                generation_reason="navigation_state_mutation",
                source_module="m7_interaction_resilience"
            )
        )

    def _create_cross_layer_discrepancy_test(
        self,
        workflow: UIWorkflow,
        test_id: str,
        hypothesis: str,
        simulated_backend_status: int,
        invariant_ids: List[str]
    ) -> TestCase:
        """Simulates an API 500 error behind a UI order submission to test cross-layer honesty."""
        actions = []
        for s in workflow.steps:
            actions.append(TestAction(action_type=s.action, target=s.target, payload=s.payload, description=s.description))

        mut = Mutation(
            operator="FAULT_INJECTION",
            description=f"Simulated API {simulated_backend_status} failure during order submission",
            target_field="backend_api_response",
            original_value=200,
            mutated_value=simulated_backend_status
        )

        return TestCase(
            id=test_id,
            test_id=test_id,
            module_id="m7_interaction_resilience",
            perspective="RELIABILITY",
            hypothesis=hypothesis,
            actions=actions,
            expected_outcomes=[
                ExpectedOutcome(description="UI displays error banner and does not confirm order or decrement balance", status_code=simulated_backend_status)
            ],
            invariant_ids=invariant_ids,
            mutations=[mut],
            parameters={
                "steps": [{"action": a.action_type, "target": a.target, "payload": a.payload} for a in actions],
                "simulate_api_status": simulated_backend_status,
                "correlated_api": "/api/v1/orders"
            },
            execution_type="ui",
            execution_mode=self.execution_mode,
            target_environment=self.target_environment,
            endpoint=workflow.entrypoint,
            risk="CRITICAL",
            provenance=TestProvenance(
                generated_by="ui_synthesizer",
                generation_reason="cross_layer_discrepancy_mutation",
                source_module="m7_interaction_resilience"
            )
        )
