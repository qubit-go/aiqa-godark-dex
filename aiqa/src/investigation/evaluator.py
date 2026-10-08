"""
12D.10 / 12D.11 / 12D.20 — Deterministic Hypothesis Evaluator & Aggressive Elimination.
Evaluates investigation evidence against competing hypotheses, eliminating invalid
hypotheses and marking supported, refuted, or inconclusive outcomes without LLM bias.
"""

from typing import Dict, List, Optional, Any, Set, Tuple

from aiqa.src.investigation.models import (
    RootCauseHypothesis,
    HypothesisStatus,
    ChangeSourceCategory,
    RegressionBoundary,
)


class HypothesisEvaluator:
    """
    Deterministically proves, refutes, or marks inconclusive each candidate hypothesis.
    Enforces aggressive hypothesis elimination (12D.11) and inconclusive thresholds (12D.10).
    """

    def evaluate_hypotheses(
        self,
        hypotheses: List[RootCauseHypothesis],
        investigation_evidence: Dict[str, Any],
        boundary: RegressionBoundary,
    ) -> List[RootCauseHypothesis]:
        """
        Evaluates each hypothesis against deterministic evidence gathered during investigation.
        """
        for h in hypotheses:
            if h.status in (HypothesisStatus.DISMISSED, HypothesisStatus.REFUTED):
                continue

            category = h.category

            # 1. Authentication State Evaluation
            if category == ChangeSourceCategory.AUTHENTICATION_STATE:
                if "auth" not in investigation_evidence or not investigation_evidence["auth"]:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: No authentication telemetry collected in investigation."
                    continue

                auth_data = investigation_evidence["auth"]
                session_valid = auth_data.get("session_valid", True)
                redirect_to_login = auth_data.get("redirect_to_login", False)

                if session_valid and not redirect_to_login:
                    h.status = HypothesisStatus.REFUTED
                    h.evaluation_reason = (
                        "Refuted: Deterministic evidence confirmed session storage and authentication cookies are valid."
                    )
                elif redirect_to_login:
                    h.status = HypothesisStatus.SUPPORTED
                    h.evaluation_reason = (
                        "Supported: Deterministic evidence confirmed unexpected redirect to login occurred."
                    )
                else:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: Authentication telemetry was indeterminate."

            # 2. API Contract Evaluation
            elif category == ChangeSourceCategory.API_CONTRACT:
                if "network" not in investigation_evidence or not investigation_evidence["network"]:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: No network telemetry collected in investigation."
                    continue

                net_data = investigation_evidence["network"]
                http_status = net_data.get("status_code", 200)
                schema_matches = net_data.get("schema_matches_baseline", True)
                missing_fields = net_data.get("missing_fields", [])

                if http_status >= 400:
                    h.status = HypothesisStatus.SUPPORTED
                    h.evaluation_reason = (
                        f"Supported: Deterministic API inspection returned HTTP {http_status} error."
                    )
                elif not schema_matches or missing_fields:
                    h.status = HypothesisStatus.SUPPORTED
                    h.evaluation_reason = (
                        f"Supported: API contract divergence detected. Missing required schema fields: {missing_fields}."
                    )
                elif http_status == 200 and schema_matches and not missing_fields:
                    h.status = HypothesisStatus.REFUTED
                    h.evaluation_reason = (
                        "Refuted: API endpoint returned HTTP 200 OK and payload schema matched baseline contract."
                    )
                else:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: Network investigation produced insufficient schema telemetry."

            # 3. Frontend Bundle / Rendering Logic Evaluation
            elif category == ChangeSourceCategory.FRONTEND_BUNDLE:
                if "dom" not in investigation_evidence or not investigation_evidence["dom"]:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: No DOM rendering telemetry collected in investigation."
                    continue

                dom_data = investigation_evidence["dom"]
                net_data = investigation_evidence.get("network", {})

                element_found = dom_data.get("element_found", False)
                react_error_boundary = dom_data.get("react_error_boundary", False)
                api_succeeded = net_data.get("status_code", 200) < 400 if net_data else True

                if react_error_boundary or (api_succeeded and not element_found):
                    h.status = HypothesisStatus.SUPPORTED
                    h.evaluation_reason = (
                        "Supported: Target UI element failed to mount or hit error boundary despite valid API response."
                    )
                elif element_found and not react_error_boundary:
                    h.status = HypothesisStatus.REFUTED
                    h.evaluation_reason = (
                        "Refuted: Target DOM element mounted and rendered successfully."
                    )
                else:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: DOM rendering telemetry was incomplete."

            # 4. Deployment Evaluation
            elif category == ChangeSourceCategory.DEPLOYMENT:
                if "deployment" not in investigation_evidence or not investigation_evidence["deployment"]:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = "Inconclusive: No deployment telemetry collected in investigation."
                    continue

                dep_data = investigation_evidence["deployment"]
                dep_cycle = dep_data.get("cycle", 0)
                touches_affected_code = dep_data.get("touches_affected_code", False)

                if dep_cycle > boundary.failure_cycle:
                    h.status = HypothesisStatus.REFUTED
                    h.evaluation_reason = (
                        f"Refuted: Deployment occurred at cycle {dep_cycle}, which is after failure cycle {boundary.failure_cycle}."
                    )
                elif touches_affected_code:
                    h.status = HypothesisStatus.SUPPORTED
                    h.evaluation_reason = (
                        "Supported: Deployment modified source files directly mapped to the failing capability surface."
                    )
                else:
                    h.status = HypothesisStatus.INCONCLUSIVE
                    h.evaluation_reason = (
                        "Inconclusive: Deployment occurred in temporal window but direct code touch could not be verified."
                    )

            else:
                h.status = HypothesisStatus.INCONCLUSIVE
                h.evaluation_reason = f"Inconclusive: No specific evidence evaluator registered for {category.value}."

        return hypotheses
