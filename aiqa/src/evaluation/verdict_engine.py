"""
Verdict Engine for AIQA.
Renders deterministic test verdicts (PASS / FAIL / INCONCLUSIVE / ERROR).
Combines Oracle contract validation with First-Class Invariant assertions.

Tri-state Verdict Logic:
- PASS: All expected outcomes matched and no invariants violated
- FAIL: Expected contract broken OR any formal invariant violated
- INCONCLUSIVE: Evidence incomplete, network dropped without response, or unable to determine
"""

from typing import List, Dict, Any, Optional, Tuple
from aiqa.src.knowledge.models import (
    TestCase, EvidenceBundle, TestExecutionResult, TestStatus, RiskSeverity
)


class VerdictEngine:
    """Renders final deterministic pass/fail verdicts from evidence and invariant outcomes."""

    @classmethod
    def render_verdict(
        cls,
        test: TestCase,
        evidence: EvidenceBundle,
        oracle_status: str,
        oracle_reason: str,
        violated_invariants: List[str]
    ) -> Tuple[str, str, Optional[str]]:
        """
        Calculates (final_status, reason, severity).
        """
        # Guard: Incomplete or missing evidence yields INCONCLUSIVE
        resp = evidence.response if hasattr(evidence, "response") else {}
        has_http = bool(evidence.http_events) if hasattr(evidence, "http_events") else False
        has_resp = bool(resp) and resp.get("status_code", 0) > 0
        has_logs = bool(evidence.logs) if hasattr(evidence, "logs") else False
        has_state = bool(evidence.state_snapshots) if hasattr(evidence, "state_snapshots") else False

        if not has_http and not has_resp and not has_logs and not has_state:
            return (
                TestStatus.INCONCLUSIVE.value,
                "INCONCLUSIVE: Incomplete evidence received; insufficient wire or state telemetry to determine verdict.",
                None
            )

        # If any invariant is violated, the verdict is strictly FAIL
        if violated_invariants:
            final_status = TestStatus.FAIL.value
            severity = (
                RiskSeverity.CRITICAL.value
                if any("AUTH" in inv or "FUNDS" in inv or "ORD-INV-001" in inv for inv in violated_invariants)
                else RiskSeverity.HIGH.value
            )
            reason = f"INVARIANT VIOLATION: {', '.join(violated_invariants)} breached by observed evidence. {oracle_reason}"
            return final_status, reason, severity

        # If oracle detected a failure (e.g. HTTP 500 or unexpected status)
        if oracle_status == TestStatus.FAIL.value:
            final_status = TestStatus.FAIL.value
            severity = RiskSeverity.HIGH.value
            return final_status, oracle_reason, severity

        if oracle_status == TestStatus.INCONCLUSIVE.value:
            return TestStatus.INCONCLUSIVE.value, oracle_reason, None

        return TestStatus.PASS.value, oracle_reason, None
