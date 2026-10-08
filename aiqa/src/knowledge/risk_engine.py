"""
Dynamic Risk Engine for AIQA.
Computes risk scores per module using a normalized weighted model:
RiskScore = w1 * business_criticality
          + w2 * change_frequency
          + w3 * dependency_risk
          + w4 * historical_failure_rate
          + w5 * attack_surface
          + w6 * complexity
          + w7 * test_gap

Normalized between 0 and 100.
Fully configurable via RiskPolicy to prevent zero-collapsing and distortion.
"""

from typing import Dict, List, Tuple, Optional
from aiqa.src.knowledge.models import ModuleProfile, RiskProfile, RiskPolicy


class RiskEngine:
    """Evaluates dynamic risk metrics and generates test resource allocations."""

    def __init__(self, profiles: Dict[str, ModuleProfile], policy: Optional[RiskPolicy] = None):
        self.profiles = profiles
        self.policy = policy or RiskPolicy()

    def set_policy(self, policy: RiskPolicy):
        """Allows dynamic or test-specific configuration of the risk policy weights."""
        self.policy = policy

    def calculate_scores(self) -> Dict[str, float]:
        """Calculates normalized risk scores (0 to 100) for all modules using weighted linear addition."""
        scores = {}
        p = self.policy

        # Weight normalization sum
        weight_sum = (
            p.business_criticality
            + p.attack_surface
            + p.test_gap
            + p.failure_rate
            + p.dependency_risk
            + p.complexity
            + p.change_frequency
        )
        if weight_sum == 0:
            weight_sum = 1.0

        for mod_id, profile in self.profiles.items():
            rp = profile.risk_profile

            # Normalize each input factor to 0-100 scale:
            # 1. Business Criticality: 1 to 10 -> 10 to 100
            crit_norm = min(100.0, max(0.0, rp.business_criticality * 10.0))

            # 2. Attack Surface: 1 to 10 -> 10 to 100
            attack_norm = min(100.0, max(0.0, rp.attack_surface * 10.0))

            # 3. Test Gap: 1 to 10 -> 10 to 100
            gap_norm = min(100.0, max(0.0, rp.test_gap * 10.0))

            # 4. Historical Failure Rate: 0.0 to 1.0 -> 0 to 100
            fail_norm = min(100.0, max(0.0, rp.historical_failure_rate * 100.0))

            # 5. Dependency Risk: 1 to 6 deps -> 16.6 to 100
            dep_norm = min(100.0, max(10.0, rp.dependency_count * 18.0))

            # 6. Complexity: 1 to 10 -> 10 to 100
            comp_norm = min(100.0, max(0.0, rp.complexity * 10.0))

            # 7. Change Frequency: 1 to 10 -> 10 to 100
            change_norm = min(100.0, max(0.0, rp.change_frequency * 10.0))

            # Weighted sum: prevents any single zero from collapsing the score!
            weighted_sum = (
                (p.business_criticality * crit_norm)
                + (p.attack_surface * attack_norm)
                + (p.test_gap * gap_norm)
                + (p.failure_rate * fail_norm)
                + (p.dependency_risk * dep_norm)
                + (p.complexity * comp_norm)
                + (p.change_frequency * change_norm)
            )

            score = weighted_sum / weight_sum
            # Bound strictly between 0 and 100
            final_score = round(min(100.0, max(0.0, score)), 1)
            scores[mod_id] = final_score

            # Update the module profile
            profile.risk_profile.calculated_risk_score = final_score

        return scores

    def get_ranked_modules(self) -> List[Tuple[str, float, str]]:
        """Returns sorted list of (module_id, score, formatted_bar)."""
        scores = self.calculate_scores()
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        results = []
        for mod_id, score in ranked:
            bar_len = int(round(score / 5.0))
            bar = "█" * bar_len + "░" * (20 - bar_len)
            name = self.profiles[mod_id].name if mod_id in self.profiles else mod_id
            results.append((mod_id, score, f"{name:<35} {bar} {score:>4.1f}"))
        return results

    def get_compute_allocation(self, total_test_budget: int = 100) -> Dict[str, int]:
        """Allocates test execution compute proportionally to risk score."""
        scores = self.calculate_scores()
        total_risk = sum(scores.values())
        if total_risk == 0:
            return {mod_id: total_test_budget // len(scores) for mod_id in scores}

        allocation = {}
        allocated_so_far = 0
        sorted_keys = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)

        for i, mod_id in enumerate(sorted_keys):
            if i == len(sorted_keys) - 1:
                allocation[mod_id] = max(1, total_test_budget - allocated_so_far)
            else:
                share = int(round((scores[mod_id] / total_risk) * total_test_budget))
                share = max(1, share)
                allocation[mod_id] = share
                allocated_so_far += share

        return allocation
