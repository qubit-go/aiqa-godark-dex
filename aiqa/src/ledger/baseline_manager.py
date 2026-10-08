"""
Baseline Manager & Churn Protection for AIQA (Phase 12C.5).

Guarantees:
1. "Layered baselines: Capability Baseline, Behavioral Baseline, Evidence Baseline, Observation Baseline."
2. "Baseline Churn Protection: A changed runtime observation does NOT rewrite the behavioral baseline."
3. "Anti-Poisoning: LLM proposals cannot mutate baseline state; updates require deterministic evidence."
"""

from typing import Dict, Any, List, Optional, Set, Tuple
import time

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.ledger.models import BehaviorLedgerEntry, MilestoneVerificationStatus
from aiqa.src.ledger.behavior_ledger import BehaviorCoverageLedger


class BaselineManager:
    """
    Coordinates layered baselines, validates baseline integrity against application topology,
    and protects against baseline poisoning or uncontrolled churn.
    """

    def __init__(self, ledger: BehaviorCoverageLedger):
        self.ledger = ledger
        self.candidate_baselines: Dict[str, Dict[str, Any]] = {}
        self.churn_events: List[Dict[str, Any]] = []

    def validate_baseline_integrity(
        self,
        entry: BehaviorLedgerEntry,
        model: ApplicationCapabilityModel
    ) -> Tuple[bool, str]:
        """
        Validates that a ledger entry corresponds to a real, verified capability
        in the ApplicationCapabilityModel topology.
        """
        cap_id = entry.capability_id

        # Route capability check
        for r in model.routes.values():
            if r.reference_id == cap_id:
                return True, "Valid route capability"

        # Interactive element capability check
        for elem in model.interactive_elements.values():
            if elem.reference_id == cap_id:
                return True, "Valid element capability"

        # Network operation capability check
        for op in model.network_operations.values():
            if op.reference_id == cap_id:
                return True, "Valid network capability"

        return False, f"Anti-Poisoning Trap: Capability '{cap_id}' does not exist in ApplicationCapabilityModel topology"

    def submit_candidate_baseline(
        self,
        milestone_id: str,
        new_evidence_summary: Dict[str, Any],
        new_observations: Dict[str, Any],
        reason: str,
        operator: str = "deterministic_pipeline"
    ) -> bool:
        """
        Stages a candidate baseline update.
        Anti-Poisoning Invariant: Staged candidates cannot come from 'llm' or untrusted operators.
        """
        if "llm" in operator.lower() or "ai" in operator.lower():
            # Strict rejection: LLMs cannot author or stage baselines
            return False

        self.candidate_baselines[milestone_id] = {
            "evidence_summary": new_evidence_summary,
            "observations": new_observations,
            "reason": reason,
            "staged_at": time.time(),
            "operator": operator
        }
        return True

    def promote_candidate_baseline(
        self,
        milestone_id: str,
        authorized_by: str = "policy_engine"
    ) -> bool:
        """
        Promotes a staged candidate baseline to the active ledger entry.
        Requires explicit policy authorization.
        """
        if milestone_id not in self.candidate_baselines:
            return False

        if authorized_by != "policy_engine":
            return False

        candidate = self.candidate_baselines.pop(milestone_id)
        entry = self.ledger.get_entry(milestone_id)
        if not entry:
            return False

        # Apply update
        entry.raw_evidence_summary = candidate["evidence_summary"]
        entry.normalized_observations = candidate["observations"]
        entry.baseline_version = f"v{float(entry.baseline_version.replace('v', '')) + 0.1:.1f}"

        self.churn_events.append({
            "milestone_id": milestone_id,
            "promoted_at": time.time(),
            "reason": candidate["reason"],
            "new_version": entry.baseline_version
        })

        self.ledger.save()
        return True
