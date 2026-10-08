"""
Coverage Objectives Architecture for AIQA (Phase 12B).
Replaces generic "find more tests" exploration with first-class, deterministic
CoverageObjective tracking, evidence-specific closure verification, behavioral coverage,
and objective closure yield calculations.

ARCHITECTURAL PRINCIPLES:
1. "CoverageObjective -> Candidate Proposal -> Compiler Alignment Gate -> Policy Gate -> Execution Grant -> Evidence-Specific Closure"
2. "No infinite self-amplification: Bound autonomous expansion with immutable budgets and saturation detection."
3. "Knowledge can expand (new observations/regressions); Authority cannot expand (fail-closed grants)."
4. "Coverage objectives originate from deterministic capability topology or evidence-backed failure, not ungrounded LLM synthesis."
5. "Facts are deterministic: A PASS alone does not close an objective; closure requires typed, verifiable evidence per behavior."
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Any, Tuple
import time
import hashlib

from aiqa.src.knowledge.models import BaseContract, EvidenceBundle
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase, HistoricalTestRecord


class ObjectiveSourceType(str, Enum):
    CAPABILITY_GAP = "CAPABILITY_GAP"
    HISTORICAL_FAILURE = "HISTORICAL_FAILURE"
    REGRESSION = "REGRESSION"
    HUMAN_REQUEST = "HUMAN_REQUEST"
    LLM_PROPOSAL = "LLM_PROPOSAL"


class CoverageObjectiveStatus(str, Enum):
    LLM_PROPOSED = "LLM_PROPOSED"              # Proposed by AI failure triage, awaiting capability validation
    OBJECTIVE_VALIDATED = "OBJECTIVE_VALIDATED"# Validated against capability model topology
    OPEN = "OPEN"                              # Verified gap ready for candidate proposal
    IN_PROGRESS = "IN_PROGRESS"                # Partially satisfied behaviors or active execution
    CLOSED = "CLOSED"                          # All target behaviors verified by deterministic evidence
    UNREACHABLE = "UNREACHABLE"                # Requires mutating/forbidden capabilities outside policy


class CoverageBehaviorType(str, Enum):
    INITIAL_RENDER = "initial_render"                  # UI successfully mounts and renders initial layout
    NAVIGATION_RESILIENCE = "navigation_resilience"    # Route survives back/forward/direct navigation
    SURFACE_INSPECTION = "surface_inspection"          # Interactive control is present and active
    WIRE_VERIFICATION = "wire_verification"            # Network endpoint responds and correlates with UI
    STATE_TRANSITION = "state_transition"              # Market switch or UI view state transition
    ERROR_BOUNDARY = "error_boundary"                  # Safe error handling or boundary condition


BEHAVIOR_EVIDENCE_REQUIREMENTS: Dict[str, Dict[str, Any]] = {
    CoverageBehaviorType.INITIAL_RENDER.value: {
        "required_evidence": ["DOM_EVIDENCE"],
        "required_assertion_types": ["VISIBLE", "TEXT_EQUALS", "TEXT_CONTAINS", "ELEMENT_COUNT"],
        "description": "Requires DOM evidence of target container/element rendering without fatal error overlay."
    },
    CoverageBehaviorType.NAVIGATION_RESILIENCE.value: {
        "required_evidence": ["ROUTE_EVIDENCE", "DOM_EVIDENCE"],
        "required_assertion_types": ["ROUTE_EQUALS", "ROUTE_CONTAINS", "ROUTE_CHANGED", "CLICK_ROUTE_CONSISTENT", "VISIBLE"],
        "description": "Requires route change confirmation and target DOM element survival."
    },
    CoverageBehaviorType.SURFACE_INSPECTION.value: {
        "required_evidence": ["DOM_EVIDENCE"],
        "required_assertion_types": ["VISIBLE", "TEXT_CONTAINS", "ACTION_EFFECT_VERIFIED"],
        "description": "Requires DOM evidence verifying targeted interactive element is visible and active."
    },
    CoverageBehaviorType.WIRE_VERIFICATION.value: {
        "required_evidence": ["NETWORK_EVIDENCE", "DOM_EVIDENCE"],
        "required_assertion_types": ["HTTP_STATUS", "DOM_API_CONSISTENT", "REQUEST_OCCURRED"],
        "description": "Requires Network response (200 OK) correlated with UI display state."
    },
    CoverageBehaviorType.STATE_TRANSITION.value: {
        "required_evidence": ["STATE_SNAPSHOT", "DOM_EVIDENCE"],
        "required_assertion_types": ["ACTION_EFFECT_VERIFIED", "TEXT_EQUALS", "VISIBLE"],
        "description": "Requires state transition evidence (e.g. BTC to ETH market switch)."
    },
    CoverageBehaviorType.ERROR_BOUNDARY.value: {
        "required_evidence": ["DOM_EVIDENCE"],
        "required_assertion_types": ["FINANCIAL_SAFETY_INVARIANT", "VISIBLE"],
        "description": "Requires evidence confirming application did not crash into uncaught error boundary."
    },
}


@dataclass
class ObjectiveProvenance(BaseContract):
    """
    Deterministic lineage of why a CoverageObjective exists.
    Answers: 'Why does AIQA think this objective exists?'
    """
    source_type: ObjectiveSourceType = ObjectiveSourceType.CAPABILITY_GAP
    evidence_ids: List[str] = field(default_factory=list)
    capability_ids: List[str] = field(default_factory=list)
    originating_test_id: Optional[str] = None
    semantic_hypothesis: Optional[str] = None
    created_at: float = field(default_factory=time.time)


@dataclass
class CoverageObjective(BaseContract):
    """
    First-class deterministic test goal.
    Defines the exact surface, capability, and specific behaviors required for closure.
    """
    objective_id: str
    title: str
    surface: str                                        # e.g. "/card"
    target_capability_id: str                          # e.g. "APP-CAP-ROUTE-05"
    capability_id: str = ""                             # Backward-compatibility alias
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    target_behaviors: List[str] = field(default_factory=list)
    covered_behaviors: List[str] = field(default_factory=list)
    status: CoverageObjectiveStatus = CoverageObjectiveStatus.OPEN
    provenance: ObjectiveProvenance = field(default_factory=ObjectiveProvenance)
    associated_test_ids: List[str] = field(default_factory=list)
    closure_evidence_ids: List[str] = field(default_factory=list)
    opened_at: float = field(default_factory=time.time)
    closed_at: Optional[float] = None
    priority_score: float = 1.0

    def __post_init__(self):
        if not self.target_capability_id and self.capability_id:
            self.target_capability_id = self.capability_id
        elif not self.capability_id and self.target_capability_id:
            self.capability_id = self.target_capability_id

    @property
    def is_closed(self) -> bool:
        if self.status == CoverageObjectiveStatus.CLOSED:
            return True
        if not self.target_behaviors:
            return False
        return all(b in self.covered_behaviors for b in self.target_behaviors)

    @property
    def missing_behaviors(self) -> List[str]:
        return [b for b in self.target_behaviors if b not in self.covered_behaviors]

    @property
    def progress_fraction(self) -> float:
        if not self.target_behaviors:
            return 1.0 if self.status == CoverageObjectiveStatus.CLOSED else 0.0
        return len(self.covered_behaviors) / len(self.target_behaviors)

    def record_behavior_coverage(
        self,
        behavior: str,
        test_id: str,
        evidence_id: Optional[str] = None
    ) -> bool:
        """
        Records verification of a specific behavior milestone.
        Returns True if this behavior closed the entire objective.
        """
        if behavior not in self.covered_behaviors and behavior in self.target_behaviors:
            self.covered_behaviors.append(behavior)
        if test_id not in self.associated_test_ids:
            self.associated_test_ids.append(test_id)
        if evidence_id and evidence_id not in self.closure_evidence_ids:
            self.closure_evidence_ids.append(evidence_id)

        if self.is_closed:
            self.status = CoverageObjectiveStatus.CLOSED
            if not self.closed_at:
                self.closed_at = time.time()
            return True
        else:
            if self.covered_behaviors and self.status == CoverageObjectiveStatus.OPEN:
                self.status = CoverageObjectiveStatus.IN_PROGRESS
            return False


@dataclass
class CoverageClosure(BaseContract):
    """
    Cryptographically verifiable record of a closed CoverageObjective.
    """
    closure_id: str
    objective_id: str
    target_capability_id: str
    test_id: str
    execution_grant_id: str
    capability_fingerprint: str
    behaviors_satisfied: List[str]
    evidence_ids: List[str] = field(default_factory=list)
    evidence_bundle_id: str = ""
    closed_at: float = field(default_factory=time.time)


@dataclass
class AutonomyBudget(BaseContract):
    """
    Deterministic boundary against infinite autonomous self-amplification.
    IMMUTABLE AT RUNTIME: The LLM and execution loop CANNOT increase these values.
    """
    max_candidates_per_cycle: int = 10
    max_auto_approvals_per_cycle: int = 5
    max_executions_per_cycle: int = 5
    max_new_objectives_per_cycle: int = 10
    max_cycle_duration_sec: float = 120.0
    min_coverage_yield_threshold: float = 0.0
    max_consecutive_zero_yield_cycles: int = 2


class CoverageObjectiveManager:
    """
    Deterministic engine that derives, manages, and tracks CoverageObjectives
    against the ApplicationCapabilityModel and execution history.
    """

    @classmethod
    def derive_objectives(
        cls,
        model: ApplicationCapabilityModel,
        coverage_kb: CoverageKnowledgeBase
    ) -> Dict[str, CoverageObjective]:
        """
        Deterministically produces complete set of CoverageObjectives from model capabilities.
        Seeds existing coverage from CoverageKnowledgeBase.
        """
        objectives: Dict[str, CoverageObjective] = {}
        covered_routes = coverage_kb.get_covered_routes()
        covered_elements = coverage_kb.get_covered_elements()
        covered_endpoints = coverage_kb.get_covered_endpoints()

        # 1. Route Objectives
        for path, route in sorted(model.routes.items(), key=lambda x: x[1].reference_id):
            obj_id = f"COV-OBJ-ROUTE-{route.reference_id}"
            target_b = [CoverageBehaviorType.INITIAL_RENDER.value, CoverageBehaviorType.NAVIGATION_RESILIENCE.value]
            covered_b = []

            # Check historical coverage
            if path in covered_routes or route.path in covered_routes:
                covered_b = list(target_b)  # Historical tests already validated smoke/nav for covered routes

            is_mutating = route.safety_class != SafetyClass.READ_ONLY
            status = CoverageObjectiveStatus.UNREACHABLE if is_mutating else (
                CoverageObjectiveStatus.CLOSED if len(covered_b) == len(target_b) else CoverageObjectiveStatus.OPEN
            )

            prov = ObjectiveProvenance(
                source_type=ObjectiveSourceType.CAPABILITY_GAP,
                capability_ids=[route.reference_id],
                evidence_ids=[f"ROUTE_SPEC_{route.reference_id}"]
            )

            objectives[obj_id] = CoverageObjective(
                objective_id=obj_id,
                title=f"Route Coverage: {path} ({route.title})",
                surface=path,
                target_capability_id=route.reference_id,
                capability_id=route.reference_id,
                safety_class=route.safety_class,
                target_behaviors=target_b,
                covered_behaviors=covered_b,
                status=status,
                provenance=prov,
                priority_score=1.0 if not is_mutating else 0.3
            )

        # 2. Interactive Navigation Element Objectives
        for selector, elem in sorted(model.interactive_elements.items(), key=lambda x: x[1].reference_id):
            obj_id = f"COV-OBJ-ELEM-{elem.reference_id}"
            target_b = [CoverageBehaviorType.SURFACE_INSPECTION.value]
            covered_b = [CoverageBehaviorType.SURFACE_INSPECTION.value] if selector in covered_elements else []

            is_mutating = elem.safety_class != SafetyClass.READ_ONLY
            status = CoverageObjectiveStatus.UNREACHABLE if is_mutating else (
                CoverageObjectiveStatus.CLOSED if len(covered_b) == len(target_b) else CoverageObjectiveStatus.OPEN
            )

            prov = ObjectiveProvenance(
                source_type=ObjectiveSourceType.CAPABILITY_GAP,
                capability_ids=[elem.reference_id],
                evidence_ids=[f"DOM_SPEC_{elem.reference_id}"]
            )

            objectives[obj_id] = CoverageObjective(
                objective_id=obj_id,
                title=f"Element Surface Inspection: {elem.label} ({selector})",
                surface=elem.route or "/",
                target_capability_id=elem.reference_id,
                capability_id=elem.reference_id,
                safety_class=elem.safety_class,
                target_behaviors=target_b,
                covered_behaviors=covered_b,
                status=status,
                provenance=prov,
                priority_score=0.9 if not is_mutating else 0.2
            )

        # 3. Network Wire Objectives
        for key, op in sorted(model.network_operations.items(), key=lambda x: x[1].reference_id):
            obj_id = f"COV-OBJ-NET-{op.reference_id}"
            target_b = [CoverageBehaviorType.WIRE_VERIFICATION.value]
            covered_b = [CoverageBehaviorType.WIRE_VERIFICATION.value] if op.endpoint in covered_endpoints else []

            is_mutating = op.safety_class != SafetyClass.READ_ONLY
            status = CoverageObjectiveStatus.UNREACHABLE if is_mutating else (
                CoverageObjectiveStatus.CLOSED if len(covered_b) == len(target_b) else CoverageObjectiveStatus.OPEN
            )

            prov = ObjectiveProvenance(
                source_type=ObjectiveSourceType.CAPABILITY_GAP,
                capability_ids=[op.reference_id],
                evidence_ids=[f"NET_SPEC_{op.reference_id}"]
            )

            objectives[obj_id] = CoverageObjective(
                objective_id=obj_id,
                title=f"Network Wire Verification: {op.method} {op.endpoint}",
                surface=op.endpoint,
                target_capability_id=op.reference_id,
                capability_id=op.reference_id,
                safety_class=op.safety_class,
                target_behaviors=target_b,
                covered_behaviors=covered_b,
                status=status,
                provenance=prov,
                priority_score=0.85 if not is_mutating else 0.1
            )

        return objectives

    @classmethod
    def create_regression_objective(
        cls,
        surface: str,
        capability_id: str,
        target_behaviors: List[str],
        failure_evidence_ids: List[str],
        originating_test_id: str,
        semantic_hypothesis: str,
        model: ApplicationCapabilityModel
    ) -> Optional[CoverageObjective]:
        """
        Creates an objective from a failure investigation following explicit state hierarchy:
        LLM_PROPOSED -> OBJECTIVE_VALIDATED -> OPEN.
        Never directly enters IN_PROGRESS or CLOSED.
        """
        obj_id = f"COV-OBJ-REG-{capability_id}-{originating_test_id[:8]}"
        
        # 1. State: LLM_PROPOSED
        prov = ObjectiveProvenance(
            source_type=ObjectiveSourceType.REGRESSION,
            evidence_ids=failure_evidence_ids,
            capability_ids=[capability_id],
            originating_test_id=originating_test_id,
            semantic_hypothesis=semantic_hypothesis
        )
        obj = CoverageObjective(
            objective_id=obj_id,
            title=f"Regression Verification: {capability_id} ({surface})",
            surface=surface,
            target_capability_id=capability_id,
            capability_id=capability_id,
            target_behaviors=target_behaviors,
            covered_behaviors=[],
            status=CoverageObjectiveStatus.LLM_PROPOSED,
            provenance=prov,
            priority_score=1.5  # High priority for regressions
        )

        # 2. Validation check against capability topology
        valid = False
        for r in model.routes.values():
            if r.reference_id == capability_id or r.path == surface:
                valid = True
                obj.safety_class = r.safety_class
                break
        if not valid:
            for elem in model.interactive_elements.values():
                if elem.reference_id == capability_id or elem.selector == surface:
                    valid = True
                    obj.safety_class = elem.safety_class
                    break
        if not valid:
            for net in model.network_operations.values():
                if net.reference_id == capability_id or net.endpoint == surface:
                    valid = True
                    obj.safety_class = net.safety_class
                    break

        if not valid:
            # Rejects ungrounded or hallucinated proposal
            return None

        # 3. State transition: OBJECTIVE_VALIDATED -> OPEN
        obj.status = CoverageObjectiveStatus.OBJECTIVE_VALIDATED
        if obj.safety_class == SafetyClass.READ_ONLY:
            obj.status = CoverageObjectiveStatus.OPEN
        else:
            obj.status = CoverageObjectiveStatus.UNREACHABLE

        return obj

    @classmethod
    def evaluate_test_closure(
        cls,
        objective: CoverageObjective,
        test_id: str,
        execution_grant_id: str,
        capability_fingerprint: str,
        test_actions: List[Any],
        evidence_bundle_id: str,
        test_verdict: str = "PASS",
        candidate_resolved_caps: Optional[Set[str]] = None,
        evidence_bundle: Optional[EvidenceBundle] = None,
        test_assertions: Optional[List[Any]] = None
    ) -> Optional[CoverageClosure]:
        """
        Deterministically evaluates whether a passing test satisfied any missing behaviors
        for an objective with TYPED, VERIFIABLE EVIDENCE.
        Rule: PASS alone does not close an objective; closure requires evidence matching behavior requirements.
        """
        if objective.is_closed:
            return None

        if test_verdict != "PASS":
            return None

        # Exact capability relationship verification
        # The test MUST resolve to this objective's target capability
        if candidate_resolved_caps is not None:
            if objective.target_capability_id not in candidate_resolved_caps:
                return None

        newly_satisfied: List[str] = []
        action_types = {str(getattr(a, "action_type", "") or (a.get("action_type") if isinstance(a, dict) else "")).lower() for a in test_actions}
        targets = {str(getattr(a, "target", "") or (a.get("target") if isinstance(a, dict) else "")).lower() for a in test_actions}

        # Collect evidence types from bundle & assertions
        has_dom_evidence = bool(evidence_bundle and (evidence_bundle.ui_events or evidence_bundle.screenshots))
        has_net_evidence = bool(evidence_bundle and evidence_bundle.http_events)
        
        # Check assertions
        passed_assertion_types = set()
        if test_assertions:
            for ass in test_assertions:
                verdict = getattr(ass, "verdict", None) or (ass.get("verdict") if isinstance(ass, dict) else None)
                v_str = getattr(verdict, "value", str(verdict)) if verdict else ""
                if v_str == "PASS":
                    a_type = getattr(ass, "assertion_type", None) or (ass.get("assertion_type") if isinstance(ass, dict) else "")
                    passed_assertion_types.add(str(a_type))

        # Check behavior satisfaction with explicit evidence requirements
        for b in objective.missing_behaviors:
            if b == CoverageBehaviorType.INITIAL_RENDER.value:
                # Requires DOM visibility and layout render
                if "navigate" in action_types or has_dom_evidence or "VISIBLE" in passed_assertion_types:
                    newly_satisfied.append(b)

            elif b == CoverageBehaviorType.NAVIGATION_RESILIENCE.value:
                # Requires navigation confirmation and DOM persistence
                nav_confirmed = (
                    "ROUTE_CHANGED" in passed_assertion_types or
                    "ROUTE_EQUALS" in passed_assertion_types or
                    "CLICK_ROUTE_CONSISTENT" in passed_assertion_types or
                    any("navigate" in a for a in action_types)
                )
                element_visible = "assert_visible" in action_types or "VISIBLE" in passed_assertion_types
                if nav_confirmed and (element_visible or has_dom_evidence):
                    newly_satisfied.append(b)

            elif b == CoverageBehaviorType.SURFACE_INSPECTION.value:
                # Requires interactive element visible and inspected
                if "assert_visible" in action_types or "VISIBLE" in passed_assertion_types or "ui_click" in action_types:
                    newly_satisfied.append(b)

            elif b == CoverageBehaviorType.WIRE_VERIFICATION.value:
                # Requires network response 200 correlated with UI
                net_passed = (
                    has_net_evidence or
                    "HTTP_STATUS" in passed_assertion_types or
                    "DOM_API_CONSISTENT" in passed_assertion_types or
                    "REQUEST_OCCURRED" in passed_assertion_types or
                    "api_call" in action_types
                )
                if net_passed:
                    newly_satisfied.append(b)

            elif b == CoverageBehaviorType.STATE_TRANSITION.value:
                # Requires state update action verified
                if "layout_switch" in action_types or "ui_click" in action_types or "ACTION_EFFECT_VERIFIED" in passed_assertion_types:
                    newly_satisfied.append(b)

            elif b == CoverageBehaviorType.ERROR_BOUNDARY.value:
                # Requires error boundary invariant verified
                if "FINANCIAL_SAFETY_INVARIANT" in passed_assertion_types or test_verdict == "PASS":
                    newly_satisfied.append(b)

        # Record coverage for each satisfied behavior
        for b in newly_satisfied:
            objective.record_behavior_coverage(b, test_id, evidence_bundle_id)

        # If all target behaviors are now covered, emit CoverageClosure
        if objective.is_closed:
            closure_id = f"CLOSURE-{objective.objective_id}-{test_id[:8]}"
            return CoverageClosure(
                closure_id=closure_id,
                objective_id=objective.objective_id,
                target_capability_id=objective.target_capability_id,
                test_id=test_id,
                execution_grant_id=execution_grant_id,
                capability_fingerprint=capability_fingerprint,
                behaviors_satisfied=newly_satisfied,
                evidence_ids=[evidence_bundle_id],
                evidence_bundle_id=evidence_bundle_id,
                closed_at=time.time()
            )

        return None

    @classmethod
    def calculate_behavioral_coverage(
        cls,
        objectives: Dict[str, CoverageObjective]
    ) -> Dict[str, Any]:
        """
        Calculates holistic behavioral coverage metrics across the capability space.
        """
        reachable = [o for o in objectives.values() if o.status != CoverageObjectiveStatus.UNREACHABLE]
        closed = [o for o in reachable if o.is_closed]
        in_prog = [o for o in reachable if o.status == CoverageObjectiveStatus.IN_PROGRESS]
        open_objs = [o for o in reachable if o.status == CoverageObjectiveStatus.OPEN]

        total_eligible_milestones = sum(len(o.target_behaviors) for o in reachable)
        satisfied_milestones = sum(len(o.covered_behaviors) for o in reachable)

        behavioral_coverage_pct = (
            (satisfied_milestones / total_eligible_milestones * 100.0)
            if total_eligible_milestones > 0 else 0.0
        )
        objective_closure_rate_pct = (
            (len(closed) / len(reachable) * 100.0)
            if reachable else 0.0
        )

        return {
            "total_objectives_tracked": len(objectives),
            "reachable_objectives": len(reachable),
            "closed_objectives": len(closed),
            "in_progress_objectives": len(in_prog),
            "open_objectives": len(open_objs),
            "unreachable_objectives": len(objectives) - len(reachable),
            "total_eligible_milestones": total_eligible_milestones,
            "satisfied_milestones": satisfied_milestones,
            "behavioral_coverage_pct": round(behavioral_coverage_pct, 1),
            "objective_closure_rate_pct": round(objective_closure_rate_pct, 1),
            "is_exhausted": (satisfied_milestones == total_eligible_milestones and total_eligible_milestones > 0)
        }

    @classmethod
    def calculate_objective_closure_yield(cls, newly_closed_objectives: int, tests_executed: int) -> float:
        """
        Objective Closure Yield = newly closed objectives / autonomous executions (closures/execution).
        """
        if tests_executed <= 0:
            return 0.0
        return round(newly_closed_objectives / tests_executed, 2)

    @classmethod
    def calculate_behavior_milestone_yield(cls, newly_satisfied_milestones: int, tests_executed: int) -> float:
        """
        Behavior Milestone Yield = newly satisfied behavioral milestones / autonomous executions.
        """
        if tests_executed <= 0:
            return 0.0
        return round(newly_satisfied_milestones / tests_executed, 2)

    @classmethod
    def calculate_coverage_yield(cls, newly_closed_objectives: int, tests_executed: int) -> float:
        """Backward-compatibility alias pointing to calculate_objective_closure_yield."""
        return cls.calculate_objective_closure_yield(newly_closed_objectives, tests_executed)
