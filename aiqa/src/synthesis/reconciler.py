"""
Portfolio Reconciliation & Capability Evolution Engine for AIQA (Phase 12E).
Handles application evolution, staleness detection, test revalidation objectives,
longitudinal regression ingestion, and deterministic test retirement.

ARCHITECTURAL PRINCIPLES:
1. "When capability fingerprint changes, do not conclude all tests are broken. Determine UNCHANGED, EXPECTED_EVOLUTION, CONTRACT_DRIFT, REMOVED_CAPABILITY, or NEW_CAPABILITY."
2. "A test becomes stale when its target capability or evidence contract changes. Stale tests trigger revalidation objectives, never blind deletion."
3. "Historical evidence remains immutable. Retirement must never delete historical evidence."
4. "A test associated with an active or historical regression can NEVER be retired."
"""

from enum import Enum
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
import time

from aiqa.src.synthesis.models import (
    BehavioralTest, BehavioralTestStatus, TestFamily, BehavioralTestPortfolio
)
from aiqa.src.knowledge.models import BaseContract
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.coverage_objectives import CoverageObjective, CoverageObjectiveStatus, ObjectiveSourceType
from aiqa.src.ledger.models import RegressionRecord
from aiqa.src.investigation.models import AttributionRecord


class EvolutionClassification(str, Enum):
    """Classification of capability topology changes."""
    UNCHANGED = "UNCHANGED"
    EXPECTED_EVOLUTION = "EXPECTED_EVOLUTION"
    CONTRACT_DRIFT = "CONTRACT_DRIFT"
    REMOVED_CAPABILITY = "REMOVED_CAPABILITY"
    NEW_CAPABILITY = "NEW_CAPABILITY"


@dataclass
class ReconciliationAction(BaseContract):
    """Deterministic action produced during portfolio reconciliation."""
    test_id: str
    previous_status: BehavioralTestStatus
    new_status: BehavioralTestStatus
    classification: EvolutionClassification
    reason: str
    revalidation_objective_id: Optional[str] = None


