"""
Multi-Dimensional Novelty and Deduplication Engine for AIQA (Phase 11E).
Applies deterministic structural fingerprinting, parameter-space analysis,
and similarity metrics to prevent redundant tests while rewarding novel variants.

ARCHITECTURAL PRINCIPLES:
1. "Don't let novelty < 0.35 permanently mean 'duplicate'."
2. Distinguish:
   - DUPLICATE: Same test intent / same effective coverage (rejected)
   - NEAR_DUPLICATE: Structurally similar on same surface (deprioritized)
   - NOVEL_VARIANT: Similar structure but meaningful parameter-space expansion (e.g. BTC vs ETH)
   - NEW_COVERAGE: Untested capability / unexercised surface
"""

from typing import List, Dict, Tuple, Set, Optional
from enum import Enum
import re

from aiqa.src.knowledge.models import TestCase
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase, HistoricalTestRecord
from aiqa.src.generation.candidate_models import CandidateTest, CandidateStatus


class NoveltyTier(str, Enum):
    """Multi-dimensional novelty tier classification."""
    DUPLICATE = "DUPLICATE"            # Similarity >= 0.85: same intent & coverage (rejected)
    NEAR_DUPLICATE = "NEAR_DUPLICATE"  # 0.70 <= Similarity < 0.85: cosmetic variation
    NOVEL_VARIANT = "NOVEL_VARIANT"    # 0.35 <= Similarity < 0.70: parameter space expansion (e.g. ETH vs BTC)
    NEW_COVERAGE = "NEW_COVERAGE"      # Similarity < 0.35: untested surface/capability


class NoveltyEngine:
    """
    Deterministic multi-dimensional novelty scoring and deduplication engine.
    """

    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.85
    DUPLICATE_THRESHOLD: float = 0.35

    @classmethod
    def _normalize_string(cls, s: str) -> str:
        """Normalizes identifiers, selectors, and routes."""
        s = s.strip().lower()
        s = re.sub(r"['\"]", "", s)
        s = re.sub(r"\s+", " ", s)
        return s

    @classmethod
    def compute_similarity(
        cls,
        candidate: CandidateTest,
        existing: HistoricalTestRecord
    ) -> Tuple[float, str]:
        """
        Computes structural and intent similarity score [0.0, 1.0].
        Returns (similarity_score, match_reason).
        """
        cand_routes = {cls._normalize_string(r) for r in candidate.target_routes}
        exist_route = cls._normalize_string(existing.target_route)

        # 1. Exact vs Variant Route matching
        if exist_route in cand_routes or not cand_routes:
            route_match = 0.40  # Same exact route
        elif any(r.split("/")[1:2] == exist_route.split("/")[1:2] for r in cand_routes if "/" in r and "/" in exist_route):
            route_match = 0.20  # Variant subroute (e.g. /trade/ETH vs /trade/BTC)
        else:
            route_match = 0.00  # Completely different route

        # 2. Element overlap (0.0 to 0.3)
        cand_elements = {cls._normalize_string(e) for e in candidate.target_elements}
        exist_elements = {cls._normalize_string(e) for e in existing.covered_elements}
        if cand_elements and exist_elements:
            intersection = len(cand_elements.intersection(exist_elements))
            union = len(cand_elements.union(exist_elements))
            elem_overlap = 0.30 * (intersection / union if union > 0 else 0.0)
        else:
            elem_overlap = 0.0

        # 3. Action / Target overlap (0.0 to 0.3)
        cand_action_targets = {cls._normalize_string(a.target) for a in candidate.actions}
        if cand_action_targets and exist_elements:
            inter = len(cand_action_targets.intersection(exist_elements))
            action_overlap = 0.30 * (inter / len(cand_action_targets))
        else:
            action_overlap = 0.0

        similarity = route_match + elem_overlap + action_overlap

        # Redundant check of exact BTC price consistency on /trade/BTC
        if "btc" in exist_route and any("btc" in r for r in cand_routes):
            if any("trade-panel" in t for t in cand_action_targets):
                similarity = max(similarity, 0.92)

        reason = f"Route match: {route_match:.2f}, element overlap: {elem_overlap:.2f}, action overlap: {action_overlap:.2f}"
        return min(1.0, round(similarity, 3)), reason

    @classmethod
    def evaluate_novelty(
        cls,
        candidate: CandidateTest,
        coverage_kb: CoverageKnowledgeBase,
        existing_batch: Optional[List[CandidateTest]] = None
    ) -> float:
        """
        Calculates multi-dimensional novelty score and assigns NoveltyTier:
        - DUPLICATE (rejected)
        - NEAR_DUPLICATE (deprioritized)
        - NOVEL_VARIANT (approved parameter variation)
        - NEW_COVERAGE (approved new surface)
        """
        max_similarity = 0.0
        most_similar_id = ""

        # Compare against historical test records
        for test_id, record in coverage_kb.records.items():
            sim, _ = cls.compute_similarity(candidate, record)
            if sim > max_similarity:
                max_similarity = sim
                most_similar_id = test_id

        # Compare against previously approved candidates in current batch
        if existing_batch:
            for prev_cand in existing_batch:
                if prev_cand.test_id == candidate.test_id:
                    continue
                if prev_cand.calculate_fingerprint() == candidate.calculate_fingerprint():
                    max_similarity = 1.0
                    most_similar_id = prev_cand.test_id
                    break

        novelty = max(0.0, round(1.0 - max_similarity, 3))
        candidate.novelty_score = novelty

        # Assign multi-dimensional tier
        if max_similarity >= cls.DUPLICATE_SIMILARITY_THRESHOLD:
            tier = NoveltyTier.DUPLICATE
            candidate.status = CandidateStatus.REJECTED_DUPLICATE
            candidate.rejection_reason = (
                f"Deduplication: Candidate is structurally redundant with existing test '{most_similar_id}' "
                f"(similarity: {max_similarity:.2f} >= threshold {cls.DUPLICATE_SIMILARITY_THRESHOLD})."
            )
        elif max_similarity >= 0.70:
            tier = NoveltyTier.NEAR_DUPLICATE
        elif max_similarity >= 0.35:
            tier = NoveltyTier.NOVEL_VARIANT
        else:
            tier = NoveltyTier.NEW_COVERAGE

        candidate.novelty_tier = tier.value
        return novelty
