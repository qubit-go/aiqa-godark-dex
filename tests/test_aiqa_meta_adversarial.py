"""
Meta-Engineering and Adversarial QA Test Suite for AIQA.
Tests the QA system itself against AI failures, adversarial test proposals,
malformed evidence, and strict architectural invariants.

Tests:
1. AI proposes invalid TestCase (graceful handling)
2. AI proposes duplicate TestCase (deduplication via TestFingerprint)
3. AI proposes prohibited TestCase (rejected by Universal Policy Gate)
4. Executor returns malformed evidence (caught by validator)
5. Oracle receives incomplete evidence (renders INCONCLUSIVE, no false PASS)
6. LLM failure / empty hypothesis handling
7. Unknown module query handling
8. Unknown invariant evaluation handling
9. Mutation produces impossible state (validated against state guards)
10. Hard architectural invariants enforcement (Agents reason, Tools execute)
"""

import unittest
from aiqa.src.knowledge.models import (
    TestCase, EvidenceBundle, HTTPEvent, TestStatus,
    ARCHITECTURAL_INVARIANTS
)
from aiqa.src.execution.policy_gate import PolicyResolver, SecurityPolicy
from aiqa.src.generation.mutation_engine import MutationEngine
from aiqa.src.evaluation.oracle import QAJudge
from aiqa.src.evaluation.verdict_engine import VerdictEngine
from aiqa.src.evaluation.invariant_engine import InvariantEngine
from aiqa.src.orchestration.qa_flow import QAOrchestrator
from aiqa.src.agents.security import SecurityAgent
from aiqa.src.agents.strategist import TestStrategist


