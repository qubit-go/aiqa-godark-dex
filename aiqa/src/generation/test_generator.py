"""
Test Generator for AIQA.
Coordinates perspective agents (API, UI, Security, Exploratory, Reliability, Performance)
to generate high-coverage test suites with full provenance metadata.
"""

from typing import List, Dict, Optional
from aiqa.src.knowledge.models import ModuleProfile, TestCase
from aiqa.src.agents.api import APIAgent
from aiqa.src.agents.ui import UIAgent
from aiqa.src.agents.security import SecurityAgent
from aiqa.src.agents.exploratory import ExploratoryAgent
from aiqa.src.agents.reliability import ReliabilityAgent
from aiqa.src.agents.performance import PerformanceAgent


class TestGenerator:
    """Generates structured test cases for a given module across all perspectives."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile
        self.api_agent = APIAgent(profile)
        self.ui_agent = UIAgent(profile)
        self.sec_agent = SecurityAgent(profile)
        self.exp_agent = ExploratoryAgent(profile)
        self.rel_agent = ReliabilityAgent(profile)
        self.perf_agent = PerformanceAgent(profile)

    def generate_all(self, budget_allocation: Optional[Dict[str, int]] = None) -> List[TestCase]:
        """Generates tests across all perspectives based on budget allocation."""
        if not budget_allocation:
            budget_allocation = {
                "api": 6,
                "security": 5,
                "exploratory": 5,
                "reliability": 4,
                "ui": 3,
                "performance": 2
            }

        tests: List[TestCase] = []
        if budget_allocation.get("api", 0) > 0:
            tests.extend(self.api_agent.generate_hypotheses(limit=budget_allocation["api"]))
        if budget_allocation.get("security", 0) > 0:
            tests.extend(self.sec_agent.generate_hypotheses(limit=budget_allocation["security"]))
        if budget_allocation.get("exploratory", 0) > 0:
            tests.extend(self.exp_agent.generate_hypotheses(limit=budget_allocation["exploratory"]))
        if budget_allocation.get("reliability", 0) > 0:
            tests.extend(self.rel_agent.generate_hypotheses(limit=budget_allocation["reliability"]))
        if budget_allocation.get("ui", 0) > 0:
            tests.extend(self.ui_agent.generate_hypotheses(limit=budget_allocation["ui"]))
        if budget_allocation.get("performance", 0) > 0:
            tests.extend(self.perf_agent.generate_hypotheses(limit=budget_allocation["performance"]))

        return tests
