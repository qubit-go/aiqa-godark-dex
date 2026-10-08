"""
Deterministic Test Set Optimizer & Dominance Engine for AIQA (Phase 12E).
Implements the Minimum Sufficient Test Set principle, utility scoring,
test dominance analysis, and behavioral clustering.

ARCHITECTURAL PRINCIPLES:
1. "Identify the smallest set of tests that maximizes verified behavioral coverage while respecting safety, novelty, historical value, execution cost, and authorization constraints."
2. "The LLM must never provide the authoritative utility score."
3. "A historically valuable regression test must never be discarded merely because another test currently covers the same surface."
4. "Dominated tests are retained and classified as DOMINATED, never deleted."
"""

from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field

from aiqa.src.synthesis.models import (
    BehavioralTest, BehavioralTestStatus, TestFamily, BehavioralTestPortfolio
)
from aiqa.src.discovery.capability_model import SafetyClass


@dataclass
class ClusterSummary:
    """Summary of a behavioral test cluster."""
    family: TestFamily
    tests_count: int = 0
    test_ids: List[str] = field(default_factory=list)
    covered_behaviors: List[str] = field(default_factory=list)
    uncovered_behaviors: List[str] = field(default_factory=list)
    total_execution_cost: int = 0
    stale_tests_count: int = 0
    regression_tests_count: int = 0