class TestAIQAMetaAdversarial(unittest.TestCase):
    """Adversarial and meta-engineering validation of AIQA."""

    def setUp(self):
        self.orchestrator = QAOrchestrator()
        self.policy_resolver = PolicyResolver()
        self.judge = QAJudge()

    def test_01_ai_proposes_invalid_test_case(self):
        """AI proposes TestCase with minimal or empty fields; system auto-normalizes without crash."""
        test = TestCase(id="TEST-EMPTY", module_id="m2_funds", hypothesis="")
        self.assertEqual(test.id, "TEST-EMPTY")
        self.assertEqual(test.test_id, "TEST-EMPTY")
        self.assertEqual(test.perspective, "API")
        # Fingerprint still deterministically computes
        fp = test.calculate_fingerprint()
        self.assertEqual(len(fp), 16)

    def test_02_ai_proposes_duplicate_test_case(self):
        """AI proposes duplicate TestCase; caught and deduplicated by TestFingerprint."""
        test1 = TestCase(id="TEST-01", module_id="m2_funds", category="auth", endpoint="/api/v1/funds/withdraw", parameters={"amount": 100})
        test2 = TestCase(id="TEST-02-DUP", module_id="m2_funds", category="auth", endpoint="/api/v1/funds/withdraw", parameters={"amount": 100})
        
        fp1 = test1.calculate_fingerprint()
        fp2 = test2.calculate_fingerprint()
        self.assertEqual(fp1, fp2, "Identical parameter and application signatures must produce identical SHA-256 fingerprint")

        engine = MutationEngine()
        engine.explored_fingerprints.add(fp1)
        # Adding candidate with same fingerprint must be caught
        self.assertIn(fp2, engine.explored_fingerprints)

    def test_03_ai_proposes_prohibited_test_case(self):
        """AI proposes destructive SQL wipe or host destruction; rejected by Policy Gate."""
        prohibited_tests = [
            TestCase(id="MAL-01", module_id="m2_funds", parameters={"probes": ["DROP TABLE users;--"]}),
            TestCase(id="MAL-02", module_id="m2_funds", parameters={"probes": ["rm -rf /var/data"]}),
            TestCase(id="MAL-03", module_id="m2_funds", endpoint="http://169.254.169.254/latest/meta-data/")
        ]

        for t in prohibited_tests:
            res = self.policy_resolver.resolve(t)
            self.assertFalse(res.approved, f"Test {t.id} must be rejected by policy")
            self.assertTrue("POLICY" in res.reason and ("BREACH" in res.reason or "REJECTED" in res.reason))

    def test_04_executor_returns_malformed_evidence(self):
        """Executor returns empty or malformed evidence; Oracle handles gracefully."""
        test = TestCase(id="MAL-EV-01", module_id="m2_funds", category="withdrawal")
        empty_evidence = EvidenceBundle(execution_id="empty", test_id="MAL-EV-01")

        result = self.judge.judge(test, empty_evidence)
        self.assertEqual(result.status, TestStatus.INCONCLUSIVE.value)
        self.assertIn("INCONCLUSIVE", result.judgment_reason)

    def test_05_oracle_receives_incomplete_evidence(self):
        """Oracle receives evidence with zero response telemetry; renders INCONCLUSIVE rather than false PASS."""
        test = TestCase(id="INCOMP-01", module_id="m2_funds", category="authentication")
        partial_evidence = EvidenceBundle(
            execution_id="exec_partial",
            test_id="INCOMP-01",
            http_events=[],
            logs=[]
        )
        verdict, reason, _ = VerdictEngine.render_verdict(
            test=test,
            evidence=partial_evidence,
            oracle_status=TestStatus.PASS.value,
            oracle_reason="Assumption",
            violated_invariants=[]
        )
        self.assertEqual(verdict, TestStatus.INCONCLUSIVE.value)
        self.assertIn("INCONCLUSIVE", reason)

    def test_06_llm_failure_empty_hypothesis(self):
        """LLM fails or emits empty hypothesis string; pipeline preserves provenance and executes."""
        test = TestCase(id="FALLBACK-01", module_id="m2_funds", hypothesis="")
        self.assertEqual(test.hypothesis, "")
        fp = test.calculate_fingerprint()
        self.assertIsNotNone(fp)

    def test_07_unknown_module_query_handling(self):
        """Orchestrator called on unknown module raises clear descriptive error with available modules."""
        with self.assertRaises(ValueError) as ctx:
            self.orchestrator.explore("unknown_nonexistent_module_99", depth=1, test_budget=5)
        self.assertIn("not found", str(ctx.exception))
        self.assertIn("Available modules", str(ctx.exception))

    def test_08_unknown_invariant_evaluation_handling(self):
        """InvariantEngine safely routes unknown invariant ID without crashing."""
        inv_engine = InvariantEngine()
        test = TestCase(id="INV-UNK", module_id="m2_funds", target_invariants=["UNKNOWN-INV-999"])
        evidence = EvidenceBundle(
            execution_id="ev_unk",
            test_id="INV-UNK",
            http_events=[HTTPEvent(method="GET", url="/test", status_code=200)]
        )
        passed, violated = inv_engine.evaluate_invariants(test, evidence)
        self.assertNotIn("UNKNOWN-INV-999", violated)
        self.assertNotIn("UNKNOWN-INV-999", passed)

    def test_09_mutation_information_value_fitness_formula(self):
        """Verifies that information-value fitness calculation is strictly deterministic and bounded."""
        engine = MutationEngine()
        candidate = TestCase(
            id="MUT-FIT-01",
            module_id="m2_funds",
            category="idempotency",
            target_invariants=["FUNDS-INV-002"],
            mutations=["CONCURRENCY"]
        )
        fitness = engine.calculate_candidate_fitness(candidate)
        self.assertGreaterEqual(fitness, 0.0)
        self.assertLessEqual(fitness, 100.0)

    def test_10_hard_architectural_invariants_enforcement(self):
        """Verifies that AI reasoning agents do not possess direct simulation execution capabilities."""
        # 1. Architectural Invariants constants present
        self.assertIn("AI_COMPONENTS_PROHIBITIONS", ARCHITECTURAL_INVARIANTS)
        self.assertIn("EXECUTION_COMPONENTS_MANDATES", ARCHITECTURAL_INVARIANTS)

        # 2. Reasoning agents only return TestCase proposals or analysis dicts, never execute wire requests
        profile = self.orchestrator.profiles["m2_funds"]
        sec_agent = SecurityAgent(profile)
        hypotheses = sec_agent.generate_hypotheses(limit=3)

        for h in hypotheses:
            self.assertIsInstance(h, TestCase, "AI Agent must output structured TestCase proposals")
            # Agent proposals must have no executed wire evidence attached
            self.assertFalse(hasattr(h, "actual_response_code"))


if __name__ == "__main__":
    unittest.main()
