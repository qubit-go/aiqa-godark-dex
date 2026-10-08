"""
12D.7 / 12D.8 / 12D.9 — Investigation Planning, Ranking & Minimum Sufficient Investigation.
Implements bounded objective planning, deterministic ranking formula, and budget enforcement.
"""

from typing import Dict, List, Optional, Any, Set, Tuple
import time

from aiqa.src.investigation.models import (
    RootCauseHypothesis,
    InvestigationObjective,
    InvestigationBudget,
    RegressionBoundary,
    HypothesisStatus,
    ChangeSourceCategory,
)


class InvestigationPlanner:
    """
    Plans the minimum sufficient investigations to distinguish competing hypotheses.
    Enforces deterministic ranking formula and immutable budget bounds.
    """

    def rank_investigation(
        self,
        objective: InvestigationObjective,
        competing_hypotheses: List[RootCauseHypothesis],
        discrimination_power: float = 1.0,
        evidence_relevance: float = 1.0,
        safety_multiplier: float = 1.0,
        historical_gain: float = 1.0,
        cost_actions: int = 1,
    ) -> float:
        """
        Deterministic Investigation Ranking Formula:
        Value = (discrimination_power * evidence_relevance * safety * historical_gain) / cost
        """
        cost = max(1, cost_actions)
        score = (discrimination_power * evidence_relevance * safety_multiplier * historical_gain) / cost
        return round(score, 4)

    def plan_minimum_investigations(
        self,
        boundary: RegressionBoundary,
        hypotheses: List[RootCauseHypothesis],
        budget: InvestigationBudget,
    ) -> List[InvestigationObjective]:
        """
        Applies the Minimum Sufficient Investigation Principle:
        1. Filters out hypotheses that are already DISMISSED or refuted by existing boundary evidence.
        2. Generates targeted, bounded investigation objectives.
        3. Ranks objectives by discrimination power.
        4. Selects only up to budget.max_investigations.
        """
        active_hypotheses = [
            h for h in hypotheses
            if h.status in (HypothesisStatus.VALIDATED, HypothesisStatus.PROPOSED)
        ]

        # Check existing evidence to see if any hypothesis can be pre-eliminated without new execution
        # (e.g., if unchanged_evidence contains valid session/cookies, authentication is disproven)
        session_intact = any("session" in f or "turnstile" in f for f in boundary.unchanged_behavioral_fields)
        if session_intact:
            for h in active_hypotheses:
                if h.category == ChangeSourceCategory.AUTHENTICATION_STATE:
                    # Pre-eliminated by existing evidence; do not waste an investigation!
                    h.status = HypothesisStatus.REFUTED
                    h.evaluation_reason = (
                        "Pre-eliminated by existing boundary evidence: session state and turnstile clearance were unchanged."
                    )

        remaining_hypotheses = [h for h in active_hypotheses if h.status != HypothesisStatus.REFUTED]

        candidate_objectives: List[InvestigationObjective] = []
        is_safety_drift = boundary.safety_impact == "SAFETY_DRIFT_MUTATING"

        for h in remaining_hypotheses:
            if not budget.can_add_hypothesis():
                break
            budget.record_hypothesis()

            if h.category == ChangeSourceCategory.API_CONTRACT:
                obj = InvestigationObjective(
                    investigation_id=f"INV-{h.hypothesis_id}-NET",
                    hypothesis_id=h.hypothesis_id,
                    regression_id=boundary.regression_id,
                    target_capability_id=boundary.capability_id,
                    target_surface=boundary.target_origin,
                    investigation_question="Does the API response schema and status code match the baseline contract?",
                    allowed_actions=["inspect_network_response", "read_api_schema"],
                    expected_evidence_types=["NETWORK_EVIDENCE"],
                    termination_condition="Network response status and payload schema captured.",
                    is_forensic_only=is_safety_drift,
                    priority_score=self.rank_investigation(
                        None, remaining_hypotheses,
                        discrimination_power=2.5, # High: cleanly separates API vs DOM issues
                        evidence_relevance=2.0,
                        safety_multiplier=1.0 if not is_safety_drift else 0.5,
                        cost_actions=1
                    )
                )
                candidate_objectives.append(obj)

            elif h.category == ChangeSourceCategory.FRONTEND_BUNDLE:
                obj = InvestigationObjective(
                    investigation_id=f"INV-{h.hypothesis_id}-DOM",
                    hypothesis_id=h.hypothesis_id,
                    regression_id=boundary.regression_id,
                    target_capability_id=boundary.capability_id,
                    target_surface=boundary.target_origin,
                    investigation_question="Does the DOM container mount successfully when navigated directly?",
                    allowed_actions=["read_dom_state", "inspect_element_visibility"],
                    expected_evidence_types=["DOM_EVIDENCE"],
                    termination_condition="Target container presence or error boundary DOM verified.",
                    is_forensic_only=is_safety_drift,
                    priority_score=self.rank_investigation(
                        None, remaining_hypotheses,
                        discrimination_power=2.0,
                        evidence_relevance=1.8,
                        safety_multiplier=1.0 if not is_safety_drift else 0.5,
                        cost_actions=1
                    )
                )
                candidate_objectives.append(obj)

            elif h.category == ChangeSourceCategory.DEPLOYMENT:
                obj = InvestigationObjective(
                    investigation_id=f"INV-{h.hypothesis_id}-DEP",
                    hypothesis_id=h.hypothesis_id,
                    regression_id=boundary.regression_id,
                    target_capability_id=boundary.capability_id,
                    target_surface=boundary.target_origin,
                    investigation_question="Did deployment artifacts alter files related to the target capability?",
                    allowed_actions=["inspect_build_manifest", "query_deployment_diff"],
                    expected_evidence_types=["DEPLOYMENT_METADATA"],
                    termination_condition="Deployment file diff inspected against capability surface.",
                    is_forensic_only=True,
                    priority_score=self.rank_investigation(
                        None, remaining_hypotheses,
                        discrimination_power=1.5,
                        evidence_relevance=1.2,
                        safety_multiplier=1.0,
                        cost_actions=1
                    )
                )
                candidate_objectives.append(obj)

        # Sort by priority score descending
        candidate_objectives.sort(key=lambda o: o.priority_score, reverse=True)

        # Apply Minimum Sufficient Investigation: select only up to available budget
        selected: List[InvestigationObjective] = []
        for obj in candidate_objectives:
            if budget.can_run_investigation():
                budget.record_investigation(actions_count=len(obj.allowed_actions))
                selected.append(obj)
            else:
                break

        return selected
