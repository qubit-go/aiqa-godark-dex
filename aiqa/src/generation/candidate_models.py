"""
Candidate Test Models for AIQA (Phase 11C).
Defines the strict schema for candidate test proposals emitted by AI planners.

ARCHITECTURAL PRINCIPLE:
"The LLM proposes candidate tests from a structured capability model; it does NOT execute them."
"AI may propose tests, but policy—not AI—authorizes execution."
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
import hashlib
import time

from aiqa.src.knowledge.models import BaseContract, TestAction
from aiqa.src.discovery.capability_model import SafetyClass


class CandidateStatus(str, Enum):
    """Lifecycle state of an AIQA test candidate."""
    GENERATED = "GENERATED"
    VALIDATED = "VALIDATED"
    POLICY_APPROVED = "POLICY_APPROVED"
    EXECUTABLE = "EXECUTABLE"
    REJECTED_UNSAFE = "REJECTED_UNSAFE"
    REJECTED_DUPLICATE = "REJECTED_DUPLICATE"
    REJECTED_MALFORMED = "REJECTED_MALFORMED"


class BusinessRelevance(str, Enum):
    """Subjective business relevance proposed by the planner."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class CandidateAssertion(BaseContract):
    """Deterministic assertion expectation proposed for a candidate test."""
    assertion_id: str
    assertion_type: str  # ROUTE_CHANGED, VISIBLE, TEXT_CONTAINS, NETWORK_STATUS, DOM_API_CONSISTENT, REQUEST_NOT_OCCURRED
    target: str
    expected_value: Any
    description: str = ""


@dataclass
class CandidateTest(BaseContract):
    """
    Formal contract for an AI-generated candidate test (Phase 11C).
    Guarantees full provenance, risk classification, and evidence-backed rationale.
    """
    test_id: str
    title: str
    objective: str
    preconditions: List[str] = field(default_factory=list)
    actions: List[TestAction] = field(default_factory=list)
    assertions: List[CandidateAssertion] = field(default_factory=list)
    target_routes: List[str] = field(default_factory=list)
    target_elements: List[str] = field(default_factory=list)
    target_endpoints: List[str] = field(default_factory=list)
    risk_class: SafetyClass = SafetyClass.READ_ONLY
    rationale: str = ""
    expected_evidence: List[str] = field(default_factory=list)
    business_relevance: BusinessRelevance = BusinessRelevance.MEDIUM
    evidence_refs: List[str] = field(default_factory=list)
    target_coverage_objective_id: Optional[str] = None
    target_behaviors: List[str] = field(default_factory=list)

    # Lifecycle & Evaluation Metadata (assigned by Compiler, Novelty, & Gate)
    status: CandidateStatus = CandidateStatus.GENERATED
    rejection_reason: Optional[str] = None
    computed_risk_class: Optional[SafetyClass] = None
    risk_spoof_detected: bool = False
    novelty_tier: Optional[str] = None  # DUPLICATE, NEAR_DUPLICATE, NOVEL_VARIANT, NEW_COVERAGE
    novelty_score: Optional[float] = None
    priority_score: Optional[float] = None
    compiled_test_id: Optional[str] = None
    execution_grant_id: Optional[str] = None
    capability_model_version: Optional[str] = None
    created_at: float = field(default_factory=time.time)

    def calculate_fingerprint(self) -> str:
        """
        Calculates a deterministic structural fingerprint based on normalized
        action sequences and target assertions.
        """
        action_parts = []
        for a in self.actions:
            target_norm = a.target.strip().lower()
            action_parts.append(f"{a.action_type}:{target_norm}")
        action_sig = ";".join(action_parts)

        assert_parts = []
        for ass in self.assertions:
            assert_parts.append(f"{ass.assertion_type}:{ass.target}")
        assert_sig = ";".join(assert_parts)

        routes_sig = ",".join(sorted(self.target_routes))
        raw = f"{routes_sig}|{action_sig}|{assert_sig}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
