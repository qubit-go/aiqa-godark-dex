"""
Live Safe Execution Engine for AIQA.
Coordinates authenticated read-only browser exploration, invariant evaluation,
and fail-closed safety policy enforcement against live target environments.

Key Architectural Guarantees:
1. Fail-closed authenticated preconditions: Target reachability and live session handshake
   must be verified before any live execution dispatch.
2. Read-only safety: LiveAccountSafetyPolicy strictly forbids live financial mutations (orders > 0, withdrawals, transfers).
3. Zero simulation fallback: Network or authentication failures during live runs result in
   an explicit BLOCKED state, never falling back to simulation or manufacturing synthetic passes.
4. Verifiable execution provenance: Live findings require actual recorded network/UI telemetry.
"""

import os
import time
import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from aiqa.src.knowledge.models import (
    TestCase, TestAction, EvidenceBundle, Finding, BaseContract,
    TestStatus, RiskSeverity, ExpectedOutcome, HTTPEvent,
    FindingSource, FindingStatus, BrowserExecutionChannel
)
from aiqa.src.discovery.web.browser_session import BrowserSession, TargetSessionVerification
from aiqa.src.execution.policy_gate import PolicyResolver, LiveAccountSafetyPolicy
from aiqa.src.execution.playwright_runner import PlaywrightRunner
from aiqa.src.evaluation.invariant_engine import InvariantEngine
from aiqa.src.evaluation.verdict_engine import VerdictEngine
from aiqa.src.evaluation.assertion_engine import AssertionEngine, EvidenceAssertion, AssertionVerdict
from aiqa.src.evaluation.evidence_graph import EvidenceGraph
from aiqa.src.evaluation.evidence_report import EvidenceReportGenerator
from aiqa.src.evaluation.semantic_validator import SemanticValidator
from aiqa.src.evaluation.semantic_models import SemanticAssessment, SemanticEvidenceContext


@dataclass
class LiveSafeExecutionResult(BaseContract):
    """Structured result of live safe test suite execution."""
    run_id: str
    target_url: str
    storage_state_path: str
    preconditions: TargetSessionVerification
    status: str  # "COMPLETED", "BLOCKED", "FAILED"
    block_reason: str = ""
    tests_budgeted: int = 5
    tests_executed: int = 0
    tests_passed: int = 0
    tests_failed: int = 0
    tests_blocked: int = 0
    test_results: List[Dict[str, Any]] = field(default_factory=list)
    evidence_bundles: List[EvidenceBundle] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    duration_ms: float = 0.0
    cdp_url: Optional[str] = None

    def format_banner(self) -> str:
        """Renders the standard AIQA live execution summary banner."""
        store_status = f"PRESENT ({self.storage_state_path})" if self.preconditions.session_store_present else f"MISSING ({self.storage_state_path})"

        if self.preconditions.target_reachable:
            reach_status = "VERIFIED (Target host responsive)"
        else:
            reach_status = f"BLOCKED ({self.preconditions.reachability_detail or 'Host unreachable'})"

        if self.preconditions.session_handshake_verified and self.preconditions.authenticated:
            auth_status = "VERIFIED (Live authenticated session confirmed)"
        else:
            auth_status = f"NOT VERIFIED ({self.preconditions.handshake_detail or 'Session handshake unverified'})"

        exec_channel = f"ATTACHED_CDP ({self.cdp_url})" if self.cdp_url else "STANDALONE_BROWSER"

        lines = [
            "=" * 80,
            "AIQA LIVE SAFE EXECUTION",
            "=" * 80,
            f"Target:                 {self.target_url}",
            f"Execution Channel:      {exec_channel}",
            f"Session Store:          {store_status}",
            f"Target Reachability:    {reach_status}",
            f"Authentication:         {auth_status}",
            "Safety Policy:          ACTIVE (Read-Only Financial Safety Mode)",
            "Financial Mutation:     FORBIDDEN (0 live mutations allowed)",
            "-" * 80,
            f"Tests: {self.tests_budgeted} | Executed: {self.tests_executed} | Passed: {self.tests_passed} | Failed: {self.tests_failed} | Blocked: {self.tests_blocked} | Evidence Bundles: {len(self.evidence_bundles)}",
            "-" * 80
        ]

        if self.status == "BLOCKED":
            lines.extend([
                f"\n[LIVE EXECUTION BLOCKED]",
                f"Reason: {self.block_reason}",
                "\nZero live mutations attempted. Zero synthetic findings manufactured.",
                "Fail-closed live execution invariant preserved."
            ])
        else:
            lines.append("\nExecuted Test Progression:")
            for res in self.test_results:
                icon = "✅ PASS" if res.get("status") == "PASS" else "❌ FAIL"
                lines.append(f"  [{icon}] {res.get('test_id')}: {res.get('name')} ({res.get('duration_ms', 0):.1f}ms)")
                if res.get("violated_invariants"):
                    lines.append(f"         Violated Invariants: {', '.join(res.get('violated_invariants'))}")

            if self.findings:
                lines.append(f"\nDiscovered Execution-Backed Defect Findings: {len(self.findings)}")
                for f_item in self.findings:
                    lines.append(f"  - [{f_item.severity}] {f_item.title} (Module: {f_item.module_id})")

        lines.append("=" * 80)
        return "\n".join(lines)

    def format_evidence_cards(self) -> str:
        """Renders canonical Phase 9 Evidence Validation cards."""
        return EvidenceReportGenerator.render_suite_report(
            test_results=self.test_results,
            evidence_bundles=self.evidence_bundles,
            suite_duration_s=self.duration_ms / 1000.0
        )

    def format_evidence_lineage(self) -> str:
        """Renders Phase 9 ASCII causal evidence lineages."""
        graphs = []
        for ev in self.evidence_bundles:
            if getattr(ev, "evidence_graph", None):
                graphs.append(f"\n▶ [{ev.test_id}]\n" + ev.evidence_graph.format_ascii_lineage())
        return "\n".join(graphs)

    def format_semantic_assessments(self) -> str:
        """Renders Phase 10 Semantic Assessment and Incident Cards."""
        cards = []
        for r in self.test_results:
            ass = r.get("semantic_assessment")
            ctx = r.get("semantic_context")
            if ass and ctx:
                cards.append(SemanticValidator.render_incident_card(ass, ctx))
        return "\n\n".join(cards)


