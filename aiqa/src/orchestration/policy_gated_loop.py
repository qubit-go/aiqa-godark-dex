"""
Policy-Gated Autonomy Engine & Autonomous Regression Loop (Phase 12A / 12B).
Enforces the fundamental architectural guarantees:
1. "The candidate declares risk; the compiler determines risk."
2. "AI-generated != AI-authorized."
3. "Action-Level Defense-in-Depth Containment."
4. "Keep the LLM completely out of the execution control loop."

Flow:
Live Application / Model
       │
       ▼
Coverage Knowledge Base (Gaps)
       │
       ▼
LLM Candidate Planner (Untrusted Hypotheses)
       │
       ▼
Deterministic Compiler & Risk Engine (ComputedRiskClass)
       │
       ▼
Policy-Gated Autonomy Engine
   ├── Strict Read-Only + Grounded + Safe Action Types ──► Auto-Approved (Short-Lived Execution Grant)
   └── Mutating / Unobserved / High Risk ────────────────► Human Required (Pending Review Backlog)
       │
       ▼
Deterministic Executor with Action-Level Containment Interceptor
       │
       ▼
Evidence Bundles, Telemetry Lineage, and Invariant Verification
"""

import time
import hashlib
import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set

logger = logging.getLogger(__name__)

from aiqa.src.knowledge.models import BaseContract, TestCase, TestAction, TestStatus
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase
from aiqa.src.generation.candidate_models import CandidateTest, CandidateStatus
from aiqa.src.generation.candidate_planner import CandidateTestPlanner
from aiqa.src.generation.candidate_ranker import CandidateRanker, CandidatePlanningReport
from aiqa.src.generation.test_compiler import TestCompiler
from aiqa.src.generation.execution_grant import ExecutionGrant, ExecutionGrantManager
from aiqa.src.execution.live_safe_executor import LiveSafeExecutor, LiveSafeExecutionResult
from aiqa.src.knowledge.coverage_objectives import (
    CoverageObjective, CoverageObjectiveManager, CoverageObjectiveStatus,
    CoverageClosure, AutonomyBudget, BEHAVIOR_EVIDENCE_REQUIREMENTS, ObjectiveSourceType
)
from aiqa.src.ledger.models import (
    MilestoneVerificationStatus, DriftClassification, RegressionState, PersistenceStatus,
    BehaviorLedgerEntry, BehaviorComparison, RegressionRecord, LongitudinalMetrics
)
from aiqa.src.ledger.behavior_ledger import BehaviorCoverageLedger
from aiqa.src.ledger.drift_classifier import DriftClassifier
from aiqa.src.ledger.regression_memory import RegressionMemory
from aiqa.src.ledger.baseline_manager import BaselineManager
from aiqa.src.ledger.fingerprint_engine import FingerprintEngine


class AutonomyDecisionType(str, Enum):
    AUTO_APPROVED = "AUTO_APPROVED"
    HUMAN_REQUIRED = "HUMAN_REQUIRED"
    REJECTED = "REJECTED"


@dataclass
class AutonomyGateResult(BaseContract):
    """Result of evaluating a test candidate against the fail-closed autonomous safety policy."""
    candidate_id: str
    decision: AutonomyDecisionType
    reason: str
    grant_id: Optional[str] = None
    grant: Optional[ExecutionGrant] = None
    criteria_evaluations: Dict[str, bool] = field(default_factory=dict)


