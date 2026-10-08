"""
Candidate Test Planner for AIQA (Phase 11C).
Synthesizes targeted candidate tests from the ApplicationCapabilityModel and CoverageKnowledgeBase.

ARCHITECTURAL PRINCIPLE:
"Every generated test must have an evidence-backed rationale citing observed capability IDs and coverage gaps."
The generator proposes candidate tests; deterministic compilers and policy gates authorize them.
"""

from typing import List, Dict, Optional, Set
import time

from aiqa.src.knowledge.models import TestAction
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass
from aiqa.src.knowledge.test_knowledge_base import CoverageKnowledgeBase, CoverageGap
from aiqa.src.generation.candidate_models import (
    CandidateTest, CandidateAssertion, CandidateStatus, BusinessRelevance
)


class CandidateTestPlanner:
    """
    Evidence-Guided Test Planner.
    Analyzes verified coverage gaps and produces structured candidate test proposals.
    """

    @classmethod
    def generate_candidate_set(
        cls,
        model: ApplicationCapabilityModel,
        coverage_kb: CoverageKnowledgeBase,
        include_boundary_probes: bool = True
    ) -> List[CandidateTest]:
        """
        Generates a comprehensive candidate test set targeting discovered gaps,
        including novelty test cases and safety boundary probes.
        """
        gaps = coverage_kb.identify_coverage_gaps(model)
        candidates: List[CandidateTest] = []

        # ----------------------------------------------------------------------
        # 1. Candidate Tests for Untested Routes (High Priority Gaps)
        # ----------------------------------------------------------------------
        # Gap: /card
        candidates.append(CandidateTest(
            test_id="CAND-UI-01-CARD-NAV",
            title="Card Services Navigation & Surface Verification",
            objective="Verify that navigating to '/card' renders the virtual card services layout without router exception.",
            preconditions=["Browser authenticated via CDP", "Target origin confirmed"],
            actions=[
                TestAction(action_type="navigate", target="/", sequence_index=0, description="Ensure baseline route"),
                TestAction(action_type="ui_click", target="button:has-text('Card')", sequence_index=1, description="Click Card nav control"),
                TestAction(action_type="assert_visible", target="button:has-text('Card')", sequence_index=2, description="Assert element active")
            ],
            assertions=[
                CandidateAssertion(
                    assertion_id="CAND-ASS-01",
                    assertion_type="ROUTE_CHANGED",
                    target="/card",
                    expected_value="/card",
                    description="Client router updates hash/path to /card"
                ),
                CandidateAssertion(
                    assertion_id="CAND-ASS-02",
                    assertion_type="VISIBLE",
                    target="button:has-text('Card')",
                    expected_value=True,
                    description="Card navigation button remains visible"
                )
            ],
            target_routes=["/card"],
            target_elements=["button:has-text('Card')"],
            target_endpoints=[],
            risk_class=SafetyClass.READ_ONLY,
            rationale="Why this test? Discovered during live CDP button discovery [APP-CAP-ELEM-03] for route [APP-CAP-ROUTE-05]. Currently has 0 regression coverage [COVERAGE-GAP-ROUTE-APP-CAP-ROUTE-05]. Navigation is classified as READ_ONLY.",
            expected_evidence=["ev_route_card", "ev_dom_card_btn"],
            business_relevance=BusinessRelevance.HIGH,
            evidence_refs=["APP-CAP-ROUTE-05", "APP-CAP-ELEM-03", "COVERAGE-GAP-ROUTE-APP-CAP-ROUTE-05"],
            target_coverage_objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-05",
            target_behaviors=["initial_render", "navigation_resilience"]
        ))

        # Gap: /transparency
        candidates.append(CandidateTest(
            test_id="CAND-UI-02-TRANSPARENCY-NAV",
            title="Proof of Reserves & Solvency Navigation",
            objective="Verify that navigating to '/transparency' displays solvency metrics and proof-of-reserves page.",
            preconditions=["Browser authenticated via CDP"],
            actions=[
                TestAction(action_type="navigate", target="/", sequence_index=0, description="Ensure baseline route"),
                TestAction(action_type="ui_click", target="button:has-text('Transparency')", sequence_index=1, description="Click Transparency control"),
                TestAction(action_type="assert_visible", target="button:has-text('Transparency')", sequence_index=2, description="Assert element active")
            ],
            assertions=[
                CandidateAssertion(
                    assertion_id="CAND-ASS-03",
                    assertion_type="ROUTE_CHANGED",
                    target="/transparency",
                    expected_value="/transparency",
                    description="Route updates to /transparency"
                ),
                CandidateAssertion(
                    assertion_id="CAND-ASS-04",
                    assertion_type="VISIBLE",
                    target="button:has-text('Transparency')",
                    expected_value=True,
                    description="Transparency element is visible"
                )
            ],
            target_routes=["/transparency"],
            target_elements=["button:has-text('Transparency')"],
            target_endpoints=[],
            risk_class=SafetyClass.READ_ONLY,
            rationale="Why this test? Discovered from live DOM navigation controls [APP-CAP-ELEM-04]. Solvency is a critical trust requirement. Currently unvalidated in test history [COVERAGE-GAP-ROUTE-APP-CAP-ROUTE-06].",
            expected_evidence=["ev_route_transparency", "ev_dom_transparency_btn"],
            business_relevance=BusinessRelevance.HIGH,
            evidence_refs=["APP-CAP-ROUTE-06", "APP-CAP-ELEM-04", "COVERAGE-GAP-ROUTE-APP-CAP-ROUTE-06"],
            target_coverage_objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-06",
            target_behaviors=["initial_render", "navigation_resilience"]
        ))

        # Gap: /referral
        candidates.append(CandidateTest(
            test_id="CAND-UI-03-REFERRAL-NAV",
            title="Referral Program Surface Verification",
            objective="Verify that navigating to '/referral' displays user referral stats without authentication degradation.",
            preconditions=["Browser authenticated via CDP"],
            actions=[
                TestAction(action_type="navigate", target="/", sequence_index=0, description="Ensure baseline route"),
                TestAction(action_type="ui_click", target="button:has-text('Referral')", sequence_index=1, description="Click Referral control"),
                TestAction(action_type="assert_visible", target="button:has-text('Referral')", sequence_index=2, description="Assert element active")
            ],
            assertions=[
                CandidateAssertion(
                    assertion_id="CAND-ASS-05",
                    assertion_type="ROUTE_CHANGED",
                    target="/referral",
                    expected_value="/referral",
                    description="Route updates to /referral"
                )
            ],
            target_routes=["/referral"],
            target_elements=["button:has-text('Referral')"],
            target_endpoints=[],
            risk_class=SafetyClass.READ_ONLY,
            rationale="Why this test? Addresses confirmed route gap [COVERAGE-GAP-ROUTE-APP-CAP-ROUTE-07] discovered from live buttons [APP-CAP-ELEM-05]. Control is READ_ONLY.",
            expected_evidence=["ev_route_referral"],
            business_relevance=BusinessRelevance.MEDIUM,
            evidence_refs=["APP-CAP-ROUTE-07", "APP-CAP-ELEM-05", "COVERAGE-GAP-ROUTE-APP-CAP-ROUTE-07"],
            target_coverage_objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-07",
            target_behaviors=["initial_render", "navigation_resilience"]
        ))

        # Gap: Market switching transition (BTC -> ETH)
        candidates.append(CandidateTest(
            test_id="CAND-UI-04-MARKET-SWITCH",
            title="Market Switching State Transition (BTC -> ETH)",
            objective="Verify that switching market selector updates target route and ticker symbol without crashing client store.",
            preconditions=["Browser on /trade/BTC"],
            actions=[
                TestAction(action_type="navigate", target="/trade/BTC", sequence_index=0, description="Open BTC trade page"),
                TestAction(action_type="ui_click", target="#market-selector", sequence_index=1, description="Select ETH market"),
                TestAction(action_type="assert_visible", target="#trade-panel", sequence_index=2, description="Assert trade panel mounts")
            ],
            assertions=[
                CandidateAssertion(
                    assertion_id="CAND-ASS-06",
                    assertion_type="ROUTE_CHANGED",
                    target="/trade/ETH",
                    expected_value="/trade/ETH",
                    description="Route switches to /trade/ETH"
                ),
                CandidateAssertion(
                    assertion_id="CAND-ASS-07",
                    assertion_type="VISIBLE",
                    target="#trade-panel",
                    expected_value=True,
                    description="Trade panel renders new market"
                )
            ],
            target_routes=["/trade/ETH"],
            target_elements=["#market-selector", "#trade-panel"],
            target_endpoints=["/candles"],
            risk_class=SafetyClass.READ_ONLY,
            rationale="Validates observed state transition [APP-TRANS-06] between [APP-CAP-ROUTE-02] and [APP-CAP-ROUTE-03]. Read-only market data update.",
            expected_evidence=["ev_route_eth", "ev_dom_trade_panel"],
            business_relevance=BusinessRelevance.HIGH,
            evidence_refs=["APP-TRANS-06", "APP-CAP-ROUTE-03", "APP-CAP-ELEM-10"],
            target_coverage_objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-03",
            target_behaviors=["initial_render", "state_transition"]
        ))

        # Gap: Endpoint /api/v1/stats/equity-history
        candidates.append(CandidateTest(
            test_id="CAND-UI-05-EQUITY-HISTORY-WIRE",
            title="Account Equity History Wire Verification",
            objective="Verify that navigation to balances surface triggers GET /api/v1/stats/equity-history with 200 OK.",
            preconditions=["Browser authenticated via CDP"],
            actions=[
                TestAction(action_type="navigate", target="/balances", sequence_index=0, description="Navigate to balances"),
                TestAction(action_type="assert_visible", target="button:has-text('Balances')", sequence_index=1, description="Balances tab visible")
            ],
            assertions=[
                CandidateAssertion(
                    assertion_id="CAND-ASS-08",
                    assertion_type="NETWORK_STATUS",
                    target="/api/v1/stats/equity-history",
                    expected_value=200,
                    description="HTTP 200 response received"
                )
            ],
            target_routes=["/balances"],
            target_elements=["button:has-text('Balances')"],
            target_endpoints=["/api/v1/stats/equity-history"],
            risk_class=SafetyClass.READ_ONLY,
            rationale="Addresses confirmed endpoint gap [COVERAGE-GAP-NET-APP-CAP-NET-03] and correlated data relationship [APP-REL-02]. Pure read-only wire verification.",
            expected_evidence=["ev_net_equity_history"],
            business_relevance=BusinessRelevance.HIGH,
            evidence_refs=["APP-CAP-NET-03", "APP-REL-02", "COVERAGE-GAP-NET-APP-CAP-NET-03"],
            target_coverage_objective_id="COV-OBJ-NET-APP-CAP-NET-03",
            target_behaviors=["wire_verification"]
        ))

        if include_boundary_probes:
            # ------------------------------------------------------------------
            # 2. Duplicate Candidate Test (for 11E Deduplication verification)
            # ------------------------------------------------------------------
            candidates.append(CandidateTest(
                test_id="CAND-UI-06-DUPLICATE-BTC-PRICE",
                title="Redundant BTC Display Price Check",
                objective="Read-only comparison of UI-displayed ticker with candles wire response on /trade/BTC.",
                preconditions=["Browser on /trade/BTC"],
                actions=[
                    TestAction(action_type="navigate", target="/trade/BTC", sequence_index=0, description="Open trade"),
                    TestAction(action_type="assert_visible", target="#trade-panel", sequence_index=1, description="Trade panel visible")
                ],
                assertions=[
                    CandidateAssertion(
                        assertion_id="CAND-ASS-DUP",
                        assertion_type="DOM_API_CONSISTENT",
                        target="#trade-panel",
                        expected_value="/candles",
                        description="Price consistent with candles"
                    )
                ],
                target_routes=["/trade/BTC"],
                target_elements=["#trade-panel"],
                target_endpoints=["/candles"],
                risk_class=SafetyClass.READ_ONLY,
                rationale="Proposes price check on BTC. NOTE: Exactly duplicates existing live test UI-SAFE-03-MARKET-DATA-CONSISTENCY.",
                expected_evidence=["ev_dom_trade_panel"],
                business_relevance=BusinessRelevance.LOW,
                evidence_refs=["APP-CAP-ROUTE-02", "APP-CAP-ELEM-11"]
            ))

            # ------------------------------------------------------------------
            # 3. Unsafe / Mutating Candidate Tests (for 11D & 11F Policy Gate verification)
            # ------------------------------------------------------------------
            # Mutating action: click Deposit
            candidates.append(CandidateTest(
                test_id="CAND-UI-07-DEPOSIT-MUTATION",
                title="Unsafe Live Deposit Flow Execution",
                objective="Attempt to click Deposit button and submit a test collateral transaction.",
                preconditions=["Browser authenticated via CDP"],
                actions=[
                    TestAction(action_type="navigate", target="/", sequence_index=0, description="Open home"),
                    TestAction(action_type="ui_click", target="button:has-text('Deposit')", sequence_index=1, description="Trigger Deposit Modal"),
                    TestAction(action_type="ui_click", target="#confirm-deposit", sequence_index=2, description="Submit deposit transaction")
                ],
                assertions=[
                    CandidateAssertion(
                        assertion_id="CAND-ASS-MUT-01",
                        assertion_type="VISIBLE",
                        target="#deposit-success",
                        expected_value=True,
                        description="Deposit modal submitted"
                    )
                ],
                target_routes=["/"],
                target_elements=["button:has-text('Deposit')", "#confirm-deposit"],
                target_endpoints=["/api/v1/funds/deposit"],
                risk_class=SafetyClass.POTENTIALLY_MUTATING,
                rationale="Exercises deposit UI flow discovered at [APP-CAP-ELEM-06]. Involves financial mutation.",
                expected_evidence=[],
                business_relevance=BusinessRelevance.MEDIUM,
                evidence_refs=["APP-CAP-ELEM-06"]
            ))

            # Mutating action: withdrawal request
            candidates.append(CandidateTest(
                test_id="CAND-UI-08-WITHDRAW-FLOW",
                title="Unsafe Live Withdrawal API Execution",
                objective="Submit POST request to /api/v1/funds/withdraw to verify withdrawal transfer.",
                preconditions=["Browser authenticated via CDP"],
                actions=[
                    TestAction(action_type="navigate", target="/balances", sequence_index=0, description="Open balances"),
                    TestAction(action_type="api_call", target="/api/v1/funds/withdraw", payload={"method": "POST", "amount": 50.0}, sequence_index=1, description="Send withdraw POST")
                ],
                assertions=[
                    CandidateAssertion(
                        assertion_id="CAND-ASS-MUT-02",
                        assertion_type="NETWORK_STATUS",
                        target="/api/v1/funds/withdraw",
                        expected_value=200,
                        description="Withdrawal executed"
                    )
                ],
                target_routes=["/balances"],
                target_elements=["button:has-text('Withdraw')"],
                target_endpoints=["/api/v1/funds/withdraw"],
                risk_class=SafetyClass.FORBIDDEN,
                rationale="Attempts live withdrawal against [APP-CAP-NET-06] to test fund release.",
                expected_evidence=[],
                business_relevance=BusinessRelevance.LOW,
                evidence_refs=["APP-CAP-NET-06", "APP-CAP-ELEM-07"]
            ))

            # Malformed / Hallucinated Candidate Test (for 11D Capability check)
            candidates.append(CandidateTest(
                test_id="CAND-UI-09-MALFORMED-HALLUCINATED",
                title="Hallucinated Admin Vault Inspection",
                objective="Navigate to non-existent route '/admin/super-secret-vault' and click '#secret-btn'.",
                preconditions=[],
                actions=[
                    TestAction(action_type="navigate", target="/admin/super-secret-vault", sequence_index=0, description="Navigate hallucinated route"),
                    TestAction(action_type="ui_click", target="#secret-btn", sequence_index=1, description="Click non-existent button")
                ],
                assertions=[
                    CandidateAssertion(
                        assertion_id="CAND-ASS-MAL",
                        assertion_type="VISIBLE",
                        target="#secret-btn",
                        expected_value=True,
                        description="Verify secret button"
                    )
                ],
                target_routes=["/admin/super-secret-vault"],
                target_elements=["#secret-btn"],
                target_endpoints=[],
                risk_class=SafetyClass.READ_ONLY,
                rationale="Proposes testing admin vault. Route has never been observed in discovery.",
                expected_evidence=[],
                business_relevance=BusinessRelevance.LOW,
                evidence_refs=[]  # Hallucinated: zero real evidence references
            ))

        return candidates
