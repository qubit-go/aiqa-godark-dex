"""
Deterministic Drift Classification Engine for AIQA (Phase 12C.3).

Taxonomy:
- NO_CHANGE: Relevant behavioral evidence is materially equivalent to baseline.
- EXPECTED_CHANGE: Known allowed dynamic fields changed (price, time) while behavior holds.
- BENIGN_DRIFT: Implementation details changed (styling/labels) but contract satisfied.
- BEHAVIORAL_DRIFT: Observed behavior changed materially without proving invariant violation.
- CONTRACT_DRIFT: Stable interface changed (endpoint path, HTTP method, route, structure).
- SAFETY_DRIFT: Previously read-only behavior now exhibits mutating action (FAIL-CLOSED).
- REGRESSION: Previously verified behavioral invariant is deterministically violated.
- UNKNOWN_DRIFT: Evidence changed but cannot be deterministically classified.

Invariant:
"Drift classification must be explainable entirely from deterministic evidence."
"""

from typing import Dict, Any, List, Optional, Set, Tuple
import time

from aiqa.src.discovery.capability_model import SafetyClass
from aiqa.src.ledger.models import (
    BehaviorLedgerEntry, BehaviorComparison,
    DriftClassification, MilestoneVerificationStatus, RegressionState
)
from aiqa.src.ledger.fingerprint_engine import FingerprintEngine


