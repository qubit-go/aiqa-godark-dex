"""
Testing Perspectives Catalog for AIQA.
Separates testing perspectives from autonomous agents.
Enables dynamically composable perspective testing (Security + API, Security + UI,
Reliability + Performance, Exploratory + Security).
"""

from typing import Dict, List, Optional, Union
from aiqa.src.knowledge.models import TestingPerspective, PerspectiveSet


# Define Atomic Perspectives
PERSPECTIVE_API = TestingPerspective(
    name="API",
    description="Deterministic verification of API contracts, schemas, parameters, and error status codes.",
    prompt_instructions="Reason about schema boundaries, mandatory fields, type inversion, and error responses.",
    applicable_test_types=["api"],
    required_evidence=["status_code", "response_body", "headers"],
    mutation_compatibility=["input", "boundary", "null", "type"]
)

PERSPECTIVE_SECURITY = TestingPerspective(
    name="SECURITY",
    description="Verification of authorization boundaries, multi-tenant isolation, token replay, and injection probes.",
    prompt_instructions="Reason about resource ownership (User A vs User B), privilege escalation, and token revocation.",
    applicable_test_types=["security", "api"],
    required_evidence=["status_code", "access_violation_check", "tenant_isolation_log"],
    mutation_compatibility=["identity", "authorization", "tampering"]
)

PERSPECTIVE_EXPLORATORY = TestingPerspective(
    name="EXPLORATORY",
    description="Explores creative human failure modes: race conditions, repeated clicks, sequence reordering.",
    prompt_instructions="Find surprising ways an impatient or mistaken human trader could break the feature.",
    applicable_test_types=["exploratory", "ui", "api"],
    required_evidence=["state_diff", "dom_events", "toast_notifications"],
    mutation_compatibility=["sequence", "timing", "concurrency", "navigation"]
)

PERSPECTIVE_RELIABILITY = TestingPerspective(
    name="RELIABILITY",
    description="Chaos resilience, connection honesty, false success prevention, and graceful recovery.",
    prompt_instructions="Interrupt networks mid-action; verify client never claims success while disconnected.",
    applicable_test_types=["reliability", "ui"],
    required_evidence=["network_state", "toast_text", "reconnect_latency"],
    mutation_compatibility=["dependency", "timing", "network_cut"]
)

PERSPECTIVE_PERFORMANCE = TestingPerspective(
    name="PERFORMANCE",
    description="Workload models, surge traffic, stream saturation, and statistical latency assertions.",
    prompt_instructions="Model burst surges and sustained load; assert p95 < 250ms and error rates < 0.5%.",
    applicable_test_types=["performance"],
    required_evidence=["p95_ms", "p99_ms", "error_rate_pct", "total_requests"],
    mutation_compatibility=["concurrency", "traffic_burst"]
)

PERSPECTIVE_UI = TestingPerspective(
    name="UI",
    description="State-aware UI workflows, responsive viewports, modal accessibility, and button locks.",
    prompt_instructions="Test viewport degradation (375px mobile), modal focus traps, and draft persistence.",
    applicable_test_types=["ui"],
    required_evidence=["dom_state", "viewport_dimensions", "button_disabled_state"],
    mutation_compatibility=["ui_navigation", "viewport_resize"]
)


class PerspectiveCatalog:
    """Catalog of canonical and composable testing perspectives."""

    ATOMIC = {
        "API": PERSPECTIVE_API,
        "SECURITY": PERSPECTIVE_SECURITY,
        "EXPLORATORY": PERSPECTIVE_EXPLORATORY,
        "RELIABILITY": PERSPECTIVE_RELIABILITY,
        "PERFORMANCE": PERSPECTIVE_PERFORMANCE,
        "UI": PERSPECTIVE_UI
    }

    @classmethod
    def compose(cls, *perspective_names: str) -> PerspectiveSet:
        """Compose multiple perspectives dynamically (e.g. compose('SECURITY', 'API'))."""
        found = []
        for name in perspective_names:
            clean = name.strip().upper().replace("_", "+")
            for sub in clean.split("+"):
                if sub in cls.ATOMIC:
                    found.append(cls.ATOMIC[sub])
        return PerspectiveSet(*found)

    @classmethod
    def get(cls, name: str) -> Union[TestingPerspective, PerspectiveSet]:
        """Resolves single or composite perspective string."""
        upper = name.strip().upper().replace("_", "+")
        parts = [p.strip() for p in upper.split("+") if p.strip()]
        if len(parts) == 1 and parts[0] in cls.ATOMIC:
            return cls.ATOMIC[parts[0]]
        return cls.compose(*parts)

    @classmethod
    def get_canonical_perspectives(cls) -> Dict[str, TestingPerspective]:
        """Returns standard catalog including predefined composable aliases for backward-compatibility."""
        catalog = dict(cls.ATOMIC)
        # Predefined composites
        catalog["SECURITY_API"] = cls.compose("SECURITY", "API")
        catalog["SECURITY_UI"] = cls.compose("SECURITY", "UI")
        catalog["RELIABILITY_PERFORMANCE"] = cls.compose("RELIABILITY", "PERFORMANCE")
        catalog["RELIABILITY_API"] = cls.compose("RELIABILITY", "API")
        catalog["EXPLORATORY_SECURITY"] = cls.compose("EXPLORATORY", "SECURITY")
        return catalog
