"""
Deterministic Regression Memory & Temporal Semantics for AIQA (Phase 12C.4).

Guarantees:
1. "Last-Known-Good and First-Failure tracking across continuous regression cycles."
2. "Distinguishes TRANSIENT_ANOMALY (single failure followed by recovery) from PERSISTENT_REGRESSION (>= threshold)."
3. "Tracks REGRESSION_RECOVERED when passing deterministic evidence confirms restoration."
4. "The LLM cannot determine persistence or declare a milestone recovered; code determines state."
"""

from typing import Dict, List, Optional, Any, Tuple
import time

from aiqa.src.ledger.models import (
    RegressionRecord, RegressionState, PersistenceStatus, DriftClassification,
    BehaviorComparison, BehaviorLedgerEntry
)


class RegressionMemory:
    """
    Maintains temporal sequence history and lifecycle classifications for regressions.
    Separates point-in-time DriftClassification from historical RegressionState.
    """

    def __init__(self, persistence_threshold_cycles: int = 2):
        self.persistence_threshold = persistence_threshold_cycles
        self.records: Dict[str, RegressionRecord] = {}  # keyed by regression_id or milestone_id
        self.active_failures: Dict[str, str] = {}       # milestone_id -> active regression_id
        self.history: List[RegressionRecord] = []

    def record_observation(
        self,
        milestone_id: str,
        cycle_index: int,
        comparison: BehaviorComparison,
        entry: BehaviorLedgerEntry
    ) -> Tuple[bool, bool, Optional[RegressionRecord]]:
        """
        Processes a comparison observation for a milestone:
        Returns: (is_regression, is_recovered, record)
        """
        now = time.time()

        if comparison.is_regression:
            if milestone_id in self.active_failures:
                # Existing failure sequence continuing
                reg_id = self.active_failures[milestone_id]
                rec = self.records[reg_id]
                rec.consecutive_failure_count += 1
                rec.last_observed_cycle = cycle_index
                rec.current_evidence_fingerprint = comparison.current_fingerprint
                rec.detection_latency_cycles = max(0, cycle_index - rec.first_failure_cycle)
                for eid in comparison.evidence_ids:
                    if eid not in rec.supporting_evidence_ids:
                        rec.supporting_evidence_ids.append(eid)

                if rec.consecutive_failure_count >= self.persistence_threshold:
                    rec.regression_state = RegressionState.PERSISTENT
                    rec.persistence_status = RegressionState.PERSISTENT

                return True, False, rec
            else:
                # New regression sequence initiated
                reg_id = f"REG-{milestone_id}-{cycle_index}"
                rec = RegressionRecord(
                    regression_id=reg_id,
                    milestone_id=milestone_id,
                    objective_id=entry.objective_id,
                    capability_id=entry.capability_id,
                    surface=entry.surface,
                    last_known_good_cycle=entry.last_verified_cycle,
                    first_failure_cycle=cycle_index,
                    last_observed_cycle=cycle_index,
                    consecutive_failure_count=1,
                    previous_evidence_fingerprint=entry.evidence_fingerprint,
                    current_evidence_fingerprint=comparison.current_fingerprint,
                    drift_classification=comparison.drift_classification,
                    regression_state=RegressionState.UNCONFIRMED,
                    persistence_status=RegressionState.UNCONFIRMED,
                    detection_latency_cycles=0,
                    supporting_evidence_ids=list(comparison.evidence_ids),
                    detected_at=now
                )
                self.records[reg_id] = rec
                self.active_failures[milestone_id] = reg_id
                self.history.append(rec)
                return True, False, rec
        else:
            # Current observation PASSED or exhibited non-regressive drift
            if milestone_id in self.active_failures:
                # Milestone has recovered!
                reg_id = self.active_failures.pop(milestone_id)
                rec = self.records[reg_id]
                rec.recovered_at = now
                rec.recovery_latency_cycles = max(0, cycle_index - rec.first_failure_cycle)

                if rec.consecutive_failure_count == 1:
                    rec.regression_state = RegressionState.TRANSIENT
                    rec.persistence_status = RegressionState.TRANSIENT
                else:
                    rec.regression_state = RegressionState.RECOVERED
                    rec.persistence_status = RegressionState.RECOVERED

                return False, True, rec

            return False, False, None

    def get_active_regressions(self) -> List[RegressionRecord]:
        """Returns all currently active (unrecovered) regression records."""
        return [self.records[reg_id] for reg_id in self.active_failures.values()]

    def get_persistent_regressions(self) -> List[RegressionRecord]:
        """Returns all currently active persistent regressions."""
        return [
            self.records[reg_id] for reg_id in self.active_failures.values()
            if self.records[reg_id].regression_state == RegressionState.PERSISTENT
        ]

    def get_transient_anomalies(self) -> List[RegressionRecord]:
        """Returns all historical transient anomalies."""
        return [r for r in self.history if r.regression_state in (RegressionState.TRANSIENT, "TRANSIENT_ANOMALY")]

    def get_recovered_regressions(self) -> List[RegressionRecord]:
        """Returns all historical recovered regressions."""
        return [r for r in self.history if r.regression_state == RegressionState.RECOVERED]

    def clear(self):
        """Clears memory state (for test cleanup)."""
        self.records.clear()
        self.active_failures.clear()
        self.history.clear()