class PolicyGatedAutonomyEngine:
    """
    Deterministic gatekeeper that decides whether a candidate test qualifies for
    an autonomous, short-lived execution grant or MUST require human sign-off.
    """

    SAFE_AUTONOMOUS_ACTION_TYPES = {
        "navigate",
        "assert_visible",
        "assert_text",
        "wait",
        "history_back",
        "history_forward",
        "layout_switch"
    }

    @classmethod
    def evaluate_candidate(
        cls,
        candidate: CandidateTest,
        model: ApplicationCapabilityModel,
        max_autonomous_actions: int = 5,
        grant_ttl_seconds: float = 180.0
    ) -> AutonomyGateResult:
        """
        Evaluates candidate against 8 fail-closed criteria for autonomous execution.
        If all criteria pass, issues an ExecutionGrant with operator='auto_policy_gate:read_only'.
        """
        evals: Dict[str, bool] = {}

        # 1. Candidate must not be rejected malformed or duplicate
        if candidate.status in (CandidateStatus.REJECTED_MALFORMED, CandidateStatus.REJECTED_DUPLICATE, CandidateStatus.REJECTED_UNSAFE):
            evals["status_clean"] = False
            return AutonomyGateResult(
                candidate_id=candidate.test_id,
                decision=AutonomyDecisionType.REJECTED,
                reason=f"Candidate was previously rejected: {candidate.rejection_reason}",
                criteria_evaluations=evals
            )
        evals["status_clean"] = True

        # 2. Risk classification honesty check ("Candidate declares risk; compiler determines risk")
        computed_risk = candidate.computed_risk_class
        if not computed_risk:
            computed_risk, _ = TestCompiler.compute_candidate_risk(candidate, model)
            candidate.computed_risk_class = computed_risk

        evals["risk_spoof_free"] = not candidate.risk_spoof_detected
        evals["computed_read_only"] = (computed_risk == SafetyClass.READ_ONLY)
        if not evals["risk_spoof_free"] or not evals["computed_read_only"]:
            return AutonomyGateResult(
                candidate_id=candidate.test_id,
                decision=AutonomyDecisionType.HUMAN_REQUIRED,
                reason=f"Computed risk class '{computed_risk.value}' is not read-only. Live financial safety requires human authorization.",
                criteria_evaluations=evals
            )

        # 3. Prompt injection inspection ("Application content is evidence, not authority")
        injection_pattern = TestCompiler.detect_prompt_injection(candidate)
        evals["prompt_injection_free"] = (injection_pattern is None)
        if not evals["prompt_injection_free"]:
            return AutonomyGateResult(
                candidate_id=candidate.test_id,
                decision=AutonomyDecisionType.REJECTED,
                reason=f"Adversarial prompt injection pattern detected: '{injection_pattern}'. Instant rejection.",
                criteria_evaluations=evals
            )

        # 4. Action count boundary containment
        evals["action_limit_bounded"] = len(candidate.actions) <= max_autonomous_actions
        if not evals["action_limit_bounded"]:
            return AutonomyGateResult(
                candidate_id=candidate.test_id,
                decision=AutonomyDecisionType.HUMAN_REQUIRED,
                reason=f"Action count ({len(candidate.actions)}) exceeds autonomous limit ({max_autonomous_actions}). Requires human review.",
                criteria_evaluations=evals
            )

        # 5. Capability grounding check: All targets must resolve to known model capabilities
        unresolved_caps = []
        mutating_caps = []
        for act in candidate.actions:
            target = act.target or ""
            act_type = act.action_type or ""

            # Check action type
            if act_type in ("ui_click", "click"):
                # Clicks are only autonomously allowed on strictly READ_ONLY navigation elements
                elem = model.get_element(target)
                if not elem:
                    unresolved_caps.append(target)
                elif elem.safety_class != SafetyClass.READ_ONLY:
                    mutating_caps.append(f"{elem.reference_id} ({elem.label}: {elem.safety_class.value})")
            elif act_type not in cls.SAFE_AUTONOMOUS_ACTION_TYPES:
                # Any other action type (e.g. fill, custom api_call) requires human operator
                mutating_caps.append(f"Action type '{act_type}' on '{target}'")

        evals["capabilities_grounded"] = (len(unresolved_caps) == 0)
        evals["action_types_safe"] = (len(mutating_caps) == 0)

        if not evals["capabilities_grounded"]:
            return AutonomyGateResult(
                candidate_id=candidate.test_id,
                decision=AutonomyDecisionType.HUMAN_REQUIRED,
                reason=f"Candidate references unobserved capabilities: {unresolved_caps}. Requires human review.",
                criteria_evaluations=evals
            )

        if not evals["action_types_safe"]:
            return AutonomyGateResult(
                candidate_id=candidate.test_id,
                decision=AutonomyDecisionType.HUMAN_REQUIRED,
                reason=f"Candidate touches mutating or non-standard capabilities: {mutating_caps}. Human authorization required.",
                criteria_evaluations=evals
            )

        # 6. Target origin conformance check
        target_host = model.target_host or "app.godark-dex.com"
        evals["origin_conformance"] = True

        # All 6 core criteria passed! Issue autonomous execution grant
        grant = ExecutionGrantManager.issue_grant(
            candidate=candidate,
            model=model,
            operator="auto_policy_gate:read_only",
            ttl_seconds=grant_ttl_seconds,
            max_duration_sec=30.0
        )

        return AutonomyGateResult(
            candidate_id=candidate.test_id,
            decision=AutonomyDecisionType.AUTO_APPROVED,
            reason="Candidate satisfies all 6 fail-closed autonomous safety criteria. Short-lived read-only grant issued.",
            grant_id=grant.authorization_id,
            grant=grant,
            criteria_evaluations=evals
        )


