"""
Test Strategist Agent for AIQA.
Answers "What could go wrong across the system?"
Analyzes the QA Knowledge Graph, module risks, and allocates budget to perspective agents.
"""

from typing import Dict, List, Optional, Any
from aiqa.src.knowledge.models import ModuleProfile, TestCase
from aiqa.src.knowledge.module_graph import ModuleGraph
from aiqa.src.knowledge.risk_engine import RiskEngine


class TestStrategist:
    """High-level test strategist coordinating perspective testing agents."""

    def __init__(self, graph: ModuleGraph, risk_engine: RiskEngine):
        self.graph = graph
        self.risk_engine = risk_engine

    def formulate_strategy(self, module_id: str, budget: int = 20) -> Dict[str, Any]:
        """Formulates a multi-perspective testing strategy for a module."""
        profile = self.graph.get_module(module_id)
        if not profile:
            raise ValueError(f"Module {module_id} not found in knowledge graph")

        attack_surface = self.graph.get_attack_surface(module_id)
        dependents = self.graph.get_downstream_dependents(module_id)
        dependencies = self.graph.get_upstream_dependencies(module_id)
        risk_score = profile.risk_profile.calculated_risk_score

        # Distribute budget across perspective agents based on module characteristics
        perspective_shares = self._calculate_perspective_shares(profile, attack_surface)
        perspective_budgets = {
            persp: max(1, int(round(share * budget)))
            for persp, share in perspective_shares.items()
        }

        # Key risks and systemic vulnerabilities
        systemic_risks = []
        if profile.apis:
            systemic_risks.append(f"Exposes {len(profile.apis)} API/WS endpoints vulnerable to schema/auth abuse")
        if attack_surface.get("idor_sensitive_endpoints"):
            systemic_risks.append(f"IDOR sensitivity on {len(attack_surface['idor_sensitive_endpoints'])} endpoints")
        if dependents:
            systemic_risks.append(f"High blast radius: failures cascade into {', '.join(dependents)}")
        if profile.state_transitions:
            systemic_risks.append(f"Contains {len(profile.state_transitions)} state transitions requiring race/sequence verification")

        return {
            "module_id": module_id,
            "module_name": profile.name,
            "risk_score": risk_score,
            "allocated_budget": budget,
            "perspective_budgets": perspective_budgets,
            "systemic_risks": systemic_risks,
            "dependencies": dependencies,
            "downstream_impact": dependents
        }

    def _calculate_perspective_shares(self, profile: ModuleProfile, attack_surface: Dict[str, Any]) -> Dict[str, float]:
        """Calculates weight allocation for testing perspectives."""
        mod_id = profile.module_id

        if "m1_onboarding" in mod_id or "m8_account_settings" in mod_id:
            return {"security": 0.35, "api": 0.25, "exploratory": 0.20, "ui": 0.10, "reliability": 0.10}
        elif "m2_funds" in mod_id:
            return {"exploratory": 0.30, "security": 0.25, "api": 0.25, "reliability": 0.10, "ui": 0.10}
        elif "m4_order_entry" in mod_id:
            return {"api": 0.30, "exploratory": 0.25, "performance": 0.15, "security": 0.15, "reliability": 0.15}
        elif "m5_order_management" in mod_id:
            return {"exploratory": 0.30, "api": 0.25, "security": 0.20, "reliability": 0.15, "performance": 0.10}
        elif "m6_ui_layout" in mod_id:
            return {"ui": 0.50, "exploratory": 0.30, "reliability": 0.20}
        elif "m7_interaction_resilience" in mod_id:
            return {"reliability": 0.45, "exploratory": 0.25, "ui": 0.15, "security": 0.15}
        elif "m3_market_data" in mod_id:
            return {"performance": 0.30, "reliability": 0.30, "api": 0.20, "ui": 0.20}
        elif "m9_sdk_testing" in mod_id:
            return {"api": 0.40, "reliability": 0.30, "security": 0.20, "performance": 0.10}

        return {"api": 0.25, "exploratory": 0.25, "security": 0.20, "reliability": 0.15, "ui": 0.15}
