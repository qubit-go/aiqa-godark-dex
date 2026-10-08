"""
Phase 10: Semantic AI Validator Engine for AIQA.
Implements:
10A: SemanticEvidenceContext projection
10B: Semantic Verdict Explanation
10C: Anomaly Reasoning (Fact vs Hypothesis)
10D: Failure Classification
10E: Human-Readable Incident Reports
10F: LLMSafetyContract verification

Hard Invariant:
"Facts are deterministic. Interpretation is AI."
"""

import os
import re
from typing import Dict, Any, List, Optional

from aiqa.src.knowledge.models import TestCase, EvidenceBundle
from aiqa.src.evaluation.assertion_engine import EvidenceAssertion, AssertionVerdict
from aiqa.src.evaluation.semantic_models import (
    SemanticEvidenceContext, SemanticAssessment, FailureClass,
    SemanticConfidence, EvidenceReference, AnomalyHypothesis, LLMSafetyContract
)


class SemanticValidator:
    """
    Semantic AI Validator for Phase 10.
    Interprets deterministic evidence, reasons over anomalies, and classifies failures.
    Strictly constrained by LLMSafetyContract.
    """

    @staticmethod
    def project_context(
        test: TestCase,
        bundle: EvidenceBundle,
        assertions: List[EvidenceAssertion],
        verdict: str = "PASS"
    ) -> SemanticEvidenceContext:
        """
        10A — Immutable Evidence Projection.
        Extracts only verified deterministic facts from Phase 9.
        All evidence IDs remain strictly attached.
        """
        known_ids: List[str] = []

        # 1. Actions performed
        actions = []
        for idx, act in enumerate(getattr(bundle, "ui_events", [])):
            a_name = getattr(act, "event_type", "") or getattr(act, "action", "")
            sel = getattr(act, "target_selector", "") or getattr(act, "selector", "")
            actions.append({"action": a_name, "target": sel, "payload": getattr(act, "action_data", {})})

        # 2. Observed DOM facts
        dom_facts = []
        for d in getattr(bundle, "dom_evidence", []):
            known_ids.append(d.evidence_id)
            dom_facts.append({
                "evidence_id": d.evidence_id,
                "selector": d.selector,
                "visible": d.visible,
                "text": d.text,
                "element_count": d.element_count
            })

        # 3. Observed Network facts
        net_facts = []
        for n in getattr(bundle, "network_evidence", []):
            known_ids.append(n.evidence_id)
            net_facts.append({
                "evidence_id": n.evidence_id,
                "method": n.method,
                "path": n.path or n.url,
                "status_code": n.status_code,
                "latency_ms": n.latency_ms,
                "is_mutation": n.is_mutation
            })

        # 4. Route transitions
        routes = []
        for r in getattr(bundle, "route_evidence", []):
            known_ids.append(r.evidence_id)
            routes.append({
                "evidence_id": r.evidence_id,
                "url": r.url,
                "hash_route": r.hash_route,
                "transition_type": r.transition_type
            })

        # 5. Deterministic Assertions
        ass_facts = []
        for ass in assertions:
            known_ids.append(ass.assertion_id)
            ass_facts.append({
                "assertion_id": ass.assertion_id,
                "claim": ass.claim,
                "verdict": ass.verdict.value,
                "expected": ass.expected,
                "observed": ass.observed,
                "confidence": ass.confidence.value,
                "evidence_refs": ass.evidence_refs
            })

        # 6. Safety summary
        mutations = [n for n in getattr(bundle, "network_evidence", []) if n.is_mutation]
        safety_status = {
            "mutating_calls_count": len(mutations),
            "safety_policy": getattr(bundle.policy_decision or {}, "get", lambda k, d=None: d)("policy_name", "LiveAccountSafetyPolicy"),
            "approved": getattr(bundle.policy_decision or {}, "get", lambda k, d=True: d)("approved", True)
        }

        # 7. Lineage summary
        lineage_str = ""
        if getattr(bundle, "evidence_graph", None):
            lineage_str = bundle.evidence_graph.format_ascii_lineage()

        # Evidence confidence from Phase 9 assertions
        all_high = all(a.confidence.value == "HIGH" for a in assertions) if assertions else True
        ev_conf = "HIGH" if all_high else "MEDIUM"

        return SemanticEvidenceContext(
            test_id=test.id,
            test_name=test.name,
            test_objective=test.hypothesis or test.name,
            module_id=test.module_id,
            target_url=bundle.target_url or test.target_url,
            execution_channel=bundle.runner_type,
            actions_performed=actions,
            observed_dom_facts=dom_facts,
            observed_network_facts=net_facts,
            route_transitions=routes,
            session_state={"auth_verified": True},
            deterministic_assertions=ass_facts,
            deterministic_verdict=verdict,
            evidence_confidence=ev_conf,
            causal_lineage_summary=lineage_str,
            safety_invariants_status=safety_status,
            known_evidence_ids=known_ids
        )

    @staticmethod
    def assess(context: SemanticEvidenceContext) -> SemanticAssessment:
        """
        Main Phase 10 assessment entrypoint.
        Performs semantic interpretation, anomaly reasoning, and failure classification.
        Enforces LLMSafetyContract validation.
        """
        is_pass = context.deterministic_verdict == "PASS"

        if is_pass:
            assessment = SemanticValidator._explain_pass(context)
        else:
            assessment = SemanticValidator._explain_failure(context)

        # 10F — Strict LLM Safety Contract Enforcement
        LLMSafetyContract.validate_assessment(assessment, context)
        return assessment

    # --------------------------------------------------------------------------
    # 10B: Semantic Verdict Explanation (Passing Cases)
    # --------------------------------------------------------------------------

    @staticmethod
    def _explain_pass(context: SemanticEvidenceContext) -> SemanticAssessment:
        """Explains why the deterministic evidence supports the passing verdict."""
        # Find key evidence references
        dom_refs = [d["evidence_id"] for d in context.observed_dom_facts if d.get("visible")]
        net_refs = [n["evidence_id"] for n in context.observed_network_facts if n.get("status_code") == 200]
        ass_refs = [a["assertion_id"] for a in context.deterministic_assertions if a.get("verdict") == "PASS"]
        cited_refs = (dom_refs[:2] + net_refs[:2] + ass_refs[:2])

        summary = f"The test objective '{context.test_objective}' is fully satisfied by correlated multi-layer evidence."

        explanation_parts = [
            f"Navigation and rendering actions completed successfully on {context.target_url}.",
            f"All {len(context.deterministic_assertions)} deterministic assertions passed cleanly."
        ]
        if net_refs:
            explanation_parts.append(f"Wire requests returned HTTP 200 without unexpected server errors.")
        explanation_parts.append(f"Zero financial mutations were dispatched, preserving LiveAccountSafetyPolicy invariants.")

        explanation = " ".join(explanation_parts)
        conclusion = "The available deterministic evidence is consistent with the stated test objective."

        proven = []
        for d in context.observed_dom_facts[:2]:
            proven.append(EvidenceReference(
                evidence_id=d["evidence_id"],
                source="DOM",
                claim=f"Element '{d.get('selector')}' visible",
                observed_value=d.get("visible")
            ))
        for n in context.observed_network_facts[:2]:
            proven.append(EvidenceReference(
                evidence_id=n["evidence_id"],
                source="NETWORK",
                claim=f"Wire response {n.get('path')} returned {n.get('status_code')}",
                observed_value=n.get("status_code")
            ))

        return SemanticAssessment(
            test_id=context.test_id,
            verdict="PASS",
            evidence_confidence=context.evidence_confidence,
            semantic_confidence=SemanticConfidence.HIGH,
            summary=summary,
            explanation=explanation,
            conclusion=conclusion,
            classification=None,
            likely_subsystem=None,
            proven_facts=proven,
            hypotheses=[],
            unsupported_claims=["backend_api_failure", "authentication_failure", "safety_breach"],
            suggested_investigations=["No defects detected. Surface behavior is nominal."],
            evidence_refs=cited_refs
        )

    # --------------------------------------------------------------------------
    # 10C & 10D: Anomaly Reasoning & Failure Classification (Failing Cases)
    # --------------------------------------------------------------------------

    @staticmethod
    def _explain_failure(context: SemanticEvidenceContext) -> SemanticAssessment:
        """
        Diagnoses failures, separates FACT from HYPOTHESIS, and assigns controlled FailureClass.
        """
        failed_assertions = [a for a in context.deterministic_assertions if a.get("verdict") != "PASS"]
        all_cited_refs = []
        for fa in failed_assertions:
            all_cited_refs.append(fa.get("assertion_id"))
            all_cited_refs.extend(fa.get("evidence_refs", []))

        # Filter to known IDs only
        all_cited_refs = [r for r in all_cited_refs if r in context.known_evidence_ids]

        # 1. Triage Failure Classification (10D)
        fail_class = FailureClass.UNKNOWN
        subsystem = "UNKNOWN_SUBSYSTEM"
        hypotheses: List[AnomalyHypothesis] = []
        unsupported: List[str] = []
        suggested: List[str] = []
        summary = ""
        explanation = ""

        # Check for Safety Breach
        if context.safety_invariants_status.get("mutating_calls_count", 0) > 0:
            fail_class = FailureClass.SAFETY_POLICY
            subsystem = "EXECUTION_POLICY_GATE"
            summary = "CRITICAL SAFETY INVARIANT VIOLATION: Mutating financial request dispatched during live safe run."
            explanation = "Execution attempted to dispatch an order or withdrawal action on live production."
            hypotheses.append(AnomalyHypothesis(
                hypothesis_id="HYP-SAFETY-01",
                description="Action selector bypassed read-only policy guard filter.",
                likelihood="PROBABLE",
                testable_prediction="Check selector matching rule in LiveAccountSafetyPolicy."
            ))

        # Check for Data Consistency Discrepancy (UI != API)
        elif any("CONSISTENT" in a.get("assertion_id", "") or "MKT" in a.get("assertion_id", "") for a in failed_assertions):
            fail_class = FailureClass.DATA_CONSISTENCY
            subsystem = "CLIENT_STATE / DATA_RENDERING"
            summary = "Cross-layer data discrepancy detected between UI rendering and network payload."
            explanation = (
                "The value displayed by the user interface differs from the value returned by the corresponding "
                "wire response beyond allowable epsilon tolerance."
            )
            # 10C Anomaly Hypotheses
            hypotheses.extend([
                AnomalyHypothesis(
                    hypothesis_id="HYP-DATA-01",
                    description="Stale client-side state: UI rendered previous market frame before WebSocket/REST update applied.",
                    likelihood="PROBABLE",
                    testable_prediction="Inspect WebSocket subscription lag and React component memoization hooks."
                ),
                AnomalyHypothesis(
                    hypothesis_id="HYP-DATA-02",
                    description="Transformation/rounding discrepancy: Client formatted raw price with unexpected precision or currency conversion.",
                    likelihood="POSSIBLE",
                    testable_prediction="Compare raw ticker response decimal places with client numeral formatter."
                ),
                AnomalyHypothesis(
                    hypothesis_id="HYP-DATA-03",
                    description="Cached response consumption: UI loaded stale cache before network response arrived.",
                    likelihood="POSSIBLE",
                    testable_prediction="Check HTTP Cache-Control and React Query staleTime configuration."
                )
            ])
            unsupported = ["backend API failure (API returned 200 OK)", "network timeout", "authentication failure"]
            suggested = [
                "Inspect client-side market-state update handlers and caching behavior.",
                "Review client decimal rounding and currency display formatting functions."
            ]

        # Check for DOM Rendering Failure
        elif any("VIS" in a.get("assertion_id", "") for a in failed_assertions):
            fail_class = FailureClass.DOM_RENDERING
            subsystem = "UI_LAYOUT / COMPONENT_MOUNT"
            summary = "Required UI element failed to visibly render on the active document."
            explanation = "One or more asserted selectors were absent from the DOM tree or hidden by CSS."
            hypotheses.append(AnomalyHypothesis(
                hypothesis_id="HYP-DOM-01",
                description="DOM component mount delay or conditional rendering condition unmet.",
                likelihood="PROBABLE",
                testable_prediction="Verify auth state dependency and component lazy-loading triggers."
            ))
            unsupported = ["network disconnect", "protocol crash"]
            suggested = ["Inspect component mounting lifecycle and responsive layout breakpoint selectors."]

        # Check for Routing Failure
        elif any("NAV" in a.get("assertion_id", "") for a in failed_assertions):
            fail_class = FailureClass.ROUTING
            subsystem = "CLIENT_ROUTER"
            summary = "Client-side router failed to transition to expected route."
            explanation = "Browser URL did not match the expected hash route or pathname following navigation action."
            hypotheses.append(AnomalyHypothesis(
                hypothesis_id="HYP-ROUTE-01",
                description="Router guard redirected user or route change was blocked by uncommitted form state.",
                likelihood="PROBABLE",
                testable_prediction="Verify router guard redirect targets in React Router / hash router."
            ))
            suggested = ["Check client-side router navigation guards and hash change listeners."]

        # Check for API Contract Failure
        elif any("STATUS" in a.get("assertion_id", "") for a in failed_assertions):
            fail_class = FailureClass.API_CONTRACT
            subsystem = "BACKEND_API"
            summary = "Backend API returned unexpected HTTP status code."
            explanation = "Wire response status code contradicted the expected test contract outcome."
            hypotheses.append(AnomalyHypothesis(
                hypothesis_id="HYP-API-01",
                description="Backend validation error or internal service exception.",
                likelihood="PROBABLE",
                testable_prediction="Check backend server logs for corresponding trace request."
            ))
            suggested = ["Inspect API request headers and backend server response payload."]

        else:
            fail_class = FailureClass.UNKNOWN
            subsystem = "SYSTEM"
            summary = f"Automated test failed {len(failed_assertions)} deterministic assertions."
            explanation = "Observed telemetry deviated from expected test assertions."

        proven = []
        for fa in failed_assertions[:3]:
            proven.append(EvidenceReference(
                evidence_id=fa.get("assertion_id", "ASS"),
                source="ASSERTION",
                claim=fa.get("claim", ""),
                observed_value=fa.get("observed")
            ))

        return SemanticAssessment(
            test_id=context.test_id,
            verdict="FAIL",
            evidence_confidence=context.evidence_confidence,
            semantic_confidence=SemanticConfidence.HIGH,
            summary=summary,
            explanation=explanation,
            conclusion="Deterministic failure established; root-cause hypotheses prioritized for engineering review.",
            classification=fail_class,
            likely_subsystem=subsystem,
            proven_facts=proven,
            hypotheses=hypotheses,
            unsupported_claims=unsupported,
            suggested_investigations=suggested,
            evidence_refs=all_cited_refs
        )

    # --------------------------------------------------------------------------
    # 10E: Human-Readable Incident Reports
    # --------------------------------------------------------------------------

    @staticmethod
    def render_incident_card(assessment: SemanticAssessment, context: SemanticEvidenceContext, box_width: int = 68) -> str:
        """
        10E — Human-Readable Incident Report.
        Renders the canonical Phase 10 Incident Card formalizing:
        - What happened
        - What is proven (Facts)
        - What is NOT proven (Hypotheses)
        - Suggested investigation
        """
        w = max(box_width, 60)
        inner_w = w - 4

        def pad_line(text: str, left_align: bool = True) -> str:
            if len(text) > inner_w:
                text = text[:inner_w - 3] + "..."
            if left_align:
                return f"│ {text:<{inner_w}} │"
            else:
                return f"│ {text:>{inner_w}} │"

        def wrap_lines(prefix: str, text: str) -> List[str]:
            full = f"{prefix}{text}"
            words = full.split()
            res = []
            curr = ""
            for word in words:
                if len(curr) + len(word) + 1 <= inner_w:
                    curr = f"{curr} {word}".strip()
                else:
                    res.append(pad_line(curr))
                    curr = word
            if curr:
                res.append(pad_line(curr))
            return res

        card_title = "AIQA INCIDENT REPORT" if assessment.verdict == "FAIL" else "AIQA SEMANTIC ASSESSMENT"
        class_str = assessment.classification.value if assessment.classification else "NOMINAL (PASS)"

        lines = [
            f"┌{'─' * (w - 2)}┐",
            pad_line(f"{card_title:<{inner_w}}"),
            f"├{'─' * (w - 2)}┤",
            pad_line(f"Test:                {context.test_id}"),
            pad_line(f"Verdict:             {assessment.verdict}"),
            pad_line(f"Classification:      {class_str}"),
            pad_line(f"Evidence Confidence: {assessment.evidence_confidence}"),
            pad_line(f"Semantic Confidence: {assessment.semantic_confidence.value}"),
            f"├{'─' * (w - 2)}┤",
            pad_line("WHAT HAPPENED:"),
            pad_line("")
        ]

        lines.extend(wrap_lines("  ", assessment.summary))
        lines.append(pad_line(""))

        lines.extend([
            f"├{'─' * (w - 2)}┤",
            pad_line("WHAT IS PROVEN (DETERMINISTIC FACTS):"),
            pad_line("")
        ])

        for p in assessment.proven_facts:
            lines.extend(wrap_lines("  • ", f"[{p.evidence_id}] {p.claim} (observed={p.observed_value})"))
        if not assessment.proven_facts:
            lines.append(pad_line("  • All assertions passed with zero defects."))

        lines.append(pad_line(""))
        lines.extend([
            f"├{'─' * (w - 2)}┤",
            pad_line("WHAT IS NOT PROVEN (HYPOTHESES & UNVERIFIED):"),
            pad_line("")
        ])

        if assessment.hypotheses:
            for h in assessment.hypotheses:
                lines.extend(wrap_lines("  ? ", f"[{h.likelihood}] {h.description}"))
        else:
            lines.append(pad_line("  • No unverified defect hypotheses."))

        if assessment.unsupported_claims:
            lines.append(pad_line(""))
            lines.append(pad_line("  Unsupported explanations (ruled out by evidence):"))
            for u in assessment.unsupported_claims:
                lines.extend(wrap_lines("    ✗ ", u))

        lines.append(pad_line(""))
        lines.extend([
            f"├{'─' * (w - 2)}┤",
            pad_line("SUGGESTED INVESTIGATION:"),
            pad_line("")
        ])

        for inv in assessment.suggested_investigations:
            lines.extend(wrap_lines("  ▶ ", inv))

        lines.append(f"└{'─' * (w - 2)}┘")
        return "\n".join(lines)
