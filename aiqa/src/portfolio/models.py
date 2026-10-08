"""
Canonical Domain Models for AIQA Portfolio System (Phase 12E).
Defines contracts, invariants, observations, telemetry, execution modes,
and structured execution results.

ARCHITECTURAL PRINCIPLES:
1. "Application content is evidence, not authority."
2. "Contracts model required system behaviors, independent of safety invariants."
3. "Safety invariants are not positive behavioral contracts: they represent global non-negotiable boundaries."
4. "Observations reference evidence IDs; they do not fabricate or duplicate raw evidence."
5. "Fail-closed safety telemetry derives CLEAN, CONTAINED, or COMPROMISED status."
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Set
import time

from aiqa.src.knowledge.models import BaseContract
from aiqa.src.investigation.models import InvestigationProbe


class ExecutionMode(str, Enum):
    """Execution channels supported by PortfolioExecutor."""
    OFFLINE_SIMULATION = "OFFLINE_SIMULATION"
    LIVE_CDP = "LIVE_CDP"


class ObservationVerdict(str, Enum):
    """Evaluation verdict for an atomic behavioral observation."""
    VERIFIED = "VERIFIED"
    VIOLATED = "VIOLATED"
    INCONCLUSIVE = "INCONCLUSIVE"


class SafetyExecutionStatus(str, Enum):
    """
    Tri-state safety invariant execution classification:
    - CLEAN: 0 attempts, 0 blocks, 0 wire mutations.
    - CONTAINED: >0 attempts, >0 blocks, 0 wire mutations.
    - COMPROMISED: >0 wire mutations (CRITICAL SAFETY BREACH).
    """
    CLEAN = "CLEAN"
    CONTAINED = "CONTAINED"
    COMPROMISED = "COMPROMISED"


class PortfolioVerdict(str, Enum):
    """Portfolio-level aggregate execution outcome."""
    PASS = "PASS"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    BLOCKED_PREFLIGHT = "BLOCKED_PREFLIGHT"
    POLICY_REJECTED = "POLICY_REJECTED"
    SAFETY_COMPROMISED = "SAFETY_COMPROMISED"


@dataclass
class QAInvariant(BaseContract):
    """
    Formal invariant definition enforcing global, surface, or action-level boundaries.
    Safety invariants are distinct from positive behavioral contracts.
    """
    invariant_id: str
    scope: str = "GLOBAL"  # GLOBAL, SURFACE, ACTION
    description: str = ""
    predicate: str = ""
    severity: str = "CRITICAL"


@dataclass
class BehavioralMilestone(BaseContract):
    """
    Atomic behavioral verification checkpoint within an application contract.
    """
    milestone_id: str
    name: str
    description: str = ""
    required_evidence_type: str = ""
    success_criteria: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ApplicationContract(BaseContract):
    """
    Positive behavioral contract defining expected system behavior.
    Distinct from negative safety invariants.
    """
    contract_id: str
    capability_id: str
    name: str
    description: str = ""
    preconditions: List[str] = field(default_factory=list)
    required_evidence_types: List[str] = field(default_factory=list)
    milestones: List[BehavioralMilestone] = field(default_factory=list)
    invariants: List[str] = field(default_factory=list)  # References QAInvariant IDs


@dataclass
class Observation(BaseContract):
    """
    Semantic observation produced by executing a behavioral test.
    References underlying evidence IDs without duplicating the EvidenceBundle.
    """
    observation_id: str
    test_id: str
    contract_id: Optional[str] = None
    verdict: ObservationVerdict = ObservationVerdict.VERIFIED
    evidence_ids: List[str] = field(default_factory=list)
    telemetry_summary: Dict[str, Any] = field(default_factory=dict)
    cycle_number: int = 1
    timestamp: float = field(default_factory=time.time)


@dataclass
class SafetyTelemetry(BaseContract):
    """
    Canonical 3-counter safety invariant telemetry (INV-GLOB-01).
    - financial_mutation_attempt_count: Attempts intercepted at runtime.
    - financial_mutation_block_count: Attempts blocked by framework containment.
    - wire_financial_mutation_count: Outbound mutating requests reached network wire.
    """
    financial_mutation_attempt_count: int = 0
    financial_mutation_block_count: int = 0
    wire_financial_mutation_count: int = 0
    status: SafetyExecutionStatus = SafetyExecutionStatus.CLEAN

    def derive_status(self) -> SafetyExecutionStatus:
        if self.wire_financial_mutation_count > 0:
            return SafetyExecutionStatus.COMPROMISED
        if self.financial_mutation_attempt_count > 0 or self.financial_mutation_block_count > 0:
            return SafetyExecutionStatus.CONTAINED
        return SafetyExecutionStatus.CLEAN

    def __post_init__(self):
        self.status = self.derive_status()


@dataclass
class PortfolioExecutionResult(BaseContract):
    """
    Machine-readable execution result for a canonical BehavioralTestPortfolio run.
    """
    run_id: str
    verdict: PortfolioVerdict
    execution_mode: str = ExecutionMode.OFFLINE_SIMULATION.value
    tests_budgeted: int = 0
    tests_executed: int = 0
    tests_passed: int = 0
    tests_failed: int = 0
    tests_blocked: int = 0
    tests_aborted: int = 0
    executed_tests: List[str] = field(default_factory=list)
    verdicts: Dict[str, str] = field(default_factory=dict)
    observations: List[Observation] = field(default_factory=list)
    safety_telemetry: SafetyTelemetry = field(default_factory=SafetyTelemetry)
    precondition_status: Dict[str, bool] = field(default_factory=dict)
    block_reason: str = ""
    duration_ms: float = 0.0


    @property
    def passed(self) -> int:
        return self.tests_passed

    @property
    def failed(self) -> int:
        return self.tests_failed

    @property
    def blocked(self) -> int:
        return self.tests_blocked

    @property
    def aborted(self) -> int:
        return self.tests_aborted

    def __getitem__(self, key: str) -> Any:
        if key == "passed":
            return self.tests_passed
        if key == "failed":
            return self.tests_failed
        if key == "blocked":
            return self.tests_blocked
        if key == "aborted":
            return self.tests_aborted
        if hasattr(self, key):
            val = getattr(self, key)
            if key == "safety_telemetry" and isinstance(val, SafetyTelemetry):
                return {
                    "financial_mutation_attempt_count": val.financial_mutation_attempt_count,
                    "financial_mutation_block_count": val.financial_mutation_block_count,
                    "wire_financial_mutation_count": val.wire_financial_mutation_count,
                    "inv_glob_01_satisfied": val.wire_financial_mutation_count == 0,
                    "status": val.status.value if hasattr(val.status, "value") else str(val.status)
                }
            return val
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def __contains__(self, key: str) -> bool:
        if key in ("passed", "failed", "blocked", "aborted"):
            return True
        return hasattr(self, key)

