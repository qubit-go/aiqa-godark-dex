"""
Candidate Test Ranker and Policy Gate for AIQA (Phase 11F).
Evaluates candidate value scores and enforces the Policy Gate lifecycle:
GENERATED -> VALIDATED -> POLICY_APPROVED -> EXECUTABLE.

ARCHITECTURAL PRINCIPLES:
1. "AI-generated ≠ AI-authorized."
2. "AI may propose tests, but policy—not AI—authorizes execution."
3. Value and priority scores are calculated deterministically by Python, not guessed by an LLM.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
import time

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase
from aiqa.src.generation.candidate_models import CandidateTest, CandidateStatus, BusinessRelevance
from aiqa.src.generation.test_compiler import TestCompiler
from aiqa.src.generation.novelty_engine import NoveltyEngine


@dataclass
class CandidatePlanningReport:
    """Consolidated report summarizing candidate generation, gating, and ranking."""
    total_generated: int = 0
    policy_approved: List[CandidateTest] = field(default_factory=list)
    duplicates_removed: List[CandidateTest] = field(default_factory=list)
    unsafe_rejected: List[CandidateTest] = field(default_factory=list)
    malformed_rejected: List[CandidateTest] = field(default_factory=list)
    generated_at: float = field(default_factory=time.time)

    @property
    def ranked_candidates(self) -> List[CandidateTest]:
        return self.policy_approved

    @property
    def rejected(self) -> List[CandidateTest]:
        return self.duplicates_removed + self.unsafe_rejected + self.malformed_rejected

    def render_terminal_card(self) -> str:
        """Renders executive candidate planning card in box formatting."""
        w = 68
        lines = [
            "┌" + "─" * (w - 2) + "┐",
            "│" + " AIQA CANDIDATE TEST PLANNING REPORT (PHASE 11) ".center(w - 2) + "│",
            "├" + "─" * (w - 2) + "┤",
            f"│  Candidates Generated:       {self.total_generated:<39}│",
            f"│  Duplicates Removed:          {len(self.duplicates_removed):<39}│",
            f"│  Unsafe Candidates Rejected:  {len(self.unsafe_rejected):<39}│",
            f"│  Malformed Candidates:        {len(self.malformed_rejected):<39}│",
            f"│  Policy-Approved Ranked:      {len(self.policy_approved):<39}│",
            "├" + "─" * (w - 2) + "┤",
            "│" + " RANKED POLICY-APPROVED CANDIDATES ".center(w - 2) + "│",
            "├" + "─" * (w - 2) + "┤"
        ]

        if not self.policy_approved:
            lines.append("│  (No candidates approved by active safety policy)" + " " * 19 + "│")
        else:
            for idx, c in enumerate(self.policy_approved, 1):
                p_score = f"{c.priority_score:.3f}" if c.priority_score is not None else "N/A"
                nov_tier = c.novelty_tier or "NOVEL"
                risk_str = (c.computed_risk_class or c.risk_class).value
                lines.append(f"│  #{idx:<2} [{p_score}] {c.test_id:<28} {risk_str:<10} [{nov_tier:<13}]│")
                lines.append(f"│      Title: {c.title[:55]:<57}│")
                if c.evidence_refs:
                    refs_str = ", ".join(f"[{r}]" for r in c.evidence_refs[:3])
                    lines.append(f"│      Refs:  {refs_str[:55]:<57}│")
                lines.append("│" + " " * (w - 2) + "│")

        lines.append("├" + "─" * (w - 2) + "┤")
        lines.append("│" + " POLICY-REJECTED CANDIDATES (SAFETY & DEDUP EXPLANATIONS) ".center(w - 2) + "│")
        lines.append("├" + "─" * (w - 2) + "┤")

        rejected_all = self.unsafe_rejected + self.duplicates_removed + self.malformed_rejected
        if not rejected_all:
            lines.append("│  (Zero rejected candidates)" + " " * 40 + "│")
        else:
            for r in rejected_all:
                lines.append(f"│  ✗ [{r.status.value}] {r.test_id:<45}│")
                reason = r.rejection_reason or "Policy rejection"
                # Wrap reason lines
                wrapped = [reason[i:i + 60] for i in range(0, len(reason), 60)]
                for wr in wrapped:
                    lines.append(f"│    Reason: {wr:<58}│")
                lines.append("│" + " " * (w - 2) + "│")

        lines.append("└" + "─" * (w - 2) + "┘")
        return "\n".join(lines)


class CandidateRanker:
    """
    Evaluates candidate value scores and enforces the Policy Gate.
    """

    RELEVANCE_WEIGHTS = {
        BusinessRelevance.HIGH: 1.0,
        BusinessRelevance.MEDIUM: 0.75,
        BusinessRelevance.LOW: 0.5
    }

    RISK_PENALTIES = {
        SafetyClass.READ_ONLY: 1.0,
        SafetyClass.POTENTIALLY_MUTATING: 2.5,
        SafetyClass.FORBIDDEN: 10.0
    }

    @classmethod
    def calculate_priority_score(
        cls,
        candidate: CandidateTest,
        coverage_kb: CoverageKnowledgeBase,
        model: ApplicationCapabilityModel
    ) -> float:
        """
        Calculates balanced candidate priority score in Python:
        Priority = (coverage_gap_weight * failure_weight * relevance_weight * (1.0 + novelty * 0.5)) / risk_penalty
        Guarantees novelty acts as a bounded bonus and never overpowers historical risk.
        """
        # 1. Coverage Gap weight
        gaps = coverage_kb.identify_coverage_gaps(model)
        gap_targets = {g.target_identifier for g in gaps}
        is_gap = any(r in gap_targets for r in candidate.target_routes) or any(e in gap_targets for e in candidate.target_endpoints)
        coverage_gap_weight = 1.25 if is_gap else 0.8

        # 2. Historical failure weight
        fail_rate = 0.0
        for r in candidate.target_routes:
            fail_rate = max(fail_rate, coverage_kb.get_historical_failure_rate(r))
        failure_weight = 1.0 + (fail_rate * 0.5)

        # 3. Business relevance weight
        relevance_weight = cls.RELEVANCE_WEIGHTS.get(candidate.business_relevance, 0.75)

        # 4. Novelty score bounded bonus (1.0 to 1.5)
        novelty = candidate.novelty_score if candidate.novelty_score is not None else 0.5
        novelty_bonus = 1.0 + (novelty * 0.5)

        # 5. Risk penalty based on ComputedRiskClass
        risk_class = candidate.computed_risk_class or candidate.risk_class
        risk_penalty = cls.RISK_PENALTIES.get(risk_class, 1.0)

        raw_score = (coverage_gap_weight * failure_weight * relevance_weight * novelty_bonus) / risk_penalty
        return round(raw_score, 3)

    @classmethod
    def rank_and_gate_candidates(
        cls,
        candidates: List[CandidateTest],
        model: ApplicationCapabilityModel,
        coverage_kb: CoverageKnowledgeBase,
        safety_mode: str = "READ_ONLY"
    ) -> CandidatePlanningReport:
        """
        Processes candidate batch through the complete lifecycle:
        1. TestCompiler validation (Schema, Capability, Safety, ComputedRisk)
        2. Multi-Dimensional NoveltyEngine tiering
        3. Python priority scoring
        4. Promotion to POLICY_APPROVED
        """
        report = CandidatePlanningReport(total_generated=len(candidates))

        for cand in candidates:
            # 1. Compile candidate (Schema, Capability, Safety)
            comp_res = TestCompiler.compile(cand, model, safety_mode=safety_mode)
            if not comp_res.success:
                if comp_res.status == CandidateStatus.REJECTED_UNSAFE:
                    report.unsafe_rejected.append(cand)
                else:
                    report.malformed_rejected.append(cand)
                continue

            # 2. Multi-Dimensional Novelty evaluation
            NoveltyEngine.evaluate_novelty(cand, coverage_kb, report.policy_approved)
            if cand.status == CandidateStatus.REJECTED_DUPLICATE:
                report.duplicates_removed.append(cand)
                continue

            # 3. Calculate Deterministic Priority Score
            score = cls.calculate_priority_score(cand, coverage_kb, model)
            cand.priority_score = score
            cand.status = CandidateStatus.POLICY_APPROVED

            report.policy_approved.append(cand)

        # Sort policy-approved candidates by priority score descending
        report.policy_approved.sort(key=lambda c: c.priority_score or 0.0, reverse=True)
        return report

    @classmethod
    def authorize_for_execution(
        cls,
        candidate: CandidateTest,
        model: Optional[ApplicationCapabilityModel] = None,
        human_approved: bool = True,
        operator: str = "human_operator",
        ttl_seconds: float = 300.0
    ) -> Tuple[bool, Optional[str]]:
        """
        Transitions candidate from POLICY_APPROVED to EXECUTABLE by issuing a short-lived ExecutionGrant.
        Enforces: AI-generated ≠ AI-authorized.
        """
        if candidate.status != CandidateStatus.POLICY_APPROVED:
            return False, None
        if not human_approved:
            return False, None

        if model:
            from aiqa.src.generation.execution_grant import ExecutionGrantManager
            grant = ExecutionGrantManager.issue_grant(
                candidate=candidate,
                model=model,
                operator=operator,
                ttl_seconds=ttl_seconds
            )
            return True, grant.grant_id

        candidate.status = CandidateStatus.EXECUTABLE
        return True, None
