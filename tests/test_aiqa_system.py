"""
Comprehensive Test Suite for AIQA System.
Validates the canonical models, discovery layer, knowledge graph, risk engine,
perspective agents, mutation engine, deterministic runners, evidence collection,
QA judge, and adaptive evolution loop.
"""

import unittest
import os
import time

from aiqa.src.knowledge.models import (
    Feature,
    APIContract,
    APIParameter,
    UISurface,
    StateTransition,
    DataEntity,
    RiskProfile,
    TestCase,
    Evidence,
    TestExecutionResult,
    TestStatus,
    RiskSeverity
)
from aiqa.src.discovery.source_discovery import SourceDiscovery
from aiqa.src.knowledge.module_graph import ModuleGraph
from aiqa.src.knowledge.risk_engine import RiskEngine
from aiqa.src.agents.strategist import TestStrategist
from aiqa.src.agents.api import APIAgent
from aiqa.src.agents.security import SecurityAgent, SecurityTestingPolicy
from aiqa.src.agents.exploratory import ExploratoryAgent
from aiqa.src.agents.performance import PerformanceAgent
from aiqa.src.agents.ui import UIAgent
from aiqa.src.agents.reliability import ReliabilityAgent
from aiqa.src.agents.failure_analyzer import FailureAnalyzer
from aiqa.src.generation.test_generator import TestGenerator
from aiqa.src.generation.mutation_engine import MutationEngine
from aiqa.src.generation.scenario_generator import ScenarioGenerator
from aiqa.src.execution.godark_sim import GoDarkSimulationEngine
from aiqa.src.execution.api_runner import APIRunner
from aiqa.src.execution.ui_runner import UIRunner
from aiqa.src.execution.security_runner import SecurityRunner
from aiqa.src.execution.performance_runner import PerformanceRunner
from aiqa.src.evidence.collector import EvidenceCollector
from aiqa.src.evidence.artifact_store import ArtifactStore
from aiqa.src.evaluation.oracle import QAJudge
from aiqa.src.evaluation.evolution_loop import EvolutionLoop
from aiqa.src.evaluation.coverage import CoverageAnalyzer
from aiqa.src.orchestration.qa_flow import QAOrchestrator