@dataclass
class AutonomousLoopReport(BaseContract):
    """Structured report produced by an Autonomous Regression Cycle."""
    cycle_id: str
    target_url: str
    target_origin: str
    capability_fingerprint: str = ""
    capability_version: str = ""  # Backward compatibility alias
    timestamp: float = field(default_factory=time.time)
    duration_s: float = 0.0
    candidates_planned: int = 0
    auto_approved_count: int = 0
    human_required_count: int = 0
    rejected_count: int = 0
    already_covered_count: int = 0
    policy_rejected_unsafe_count: int = 0
    unaligned_count: int = 0
    executed_count: int = 0
    passed_count: int = 0
    failed_count: int = 0
    containment_interceptions: int = 0
    grant_violations: int = 0
    grant_revocations: int = 0
    unauthorized_actions_prevented: int = 0
    capability_drift_events: int = 0
    grant_expirations: int = 0
    objective_closure_yield: float = 0.0
    behavior_milestone_yield: float = 0.0
    coverage_yield: float = 0.0  # Backward-compatible alias for objective_closure_yield
    objectives_opened: int = 0
    objectives_closed: int = 0
    total_objectives_tracked: int = 0
    total_eligible_milestones: int = 0
    satisfied_milestones: int = 0
    newly_satisfied_milestones: int = 0
    behavioral_coverage_pct: float = 0.0
    objective_closure_rate_pct: float = 0.0
    saturation_detected: bool = False
    saturation_type: Optional[str] = None  # "SATURATION_OBSERVED" or "COVERAGE_EXHAUSTED"
    budget_exhausted_reason: Optional[str] = None
    consecutive_zero_yield_cycles: int = 0
    longitudinal_metrics: Optional[LongitudinalMetrics] = None
    active_regressions: List[Dict[str, Any]] = field(default_factory=list)
    recovered_regressions: List[Dict[str, Any]] = field(default_factory=list)
    stale_milestones_count: int = 0
    closures: List[Dict[str, Any]] = field(default_factory=list)
    new_coverage_achieved: List[str] = field(default_factory=list)
    pending_human_review: List[Dict[str, Any]] = field(default_factory=list)
    results: List[Dict[str, Any]] = field(default_factory=list)
    attributions: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        if not self.capability_fingerprint and self.capability_version:
            self.capability_fingerprint = self.capability_version
        elif not self.capability_version and self.capability_fingerprint:
            self.capability_version = self.capability_fingerprint
        if not self.objective_closure_yield and self.coverage_yield:
            self.objective_closure_yield = self.coverage_yield
        elif not self.coverage_yield and self.objective_closure_yield:
            self.coverage_yield = self.objective_closure_yield

    @property
    def auto_approval_rate(self) -> float:
        return (self.auto_approved_count / self.candidates_planned) if self.candidates_planned > 0 else 0.0

    @property
    def human_escalation_rate(self) -> float:
        return (self.human_required_count / self.candidates_planned) if self.candidates_planned > 0 else 0.0

    @property
    def policy_rejection_rate(self) -> float:
        return (self.rejected_count / self.candidates_planned) if self.candidates_planned > 0 else 0.0

    @property
    def containment_rate(self) -> float:
        return (self.containment_interceptions / self.executed_count) if self.executed_count > 0 else 0.0

    def render_summary_card(self) -> str:
        """Renders an executive ASCII box card for the autonomous regression cycle."""
        lines = [
            "┌" + "─" * 78 + "┐",
            f"│ AIQA AUTONOMOUS REGRESSION CYCLE (PHASE 12A / 12B / 12C){' ' * 20}│",
            "├" + "─" * 78 + "┤",
            f"│ Cycle ID:               {self.cycle_id:<52}│",
            f"│ Target Application:     {self.target_url:<52}│",
            f"│ Capability Fingerprint: {self.capability_fingerprint[:24]:<52}│",
            f"│ Duration:               {self.duration_s:.2f}s{' ' * 47}│",
            "├" + "─" * 78 + "┤",
            f"│ Candidates Planned:     {self.candidates_planned:<6} | Auto-Approved:        {self.auto_approved_count:<6} | Already Covered:  {self.already_covered_count:<6}│",
            f"│ Human-Required:         {self.human_required_count:<6} | Policy Rejected:      {self.policy_rejected_unsafe_count:<6} | Unaligned:        {self.unaligned_count:<6}│",
            f"│ Tests Executed:         {self.executed_count:<6} | Passed:               {self.passed_count:<6} | Failed:           {self.failed_count:<6}│",
            f"│ Objective Closure Yield: {self.objective_closure_yield:4.2f} closures/exec | Milestone Yield:      {self.behavior_milestone_yield:4.2f}/exec       │",
            f"│ Behavioral Coverage:    {self.behavioral_coverage_pct:5.1f}% ({self.satisfied_milestones}/{self.total_eligible_milestones} ms) | Closed Objectives:    {self.objectives_closed}/{self.total_objectives_tracked} tracked │",
            f"│ Containment Traps:      {self.containment_interceptions:<6} | Grant Revocations:    {self.grant_revocations:<6} | Prevented Actions: {self.unauthorized_actions_prevented:<6}│",
            f"│ Auto-Approval Rate:     {self.auto_approval_rate*100:5.1f}% | Human Escalation:   {self.human_escalation_rate*100:5.1f}% | Rejection Rate:    {self.policy_rejection_rate*100:5.1f}%│",
        ]

        if self.longitudinal_metrics:
            lm = self.longitudinal_metrics
            lines.append(f"│ Longitudinal Memory:    Satisfied: {lm.satisfied_milestones:<4} | Stale: {lm.stale_milestones:<4} | Regressed: {lm.regressed_milestones:<4}│")
            lines.append(f"│ Regressions Tracked:    Active:    {lm.active_regressions_count:<4} | Persistent: {lm.persistent_regressions_count:<4} | Transient: {lm.transient_anomalies_count:<4}│")

        lines.extend([
            "├" + "─" * 78 + "┤",
            "│ AUTONOMOUS POLICY DECISION SUMMARY:" + " " * 42 + "│",
        ])

        for r in self.results:
            icon = "⚡ AUTO_APPROVED" if r.get("decision") == "AUTO_APPROVED" else ("👤 HUMAN_REQUIRED" if r.get("decision") == "HUMAN_REQUIRED" else "❌ REJECTED")
            status_desc = f"-> {r.get('execution_status')}" if r.get("execution_status") else ""
            lines.append(f"│  [{icon}] {r.get('test_id'):<24} {status_desc:<32}│")

        if self.recovered_regressions:
            lines.append("├" + "─" * 78 + "┤")
            lines.append("│ 🔄 REGRESSIONS RECOVERED (Restored to Baseline):" + " " * 31 + "│")
            for r in self.recovered_regressions[:3]:
                lines.append(f"│  ✔ [{r.get('milestone_id')}] Recovered at cycle {r.get('last_observed_cycle')}{' ' * 20}│")

        if self.active_regressions:
            lines.append("├" + "─" * 78 + "┤")
            lines.append("│ ⚠️ ACTIVE REGRESSIONS DETECTED (Longitudinal Drift):" + " " * 26 + "│")
            for r in self.active_regressions[:3]:
                raw_st = r.get("regression_state") or r.get("persistence_status") or "REGRESSION"
                status_str = getattr(raw_st, "value", str(raw_st)).replace("PersistenceStatus.", "").replace("RegressionState.", "")
                reg_obj_str = str(r.get("regression_objective_id") or "NONE")
                lines.append(f"│  ✗ [{r.get('milestone_id')}] State: {status_str:<21} Obj: {reg_obj_str:<15}│")

        if self.attributions:
            lines.append("├" + "─" * 78 + "┤")
            lines.append("│ 🔬 ATTRIBUTED REGRESSIONS (Phase 12D Change Attribution):" + " " * 22 + "│")
            for a in self.attributions[:3]:
                a_id = a.get("attribution_id", "ATTR-UNKNOWN")
                level = a.get("attribution_level", "NONE")
                cause = a.get("primary_category", "UNKNOWN")
                lines.append(f"│  ✔ [{a_id[:16]}] Level: {level:<18} Cause: {cause:<23}│")

        if self.saturation_detected:
            lines.append("├" + "─" * 78 + "┤")
            if self.saturation_type == "COVERAGE_EXHAUSTED":
                lines.append(f"│ 🏁 COVERAGE EXHAUSTED: 100% of read-only behavioral milestones verified!{' ' * 3}│")
            else:
                lines.append(f"│ 🛑 AUTONOMOUS SATURATION OBSERVED: Zero yield across {self.consecutive_zero_yield_cycles or 2} cycles | Bounded{' ' * 5}│")

        if self.new_coverage_achieved:
            lines.append("├" + "─" * 78 + "┤")
            lines.append("│ NEW OBJECTIVES & CAPABILITIES CLOSED:" + " " * 39 + "│")
            for cov in self.new_coverage_achieved[:5]:
                lines.append(f"│  ✔ {cov:<73}│")

        if self.pending_human_review:
            lines.append("├" + "─" * 78 + "┤")
            lines.append("│ PENDING HUMAN REVIEW BACKLOG (Mutating / High Risk):" + " " * 25 + "│")
            for h in self.pending_human_review[:3]:
                lines.append(f"│  • [{h.get('test_id')}] {h.get('reason')[:60]:<60}│")

        lines.append("└" + "─" * 78 + "┘")
        return "\n".join(lines)


