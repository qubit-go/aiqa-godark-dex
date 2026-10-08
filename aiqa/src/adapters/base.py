"""
Base Application Adapter for AIQA (Phase 12E).
Defines the clean boundary separating application-agnostic AIQA machinery
from application-specific configurations, policies, and environment bindings.

ARCHITECTURAL PRINCIPLE:
"GoDark is the reference System Under Test, not the source of hard-coded assumptions inside the AIQA core."
All application-specific details flow strictly through adapters and capability discovery.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
import hashlib
import time

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass


@dataclass
class ApplicationPolicyConfig:
    """Application-specific safety and execution policy configuration."""
    policy_id: str
    policy_version: str = "1.0.0"
    allowed_action_types: Set[str] = field(default_factory=lambda: {
        "navigate", "ui_click", "click", "assert_visible", "assert_text",
        "select", "inspect", "wait", "api_call"
    })
    forbidden_action_types: Set[str] = field(default_factory=lambda: {
        "submit_order", "execute_order", "deposit", "withdraw", "transfer", "mutate_code"
    })
    read_only_strictly_enforced: bool = True
    max_execution_duration_sec: float = 30.0
    max_actions_per_test: int = 10

    @property
    def policy_fingerprint(self) -> str:
        """Deterministic fingerprint of the application policy configuration."""
        raw = f"{self.policy_id}|{self.policy_version}|{sorted(self.allowed_action_types)}|{sorted(self.forbidden_action_types)}|{self.read_only_strictly_enforced}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class BaseApplicationAdapter(ABC):
    """
    Abstract interface that all target applications must implement.
    The adapter provides identity, environmental constraints, safety policy,
    and capability discovery parameters, but DOES NOT execute browser operations directly.
    """

    def __init__(self, application_id: str, target_origin: str, application_name: str = ""):
        self.application_id = application_id
        self.target_origin = target_origin.rstrip("/")
        self.application_name = application_name or application_id

    @abstractmethod
    def get_safety_policy(self) -> ApplicationPolicyConfig:
        """Returns the authoritative application safety policy."""
        pass

    @abstractmethod
    def get_known_environmental_constraints(self) -> Dict[str, Any]:
        """Returns environmental constraints (e.g. Turnstile requirements, headless limits)."""
        pass

    @abstractmethod
    def get_initial_route_expectations(self) -> List[str]:
        """Returns initial safe routes expected to be discoverable."""
        pass

    @abstractmethod
    def build_or_discover_capability_model(
        self,
        discovery_telemetry: Optional[Dict[str, Any]] = None
    ) -> ApplicationCapabilityModel:
        """
        Builds or updates the ApplicationCapabilityModel for this AUT.
        Must derive capabilities from actual telemetry or canonical discovery,
        never from arbitrary LLM hallucinations.
        """
        pass

    def get_preconditions(self) -> List[str]:
        """Returns the list of mandatory precondition checks before live execution."""
        return [
            "CDP_CONNECTED",
            "TARGET_TAB_FOUND",
            "TARGET_ORIGIN_CONFIRMED",
            "TURNSTILE_CLEAR",
            "APPLICATION_ROUTE_CONFIRMED",
            "SESSION_COOKIE_PRESENT",
            "APPLICATION_AUTH_CONFIRMED",
            "SAFETY_POLICY_ACTIVE",
            "CAPABILITY_FINGERPRINT_MATCH"
        ]

    def validate_target_origin(self, candidate_origin: str) -> bool:
        """Enforces that candidate tests do not cross unauthorized origin boundaries."""
        norm_target = self.target_origin.lower().split("://")[-1].split("/")[0]
        norm_candidate = candidate_origin.lower().split("://")[-1].split("/")[0]
        return norm_target == norm_candidate
