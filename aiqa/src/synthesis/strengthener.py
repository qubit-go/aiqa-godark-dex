"""
Test Strengthening Engine for AIQA (Phase 12E).
Implements the architectural principle:
"Reuse and strengthen existing tests before generating new ones."
Prevents test suite explosion by enriching existing tests with missing
evidence requirements (e.g. adding wire verification) rather than duplicating tests.
"""

from typing import Dict, List, Optional, Any, Set
import time

from aiqa.src.synthesis.models import BehavioralTest, TestFamily, BehavioralTestStatus
from aiqa.src.generation.candidate_models import CandidateAssertion
from aiqa.src.knowledge.models import TestAction


class TestStrengthener:
    """
    Enriches existing behavioral tests with additional evidence requirements,
    actions, or assertions without creating duplicate tests.
    """

    @classmethod
    def can_strengthen(
        cls,
        existing_test: BehavioralTest,
        target_behavior: str,
        needed_evidence: List[str]
    ) -> bool:
        """
        Determines if an existing test is an appropriate base to be strengthened
        for a new behavior milestone on the same surface.
        """
        # Active or validated tests on the same surface can be strengthened
        if existing_test.status not in (BehavioralTestStatus.ACTIVE, BehavioralTestStatus.VALIDATED):
            return False

        # If it already has this exact behavior, no strengthening needed
        if target_behavior in existing_test.target_behaviors and all(e in existing_test.required_evidence_types for e in needed_evidence):
            return False

        return True

    @classmethod
    def strengthen_test(
        cls,
        test: BehavioralTest,
        new_behavior: str,
        additional_evidence: List[str],
        additional_actions: Optional[List[TestAction]] = None,
        additional_assertions: Optional[List[CandidateAssertion]] = None,
        rationale: str = ""
    ) -> BehavioralTest:
        """
        Strengthens an existing test in place.
        Adds target behavior, evidence requirements, assertions, and updates history.
        """
        original_fp = test.test_fingerprint

        # 1. Add behavior
        if new_behavior not in test.target_behaviors:
            test.target_behaviors.append(new_behavior)

        # 2. Add required evidence types
        for ev in additional_evidence:
            if ev not in test.required_evidence_types:
                test.required_evidence_types.append(ev)

        # 3. Add actions if provided
        if additional_actions:
            for act in additional_actions:
                test.actions.append(act)

        # 4. Add assertions if provided
        if additional_assertions:
            for ass in additional_assertions:
                if not any(a.assertion_id == ass.assertion_id for a in test.assertions):
                    test.assertions.append(ass)

        # 5. Update metadata
        test.is_strengthened = True
        if not test.strengthened_from_id:
            test.strengthened_from_id = test.test_id

        history_entry = (
            f"Cycle strengthening: Added behavior '{new_behavior}' with evidence {additional_evidence}. "
            f"Rationale: {rationale or 'Enriched existing test to avoid duplication'}. Prev FP: {original_fp[:8]}"
        )
        test.strengthening_history.append(history_entry)
        test.updated_at = time.time()

        # 6. Recompute fingerprint
        test.test_fingerprint = test.compute_fingerprint()
        return test
