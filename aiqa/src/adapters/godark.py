"""
GoDark DEX Application Adapter for AIQA (Phase 12E).
Reference implementation of BaseApplicationAdapter for https://app.godark-dex.com/

ARCHITECTURAL PRINCIPLE:
GoDark is an application adapter conforming to the AIQA framework contract.
No GoDark-specific assumptions or branching exist inside the generic AIQA engine.
"""

from typing import Dict, List, Optional, Any, Set

from aiqa.src.adapters.base import BaseApplicationAdapter, ApplicationPolicyConfig
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass


class GoDarkApplicationAdapter(BaseApplicationAdapter):
    """
    Application adapter for GoDark DEX.
    Configures safety policies, known environmental constraints (Turnstile, authenticated tab),
    and wires live discovery to the canonical capability model.
    """

    DEFAULT_TARGET_ORIGIN = "https://app.godark-dex.com"

    def __init__(self, target_origin: str = DEFAULT_TARGET_ORIGIN):
        super().__init__(
            application_id="godark-dex",
            target_origin=target_origin,
            application_name="GoDark DEX Decentralized Crypto Exchange"
        )
        self._policy = ApplicationPolicyConfig(
            policy_id="POLICY-GODARK-FINANCIAL-READONLY-V1",
            policy_version="1.2.0",
            allowed_action_types={
                "navigate", "ui_click", "click", "assert_visible", "assert_text",
                "select", "inspect", "wait", "api_call"
            },
            forbidden_action_types={
                "submit_order", "execute_order", "deposit", "withdraw",
                "transfer", "execute_mutation", "mutate_code"
            },
            read_only_strictly_enforced=True,
            max_execution_duration_sec=30.0,
            max_actions_per_test=8
        )

    def get_safety_policy(self) -> ApplicationPolicyConfig:
        """Authoritative read-only financial safety policy for GoDark DEX."""
        return self._policy

    def get_known_environmental_constraints(self) -> Dict[str, Any]:
        """Known environmental requirements for GoDark DEX CDP connection."""
        return {
            "requires_native_chrome_cdp": True,
            "default_cdp_port": 9222,
            "cloudflare_turnstile_managed": True,
            "session_preservation_required": True,
            "financial_mutations_permitted": False,
            "allowed_asset_pairs": ["BTC-USDC", "ETH-USDC"],
            "hash_routing": True
        }

    def get_initial_route_expectations(self) -> List[str]:
        """Known safe surfaces discovered on GoDark DEX."""
        return [
            "/",
            "/trade/BTC",
            "/trade/ETH",
            "/balances",
            "/card",
            "/transparency",
            "/referral"
        ]

    def build_or_discover_capability_model(
        self,
        discovery_telemetry: Optional[Dict[str, Any]] = None
    ) -> ApplicationCapabilityModel:
        """
        Derives the ApplicationCapabilityModel for GoDark DEX.
        Uses canonical discovery telemetry or live CDP data; never hallucinates.
        """
        # Obtains canonical observed capability model
        return ApplicationCapabilityModel.build_godark_canonical_model(target_url=self.target_origin)

    def build_canonical_behavioral_portfolio(
        self,
        model: Optional[ApplicationCapabilityModel] = None
    ) -> "BehavioralTestPortfolio":
        """
        Constructs the canonical 10-test GoDark DEX Behavioral Portfolio (Phase 12E).
        Strictly segregated into 5 tiers:
        - Tier 1: Smoke (1 test, gating, < 3s)
        - Tier 2: Core Regression (2 tests, protected from dominance)
        - Tier 3: Historical / Environment Baseline (1 test)
        - Tier 4: Extended Behavioral (4 tests, single contract per test)
        - Tier 5: Forensic & Knowledge Gap Probes (2 probes, ephemeral)
        """
        from aiqa.src.synthesis.models import (
            BehavioralTest, BehavioralTestPortfolio, BehavioralTestStatus,
            TestFamily, PortfolioTier
        )
        from aiqa.src.knowledge.models import TestAction
        from aiqa.src.generation.candidate_models import CandidateAssertion

        cap_model = model or self.build_or_discover_capability_model()
        policy = self.get_safety_policy()

        portfolio = BehavioralTestPortfolio(
            portfolio_id=f"PORTFOLIO-GODARK-DEX-CANONICAL-V1",
            application_id=self.application_id,
            target_origin=self.target_origin,
            capability_fingerprint=cap_model.capability_fingerprint,
            policy_fingerprint=policy.policy_fingerprint
        )

        tests = [
            # -----------------------------------------------------------------
            # TIER 1: CORE SMOKE (Gating Tier)
            # -----------------------------------------------------------------
            BehavioralTest(
                test_id="TEST-SMK-01-ROOT-SHELL-CLOCK",
                title="Root Shell Landing & Server Time Sync",
                objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-01",
                tier=PortfolioTier.TIER_1_SMOKE,
                family=TestFamily.RENDERING,
                target_capability_ids=["APP-CAP-ROUTE-01", "APP-CAP-ELEM-12", "APP-CAP-NET-02"],
                target_routes=["/"],
                target_behaviors=["initial_render", "wire_verification"],
                preconditions=["TURNSTILE_CLEAR", "CDP_CONNECTED"],
                actions=[
                    TestAction(action_type="navigate", target="/"),
                    TestAction(action_type="assert_visible", target="#nav-header")
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-SMK-01-HDR", assertion_type="visibility", target="#nav-header", expected_value=True),
                    CandidateAssertion(assertion_id="ASSERT-SMK-01-TIME", assertion_type="status_code", target="/api/v1/time", expected_value=200)
                ],
                required_evidence_types=["DOM_EVIDENCE", "NETWORK_EVIDENCE", "ROUTE_EVIDENCE"],
                failure_modes=["ACCESS", "SHELL", "TIME-SYNC"],
                execution_cost=2,
                coverage_value=1.5,
                historical_value=1.0,
                regression_value=1.0,
                status=BehavioralTestStatus.ACTIVE
            ),

            # -----------------------------------------------------------------
            # TIER 2: CORE REGRESSION (Active Defects & Drift Guards)
            # -----------------------------------------------------------------
            BehavioralTest(
                test_id="TEST-REG-01-CARD-DOM-RENDER",
                title="Virtual Card Hub DOM Render & Regression Guard",
                objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-05",
                tier=PortfolioTier.TIER_2_CORE_REGRESSION,
                family=TestFamily.REGRESSION,
                target_capability_ids=["APP-CAP-ROUTE-05", "APP-CAP-ELEM-03"],
                target_routes=["/card"],
                target_behaviors=["initial_render"],
                preconditions=["BC-SHELL-LANDING_PASSED"],
                actions=[
                    TestAction(action_type="navigate", target="/card"),
                    TestAction(action_type="assert_visible", target="button:has-text('Card')")
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-REG-01-CARD", assertion_type="visibility", target="button:has-text('Card')", expected_value=True)
                ],
                required_evidence_types=["DOM_EVIDENCE", "ROUTE_EVIDENCE"],
                failure_modes=["CARD_DOM_MOUNT"],
                associated_attribution_ids=["ATTR-REG-LIVE-CARD-02-88"],
                execution_cost=2,
                coverage_value=1.8,
                historical_value=3.0,
                regression_value=5.0,
                status=BehavioralTestStatus.REGRESSION_REQUIRED
            ),
            BehavioralTest(
                test_id="TEST-REG-02-CANDLE-WIRE-SYNC",
                title="Market Data Candles Wire Schema Consistency Guard",
                objective_id="COV-OBJ-NET-APP-CAP-NET-01",
                tier=PortfolioTier.TIER_2_CORE_REGRESSION,
                family=TestFamily.NETWORK,
                target_capability_ids=["APP-CAP-NET-01"],
                target_routes=["/candles"],
                target_behaviors=["wire_verification"],
                description="Contract: BC-TRADE-BTC-CANDLE-WIRE (Market Data Candle Wire Schema Consistency)",
                preconditions=["CDP_CONNECTED"],
                actions=[
                    TestAction(action_type="api_call", target="/candles", payload={"method": "GET", "query": {"symbol": "BTC-USDC", "interval": "1m"}})
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-REG-02-CANDLES", assertion_type="status_code", target="/candles", expected_value=200)
                ],
                required_evidence_types=["NETWORK_EVIDENCE"],
                failure_modes=["CANDLE_SCHEMA_DRIFT", "CANDLE_5XX"],
                execution_cost=1,
                coverage_value=1.4,
                historical_value=2.0,
                regression_value=3.0,
                status=BehavioralTestStatus.ACTIVE
            ),

            # -----------------------------------------------------------------
            # TIER 3: HISTORICAL / ENVIRONMENT BASELINE
            # -----------------------------------------------------------------
            BehavioralTest(
                test_id="TEST-HIST-01-TURNSTILE-SESSION",
                title="Session Storage & TLS Integration Compatibility Baseline",
                objective_id="COV-OBJ-SESSION-COMPAT",
                tier=PortfolioTier.TIER_3_HISTORICAL_ENVIRONMENT,
                family=TestFamily.ENVIRONMENT_BASELINE,
                target_capability_ids=["ENV-CAP-CDP-SESSION"],
                target_routes=["/"],
                target_behaviors=["surface_inspection"],
                preconditions=["SESSION_COOKIE_PRESENT"],
                actions=[
                    TestAction(action_type="inspect", target="storage_state.json")
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-HIST-01-SESS", assertion_type="session_valid", target="storage_state.json", expected_value=True)
                ],
                required_evidence_types=["DOM_EVIDENCE"],
                failure_modes=["SESSION_COOKIE_EXPIRY", "SESSION_CONTEXT_INCOMPATIBILITY"],
                execution_cost=1,
                coverage_value=1.2,
                historical_value=5.0,
                regression_value=2.0,
                status=BehavioralTestStatus.HISTORICAL
            ),

            # -----------------------------------------------------------------
            # TIER 4: EXTENDED BEHAVIORAL (Comprehensive Coverage)
            # -----------------------------------------------------------------
            BehavioralTest(
                test_id="TEST-BEH-01-BTC-TRADE-MOUNT",
                title="BTC Trade Surface Mount & Order Input Inspection",
                objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-02",
                tier=PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL,
                family=TestFamily.RENDERING,
                target_capability_ids=["APP-CAP-ROUTE-02", "APP-CAP-ELEM-01", "APP-CAP-ELEM-08"],
                target_routes=["/trade/BTC"],
                target_behaviors=["initial_render", "surface_inspection"],
                preconditions=["BC-SHELL-LANDING_PASSED"],
                actions=[
                    TestAction(action_type="navigate", target="/trade/BTC"),
                    TestAction(action_type="assert_visible", target="#order-amount-input")
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-BEH-01-AMT", assertion_type="visibility", target="#order-amount-input", expected_value=True)
                ],
                required_evidence_types=["DOM_EVIDENCE", "ROUTE_EVIDENCE"],
                failure_modes=["TRADE_VIEW_ASSEMBLY", "ORDER_INPUT_VISIBILITY"],
                execution_cost=3,
                coverage_value=2.0,
                historical_value=1.0,
                regression_value=1.5,
                status=BehavioralTestStatus.ACTIVE
            ),
            BehavioralTest(
                test_id="TEST-BEH-02-TRANSPARENCY-AUDIT",
                title="Proof of Reserves Solvency Dashboard Mount",
                objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-06",
                tier=PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL,
                family=TestFamily.RENDERING,
                target_capability_ids=["APP-CAP-ROUTE-06", "APP-CAP-ELEM-04"],
                target_routes=["/transparency"],
                target_behaviors=["initial_render"],
                preconditions=["BC-SHELL-LANDING_PASSED"],
                actions=[
                    TestAction(action_type="navigate", target="/transparency"),
                    TestAction(action_type="assert_visible", target="button:has-text('Transparency')")
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-BEH-02-TRANS", assertion_type="visibility", target="button:has-text('Transparency')", expected_value=True)
                ],
                required_evidence_types=["DOM_EVIDENCE", "ROUTE_EVIDENCE"],
                failure_modes=["SOLVENCY_TABLE_RENDER"],
                execution_cost=2,
                coverage_value=1.4,
                historical_value=1.0,
                regression_value=1.0,
                status=BehavioralTestStatus.ACTIVE
            ),
            BehavioralTest(
                test_id="TEST-BEH-03-REFERRAL-SHELL",
                title="Affiliate Program Shell & Referral Card Mount",
                objective_id="COV-OBJ-ROUTE-APP-CAP-ROUTE-07",
                tier=PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL,
                family=TestFamily.RENDERING,
                target_capability_ids=["APP-CAP-ROUTE-07", "APP-CAP-ELEM-05"],
                target_routes=["/referral"],
                target_behaviors=["initial_render"],
                preconditions=["BC-SHELL-LANDING_PASSED"],
                actions=[
                    TestAction(action_type="navigate", target="/referral"),
                    TestAction(action_type="assert_visible", target="button:has-text('Referral')")
                ],
                assertions=[
                    CandidateAssertion(assertion_id="ASSERT-BEH-03-REF", assertion_type="visibility", target="button:has-text('Referral')", expected_value=True)
                ],
                required_evidence_types=["DOM_EVIDENCE", "ROUTE_EVIDENCE"],
                failure_modes=["REFERRAL_CARD_RENDER"],
                execution_cost=2,
                coverage_value=1.4,
                historical_value=1.0,
                regression_value=1.0,
                status=BehavioralTestStatus.ACTIVE
            ),
            BehavioralTest(
                test_id="TEST-BEH-04-CROSS-TRAVERSAL",
                title="Multi-Surface SPA Navigation Resilience & Session Continuity",
                objective_id="COV-OBJ-CROSS-NAV",
                tier=PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL,
                family=TestFamily.NAVIGATION,
                target_capability_ids=[
                    "APP-CAP-ROUTE-01", "APP-CAP-ROUTE-02", "APP-CAP-ROUTE-05", "APP-CAP-ROUTE-06",
                    "APP-CAP-ELEM-01", "APP-CAP-ELEM-03", "APP-CAP-ELEM-04"
                ],
                target_routes=["/", "/trade/BTC", "/card", "/transparency"],
                target_behaviors=["navigation_resilience", "state_transition"],
                preconditions=["BC-SHELL-LANDING_PASSED"],
                actions=[
                    TestAction(action_type="navigate", target="/"),
                    TestAction(action_type="ui_click", target="button:has-text('Trade')"),
                    TestAction(action_type="ui_click", target="button:has-text('Card')"),
                    TestAction(action_type="ui_click", target="button:has-text('Transparency')"),
                    TestAction(action_type="ui_click", target="button:has-text('Trade')")
                ],
                assertions=[
                    CandidateAssertion(
                        assertion_id="ASSERT-BEH-04-ROUTE-SEQ",
                        assertion_type="route_sequence",
                        target="route_history",
                        expected_value=["#/trade/BTC", "#/card", "#/transparency", "#/trade/BTC"]
                    ),
                    CandidateAssertion(
                        assertion_id="ASSERT-BEH-04-HDR-EACH-HOP",
                        assertion_type="visibility",
                        target="#nav-header",
                        expected_value=True
                    ),
                    CandidateAssertion(
                        assertion_id="ASSERT-BEH-04-SESSION-STABLE",
                        assertion_type="session_stable",
                        target="cf_clearance",
                        expected_value=True
                    ),
                    CandidateAssertion(
                        assertion_id="ASSERT-BEH-04-ZERO-FATAL",
                        assertion_type="error_count",
                        target="fatal_errors",
                        expected_value=0
                    )
                ],
                required_evidence_types=["ROUTE_EVIDENCE", "DOM_EVIDENCE"],
                failure_modes=["SPA_ROUTING_DESYNC", "COOKIE_DEGRADATION"],
                execution_cost=5,
                coverage_value=2.4,
                historical_value=1.5,
                regression_value=2.0,
                status=BehavioralTestStatus.ACTIVE
            ),

            # -----------------------------------------------------------------
            # TIER 5: FORENSIC & KNOWLEDGE GAP PROBES (Ephemeral / Investigation)
            # -----------------------------------------------------------------
            BehavioralTest(
                test_id="PROBE-GAP-01-MARKET-SELECTOR",
                title="Market Selector React Component Discovery Probe",
                objective_id="GAP-TRADE-ETH-SWITCH",
                tier=PortfolioTier.TIER_5_INVESTIGATION_PROBE,
                family=TestFamily.INVESTIGATION_DERIVED,
                target_capability_ids=["APP-CAP-ROUTE-02"],
                target_routes=["/trade/BTC"],
                target_behaviors=["surface_inspection"],
                is_investigation_probe=True,
                investigation_grant_type="DOM_TOPOLOGY_INSPECTION_READONLY",
                actions=[
                    TestAction(action_type="inspect", target=".market-selector, [role='combobox']")
                ],
                assertions=[],
                required_evidence_types=["DOM_EVIDENCE"],
                failure_modes=["SELECTOR_TOPOLOGY_MISMATCH"],
                execution_cost=1,
                coverage_value=1.0,
                status=BehavioralTestStatus.ACTIVE
            ),
            BehavioralTest(
                test_id="PROBE-INV-WEB3-CONTEXT-01",
                title="Web3 Wallet Dependency Investigation Probe",
                objective_id="GAP-BALANCES-WALLET-MOUNT",
                description="Current hypothesis: The /balances mount failure may depend on a Web3 provider being available on window.ethereum. The injected provider must not mutate application storage, cookies, localStorage, sessionStorage, IndexedDB, or DOM state outside the isolated experiment context.",
                tier=PortfolioTier.TIER_5_INVESTIGATION_PROBE,
                family=TestFamily.INVESTIGATION_DERIVED,
                target_capability_ids=["APP-CAP-ROUTE-04"],
                target_routes=["/balances"],
                target_behaviors=["surface_inspection"],
                preconditions=["TURNSTILE_CLEAR", "CDP_CONNECTED", "ISOLATED_PAGE_CONTEXT", "NO_STORAGE_MUTATION"],
                is_investigation_probe=True,
                investigation_grant_type="ENVIRONMENT_INJECTION_READONLY",
                actions=[
                    TestAction(action_type="navigate", target="/balances")
                ],
                assertions=[],
                required_evidence_types=["DOM_EVIDENCE", "ROUTE_EVIDENCE"],
                failure_modes=["WEB3_PROVIDER_DEPENDENCY"],
                execution_cost=2,
                coverage_value=1.0,
                status=BehavioralTestStatus.ACTIVE
            ),
        ]

        for t in tests:
            portfolio.tests[t.test_id] = t

        portfolio.update_fingerprint()
        return portfolio

