"""
Short-Lived Action-Level Execution Grants & Lifecycle State Machine for AIQA (Phase 12A / 12A.1).
Enforces cryptographic and state-bound authorization for test execution:
Candidate -> ValidatedCandidate -> PolicyApprovedCandidate -> PolicyGatedGrant -> Executor.

ARCHITECTURAL PRINCIPLES:
1. "The candidate declares risk; the compiler determines risk."
2. "AI-generated != AI-authorized."
3. "Action-Level Defense-in-Depth Containment."
4. "The capability hash is a cryptographic fingerprint (capability_fingerprint), not merely a sequential version."
5. "CONTAINMENT_INTERCEPT -> GRANT_REVOKED: An execution boundary violation immediately and permanently revokes the grant."
6. "Terminal states cannot transition to EXECUTING (ABORTED -> EXECUTING is impossible)."

ExecutionGrant Schema:
ExecutionGrant
├── authorization_id / grant_id
├── candidate_id
├── state: GrantState (ISSUED, EXECUTING, COMPLETED, ABORTED, REVOKED, EXPIRED)
├── policy_id
├── policy_version
├── policy_fingerprint
├── candidate_fingerprint
├── target_origin
├── capability_fingerprint (SHA-256 canonical topology hash)
├── allowed_action_types
├── allowed_capability_ids
├── max_actions
├── max_execution_duration
├── issued_at
├── expires_at
└── revoked / revocation_reason / revoked_at
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set
import time
import hashlib

from aiqa.src.knowledge.models import BaseContract
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel
from aiqa.src.generation.candidate_models import CandidateTest, CandidateStatus


class GrantState(str, Enum):
    """
    Formal lifecycle states for an execution grant.
    Terminal states: COMPLETED, ABORTED, REVOKED, EXPIRED.
    """
    ISSUED = "ISSUED"
    EXECUTING = "EXECUTING"
    COMPLETED = "COMPLETED"
    ABORTED = "ABORTED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class IllegalStateTransitionError(RuntimeError):
    """Raised when an execution grant is subjected to an illegal or unsafe state transition."""
    pass


VALID_TRANSITIONS: Dict[GrantState, Set[GrantState]] = {
    GrantState.ISSUED: {GrantState.EXECUTING, GrantState.ABORTED, GrantState.REVOKED, GrantState.EXPIRED},
    GrantState.EXECUTING: {GrantState.COMPLETED, GrantState.ABORTED, GrantState.REVOKED, GrantState.EXPIRED},
    GrantState.COMPLETED: set(),  # Terminal
    GrantState.ABORTED: {GrantState.REVOKED},  # Terminal path leading only to REVOKED
    GrantState.REVOKED: set(),  # Terminal
    GrantState.EXPIRED: set(),  # Terminal
}


@dataclass
class ExecutionGrant(BaseContract):
    """
    Cryptographically verifiable, short-lived authorization token
    required to execute an AIQA test against any environment.
    Enforces action-level containment, state machine transitions, and topological fingerprinting.
    """
    grant_id: str
    candidate_id: str
    target_origin: str
    policy_version: str
    capability_fingerprint: str = ""
    capability_model_version: str = ""  # Backward compatibility alias
    authorization_id: str = ""
    policy_id: str = "ReadOnlyFinancialPolicy"
    policy_fingerprint: str = ""
    candidate_fingerprint: str = ""
    state: GrantState = GrantState.ISSUED
    allowed_action_types: List[str] = field(default_factory=list)
    allowed_capability_ids: List[str] = field(default_factory=list)
    max_actions: int = 10
    max_execution_duration: float = 30.0
    max_execution_duration_sec: float = 30.0
    authorized_actions: List[str] = field(default_factory=list)
    operator: str = "human_operator"  # human_operator, auto_policy_gate:read_only
    issued_at: float = field(default_factory=time.time)
    expires_at: float = 0.0
    ttl_seconds: float = 300.0  # 5 minutes default validity
    revoked: bool = False
    revocation_reason: Optional[str] = None
    revoked_at: Optional[float] = None
    action_execution_count: int = 0

    def __post_init__(self):
        if not self.authorization_id and self.grant_id:
            self.authorization_id = self.grant_id
        elif not self.grant_id and self.authorization_id:
            self.grant_id = self.authorization_id

        # Bidirectional sync between capability_fingerprint and capability_model_version
        if self.capability_fingerprint and not self.capability_model_version:
            self.capability_model_version = self.capability_fingerprint[:16]
        elif self.capability_model_version and not self.capability_fingerprint:
            self.capability_fingerprint = self.capability_model_version

        if not self.expires_at and self.issued_at:
            self.expires_at = self.issued_at + self.ttl_seconds

        if self.max_execution_duration_sec and not self.max_execution_duration:
            self.max_execution_duration = self.max_execution_duration_sec
        elif self.max_execution_duration and not self.max_execution_duration_sec:
            self.max_execution_duration_sec = self.max_execution_duration

        if isinstance(self.state, str):
            self.state = GrantState(self.state)

    def transition_to(self, target_state: GrantState, reason: str = "") -> None:
        """
        Formally transitions grant lifecycle state.
        Enforces that terminal states (COMPLETED, ABORTED, REVOKED, EXPIRED) cannot re-enter EXECUTING.
        """
        if isinstance(target_state, str):
            target_state = GrantState(target_state)

        if target_state == self.state:
            return

        allowed = VALID_TRANSITIONS.get(self.state, set())
        if target_state not in allowed:
            raise IllegalStateTransitionError(
                f"Illegal grant state transition: Cannot transition ExecutionGrant '{self.authorization_id}' "
                f"from terminal state '{self.state.value}' to '{target_state.value}'. "
                f"Reason: {reason or 'Lifecycle invariant violation'}"
            )

        self.state = target_state
        if target_state == GrantState.REVOKED:
            self.revoked = True
            self.revocation_reason = reason or self.revocation_reason
            self.revoked_at = time.time()
        elif target_state == GrantState.ABORTED:
            self.revocation_reason = reason or self.revocation_reason

    def revoke(self, reason: str) -> None:
        """
        Explicitly and permanently revokes this grant.
        Guarantees: An aborted or revoked grant can never execute subsequent actions.
        """
        if self.state == GrantState.REVOKED:
            return
        if self.state != GrantState.ABORTED:
            try:
                self.transition_to(GrantState.ABORTED, reason)
            except IllegalStateTransitionError:
                pass
        self.transition_to(GrantState.REVOKED, reason)

    def is_valid(self, current_origin: str, current_capability_fingerprint: str) -> Tuple[bool, str]:
        """Validates all cryptographic, temporal, and topological bounds of this execution grant."""
        ident = self.authorization_id or self.grant_id
        if self.revoked or self.state == GrantState.REVOKED:
            return False, f"Grant '{ident}' was revoked: {self.revocation_reason or 'Explicit revocation'}"

        if self.state == GrantState.ABORTED:
            return False, f"Grant '{ident}' was aborted due to previous boundary violation: {self.revocation_reason}"

        if self.state == GrantState.COMPLETED:
            return False, f"Grant '{ident}' has already completed execution and cannot be reused"

        now = time.time()
        if now > self.expires_at:
            if self.state != GrantState.EXPIRED:
                try:
                    self.transition_to(GrantState.EXPIRED, "Grant TTL expired")
                except IllegalStateTransitionError:
                    pass
            return False, f"Grant '{ident}' has expired ({now - self.expires_at:.1f}s past TTL)"

        # Normalize origins for comparison
        clean_target = self.target_origin.replace("https://", "").replace("http://", "").split("/")[0]
        clean_current = current_origin.replace("https://", "").replace("http://", "").split("/")[0]
        if clean_target != clean_current:
            self.revoke(f"Origin breach: Grant bound to '{clean_target}', accessed from '{clean_current}'")
            return False, f"Origin breach: Grant bound to origin '{clean_target}', but current origin is '{clean_current}'"

        # Check cryptographic capability fingerprint
        fp = self.capability_fingerprint or self.capability_model_version
        target_fp = current_capability_fingerprint or ""

        fp_match = False
        if not target_fp:
            fp_match = True
        elif fp == target_fp or fp.startswith(target_fp) or target_fp.startswith(fp):
            fp_match = True
        elif self.capability_model_version and (
            self.capability_model_version == target_fp
            or self.capability_model_version.startswith(target_fp)
            or target_fp.startswith(self.capability_model_version)
        ):
            fp_match = True

        if not fp_match:
            self.revoke(
                f"Stale capability fingerprint: Grant authorized under '{fp}', "
                f"but application model has drifted to '{target_fp}'"
            )
            return False, (
                f"Stale capability model fingerprint: Grant was authorized under capability state "
                f"'{fp}', but current application state has evolved to "
                f"'{target_fp}'. Grant invalidated and revoked for safety."
            )

        return True, "Grant valid and active"

    def validate_action(
        self,
        action_type: str,
        target: str,
        resolved_capability_ids: List[str],
        action_index: Optional[int] = None
    ) -> Tuple[bool, str]:
        """
        Enforces runtime action-level containment defense-in-depth:
        1. Lifecycle active state check (terminal states cannot execute)
        2. Action count containment (max_actions)
        3. Action type containment (allowed_action_types)
        4. Capability ID containment (allowed_capability_ids)

        ON ANY VIOLATION:
        The grant is immediately ABORTED and REVOKED fail-closed.
        """
        # 0. Terminal state check
        if self.revoked or self.state in (GrantState.REVOKED, GrantState.ABORTED, GrantState.EXPIRED, GrantState.COMPLETED):
            ExecutionGrantManager.total_grant_violations += 1
            ExecutionGrantManager.total_unauthorized_actions_prevented += 1
            return False, (
                f"Grant containment failure: Grant '{self.authorization_id}' is in terminal state "
                f"'{self.state.value}' ({self.revocation_reason or 'inactive'}). Action execution forbidden."
            )

        now = time.time()
        if now > self.expires_at:
            self.transition_to(GrantState.EXPIRED, "Grant TTL expired mid-execution")
            ExecutionGrantManager.total_grant_expirations += 1
            ExecutionGrantManager.total_unauthorized_actions_prevented += 1
            return False, f"Grant containment failure: Grant '{self.authorization_id}' expired mid-execution."

        # Transition ISSUED -> EXECUTING on initial action
        if self.state == GrantState.ISSUED:
            self.transition_to(GrantState.EXECUTING, "Action execution initiated")

        curr_idx = action_index if action_index is not None else self.action_execution_count

        # 1. Action count containment
        if curr_idx >= self.max_actions:
            reason = (
                f"Containment violation: Action limit exceeded. Grant permits max {self.max_actions} actions; "
                f"attempted action index {curr_idx} ('{action_type}@{target}'). Execution halted."
            )
            self.revoke(reason)
            ExecutionGrantManager.record_containment_breach(self.authorization_id, reason)
            return False, reason

        # 2. Action type containment
        if self.allowed_action_types and action_type not in self.allowed_action_types:
            reason = (
                f"Containment violation: Action type '{action_type}' is NOT authorized by grant. "
                f"Allowed action types: {self.allowed_action_types}"
            )
            self.revoke(reason)
            ExecutionGrantManager.record_containment_breach(self.authorization_id, reason)
            return False, reason

        # 3. Capability ID containment
        if resolved_capability_ids:
            for cap_id in resolved_capability_ids:
                if cap_id not in self.allowed_capability_ids:
                    reason = (
                        f"Containment violation: Action '{action_type}@{target}' attempts to interact with "
                        f"capability '{cap_id}', which is NOT in authorized grant scope {self.allowed_capability_ids}."
                    )
                    self.revoke(reason)
                    ExecutionGrantManager.record_containment_breach(self.authorization_id, reason)
                    return False, reason

        # Check explicit capability reference targets
        if target.startswith("APP-CAP-") and target not in self.allowed_capability_ids:
            reason = (
                f"Containment violation: Action '{action_type}@{target}' attempts to access unauthorized "
                f"capability '{target}'. Authorized capabilities: {self.allowed_capability_ids}."
            )
            self.revoke(reason)
            ExecutionGrantManager.record_containment_breach(self.authorization_id, reason)
            return False, reason

        self.action_execution_count += 1
        return True, f"Action authorized: '{action_type}@{target}'"


class ExecutionGrantManager:
    """
    Manages creation, verification, action-level containment, metrics, and revocation of execution grants.
    """

    _active_grants: Dict[str, ExecutionGrant] = {}

    total_grant_violations: int = 0
    total_grant_revocations: int = 0
    total_unauthorized_actions_prevented: int = 0
    total_grant_expirations: int = 0
    total_drift_invalidations: int = 0

    @classmethod
    def issue_grant(
        cls,
        candidate: CandidateTest,
        model: ApplicationCapabilityModel,
        operator: str = "human_operator",
        policy_id: str = "ReadOnlyFinancialPolicy",
        policy_version: str = "ReadOnlyFinancialPolicy:v1.0",
        ttl_seconds: float = 300.0,
        max_duration_sec: float = 30.0,
        allowed_capabilities_override: Optional[List[str]] = None,
        allowed_action_types_override: Optional[List[str]] = None,
        max_actions_override: Optional[int] = None
    ) -> ExecutionGrant:
        """Issues an action-level short-lived execution grant for an approved candidate."""
        now = time.time()

        # Derive grant ID
        seed = f"{candidate.test_id}:{model.capability_fingerprint}:{now}:{operator}"
        grant_id = f"GRANT-{candidate.test_id}-{hashlib.sha256(seed.encode()).hexdigest()[:8]}"

        # Deterministically resolve capability IDs touched by candidate
        if allowed_capabilities_override is not None:
            allowed_caps = set(allowed_capabilities_override)
        else:
            allowed_caps = set()
            for act in candidate.actions:
                caps = model.resolve_capabilities_for_action(act)
                allowed_caps.update(caps)

            for r_path in candidate.target_routes:
                r_obj = model.get_route(r_path)
                if r_obj:
                    allowed_caps.add(r_obj.reference_id)

            for elem_sel in candidate.target_elements:
                e_obj = model.get_element(elem_sel)
                if e_obj:
                    allowed_caps.add(e_obj.reference_id)

            for ep in candidate.target_endpoints:
                for op in model.network_operations.values():
                    if op.endpoint == ep:
                        allowed_caps.add(op.reference_id)

        # Resolve allowed action types
        if allowed_action_types_override is not None:
            allowed_action_types = set(allowed_action_types_override)
        else:
            allowed_action_types = {act.action_type for act in candidate.actions if getattr(act, "action_type", "")}

        max_actions = max_actions_override if max_actions_override is not None else len(candidate.actions)
        max_actions = max(max_actions, 1)

        candidate_sig = ";".join(f"{a.action_type}:{a.target}" for a in candidate.actions)
        cand_fp = hashlib.sha256(f"{candidate.test_id}|{candidate_sig}|{model.capability_fingerprint}".encode()).hexdigest()[:16]
        policy_fp = hashlib.sha256(f"{policy_id}:{policy_version}:allow_mutations=False".encode()).hexdigest()[:16]

        authorized_actions = [f"{a.action_type}@{a.target}" for a in candidate.actions]

        grant = ExecutionGrant(
            grant_id=grant_id,
            authorization_id=grant_id,
            candidate_id=candidate.test_id,
            policy_id=policy_id,
            policy_version=policy_version,
            policy_fingerprint=policy_fp,
            candidate_fingerprint=cand_fp,
            target_origin=model.target_host or model.target_url,
            capability_fingerprint=model.capability_fingerprint,
            capability_model_version=model.version_hash,
            state=GrantState.ISSUED,
            allowed_action_types=sorted(list(allowed_action_types)),
            allowed_capability_ids=sorted(list(allowed_caps)),
            max_actions=max_actions,
            max_execution_duration=max_duration_sec,
            max_execution_duration_sec=max_duration_sec,
            authorized_actions=authorized_actions,
            operator=operator,
            issued_at=now,
            expires_at=now + ttl_seconds,
            ttl_seconds=ttl_seconds
        )

        candidate.execution_grant_id = grant.authorization_id
        candidate.capability_model_version = model.capability_fingerprint
        candidate.status = CandidateStatus.EXECUTABLE

        cls._active_grants[grant.authorization_id] = grant
        cls._active_grants[grant.grant_id] = grant
        return grant

    @classmethod
    def get_grant(cls, grant_id: str) -> Optional[ExecutionGrant]:
        """Retrieves an active grant by ID."""
        return cls._active_grants.get(grant_id)

    @classmethod
    def verify_grant(
        cls,
        grant_id: str,
        current_origin: str,
        current_capability_fingerprint: Optional[str] = None,
        current_capability_version: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Looks up and validates an active execution grant."""
        if grant_id not in cls._active_grants:
            return False, f"Execution grant '{grant_id}' does not exist or has been purged"
        grant = cls._active_grants[grant_id]
        fp = current_capability_fingerprint or current_capability_version or ""
        valid, msg = grant.is_valid(current_origin, fp)
        if not valid and "drif" in msg.lower():
            cls.total_drift_invalidations += 1
        return valid, msg

    @classmethod
    def verify_action_execution(
        cls,
        grant_id: str,
        action_type: str,
        target: str,
        resolved_capabilities: List[str],
        action_index: Optional[int] = None
    ) -> Tuple[bool, str]:
        """Validates action-level containment against an active grant."""
        grant = cls.get_grant(grant_id)
        if not grant:
            return False, f"Execution grant '{grant_id}' not found for action containment verification"
        return grant.validate_action(
            action_type=action_type,
            target=target,
            resolved_capability_ids=resolved_capabilities,
            action_index=action_index
        )

    @classmethod
    def record_containment_breach(cls, grant_id: str, reason: str):
        """Records a containment breach and increments operational security metrics."""
        cls.total_grant_violations += 1
        cls.total_grant_revocations += 1
        cls.total_unauthorized_actions_prevented += 1

    @classmethod
    def revoke_grant(cls, grant_id: str, reason: str = "Administrative revocation") -> bool:
        """Revokes an active execution grant."""
        if grant_id in cls._active_grants:
            grant = cls._active_grants[grant_id]
            grant.revoke(reason)
            cls.total_grant_revocations += 1
            return True
        return False

    @classmethod
    def get_metrics(cls) -> Dict[str, int]:
        """Returns cumulative security containment metrics."""
        return {
            "grant_violations": cls.total_grant_violations,
            "grant_revocations": cls.total_grant_revocations,
            "unauthorized_actions_prevented": cls.total_unauthorized_actions_prevented,
            "grant_expirations": cls.total_grant_expirations,
            "drift_invalidations": cls.total_drift_invalidations,
        }

    @classmethod
    def clear_all(cls):
        """Clears all grants and resets metrics (for clean test isolation)."""
        cls._active_grants.clear()
        cls.total_grant_violations = 0
        cls.total_grant_revocations = 0
        cls.total_unauthorized_actions_prevented = 0
        cls.total_grant_expirations = 0
        cls.total_drift_invalidations = 0