class TestSetOptimizer:
    """
    Deterministic optimizer for behavioral test portfolios.
    Calculates utility, analyzes dominance, and clusters tests.
    """

    @classmethod
    def compute_test_utility(
        cls,
        test: BehavioralTest,
        uncovered_milestones_in_objective: Optional[Set[str]] = None
    ) -> float:
        """
        Computes deterministic utility score:
        TestUtility = (coverage_gain * novelty * historical_value * regression_value * evidence_value) / (cost * risk_penalty)
        """
        # 1. Coverage Gain: how many uncovered behaviors does this test target?
        if uncovered_milestones_in_objective:
            gain = max(1.0, float(len(set(test.target_behaviors).intersection(uncovered_milestones_in_objective))))
        else:
            gain = max(1.0, float(len(test.target_behaviors)))

        # 2. Novelty
        novelty = max(0.5, test.novelty)

        # 3. Historical failure weight
        historical = max(1.0, test.historical_value)

        # 4. Regression value (elevated if tracking active or previous regression)
        reg_val = test.regression_value
        if test.associated_regression_ids or test.family in (TestFamily.REGRESSION, TestFamily.RECOVERY):
            reg_val = max(reg_val, 2.5)

        # 5. Evidence value (cross-layer/network evidence has higher discriminatory power)
        ev_val = 1.0
        if "NETWORK_EVIDENCE" in test.required_evidence_types or "DOM_API_CONSISTENT" in [a.assertion_type for a in test.assertions]:
            ev_val += 0.5
        if "ROUTE_EVIDENCE" in test.required_evidence_types:
            ev_val += 0.3
        if "STATE_SNAPSHOT" in test.required_evidence_types:
            ev_val += 0.2

        # 6. Cost (number of actions)
        cost = max(1, test.execution_cost or len(test.actions))

        # 7. Risk penalty
        if test.safety_class == SafetyClass.READ_ONLY:
            risk_penalty = 1.0
        elif test.safety_class == SafetyClass.POTENTIALLY_MUTATING:
            risk_penalty = 5.0
        else:
            risk_penalty = 1000.0  # FORBIDDEN

        utility = (gain * novelty * historical * reg_val * ev_val) / (cost * risk_penalty)
        return round(utility, 4)

    @classmethod
    def analyze_dominance(cls, tests: List[BehavioralTest]) -> Dict[str, Tuple[bool, Optional[str]]]:
        """
        Determines dominance across all tests.
        Test A dominates Test B if:
          - A covers ALL behaviors covered by B
          - A risk <= B risk
          - A cost <= B cost
          - A evidence strength >= B evidence strength
        Returns dict: {test_id: (is_dominated, dominating_test_id)}
        """
        results: Dict[str, Tuple[bool, Optional[str]]] = {}
        for t in tests:
            results[t.test_id] = (False, None)

        # Pairwise comparison
        for i, b in enumerate(tests):
            # Regression tests and historical tests must NEVER be marked dominated or discarded
            if b.status in (BehavioralTestStatus.REGRESSION_REQUIRED, BehavioralTestStatus.HISTORICAL):
                continue
            if b.family in (TestFamily.REGRESSION, TestFamily.RECOVERY, TestFamily.SAFETY):
                continue

            b_behaviors = set(b.target_behaviors)
            b_cost = b.execution_cost or len(b.actions)
            b_evidence_count = len(b.required_evidence_types)

            for j, a in enumerate(tests):
                if a.test_id == b.test_id:
                    continue

                a_behaviors = set(a.target_behaviors)
                a_cost = a.execution_cost or len(a.actions)
                a_evidence_count = len(a.required_evidence_types)

                # Check if A subsumes B
                covers_all = b_behaviors.issubset(a_behaviors) and len(a_behaviors) >= len(b_behaviors)
                risk_ok = (a.safety_class == SafetyClass.READ_ONLY) or (a.safety_class == b.safety_class)
                cost_ok = a_cost <= b_cost
                evidence_ok = a_evidence_count >= b_evidence_count

                if covers_all and risk_ok and cost_ok and evidence_ok:
                    # B is dominated by A
                    results[b.test_id] = (True, a.test_id)
                    break

        return results

    @classmethod
    def optimize_portfolio(cls, portfolio: BehavioralTestPortfolio) -> BehavioralTestPortfolio:
        """
        Applies deterministic dominance and utility ranking to the portfolio.
        Classifies dominated tests without deleting them.
        Preserves all historical regression tests.
        """
        all_tests = list(portfolio.tests.values())
        dominance_map = cls.analyze_dominance(all_tests)

        for test_id, (is_dom, dom_by) in dominance_map.items():
            test = portfolio.tests.get(test_id)
            if not test:
                continue

            # Protect regression & historical invariants
            if test.status in (BehavioralTestStatus.REGRESSION_REQUIRED, BehavioralTestStatus.HISTORICAL):
                continue
            if test.associated_regression_ids or test.family == TestFamily.REGRESSION:
                test.status = BehavioralTestStatus.REGRESSION_REQUIRED
                continue

            if is_dom and test.status == BehavioralTestStatus.ACTIVE:
                test.status = BehavioralTestStatus.DOMINATED
                test.dominated_by_test_id = dom_by

        portfolio.update_fingerprint()
        return portfolio

    @classmethod
    def cluster_portfolio(cls, portfolio: BehavioralTestPortfolio) -> Dict[TestFamily, ClusterSummary]:
        """
        Groups tests into behavioral clusters and computes cluster summaries.
        """
        clusters: Dict[TestFamily, ClusterSummary] = {}
        for family in TestFamily:
            clusters[family] = ClusterSummary(family=family)

        for test in portfolio.tests.values():
            c = clusters[test.family]
            c.tests_count += 1
            c.test_ids.append(test.test_id)
            c.total_execution_cost += (test.execution_cost or len(test.actions))
            for b in test.target_behaviors:
                if b not in c.covered_behaviors:
                    c.covered_behaviors.append(b)
            if test.status == BehavioralTestStatus.STALE:
                c.stale_tests_count += 1
            if test.status == BehavioralTestStatus.REGRESSION_REQUIRED or test.family == TestFamily.REGRESSION:
                c.regression_tests_count += 1

        return clusters

    @classmethod
    def compute_diagnostic_independence(
        cls,
        test_a: BehavioralTest,
        test_b: BehavioralTest
    ) -> Tuple[float, float, bool]:
        """
        Computes formal 2D diagnostic independence between two tests:
          I_C(Ti, Tj) = 1 - J_C(Ti, Tj)   (Contract Independence)
          I_F(Ti, Tj) = 1 - J_F(Ti, Tj)   (Failure Mode Independence)

        where:
          J_C(Ti, Tj) = |C(Ti) ∩ C(Tj)| / |C(Ti) ∪ C(Tj)|
          J_F(Ti, Tj) = |F(Ti) ∩ F(Tj)| / |F(Ti) ∪ F(Tj)|

        A pair is diagnostically independent iff:
          I_C(Ti, Tj) > 0 AND I_F(Ti, Tj) > 0

        Zero overlap is not required; tests can share a capability if contracts
        or failure modes differ.
        """
        # Contract set: capabilities and target behaviors
        c_a = set(test_a.target_capability_ids).union(set(test_a.target_behaviors))
        c_b = set(test_b.target_capability_ids).union(set(test_b.target_behaviors))
        c_union = c_a.union(c_b)
        j_c = len(c_a.intersection(c_b)) / len(c_union) if c_union else 0.0
        i_c = round(1.0 - j_c, 4)

        # Failure mode set
        f_a = set(test_a.failure_modes)
        f_b = set(test_b.failure_modes)
        f_union = f_a.union(f_b)
        j_f = len(f_a.intersection(f_b)) / len(f_union) if f_union else 0.0
        i_f = round(1.0 - j_f, 4)

        is_independent = (i_c > 0.0) and (i_f > 0.0)
        return i_c, i_f, is_independent

    @classmethod
    def verify_portfolio_diagnostic_independence(
        cls,
        portfolio: BehavioralTestPortfolio,
        exclude_probes: bool = True
    ) -> Dict[str, Any]:
        """
        Validates diagnostic independence across all test pairs in the portfolio.
        Returns a verification report with pair-wise scores and any violations.
        """
        tests = [
            t for t in portfolio.tests.values()
            if not (exclude_probes and t.is_investigation_probe)
        ]
        n = len(tests)
        pair_results = []
        violations = []

        for i in range(n):
            for j in range(i + 1, n):
                t_i = tests[i]
                t_j = tests[j]
                i_c, i_f, independent = cls.compute_diagnostic_independence(t_i, t_j)
                pair_info = {
                    "pair": (t_i.test_id, t_j.test_id),
                    "i_c": i_c,
                    "i_f": i_f,
                    "independent": independent
                }
                pair_results.append(pair_info)
                if not independent:
                    violations.append(pair_info)

        return {
            "total_pairs": len(pair_results),
            "independent_pairs": len(pair_results) - len(violations),
            "violations_count": len(violations),
            "violations": violations,
            "all_independent": len(violations) == 0
        }
