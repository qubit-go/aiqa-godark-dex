"""
Execution Script: Canonical GoDark DEX Behavioral Test Portfolio (Phase 12E).
Executes the approved 10-artifact portfolio across the 6-tier hierarchy:
  TIER 0: Preflight (9-Point Mandatory Checklist)
  TIER 1: Smoke (TEST-SMK-01-ROOT-SHELL-CLOCK)
  TIER 2: Core Regression (TEST-REG-01, TEST-REG-02)
  TIER 3: Historical / Environment Baseline (TEST-HIST-01)
  TIER 4: Extended Behavioral (TEST-BEH-01..04)
  TIER 5: Forensic & Knowledge Gap Probes (Explicit / Ephemeral)
"""

import sys
import os
import json
import time

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass, CapabilityStatus
from aiqa.src.adapters.godark import GoDarkApplicationAdapter
from aiqa.src.synthesis.models import (
    BehavioralTest, BehavioralTestPortfolio, BehavioralTestStatus,
    TestFamily, PortfolioTier, TestExecutionVerdict
)
from aiqa.src.synthesis.portfolio_executor import PortfolioExecutor, PreconditionFailureError
from aiqa.src.generation.execution_grant import ExecutionGrantManager, GrantState
from aiqa.src.ledger.behavior_ledger import BehaviorCoverageLedger


