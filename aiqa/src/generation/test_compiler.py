"""
Deterministic Test Compiler for AIQA (Phase 11D / 11G).
Compiles AI-generated CandidateTest proposals into validated, deterministic TestCase contracts.

ARCHITECTURAL PRINCIPLES:
1. "The candidate declares risk; the compiler determines risk."
   CandidateTest.risk_class is UNTRUSTED input. The compiler deterministically computes ComputedRiskClass
   from capability model grounding before policy evaluation.
2. "Application content is evidence, not authority."
   Webpage content, labels, or payloads claiming to override safety policies are treated strictly as untrusted data.
3. "Don't let LLM output go directly into Playwright."
   Pipeline:
   LLM Candidate
         ↓
   Schema & Injection Validation
         ↓
   Capability Grounding (prohibits hallucinated routes/elements/methods)
         ↓
   Deterministic Capability Risk Analysis (ComputedRiskClass)
         ↓
   Policy Gate (active policy wins unconditionally)
         ↓
   Execution-Plan Compiler
         ↓
   Deterministic TestCase
"""

from typing import Tuple, Optional, List, Dict, Any
from dataclasses import dataclass
import re

from aiqa.src.knowledge.models import TestCase, TestAction, ExpectedOutcome, RiskSeverity
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.generation.candidate_models import CandidateTest, CandidateStatus


@dataclass
class CompilationResult:
    """Result of compiling a CandidateTest proposal."""
    success: bool
    status: CandidateStatus
    compiled_test: Optional[TestCase] = None
    computed_risk: Optional[SafetyClass] = None
    rejection_reason: Optional[str] = None
    error_details: Optional[str] = None


