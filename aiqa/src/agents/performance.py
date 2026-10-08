"""
Performance Testing Agent for AIQA.
Infers workload models (normal load, ramp-up, burst traffic, database/oracle saturation).
Designs multi-phase performance experiments with explicit latency assertions (p95, p99, error_rate).
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import ModuleProfile, TestCase, RiskSeverity


class PerformanceAgent:
    """Infers workload models and creates structured load testing experiments."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def generate_hypotheses(self, limit: int = 5) -> List[TestCase]:
        """Generates realistic workload models and performance test scenarios."""
        tests = []
        mod_id = self.profile.module_id

        if "m4_order_entry" in mod_id or "m5_order_management" in mod_id:
            # High-frequency order burst scenario
            tests.append(TestCase(
                id=f"PERF-{mod_id.upper()}-BURST-001",
                module_id=mod_id,
                category="workload_burst",
                hypothesis="Market opening order surge: concurrent burst of 500 traders placing limit/market orders does not cause matching engine queue lockup or p95 > 250ms.",
                source=["Matching Engine Core", "M4 Flow D"],
                mutations=["traffic_burst_500_users"],
                execution_type="performance",
                parameters={
                    "scenario": "order_entry_burst",
                    "virtual_users": 500,
                    "ramp_up_seconds": 15,
                    "duration_seconds": 60,
                    "traffic_distribution": {
                        "place_limit_order": 0.65,
                        "place_market_order": 0.20,
                        "cancel_order": 0.15
                    },
                    "assertions": {
                        "p95_latency_ms": 250.0,
                        "p99_latency_ms": 600.0,
                        "max_error_rate_pct": 0.5
                    }
                },
                expected_behavior="p95 < 250ms, p99 < 600ms, error_rate < 0.5%, zero duplicate fills.",
                risk=RiskSeverity.HIGH.value,
                generated_by="performance_agent"
            ))

        elif "m3_market_data" in mod_id:
            # Real-time WebSocket streaming feed saturation
            tests.append(TestCase(
                id=f"PERF-{mod_id.upper()}-STREAM-002",
                module_id=mod_id,
                category="stream_throughput",
                hypothesis="Feed handler saturation: Pyth oracle broadcast bursts with 1,000 connected subscribers does not drop push frames or exceed 256 buffer backlog.",
                source=["M3 Flow C", "M9 Flow C", "Oracle feed worker"],
                mutations=["high_frequency_tick_stream"],
                execution_type="performance",
                parameters={
                    "scenario": "market_data_fanout",
                    "concurrent_subscribers": 1000,
                    "tick_frequency_hz": 50,
                    "duration_seconds": 30,
                    "assertions": {
                        "p95_latency_ms": 50.0,
                        "p99_latency_ms": 120.0,
                        "buffer_overflow_drop_pct": 0.0
                    }
                },
                expected_behavior="Subscriber fanout latency p95 < 50ms, zero socket dropouts.",
                risk=RiskSeverity.MEDIUM.value,
                generated_by="performance_agent"
            ))

        else:
            # Baseline REST API throughput
            tests.append(TestCase(
                id=f"PERF-{mod_id.upper()}-REST-003",
                module_id=mod_id,
                category="read_throughput",
                hypothesis=f"Sustained read throughput for {self.profile.name} under 200 req/sec maintains p95 < 150ms.",
                source=[self.profile.module_id, "API gateway"],
                mutations=["sustained_concurrency_200"],
                execution_type="performance",
                parameters={
                    "scenario": "steady_state_reads",
                    "virtual_users": 50,
                    "target_rps": 200,
                    "duration_seconds": 45,
                    "assertions": {
                        "p95_latency_ms": 150.0,
                        "p99_latency_ms": 350.0,
                        "max_error_rate_pct": 0.1
                    }
                },
                expected_behavior="p95 < 150ms, p99 < 350ms, error_rate < 0.1%.",
                risk=RiskSeverity.MEDIUM.value,
                generated_by="performance_agent"
            ))

        return tests[:limit]