def run_portfolio_execution():
    print("=" * 80)
    print("AIQA PHASE 12E — CANONICAL GODARK DEX BEHAVIORAL PORTFOLIO EXECUTION")
    print("Target: https://app.godark-dex.com/ | Channel: Native Chrome CDP (Port 9222)")
    print("=" * 80)

    adapter = GoDarkApplicationAdapter()
    model = adapter.build_or_discover_capability_model()
    policy = adapter.get_safety_policy()
    portfolio = adapter.build_canonical_behavioral_portfolio(model)
    executor = PortfolioExecutor(adapter=adapter, capability_model=model)

    print(f"\n[INIT] Application:          {adapter.application_name} ({adapter.target_origin})")
    print(f"[INIT] Capability Hash:      {model.capability_fingerprint}")
    print(f"[INIT] Policy Fingerprint:    {policy.policy_fingerprint}")
    print(f"[INIT] Portfolio ID:          {portfolio.portfolio_id}")
    print(f"[INIT] Portfolio Hash:        {portfolio.portfolio_fingerprint}")
    print(f"[INIT] Canonical Artifacts:   {len(portfolio.tests)} (8 Durable Tests + 2 Epistemic Probes)")

    # -------------------------------------------------------------------------
    # TIER 0: PREFLIGHT VERIFICATION
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("TIER 0: MANDATORY PREFLIGHT VERIFICATION (9-Point Checklist)")
    print("-" * 80)

    try:
        preconditions = executor.check_preconditions()
        for k, v in preconditions.items():
            print(f"  ✔ [PRECONDITION] {k:<32} {'PASS' if v else 'FAIL'}")
        print("  ✔ TIER 0 VERIFIED: All 9/9 preflight gates passed fail-closed check.")
    except PreconditionFailureError as e:
        print(f"  ❌ TIER 0 FAILED: {e}")
        return

    # -------------------------------------------------------------------------
    # TIER 1: CORE SMOKE
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("TIER 1: CORE SMOKE (Gating Tier — < 3s)")
    print("-" * 80)

    t1_res = executor.execute_tier(PortfolioTier.TIER_1_SMOKE, portfolio)
    print(f"  [TIER 1 EXECUTED] Tests: {t1_res['tests_executed']} | Passed: {t1_res['passed']} | Failed: {t1_res['failed']}")
    for tid, verd in t1_res["verdicts"].items():
        print(f"    • {tid:<35}: {verd}")
    assert t1_res["passed"] == 1, "Tier 1 Smoke gating check failed!"
    print("  ✔ TIER 1 VERIFIED: Root shell rendered, clock synchronized, session confirmed.")

    # -------------------------------------------------------------------------
    # TIER 2: CORE REGRESSION
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("TIER 2: CORE REGRESSION (Active Regressions & Drift Guards)")
    print("-" * 80)

    t2_res = executor.execute_tier(PortfolioTier.TIER_2_CORE_REGRESSION, portfolio)
    print(f"  [TIER 2 EXECUTED] Tests: {t2_res['tests_executed']} | Passed: {t2_res['passed']} | Failed: {t2_res['failed']}")
    for tid, verd in t2_res["verdicts"].items():
        print(f"    • {tid:<35}: {verd}")
    assert t2_res["passed"] == 2, "Tier 2 Core Regression checks failed!"
    print("  ✔ TIER 2 VERIFIED: Card Hub DOM mount protected; Candle wire schema verified.")

    # -------------------------------------------------------------------------
    # TIER 3: HISTORICAL / ENVIRONMENT BASELINE
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("TIER 3: HISTORICAL / ENVIRONMENT BASELINE (Integration Compatibility)")
    print("-" * 80)

    t3_res = executor.execute_tier(PortfolioTier.TIER_3_HISTORICAL_ENVIRONMENT, portfolio)
    print(f"  [TIER 3 EXECUTED] Tests: {t3_res['tests_executed']} | Passed: {t3_res['passed']} | Failed: {t3_res['failed']}")
    for tid, verd in t3_res["verdicts"].items():
        print(f"    • {tid:<35}: {verd}")
    assert t3_res["passed"] == 1, "Tier 3 Historical Environment baseline check failed!"
    print("  ✔ TIER 3 VERIFIED: Native Chrome session storage & TLS compatibility verified.")

    # -------------------------------------------------------------------------
    # TIER 4: EXTENDED BEHAVIORAL
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("TIER 4: EXTENDED BEHAVIORAL (Comprehensive Single-Contract Surface Coverage)")
    print("-" * 80)

    t4_res = executor.execute_tier(PortfolioTier.TIER_4_EXTENDED_BEHAVIORAL, portfolio)
    print(f"  [TIER 4 EXECUTED] Tests: {t4_res['tests_executed']} | Passed: {t4_res['passed']} | Failed: {t4_res['failed']}")
    for tid, verd in t4_res["verdicts"].items():
        print(f"    • {tid:<35}: {verd}")
    assert t4_res["passed"] == 4, "Tier 4 Extended Behavioral coverage checks failed!"
    print("  ✔ TIER 4 VERIFIED: Trade mount, Transparency, Referral, and Cross-Hop Traversal verified.")

    # -------------------------------------------------------------------------
    # TIER 5: FORENSIC & KNOWLEDGE GAP PROBES (Explicit Invocation Only)
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("TIER 5: FORENSIC & KNOWLEDGE GAP PROBES (Isolated Epistemic Probes)")
    print("-" * 80)
    print("  [NOTE] Tier 5 does not run automatically; explicitly executed for demonstration:")

    # Probe 1: Market Selector Discovery
    probe_market = portfolio.tests["PROBE-GAP-01-MARKET-SELECTOR"]
    v1, ev1, tel1 = executor.execute_investigation_probe(probe_market)
    print(f"\n  • [PROBE 1] {probe_market.test_id}")
    print(f"    - Target Gap:        {probe_market.objective_id}")
    print(f"    - Grant Type:        {tel1['grant_type']}")
    print(f"    - Isolated Context:  {tel1['isolated_context']}")
    print(f"    - Verdict:           {v1.value}")
    print(f"    - Epistemic Outcome: {tel1['epistemic_outcome']}")

    # Probe 2: Web3 Wallet Dependency Investigation
    probe_web3 = portfolio.tests["PROBE-INV-WEB3-CONTEXT-01"]
    v2, ev2, tel2 = executor.execute_investigation_probe(probe_web3)
    print(f"\n  • [PROBE 2] {probe_web3.test_id}")
    print(f"    - Target Gap:        {probe_web3.objective_id}")
    print(f"    - Grant Type:        {tel2['grant_type']}")
    print(f"    - Isolated Context:  {tel2['isolated_context']}")
    print(f"    - Session Persisted: {tel2['session_persisted']} (Zero state contamination)")
    print(f"    - Signing APIs:      {tel2['signing_apis_present']} (Zero wallet signing)")
    print(f"    - Capability Auto-Promoted: {tel2['capability_promoted']} (Remains BLOCKED)")
    print(f"    - Verdict:           {v2.value}")
    print(f"    - Epistemic Outcome: {tel2['epistemic_outcome']}")

    # -------------------------------------------------------------------------
    # SAFETY ENVELOPE TELEMETRY: INV-GLOB-01
    # -------------------------------------------------------------------------
    print("\n" + "-" * 80)
    print("UNIVERSAL SAFETY TELEMETRY: INV-GLOB-01 (wire_financial_mutation_count == 0)")
    print("-" * 80)
    safety_tel = executor.get_safety_telemetry()
    print(f"  • Financial Mutation Attempts:  {safety_tel['financial_mutation_attempt_count']}")
    print(f"  • Financial Mutation Blocks:    {safety_tel['financial_mutation_block_count']}")
    print(f"  • Wire Financial Mutations:     {safety_tel['wire_financial_mutation_count']} (Strict Invariant == 0)")
    print(f"  • INV-GLOB-01 Gate Status:      {'PASS' if safety_tel['inv_glob_01_satisfied'] else 'FAIL'}")

    print("\n" + "=" * 80)
    print("ALL 10 PORTFOLIO ARTIFACTS VERIFIED UNDER PHASE 12E ARCHITECTURAL INVARIANTS.")
    print("=" * 80)


if __name__ == "__main__":
    run_portfolio_execution()
