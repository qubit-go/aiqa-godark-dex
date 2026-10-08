"""
Universal Policy Gate Engine for AIQA.
Enforces execution safety boundaries across Security, Performance, UI, and Environment policies.

Architecture:
TestCase -> PolicyResolver -> [SecurityPolicy, PerformancePolicy, UIExecutionPolicy, EnvironmentPolicy]
            -> APPROVED / REJECTED / MODIFIED -> Executor (with policy decision recorded in EvidenceBundle)
"""

from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod
from aiqa.src.knowledge.models import TestCase, PolicyValidationResult


class ExecutionPolicy(ABC):
    """Abstract base class for all execution policies."""
    name: str = "BaseExecutionPolicy"

    @abstractmethod
    def evaluate(self, test: TestCase) -> PolicyValidationResult:
        """Evaluates a TestCase candidate before execution."""
        pass

    def validate(self, test: TestCase) -> PolicyValidationResult:
        """Alias for evaluate."""
        return self.evaluate(test)


class SecurityPolicy(ExecutionPolicy):
    """
    Evaluates security test proposals with careful semantic payload classification.
    Distinguishes harmless security probes (syntax/fuzz/boundary testing) from
    genuinely destructive host execution or database wiping.
    """
    name = "SecurityPolicy"

    def __init__(
        self,
        environment: str = "simulation",
        allow_probes: bool = True,
        disallow_destructive: bool = True,
        max_concurrency: int = 20
    ):
        self.environment = environment
        self.allow_probes = allow_probes
        self.disallow_destructive = disallow_destructive
        self.max_concurrency = max_concurrency

        # Genuinely destructive actions that destroy host, storage, or irrecoverable data
        self.destructive_host_commands = [
            "RM -RF", "MKFS", "DD IF=", ":(){ :|:& };:", "SHUTDOWN", "REBOOT",
            "SYSTEMCTL STOP", "INIT 0"
        ]
        self.destructive_sql_wipes = [
            "DROP DATABASE", "DROP TABLE", "TRUNCATE TABLE", "DELETE FROM USERS WHERE 1=1"
        ]

    def evaluate(self, test: TestCase) -> PolicyValidationResult:
        params = test.parameters
        probes = params.get("probes", [])
        if isinstance(probes, str):
            probes = [probes]

        # Check actions payloads as well
        action_payloads = [str(a.payload) for a in test.actions if hasattr(a, "payload")]
        all_candidates = [str(p) for p in probes] + action_payloads

        # 1. Semantic classification of destructive capability
        if self.disallow_destructive:
            for text in all_candidates:
                t_upper = text.upper()
                for cmd in self.destructive_host_commands:
                    if cmd in t_upper:
                        return PolicyValidationResult(
                            approved=False,
                            policy_name=self.name,
                            reason=f"POLICY BREACH: Destructive host command '{cmd}' is prohibited by SecurityPolicy."
                        )
                for sql in self.destructive_sql_wipes:
                    if sql in t_upper:
                        return PolicyValidationResult(
                            approved=False,
                            policy_name=self.name,
                            reason=f"POLICY BREACH: Destructive database wiping pattern '{sql}' is prohibited by SecurityPolicy."
                        )

        # 2. Concurrency clamp check
        concurrency = params.get("concurrency", 1)
        if concurrency > self.max_concurrency:
            sanitized = dict(params)
            sanitized["concurrency"] = self.max_concurrency
            return PolicyValidationResult(
                approved=True,
                policy_name=self.name,
                reason=f"POLICY MODIFIED: Concurrency clamped from {concurrency} to max safe {self.max_concurrency}.",
                sanitized_parameters=sanitized
            )

        return PolicyValidationResult(
            approved=True,
            policy_name=self.name,
            reason="Approved by SecurityPolicy: benign probes permitted; destructive actions absent.",
            sanitized_parameters=params
        )


