"""
Phase 12C Domain Contracts: Longitudinal Regression Intelligence & Behavioral Memory.

ARCHITECTURAL PRINCIPLES:
1. "Facts are deterministic. Interpretation is AI."
2. "Distinguish 'Did it pass?' from 'Is it still the same behavior previously established as correct?'"
3. "Preserve exact capability alignment: Capability IDs remain authoritative."
4. "Volatile runtime values (prices, timestamps, IDs) must not trigger false behavioral regressions."
5. "The LLM may explain drift and propose hypotheses; it cannot alter deterministic verdicts or ledger state."
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Set
import time

from aiqa.src.knowledge.models import BaseContract


class MilestoneVerificationStatus(str, Enum):
    SATISFIED = "SATISFIED"      # Behavior verified by deterministic evidence
    STALE = "STALE"              # Established behavior has not been re-verified within freshness window
    FAILED = "FAILED"            # Invariant or behavior violated in latest verification cycle
    UNKNOWN = "UNKNOWN"          # Capability known but never verified


class DriftClassification(str, Enum):
    NO_CHANGE = "NO_CHANGE"                # Relevant behavioral evidence materially equivalent to baseline
    EXPECTED_CHANGE = "EXPECTED_CHANGE"    # Known allowed dynamic fields changed (price, time) while behavior holds
    BENIGN_DRIFT = "BENIGN_DRIFT"          # Implementation detail changed (styling/labels) but contract satisfied
    BEHAVIORAL_DRIFT = "BEHAVIORAL_DRIFT"  # Observed behavior changed materially without proving invariant violation
    CONTRACT_DRIFT = "CONTRACT_DRIFT"      # Stable interface changed (endpoint path, HTTP method, route, structure)
    SAFETY_DRIFT = "SAFETY_DRIFT"          # Previously read-only behavior now exhibits mutating action (FAIL-CLOSED)
    REGRESSION = "REGRESSION"              # Previously verified behavioral invariant is deterministically violated
    UNKNOWN_DRIFT = "UNKNOWN_DRIFT"        # Evidence changed but cannot be deterministically classified


class RegressionState(str, Enum):
    NONE = "NONE"                          # Behavior is healthy/verified; no active failure
    UNCONFIRMED = "UNCONFIRMED"            # Single failure observed, awaiting follow-up confirmation
    PERSISTENT = "PERSISTENT"              # Failure persisted across consecutive cycles (>= threshold)
    RECOVERED = "RECOVERED"                # Previously failing behavior successfully reverified
    TRANSIENT = "TRANSIENT"                # Single isolated failure resolved on next cycle (anomaly)


# Backward-compatible alias for existing code
PersistenceStatus = RegressionState


@dataclass
class BehaviorLedgerEntry(BaseContract):
    """
    Longitudinal record of truth for a verified atomic behavioral milestone.
    Answers: 'What exactly did AIQA establish as true, and what evidence proved it?'
    """
    milestone_id: str
    objective_id: str
    capability_id: str
    surface: str
    behavior_type: str
    expected_behavior: str
    required_evidence_types: List[str]

    first_verified_at: float = field(default_factory=time.time)
    last_verified_at: float = field(default_factory=time.time)
    last_verified_cycle: int = 1
    verification_count: int = 1

    evidence_fingerprint: str = ""
    observation_fingerprint: str = ""
    dom_capability_fingerprint: str = ""
    network_contract_fingerprint: str = ""

    status: MilestoneVerificationStatus = MilestoneVerificationStatus.SATISFIED
    evidence_ids: List[str] = field(default_factory=list)
    baseline_version: str = "v1.0"
    raw_evidence_summary: Dict[str, Any] = field(default_factory=dict)
    normalized_observations: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BehaviorComparison(BaseContract):
    """
    Structured outcome of deterministic comparison between current execution
    evidence and the historical ledger baseline.
    Separates point-in-time drift classification from longitudinal regression lifecycle state.
    """
    milestone_id: str
    objective_id: str
    capability_id: str
    previous_status: MilestoneVerificationStatus
    current_status: MilestoneVerificationStatus
    drift_classification: DriftClassification
    regression_state: RegressionState = RegressionState.NONE

    changed_fields: List[str] = field(default_factory=list)
    unchanged_fields: List[str] = field(default_factory=list)

    previous_fingerprint: str = ""
    current_fingerprint: str = ""
    evidence_ids: List[str] = field(default_factory=list)
    explanation: str = ""

    is_regression: bool = False
    is_safety_drift: bool = False
    compared_at: float = field(default_factory=time.time)


@dataclass
class RegressionRecord(BaseContract):
    """
    Temporal tracking of a detected regression or behavioral anomaly across cycles.
    """
    regression_id: str
    milestone_id: str
    objective_id: str
    capability_id: str
    surface: str

    last_known_good_cycle: int
    first_failure_cycle: int
    last_observed_cycle: int
    consecutive_failure_count: int = 1

    previous_evidence_fingerprint: str = ""
    current_evidence_fingerprint: str = ""
    drift_classification: DriftClassification = DriftClassification.REGRESSION
    regression_state: RegressionState = RegressionState.UNCONFIRMED
    persistence_status: Any = RegressionState.UNCONFIRMED

    detection_latency_cycles: int = 0
    recovery_latency_cycles: Optional[int] = None

    supporting_evidence_ids: List[str] = field(default_factory=list)
    detected_at: float = field(default_factory=time.time)
    recovered_at: Optional[float] = None
    regression_objective_id: Optional[str] = None
    semantic_triage_explanation: Optional[str] = None
    attribution_id: Optional[str] = None
    attribution_level: Optional[str] = None
    attribution_record: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        # Sync regression_state and persistence_status
        if isinstance(self.persistence_status, str):
            # Normalize legacy string values if needed
            val = self.persistence_status
            if "PERSISTENT" in val:
                self.regression_state = RegressionState.PERSISTENT
            elif "TRANSIENT" in val:
                self.regression_state = RegressionState.TRANSIENT
            elif "RECOVERED" in val:
                self.regression_state = RegressionState.RECOVERED
            elif "UNCONFIRMED" in val:
                self.regression_state = RegressionState.UNCONFIRMED
            self.persistence_status = self.regression_state
        elif self.regression_state != self.persistence_status:
            self.persistence_status = self.regression_state


@dataclass
class LongitudinalMetrics(BaseContract):
    """
    Mathematical metrics tracking behavioral stability, coverage, and regression dynamics over time.
    """
    total_tracked_milestones: int = 0
    satisfied_milestones: int = 0
    stale_milestones: int = 0
    regressed_milestones: int = 0

    behavioral_coverage_pct: float = 0.0
    coverage_delta_pct: float = 0.0

    active_regressions_count: int = 0
    persistent_regressions_count: int = 0
    transient_anomalies_count: int = 0

    transient_failure_rate: float = 0.0
    baseline_churn_rate: float = 0.0
    milestone_verification_frequency: float = 0.0
    mean_time_to_detection_cycles: float = 0.0
    mean_time_to_recovery_cycles: float = 0.0
