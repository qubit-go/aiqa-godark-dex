"""
Evidence Normalizer for AIQA.
Normalizes diverse wire protocols, error codes, and responses into canonical structures.
"""

from typing import Dict, Any
from aiqa.src.knowledge.models import Evidence


class EvidenceNormalizer:
    """Standardizes heterogeneous evidence into uniform contracts."""

    @classmethod
    def normalize(cls, raw: Dict[str, Any]) -> Evidence:
        """Coerces arbitrary runner output dictionary into canonical Evidence."""
        return Evidence(
            request=raw.get("request", {}),
            response=raw.get("response", {}),
            logs=raw.get("logs", []),
            traces=raw.get("traces", []),
            state_diff=raw.get("state_diff", {}),
            screenshots=raw.get("screenshots", []),
            execution_time_ms=raw.get("execution_time_ms", 0.0)
        )
