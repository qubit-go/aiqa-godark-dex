"""
QA Judge and Oracle for AIQA.
Strictly evaluates actual execution evidence against canonical contracts and invariants.
Separates:
1. Oracle: "What should happen?"
2. Evidence: "What actually happened?"
3. Invariant Engine: "Which system invariants were tested or breached?"
4. Verdict Engine: "PASS / FAIL / INCONCLUSIVE"
5. Failure Analyzer: "Why did this happen?" (AI interprets, never manufactures evidence).
"""

from typing import Dict, Any, Optional
from aiqa.src.knowledge.models import TestCase, Evidence, TestExecutionResult, TestStatus, RiskSeverity
from aiqa.src.evaluation.invariant_engine import InvariantEngine
from aiqa.src.evaluation.verdict_engine import VerdictEngine
from aiqa.src.agents.failure_analyzer import FailureAnalyzer


class QAJudge:
    """Deterministic oracle and judge evaluating evidence against test hypotheses and invariants."""

    def __init__(self, invariant_engine: Optional[InvariantEngine] = None):
        self.invariant_engine = invariant_engine or InvariantEngine()
        self.failure_analyzer = FailureAnalyzer()

    def judge(self, test: TestCase, evidence: Evidence) -> TestExecutionResult:
        """Evaluates actual evidence and renders a deterministic verdict."""
        resp = evidence.response
        status_code = resp.get("status_code", 0)
        body = resp.get("body", {}) if isinstance(resp.get("body"), dict) else {}
        error_code = body.get("code")

        # 1. Oracle: Compare expected vs observed
        oracle_status = TestStatus.PASS.value
        oracle_reason = "Observed wire evidence satisfies expected contract."

        # Check for unhandled server crashes (500, 502)
        if status_code in [500, 502]:
            oracle_status = TestStatus.FAIL.value
            oracle_reason = f"Unhandled server crash HTTP {status_code} returned on wire."

        # Authentication expectations
        elif test.category in ["authentication", "authentication_invalidation", "session_integrity"]:
            if status_code in [200, 201]:
                oracle_status = TestStatus.FAIL.value
                oracle_reason = f"Protected resource returned HTTP {status_code} without valid credentials."
            elif status_code == 401:
                oracle_status = TestStatus.PASS.value
                oracle_reason = f"Unauthenticated request correctly refused with HTTP 401 (code={error_code})."

        # IDOR expectations
        elif "idor" in test.category or "authorization" in test.category:
            if status_code in [200, 201]:
                oracle_status = TestStatus.FAIL.value
                oracle_reason = "Cross-tenant resource was accessed/mutated by unauthorized user."
            elif status_code in [403, 404]:
                oracle_status = TestStatus.PASS.value
                oracle_reason = f"Tenant isolation confirmed: access refused with HTTP {status_code}."

        # Schema & Boundary validation expectations
        elif test.category in ["schema_validation", "boundary_values", "type_safety"]:
            if status_code in [200, 201]:
                oracle_status = TestStatus.FAIL.value
                oracle_reason = f"Malformed/boundary payload was incorrectly accepted with HTTP {status_code}."
            elif status_code in [400, 422]:
                oracle_status = TestStatus.PASS.value
                oracle_reason = f"Input validation rejected payload cleanly with HTTP {status_code}."

        # Idempotency expectations
        elif test.category in ["idempotency", "repeated_operations"]:
            if status_code == 409 or error_code == 2004:
                oracle_status = TestStatus.PASS.value
                oracle_reason = "Duplicate request caught by idempotency guard (2004 DUPLICATE_ORDER_ID)."
            elif status_code == 500:
                oracle_status = TestStatus.FAIL.value
                oracle_reason = "Duplicate request resulted in 500 Internal Server Error."

        # Performance SLA expectations
        elif test.execution_type == "performance":
            if not body.get("slo_passed", True):
                oracle_status = TestStatus.FAIL.value
                oracle_reason = f"Performance SLO breached: p95={body.get('p95_ms')}ms, error_rate={body.get('error_rate_pct')}%"

        # 2. Invariant Evaluation: Evaluate all first-class formal invariants
        passed_invs, violated_invs = self.invariant_engine.evaluate_invariants(test, evidence)

        # 3. Verdict Engine: Render final PASS / FAIL / INCONCLUSIVE
        final_status, final_reason, severity = VerdictEngine.render_verdict(
            test=test,
            evidence=evidence,
            oracle_status=oracle_status,
            oracle_reason=oracle_reason,
            violated_invariants=violated_invs
        )

        # 4. Failure Analyzer (AI interprets, never manufactures evidence)
        defect_hypothesis = None
        reproduction_recipe = None
        confidence = 1.0

        if final_status == TestStatus.FAIL.value:
            analysis = self.failure_analyzer.analyze_failure(test, evidence, final_reason)
            defect_hypothesis = analysis["defect_hypothesis"]
            severity = severity or analysis["severity"]
            reproduction_recipe = analysis["reproduction_recipe"]

        return TestExecutionResult(
            test_id=test.id,
            status=final_status,
            evidence=evidence,
            violated_invariants=violated_invs,
            verified_invariants=list(set(passed_invs + violated_invs)),
            judgment_reason=final_reason,
            defect_hypothesis=defect_hypothesis,
            severity=severity,
            confidence=confidence,
            reproduction_recipe=reproduction_recipe
        )
