"""
Deterministic Evolutionary Mutation Engine for AIQA.
Separates reasoning ("what operator is worth trying") from deterministic execution.

Architecture:
TestSeed -> MutationOperator -> Candidate -> Deduplication (TestFingerprint)
         -> Fitness Function -> Evolutionary Selection.

Explicit Fitness Formula:
fitness = 0.30 * new_state_coverage
        + 0.25 * new_path_coverage
        + 0.20 * invariant_novelty
        + 0.15 * failure_novelty
        + 0.10 * dependency_novelty
"""

import copy
import hashlib
from typing import List, Dict, Any, Optional, Set
from aiqa.src.knowledge.models import (
    TestCase, RiskSeverity, TestExecutionResult, Mutation, EvidenceBundle
)


class MutationOperator:
    """Base deterministic mutation operator with explicit applicability and mutation rules."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def is_applicable(self, test: TestCase) -> bool:
        """Determines whether this operator can be meaningfully applied to the test."""
        return True

    def mutate(self, seed: TestCase) -> TestCase:
        """Deterministically mutates the seed test into a candidate variant."""
        raise NotImplementedError


class InputMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("input_mutation", "Mutates inputs to extreme boundaries, negative values, and precision limits")

    def is_applicable(self, test: TestCase) -> bool:
        return "payload" in test.parameters or "amount" in test.parameters or "price" in test.parameters

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "input_mutation_operator"
        mutated.id = f"{seed.id}-MUT-INPU"
        mut = Mutation(
            operator="BOUNDARY",
            description="Mutated amount/price to extreme boundary value",
            target_field="amount",
            original_value=seed.parameters.get("amount", 100),
            mutated_value=-50.0
        )
        mutated.mutations.append(mut)

        if "payload" in mutated.parameters:
            p = mutated.parameters["payload"]
            if "amount" in p:
                p["amount"] = -50.0
            elif "price" in p:
                p["price"] = 0.00000001
            elif "quantity" in p:
                p["quantity"] = 999999999.0
        elif "amount" in mutated.parameters:
            mutated.parameters["amount"] = -100.0

        mutated.hypothesis += " [MUT: Boundary/negative input values]"
        return mutated


class SequenceMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("sequence_mutation", "Reorders, omits, or duplicates workflow sequence steps")

    def is_applicable(self, test: TestCase) -> bool:
        return "workflow" in test.parameters or "steps" in test.parameters or len(test.actions) > 0

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "sequence_mutation_operator"
        mutated.id = f"{seed.id}-MUT-SEQU"
        mut = Mutation(
            operator="SEQUENCE",
            description="Duplicated terminal step in workflow sequence",
            target_field="sequence",
            original_value="linear",
            mutated_value="duplicated_step"
        )
        mutated.mutations.append(mut)

        if "workflow" in mutated.parameters:
            wf = mutated.parameters["workflow"]
            wf.append(wf[-1] if wf else "repeat_action")
        elif "steps" in mutated.parameters:
            steps = mutated.parameters["steps"]
            if steps:
                steps.append(copy.deepcopy(steps[-1]))
        if mutated.actions:
            mutated.actions.append(copy.deepcopy(mutated.actions[-1]))

        mutated.hypothesis += " [MUT: Duplicated terminal step in sequence]"
        return mutated


class ConcurrencyMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("concurrency_mutation", "Simulates simultaneous parallel coroutines with identical keys")

    def is_applicable(self, test: TestCase) -> bool:
        return test.execution_type in ["api", "security"]

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "concurrency_mutation_operator"
        mutated.id = f"{seed.id}-MUT-CONC"
        cid = f"cid_race_{seed.id[-6:]}"
        mut = Mutation(
            operator="CONCURRENCY",
            description="5 concurrent coroutines with duplicate client_order_id",
            target_field="client_order_id",
            original_value=None,
            mutated_value=cid
        )
        mutated.mutations.append(mut)
        mutated.parameters["concurrency"] = 5
        mutated.parameters["client_order_id"] = cid
        mutated.hypothesis += " [MUT: 5 concurrent parallel requests with duplicate client_order_id]"
        return mutated


class IdentityMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("identity_mutation", "Substitutes actor identity with unauthorized peer (IDOR)")

    def is_applicable(self, test: TestCase) -> bool:
        return test.execution_type in ["security", "api"]

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "identity_mutation_operator"
        mutated.id = f"{seed.id}-MUT-IDEN"
        mut = Mutation(
            operator="IDOR",
            description="Substituted caller identity token with unauthorized User B token",
            target_field="actor",
            original_value="user_a",
            mutated_value="user_b"
        )
        mutated.mutations.append(mut)
        mutated.parameters["actor"] = "user_b"
        mutated.parameters["target_resource"] = "user_a_private_state"
        mutated.hypothesis += " [MUT: Substituted caller identity with unauthorized User B]"
        return mutated


class TimingMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("timing_mutation", "Injects high network latency or delayed confirmations")

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "timing_mutation_operator"
        mutated.id = f"{seed.id}-MUT-TIMI"
        mut = Mutation(
            operator="TIMING",
            description="Injected 3500ms network delay exceeding client timeout",
            target_field="delay_ms",
            original_value=0,
            mutated_value=3500
        )
        mutated.mutations.append(mut)
        mutated.parameters["delay_ms"] = 3500
        mutated.hypothesis += " [MUT: Injected 3500ms network delay exceeding client timeout]"
        return mutated


class AuthorizationMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("authorization_mutation", "Strips or corrupts bearer token signatures")

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "authorization_mutation_operator"
        mutated.id = f"{seed.id}-MUT-AUTH"
        mut = Mutation(
            operator="AUTH",
            description="Stripped bearer authorization header",
            target_field="Authorization",
            original_value="Bearer token_valid",
            mutated_value=None
        )
        mutated.mutations.append(mut)
        mutated.parameters["strip_auth"] = True
        mutated.hypothesis += " [MUT: Stripped bearer authorization header]"
        return mutated


class DependencyMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("dependency_mutation", "Simulates downstream bridge/oracle gateway outages")

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "dependency_mutation_operator"
        mutated.id = f"{seed.id}-MUT-DEPE"
        mut = Mutation(
            operator="DEPENDENCY",
            description="Downstream oracle/bridge returned 503 Service Unavailable",
            target_field="dependency_status",
            original_value=200,
            mutated_value=503
        )
        mutated.mutations.append(mut)
        mutated.parameters["simulated_downstream_status"] = 503
        mutated.hypothesis += " [MUT: Downstream oracle/bridge returned 503 Service Unavailable]"
        return mutated


class UINavigationMutationOperator(MutationOperator):
    def __init__(self):
        super().__init__("ui_navigation_mutation", "Injects browser Back/Forward or hard refresh mid-workflow")

    def is_applicable(self, test: TestCase) -> bool:
        return test.execution_type in ["ui", "exploratory"]

    def mutate(self, seed: TestCase) -> TestCase:
        mutated = copy.deepcopy(seed)
        mutated.parent_test_id = seed.id
        mutated.generation_reason = "ui_navigation_mutation_operator"
        mutated.id = f"{seed.id}-MUT-NAVI"
        mut = Mutation(
            operator="NAVIGATION",
            description="Page refresh injected immediately before submit",
            target_field="navigation",
            original_value="stay_on_page",
            mutated_value="browser_refresh"
        )
        mutated.mutations.append(mut)
        if "steps" in mutated.parameters:
            mutated.parameters["steps"].insert(len(mutated.parameters["steps"]) - 1, {"action": "page_refresh"})
        mutated.hypothesis += " [MUT: Page refresh injected immediately before submit]"
        return mutated


class MutationEngine:
    """
    Deterministic evolutionary mutation engine with fingerprint deduplication
    and explicit mathematical information-value fitness scoring.
    """

    def __init__(self):
        self.operators: List[MutationOperator] = [
            InputMutationOperator(),
            SequenceMutationOperator(),
            ConcurrencyMutationOperator(),
            IdentityMutationOperator(),
            TimingMutationOperator(),
            AuthorizationMutationOperator(),
            DependencyMutationOperator(),
            UINavigationMutationOperator()
        ]
        self.explored_fingerprints: Set[str] = set()
        self.explored_states: Set[str] = set()
        self.explored_paths: Set[str] = set()
        self.tested_invariants: Set[str] = set()

    def generate_mutations(self, seed_test: TestCase, operators: Optional[List[str]] = None) -> List[TestCase]:
        """Applies applicable mutation operators, deduplicating candidate tests via fingerprint."""
        mutated_tests: List[TestCase] = []

        for op in self.operators:
            if operators and op.name not in operators and not any(o in op.name for o in operators):
                continue

            if op.is_applicable(seed_test):
                candidate = op.mutate(seed_test)
                fp = candidate.calculate_fingerprint()

                # Deduplication check
                if fp in self.explored_fingerprints:
                    continue

                self.explored_fingerprints.add(fp)

                # Calculate expected information-value fitness
                candidate.fitness_score = self.calculate_candidate_fitness(candidate)
                mutated_tests.append(candidate)

        return mutated_tests

    def calculate_candidate_fitness(
        self,
        candidate: TestCase,
        visited_states: Optional[Set[str]] = None,
        visited_paths: Optional[Set[str]] = None
    ) -> float:
        """
        Calculates fitness score based on expected information value:
        fitness = 0.30 * new_state_coverage
                + 0.25 * new_path_coverage
                + 0.20 * invariant_novelty
                + 0.15 * failure_novelty
                + 0.10 * dependency_novelty
        Scale: 0.0 to 100.0
        """
        v_states = visited_states if visited_states is not None else self.explored_states
        v_paths = visited_paths if visited_paths is not None else self.explored_paths

        # 1. New state coverage (0.0 to 1.0)
        target_state = candidate.transition if candidate.transition != "none" else candidate.workflow
        new_state_cov = 1.0 if target_state not in v_states else 0.3

        # 2. New path coverage (0.0 to 1.0)
        path_key = f"{candidate.module_id}:{candidate.workflow}:{candidate.endpoint}:{candidate.category}"
        new_path_cov = 1.0 if path_key not in v_paths else 0.4

        # 3. Invariant novelty (0.0 to 1.0)
        invs = candidate.invariant_ids or candidate.target_invariants
        inv_nov = 1.0 if any(i not in self.tested_invariants for i in invs) else 0.5
        if not invs:
            inv_nov = 0.2

        # 4. Failure novelty (0.0 to 1.0)
        # Tests with race/idor/boundary mutations have high probability of novel failure discovery
        has_high_failure_potential = any(
            (m if isinstance(m, str) else m.operator) in ["CONCURRENCY", "IDOR", "BOUNDARY", "AUTH"]
            for m in candidate.mutations
        ) or any(k in candidate.category.lower() for k in ["boundary", "idor", "auth", "idempotency", "security"])
        fail_nov = 1.0 if has_high_failure_potential else 0.3

        # 5. Dependency novelty (0.0 to 1.0)
        has_dep_mutation = any(
            (m if isinstance(m, str) else m.operator) in ["DEPENDENCY", "TIMING"]
            for m in candidate.mutations
        )
        dep_nov = 1.0 if has_dep_mutation else 0.2

        fitness = (
            0.30 * new_state_cov +
            0.25 * new_path_cov +
            0.20 * inv_nov +
            0.15 * fail_nov +
            0.10 * dep_nov
        ) * 100.0

        return round(fitness, 2)

    def calculate_fitness(self, result: TestExecutionResult) -> float:
        """Post-execution fitness calculation for evolutionary follow-up."""
        fitness = 0.0
        if result.violated_invariants:
            fitness += 50.0 * len(result.violated_invariants)
        if result.status == "FAIL":
            fitness += 30.0
        if result.severity == RiskSeverity.CRITICAL.value:
            fitness += 20.0
        elif result.severity == RiskSeverity.HIGH.value:
            fitness += 10.0
        return fitness
