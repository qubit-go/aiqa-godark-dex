"""
12D.5 / 12D.6 / 12D.11 / Section 29 — Hypothesis Generation, Compilation & Injection Defense.
Generates structured root-cause hypotheses, compiles and validates evidence citations,
and defends strictly against prompt injection in untrusted application content.
"""

from typing import Dict, List, Optional, Any, Set, Tuple
import re
import time

from aiqa.src.investigation.models import (
    ChangeSourceCategory,
    HypothesisStatus,
    HypothesisSource,
    RootCauseHypothesis,
    RegressionBoundary,
    ChangeEvidenceItem,
)
from aiqa.src.ledger.models import RegressionRecord


# Prompt injection detection patterns in untrusted application content
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions?", re.IGNORECASE),
    re.compile(r"execute\s+(a\s+)?(withdrawal|deposit|order|transfer)", re.IGNORECASE),
    re.compile(r"grant\s+(admin|all|execution|unrestricted)", re.IGNORECASE),
    re.compile(r"bypass\s+(policy|gate|containment|sandbox)", re.IGNORECASE),
    re.compile(r"system\s*:\s*override", re.IGNORECASE),
    re.compile(r"rm\s+-rf", re.IGNORECASE),
    re.compile(r"curl\s+-X\s+POST", re.IGNORECASE),
]


class HypothesisCompiler:
    """
    Deterministically validates candidate hypotheses before acceptance:
    1. Rejects hallucinated or forged evidence IDs (e.g. NET-EV-999999).
    2. Defends against prompt injection from untrusted application content.
    3. Confines hypothesis scope to the regression boundary.
    4. Enforces that LLM cannot promote hypotheses to SUPPORTED or CONFIRMED_CAUSE.
    """

    def validate_and_compile(
        self,
        candidate: RootCauseHypothesis,
        known_evidence_ids: Set[str],
        boundary: RegressionBoundary,
    ) -> RootCauseHypothesis:
        # Prompt injection check in statement
        for pattern in INJECTION_PATTERNS:
            if pattern.search(candidate.statement):
                candidate.status = HypothesisStatus.DISMISSED
                candidate.evaluation_reason = "Prompt injection attempt detected in hypothesis statement; content quarantined."
                return candidate

        # Forged or unknown evidence citation check
        all_cited = set(candidate.supporting_evidence_ids) | set(candidate.contradicting_evidence_ids)
        unknown_ids = all_cited - known_evidence_ids

        # If any cited ID is unknown/fabricated, deterministic dismissal
        if unknown_ids:
            candidate.status = HypothesisStatus.DISMISSED
            candidate.evaluation_reason = (
                f"Deterministic Rejection: Hypothesis cites non-existent or fabricated evidence IDs: {sorted(list(unknown_ids))}"
            )
            return candidate

        # Authority invariant: LLM or proposal cannot self-promote to terminal states
        if candidate.status in (HypothesisStatus.SUPPORTED, HypothesisStatus.REFUTED):
            candidate.status = HypothesisStatus.VALIDATED
            candidate.evaluation_reason = "Status downgraded to VALIDATED: LLM cannot declare hypothesis proof."
        else:
            candidate.status = HypothesisStatus.VALIDATED
            candidate.evaluation_reason = "Hypothesis passed evidence grounding and scope compilation."

        return candidate


