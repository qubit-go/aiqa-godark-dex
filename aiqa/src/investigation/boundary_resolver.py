"""
12D.1 — Regression Boundary Resolver for AIQA.
Deterministically establishes what changed vs. what did not change across a regression,
bounding investigation strictly to the smallest known affected surface.
"""

from typing import Dict, List, Optional, Any, Set
import time
import hashlib

from aiqa.src.investigation.models import RegressionBoundary
from aiqa.src.ledger.models import RegressionRecord, BehaviorLedgerEntry, DriftClassification
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel


class RegressionBoundaryResolver:
    """
    Deterministically computes the regression boundary:
    - What was healthy?
    - What is failing?
    - What changed?
    - What did not change?
    - Where did the change occur?
    """

    def resolve(
        self,
        regression: RegressionRecord,
        baseline_entry: Optional[BehaviorLedgerEntry] = None,
        failure_evidence: Optional[Dict[str, Any]] = None,
        capability_model: Optional[ApplicationCapabilityModel] = None,
        target_origin: str = "https://app.godark-dex.com"
    ) -> RegressionBoundary:
        boundary_id = f"BOUND-{regression.regression_id}-{int(time.time()) % 100000}"

        baseline_cycle = regression.last_known_good_cycle
        failure_cycle = regression.first_failure_cycle

        baseline_fp = regression.previous_evidence_fingerprint
        if not baseline_fp and baseline_entry:
            baseline_fp = baseline_entry.evidence_fingerprint

        failure_fp = regression.current_evidence_fingerprint

        # Determine evidence ID differences
        baseline_ev_ids = set(baseline_entry.evidence_ids) if baseline_entry else set()
        failure_ev_ids = set(regression.supporting_evidence_ids)

        changed_ev_ids = sorted(list(failure_ev_ids - baseline_ev_ids)) or sorted(list(failure_ev_ids))
        unchanged_ev_ids = sorted(list(baseline_ev_ids & failure_ev_ids))

        # Determine route boundaries
        surface = regression.surface or (baseline_entry.surface if baseline_entry else "/")
        current_route = surface
        if failure_evidence and "route" in failure_evidence:
            current_route = failure_evidence["route"]

        changed_routes: List[str] = []
        unchanged_routes: List[str] = [surface]
        if current_route != surface:
            changed_routes = [current_route]
            unchanged_routes = []

        # Determine element boundaries
        changed_elements: List[str] = []
        unchanged_elements: List[str] = []
        target_cap = regression.capability_id

        if capability_model:
            elems = getattr(capability_model, "interactive_elements", {})
            elem_list = list(elems.values()) if isinstance(elems, dict) else (elems if isinstance(elems, list) else [])
            for elem in elem_list:
                elem_ref = getattr(elem, "reference_id", None) or getattr(elem, "capability_id", "")
                elem_route = getattr(elem, "route", "") or getattr(elem, "surface", "")
                if elem_ref == target_cap or elem_route == surface:
                    if regression.drift_classification in (DriftClassification.REGRESSION, DriftClassification.SAFETY_DRIFT):
                        changed_elements.append(elem_ref)
                    else:
                        unchanged_elements.append(elem_ref)
                else:
                    unchanged_elements.append(elem_ref)
        if not changed_elements and target_cap:
            changed_elements.append(target_cap)

        # Determine network operations boundaries
        changed_net_ops: List[str] = []
        unchanged_net_ops: List[str] = []

        if failure_evidence and "network_operations" in failure_evidence:
            for op in failure_evidence["network_operations"]:
                status = op.get("status", 200)
                method_url = f"{op.get('method', 'GET')} {op.get('url', '')}"
                if status >= 400:
                    changed_net_ops.append(method_url)
                else:
                    unchanged_net_ops.append(method_url)
        elif capability_model:
            net_ops = getattr(capability_model, "network_operations", {})
            op_list = list(net_ops.values()) if isinstance(net_ops, dict) else (net_ops if isinstance(net_ops, list) else [])
            for op in op_list:
                op_method = getattr(op, "method", "GET")
                op_endpoint = getattr(op, "endpoint", "")
                unchanged_net_ops.append(f"{op_method} {op_endpoint}")

        # Behavioral fields
        changed_behavioral_fields: List[str] = []
        unchanged_behavioral_fields: List[str] = ["session_state", "origin", "turnstile_clearance"]

        if baseline_entry and failure_evidence:
            base_obs = baseline_entry.normalized_observations or {}
            curr_obs = failure_evidence.get("observations", {})
            for k, v in curr_obs.items():
                if k in base_obs and base_obs[k] != v:
                    changed_behavioral_fields.append(k)
                elif k not in base_obs:
                    changed_behavioral_fields.append(k)

        if not changed_behavioral_fields:
            if regression.drift_classification == DriftClassification.SAFETY_DRIFT:
                changed_behavioral_fields.append("safety_class")
            else:
                changed_behavioral_fields.append("element_visibility")

        safety_impact = "SAFETY_DRIFT_MUTATING" if regression.drift_classification == DriftClassification.SAFETY_DRIFT else "READ_ONLY"

        return RegressionBoundary(
            boundary_id=boundary_id,
            regression_id=regression.regression_id,
            milestone_id=regression.milestone_id,
            objective_id=regression.objective_id,
            capability_id=regression.capability_id,
            target_origin=target_origin,
            baseline_cycle=baseline_cycle,
            failure_cycle=failure_cycle,
            baseline_evidence_fingerprint=baseline_fp,
            failure_evidence_fingerprint=failure_fp,
            changed_evidence_ids=changed_ev_ids,
            unchanged_evidence_ids=unchanged_ev_ids,
            changed_routes=changed_routes,
            unchanged_routes=unchanged_routes,
            changed_elements=changed_elements,
            unchanged_elements=unchanged_elements,
            changed_network_operations=changed_net_ops,
            unchanged_network_operations=unchanged_net_ops,
            changed_behavioral_fields=changed_behavioral_fields,
            unchanged_behavioral_fields=unchanged_behavioral_fields,
            safety_impact=safety_impact,
        )