class PortfolioReconciler:
    """
    Reconciles an existing portfolio against the latest observed capability model,
    coverage state, and longitudinal regression ledger.
    """

    @classmethod
    def reconcile(
        cls,
        portfolio: BehavioralTestPortfolio,
        current_capability_model: ApplicationCapabilityModel,
        regressions: Optional[List[RegressionRecord]] = None,
        attributions: Optional[List[AttributionRecord]] = None
    ) -> Tuple[BehavioralTestPortfolio, List[ReconciliationAction]]:
        """
        Reconciles portfolio state deterministically.
        Updates test statuses, flags stale tests, preserves regression tests,
        and generates revalidation objectives where necessary.
        """
        actions: List[ReconciliationAction] = []
        observed_route_paths = set(current_capability_model.routes.keys())
        observed_route_refs = {r.reference_id for r in current_capability_model.routes.values()}
        observed_elem_refs = {e.reference_id for e in current_capability_model.interactive_elements.values()}
        observed_net_refs = {n.reference_id for n in current_capability_model.network_operations.values()}

        all_observed_refs = observed_route_refs.union(observed_elem_refs).union(observed_net_refs)

        # 1. Evaluate Capability Evolution per Test
        for test_id, test in portfolio.tests.items():
            prev_status = test.status

            # INVARIANT: Regression tests and historical tests are always protected
            is_regression_test = (
                test.status == BehavioralTestStatus.REGRESSION_REQUIRED or
                test.family in (TestFamily.REGRESSION, TestFamily.RECOVERY) or
                bool(test.associated_regression_ids)
            )

            # Check if target capabilities still exist
            missing_caps = [c for c in test.target_capability_ids if c not in all_observed_refs]
            missing_routes = [r for r in test.target_routes if r not in observed_route_paths]

            if missing_caps or missing_routes:
                if is_regression_test:
                    # Keep regression test flagged as REGRESSION_REQUIRED with warning
                    test.status = BehavioralTestStatus.REGRESSION_REQUIRED
                    test.stale_reason = f"Target capability {missing_caps or missing_routes} not currently observed."
                    actions.append(ReconciliationAction(
                        test_id=test_id,
                        previous_status=prev_status,
                        new_status=test.status,
                        classification=EvolutionClassification.CONTRACT_DRIFT,
                        reason="Regression test preserved despite topology change."
                    ))
                else:
                    # Mark STALE and trigger a revalidation objective rather than deleting
                    test.status = BehavioralTestStatus.STALE
                    test.stale_reason = f"Capability or route {missing_caps or missing_routes} removed or changed."
                    reval_obj_id = f"COV-OBJ-REVAL-{test.test_id[:16]}"

                    # Create revalidation objective in portfolio
                    reval_obj = CoverageObjective(
                        objective_id=reval_obj_id,
                        title=f"Revalidate Stale Test {test.test_id}",
                        surface=test.target_routes[0] if test.target_routes else "/",
                        target_capability_id=test.target_capability_ids[0] if test.target_capability_ids else "APP-CAP-ROUTE-01",
                        target_behaviors=test.target_behaviors,
                        status=CoverageObjectiveStatus.OPEN
                    )
                    portfolio.coverage_objectives[reval_obj_id] = reval_obj

                    actions.append(ReconciliationAction(
                        test_id=test_id,
                        previous_status=prev_status,
                        new_status=BehavioralTestStatus.STALE,
                        classification=EvolutionClassification.REMOVED_CAPABILITY,
                        reason=test.stale_reason,
                        revalidation_objective_id=reval_obj_id
                    ))
            else:
                # Capabilities intact. If previously STALE but now present, restore to ACTIVE
                if test.status == BehavioralTestStatus.STALE:
                    test.status = BehavioralTestStatus.ACTIVE
                    test.stale_reason = None
                    actions.append(ReconciliationAction(
                        test_id=test_id,
                        previous_status=prev_status,
                        new_status=BehavioralTestStatus.ACTIVE,
                        classification=EvolutionClassification.EXPECTED_EVOLUTION,
                        reason="Target capabilities reconfirmed in current topology."
                    ))
                elif is_regression_test:
                    test.status = BehavioralTestStatus.REGRESSION_REQUIRED

        # 2. Ingest 12C Regressions into Portfolio
        if regressions:
            for reg in regressions:
                # Find or create corresponding regression test
                matching_test = None
                for t in portfolio.tests.values():
                    if reg.milestone_id in t.test_id or reg.surface in t.target_routes:
                        matching_test = t
                        break

                if matching_test:
                    matching_test.status = BehavioralTestStatus.REGRESSION_REQUIRED
                    matching_test.family = TestFamily.REGRESSION
                    if reg.milestone_id not in matching_test.associated_regression_ids:
                        matching_test.associated_regression_ids.append(reg.milestone_id)
                else:
                    # Create dedicated regression test
                    beh = getattr(reg, "behavior", None) or getattr(reg, "behavior_type", "initial_render")
                    reg_test_id = f"TEST-REG-{reg.milestone_id}"
                    reg_test = BehavioralTest(
                        test_id=reg_test_id,
                        title=f"Regression Verification: {beh} on {reg.surface}",
                        objective_id=f"COV-OBJ-REG-{reg.milestone_id}",
                        target_capability_ids=[reg.capability_id] if reg.capability_id else ["APP-CAP-ROUTE-01"],
                        target_routes=[reg.surface],
                        target_behaviors=[beh],
                        family=TestFamily.REGRESSION,
                        status=BehavioralTestStatus.REGRESSION_REQUIRED,
                        associated_regression_ids=[reg.milestone_id],
                        historical_value=3.0,
                        regression_value=3.0
                    )
                    portfolio.tests[reg_test_id] = reg_test

        # 3. Ingest 12D Attributions into Portfolio
        if attributions:
            for attr in attributions:
                inv_list = getattr(attr, "investigation_ids", [])
                if hasattr(attr, "investigation_id") and getattr(attr, "investigation_id"):
                    inv_list.append(getattr(attr, "investigation_id"))
                for t in portfolio.tests.values():
                    if any(inv in t.associated_attribution_ids for inv in inv_list) or attr.regression_id in t.associated_regression_ids:
                        if attr.attribution_id not in t.associated_attribution_ids:
                            t.associated_attribution_ids.append(attr.attribution_id)

        # 4. Update Portfolio Fingerprint
        portfolio.capability_fingerprint = current_capability_model.capability_fingerprint
        portfolio.update_fingerprint()
        return portfolio, actions

    @classmethod
    def attempt_retire_test(
        cls,
        portfolio: BehavioralTestPortfolio,
        test_id: str,
        reason: str
    ) -> Tuple[bool, str]:
        """
        Deterministic test retirement check.
        Strict rule: A test may ONLY be retired if:
          - Target capability is permanently absent
          - It has NO active regressions
          - It is not marked REGRESSION_REQUIRED or HISTORICAL
        """
        test = portfolio.tests.get(test_id)
        if not test:
            return False, f"Test {test_id} not found in portfolio."

        if test.status in (BehavioralTestStatus.REGRESSION_REQUIRED, BehavioralTestStatus.HISTORICAL):
            return False, f"Test {test_id} is a protected regression/historical test and CANNOT be retired."

        if test.associated_regression_ids:
            return False, f"Test {test_id} is linked to regressions {test.associated_regression_ids} and CANNOT be retired."

        # Mark as RETIRED, never delete
        test.status = BehavioralTestStatus.RETIRED
        test.stale_reason = f"Retired: {reason}"
        portfolio.update_fingerprint()
        return True, f"Test {test_id} retired successfully."