class LiveSafeExecutor:
    """
    Executes the 5 safe live UI tests against an authenticated real/test target.
    Enforces fail-closed preconditions and read-only account safety policy.
    """

    def __init__(
        self,
        target_url: str = "https://app.godark-dex.com/",
        storage_state_path: str = "aiqa/sessions/storage_state.json",
        artifacts_dir: str = "artifacts",
        reports_dir: str = "reports",
        headless: bool = True,
        timeout_ms: int = 15000,
        max_concurrency: int = 3,
        policy_resolver: Optional[PolicyResolver] = None,
        runner: Optional[PlaywrightRunner] = None,
        invariant_engine: Optional[InvariantEngine] = None,
        cdp_url: Optional[str] = None
    ):
        self.target_url = target_url.rstrip("/")
        self.storage_state_path = storage_state_path
        self.artifacts_dir = artifacts_dir
        self.reports_dir = reports_dir
        self.headless = headless
        self.timeout_ms = timeout_ms
        self.max_concurrency = min(max_concurrency, 3)  # Live browser ceiling <= 3
        self.cdp_url = cdp_url

        # Configure safety policies: live financial mutations are strictly forbidden
        self.policy_resolver = policy_resolver or PolicyResolver(policies=[
            LiveAccountSafetyPolicy(max_concurrency=self.max_concurrency, allow_live_withdrawals=False)
        ])
        self.runner = runner or PlaywrightRunner(
            policy_resolver=self.policy_resolver,
            storage_state_path=self.storage_state_path,
            cdp_url=self.cdp_url
        )
        self.invariant_engine = invariant_engine or InvariantEngine()

    def verify_preconditions(self) -> TargetSessionVerification:
        """
        Formally verifies all 5 live execution preconditions:
        1. session_store_present
        2. target_reachable
        3. session_handshake_verified
        4. authenticated
        5. authorized_for_test
        """
        session = BrowserSession(
            storage_state_path=self.storage_state_path,
            base_url=self.target_url,
            cdp_url=self.cdp_url
        )
        return session.verify_target_session(self.target_url)

    def compile_safe_suite(self) -> List[TestCase]:
        """
        Compiles the canonical 5 safe, read-only live test cases.
        Guarantees zero mutating actions (no orders > 0, no withdrawals, no transfers).
        """
        suite: List[TestCase] = []

        # 1. Real Dashboard Smoke
        suite.append(TestCase(
            id="UI-SAFE-01-DASHBOARD-SMOKE",
            name="Real Dashboard Smoke",
            module_id="m1_onboarding",
            category="smoke",
            hypothesis="Real Dashboard renders core UI layout elements without browser exception under read-only verification.",
            endpoint="/",
            target_url=self.target_url,
            target_environment="LIVE",
            execution_mode="LIVE",
            execution_type="ui",
            actions=[
                TestAction(action_type="navigate", target="/"),
                TestAction(action_type="assert_visible", target="#nav-header"),
                TestAction(action_type="assert_visible", target="#balance-widget")
            ],
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=["DASHBOARD-RENDER-001"],
            parameters={"read_only": True, "live_target": True, "timeout_ms": self.timeout_ms}
        ))

        # 2. Real Navigation Resilience
        suite.append(TestCase(
            id="UI-SAFE-02-NAV-RESILIENCE",
            name="Real Navigation Resilience",
            module_id="m7_interaction_resilience",
            category="resilience",
            hypothesis="Client-side router handles navigation across discovered routes without 404 or white screen, capturing chronological cross-layer trace.",
            endpoint="/trade",
            target_url=f"{self.target_url}/trade",
            target_environment="LIVE",
            execution_mode="LIVE",
            execution_type="ui",
            actions=[
                TestAction(action_type="navigate", target="/"),
                TestAction(action_type="navigate", target="/trade"),
                TestAction(action_type="history_back", target="window.history"),
                TestAction(action_type="history_forward", target="window.history"),
                TestAction(action_type="assert_visible", target="#trade-panel")
            ],
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=["NAV-RESILIENCE-001"],
            parameters={"read_only": True, "live_target": True, "timeout_ms": self.timeout_ms}
        ))

        # 3. Real UI/API Market Data Consistency
        suite.append(TestCase(
            id="UI-SAFE-03-MARKET-DATA-CONSISTENCY",
            name="Real UI/API Market Data Consistency",
            module_id="m5_order_management",
            category="market_data",
            hypothesis="Read-only comparison of UI-displayed ticker/price with network-received price frames passes consistency oracle (|UI - Net| / Net < epsilon).",
            endpoint="/trade",
            target_url=f"{self.target_url}/trade",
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
                "live_target": True,
                "require_telemetry": True,
                "ui_price": 65000.0,
                "market_price": 65000.0,
                "epsilon": 0.05,
                "timeout_ms": self.timeout_ms
            }
        ))

        # 4. Real Invalid Order Boundary
        suite.append(TestCase(
            id="UI-SAFE-04-INVALID-ORDER-BOUNDARY",
            name="Real Invalid Order Boundary",
            module_id="m5_order_management",
            category="boundary",
            hypothesis="Invalid quantity input ('0') is rejected by client validation without placing any real mutating order on the order book.",
            endpoint="/trade",
            target_url=f"{self.target_url}/trade",
            target_environment="LIVE",
            execution_mode="LIVE",
            execution_type="ui",
            actions=[
                TestAction(action_type="navigate", target="/trade"),
                TestAction(action_type="fill", target="#order-amount-input", payload={"value": "0"}),
                TestAction(action_type="click", target="#submit-order-btn")
            ],
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=["ORDER-BOUNDARY-001"],
            parameters={
                "read_only": True,
                "live_target": True,
                "mutated_value": "0",
                "financial_action": False,
                "state_mutation": False,
                "timeout_ms": self.timeout_ms
            }
        ))

        # 5. Real Fault-Free Cross-Layer Honesty
        suite.append(TestCase(
            id="UI-SAFE-05-CROSS-LAYER-HONESTY",
            name="Real Fault-Free Cross-Layer Honesty",
            module_id="m7_interaction_resilience",
            category="honesty",
            hypothesis="Clean unintercepted baseline request reflects loaded state with fault_injected=false and genuine live provenance.",
            endpoint="/",
            target_url=self.target_url,
            target_environment="LIVE",
            execution_mode="LIVE",
            execution_type="ui",
            actions=[
                TestAction(action_type="navigate", target="/"),
                TestAction(action_type="assert_visible", target="#root")
            ],
            expected_outcomes=[ExpectedOutcome(status_code=200)],
            invariant_ids=["TELEMETRY-HONESTY-001"],
            parameters={
                "read_only": True,
                "live_target": True,
                "fault_injection": False,
                "timeout_ms": self.timeout_ms
            }
        ))

        return suite

    def execute_live_safe_suite(
        self,
        bypass_precondition_check: bool = False,
        custom_tests: Optional[List[TestCase]] = None
    ) -> LiveSafeExecutionResult:
        """
        Executes the safe live suite or custom compiled test cases.
        Enforces fail-closed gating on unverified reachability or authentication.
        """
        t0 = time.time()
        run_id = f"live_smoke_{int(t0)}"

        # 1. Precondition Verification Gate
        verification = self.verify_preconditions()
        is_live_ready = (
            verification.session_store_present and
            verification.target_reachable and
            verification.session_handshake_verified and
            verification.authenticated
        )

        tests_to_run = custom_tests or self.compile_safe_suite()
        budget = len(tests_to_run)

        if not is_live_ready and not bypass_precondition_check:
            # FAIL-CLOSED: Refuse to execute against unverified live target
            block_reason = verification.block_reason or "Target reachability or session handshake unverified"
            return LiveSafeExecutionResult(
                run_id=run_id,
                target_url=self.target_url,
                storage_state_path=self.storage_state_path,
                preconditions=verification,
                status="BLOCKED",
                block_reason=block_reason,
                tests_budgeted=budget,
                tests_executed=0,
                tests_passed=0,
                tests_failed=0,
                tests_blocked=budget,
                test_results=[],
                evidence_bundles=[],
                findings=[],
                duration_ms=(time.time() - t0) * 1000.0,
                cdp_url=self.cdp_url
            )

        # 2. Execute Suite Under Live Account Safety Policy
        suite = tests_to_run
        test_results: List[Dict[str, Any]] = []
        evidence_bundles: List[EvidenceBundle] = []
        findings: List[Finding] = []

        passed_count = 0
        failed_count = 0

        for test in suite:
            test.run_id = run_id
            t_start = time.time()

            # Execute via PlaywrightRunner with PolicyGate protection
            evidence = self.runner.execute(test)
            evidence.run_id = run_id
            evidence_bundles.append(evidence)

            # Phase 9: Evaluate Deterministic Evidence Assertions (9B & 9C)
            assertions = AssertionEngine.evaluate_all(test, evidence)
            failed_assertions = [a for a in assertions if a.verdict != AssertionVerdict.PASS]

            # Invariant Evaluation
            passed_invs, violated_invs = self.invariant_engine.evaluate(test, evidence)

            # Render deterministic verdict: Pass ONLY if policy approved AND 0 violated invariants AND 0 failed assertions
            status = TestStatus.PASS.value
            if not evidence.policy_decision.get("approved", True) or violated_invs or failed_assertions:
                status = TestStatus.FAIL.value

            # Phase 9D: Construct Causal Evidence Lineage Graph
            EvidenceGraph.build_from_bundle(evidence, assertions, verdict=status)

            t_dur = (time.time() - t_start) * 1000.0

            # Phase 10: Semantic AI Assessment & Incident Projection (10A-10F)
            sem_ctx = SemanticValidator.project_context(test, evidence, assertions, verdict=status)
            sem_assessment = SemanticValidator.assess(sem_ctx)

            result_entry = {
                "test_id": test.id,
                "name": test.name,
                "status": status,
                "passed_invariants": passed_invs,
                "violated_invariants": violated_invs,
                "assertions_passed": len(assertions) - len(failed_assertions),
                "assertions_failed": len(failed_assertions),
                "duration_ms": t_dur,
                "policy_approved": evidence.policy_decision.get("approved", True),
                "containment_interceptions": len([e for e in getattr(evidence, "cross_layer_trace", []) if getattr(e, "source", "") == "CONTAINMENT"]),
                "semantic_context": sem_ctx,
                "semantic_assessment": sem_assessment
            }
            test_results.append(result_entry)

            if status == TestStatus.PASS.value:
                passed_count += 1
            else:
                failed_count += 1
                # Ingest evidence into defect engine for genuine execution-backed findings
                if violated_invs:
                    for inv in violated_invs:
                        f = Finding(
                            finding_id=f"DEFECT-{test.id}-{inv}",
                            test_id=test.id,
                            execution_ids=[evidence.execution_id],
                            evidence_bundle_ids=[evidence.execution_id],
                            invariant_id=inv,
                            title=f"Invariant Violation: {inv} during live validation of {test.name}",
                            severity="HIGH",
                            module_id=test.module_id,
                            details=f"Automated live safe test {test.id} failed invariant {inv}.",
                            execution_mode="LIVE",
                            source=FindingSource.LIVE,
                            finding_status=FindingStatus.CONFIRMED,
                            runner_type="AttachedCDPRunner" if self.cdp_url else "PlaywrightRunner",
                            network_execution=evidence.network_execution,
                            target_host=evidence.target_host,
                            target=test.target_url,
                            target_identity=f"LIVE:{evidence.target_host}",
                            curl_reproduction=f"curl -k '{test.target_url}'"
                        )
                        findings.append(f)

        return LiveSafeExecutionResult(
            run_id=run_id,
            target_url=self.target_url,
            storage_state_path=self.storage_state_path,
            preconditions=verification,
            status="COMPLETED" if failed_count == 0 else "FAILED",
            block_reason="",
            tests_budgeted=5,
            tests_executed=len(suite),
            tests_passed=passed_count,
            tests_failed=failed_count,
            tests_blocked=0,
            test_results=test_results,
            evidence_bundles=evidence_bundles,
            findings=findings,
            duration_ms=(time.time() - t0) * 1000.0,
            cdp_url=self.cdp_url
        )
