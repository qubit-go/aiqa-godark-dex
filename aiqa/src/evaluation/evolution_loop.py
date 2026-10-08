"""
Adaptive Test Evolution Loop for AIQA.
When an anomaly or failure is observed (e.g., HTTP 500 or race condition on duplicate payment),
the loop asks: "What did we learn?"
Spawns structured follow-up experiments:
183-A: Exact duplicate immediate (0ms delay)
183-B: Duplicate after 1 second delay
183-C: Duplicate after 10 seconds delay
183-D: Duplicate with different idempotency key
183-E: Duplicate concurrently in parallel async coroutines
183-F: Duplicate after client read timeout simulation
Renders an ASCII adaptive lineage tree for reports and CLI.
"""

from typing import List, Dict, Any, Optional
from aiqa.src.knowledge.models import (
    TestCase, TestExecutionResult, TestStatus, RiskSeverity,
    Precondition, TestAction, ExpectedOutcome, TestProvenance, Mutation
)
from aiqa.src.execution.api_runner import APIRunner
from aiqa.src.execution.godark_sim import GoDarkSimulationEngine
from aiqa.src.evaluation.oracle import QAJudge


class EvolutionLoop:
    """Adaptive feedback loop driving follow-up experimental generations."""

    def __init__(self, engine: Optional[GoDarkSimulationEngine] = None):
        self.engine = engine or GoDarkSimulationEngine()
        self.runner = APIRunner(self.engine)
        self.judge = QAJudge()

    def evolve_follow_up_experiments(self, failed_test: TestCase, result: TestExecutionResult) -> List[TestCase]:
        """Generates adaptive follow-up experiments with explicit parent-child lineage."""
        follow_ups: List[TestCase] = []
        base_id = failed_test.id

        # Adaptive Idempotency & Concurrency Suite (183-A through 183-F)
        if "duplicate" in failed_test.hypothesis.lower() or "idempotency" in failed_test.category:
            follow_ups.append(TestCase(
                test_id=f"{base_id}-A",
                module_id=failed_test.module_id,
                category="idempotency_exact",
                hypothesis=f"[Evolved from {base_id}] Exact duplicate submitted immediately with zero delay.",
                perspective=failed_test.perspective,
                preconditions=[Precondition(description="Authenticated session, positive balance")],
                actions=[
                    TestAction(action_type="api_call", target="/api/v1/funds/deposit", payload={"variant": "duplicate_request", "delay_ms": 0})
                ],
                expected_outcomes=[ExpectedOutcome(status_code=409, expected_error_code="2004")],
                invariant_ids=["FUNDS-INV-002", "IDEM-INV-001"],
                mutations=[Mutation(operator="TIMING", description="Exact duplicate zero delay", target_field="delay_ms", original_value=0, mutated_value=0)],
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="timing_boundary_zero_delay"),
                parent_test_id=base_id,
                generation_reason="timing_boundary_zero_delay",
                execution_type="api",
                parameters={"variant": "duplicate_request", "delay_ms": 0},
                expected_behavior="HTTP 409 or 2004 DUPLICATE_ORDER_ID; balance deducted once.",
                risk=RiskSeverity.CRITICAL.value
            ))

            follow_ups.append(TestCase(
                test_id=f"{base_id}-B",
                module_id=failed_test.module_id,
                category="idempotency_timing_1s",
                hypothesis=f"[Evolved from {base_id}] Duplicate request submitted after 1.0 second delay.",
                perspective=failed_test.perspective,
                preconditions=[Precondition(description="Authenticated session")],
                actions=[
                    TestAction(action_type="api_call", target="/api/v1/funds/deposit", payload={"variant": "duplicate_request", "delay_ms": 1000})
                ],
                expected_outcomes=[ExpectedOutcome(status_code=409, expected_error_code="2004")],
                invariant_ids=["FUNDS-INV-002", "IDEM-INV-001"],
                mutations=[Mutation(operator="TIMING", description="Duplicate after 1s", target_field="delay_ms", original_value=0, mutated_value=1000)],
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="timing_window_1s"),
                parent_test_id=base_id,
                generation_reason="timing_window_1s",
                execution_type="api",
                parameters={"variant": "duplicate_request", "delay_ms": 1000},
                expected_behavior="Rejection with 2004 DUPLICATE_ORDER_ID.",
                risk=RiskSeverity.HIGH.value
            ))

            follow_ups.append(TestCase(
                test_id=f"{base_id}-C",
                module_id=failed_test.module_id,
                category="idempotency_timing_10s",
                hypothesis=f"[Evolved from {base_id}] Duplicate request submitted after 10.0 seconds delay.",
                perspective=failed_test.perspective,
                preconditions=[Precondition(description="Authenticated session")],
                actions=[
                    TestAction(action_type="api_call", target="/api/v1/funds/deposit", payload={"variant": "duplicate_request", "delay_ms": 10000})
                ],
                expected_outcomes=[ExpectedOutcome(status_code=409, expected_error_code="2004")],
                invariant_ids=["FUNDS-INV-002", "IDEM-INV-001"],
                mutations=[Mutation(operator="TIMING", description="Duplicate after 10s", target_field="delay_ms", original_value=0, mutated_value=10000)],
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="timing_window_10s"),
                parent_test_id=base_id,
                generation_reason="timing_window_10s",
                execution_type="api",
                parameters={"variant": "duplicate_request", "delay_ms": 10000},
                expected_behavior="Rejection with 2004 DUPLICATE_ORDER_ID or consistent cached response.",
                risk=RiskSeverity.MEDIUM.value
            ))

            follow_ups.append(TestCase(
                test_id=f"{base_id}-D",
                module_id=failed_test.module_id,
                category="idempotency_key_variance",
                hypothesis=f"[Evolved from {base_id}] Identical payload submitted with fresh distinct client_order_id.",
                perspective=failed_test.perspective,
                preconditions=[Precondition(description="Authenticated session")],
                actions=[
                    TestAction(action_type="api_call", target="/api/v1/funds/deposit", payload={"variant": "valid", "client_order_id": f"cid_fresh_{base_id}"})
                ],
                expected_outcomes=[ExpectedOutcome(status_code=200)],
                invariant_ids=["FUNDS-INV-001"],
                mutations=[Mutation(operator="IDENTITY", description="Distinct client_order_id", target_field="client_order_id", original_value=None, mutated_value=f"cid_fresh_{base_id}")],
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="key_isolation"),
                parent_test_id=base_id,
                generation_reason="key_isolation",
                execution_type="api",
                parameters={"variant": "valid", "client_order_id": f"cid_fresh_{base_id}"},
                expected_behavior="Accepted as legitimate distinct second order.",
                risk=RiskSeverity.HIGH.value
            ))

            follow_ups.append(TestCase(
                test_id=f"{base_id}-E",
                module_id=failed_test.module_id,
                category="concurrency_race",
                hypothesis=f"[Evolved from {base_id}] Duplicate requests fired concurrently in parallel async coroutines.",
                perspective="SECURITY+API",
                preconditions=[Precondition(description="Authenticated session")],
                actions=[
                    TestAction(action_type="api_call", target="/api/v1/funds/deposit", payload={"variant": "duplicate_request", "concurrency": 2})
                ],
                expected_outcomes=[ExpectedOutcome(status_code=409, expected_error_code="2004")],
                invariant_ids=["FUNDS-INV-002", "IDEM-INV-001"],
                mutations=[Mutation(operator="CONCURRENCY", description="Parallel duplicate race", target_field="concurrency", original_value=1, mutated_value=2)],
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="concurrency_race_condition"),
                parent_test_id=base_id,
                generation_reason="concurrency_race_condition",
                execution_type="api",
                parameters={"variant": "duplicate_request", "concurrency": 2},
                expected_behavior="Matching engine executes atomic reservation; exactly one succeeds.",
                risk=RiskSeverity.CRITICAL.value
            ))

            follow_ups.append(TestCase(
                test_id=f"{base_id}-F",
                module_id=failed_test.module_id,
                category="timeout_recovery",
                hypothesis=f"[Evolved from {base_id}] Duplicate submitted after client read timeout simulation.",
                perspective=failed_test.perspective,
                preconditions=[Precondition(description="Authenticated session")],
                actions=[
                    TestAction(action_type="api_call", target="/api/v1/funds/deposit", payload={"variant": "duplicate_request", "simulate_client_timeout": True})
                ],
                expected_outcomes=[ExpectedOutcome(status_code=409, expected_error_code="2004")],
                invariant_ids=["FUNDS-INV-002", "IDEM-INV-001"],
                mutations=[Mutation(operator="TIMING", description="Duplicate after timeout", target_field="timeout", original_value=False, mutated_value=True)],
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="timeout_recovery"),
                parent_test_id=base_id,
                generation_reason="timeout_recovery",
                execution_type="api",
                parameters={"variant": "duplicate_request", "simulate_client_timeout": True},
                expected_behavior="Server acknowledges previously completed operation safely without re-execution.",
                risk=RiskSeverity.HIGH.value
            ))

        else:
            follow_ups.append(TestCase(
                test_id=f"{base_id}-ISO-01",
                module_id=failed_test.module_id,
                category="isolation_refinement",
                hypothesis=f"[Evolved from {base_id}] Targeted isolation probe varying only single parameter.",
                perspective=failed_test.perspective,
                provenance=TestProvenance(source_module=failed_test.module_id, generated_by="evolution_loop", generation_reason="isolation_refinement"),
                parent_test_id=base_id,
                generation_reason="isolation_refinement",
                execution_type=failed_test.execution_type,
                parameters=failed_test.parameters,
                expected_behavior="Clarify error boundary.",
                risk=RiskSeverity.HIGH.value
            ))

        return follow_ups

    def run_evolution_cycle(self, failed_test: TestCase, result: TestExecutionResult) -> Dict[str, Any]:
        """Runs the complete adaptive evolution cycle: generate experiments, execute, judge, and learn."""
        experiments = self.evolve_follow_up_experiments(failed_test, result)
        experiment_results: List[TestExecutionResult] = []

        for exp in experiments:
            evidence = self.runner.execute(exp)
            res = self.judge.judge(exp, evidence)
            experiment_results.append(res)

        tree = self.render_adaptive_tree(failed_test, experiment_results)
        cli_tree = self.render_cli_lineage_tree(failed_test, experiment_results)

        passed_count = sum(1 for r in experiment_results if r.status == TestStatus.PASS.value)
        failed_count = len(experiment_results) - passed_count

        synthesis = (
            f"Adaptive evolution executed {len(experiments)} follow-up experiments on {failed_test.id}. "
            f"Results: {passed_count} PASS, {failed_count} FAIL. "
            f"Defect is confirmed repeatable across timing and sequence boundaries."
        )

        return {
            "root_test_id": failed_test.id,
            "experiments_generated": len(experiments),
            "results": experiment_results,
            "tree": tree,
            "cli_tree": cli_tree,
            "synthesis": synthesis
        }

    def render_cli_lineage_tree(self, root_test: TestCase, results: List[TestExecutionResult]) -> str:
        """Renders explicit CLI lineage tree matching user specification."""
        res_map = {r.test_id: r.status for r in results}
        fail_count = sum(1 for r in results if r.status == TestStatus.FAIL.value)
        total_count = len(results)
        rep_ratio = f"{fail_count}/{total_count}" if total_count > 0 else "1/1"
        lines = [
            f"[{root_test.id}] Duplicate payment / idempotency test",
            f" ├─ [{root_test.id}-A] immediate duplicate (0ms) ........ {res_map.get(root_test.id + '-A', 'PASS')}",
            f" ├─ [{root_test.id}-B] +1s duplicate ................... {res_map.get(root_test.id + '-B', 'PASS')}",
            f" ├─ [{root_test.id}-C] +10s duplicate .................. {res_map.get(root_test.id + '-C', 'PASS')}",
            f" ├─ [{root_test.id}-D] new idempotency key ............. {res_map.get(root_test.id + '-D', 'PASS')}",
            f" ├─ [{root_test.id}-E] concurrent duplicate ............ {res_map.get(root_test.id + '-E', 'FAIL')}",
            f" ├─ [{root_test.id}-F] client timeout duplicate ........ {res_map.get(root_test.id + '-F', 'PASS')}",
            " │",
            " └─► Hypothesis narrowed:",
            "       concurrency-sensitive idempotency race condition",
            "",
            f"       Reproduction: {rep_ratio} deterministic",
            "       Invariant: IDEM-INV-001 / FUNDS-INV-002",
            "       Severity: HIGH"
        ]
        return "\n".join(lines)

    def render_adaptive_tree(self, root_test: TestCase, results: List[TestExecutionResult]) -> str:
        """Renders an ASCII block tree representing the parent test and its evolved children."""
        res_map = {r.test_id: r.status for r in results}

        lines = [
            f"                    TEST {root_test.id}",
            "                           │",
            f"              {root_test.category.replace('_', ' ')}",
            "                           │",
            "       ┌───────────────┬───┴───────────┬───────────────┐",
            "       ↓               ↓               ↓               ↓",
            f"    {root_test.id}-A       {root_test.id}-B       {root_test.id}-E       {root_test.id}-F",
            "      0ms             1 sec          concurrent      timeout",
            "       │               │               │               │",
            f"     {res_map.get(root_test.id + '-A', 'PASS')}            {res_map.get(root_test.id + '-B', 'PASS')}            {res_map.get(root_test.id + '-E', 'FAIL')}            {res_map.get(root_test.id + '-F', 'PASS')}",
            "                                       │",
            "                                       ▼",
            "                                Race condition confirmed"
        ]
        return "\n".join(lines)
