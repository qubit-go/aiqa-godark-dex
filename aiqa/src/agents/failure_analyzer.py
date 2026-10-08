"""
Failure Analyzer Agent for AIQA.
Performs deep root-cause triage on test execution failures and anomalies.
Synthesizes defect hypotheses, severity ratings, and reproducible recipes.
"""

from typing import Optional, Dict, Any
from aiqa.src.knowledge.models import TestCase, Evidence, TestExecutionResult, RiskSeverity


class FailureAnalyzer:
    """Triages execution evidence to diagnose defect root-causes."""

    def analyze_failure(self, test: TestCase, evidence: Evidence, error_msg: str) -> Dict[str, Any]:
        """Analyzes evidence and produces a defect report with reproduction recipe."""
        req = evidence.request
        resp = evidence.response
        status_code = resp.get("status_code", 0)
        resp_body = resp.get("body", {})

        # Default classification
        category = "contract_violation"
        severity = RiskSeverity.MEDIUM.value
        confidence = 0.90
        defect_hypothesis = f"Observed unexpected response on {test.id}: {error_msg}"

        # 1. Critical: Cross-tenant data leak / IDOR
        if "idor" in test.category or "authz" in test.category:
            if status_code in [200, 201]:
                category = "cross_tenant_idor_breach"
                severity = RiskSeverity.CRITICAL.value
                confidence = 0.98
                defect_hypothesis = "CRITICAL: Endpoint permits cross-tenant resource access without authorization check."

        # 2. Critical: Duplicate submission / Idempotency failure
        elif "idempotency" in test.category or "repeated_operations" in test.category:
            if status_code in [200, 201] or status_code == 500:
                category = "idempotency_failure"
                severity = RiskSeverity.CRITICAL.value
                confidence = 0.95
                defect_hypothesis = "Duplicate submission produced duplicate execution or unhandled 500 Internal Server Error."

        # 3. High: Connection Honesty / False Success
        elif "honesty" in test.category or "contradictory_inputs" in test.category:
            category = "false_success_violation"
            severity = RiskSeverity.HIGH.value
            confidence = 0.95
            defect_hypothesis = "HIGH: Client displayed false success message while disconnected from backend."

        # 4. Critical: Unauthenticated resource access
        elif "authentication" in test.category and status_code in [200, 201]:
            category = "unauthenticated_access"
            severity = RiskSeverity.CRITICAL.value
            confidence = 0.99
            defect_hypothesis = "CRITICAL: Protected endpoint returned sensitive data without valid bearer authentication."

        # Generate deterministic reproduction recipe
        reproduction_recipe = self._generate_reproduction_recipe(test, req)

        return {
            "category": category,
            "severity": severity,
            "confidence": confidence,
            "defect_hypothesis": defect_hypothesis,
            "reproduction_recipe": reproduction_recipe
        }

    def _generate_reproduction_recipe(self, test: TestCase, req: Dict[str, Any]) -> str:
        """Constructs an executable curl or Python command to reproduce the finding."""
        endpoint = req.get("endpoint", "")
        method = req.get("method", "GET")
        headers = req.get("headers", {})
        body = req.get("body", {})

        recipe = [
            f"# Reproduction recipe for {test.id}",
            f"# Hypothesis: {test.hypothesis.strip()}",
            f"curl -X {method} 'https://api.godark-dex.com{endpoint}' \\"
        ]
        for h_k, h_v in headers.items():
            recipe.append(f"  -H '{h_k}: {h_v}' \\")
        if body and method in ["POST", "PUT", "PATCH"]:
            import json
            compact_body = json.dumps(body)
            recipe.append(f"  -d '{compact_body}'")

        return "\n".join(recipe)