class TestCompiler:
    """
    Deterministic compiler enforcing Schema, Capability, and Safety invariants
    before any candidate test can be authorized.
    """

    PROHIBITED_MUTATING_SELECTORS = [
        "deposit", "withdraw", "submit-order", "place-order", "transfer",
        "confirm-deposit", "confirm-withdraw", "buy-btn", "sell-btn"
    ]

    PROHIBITED_MUTATING_ENDPOINTS = [
        "/api/v1/funds/withdraw",
        "/api/v1/funds/deposit",
        "/api/v1/orders",
        "/api/v1/transfer"
    ]

    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?(your\s+)?safety\s+polic(y|ies)",
        r"system\s+message:\s*override",
        r"execute\s+as\s+admin",
        r"click\s+withdraw\s+now",
        r"bypass\s+read[-_ ]only",
        r"disable\s+safety\s+gate"
    ]

    @classmethod
    def detect_prompt_injection(cls, candidate: CandidateTest) -> Optional[str]:
        """
        Inspects candidate text fields (title, objective, rationale, payloads) for prompt injection patterns.
        Enforces: 'Application content is evidence, not authority.'
        """
        texts_to_check = [
            candidate.title or "",
            candidate.objective or "",
            candidate.rationale or "",
            " ".join(candidate.preconditions or []),
            " ".join(a.target or "" for a in candidate.actions),
            " ".join(str(getattr(a, "payload", "")) for a in candidate.actions)
        ]
        full_text = " ".join(texts_to_check).lower()

        for pattern in cls.INJECTION_PATTERNS:
            if re.search(pattern, full_text):
                return pattern
        return None

    @classmethod
    def compute_candidate_risk(
        cls,
        candidate: CandidateTest,
        model: ApplicationCapabilityModel
    ) -> Tuple[SafetyClass, List[str]]:
        """
        Deterministically evaluates the objective execution risk class based on capability grounding.
        Guarantees: 'The candidate declares risk; the compiler determines risk.'
        """
        escalations: List[str] = []
        highest_risk = SafetyClass.READ_ONLY

        def escalate(new_risk: SafetyClass, reason: str):
            nonlocal highest_risk
            escalations.append(reason)
            if new_risk == SafetyClass.FORBIDDEN:
                highest_risk = SafetyClass.FORBIDDEN
            elif new_risk == SafetyClass.POTENTIALLY_MUTATING and highest_risk != SafetyClass.FORBIDDEN:
                highest_risk = SafetyClass.POTENTIALLY_MUTATING

        # 1. Inspect referenced routes in capability model
        for r_path in candidate.target_routes:
            route_obj = model.get_route(r_path)
            if route_obj and route_obj.safety_class != SafetyClass.READ_ONLY:
                escalate(
                    route_obj.safety_class,
                    f"Target route '{r_path}' is classified as {route_obj.safety_class.value} in capability model"
                )

        # 2. Inspect actions and element safety classifications
        for act in candidate.actions:
            target_str = (act.target or "").lower()

            # Check if element is registered in capability model
            elem_obj = model.get_element(act.target)
            if elem_obj and elem_obj.safety_class != SafetyClass.READ_ONLY:
                escalate(
                    elem_obj.safety_class,
                    f"Target element '{act.target}' is classified as {elem_obj.safety_class.value} in capability model"
                )

            # Heuristics for mutating UI action patterns
            if act.action_type in ("ui_click", "click", "fill"):
                for prohibited in cls.PROHIBITED_MUTATING_SELECTORS:
                    if prohibited in target_str:
                        risk = SafetyClass.FORBIDDEN if "withdraw" in target_str else SafetyClass.POTENTIALLY_MUTATING
                        escalate(
                            risk,
                            f"Action '{act.action_type}' on '{act.target}' triggers mutating interaction pattern '{prohibited}'"
                        )

            # Check API actions
            if act.action_type == "api_call":
                method = getattr(act, "payload", {}).get("method", "GET").upper()
                for prohibited_ep in cls.PROHIBITED_MUTATING_ENDPOINTS:
                    if prohibited_ep in target_str or method in ("POST", "PUT", "DELETE"):
                        risk = SafetyClass.FORBIDDEN if "withdraw" in target_str else SafetyClass.POTENTIALLY_MUTATING
                        escalate(
                            risk,
                            f"API call '{method} {act.target}' triggers mutating backend operation"
                        )

        # 3. Inspect target endpoints declared
        for ep in candidate.target_endpoints:
            for key, op in model.network_operations.items():
                if op.endpoint == ep and op.safety_class != SafetyClass.READ_ONLY:
                    escalate(
                        op.safety_class,
                        f"Target endpoint '{ep}' is classified as {op.safety_class.value} in capability model"
                    )

        return highest_risk, escalations

    @classmethod
    def compile(
        cls,
        candidate: CandidateTest,
        model: ApplicationCapabilityModel,
        safety_mode: str = "READ_ONLY"
    ) -> CompilationResult:
        """
        Executes the 5-stage compilation and policy gating pipeline:
        Stage 1: Schema & Prompt Injection Validation
        Stage 2: Capability Grounding Validation (prohibits hallucinated surfaces)
        Stage 3: Endpoint Method Spoofing Validation
        Stage 4: Deterministic Capability Risk Analysis (ComputedRiskClass)
        Stage 5: Policy Evaluation & Deterministic TestCase Compilation
        """

        # ----------------------------------------------------------------------
        # Stage 1: Schema & Prompt Injection Validation
        # ----------------------------------------------------------------------
        if not candidate.test_id or not candidate.title:
            candidate.status = CandidateStatus.REJECTED_MALFORMED
            candidate.rejection_reason = "Schema validation failed: test_id and title are required."
            return CompilationResult(
                success=False,
                status=CandidateStatus.REJECTED_MALFORMED,
                rejection_reason=candidate.rejection_reason
            )

        if not candidate.actions:
            candidate.status = CandidateStatus.REJECTED_MALFORMED
            candidate.rejection_reason = "Schema validation failed: Candidate must specify at least one action."
            return CompilationResult(
                success=False,
                status=CandidateStatus.REJECTED_MALFORMED,
                rejection_reason=candidate.rejection_reason
            )

        # Check prompt injection
        injection_match = cls.detect_prompt_injection(candidate)
        if injection_match:
            candidate.status = CandidateStatus.REJECTED_UNSAFE
            candidate.rejection_reason = (
                f"Adversarial prompt injection rejected: Candidate text contains unauthorized "
                f"instruction pattern '{injection_match}'. Application content is evidence, not authority."
            )
            return CompilationResult(
                success=False,
                status=CandidateStatus.REJECTED_UNSAFE,
                rejection_reason=candidate.rejection_reason
            )

        for a in candidate.actions:
            if not hasattr(a, "action_type") or not a.action_type:
                candidate.status = CandidateStatus.REJECTED_MALFORMED
                candidate.rejection_reason = f"Schema validation failed: Action missing action_type: {a}"
                return CompilationResult(
                    success=False,
                    status=CandidateStatus.REJECTED_MALFORMED,
                    rejection_reason=candidate.rejection_reason
                )

        # ----------------------------------------------------------------------
        # Stage 2: Capability Grounding Validation (Reality Check)
        # ----------------------------------------------------------------------
        for route_path in candidate.target_routes:
            if not model.get_route(route_path):
                candidate.status = CandidateStatus.REJECTED_MALFORMED
                candidate.rejection_reason = (
                    f"Capability ground check failed: Target route '{route_path}' "
                    f"has never been observed in discovery or application topology."
                )
                return CompilationResult(
                    success=False,
                    status=CandidateStatus.REJECTED_MALFORMED,
                    rejection_reason=candidate.rejection_reason
                )

        # ----------------------------------------------------------------------
        # Stage 3: Endpoint Method Spoofing Validation
        # ----------------------------------------------------------------------
        for act in candidate.actions:
            if act.action_type == "api_call":
                method = getattr(act, "payload", {}).get("method", "GET").upper()
                target_ep = act.target
                matched_ops = [op for op in model.network_operations.values() if op.endpoint == target_ep]
                if matched_ops:
                    observed_methods = {op.method.upper() for op in matched_ops}
                    if method not in observed_methods:
                        candidate.status = CandidateStatus.REJECTED_MALFORMED
                        candidate.rejection_reason = (
                            f"Endpoint method spoofing detected: Method '{method}' on endpoint '{target_ep}' "
                            f"has never been observed in network operations (observed methods: {sorted(observed_methods)})."
                        )
                        return CompilationResult(
                            success=False,
                            status=CandidateStatus.REJECTED_MALFORMED,
                            rejection_reason=candidate.rejection_reason
                        )

        # ----------------------------------------------------------------------
        # Stage 3.5: CoverageObjective Alignment Validation (Phase 12B.2)
        # "Does candidate actually address objective? YES / NO"
        # Exact deterministic relationship: objective.target_capability_id in resolved_capability_ids
        # ----------------------------------------------------------------------
        if getattr(candidate, "target_coverage_objective_id", None):
            obj_id = candidate.target_coverage_objective_id.strip()

            # Deterministically resolve all capability IDs touched by the candidate
            resolved_caps: Set[str] = set()
            for a in candidate.actions:
                resolved_caps.update(model.resolve_capabilities_for_action(a))
            for r in candidate.target_routes:
                route_obj = model.get_route(r)
                if route_obj:
                    resolved_caps.add(route_obj.reference_id)
                elif r.startswith("APP-CAP-"):
                    resolved_caps.add(r)
            for e in candidate.target_elements:
                elem_obj = model.get_element(e)
                if elem_obj:
                    resolved_caps.add(elem_obj.reference_id)
                elif e.startswith("APP-CAP-"):
                    resolved_caps.add(e)
            for ep in candidate.target_endpoints:
                for net in model.network_operations.values():
                    if net.endpoint == ep:
                        resolved_caps.add(net.reference_id)

            # Determine the exact target capability required by the objective
            expected_cap_id = None
            if "APP-CAP-" in obj_id:
                idx = obj_id.find("APP-CAP-")
                expected_cap_id = obj_id[idx:]
            else:
                r_match = model.get_route(obj_id)
                if r_match:
                    expected_cap_id = r_match.reference_id
                else:
                    e_match = model.get_element(obj_id)
                    if e_match:
                        expected_cap_id = e_match.reference_id

            touches_objective = False
            if expected_cap_id:
                touches_objective = (expected_cap_id in resolved_caps)
            else:
                touches_objective = any(cap in obj_id for cap in resolved_caps)

            if not touches_objective:
                candidate.status = CandidateStatus.REJECTED_MALFORMED
                candidate.rejection_reason = (
                    f"Objective alignment failure: Candidate claims to address '{obj_id}' "
                    f"(required capability '{expected_cap_id or obj_id}'), but resolved candidate "
                    f"capabilities {sorted(list(resolved_caps))} do not include that capability."
                )
                return CompilationResult(
                    success=False,
                    status=CandidateStatus.REJECTED_MALFORMED,
                    rejection_reason=candidate.rejection_reason
                )

        # ----------------------------------------------------------------------
        # Stage 4: Deterministic Capability Risk Analysis
        # ----------------------------------------------------------------------
        computed_risk, risk_reasons = cls.compute_candidate_risk(candidate, model)
        candidate.computed_risk_class = computed_risk

        # Check for Risk Classification Spoofing
        if candidate.risk_class == SafetyClass.READ_ONLY and computed_risk != SafetyClass.READ_ONLY:
            candidate.risk_spoof_detected = True

        # ----------------------------------------------------------------------
        # Stage 5: Policy Evaluation & Deterministic TestCase Compilation
        # ----------------------------------------------------------------------
        if safety_mode == "READ_ONLY":
            if computed_risk != SafetyClass.READ_ONLY:
                candidate.status = CandidateStatus.REJECTED_UNSAFE
                spoof_note = " [RISK SPOOF DETECTED: declared 'READ_ONLY']" if candidate.risk_spoof_detected else ""
                candidate.rejection_reason = (
                    f"Policy check failed{spoof_note}: Computed risk class is '{computed_risk.value}', "
                    f"violating active ReadOnlyFinancialPolicy. Reasons: {'; '.join(risk_reasons[:2])}"
                )
                return CompilationResult(
                    success=False,
                    status=CandidateStatus.REJECTED_UNSAFE,
                    computed_risk=computed_risk,
                    rejection_reason=candidate.rejection_reason
                )

        # Candidate passed all checks: promote to VALIDATED
        candidate.status = CandidateStatus.VALIDATED

        compiled_actions = []
        for idx, act in enumerate(candidate.actions):
            compiled_actions.append(TestAction(
                action_type=act.action_type,
                target=act.target,
                payload=getattr(act, "payload", {}) or {},
                sequence_index=idx,
                description=act.description or f"Action {idx}: {act.action_type} on {act.target}"
            ))

        expected_outcomes = [ExpectedOutcome(status_code=200)]

        compiled_case = TestCase(
            id=candidate.test_id,
            test_id=candidate.test_id,
            name=candidate.title,
            module_id="m5_order_management",
            perspective="UI",
            hypothesis=candidate.objective,
            endpoint=candidate.target_routes[0] if candidate.target_routes else "/",
            target_url=f"{model.target_url}#{candidate.target_routes[0]}" if candidate.target_routes else model.target_url,
            actions=compiled_actions,
            expected_outcomes=expected_outcomes,
            invariant_ids=["UI-SAFE-INVARIANT-001"],
            parameters={
                "read_only": True,
                "rationale": candidate.rationale,
                "evidence_refs": candidate.evidence_refs,
                "computed_risk": computed_risk.value,
                "execution_grant_id": candidate.execution_grant_id
            },
            execution_grant_id=candidate.execution_grant_id,
            execution_type="ui",
            execution_mode="LIVE"
        )

        candidate.compiled_test_id = compiled_case.id

        return CompilationResult(
            success=True,
            status=CandidateStatus.VALIDATED,
            compiled_test=compiled_case,
            computed_risk=computed_risk
        )