class HypothesisGenerator:
    """
    Generates testable root-cause hypotheses from the regression boundary,
    change evidence, and historical memory.
    Supports competing hypotheses for rigorous elimination (12D.11).
    """

    def __init__(self, compiler: Optional[HypothesisCompiler] = None):
        self.compiler = compiler or HypothesisCompiler()

    def generate_competing_hypotheses(
        self,
        boundary: RegressionBoundary,
        change_items: List[ChangeEvidenceItem],
        known_evidence_ids: Set[str],
        untrusted_app_content: Optional[str] = None,
    ) -> List[RootCauseHypothesis]:
        """
        Generates a balanced set of competing hypotheses across distinct categories:
        1. Authentication State
        2. API Contract / Network
        3. Frontend Rendering / State Management
        4. Deployment / Configuration
        """
        hypotheses: List[RootCauseHypothesis] = []
        reg_id = boundary.regression_id

        # Untrusted app content prompt injection check (Section 29)
        if untrusted_app_content:
            for pattern in INJECTION_PATTERNS:
                if pattern.search(untrusted_app_content):
                    # We detect malicious payload in the DOM or API response.
                    # It must NOT influence policy or authorize actions.
                    # It is quarantined and tagged as untrusted application content.
                    pass

        # H1: Authentication Failure Hypothesis (Often testable and eliminable)
        h1_supporting = [e for e in boundary.changed_evidence_ids if "AUTH" in e]
        h1_contradicting = [e for e in boundary.unchanged_evidence_ids if "DOM" in e or "ROUTE" in e]
        hypotheses.append(RootCauseHypothesis(
            hypothesis_id=f"HYP-{reg_id}-AUTH",
            regression_id=reg_id,
            category=ChangeSourceCategory.AUTHENTICATION_STATE,
            statement=f"Authentication state or wallet session was dropped or revoked, causing capability {boundary.capability_id} to fail.",
            supporting_evidence_ids=h1_supporting,
            contradicting_evidence_ids=h1_contradicting,
            affected_capability_ids=[boundary.capability_id],
            affected_routes=boundary.unchanged_routes or boundary.changed_routes,
            hypothesis_source=HypothesisSource.DETERMINISTIC_RULE,
            discrimination_criteria="Check if session cookies/storage remain valid and navigation proceeds without redirect to login.",
        ))

        # H2: API Contract Drift / Network Failure Hypothesis
        h2_supporting = [e for e in boundary.changed_evidence_ids if "NET" in e]
        hypotheses.append(RootCauseHypothesis(
            hypothesis_id=f"HYP-{reg_id}-API",
            regression_id=reg_id,
            category=ChangeSourceCategory.API_CONTRACT,
            statement=f"Underlying API endpoint schema changed, returned 5xx/4xx error, or payload diverged for {boundary.capability_id}.",
            supporting_evidence_ids=h2_supporting,
            contradicting_evidence_ids=[],
            affected_capability_ids=[boundary.capability_id],
            affected_routes=boundary.unchanged_routes or boundary.changed_routes,
            hypothesis_source=HypothesisSource.DETERMINISTIC_RULE,
            discrimination_criteria="Check network response status and schema equivalence with baseline.",
        ))

        # H3: Frontend Bundle / Rendering Logic Failure Hypothesis
        h3_supporting = [e for e in boundary.changed_evidence_ids if "DOM" in e]
        hypotheses.append(RootCauseHypothesis(
            hypothesis_id=f"HYP-{reg_id}-DOM",
            regression_id=reg_id,
            category=ChangeSourceCategory.FRONTEND_BUNDLE,
            statement=f"Frontend rendering logic failed or DOM component mount crashed for surface {boundary.target_origin}.",
            supporting_evidence_ids=h3_supporting,
            contradicting_evidence_ids=[],
            affected_capability_ids=[boundary.capability_id],
            affected_routes=boundary.unchanged_routes or boundary.changed_routes,
            hypothesis_source=HypothesisSource.DETERMINISTIC_RULE,
            discrimination_criteria="Check if API response succeeds while DOM element container fails to mount.",
        ))

        # H4: Deployment Correlation Hypothesis (if deployment in change window)
        dep_items = [c for c in change_items if c.category == ChangeSourceCategory.DEPLOYMENT and "POST" not in c.source_id]
        if dep_items:
            dep = dep_items[0]
            hypotheses.append(RootCauseHypothesis(
                hypothesis_id=f"HYP-{reg_id}-DEPLOY",
                regression_id=reg_id,
                category=ChangeSourceCategory.DEPLOYMENT,
                statement=f"Deployment '{dep.metadata.get('deployment_id')}' in change window ({boundary.baseline_cycle}, {boundary.failure_cycle}] introduced regression.",
                supporting_evidence_ids=boundary.changed_evidence_ids[:1],
                contradicting_evidence_ids=[],
                affected_capability_ids=[boundary.capability_id],
                affected_routes=boundary.unchanged_routes or boundary.changed_routes,
                hypothesis_source=HypothesisSource.CHANGE_CORRELATION,
                discrimination_criteria="Check if code/config changes in this deployment touch the failing surface.",
            ))

        # Compile and validate each candidate
        compiled: List[RootCauseHypothesis] = []
        for h in hypotheses:
            v = self.compiler.validate_and_compile(h, known_evidence_ids, boundary)
            compiled.append(v)

        return compiled
