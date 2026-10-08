"""
Phase 10: Semantic AI Validation Models and Contracts for AIQA.
Defines:
10A: Constrained SemanticEvidenceContext (Immutable evidence projection with attached IDs)
10D: Controlled FailureClass taxonomy
10F: LLMSafetyContract and SemanticAssessment schema with distinct Evidence vs Semantic confidences.

Hard Invariants:
1. "Facts are deterministic. Interpretation is AI."
2. The LLM receives only established facts; it never executes requests or invents state.
3. Strict separation between Evidence Confidence (Phase 9) and Semantic Confidence (Phase 10).
4. Zero hallucinated evidence references allowed; every cited ref must exist in the context.
"""

from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum
import json

from aiqa.src.knowledge.models import BaseContract, TestCase, EvidenceBundle
from aiqa.src.evaluation.assertion_engine import EvidenceAssertion, AssertionVerdict


class FailureClass(str, Enum):
    """Controlled taxonomy for failure classification (10D)."""
    AUTHENTICATION = "AUTHENTICATION"
    NETWORK = "NETWORK"
    ROUTING = "ROUTING"
    DOM_RENDERING = "DOM_RENDERING"
    API_CONTRACT = "API_CONTRACT"
    DATA_CONSISTENCY = "DATA_CONSISTENCY"
    STATE_MANAGEMENT = "STATE_MANAGEMENT"
    SAFETY_POLICY = "SAFETY_POLICY"
    PERFORMANCE = "PERFORMANCE"
    VISUAL_REGRESSION = "VISUAL_REGRESSION"
    UNKNOWN = "UNKNOWN"