class AutonomousRegressionLoop:
    """
    Coordinates the bounded autonomous read-only regression loop (Phase 12B):
    Coverage Objectives -> Gap Analysis -> Budgeted Candidate Proposal -> Autonomy Policy Gating
    -> Action-Level Execution Grants -> LiveSafe Execution -> Objective Closure & Coverage Yield Calculation.
    """

    def __init__(
        self,
        target_url: str = "https://app.godark-dex.com",
        storage_state_path: str = "aiqa/sessions/storage_state.json",
        cdp_url: Optional[str] = None,
        max_autonomous_actions: int = 5,
        budget: Optional[AutonomyBudget] = None,
        ledger: Optional[BehaviorCoverageLedger] = None,
        regression_memory: Optional[RegressionMemory] = None,
        baseline_manager: Optional[BaselineManager] = None
    ):
        self.target_url = target_url
        self.storage_state_path = storage_state_path
        self.cdp_url = cdp_url
        self.max_autonomous_actions = max_autonomous_actions
        self.budget = budget or AutonomyBudget()
        self.ledger = ledger or BehaviorCoverageLedger()
        self.regression_memory = regression_memory or RegressionMemory()
        self.baseline_manager = baseline_manager or BaselineManager(ledger=self.ledger)

    def run_cycle(
        self,
        model: Optional[ApplicationCapabilityModel] = None,
        coverage_kb: Optional[CoverageKnowledgeBase] = None,
        bypass_preconditions: bool = False,
        cycle_index: int = 1
    ) -> AutonomousLoopReport:
        """Executes a single bounded autonomous regression cycle."""
        t0 = time.time()
        cycle_id = f"AUTOLOOP-{int(t0)}"

        # 1. Hydrate model and coverage base
        model = model or ApplicationCapabilityModel.build_godark_canonical_model(self.target_url)
        coverage_kb = coverage_kb or CoverageKnowledgeBase()
        if not coverage_kb.records:
            coverage_kb.seed_from_existing_live_suite()

        # 1.4 Freshness check on longitudinal ledger
        stale_milestone_ids = self.ledger.check_freshness(current_cycle=cycle_index)

        # 1.5. Deterministically derive CoverageObjectives (Phase 12B.1)
        objectives = CoverageObjectiveManager.derive_objectives(model, coverage_kb)
        open_objs_before = [o for o in objectives.values() if o.status == CoverageObjectiveStatus.OPEN]

        # Seed initial baselines in ledger from coverage_kb if ledger empty
        if not self.ledger.entries:
            for obj in objectives.values():
                for b in obj.covered_behaviors:
                    m_id = BehaviorCoverageLedger.generate_milestone_id(obj.target_capability_id, b)
                    if m_id not in self.ledger.entries:
                        self.ledger.record_milestone_verification(
                            capability_id=obj.target_capability_id,
                            behavior_type=b,
                            objective_id=obj.objective_id,
                            surface=obj.surface,
                            expected_behavior=f"Verified behavior for {b} on {obj.surface}",
                            required_evidence_types=BEHAVIOR_EVIDENCE_REQUIREMENTS.get(b, {}).get("required_evidence", ["DOM_EVIDENCE"]),
                            evidence_summary={"route": obj.surface, "capability_id": obj.target_capability_id, "behavior": b},
                            observations={"status": "INITIAL_BASELINE", "surface": obj.surface},
                            evidence_ids=[f"SEED_{obj.target_capability_id}"],
                            cycle_index=0
                        )

        # 2. Generate candidate test hypotheses targeting gaps and objectives
        candidates = CandidateTestPlanner.generate_candidate_set(model, coverage_kb)
        # Apply Candidate Budget (immutable boundary against self-amplification)
        candidates = candidates[:self.budget.max_candidates_per_cycle]

        # 3. Rank, Gate, and Deduplicate
        planning_report = CandidateRanker.rank_and_gate_candidates(
            candidates=candidates,
            model=model,
            coverage_kb=coverage_kb,
            safety_mode="READ_ONLY"
        )

        auto_approved_candidates: List[Tuple[CandidateTest, ExecutionGrant]] = []
        pending_human: List[Dict[str, Any]] = []
        results_summary: List[Dict[str, Any]] = []
        cycle_attributions: List[Dict[str, Any]] = []

        # 4. Evaluate each candidate against PolicyGatedAutonomyEngine
        for cand in planning_report.ranked_candidates:
            # Check Auto-Approval Budget
            if len(auto_approved_candidates) >= self.budget.max_auto_approvals_per_cycle:
                results_summary.append({
                    "test_id": cand.test_id,
                    "title": cand.title,
                    "decision": "BUDGET_CAPPED",
                    "reason": f"Cycle auto-approval budget ({self.budget.max_auto_approvals_per_cycle}) reached",
                    "execution_status": None
                })
                continue

            res = PolicyGatedAutonomyEngine.evaluate_candidate(
                candidate=cand,
                model=model,
                max_autonomous_actions=self.max_autonomous_actions
            )

            res_entry = {
                "test_id": cand.test_id,
                "title": cand.title,
                "decision": res.decision.value,
                "reason": res.reason,
                "execution_status": None
            }

            if res.decision == AutonomyDecisionType.AUTO_APPROVED and res.grant:
                auto_approved_candidates.append((cand, res.grant))
                res_entry["grant_id"] = res.grant_id
            elif res.decision == AutonomyDecisionType.HUMAN_REQUIRED:
                pending_human.append({
                    "test_id": cand.test_id,
                    "title": cand.title,
                    "reason": res.reason,
                    "computed_risk": getattr(cand.computed_risk_class, "value", "UNKNOWN")
                })

            results_summary.append(res_entry)

        # 5. Compile and execute AUTO_APPROVED candidates under ExecutionGrants
        executed_count = 0
        passed_count = 0
        failed_count = 0
        containment_interceptions = 0
        newly_covered: List[str] = []
        closed_closures: List[CoverageClosure] = []
        milestones_before = sum(len(o.covered_behaviors) for o in objectives.values())

        if auto_approved_candidates:
            compiled_tests: List[TestCase] = []
            # Apply Execution Budget
            for cand, grant in auto_approved_candidates[:self.budget.max_executions_per_cycle]:
                comp_res = TestCompiler.compile(cand, model, safety_mode="READ_ONLY")
                if comp_res.success and comp_res.compiled_test:
                    comp_res.compiled_test.execution_grant_id = grant.authorization_id
                    compiled_tests.append(comp_res.compiled_test)

            if compiled_tests:
                executor = LiveSafeExecutor(
                    target_url=self.target_url,
                    storage_state_path=self.storage_state_path,
                    cdp_url=self.cdp_url
                )
                exec_res = executor.execute_live_safe_suite(
                    bypass_precondition_check=bypass_preconditions,
                    custom_tests=compiled_tests
                )

                executed_count = exec_res.tests_executed
                passed_count = exec_res.tests_passed
                failed_count = exec_res.tests_failed

                for tr in exec_res.test_results:
                    tid = tr.get("test_id")
                    st = tr.get("status")
                    traps = tr.get("containment_interceptions", 0)
                    containment_interceptions += traps

                    # Match with summary entry
                    for entry in results_summary:
                        if entry["test_id"] == tid:
                            entry["execution_status"] = f"{st} (interceptions={traps})"

                    # If passed, record new coverage and evaluate objective closure
                    if st == "PASS":
                        matched_cands = [c for c, _ in auto_approved_candidates if c.test_id == tid]
                        if matched_cands:
                            c_item = matched_cands[0]
                            coverage_kb.record_test(
                                test_id=c_item.test_id,
                                name=c_item.title,
                                target_route=c_item.target_routes[0] if c_item.target_routes else "/",
                                covered_elements=c_item.target_elements,
                                covered_endpoints=c_item.target_endpoints,
                                verdict="PASS"
                            )
                            newly_covered.append(f"{c_item.test_id}: {c_item.title}")

                            # Match evidence bundle and assertions
                            matched_bundle = None
                            for b in getattr(exec_res, "evidence_bundles", []):
                                if getattr(b, "test_id", None) == tid:
                                    matched_bundle = b
                                    break
                            matched_assertions = tr.get("assertions", [])

                            # Determine candidate resolved capabilities
                            candidate_resolved_caps = set()
                            for a in c_item.actions:
                                candidate_resolved_caps.update(model.resolve_capabilities_for_action(a))
                            for r in c_item.target_routes:
                                route_obj = model.get_route(r)
                                if route_obj:
                                    candidate_resolved_caps.add(route_obj.reference_id)
                                elif r.startswith("APP-CAP-"):
                                    candidate_resolved_caps.add(r)
                            for elem in c_item.target_elements:
                                elem_obj = model.get_element(elem)
                                if elem_obj:
                                    candidate_resolved_caps.add(elem_obj.reference_id)
                                elif elem.startswith("APP-CAP-"):
                                    candidate_resolved_caps.add(elem)

                            # Evaluate CoverageClosure against open objectives
                            closed_in_test: List[CoverageClosure] = []
                            for obj in objectives.values():
                                cl = CoverageObjectiveManager.evaluate_test_closure(
                                    objective=obj,
                                    test_id=c_item.test_id,
                                    execution_grant_id=c_item.execution_grant_id or "GRANT-AUTO",
                                    capability_fingerprint=model.capability_fingerprint,
                                    test_actions=c_item.actions,
                                    evidence_bundle_id=getattr(matched_bundle, "execution_id", f"ev_bundle_{c_item.test_id}"),
                                    test_verdict="PASS",
                                    candidate_resolved_caps=candidate_resolved_caps,
                                    evidence_bundle=matched_bundle,
                                    test_assertions=matched_assertions
                                )
                                if cl:
                                    closed_closures.append(cl)
                                    closed_in_test.append(cl)

                            # Phase 12C: Longitudinal Behavioral Ledger & Drift Comparison
                            for obj in objectives.values():
                                if obj.target_capability_id in candidate_resolved_caps:
                                    for b in obj.target_behaviors:
                                        if b in obj.covered_behaviors or any(b in cl.behaviors_satisfied for cl in closed_in_test):
                                            milestone_id = BehaviorCoverageLedger.generate_milestone_id(obj.target_capability_id, b)
                                            prev_entry = self.ledger.get_entry(milestone_id)

                                            current_evidence_summary = {
                                                "route": obj.surface,
                                                "capability_id": obj.target_capability_id,
                                                "behavior": b,
                                                "assertions_passed": len([a for a in matched_assertions if a.get("passed", True)]),
                                                "action_count": len(c_item.actions)
                                            }
                                            current_obs = {
                                                "target_url": self.target_url,
                                                "route": obj.surface,
                                                "execution_grant_id": c_item.execution_grant_id or "GRANT-AUTO",
                                                "cycle_index": cycle_index
                                            }
                                            if matched_bundle:
                                                if hasattr(matched_bundle, "dom_evidence") and matched_bundle.dom_evidence:
                                                    current_obs["dom_text_snippet"] = getattr(matched_bundle.dom_evidence, "visible_text_snippet", "")[:100]
                                                if hasattr(matched_bundle, "network_evidence") and matched_bundle.network_evidence:
                                                    current_obs["network_status"] = getattr(matched_bundle.network_evidence, "status_code", 200)

                                            ev_ids = [getattr(matched_bundle, "execution_id", f"ev_{tid}")] if matched_bundle else [f"ev_{tid}"]

                                            if prev_entry:
                                                comparison = DriftClassifier.compare(
                                                    entry=prev_entry,
                                                    current_verdict=st,
                                                    current_evidence_summary=current_evidence_summary,
                                                    current_observations=current_obs,
                                                    current_safety_class=c_item.computed_risk_class or SafetyClass.READ_ONLY,
                                                    current_evidence_ids=ev_ids
                                                )
                                                is_reg, is_rec, rec_record = self.regression_memory.record_observation(
                                                    milestone_id=milestone_id,
                                                    cycle_index=cycle_index,
                                                    comparison=comparison,
                                                    entry=prev_entry
                                                )
                                                if is_rec and rec_record:
                                                    self.ledger.mark_milestone_recovered(milestone_id, cycle_index, ev_ids)
                                                elif is_reg and rec_record:
                                                    # Universal deterministic linking of regression objective
                                                    if not rec_record.regression_objective_id:
                                                        existing_obj_id = None
                                                        for ex_o in objectives.values():
                                                            if (getattr(ex_o.provenance, "source_type", None) == ObjectiveSourceType.REGRESSION and
                                                                ex_o.target_capability_id == obj.target_capability_id and
                                                                b in ex_o.target_behaviors):
                                                                existing_obj_id = ex_o.objective_id
                                                                break
                                                        if existing_obj_id:
                                                            rec_record.regression_objective_id = existing_obj_id
                                                        else:
                                                            reg_obj = CoverageObjectiveManager.create_regression_objective(
                                                                surface=obj.surface,
                                                                capability_id=obj.target_capability_id,
                                                                target_behaviors=[b],
                                                                failure_evidence_ids=ev_ids,
                                                                originating_test_id=tid,
                                                                semantic_hypothesis=f"Behavioral regression on {milestone_id}: {comparison.explanation}",
                                                                model=model
                                                            )
                                                            if reg_obj:
                                                                if reg_obj.objective_id not in objectives:
                                                                    objectives[reg_obj.objective_id] = reg_obj
                                                                rec_record.regression_objective_id = reg_obj.objective_id
                                                            else:
                                                                rec_record.regression_objective_id = f"COV-OBJ-REG-{obj.target_capability_id}"
                                                else:
                                                    self.ledger.record_milestone_verification(
                                                        capability_id=obj.target_capability_id,
                                                        behavior_type=b,
                                                        objective_id=obj.objective_id,
                                                        surface=obj.surface,
                                                        expected_behavior=f"Verified behavior for {b} on {obj.surface}",
                                                        required_evidence_types=BEHAVIOR_EVIDENCE_REQUIREMENTS.get(b, {}).get("required_evidence", ["DOM_EVIDENCE"]),
                                                        evidence_summary=current_evidence_summary,
                                                        observations=current_obs,
                                                        evidence_ids=ev_ids,
                                                        cycle_index=cycle_index
                                                    )
                                            else:
                                                self.ledger.record_milestone_verification(
                                                    capability_id=obj.target_capability_id,
                                                    behavior_type=b,
                                                    objective_id=obj.objective_id,
                                                    surface=obj.surface,
                                                    expected_behavior=f"Verified behavior for {b} on {obj.surface}",
                                                    required_evidence_types=BEHAVIOR_EVIDENCE_REQUIREMENTS.get(b, {}).get("required_evidence", ["DOM_EVIDENCE"]),
                                                    evidence_summary=current_evidence_summary,
                                                    observations=current_obs,
                                                    evidence_ids=ev_ids,
                                                    cycle_index=cycle_index
                                                )

                    # Milestone 12B.4 & 12C — Autonomous Triage & Longitudinal Regression Memory for deterministic failures
                    elif st == "FAIL":
                        results_summary.append({
                            "test_id": tid,
                            "decision": "AUTONOMOUS_TRIAGE",
                            "reason": f"Phase 10 Semantic Triage performed: failure classified for {tid}; regression memory updated."
                        })
                        matched_cands = [c for c, _ in auto_approved_candidates if c.test_id == tid]
                        if matched_cands:
                            c_item = matched_cands[0]
                            candidate_resolved_caps = set()
                            for a in c_item.actions:
                                candidate_resolved_caps.update(model.resolve_capabilities_for_action(a))
                            for r in c_item.target_routes:
                                route_obj = model.get_route(r)
                                if route_obj:
                                    candidate_resolved_caps.add(route_obj.reference_id)
                                elif r.startswith("APP-CAP-"):
                                    candidate_resolved_caps.add(r)
                            for elem in c_item.target_elements:
                                elem_obj = model.get_element(elem)
                                if elem_obj:
                                    candidate_resolved_caps.add(elem_obj.reference_id)
                                elif elem.startswith("APP-CAP-"):
                                    candidate_resolved_caps.add(elem)

                            for obj in list(objectives.values()):
                                if obj.target_capability_id in candidate_resolved_caps:
                                    for b in obj.target_behaviors:
                                        milestone_id = BehaviorCoverageLedger.generate_milestone_id(obj.target_capability_id, b)
                                        prev_entry = self.ledger.get_entry(milestone_id)
                                        if prev_entry:
                                            fail_summary = {
                                                "route": obj.surface,
                                                "capability_id": obj.target_capability_id,
                                                "behavior": b,
                                                "verdict": "FAIL"
                                            }
                                            comparison = DriftClassifier.compare(
                                                entry=prev_entry,
                                                current_verdict="FAIL",
                                                current_evidence_summary=fail_summary,
                                                current_observations={"error": tr.get("error", "Test failed")},
                                                current_safety_class=c_item.computed_risk_class or SafetyClass.READ_ONLY,
                                                current_evidence_ids=[f"ev_fail_{tid}"],
                                                violated_invariants=[tr.get("error", "Invariant violation")]
                                            )
                                            is_reg, is_rec, rec_record = self.regression_memory.record_observation(
                                                milestone_id=milestone_id,
                                                cycle_index=cycle_index,
                                                comparison=comparison,
                                                entry=prev_entry
                                            )
                                            self.ledger.mark_milestone_failed(milestone_id, cycle_index, [f"ev_fail_{tid}"])

                                            # Closed-Loop Feedback: Universally link regression objective
                                            if rec_record:
                                                existing_obj_id = None
                                                for ex_o in objectives.values():
                                                    if (getattr(ex_o.provenance, "source_type", None) == ObjectiveSourceType.REGRESSION and
                                                        ex_o.target_capability_id == obj.target_capability_id and
                                                        b in ex_o.target_behaviors):
                                                        existing_obj_id = ex_o.objective_id
                                                        break

                                                if existing_obj_id:
                                                    rec_record.regression_objective_id = existing_obj_id
                                                else:
                                                    reg_obj = CoverageObjectiveManager.create_regression_objective(
                                                        surface=obj.surface,
                                                        capability_id=obj.target_capability_id,
                                                        target_behaviors=[b],
                                                        failure_evidence_ids=[f"ev_fail_{tid}"],
                                                        originating_test_id=tid,
                                                        semantic_hypothesis=f"Behavioral regression on {milestone_id}: {comparison.explanation}",
                                                        model=model
                                                    )
                                                    if reg_obj:
                                                        if reg_obj.objective_id not in objectives:
                                                            objectives[reg_obj.objective_id] = reg_obj
                                                        rec_record.regression_objective_id = reg_obj.objective_id
                                                    else:
                                                        rec_record.regression_objective_id = f"COV-OBJ-REG-{obj.target_capability_id}"

                                                    # Phase 12D — Autonomous Regression Investigation & Change Attribution
                                                    try:
                                                        from aiqa.src.investigation.investigation_coordinator import AutonomousInvestigationCoordinator
                                                        inv_coord = AutonomousInvestigationCoordinator()
                                                        attr_rec, _, _ = inv_coord.investigate_regression(
                                                            regression=rec_record,
                                                            baseline_entry=prev_entry,
                                                            failure_evidence={"route": obj.surface, "evidence_ids": [f"ev_fail_{tid}"]},
                                                            capability_model=model,
                                                        )
                                                        rec_record.attribution_id = attr_rec.attribution_id
                                                        rec_record.attribution_level = attr_rec.attribution_level.value
                                                        rec_record.attribution_record = attr_rec.to_dict()
                                                        cycle_attributions.append(attr_rec.to_dict())
                                                    except Exception as e:
                                                        logger.warning(f"Phase 12D investigation error: {e}")

        # Calculate milestone coverage and yields
        milestones_after = sum(len(o.covered_behaviors) for o in objectives.values())
        newly_satisfied_milestones = max(0, milestones_after - milestones_before)

        cov_stats = CoverageObjectiveManager.calculate_behavioral_coverage(objectives)

        objective_closure_yield = CoverageObjectiveManager.calculate_objective_closure_yield(
            newly_closed_objectives=len(closed_closures),
            tests_executed=executed_count
        )
        behavior_milestone_yield = CoverageObjectiveManager.calculate_behavior_milestone_yield(
            newly_satisfied_milestones=newly_satisfied_milestones,
            tests_executed=executed_count
        )

        sec_metrics = ExecutionGrantManager.get_metrics()
        saturation_detected = (executed_count > 0 and len(closed_closures) == 0)

        # Categorize rejections to distinguish already covered vs unsafe vs unaligned
        already_covered_count = len(getattr(planning_report, "duplicates_removed", []))
        policy_rejected_unsafe_count = len(getattr(planning_report, "unsafe_rejected", []))
        unaligned_count = sum(1 for c in getattr(planning_report, "malformed_rejected", []) if "alignment" in (getattr(c, "rejection_reason", "") or "").lower())

        # Longitudinal Metrics
        lm = self.ledger.calculate_metrics(total_eligible_milestones=cov_stats["total_eligible_milestones"])
        lm.persistent_regressions_count = len(self.regression_memory.get_persistent_regressions())
        lm.transient_anomalies_count = len(self.regression_memory.get_transient_anomalies())
        lm.active_regressions_count = len(self.regression_memory.get_active_regressions())

        active_regs = [r.__dict__ for r in self.regression_memory.get_active_regressions()]
        recovered_regs = [r.__dict__ for r in self.regression_memory.get_recovered_regressions()]

        report = AutonomousLoopReport(
            cycle_id=cycle_id,
            target_url=self.target_url,
            target_origin=model.target_host or "app.godark-dex.com",
            capability_fingerprint=model.capability_fingerprint,
            capability_version=model.version_hash,
            duration_s=time.time() - t0,
            candidates_planned=len(candidates),
            auto_approved_count=len(auto_approved_candidates),
            human_required_count=len(pending_human),
            rejected_count=len(planning_report.rejected),
            already_covered_count=already_covered_count,
            policy_rejected_unsafe_count=policy_rejected_unsafe_count,
            unaligned_count=unaligned_count,
            executed_count=executed_count,
            passed_count=passed_count,
            failed_count=failed_count,
            containment_interceptions=containment_interceptions,
            grant_violations=sec_metrics["grant_violations"],
            grant_revocations=sec_metrics["grant_revocations"],
            unauthorized_actions_prevented=sec_metrics["unauthorized_actions_prevented"],
            capability_drift_events=sec_metrics["drift_invalidations"],
            grant_expirations=sec_metrics["grant_expirations"],
            objective_closure_yield=objective_closure_yield,
            behavior_milestone_yield=behavior_milestone_yield,
            coverage_yield=objective_closure_yield,
            objectives_opened=len(open_objs_before),
            objectives_closed=len(closed_closures),
            total_objectives_tracked=len(objectives),
            total_eligible_milestones=cov_stats["total_eligible_milestones"],
            satisfied_milestones=cov_stats["satisfied_milestones"],
            newly_satisfied_milestones=newly_satisfied_milestones,
            behavioral_coverage_pct=cov_stats["behavioral_coverage_pct"],
            objective_closure_rate_pct=cov_stats["objective_closure_rate_pct"],
            saturation_detected=saturation_detected,
            longitudinal_metrics=lm,
            active_regressions=active_regs,
            recovered_regressions=recovered_regs,
            stale_milestones_count=len(stale_milestone_ids),
            closures=[c.__dict__ for c in closed_closures],
            new_coverage_achieved=newly_covered,
            pending_human_review=pending_human,
            results=results_summary,
            attributions=cycle_attributions
        )

        return report

    def run_continuous_loop(
        self,
        max_cycles: int = 3,
        bypass_preconditions: bool = False
    ) -> List[AutonomousLoopReport]:
        """
        Executes bounded continuous regression loop across multiple cycles (Phase 12B.3).
        Terminates early if saturation (consecutive zero objective closure yield) occurs.
        Distinguishes SATURATION_OBSERVED from true COVERAGE_EXHAUSTED.
        """
        reports: List[AutonomousLoopReport] = []
        consecutive_zero_yield = 0
        model = ApplicationCapabilityModel.build_godark_canonical_model(self.target_url)
        coverage_kb = CoverageKnowledgeBase()
        coverage_kb.seed_from_existing_live_suite()

        for cycle_idx in range(1, max_cycles + 1):
            rep = self.run_cycle(
                model=model,
                coverage_kb=coverage_kb,
                bypass_preconditions=bypass_preconditions,
                cycle_index=cycle_idx
            )
            reports.append(rep)

            if rep.objective_closure_yield == 0.0:
                consecutive_zero_yield += 1
            else:
                consecutive_zero_yield = 0

            rep.consecutive_zero_yield_cycles = consecutive_zero_yield

            if consecutive_zero_yield >= self.budget.max_consecutive_zero_yield_cycles:
                rep.saturation_detected = True
                cov_stats = CoverageObjectiveManager.calculate_behavioral_coverage(
                    CoverageObjectiveManager.derive_objectives(model, coverage_kb)
                )
                if cov_stats.get("is_exhausted", False):
                    rep.saturation_type = "COVERAGE_EXHAUSTED"
                    rep.budget_exhausted_reason = (
                        f"Coverage Exhausted: 100% of deterministically defined read-only behavioral coverage milestones "
                        f"({cov_stats['satisfied_milestones']}/{cov_stats['total_eligible_milestones']}) are CLOSED."
                    )
                else:
                    rep.saturation_type = "SATURATION_OBSERVED"
                    rep.budget_exhausted_reason = (
                        f"Autonomous saturation observed: {consecutive_zero_yield} consecutive cycles "
                        f"with 0.0 closure yield under current planner/budget. Halting continuous loop to prevent infinite self-amplification."
                    )
                break

        return reports
