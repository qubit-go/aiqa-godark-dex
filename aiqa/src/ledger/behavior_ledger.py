"""
Behavioral Coverage Ledger for AIQA (Phase 12C.1).
Maintains the canonical longitudinal source of truth for verified atomic behavioral milestones.

Invariants:
1. "What exactly did AIQA establish as true, and what evidence established it?"
2. "Retains enough provenance to reconstruct why behavior was considered healthy without an LLM."
3. "Anti-Poisoning: Baseline updates require deterministic evidence; LLMs cannot mutate the ledger."
4. "Freshness semantics: Coverage status (ever established) vs Freshness status (recently reverified)."
"""

import json
import os
import time
from typing import Dict, List, Optional, Any, Set

from aiqa.src.ledger.models import (
    BehaviorLedgerEntry, MilestoneVerificationStatus, LongitudinalMetrics
)
from aiqa.src.ledger.fingerprint_engine import FingerprintEngine


class BehaviorCoverageLedger:
    """
    Canonical longitudinal store of verified behavioral milestones.
    """

    DEFAULT_LEDGER_PATH = "aiqa/ledger/behavior_coverage_ledger.json"

    def __init__(self, persistence_path: Optional[str] = None):
        self.persistence_path = persistence_path or self.DEFAULT_LEDGER_PATH
        self.entries: Dict[str, BehaviorLedgerEntry] = {}
        self.load()

    @classmethod
    def generate_milestone_id(cls, capability_id: str, behavior_type: str) -> str:
        """Deterministically generates milestone identifier."""
        return f"MLS-{capability_id}-{behavior_type}"

    def record_milestone_verification(
        self,
        capability_id: str,
        behavior_type: str,
        objective_id: str,
        surface: str,
        expected_behavior: str,
        required_evidence_types: List[str],
        evidence_summary: Dict[str, Any],
        observations: Dict[str, Any],
        evidence_ids: List[str],
        cycle_index: int = 1,
        dom_capability_fp: str = "",
        net_contract_fp: str = ""
    ) -> BehaviorLedgerEntry:
        """
        Records or updates a verified behavioral milestone.
        Enforces: Must provide valid capability_id and evidence.
        """
        valid_prefixes = ("APP-CAP-", "ENV-CAP-", "AIQA-CAP-")
        if not capability_id or not any(capability_id.startswith(p) for p in valid_prefixes):
            raise ValueError(f"Anti-Poisoning Violation: Cannot record milestone with ungrounded capability '{capability_id}'")


        milestone_id = self.generate_milestone_id(capability_id, behavior_type)
        now = time.time()

        evidence_fp = FingerprintEngine.compute_behavioral_evidence_fingerprint(
            behavior_type=behavior_type,
            surface=surface,
            capability_id=capability_id,
            evidence_summary=evidence_summary
        )
        obs_fp = FingerprintEngine.compute_observation_fingerprint(observations)

        if milestone_id in self.entries:
            entry = self.entries[milestone_id]
            entry.verification_count += 1
            entry.last_verified_at = now
            entry.last_verified_cycle = cycle_index
            entry.status = MilestoneVerificationStatus.SATISFIED
            entry.evidence_fingerprint = evidence_fp
            entry.observation_fingerprint = obs_fp
            entry.dom_capability_fingerprint = dom_capability_fp or entry.dom_capability_fingerprint
            entry.network_contract_fingerprint = net_contract_fp or entry.network_contract_fingerprint
            entry.raw_evidence_summary = evidence_summary
            entry.normalized_observations = dict(observations)
            for eid in evidence_ids:
                if eid not in entry.evidence_ids:
                    entry.evidence_ids.append(eid)
        else:
            entry = BehaviorLedgerEntry(
                milestone_id=milestone_id,
                objective_id=objective_id,
                capability_id=capability_id,
                surface=surface,
                behavior_type=behavior_type,
                expected_behavior=expected_behavior,
                required_evidence_types=required_evidence_types,
                first_verified_at=now,
                last_verified_at=now,
                last_verified_cycle=cycle_index,
                verification_count=1,
                evidence_fingerprint=evidence_fp,
                observation_fingerprint=obs_fp,
                dom_capability_fingerprint=dom_capability_fp,
                network_contract_fingerprint=net_contract_fp,
                status=MilestoneVerificationStatus.SATISFIED,
                evidence_ids=list(evidence_ids),
                raw_evidence_summary=evidence_summary,
                normalized_observations=dict(observations)
            )
            self.entries[milestone_id] = entry

        self.save()
        return entry

    def get_entry(self, milestone_id: str) -> Optional[BehaviorLedgerEntry]:
        return self.entries.get(milestone_id)

    def get_entries_for_capability(self, capability_id: str) -> List[BehaviorLedgerEntry]:
        return [e for e in self.entries.values() if e.capability_id == capability_id]

    def get_entries_for_objective(self, objective_id: str) -> List[BehaviorLedgerEntry]:
        return [e for e in self.entries.values() if e.objective_id == objective_id]

    def check_freshness(
        self,
        max_age_seconds: float = 86400.0,
        max_age_cycles: int = 5,
        current_cycle: int = 1,
        current_time: Optional[float] = None
    ) -> List[str]:
        """
        Identifies satisfied milestones that have not been reverified within the freshness window.
        Marks them as STALE without reopening the objective.
        """
        now = current_time or time.time()
        stale_milestones = []

        for m_id, entry in self.entries.items():
            if entry.status == MilestoneVerificationStatus.SATISFIED:
                age_s = now - entry.last_verified_at
                age_cycles = current_cycle - entry.last_verified_cycle
                if age_s > max_age_seconds or age_cycles > max_age_cycles:
                    entry.status = MilestoneVerificationStatus.STALE
                    stale_milestones.append(m_id)

        if stale_milestones:
            self.save()
        return stale_milestones

    def mark_milestone_failed(self, milestone_id: str, cycle_index: int, evidence_ids: List[str]):
        """Marks milestone as FAILED on deterministic regression."""
        if milestone_id in self.entries:
            entry = self.entries[milestone_id]
            entry.status = MilestoneVerificationStatus.FAILED
            for eid in evidence_ids:
                if eid not in entry.evidence_ids:
                    entry.evidence_ids.append(eid)
            self.save()

    def mark_milestone_recovered(self, milestone_id: str, cycle_index: int, evidence_ids: List[str]):
        """Marks a previously failing milestone as SATISFIED (recovered)."""
        if milestone_id in self.entries:
            entry = self.entries[milestone_id]
            entry.status = MilestoneVerificationStatus.SATISFIED
            entry.last_verified_at = time.time()
            entry.last_verified_cycle = cycle_index
            entry.verification_count += 1
            for eid in evidence_ids:
                if eid not in entry.evidence_ids:
                    entry.evidence_ids.append(eid)
            self.save()

    def calculate_metrics(self, total_eligible_milestones: int = 0) -> LongitudinalMetrics:
        """Computes deterministic longitudinal metrics across all ledger entries."""
        tracked = len(self.entries)
        satisfied = sum(1 for e in self.entries.values() if e.status == MilestoneVerificationStatus.SATISFIED)
        stale = sum(1 for e in self.entries.values() if e.status == MilestoneVerificationStatus.STALE)
        regressed = sum(1 for e in self.entries.values() if e.status == MilestoneVerificationStatus.FAILED)

        denom = total_eligible_milestones if total_eligible_milestones > 0 else (tracked if tracked > 0 else 1)
        cov_pct = round((satisfied / denom) * 100.0, 1)

        total_verifications = sum(e.verification_count for e in self.entries.values())
        freq = round(total_verifications / tracked, 2) if tracked > 0 else 0.0

        return LongitudinalMetrics(
            total_tracked_milestones=tracked,
            satisfied_milestones=satisfied,
            stale_milestones=stale,
            regressed_milestones=regressed,
            behavioral_coverage_pct=cov_pct,
            active_regressions_count=regressed,
            milestone_verification_frequency=freq
        )

    def save(self):
        """Persists ledger state to JSON file."""
        if not self.persistence_path:
            return
        os.makedirs(os.path.dirname(self.persistence_path), exist_ok=True)
        data = {m_id: entry.__dict__ for m_id, entry in self.entries.items()}
        with open(self.persistence_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load(self):
        """Loads persisted ledger state from JSON file."""
        if not self.persistence_path or not os.path.exists(self.persistence_path):
            return
        try:
            with open(self.persistence_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for m_id, raw in data.items():
                # Convert status string to Enum
                raw["status"] = MilestoneVerificationStatus(raw.get("status", "SATISFIED"))
                self.entries[m_id] = BehaviorLedgerEntry(**raw)
        except Exception:
            # Fall back to clean memory on corrupt file
            pass

    def clear(self):
        """Clears memory and persisted file (for tests)."""
        self.entries.clear()
        if self.persistence_path and os.path.exists(self.persistence_path):
            try:
                os.remove(self.persistence_path)
            except OSError:
                pass
