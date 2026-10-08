"""
Evidence Collector and Observability for AIQA.
Aggregates execution evidence from runners, logs, and traces.
"""

from typing import Dict, Any, List
from aiqa.src.knowledge.models import Evidence


class EvidenceCollector:
    """Collects and standardizes test execution evidence."""

    def __init__(self):
        self.evidence_log: List[Evidence] = []

    def record(self, evidence: Evidence) -> Evidence:
        """Records an execution evidence item into history."""
        self.evidence_log.append(evidence)
        return evidence

    def get_summary(self) -> Dict[str, Any]:
        """Calculates aggregate statistics over collected evidence."""
        total = len(self.evidence_log)
        total_time = sum(e.execution_time_ms for e in self.evidence_log)
        avg_time = (total_time / total) if total > 0 else 0.0

        return {
            "total_evidence_collected": total,
            "total_execution_time_ms": round(total_time, 2),
            "avg_execution_time_ms": round(avg_time, 2)
        }