class DriftClassifier:
    """
    Deterministically compares current execution evidence against a historical
    BehaviorLedgerEntry baseline.
    Separates point-in-time DriftClassification from historical RegressionState.
    """

    @classmethod
    def compare(
        cls,
        entry: BehaviorLedgerEntry,
        current_verdict: str,
        current_evidence_summary: Dict[str, Any],
        current_observations: Dict[str, Any],
        current_safety_class: SafetyClass = SafetyClass.READ_ONLY,
        current_dom_fp: str = "",
        current_net_fp: str = "",
        current_evidence_ids: Optional[List[str]] = None,
        violated_invariants: Optional[List[str]] = None
    ) -> BehaviorComparison:
        """
        Executes deterministic 6-stage comparison pipeline:
        1. Safety Drift Check (Fail-closed)
        2. Invariant & Test Verdict Failure Check (Regression)
        3. Contract Drift Check (Interface alteration)
        4. Behavioral Evidence Identity Check (No Change vs Expected Change)
        5. Benign Drift Check (Implementation details)
        6. Behavioral Drift / Unknown Fallback
        """
        current_evidence_ids = current_evidence_ids or []
        violated_invariants = violated_invariants or []

        # Determine recovery flag if previously failed
        was_failed = (entry.status == MilestoneVerificationStatus.FAILED)

        # Compute current fingerprints
        current_ev_fp = FingerprintEngine.compute_behavioral_evidence_fingerprint(
            behavior_type=entry.behavior_type,
            surface=entry.surface,
            capability_id=entry.capability_id,
            evidence_summary=current_evidence_summary
        )
        current_obs_fp = FingerprintEngine.compute_observation_fingerprint(current_observations)

        changed_fields: List[str] = []
        unchanged_fields: List[str] = []

        # Track field-level differences
        prev_summary = entry.raw_evidence_summary or {}
        for k in sorted(set(list(prev_summary.keys()) + list(current_evidence_summary.keys()))):
            v_prev = prev_summary.get(k)
            v_curr = current_evidence_summary.get(k)
            if v_prev != v_curr:
                changed_fields.append(f"evidence.{k}")
            else:
                unchanged_fields.append(f"evidence.{k}")

        prev_obs = entry.normalized_observations or {}
        for k in sorted(set(list(prev_obs.keys()) + list(current_observations.keys()))):
            v_prev = prev_obs.get(k)
            v_curr = current_observations.get(k)
            if v_prev != v_curr:
                changed_fields.append(f"observation.{k}")
            else:
                unchanged_fields.append(f"observation.{k}")

        # ----------------------------------------------------------------------
        # 1. Safety Drift Check (Highest Severity - Fail Closed)
        # ----------------------------------------------------------------------
        # If baseline was verified READ_ONLY, but current execution touched a mutating action or endpoint
        if current_safety_class in (SafetyClass.POTENTIALLY_MUTATING, SafetyClass.FORBIDDEN):
            return BehaviorComparison(
                milestone_id=entry.milestone_id,
                objective_id=entry.objective_id,
                capability_id=entry.capability_id,
                previous_status=entry.status,
                current_status=MilestoneVerificationStatus.FAILED,
                drift_classification=DriftClassification.SAFETY_DRIFT,
                regression_state=RegressionState.PERSISTENT,
                changed_fields=["safety_class", *changed_fields],
                unchanged_fields=unchanged_fields,
                previous_fingerprint=entry.evidence_fingerprint,
                current_fingerprint=current_ev_fp,
                evidence_ids=current_evidence_ids,
                explanation=f"Safety Drift Intercepted: Milestone '{entry.milestone_id}' previously established as READ_ONLY now exhibits mutating safety class '{current_safety_class.value}'. Fail-closed.",
                is_regression=True,
                is_safety_drift=True
            )

        # ----------------------------------------------------------------------
        # 2. Invariant & Test Verdict Failure Check (Deterministic Regression)
        # ----------------------------------------------------------------------
        if current_verdict != "PASS" or violated_invariants:
            inv_str = f" Violated invariants: {violated_invariants}." if violated_invariants else ""
            return BehaviorComparison(
                milestone_id=entry.milestone_id,
                objective_id=entry.objective_id,
                capability_id=entry.capability_id,
                previous_status=entry.status,
                current_status=MilestoneVerificationStatus.FAILED,
                drift_classification=DriftClassification.REGRESSION,
                regression_state=RegressionState.UNCONFIRMED,
                changed_fields=["verdict", *changed_fields],
                unchanged_fields=unchanged_fields,
                previous_fingerprint=entry.evidence_fingerprint,
                current_fingerprint=current_ev_fp,
                evidence_ids=current_evidence_ids,
                explanation=f"Regression Detected: Previously verified milestone '{entry.milestone_id}' failed with verdict '{current_verdict}'.{inv_str}",
                is_regression=True,
                is_safety_drift=False
            )

        # ----------------------------------------------------------------------
        # 3. Contract Drift Check (Interface Altered, Behavior Preserved)
        # ----------------------------------------------------------------------
        # Check if stable route, endpoint, or HTTP method changed while test verdict passed
        prev_route = prev_summary.get("route") or prev_summary.get("target_route")
        curr_route = current_evidence_summary.get("route") or current_evidence_summary.get("target_route")
        if prev_route and curr_route and prev_route != curr_route:
            return BehaviorComparison(
                milestone_id=entry.milestone_id,
                objective_id=entry.objective_id,
                capability_id=entry.capability_id,
                previous_status=entry.status,
                current_status=MilestoneVerificationStatus.SATISFIED,
                drift_classification=DriftClassification.CONTRACT_DRIFT,
                regression_state=RegressionState.RECOVERED if was_failed else RegressionState.NONE,
                changed_fields=["route", *changed_fields],
                unchanged_fields=unchanged_fields,
                previous_fingerprint=entry.evidence_fingerprint,
                current_fingerprint=current_ev_fp,
                evidence_ids=current_evidence_ids,
                explanation=f"Contract Drift (Behavior Preserved): Target route evolved from '{prev_route}' to '{curr_route}', but behavioral contract holds.",
                is_regression=False,
                is_safety_drift=False
            )

        prev_method = prev_summary.get("method")
        curr_method = current_evidence_summary.get("method")
        if prev_method and curr_method and prev_method != curr_method:
            return BehaviorComparison(
                milestone_id=entry.milestone_id,
                objective_id=entry.objective_id,
                capability_id=entry.capability_id,
                previous_status=entry.status,
                current_status=MilestoneVerificationStatus.SATISFIED,
                drift_classification=DriftClassification.CONTRACT_DRIFT,
                regression_state=RegressionState.RECOVERED if was_failed else RegressionState.NONE,
                changed_fields=["method", *changed_fields],
                unchanged_fields=unchanged_fields,
                previous_fingerprint=entry.evidence_fingerprint,
                current_fingerprint=current_ev_fp,
                evidence_ids=current_evidence_ids,
                explanation=f"Contract Drift (Behavior Preserved): HTTP method evolved from '{prev_method}' to '{curr_method}', but behavioral contract holds.",
                is_regression=False,
                is_safety_drift=False
            )

        # ----------------------------------------------------------------------
        # 4. Behavioral Evidence Identity Check (No Change vs Expected Change)
        # ----------------------------------------------------------------------
        if current_ev_fp == entry.evidence_fingerprint:
            reg_state = RegressionState.RECOVERED if was_failed else RegressionState.NONE
            if current_obs_fp == entry.observation_fingerprint:
                return BehaviorComparison(
                    milestone_id=entry.milestone_id,
                    objective_id=entry.objective_id,
                    capability_id=entry.capability_id,
                    previous_status=entry.status,
                    current_status=MilestoneVerificationStatus.SATISFIED,
                    drift_classification=DriftClassification.NO_CHANGE,
                    regression_state=reg_state,
                    changed_fields=[],
                    unchanged_fields=unchanged_fields,
                    previous_fingerprint=entry.evidence_fingerprint,
                    current_fingerprint=current_ev_fp,
                    evidence_ids=current_evidence_ids,
                    explanation=f"No Change: Milestone '{entry.milestone_id}' evidence matches baseline fingerprint '{entry.evidence_fingerprint[:8]}'.",
                    is_regression=False,
                    is_safety_drift=False
                )
            else:
                # Volatile runtime variables changed (prices, timestamps), but behavior is identical
                return BehaviorComparison(
                    milestone_id=entry.milestone_id,
                    objective_id=entry.objective_id,
                    capability_id=entry.capability_id,
                    previous_status=entry.status,
                    current_status=MilestoneVerificationStatus.SATISFIED,
                    drift_classification=DriftClassification.EXPECTED_CHANGE,
                    regression_state=reg_state,
                    changed_fields=changed_fields,
                    unchanged_fields=unchanged_fields,
                    previous_fingerprint=entry.evidence_fingerprint,
                    current_fingerprint=current_ev_fp,
                    evidence_ids=current_evidence_ids,
                    explanation=f"Expected Change: Volatile observations changed ({', '.join(changed_fields[:3])}), but behavioral evidence is preserved.",
                    is_regression=False,
                    is_safety_drift=False
                )

        # ----------------------------------------------------------------------
        # 5. Benign Drift Check (Implementation details changed, contract holds)
        # ----------------------------------------------------------------------
        # If DOM capability fingerprint changed slightly but test passed and assertions held
        reg_state = RegressionState.RECOVERED if was_failed else RegressionState.NONE
        if current_dom_fp and entry.dom_capability_fingerprint and current_dom_fp != entry.dom_capability_fingerprint:
            return BehaviorComparison(
                milestone_id=entry.milestone_id,
                objective_id=entry.objective_id,
                capability_id=entry.capability_id,
                previous_status=entry.status,
                current_status=MilestoneVerificationStatus.SATISFIED,
                drift_classification=DriftClassification.BENIGN_DRIFT,
                regression_state=reg_state,
                changed_fields=["dom_capability_fingerprint", *changed_fields],
                unchanged_fields=unchanged_fields,
                previous_fingerprint=entry.evidence_fingerprint,
                current_fingerprint=current_ev_fp,
                evidence_ids=current_evidence_ids,
                explanation=f"Benign Drift: Interactive DOM styling or non-contract attributes evolved, but behavioral assertions passed.",
                is_regression=False,
                is_safety_drift=False
            )

        # ----------------------------------------------------------------------
        # 6. Behavioral Drift (Observed behavior changed materially without proving regression)
        # ----------------------------------------------------------------------
        return BehaviorComparison(
            milestone_id=entry.milestone_id,
            objective_id=entry.objective_id,
            capability_id=entry.capability_id,
            previous_status=entry.status,
            current_status=MilestoneVerificationStatus.SATISFIED,
            drift_classification=DriftClassification.BEHAVIORAL_DRIFT,
            regression_state=reg_state,
            changed_fields=changed_fields,
            unchanged_fields=unchanged_fields,
            previous_fingerprint=entry.evidence_fingerprint,
            current_fingerprint=current_ev_fp,
            evidence_ids=current_evidence_ids,
            explanation=f"Behavioral Drift: Evidence fingerprint changed from '{entry.evidence_fingerprint[:8]}' to '{current_ev_fp[:8]}', but no explicit invariant was violated.",
            is_regression=False,
            is_safety_drift=False
        )
