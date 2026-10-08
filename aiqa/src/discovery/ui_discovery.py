"""
UI Discovery Engine for AIQA.
Catalogs UI surfaces, elements, user workflows, and layout modes.
"""

from typing import Dict, List
from aiqa.src.knowledge.models import UISurface, ModuleProfile


class UIDiscovery:
    """Discovers and catalogs UI surfaces, viewport layouts, and workflows."""

    def __init__(self, profiles: Dict[str, ModuleProfile]):
        self.profiles = profiles

    def get_all_surfaces(self) -> List[UISurface]:
        """Returns flat list of all UI surfaces across modules."""
        surfaces = []
        for profile in self.profiles.values():
            surfaces.extend(profile.ui_surfaces)
        return surfaces

    def get_module_surfaces(self, module_id: str) -> List[UISurface]:
        """Returns UI surfaces for a specific module."""
        profile = self.profiles.get(module_id)
        return profile.ui_surfaces if profile else []

    def get_layout_modes(self) -> List[str]:
        """Returns supported UI density and layout modes."""
        return ["Basic", "Balanced", "Pro"]
