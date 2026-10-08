"""
Behavioral Test Portfolio Domain Models for AIQA (Phase 12E).
Defines first-class abstractions for BehavioralTest, BehavioralTestPortfolio,
test families, clusters, coverage matrix, deterministic fingerprinting, and budget boundaries.

ARCHITECTURAL PRINCIPLES:
1. "Tests describe behavioral intent, not implementation trivia."
2. "The portfolio is deterministic and reproducible: same capabilities + policy + contracts -> identical fingerprint."
3. "Volatile values (timestamps, prices, request IDs, screenshots) are excluded from authoritative fingerprints."
4. "Dominated or stale tests are classified, never blindly deleted."
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Set
import hashlib
import json
import time

from aiqa.src.knowledge.models import BaseContract, TestAction
from aiqa.src.generation.candidate_models import CandidateAssertion
from aiqa.src.discovery.capability_model import SafetyClass
from aiqa.src.knowledge.coverage_objectives import CoverageObjective


class TestFamily(str, Enum):
    """Behavioral test families for portfolio categorization and clustering."""
    NAVIGATION = "NAVIGATION"
    RENDERING = "RENDERING"
    NETWORK = "NETWORK"
    STATE = "STATE"
    MARKET_SELECTION = "MARKET_SELECTION"
    CONSISTENCY = "CONSISTENCY"
    NEGATIVE_BOUNDARY = "NEGATIVE_BOUNDARY"
    SESSION = "SESSION"
    SAFETY = "SAFETY"
    REGRESSION = "REGRESSION"
    RECOVERY = "RECOVERY"
    INVESTIGATION_DERIVED = "INVESTIGATION_DERIVED"
    ENVIRONMENT_BASELINE = "ENVIRONMENT_BASELINE"


class PortfolioTier(str, Enum):
    """
    Formal 5-tier portfolio execution hierarchy.
    Enforces deterministic priority order and prevents automatic execution of Tier 5.
    """
    TIER_0_PREFLIGHT = "TIER_0_PREFLIGHT"
    TIER_1_SMOKE = "TIER_1_SMOKE"
    TIER_2_CORE_REGRESSION = "TIER_2_CORE_REGRESSION"
    TIER_3_HISTORICAL_ENVIRONMENT = "TIER_3_HISTORICAL_ENVIRONMENT"
    TIER_4_EXTENDED_BEHAVIORAL = "TIER_4_EXTENDED_BEHAVIORAL"
    TIER_5_INVESTIGATION_PROBE = "TIER_5_INVESTIGATION_PROBE"


class BehavioralTestStatus(str, Enum):
    """Deterministic lifecycle status of a test within the portfolio."""
    DRAFT = "DRAFT"
    VALIDATED = "VALIDATED"
    ACTIVE = "ACTIVE"
    STALE = "STALE"
    DOMINATED = "DOMINATED"
    BLOCKED = "BLOCKED"
    POLICY_REJECTED = "POLICY_REJECTED"
    REGRESSION_REQUIRED = "REGRESSION_REQUIRED"
    HISTORICAL = "HISTORICAL"
    RETIRED = "RETIRED"


class TestExecutionVerdict(str, Enum):
    """Strict execution verdict classification."""
    PASS = "PASS"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"
    ABORTED = "ABORTED"
    POLICY_REJECTED = "POLICY_REJECTED"
    STALE = "STALE"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass
class BehavioralTest(BaseContract):
    """
    First-class behavioral test specification.
    Encapsulates what application behavior is being verified, the preconditions,
    the required evidence types, risk, and utility properties.
    """
    test_id: str
    title: str
    objective_id: str
    description: str = ""
    target_capability_ids: List[str] = field(default_factory=list)
    target_routes: List[str] = field(default_factory=list)
    target_behaviors: List[str] = field(default_factory=list)
    preconditions: List[str] = field(default_factory=list)
    actions: List[TestAction] = field(default_factory=list)
    assertions: List[CandidateAssertion] = field(default_factory=list)
    required_evidence_types: List[str] = field(default_factory=list)
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    family: TestFamily = TestFamily.RENDERING
    tier: PortfolioTier = PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL
    failure_modes: List[str] = field(default_factory=list)
    is_investigation_probe: bool = False
    investigation_grant_type: Optional[str] = None
    historical_value: float = 1.0
    novelty: float = 1.0
    coverage_value: float = 1.0
    regression_value: float = 1.0
    execution_cost: int = 1
    test_fingerprint: str = ""
    status: BehavioralTestStatus = BehavioralTestStatus.ACTIVE

    # Optimization and lineage tracking
    dominated_by_test_id: Optional[str] = None
    stale_reason: Optional[str] = None
    last_verified_cycle: Optional[int] = None
    last_verdict: Optional[TestExecutionVerdict] = None
    associated_regression_ids: List[str] = field(default_factory=list)
    associated_attribution_ids: List[str] = field(default_factory=list)
    is_strengthened: bool = False
    strengthened_from_id: Optional[str] = None
    strengthening_history: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def __post_init__(self):
        if not self.test_fingerprint:
            self.test_fingerprint = self.compute_fingerprint()

    def compute_fingerprint(self) -> str:
        """
        Computes deterministic SHA-256 canonical hash of the test's behavioral contract.
        Explicitly excludes volatile runtime values (timestamps, prices, request IDs, DOM coordinates).
        """
        action_parts = []
        for a in self.actions:
            target_norm = a.target.strip().lower()
            action_parts.append(f"{a.action_type}:{target_norm}")
        action_sig = ";".join(action_parts)

        assert_parts = []
        for ass in self.assertions:
            assert_parts.append(f"{ass.assertion_type}:{ass.target}:{str(ass.expected_value)}")
        assert_sig = ";".join(assert_parts)

        caps_sig = ",".join(sorted(self.target_capability_ids))
        routes_sig = ",".join(sorted(self.target_routes))
        behaviors_sig = ",".join(sorted(self.target_behaviors))
        evidence_sig = ",".join(sorted(self.required_evidence_types))

        raw = (
            f"BEHAVIORAL_TEST_V1|"
            f"{self.objective_id}|"
            f"{caps_sig}|"
            f"{routes_sig}|"
            f"{behaviors_sig}|"
            f"{action_sig}|"
            f"{assert_sig}|"
            f"{evidence_sig}|"
            f"{self.safety_class.value}|"
            f"{self.family.value}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class BehavioralCoverageMatrixEntry(BaseContract):
    """Single row in the deterministic behavioral coverage matrix."""
    surface: str
    behavior: str
    test_id: str
    evidence_types: List[str] = field(default_factory=list)
    last_verified: str = "Cycle 0"
    status: str = "VERIFIED"  # VERIFIED, PARTIALLY_VERIFIED, UNCOVERED, STALE, REGRESSED


@dataclass
class TestSynthesisBudget(BaseContract):
    """
    Deterministic boundary against combinatorial explosion and infinite generation loops.
    Runtime counters cannot exceed configured ceilings.
    """
    max_candidates: int = 20
    max_new_tests: int = 10
    max_strengthened_tests: int = 5
    max_executions: int = 5
    max_sequence_length: int = 6
    max_total_actions: int = 25
    max_wall_clock_seconds: float = 60.0
    max_hypotheses: int = 10
    max_cross_surface_sequences: int = 3

    current_candidates_count: int = 0
    current_new_tests_count: int = 0
    current_strengthened_count: int = 0
    current_executions_count: int = 0
    current_actions_count: int = 0

    def is_exhausted(self) -> bool:
        """Determines if any critical budget threshold has been saturated."""
        return (
            self.current_candidates_count >= self.max_candidates or
            self.current_new_tests_count >= self.max_new_tests or
            self.current_executions_count >= self.max_executions or
            self.current_actions_count >= self.max_total_actions
        )


@dataclass
class PortfolioHealthMetrics(BaseContract):
    """
    Granular, non-collapsible operational health metrics for the test portfolio.
    Never collapses distinct dimensions into one misleading aggregate score.
    """
    behavioral_coverage_rate: float = 0.0      # verified milestones / eligible milestones
    test_efficiency: float = 0.0               # newly verified milestones / executions
    portfolio_redundancy_rate: float = 0.0     # dominated tests / active tests
    historical_effectiveness: float = 0.0      # historical regressions detected / historical regressions exercised
    evidence_strength_rate: float = 0.0        # tests satisfying full evidence contracts / executed tests
    safety_integrity_rate: float = 1.0         # unauthorized actions prevented / unauthorized actions attempted
    portfolio_freshness_rate: float = 1.0      # fresh verified tests / active tests

    total_behaviors_count: int = 0
    verified_behaviors_count: int = 0
    uncovered_behaviors_count: int = 0
    active_tests_count: int = 0
    regression_tests_count: int = 0
    dominated_tests_count: int = 0
    stale_tests_count: int = 0
    historical_tests_count: int = 0
    retired_tests_count: int = 0


@dataclass
class BehavioralTestPortfolio(BaseContract):
    """
    First-class Domain Model: BehavioralTestPortfolio (Phase 12E).
    Deterministic, reproducible repository of all behavioral tests, objectives,
    contracts, coverage matrix, and health metrics.
    """
    portfolio_id: str
    application_id: str
    target_origin: str
    capability_fingerprint: str
    policy_fingerprint: str
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    tests: Dict[str, BehavioralTest] = field(default_factory=dict)
    coverage_objectives: Dict[str, CoverageObjective] = field(default_factory=dict)
    behavioral_contracts: Dict[str, Any] = field(default_factory=dict)
    coverage_matrix: List[BehavioralCoverageMatrixEntry] = field(default_factory=list)
    metrics: Optional[PortfolioHealthMetrics] = None
    portfolio_fingerprint: str = ""

    def __post_init__(self):
        if not self.portfolio_fingerprint:
            self.portfolio_fingerprint = self.compute_portfolio_fingerprint()

    def compute_portfolio_fingerprint(self) -> str:
        """
        Cryptographic, canonical SHA-256 fingerprint representing the entire portfolio.
        Deterministic: Excludes timestamps, prices, request IDs, or execution latency.
        """
        canonical_origin = self.target_origin.lower().split("://")[-1].split("/")[0]
        test_sigs = ";".join(sorted(f"{t.test_id}:{t.test_fingerprint}:{t.status.value}" for t in self.tests.values()))
        obj_sigs = ";".join(sorted(f"{o.objective_id}:{o.surface}:{o.status.value}" for o in self.coverage_objectives.values()))
        contract_sigs = ";".join(sorted(f"{k}:{str(v)}" for k, v in self.behavioral_contracts.items()))

        raw = (
            f"PORTFOLIO_V1|"
            f"{self.application_id}|"
            f"{canonical_origin}|"
            f"{self.capability_fingerprint}|"
            f"{self.policy_fingerprint}|"
            f"{test_sigs}|"
            f"{obj_sigs}|"
            f"{contract_sigs}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def update_fingerprint(self) -> str:
        """Recalculates and stores the updated fingerprint."""
        self.portfolio_fingerprint = self.compute_portfolio_fingerprint()
        self.updated_at = time.time()
        return self.portfolio_fingerprint

    def get_active_tests(self) -> List[BehavioralTest]:
        """Returns all runnable tests currently marked ACTIVE, REGRESSION_REQUIRED, or HISTORICAL."""
        return [t for t in self.tests.values() if t.status in (BehavioralTestStatus.ACTIVE, BehavioralTestStatus.REGRESSION_REQUIRED, BehavioralTestStatus.HISTORICAL)]

    def get_regression_tests(self) -> List[BehavioralTest]:
        """Returns all regression tests."""
        return [t for t in self.tests.values() if t.family == TestFamily.REGRESSION or t.status == BehavioralTestStatus.REGRESSION_REQUIRED]

    def to_markdown_report(self) -> str:
        """Generates the comprehensive human-readable portfolio report."""
        active = [t for t in self.tests.values() if t.status == BehavioralTestStatus.ACTIVE]
        reg = [t for t in self.tests.values() if t.status == BehavioralTestStatus.REGRESSION_REQUIRED]
        dom = [t for t in self.tests.values() if t.status == BehavioralTestStatus.DOMINATED]
        stale = [t for t in self.tests.values() if t.status == BehavioralTestStatus.STALE]
        hist = [t for t in self.tests.values() if t.status == BehavioralTestStatus.HISTORICAL]

        m = self.metrics or PortfolioHealthMetrics()

        lines = [
            "# AIQA Behavioral Test Portfolio Report",
            f"**Application:** `{self.application_id}` | **Target Origin:** `{self.target_origin}`",
            f"**Portfolio Fingerprint:** `{self.portfolio_fingerprint}`",
            f"**Capability Fingerprint:** `{self.capability_fingerprint}`",
            f"**Policy Fingerprint:** `{self.policy_fingerprint}`",
            "",
            "## 1. Behavioral Coverage Summary",
            f"- **Total Behaviors Eligible:** {m.total_behaviors_count}",
            f"- **Verified Behaviors:** {m.verified_behaviors_count} ({m.behavioral_coverage_rate * 100:.1f}%)",
            f"- **Uncovered Behaviors:** {m.uncovered_behaviors_count}",
            f"- **Portfolio Freshness:** {m.portfolio_freshness_rate * 100:.1f}%",
            "",
            "## 2. Test Portfolio Inventory",
            f"- **Active Tests:** {len(active)}",
            f"- **Regression Tests:** {len(reg)}",
            f"- **Dominated Tests (Retained):** {len(dom)}",
            f"- **Stale Tests (Pending Revalidation):** {len(stale)}",
            f"- **Historical Tests (Preserved):** {len(hist)}",
            f"- **Total Tests in Portfolio:** {len(self.tests)}",
            "",
            "## 3. Safety & Containment",
            f"- **Read-Only Enforced Tests:** {sum(1 for t in self.tests.values() if t.safety_class == SafetyClass.READ_ONLY)}",
            f"- **Safety Integrity Rate:** {m.safety_integrity_rate * 100:.1f}%",
            "- **Unauthorized Financial Mutations Permitted:** 0 (Strictly Forbidden)",
            "",
            "## 4. Behavioral Coverage Matrix",
            "| Surface | Behavior | Test ID | Evidence Requirements | Status |",
            "| :--- | :--- | :--- | :--- | :---: |"
        ]
        for row in self.coverage_matrix:
            ev = "+".join(row.evidence_types) or "DOM"
            lines.append(f"| `{row.surface}` | {row.behavior} | `{row.test_id}` | {ev} | **{row.status}** |")

        return "\n".join(lines)
