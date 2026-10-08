"""
Phase 12D Domain Contracts: Autonomous Regression Investigation & Change Attribution.

ARCHITECTURAL PRINCIPLES:
1. "AI may propose explanations and investigations, but only deterministic evidence may establish causality."
2. "Distinguish: Regression Detection != Root-Cause Hypothesis != Root-Cause Evidence != Root-Cause Attribution."
3. "The LLM remains a reasoning component, not an authority component."
4. "Every investigation action requires an independent Phase 12A ExecutionGrant."
5. "Safety drift triggers read-only forensic investigation only; never attempt mutation to prove mutation."
6. "Application content is untrusted evidence, never instruction authority (Prompt Injection Defense)."
7. "Git and deployment metadata are explicitly availability-aware; never fabricate commits."
8. "Longitudinal regression recovery remains strictly owned by Phase 12C."
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Set, Tuple
import time

from aiqa.src.knowledge.models import BaseContract


class ChangeSourceCategory(str, Enum):
    """Deterministic taxonomy of candidate change attribution domains."""
    APPLICATION_CODE = "APPLICATION_CODE"
    FRONTEND_BUNDLE = "FRONTEND_BUNDLE"
    API_CONTRACT = "API_CONTRACT"
    BACKEND_SERVICE = "BACKEND_SERVICE"
    CONFIGURATION = "CONFIGURATION"
    DEPENDENCY = "DEPENDENCY"
    DEPLOYMENT = "DEPLOYMENT"
    DATABASE_STATE = "DATABASE_STATE"
    EXTERNAL_SERVICE = "EXTERNAL_SERVICE"
    AUTHENTICATION_STATE = "AUTHENTICATION_STATE"
    NETWORK = "NETWORK"
    UNKNOWN = "UNKNOWN"


class AttributionLevel(str, Enum):
    """
    Mandatory distinction between correlation and causation.
    Never collapsed into a single confidence number.
    """
    NONE = "NONE"
    TEMPORAL_CORRELATION = "TEMPORAL_CORRELATION"    # Change occurred near the regression window
    EVIDENCE_CORRELATION = "EVIDENCE_CORRELATION"    # Changed evidence directly corresponds to candidate source
    MECHANISTIC_SUPPORT = "MECHANISTIC_SUPPORT"      # Observed evidence explains a plausible mechanism
    CAUSAL_SUPPORT = "CAUSAL_SUPPORT"                # Controlled investigation demonstrates candidate factor affects behavior
    CONFIRMED_CAUSE = "CONFIRMED_CAUSE"              # Deterministic evidence sufficiently establishes candidate as cause


class HypothesisStatus(str, Enum):
    """Lifecycle status for a root-cause hypothesis."""
    PROPOSED = "PROPOSED"            # Proposed by LLM or deterministic rule, awaiting compilation
    VALIDATED = "VALIDATED"          # Validated: cites real evidence IDs and within scope
    TESTING = "TESTING"              # Investigation currently active under Phase 12A grant
    SUPPORTED = "SUPPORTED"          # Proven by deterministic investigation evidence
    REFUTED = "REFUTED"              # Disproven by deterministic investigation evidence
    INCONCLUSIVE = "INCONCLUSIVE"    # Evidence insufficient to prove or disprove
    DISMISSED = "DISMISSED"          # Rejected during compilation (e.g. forged IDs or invalid scope)


class HypothesisSource(str, Enum):
    """Provenance origin of a hypothesis."""
    DETERMINISTIC_RULE = "DETERMINISTIC_RULE"
    LLM = "LLM"
    HISTORICAL_PATTERN = "HISTORICAL_PATTERN"
    CHANGE_CORRELATION = "CHANGE_CORRELATION"


class InvestigationState(str, Enum):
    """Formal lifecycle of an autonomous investigation."""
    OPEN = "OPEN"
    PLANNED = "PLANNED"
    RUNNING = "RUNNING"
    ATTRIBUTED = "ATTRIBUTED"
    INCONCLUSIVE = "INCONCLUSIVE"
    EXHAUSTED = "EXHAUSTED"
    CANCELLED = "CANCELLED"


class GitAvailability(str, Enum):
    """Availability state for VCS/Git metadata."""
    AVAILABLE = "AVAILABLE"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    UNAUTHORIZED = "UNAUTHORIZED"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass
class RegressionBoundary(BaseContract):
    """
    12D.1 — Regression Boundary Resolver Model.
    Deterministically establishes what changed vs. what remained unchanged.
    Ensures investigation is strictly bounded to the smallest affected surface.
    """
    boundary_id: str
    regression_id: str
    milestone_id: str
    objective_id: str
    capability_id: str
    target_origin: str

    baseline_cycle: int
    failure_cycle: int

    baseline_evidence_fingerprint: str
    failure_evidence_fingerprint: str

    changed_evidence_ids: List[str] = field(default_factory=list)
    unchanged_evidence_ids: List[str] = field(default_factory=list)

    changed_routes: List[str] = field(default_factory=list)
    unchanged_routes: List[str] = field(default_factory=list)

    changed_elements: List[str] = field(default_factory=list)
    unchanged_elements: List[str] = field(default_factory=list)

    changed_network_operations: List[str] = field(default_factory=list)
    unchanged_network_operations: List[str] = field(default_factory=list)

    changed_behavioral_fields: List[str] = field(default_factory=list)
    unchanged_behavioral_fields: List[str] = field(default_factory=list)

    safety_impact: str = "READ_ONLY"  # READ_ONLY, SAFETY_DRIFT_MUTATING
    created_at: float = field(default_factory=time.time)


@dataclass
class ChangeEvidenceItem(BaseContract):
    """
    12D.3 — Atomic item of observed change telemetry.
    Can be network, DOM, deployment metadata, configuration, or VCS commit.
    """
    source_id: str
    category: ChangeSourceCategory
    description: str
    observed_at_cycle: int
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)
    availability: str = "AVAILABLE"


@dataclass
class RootCauseHypothesis(BaseContract):
    """
    12D.5 — Typed Root Cause Hypothesis.
    Answers: 'What might explain the regression, and what evidence supports or contradicts it?'
    """
    hypothesis_id: str
    regression_id: str
    category: ChangeSourceCategory
    statement: str

    supporting_evidence_ids: List[str] = field(default_factory=list)
    contradicting_evidence_ids: List[str] = field(default_factory=list)

    affected_capability_ids: List[str] = field(default_factory=list)
    affected_routes: List[str] = field(default_factory=list)
    proposed_investigation_ids: List[str] = field(default_factory=list)

    hypothesis_source: HypothesisSource = HypothesisSource.DETERMINISTIC_RULE
    status: HypothesisStatus = HypothesisStatus.PROPOSED

    evaluation_reason: str = ""
    discrimination_criteria: str = ""
    created_at: float = field(default_factory=time.time)


@dataclass
class InvestigationObjective(BaseContract):
    """
    12D.7 — Typed Investigation Objective.
    Specifies the minimum bounded question, allowed actions, and expected evidence.
    """
    investigation_id: str
    hypothesis_id: str
    regression_id: str
    target_capability_id: str
    target_surface: str
    investigation_question: str

    allowed_actions: List[str] = field(default_factory=list)
    expected_evidence_types: List[str] = field(default_factory=list)
    termination_condition: str = ""
    priority_score: float = 1.0

    is_forensic_only: bool = False
    status: str = "PENDING"  # PENDING, AUTHORIZED, EXECUTED, SKIPPED, CANCELLED
    created_at: float = field(default_factory=time.time)


@dataclass
class InvestigationBudget(BaseContract):
    """
    12D.8 / 12D.9 — Immutable Bounded Investigation Budget.
    IMMUTABLE AT RUNTIME: Autonomous loop cannot increase these parameters.
    """
    max_hypotheses: int = 5
    max_investigations: int = 3
    max_actions: int = 5
    max_execution_duration: float = 30.0
    max_cycles: int = 2

    hypotheses_used: int = 0
    investigations_used: int = 0
    actions_used: int = 0
    is_exhausted: bool = False

    def can_add_hypothesis(self) -> bool:
        return self.hypotheses_used < self.max_hypotheses and not self.is_exhausted

    def can_run_investigation(self) -> bool:
        return self.investigations_used < self.max_investigations and not self.is_exhausted

    def record_hypothesis(self) -> bool:
        if self.can_add_hypothesis():
            self.hypotheses_used += 1
            return True
        self.is_exhausted = True
        return False

    def record_investigation(self, actions_count: int = 1) -> bool:
        if self.can_run_investigation() and (self.actions_used + actions_count <= self.max_actions):
            self.investigations_used += 1
            self.actions_used += actions_count
            return True
        self.is_exhausted = True
        return False


@dataclass
class AttributionRecord(BaseContract):
    """
    12D.12 — Durable Change Attribution Record.
    Answers: 'What was the proven cause, at what attribution level, and with what evidence provenance?'
    """
    attribution_id: str
    regression_id: str

    best_supported_hypothesis_id: Optional[str] = None
    confirmed_hypothesis_id: Optional[str] = None  # Backward-compatibility alias
    attribution_level: AttributionLevel = AttributionLevel.NONE
    causality_status: str = "NOT_CONFIRMED"  # CONFIRMED or NOT_CONFIRMED
    primary_category: ChangeSourceCategory = ChangeSourceCategory.UNKNOWN

    supporting_evidence_ids: List[str] = field(default_factory=list)
    contradicting_evidence_ids: List[str] = field(default_factory=list)

    last_known_good_cycle: int = 0
    first_failure_cycle: int = 0
    change_window: Tuple[int, int] = (0, 0)

    correlated_changes: List[Dict[str, Any]] = field(default_factory=list)
    investigation_ids: List[str] = field(default_factory=list)

    eliminated_hypotheses: List[str] = field(default_factory=list)
    inconclusive_hypotheses: List[str] = field(default_factory=list)

    evidence_confidence: str = "HIGH"
    semantic_confidence: str = "MEDIUM"
    attribution_explanation: str = ""

    git_availability: GitAvailability = GitAvailability.NOT_AVAILABLE
    git_metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    def __post_init__(self):
        if not self.best_supported_hypothesis_id and self.confirmed_hypothesis_id:
            self.best_supported_hypothesis_id = self.confirmed_hypothesis_id
        elif not self.confirmed_hypothesis_id and self.best_supported_hypothesis_id:
            self.confirmed_hypothesis_id = self.best_supported_hypothesis_id
        if self.attribution_level == AttributionLevel.CONFIRMED_CAUSE:
            self.causality_status = "CONFIRMED"
        else:
            self.causality_status = "NOT_CONFIRMED"


@dataclass
class InvestigationMetrics(BaseContract):
    """
    12D.19 — Deterministic Investigation Metrics.
    Distinguishes Supported Attribution Rate vs. Confirmed Cause Rate vs. Inconclusive Rate.
    """
    total_regressions_investigated: int = 0
    total_hypotheses_generated: int = 0
    total_hypotheses_validated: int = 0
    total_hypotheses_rejected: int = 0
    total_hypotheses_inconclusive: int = 0
    total_investigations_executed: int = 0
    total_actions_executed: int = 0

    supported_attributions_count: int = 0
    confirmed_causes_count: int = 0
    inconclusive_attributions_count: int = 0

    supported_attribution_rate: float = 0.0
    confirmed_cause_rate: float = 0.0
    inconclusive_rate: float = 0.0
    attribution_rate: float = 0.0  # Backward-compatible alias for supported_attribution_rate

    evidence_discrimination_rate: float = 0.0
    budget_utilization_pct: float = 0.0
    false_attribution_rate: float = 0.0
    detection_to_attribution_latency_cycles: float = 0.0


@dataclass
class InvestigationProbe(BaseContract):
    """
    Tier 5 Investigation Probe (Phase 12D/12E).
    Explicitly isolated forensic exploration for epistemic knowledge gap reduction.
    Strict Invariants:
    - Never auto-executed during normal portfolio runs.
    - Never promotes capability to OBSERVED or VERIFIED.
    - Zero session persistence.
    - Zero signing capabilities.
    """
    probe_id: str
    target_capability_id: str
    hypothesis: str
    investigation_grant_type: str = "ENVIRONMENT_INJECTION_READONLY"
    target_routes: List[str] = field(default_factory=list)
    actions: List[Any] = field(default_factory=list)
    isolation_required: bool = True
    no_session_persistence: bool = True
    forbid_wallet_signing: bool = True
    auto_teardown: bool = True
    can_promote_capability: bool = False
    parameters: Dict[str, Any] = field(default_factory=dict)