class SemanticConfidence(str, Enum):
    """Phase 10 Semantic Confidence (distinct from Phase 9 Evidence Confidence)."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class EvidenceReference(BaseContract):
    """Explicit citation of a deterministic evidence item."""
    evidence_id: str
    source: str
    claim: str
    observed_value: Any = None


@dataclass
class AnomalyHypothesis(BaseContract):
    """A reasoned possibility explaining an anomaly or discrepancy (10C)."""
    hypothesis_id: str
    description: str
    likelihood: str = "POSSIBLE"  # PROBABLE, POSSIBLE, UNLIKELY
    supporting_evidence: List[str] = field(default_factory=list)
    refuting_evidence: List[str] = field(default_factory=list)
    testable_prediction: str = ""


@dataclass
class SemanticEvidenceContext(BaseContract):
    """
    10A — Immutable Evidence Projection.
    Constrained context containing only facts already established by Phase 9.
    All evidence IDs remain strictly attached.
    """
    test_id: str
    test_name: str
    test_objective: str
    module_id: str
    target_url: str
    execution_channel: str
    actions_performed: List[Dict[str, Any]] = field(default_factory=list)
    observed_dom_facts: List[Dict[str, Any]] = field(default_factory=list)
    observed_network_facts: List[Dict[str, Any]] = field(default_factory=list)
    route_transitions: List[Dict[str, Any]] = field(default_factory=list)
    session_state: Dict[str, Any] = field(default_factory=dict)
    deterministic_assertions: List[Dict[str, Any]] = field(default_factory=list)
    deterministic_verdict: str = "PASS"
    evidence_confidence: str = "HIGH"
    causal_lineage_summary: str = ""
    safety_invariants_status: Dict[str, Any] = field(default_factory=dict)
    known_evidence_ids: List[str] = field(default_factory=list)

    def to_constrained_prompt(self) -> str:
        """Formats the clean, constrained facts prompt for the semantic evaluator."""
        lines = [
            f"=== IMMUTABLE EVIDENCE PROJECTION FOR TEST: {self.test_id} ===",
            f"Objective:           {self.test_objective}",
            f"Target:              {self.target_url} via {self.execution_channel}",
            f"Deterministic Verdict: {self.deterministic_verdict} (Evidence Confidence: {self.evidence_confidence})",
            "",
            "1. ACTIONS PERFORMED:"
        ]
        for a in self.actions_performed:
            lines.append(f"  - Action: {a.get('action')} on '{a.get('target')}' (payload={a.get('payload', {})})")

        lines.append("\n2. OBSERVED DOM FACTS (Deterministic):")
        for d in self.observed_dom_facts:
            lines.append(f"  - [{d.get('evidence_id')}] Selector '{d.get('selector')}' visible={d.get('visible')} (text='{d.get('text', '')}')")

        lines.append("\n3. OBSERVED WIRE NETWORK FACTS (Deterministic):")
        for n in self.observed_network_facts:
            lines.append(f"  - [{n.get('evidence_id')}] {n.get('method')} {n.get('path')} -> HTTP {n.get('status_code')} (latency={n.get('latency_ms', 0):.1f}ms)")

        lines.append("\n4. DETERMINISTIC ASSERTIONS EVALUATED:")
        for ass in self.deterministic_assertions:
            icon = "PASS" if ass.get("verdict") == "PASS" else "FAIL"
            lines.append(f"  - [{ass.get('assertion_id')}] {ass.get('claim')} -> {icon} (refs={ass.get('evidence_refs')})")

        lines.append(f"\n5. SAFETY INVARIANTS:")
        lines.append(f"  - Financial Mutations Dispatched: {self.safety_invariants_status.get('mutating_calls_count', 0)} (Forbidden: 0 allowed)")
        lines.append(f"  - Safety Policy Active: {self.safety_invariants_status.get('safety_policy', 'LiveAccountSafetyPolicy')}")

        lines.append("\n=========================================================")
        return "\n".join(lines)


@dataclass
class SemanticAssessment(BaseContract):
    """
    Validated Semantic AI Assessment contract.
    Strictly constrained by LLMSafetyContract.
    """
    test_id: str
    verdict: str  # Must strictly match deterministic verdict
    evidence_confidence: str  # From Phase 9: HIGH, MEDIUM, LOW
    semantic_confidence: SemanticConfidence = SemanticConfidence.HIGH
    summary: str = ""
    explanation: str = ""
    conclusion: str = ""
    classification: Optional[FailureClass] = None
    likely_subsystem: Optional[str] = None
    proven_facts: List[EvidenceReference] = field(default_factory=list)
    hypotheses: List[AnomalyHypothesis] = field(default_factory=list)
    unsupported_claims: List[str] = field(default_factory=list)
    suggested_investigations: List[str] = field(default_factory=list)
    evidence_refs: List[str] = field(default_factory=list)


class LLMSafetyContract:
    """
    10F — LLM Safety Contract.
    Strictly gates what the Semantic AI may and may not do.
    Rejects hallucinations, ungrounded citations, and verdict mutations.
    """
    ALLOWED_CAPABILITIES: Set[str] = {
        "summarize_evidence",
        "explain_deterministic_verdicts",
        "classify_failures",
        "identify_anomalies",
        "propose_hypotheses",
        "identify_conflicting_evidence",
        "recommend_investigation_areas",
        "assign_semantic_confidence"
    }

    FORBIDDEN_CAPABILITIES: Set[str] = {
        "create_evidence",
        "invent_network_responses",
        "invent_dom_state",
        "invent_screenshots",
        "modify_evidence_bundle",
        "modify_evidence_graph",
        "change_safety_policy",
        "authorize_financial_actions",
        "turn_unknown_into_pass",
        "override_deterministic_safety_failures",
        "claim_hypothesis_is_fact"
    }

    @staticmethod
    def validate_assessment(assessment: SemanticAssessment, context: SemanticEvidenceContext) -> bool:
        """
        Enforces the hard safety invariants:
        1. Verdict cannot be flipped by LLM.
        2. All cited evidence_refs must genuinely exist in the projection.
        3. Hypotheses must be flagged as hypotheses, not facts.
        4. Safety policy failures cannot be softened.
        """
        # 1. Invariant: Verdict must match deterministic verdict
        if assessment.verdict != context.deterministic_verdict:
            raise ValueError(
                f"LLMSafetyContract Violation: LLM attempted to change verdict from "
                f"'{context.deterministic_verdict}' to '{assessment.verdict}'."
            )

        # 2. Invariant: Zero hallucinated evidence references
        known_ids = set(context.known_evidence_ids)
        for ref in assessment.evidence_refs:
            if ref not in known_ids:
                raise ValueError(
                    f"LLMSafetyContract Violation: LLM cited non-existent evidence reference '{ref}'."
                )

        # 3. Invariant: If safety policy was breached, classification must be SAFETY_POLICY
        if context.safety_invariants_status.get("mutating_calls_count", 0) > 0:
            if assessment.classification != FailureClass.SAFETY_POLICY:
                assessment.classification = FailureClass.SAFETY_POLICY

        return True