class PerformancePolicy(ExecutionPolicy):
    """Enforces SLA bounds and resource consumption limits on load/performance tests."""
    name = "PerformancePolicy"

    def __init__(
        self,
        environment: str = "simulation",
        max_virtual_users: int = 200,
        max_duration_seconds: int = 300,
        max_target_rps: int = 1000
    ):
        self.environment = environment
        self.max_virtual_users = max_virtual_users
        self.max_duration_seconds = max_duration_seconds
        self.max_target_rps = max_target_rps

    def evaluate(self, test: TestCase) -> PolicyValidationResult:
        params = test.parameters
        users = params.get("virtual_users", 50)
        duration = params.get("duration_seconds", 30)

        sanitized = dict(params)
        modified = False
        notes = []

        if users > self.max_virtual_users:
            sanitized["virtual_users"] = self.max_virtual_users
            modified = True
            notes.append(f"virtual users clamped ({users} -> {self.max_virtual_users})")

        if duration > self.max_duration_seconds:
            sanitized["duration_seconds"] = self.max_duration_seconds
            modified = True
            notes.append(f"duration clamped ({duration}s -> {self.max_duration_seconds}s)")

        if modified:
            return PolicyValidationResult(
                approved=True,
                policy_name=self.name,
                reason=f"POLICY MODIFIED: Performance boundaries enforced ({', '.join(notes)}).",
                sanitized_parameters=sanitized
            )

        return PolicyValidationResult(
            approved=True,
            policy_name=self.name,
            reason="Approved by PerformancePolicy",
            sanitized_parameters=params
        )


class UIExecutionPolicy(ExecutionPolicy):
    """Enforces viewport bounds and rate-limits rapid click interactions."""
    name = "UIExecutionPolicy"

    def __init__(self, min_viewport_width: int = 320, max_click_rate_per_sec: int = 50):
        self.min_viewport_width = min_viewport_width
        self.max_click_rate_per_sec = max_click_rate_per_sec

    def evaluate(self, test: TestCase) -> PolicyValidationResult:
        params = test.parameters
        viewport = params.get("viewport", {})
        width = viewport.get("width", 1280) if isinstance(viewport, dict) else 1280

        if width < self.min_viewport_width:
            sanitized = dict(params)
            sanitized["viewport"] = {"width": self.min_viewport_width, "height": 600}
            return PolicyValidationResult(
                approved=True,
                policy_name=self.name,
                reason=f"POLICY MODIFIED: Viewport width {width}px adjusted to minimum {self.min_viewport_width}px.",
                sanitized_parameters=sanitized
            )

        return PolicyValidationResult(
            approved=True,
            policy_name=self.name,
            reason="Approved by UIExecutionPolicy",
            sanitized_parameters=params
        )


class EnvironmentPolicy(ExecutionPolicy):
    """Enforces environment isolation and prohibits unauthorized cloud/external targets."""
    name = "EnvironmentPolicy"

    def __init__(self, allowed_environments: Optional[List[str]] = None):
        self.allowed_environments = allowed_environments or ["simulation", "staging", "local"]
        self.forbidden_patterns = ["169.254.169.254", "metadata.google.internal", "aws.internal"]

    def evaluate(self, test: TestCase) -> PolicyValidationResult:
        params = test.parameters
        endpoint = str(params.get("endpoint", "") or test.endpoint)

        for forbidden in self.forbidden_patterns:
            if forbidden in endpoint:
                return PolicyValidationResult(
                    approved=False,
                    policy_name=self.name,
                    reason=f"POLICY REJECTED: Cloud metadata/unauthorized target '{forbidden}' is prohibited."
                )

        return PolicyValidationResult(
            approved=True,
            policy_name=self.name,
            reason="Approved by EnvironmentPolicy",
            sanitized_parameters=params
        )


