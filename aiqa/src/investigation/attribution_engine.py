"""
12D.10 / 12D.12 / 12D.14 / 12D.20 / Section 32 — Attribution Engine & Reconstructible Provenance.
Synthesizes evaluated hypotheses into a durable AttributionRecord, strictly separating
correlation from causation, and generating human-explainable evidence trails.
"""

from typing import Dict, List, Optional, Any, Tuple
import time

from aiqa.src.investigation.models import (
    AttributionRecord,
    AttributionLevel,
    ChangeSourceCategory,
    RootCauseHypothesis,
    HypothesisStatus,
    HypothesisSource,
    RegressionBoundary,
    ChangeEvidenceItem,
    InvestigationObjective,
    GitAvailability,
)


class AttributionEngine:
    """
    Deterministically determines the final attribution level and generates
    reconstructible provenance for human audits.
    Enforces invariant: Correlation != Causation; Same Deployment != Root Cause.
    """

    def synthesize_attribution(
        self,
        boundary: RegressionBoundary,
        evaluated_hypotheses: List[RootCauseHypothesis],
        change_items: List[ChangeEvidenceItem],
        investigations: List[InvestigationObjective],
        has_controlled_differential: bool = False,
        git_availability: GitAvailability = GitAvailability.NOT_AVAILABLE,
        git_metadata: Optional[Dict[str, Any]] = None,
    ) -> AttributionRecord:
        attribution_id = f"ATTR-{boundary.regression_id}-{int(time.time()) % 100000}"

        supported = [h for h in evaluated_hypotheses if h.status == HypothesisStatus.SUPPORTED]
        refuted = [h for h in evaluated_hypotheses if h.status == HypothesisStatus.REFUTED]
        inconclusive = [h for h in evaluated_hypotheses if h.status == HypothesisStatus.INCONCLUSIVE]

        eliminated_ids = [h.hypothesis_id for h in refuted]
        inconclusive_ids = [h.hypothesis_id for h in inconclusive]

        confirmed_hyp: Optional[RootCauseHypothesis] = None
        attribution_level = AttributionLevel.NONE
        primary_category = ChangeSourceCategory.UNKNOWN

        # Layered failure isolation: API_CONTRACT breaks before DOM_RENDERING
        if supported:
            # Sort by causal priority: API_CONTRACT > FRONTEND_BUNDLE > DEPLOYMENT
            priority_map = {
                ChangeSourceCategory.API_CONTRACT: 1,
                ChangeSourceCategory.AUTHENTICATION_STATE: 2,
                ChangeSourceCategory.FRONTEND_BUNDLE: 3,
                ChangeSourceCategory.CONFIGURATION: 4,
                ChangeSourceCategory.DEPLOYMENT: 5,
            }
            supported.sort(key=lambda h: priority_map.get(h.category, 10))
            confirmed_hyp = supported[0]
            primary_category = confirmed_hyp.category

            # Tightened Causal Attribution Ladder:
            # 1. Controlled differential evidence (factor added/removed reproduces/restores) -> CONFIRMED_CAUSE
            # 2. Changed endpoint contract + failed assertion -> CAUSAL_SUPPORT
            # 3. HTTP 500 error / DOM render crash / Auth drop -> MECHANISTIC_SUPPORT
            # 4. Git commit or deployment touch in window -> EVIDENCE_CORRELATION / TEMPORAL_CORRELATION
            if has_controlled_differential:
                attribution_level = AttributionLevel.CONFIRMED_CAUSE
            elif confirmed_hyp.hypothesis_source == HypothesisSource.CHANGE_CORRELATION:
                attribution_level = AttributionLevel.TEMPORAL_CORRELATION
            elif confirmed_hyp.category == ChangeSourceCategory.API_CONTRACT:
                if "schema" in confirmed_hyp.statement.lower() or "missing" in (confirmed_hyp.evaluation_reason or "").lower():
                    attribution_level = AttributionLevel.CAUSAL_SUPPORT
                else:
                    attribution_level = AttributionLevel.MECHANISTIC_SUPPORT
            elif confirmed_hyp.category in (ChangeSourceCategory.FRONTEND_BUNDLE, ChangeSourceCategory.AUTHENTICATION_STATE):
                attribution_level = AttributionLevel.MECHANISTIC_SUPPORT
            else:
                attribution_level = AttributionLevel.EVIDENCE_CORRELATION
        elif change_items:
            has_dep = any(c.category == ChangeSourceCategory.DEPLOYMENT for c in change_items)
            if has_dep:
                attribution_level = AttributionLevel.TEMPORAL_CORRELATION
                primary_category = ChangeSourceCategory.DEPLOYMENT
            else:
                attribution_level = AttributionLevel.NONE
                primary_category = ChangeSourceCategory.UNKNOWN
        else:
            attribution_level = AttributionLevel.NONE
            primary_category = ChangeSourceCategory.UNKNOWN

        # Build supporting and contradicting evidence IDs
        supporting_ev: List[str] = list(boundary.changed_evidence_ids)
        contradicting_ev: List[str] = []

        if confirmed_hyp:
            supporting_ev.extend(confirmed_hyp.supporting_evidence_ids)
            contradicting_ev.extend(confirmed_hyp.contradicting_evidence_ids)

        # Deduplicate evidence IDs
        supporting_ev = sorted(list(set(supporting_ev)))
        contradicting_ev = sorted(list(set(contradicting_ev)))

        causality_status = "CONFIRMED" if attribution_level == AttributionLevel.CONFIRMED_CAUSE else "NOT_CONFIRMED"

        # Build human explainability explanation (Section 32)
        explanation_lines = [
            f"Provenance Explanation for Regression '{boundary.regression_id}':",
            f"1. Milestone '{boundary.milestone_id}' failed at cycle {boundary.failure_cycle} (last healthy: cycle {boundary.baseline_cycle}).",
            f"2. Boundary delta identified: {len(boundary.changed_elements)} element(s) and {len(boundary.changed_network_operations)} network op(s) altered.",
        ]

        if confirmed_hyp:
            explanation_lines.extend([
                f"3. Best-Supported Root-Cause Hypothesis: [{confirmed_hyp.hypothesis_id}] ({confirmed_hyp.category.value}).",
                f"   - Statement: {confirmed_hyp.statement}",
                f"   - Mechanism: {confirmed_hyp.evaluation_reason}",
                f"4. Attribution Level Established: {attribution_level.value}.",
                f"   - Causality Status: {causality_status}.",
            ])
        else:
            explanation_lines.append("3. No single root-cause hypothesis achieved conclusive deterministic verification.")

        if refuted:
            refuted_summaries = [f"{h.hypothesis_id} ({h.evaluation_reason})" for h in refuted]
            explanation_lines.append(f"5. Competing Hypotheses Eliminated ({len(refuted)}):")
            for r in refuted_summaries:
                explanation_lines.append(f"   - {r}")

        if inconclusive:
            explanation_lines.append(f"6. Inconclusive Hypotheses Remaining ({len(inconclusive)}): {', '.join(inconclusive_ids)}")

        attribution_explanation = "\n".join(explanation_lines)

        return AttributionRecord(
            attribution_id=attribution_id,
            regression_id=boundary.regression_id,
            confirmed_hypothesis_id=confirmed_hyp.hypothesis_id if confirmed_hyp else None,
            attribution_level=attribution_level,
            primary_category=primary_category,
            supporting_evidence_ids=supporting_ev,
            contradicting_evidence_ids=contradicting_ev,
            last_known_good_cycle=boundary.baseline_cycle,
            first_failure_cycle=boundary.failure_cycle,
            change_window=(boundary.baseline_cycle, boundary.failure_cycle),
            correlated_changes=[c.to_dict() for c in change_items],
            investigation_ids=[inv.investigation_id for inv in investigations],
            eliminated_hypotheses=eliminated_ids,
            inconclusive_hypotheses=inconclusive_ids,
            evidence_confidence="HIGH" if supporting_ev else "LOW",
            semantic_confidence="HIGH" if confirmed_hyp else "MEDIUM",
            attribution_explanation=attribution_explanation,
            git_availability=git_availability,
            git_metadata=git_metadata or {},
        )
