"""
Test Discovery Engine for AIQA.
Discovers and catalogs existing manual/worksheet test references from specs.
"""

from typing import Dict, List
from aiqa.src.knowledge.models import TestReference, ModuleProfile


class TestDiscovery:
    """Discovers and catalogs all original test cases and steps across modules."""

    def __init__(self, profiles: Dict[str, ModuleProfile]):
        self.profiles = profiles

    def get_all_tests(self) -> List[TestReference]:
        """Returns flat list of all discovered tests across modules."""
        tests = []
        for profile in self.profiles.values():
            tests.extend(profile.existing_tests)
        return tests

    def get_module_tests(self, module_id: str) -> List[TestReference]:
        """Returns existing test references for a specific module."""
        profile = self.profiles.get(module_id)
        return profile.existing_tests if profile else []

    def get_tests_by_flow(self, module_id: str, flow_name: str) -> List[TestReference]:
        """Filters tests for a specific module and flow."""
        tests = self.get_module_tests(module_id)
        return [t for t in tests if flow_name.lower() in t.original_flow.lower()]