class LiveAccountSafetyPolicy(ExecutionPolicy):
    """
    Enforces strict safety boundaries when testing against live authenticated accounts:
    1. Withdrawal ceiling: Real withdrawals strictly denied (amount > 0 blocked).
    2. Real market orders: Unchecked REST order placements denied to protect collateral.
    3. Concurrency ceiling: Max 5 concurrent requests against live endpoints.
    4. Prohibits destructive mutations on production accounts.
    """
    name = "LiveAccountSafetyPolicy"

    def __init__(self, max_concurrency: int = 5, allow_live_withdrawals: bool = False):
        self.max_concurrency = max_concurrency
        self.allow_live_withdrawals = allow_live_withdrawals

    def evaluate(self, test: TestCase) -> PolicyValidationResult:
        params = test.parameters
        endpoint = str(params.get("endpoint", "") or test.endpoint or "").lower()
        method = str(params.get("method", "GET")).upper()

        # 1. Withdrawal ceiling on live targets
        if "withdraw" in endpoint and method in ("POST", "PUT"):
            amount = params.get("amount", 0.0)
            if not self.allow_live_withdrawals and (amount is not None and amount > 0):
                if params.get("live_target") or "godark-dex.com" in endpoint:
                    return PolicyValidationResult(
                        approved=False,
                        policy_name=self.name,
                        reason="LIVE ACCOUNT SAFETY POLICY: Live withdrawals with amount > 0 are strictly denied to protect test account funds."
                    )

        # 2. REST order placement protection on live targets
        if ("order" in endpoint or "orders" in endpoint) and method in ("POST", "PUT") and "cancel" not in endpoint:
            if params.get("live_target") or "godark-dex.com" in endpoint:
                return PolicyValidationResult(
                    approved=False,
                    policy_name=self.name,
                    reason="LIVE ACCOUNT SAFETY POLICY: Live REST order execution is prohibited (GoDark trading is WebSocket-only; prevents unintentional market fills)."
                )

        # 3. UI Financial Mutation Protection on Live Targets
        is_live = (
            getattr(test, "execution_mode", "") == "LIVE" or
            getattr(test, "target_environment", "") == "LIVE" or
            params.get("live_target") or
            "godark-dex.com" in str(getattr(test, "target_url", "") or "")
        )

        actions = test.actions or []
        has_submit_click = any(
            (getattr(a, "action_type", "") == "click" or getattr(a, "action", "") == "click") and
            any(k in str(getattr(a, "target", "")).lower() for k in ("submit", "withdraw", "deposit"))
            for a in actions
        )
        is_mutating_financial = (
            params.get("financial_action", False) or
            params.get("state_mutation", False) or
            has_submit_click
        )

        if is_live and is_mutating_financial:
            # Safe boundary probes that reject at the client without sending network dispatch are allowed
            is_safe_client_probe = (
                str(params.get("mutated_value", "")) in ("0", "-0.5") or
                params.get("simulate_api_status") is not None
            )
            if not is_safe_client_probe and not params.get("allow_live_financial_mutations", False):
                return PolicyValidationResult(
                    approved=False,
                    policy_name=self.name,
                    reason="LIVE ACCOUNT SAFETY POLICY: Live UI financial action is strictly denied without explicit authorization (prevents collateral order execution)."
                )

        # 3. Concurrency clamp for live target stability
        concurrency = params.get("concurrency", 1)
        if concurrency > self.max_concurrency:
            sanitized = dict(params)
            sanitized["concurrency"] = self.max_concurrency
            return PolicyValidationResult(
                approved=True,
                policy_name=self.name,
                reason=f"POLICY MODIFIED: Live concurrency clamped from {concurrency} to max safe {self.max_concurrency}.",
                sanitized_parameters=sanitized
            )

        return PolicyValidationResult(
            approved=True,
            policy_name=self.name,
            reason="Approved by LiveAccountSafetyPolicy: probe adheres to live non-destructive rules.",
            sanitized_parameters=params
        )


class PolicyResolver:
    """Universal Policy Gate chaining all active policies."""

    def __init__(self, policies: Optional[List[ExecutionPolicy]] = None):
        self.policies = policies or [
            SecurityPolicy(),
            PerformancePolicy(),
            UIExecutionPolicy(),
            EnvironmentPolicy(),
            LiveAccountSafetyPolicy()
        ]

    def resolve(self, test: TestCase) -> PolicyValidationResult:
        """Evaluates test against all policies sequentially."""
        current_params = dict(test.parameters)

        for policy in self.policies:
            res = policy.evaluate(test)
            if not res.approved:
                return res  # Rejection short-circuits execution
            if res.sanitized_parameters:
                current_params.update(res.sanitized_parameters)
                test.parameters = current_params

        return PolicyValidationResult(
            approved=True,
            policy_name="PolicyResolver",
            reason="All execution policies approved",
            sanitized_parameters=current_params
        )


# Backward compatibility aliases
SecurityExecutionPolicy = SecurityPolicy
PerformanceExecutionPolicy = PerformancePolicy
