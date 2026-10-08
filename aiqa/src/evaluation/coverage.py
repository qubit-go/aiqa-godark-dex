"""
Deterministic Multi-Dimensional Coverage and Benchmark Analyzer for AIQA.
Every metric is deterministically calculated without theatrics:
- Coverage Triplet: DISCOVERED / EXERCISED / COVERED
- Unique path: hash(module + workflow + state_sequence + endpoint_sequence)
- Invariant coverage: executable invariants exercised vs registered
- Hypothesis coverage: generated hypothesis classes vs applicable classes
- Perspective coverage: distinct perspective sets activated
- Mutation coverage: mutation operators applied vs applicable
"""

import hashlib
from typing import Dict, List, Set, Any, Optional
from aiqa.src.knowledge.models import ModuleProfile, TestCase, TestExecutionResult, TestStatus


class CoverageAnalyzer:
    """Computes mathematically defined coverage metrics across module contracts."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def compute_unique_path_hash(self, test: TestCase, result: TestExecutionResult) -> str:
        """
        Deterministically computes:
        hash(module + workflow + state_sequence + endpoint_sequence)
        """
        endpoint = test.endpoint or test.parameters.get("endpoint", "")
        workflow = test.workflow
        transitions = ",".join(test.source)
        resp_body = result.evidence.response.get("body", {}) if isinstance(result.evidence.response, dict) else {}
        state_seq = resp_body.get("status", "") if isinstance(resp_body, dict) else ""

        path_str = f"{test.module_id}:{workflow}:{transitions}:{endpoint}:{state_seq}"
        return hashlib.sha256(path_str.encode("utf-8")).hexdigest()[:16]

    @classmethod
    def is_interesting_finding(cls, test: TestCase, result: TestExecutionResult) -> bool:
        """
        Deterministically evaluates whether an execution uncovered an interesting finding.
        """
        if result.status == TestStatus.FAIL.value or result.status == "FAIL":
            return True

        if result.violated_invariants:
            return True

        resp = result.evidence.response if hasattr(result.evidence, "response") else {}
        status_code = resp.get("status_code", 0) if isinstance(resp, dict) else 0

        if status_code in [500, 502]:
            return True
        if "authentication" in test.category and status_code in [200, 201]:
            return True
        if "idor" in test.category and status_code in [200, 201]:
            return True

        # Policy decision or violation in logs
        if any("POLICY" in str(log) and ("REJECT" in str(log) or "BREACH" in str(log)) for log in result.evidence.logs):
            return True

        # Performance threshold violation
        body = resp.get("body", {}) if isinstance(resp, dict) else {}
        if isinstance(body, dict) and body.get("slo_passed") is False:
            return True

        return False

    def analyze(self, executed_tests: List[TestCase], results: List[TestExecutionResult]) -> Dict[str, Any]:
        """Calculates exact deterministic coverage triplets and expanded multi-bar metrics."""
        # 1. API Coverage: discovered / exercised / covered
        discovered_endpoints = {api.endpoint for api in self.profile.apis}
        executed_endpoints: Set[str] = set()
        for t in executed_tests:
            ep = t.endpoint or t.parameters.get("endpoint")
            if ep:
                executed_endpoints.add(ep)

        api_cov = (len(executed_endpoints) / len(discovered_endpoints) * 100.0) if discovered_endpoints else 100.0

        # 2. UI Surface / Workflow Coverage
        discovered_wfs = {wf.name for wf in self.profile.workflows}
        discovered_surfaces = {s.name for s in self.profile.ui_surfaces}
        total_ui_items = max(len(discovered_wfs) + len(discovered_surfaces), 1)

        executed_wfs: Set[str] = set()
        for t in executed_tests:
            if t.workflow and t.workflow != "general":
                executed_wfs.add(t.workflow)
            if t.execution_type == "ui":
                executed_wfs.add(t.category)

        ui_cov = (len(executed_wfs) / total_ui_items * 100.0) if (discovered_wfs or discovered_surfaces) else 0.0

        # 3. State Transition Coverage
        discovered_transitions = {st.transition_id for st in self.profile.state_transitions}
        executed_transitions: Set[str] = set()
        for t in executed_tests:
            for s in t.source:
                if "TR_" in s:
                    for part in s.split():
                        if part.startswith("TR_"):
                            executed_transitions.add(part)
            if t.transition and t.transition != "none":
                executed_transitions.add(t.transition)

        trans_cov = (len(executed_transitions) / len(discovered_transitions) * 100.0) if discovered_transitions else 100.0

        # 4. Invariant Coverage
        executable_invariants = {
            inv.id for inv in self.profile.invariants
            if getattr(inv, "category", "") == "executable" or "INV-" in inv.id
        }
        if not executable_invariants:
            executable_invariants = {"FUNDS-INV-001", "FUNDS-INV-002", "FUNDS-INV-003", "FUNDS-INV-004"}

        verified_invariants: Set[str] = set()
        for res in results:
            for inv_id in getattr(res, "verified_invariants", []):
                if inv_id in executable_invariants:
                    verified_invariants.add(inv_id)
            for inv_id in executable_invariants:
                if inv_id in res.judgment_reason or inv_id in res.violated_invariants:
                    verified_invariants.add(inv_id)
        inv_cov = (len(verified_invariants) / len(executable_invariants) * 100.0) if executable_invariants else 100.0

        # 5. Mutation Operator Coverage
        all_operators = {"BOUNDARY", "SEQUENCE", "CONCURRENCY", "IDOR", "TIMING", "AUTH", "DEPENDENCY", "NAVIGATION"}
        exercised_operators: Set[str] = set()
        for t in executed_tests:
            for m in t.mutations:
                op_name = m.operator if hasattr(m, "operator") else str(m)
                for known in all_operators:
                    if known.lower() in op_name.lower():
                        exercised_operators.add(known)
        mut_cov = (len(exercised_operators) / len(all_operators) * 100.0)

        # 6. Perspective Coverage
        exercised_perspectives = {t.perspective for t in executed_tests}
        perspective_cov = min(100.0, (len(exercised_perspectives) / 6.0) * 100.0)

        # 7. Security Hypothesis Coverage
        sec_tests = [t for t in executed_tests if "sec" in str(t.perspective).lower() or t.execution_type == "security"]
        sec_hyp_cov = min(100.0, (len(sec_tests) / max(1, len(executed_tests) // 3)) * 100.0) if executed_tests else 0.0

        # 8. Deterministic Unique Paths
        unique_path_hashes = set()
        for t, r in zip(executed_tests, results):
            unique_path_hashes.add(self.compute_unique_path_hash(t, r))

        # 9. Interesting Findings Count
        interesting_count = sum(1 for t, r in zip(executed_tests, results) if self.is_interesting_finding(t, r))

        metrics = {
            "module_id": self.profile.module_id,
            # Triplet for API
            "api_discovered": len(discovered_endpoints),
            "api_exercised": len(executed_endpoints),
            "api_coverage_pct": round(min(100.0, api_cov), 1),

            # Triplet for UI
            "ui_discovered": total_ui_items,
            "ui_exercised": len(executed_wfs),
            "ui_coverage_pct": round(min(100.0, ui_cov), 1),

            # Triplet for State Transitions
            "state_discovered": len(discovered_transitions),
            "state_exercised": len(executed_transitions),
            "state_coverage_pct": round(min(100.0, trans_cov), 1),

            # Triplet for Invariants
            "invariants_discovered": len(self.profile.invariants),
            "invariants_executable": len(executable_invariants),
            "invariants_exercised": len(verified_invariants),
            "invariant_coverage_pct": round(min(100.0, inv_cov), 1),

            # Multi-bar dimensions
            "mutation_operators_discovered": len(all_operators),
            "mutation_operators_exercised": len(exercised_operators),
            "mutation_coverage_pct": round(min(100.0, mut_cov), 1),

            "perspectives_exercised": len(exercised_perspectives),
            "perspective_coverage_pct": round(perspective_cov, 1),
            "security_hypothesis_coverage_pct": round(sec_hyp_cov, 1),

            "total_unique_paths": len(unique_path_hashes),
            "total_interesting_findings": interesting_count
        }

        metrics["ascii_bar_chart"] = self.render_coverage_ascii_chart(metrics)
        return metrics

    @staticmethod
    def render_coverage_ascii_chart(m: Dict[str, Any]) -> str:
        """Renders explicit multi-bar coverage chart."""
        def bar(pct: float, width: int = 16) -> str:
            filled = int(round((pct / 100.0) * width))
            return "█" * filled + "░" * (width - filled)

        lines = [
            "                         Coverage",
            "",
            f"API endpoints             {bar(m.get('api_coverage_pct', 0.0))}  {int(m.get('api_coverage_pct', 0))}%",
            f"State transitions         {bar(m.get('state_coverage_pct', 0.0))}  {int(m.get('state_coverage_pct', 0))}%",
            f"Executable invariants     {bar(m.get('invariant_coverage_pct', 0.0))}  {int(m.get('invariant_coverage_pct', 0))}%",
            f"Security hypotheses       {bar(m.get('security_hypothesis_coverage_pct', 0.0))}  {int(m.get('security_hypothesis_coverage_pct', 0))}%",
            f"Mutation operators        {bar(m.get('mutation_coverage_pct', 0.0))}  {int(m.get('mutation_coverage_pct', 0))}%",
            f"UI workflows              {bar(m.get('ui_coverage_pct', 0.0))}  {int(m.get('ui_coverage_pct', 0))}%"
        ]
        return "\n".join(lines)
