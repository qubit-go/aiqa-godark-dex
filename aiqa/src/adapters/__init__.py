"""
Application Adapters Package for AIQA (Phase 12E).
Exposes the application boundary interfaces and reference adapters.
"""

from typing import Dict, Type
from aiqa.src.adapters.base import BaseApplicationAdapter, ApplicationPolicyConfig
from aiqa.src.adapters.godark import GoDarkApplicationAdapter

ADAPTER_REGISTRY: Dict[str, Type[BaseApplicationAdapter]] = {
    "godark-dex": GoDarkApplicationAdapter,
    "godark": GoDarkApplicationAdapter,
}


def get_adapter(application_id: str, target_origin: str = "") -> BaseApplicationAdapter:
    """Factory to retrieve an application adapter by ID."""
    adapter_cls = ADAPTER_REGISTRY.get(application_id.lower())
    if not adapter_cls:
        raise ValueError(f"Unknown application adapter '{application_id}'. Available: {list(ADAPTER_REGISTRY.keys())}")
    if target_origin:
        return adapter_cls(target_origin=target_origin)
    return adapter_cls()


__all__ = [
    "BaseApplicationAdapter",
    "ApplicationPolicyConfig",
    "GoDarkApplicationAdapter",
    "get_adapter",
]
