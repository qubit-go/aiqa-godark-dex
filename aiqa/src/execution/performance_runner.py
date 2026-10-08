"""
Performance Test Runner for AIQA.
Simulates concurrent workload scenarios through an explicit Performance Policy Gate.
Calculates statistical latency distributions (p50, p90, p95, p99) and verifies SLO assertions.
Emits structured EvidenceBundle.
"""

import time
import random
import hashlib
from typing import Dict, Any, List, Optional
from aiqa.src.knowledge.models import (
    TestCase, EvidenceBundle, HTTPEvent, LogEntry, Metrics
)
from aiqa.src.execution.policy_gate import PerformancePolicy


class PerformanceRunner:
    """Simulates workload execution and evaluates statistical latency metrics under policy bounds."""

    def __init__(self, policy: Optional[PerformancePolicy] = None):
        self.policy = policy or PerformancePolicy()

    def execute(self, test: TestCase) -> EvidenceBundle:
        """Executes a performance workload model through the policy gate."""
        start_time = time.time()
        log_entries = [LogEntry(level="INFO", message=f"Policy Gate evaluating performance proposal: {test.id}", source="PerformanceRunner")]

        gate_decision = self.policy.evaluate(test) if hasattr(self.policy, "evaluate") else self.policy.validate(test)
        params = gate_decision.sanitized_parameters or test.parameters
        scenario = params.get("scenario", "default_load")
        users = params.get("virtual_users", 50)
        assertions = params.get("assertions", {})

        policy_decision_record = {
            "approved": gate_decision.approved,
            "policy_name": getattr(gate_decision, "policy_name", "PerformancePolicy"),
            "reason": gate_decision.reason
        }

        log_entries.append(LogEntry(level="INFO", message=f"Policy Gate: {gate_decision.reason}", source="PerformanceRunner"))
        log_entries.append(LogEntry(level="INFO", message=f"Starting performance workload: {scenario} (VUs={users})", source="PerformanceRunner"))

        sample_latencies: List[float] = []
        errors = 0
        total_requests = min(500, users * 10)

        for _ in range(total_requests):
            if "burst" in scenario:
                base = random.gauss(85.0, 30.0)
            else:
                base = random.gauss(45.0, 15.0)

            lat = max(10.0, base)
            if random.random() < 0.002:
                lat += 300.0
                errors += 1
            sample_latencies.append(round(lat, 2))

        sample_latencies.sort()
        n = len(sample_latencies)
        p50 = sample_latencies[int(n * 0.50)]
        p90 = sample_latencies[int(n * 0.90)]
        p95 = sample_latencies[int(n * 0.95)]
        p99 = sample_latencies[int(n * 0.99)]
        error_rate = (errors / total_requests) * 100.0

        log_entries.append(LogEntry(level="INFO", message=f"Workload completed {total_requests} requests. p95={p95}ms, error_rate={error_rate:.2f}%", source="PerformanceRunner"))

        passed = True
        if "p95_latency_ms" in assertions and p95 > assertions["p95_latency_ms"]:
            passed = False
            log_entries.append(LogEntry(level="WARN", message=f"SLO BREACH: p95 ({p95}ms) exceeded threshold ({assertions['p95_latency_ms']}ms)", source="PerformanceRunner"))
        if "max_error_rate_pct" in assertions and error_rate > assertions["max_error_rate_pct"]:
            passed = False
            log_entries.append(LogEntry(level="WARN", message=f"SLO BREACH: error_rate ({error_rate:.2f}%) exceeded threshold ({assertions['max_error_rate_pct']}%)", source="PerformanceRunner"))

        duration_ms = (time.time() - start_time) * 1000.0
        http_evt = HTTPEvent(
            method="POST",
            url=test.endpoint or "/api/v1/workload/run",
            status_code=200 if passed else 429,
            request_body={"scenario": scenario, "parameters": params},
            response_body={
                "total_requests": total_requests,
                "p50_ms": p50,
                "p90_ms": p90,
                "p95_ms": p95,
                "p99_ms": p99,
                "error_rate_pct": error_rate,
                "slo_passed": passed
            },
            latency_ms=duration_ms
        )

        return EvidenceBundle(
            execution_id=f"perf_exec_{int(time.time()*1000)}",
            test_id=test.id,
            policy_decision=policy_decision_record,
            http_events=[http_evt],
            logs=log_entries,
            metrics=Metrics(execution_time_ms=duration_ms, network_calls_count=total_requests),
            timestamps=[start_time, time.time()],
            hashes={"slo_hash": hashlib.sha256(f"p95:{p95}:err:{error_rate}".encode("utf-8")).hexdigest()[:16]}
        )