class TestAIQASystem(unittest.TestCase):
    """End-to-end unit and integration test suite for AIQA."""

    @classmethod
    def setUpClass(cls):
        cls.discovery = SourceDiscovery(modules_dir="modules")
        cls.profiles = cls.discovery.discover_all()
        cls.graph = ModuleGraph(cls.profiles)
        cls.risk_engine = RiskEngine(cls.profiles)

    def test_01_canonical_models_serialization(self):
        """Validates Pydantic-like serialization and validation of domain contracts."""
        feat = Feature(
            feature_id="F_TEST_1",
            name="Instant Faucet",
            description="Allows test USDC claiming",
            category="Funding",
            business_criticality=9.0
        )
        d = feat.model_dump()
        self.assertEqual(d["feature_id"], "F_TEST_1")
        self.assertEqual(d["name"], "Instant Faucet")

        json_str = feat.model_dump_json()
        self.assertIn('"feature_id": "F_TEST_1"', json_str)

        reloaded = Feature.model_validate(d)
        self.assertEqual(reloaded.feature_id, feat.feature_id)

    def test_02_source_discovery_all_nine_modules(self):
        """Verifies deterministic extraction of all 9 modules from specs."""
        self.assertEqual(len(self.profiles), 9)
        expected_modules = [
            "m1_onboarding", "m2_funds", "m3_market_data", "m4_order_entry",
            "m5_order_management", "m6_ui_layout", "m7_interaction_resilience",
            "m8_account_settings", "m9_sdk_testing"
        ]
        for mod in expected_modules:
            self.assertIn(mod, self.profiles)
            p = self.profiles[mod]
            self.assertTrue(len(p.features) > 0, f"Module {mod} should have extracted features")
            self.assertTrue(len(p.existing_tests) > 0, f"Module {mod} should have test references")

    def test_03_knowledge_graph_and_dependencies(self):
        """Validates graph edges, blast radius, and dependency queries."""
        # Order entry depends on m1_onboarding, m2_funds, m3_market_data
        deps = self.graph.get_upstream_dependencies("m4_order_entry")
        self.assertIn("m1_onboarding", deps)
        self.assertIn("m2_funds", deps)

        # Blast radius of m1_onboarding (almost everything depends on auth)
        dependents = self.graph.get_downstream_dependents("m1_onboarding")
        self.assertTrue(len(dependents) >= 5)

        # Mermaid export
        mermaid = self.graph.export_mermaid()
        self.assertIn("flowchart TD", mermaid)
        self.assertIn("m4_order_entry", mermaid)

    def test_04_dynamic_risk_engine(self):
        """Validates dynamic risk formula and ranking."""
        scores = self.risk_engine.calculate_scores()
        for mod, score in scores.items():
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 100.0)

        ranked = self.risk_engine.get_ranked_modules()
        self.assertEqual(len(ranked), 9)
        # Funds and Order management should rank in the highest tiers
        top_modules = [r[0] for r in ranked[:3]]
        self.assertTrue("m2_funds" in top_modules or "m5_order_management" in top_modules)

        # Compute budget allocation
        budget = self.risk_engine.get_compute_allocation(100)
        self.assertEqual(sum(budget.values()), 100)

    def test_05_perspective_testing_agents(self):
        """Verifies hypothesis generation across API, UI, Security, Exploratory, and Reliability agents."""
        profile_funds = self.profiles["m2_funds"]

        # API Agent
        api_agent = APIAgent(profile_funds)
        api_tests = api_agent.generate_hypotheses(limit=5)
        self.assertTrue(len(api_tests) >= 3)
        self.assertTrue(any("A01" in t.id or "A02" in t.id for t in api_tests))

        # Security Agent
        sec_agent = SecurityAgent(profile_funds)
        sec_tests = sec_agent.generate_hypotheses(limit=5)
        self.assertTrue(len(sec_tests) >= 3)
        self.assertTrue(any("AUTHZ" in t.id or "IDOR" in t.category for t in sec_tests))

        # Exploratory Agent
        exp_agent = ExploratoryAgent(profile_funds)
        exp_tests = exp_agent.generate_hypotheses(limit=5)
        self.assertTrue(len(exp_tests) >= 3)

        # Reliability Agent
        rel_agent = ReliabilityAgent(profile_funds)
        rel_tests = rel_agent.generate_hypotheses(limit=3)
        self.assertTrue(len(rel_tests) >= 2)

    def test_06_mutation_engine_nine_strategies(self):
        """Verifies the 9 mutation strategies generate distinct variants with full provenance."""
        base_test = ScenarioGenerator.generate_e2e_trading_lifecycle()
        mutator = MutationEngine()
        mutations = mutator.generate_mutations(base_test)

        self.assertGreaterEqual(len(mutations), 5)
        for mut in mutations:
            self.assertEqual(mut.parent_test_id, base_test.id)
            self.assertIn("MUT", mut.id)
            self.assertTrue(len(mut.mutations) > 0)
            self.assertTrue(len(mut.calculate_fingerprint()) > 0)

    def test_07_godark_simulation_engine_rules_and_state(self):
        """Tests GoDark simulation engine rules: faucet, balance separation, orders, leverage, and protocol codes."""
        engine = GoDarkSimulationEngine()

        # Faucet request
        f_resp = engine.faucet_request("0x71C...a1F9")
        self.assertEqual(f_resp["status"], 200)
        self.assertEqual(f_resp["body"]["wallet_balance"], 2500.0)

        # Second faucet request rejected
        f_resp2 = engine.faucet_request("0x71C...a1F9")
        self.assertEqual(f_resp2["status"], 400)
        self.assertEqual(f_resp2["body"]["error"], "FAUCET_ALREADY_CLAIMED")

        # Deposit funds into trading balance
        token_a = "jwt_valid_user_a_1"
        dep_resp = engine.deposit_funds(token_a, "USDC", 500.0)
        self.assertEqual(dep_resp["status"], 200)
        self.assertEqual(dep_resp["body"]["trading_balance"], 500.0)

        # Excessive decimals on deposit rejected
        bad_dep = engine.deposit_funds(token_a, "USDC", 10.1234567)
        self.assertEqual(bad_dep["status"], 400)
        self.assertEqual(bad_dep["body"]["error"], "EXCESSIVE_DECIMALS")

        # Order below min notional ($10) rejected with 2013
        small_ord = engine.place_order(token_a, {
            "symbol": "ETH-PERP",
            "side": "BUY",
            "order_type": "LIMIT",
            "quantity": 0.001,  # 0.001 * 3500 = $3.50 < $10
            "price": 3500.0,
            "leverage": 2
        })
        self.assertEqual(small_ord["status"], 400)
        self.assertEqual(small_ord["body"]["code"], 2013)

        # Leverage exceeds max (10x) rejected with 2008
        high_lev = engine.place_order(token_a, {
            "symbol": "ETH-PERP",
            "side": "BUY",
            "order_type": "LIMIT",
            "quantity": 0.1,
            "price": 3500.0,
            "leverage": 25  # > 10
        })
        self.assertEqual(high_lev["status"], 400)
        self.assertEqual(high_lev["body"]["code"], 2008)

        # Valid market order executes and opens position
        valid_ord = engine.place_order(token_a, {
            "symbol": "ETH-PERP",
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": 0.1,
            "leverage": 5
        })
        self.assertEqual(valid_ord["status"], 200)
        self.assertIn("user_a_ETH-PERP", engine.positions)

        # Check positions UPL and Liq Price
        pos = engine.positions["user_a_ETH-PERP"]
        self.assertEqual(pos["side"], "LONG")
        self.assertLess(pos["liq_price"], pos["entry_price"])

        # Close position
        close_resp = engine.close_position(token_a, "ETH-PERP")
        self.assertEqual(close_resp["status"], 200)
        self.assertNotIn("user_a_ETH-PERP", engine.positions)

    def test_08_security_testing_policy_and_boundary(self):
        """Verifies security runner stops destructive payloads while executing controlled probes."""
        # Validate allowed probe
        self.assertTrue(SecurityTestingPolicy.validate_payload("' OR '1'='1"))
        # Validate blocked destructive payload
        self.assertFalse(SecurityTestingPolicy.validate_payload("DROP TABLE users;--"))

        engine = GoDarkSimulationEngine()
        sec_runner = SecurityRunner(engine)

        test = TestCase(
            id="SEC-TEST-001",
            module_id="m2_funds",
            category="authorization_idor",
            hypothesis="User A attempts to inspect User B's positions",
            execution_type="security",
            parameters={"actor": "user_a", "target_user": "user_b"}
        )
        evidence = sec_runner.execute(test)
        self.assertEqual(evidence.response["status_code"], 403)
        self.assertEqual(evidence.response["body"]["code"], 1403)

    def test_09_qa_judge_and_evolution_loop(self):
        """Verifies QA Judge evaluation and adaptive follow-up experiment generation."""
        judge = QAJudge()

        # Mock an unexpected 500 error on duplicate request
        test = TestCase(
            id="EXP-183",
            module_id="m2_funds",
            category="idempotency",
            hypothesis="Duplicate payment request",
            execution_type="api",
            parameters={"variant": "duplicate_request"}
        )
        failed_evidence = Evidence(
            request={"endpoint": "/api/v1/funds/deposit"},
            response={"status_code": 500, "body": {"error": "Internal Server Error"}},
            logs=["500 Internal Server Error"],
            execution_time_ms=120.0
        )

        res = judge.judge(test, failed_evidence)
        self.assertEqual(res.status, TestStatus.FAIL.value)
        self.assertIsNotNone(res.reproduction_recipe)

        # Trigger Adaptive Evolution Loop
        loop = EvolutionLoop()
        experiments = loop.evolve_follow_up_experiments(test, res)
        # Should generate 183-A through 183-F
        self.assertEqual(len(experiments), 6)
        self.assertEqual(experiments[0].id, "EXP-183-A")
        self.assertEqual(experiments[1].id, "EXP-183-B")
        self.assertEqual(experiments[4].id, "EXP-183-E")

    def test_10_orchestrator_autonomous_exploration(self):
        """Tests end-to-end autonomous exploration of a module (killer capability)."""
        orchestrator = QAOrchestrator()
        report = orchestrator.explore("m2_funds", depth=2, test_budget=20)

        self.assertEqual(report.module_id, "m2_funds")
        self.assertGreater(report.tests_generated, 50)
        self.assertEqual(report.tests_executed, 20)
        self.assertGreater(len(report.findings), 0)
        self.assertGreater(len(report.coverage_gaps), 0)

    def test_11_first_class_invariants_and_verdict_engine(self):
        """Verifies formal invariant evaluation and deterministic verdict rendering."""
        from aiqa.src.evaluation.invariant_engine import InvariantEngine
        from aiqa.src.evaluation.verdict_engine import VerdictEngine

        inv_engine = InvariantEngine()
        test = TestCase(
            id="TEST-INV-001",
            module_id="m2_funds",
            category="withdrawal",
            workflow="WF_FUNDS_WITHDRAW",
            hypothesis="Withdrawal destination not whitelisted",
            execution_type="api",
            target_invariants=["FUNDS-INV-003"]
        )
        bad_evidence = Evidence(
            request={"body": {"destination": "0x888...victim_dest", "amount": 100.0}},
            response={"status_code": 200, "body": {"success": True}},  # Illegitimately accepted!
            logs=["Withdrawal succeeded to victim dest"],
            execution_time_ms=50.0
        )
        passed, violated = inv_engine.evaluate_invariants(test, bad_evidence)
        self.assertIn("FUNDS-INV-003", violated)

        status, reason, severity = VerdictEngine.render_verdict(
            test=test,
            evidence=bad_evidence,
            oracle_status="PASS",
            oracle_reason="HTTP 200",
            violated_invariants=violated
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(severity, "CRITICAL")
        self.assertIn("INVARIANT VIOLATION", reason)

    def test_12_policy_gate_security_and_performance(self):
        """Verifies policy gates for security (destructive payload rejection) and performance (clamping)."""
        from aiqa.src.execution.policy_gate import SecurityExecutionPolicy, PerformanceExecutionPolicy

        sec_policy = SecurityExecutionPolicy()
        safe_test = TestCase(id="SEC-SAFE", module_id="m1_onboarding", category="auth", hypothesis="safe probe", parameters={"probes": ["' OR '1'='1"]})
        self.assertTrue(sec_policy.validate(safe_test).approved)

        unsafe_test = TestCase(id="SEC-UNSAFE", module_id="m1_onboarding", category="auth", hypothesis="destructive probe", parameters={"probes": ["DROP TABLE users;--"]})
        decision = sec_policy.validate(unsafe_test)
        self.assertFalse(decision.approved)
        self.assertIn("POLICY BREACH", decision.reason)

        perf_policy = PerformanceExecutionPolicy(max_virtual_users=100)
        extreme_load = TestCase(id="PERF-LOAD", module_id="m4_order_entry", category="load", hypothesis="extreme users", parameters={"virtual_users": 500, "duration_seconds": 60})
        perf_decision = perf_policy.validate(extreme_load)
        self.assertTrue(perf_decision.approved)
        self.assertEqual(perf_decision.sanitized_parameters["virtual_users"], 100)


if __name__ == "__main__":
    unittest.main()
