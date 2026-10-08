"""
Historical Test and Coverage Knowledge Base for AIQA (Phase 11B).
Maintains an auditable, continuous record of executed tests, verified assertions,
covered routes, DOM controls, network endpoints, and historical failure distributions.

ARCHITECTURAL PRINCIPLE:
Identifies verified capability gaps:
"What meaningful behavior remains insufficiently validated?"
Every detected gap carries an immutable reference ID to prevent hallucinated planning.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any
import time

from aiqa.src.knowledge.models import BaseContract
from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, SafetyClass


@dataclass
class HistoricalTestRecord(BaseContract):
    """Archival record of an executed test with verified coverage boundaries."""
    test_id: str
    name: str
    target_route: str
    covered_elements: List[str] = field(default_factory=list)
    covered_endpoints: List[str] = field(default_factory=list)
    verdict: str = "PASS"  # PASS, FAIL, INCONCLUSIVE
    failure_class: Optional[str] = None
    executed_at: float = field(default_factory=time.time)
    execution_channel: str = "ATTACHED_CDP"


@dataclass
class CoverageGap(BaseContract):
    """Formal identification of an untested or under-tested application capability."""
    gap_id: str
    gap_type: str  # UNTESTED_ROUTE, UNTESTED_ELEMENT, UNTESTED_ENDPOINT, HIGH_FAILURE_AREA
    target_identifier: str
    description: str
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    evidence_refs: List[str] = field(default_factory=list)
    priority_weight: float = 1.0


@dataclass
class CoverageKnowledgeBase(BaseContract):
    """
    Maintains historical test coverage and computes gaps against the ApplicationCapabilityModel.
    """
    records: Dict[str, HistoricalTestRecord] = field(default_factory=dict)
    known_gap_ids: Set[str] = field(default_factory=set)

    def record_test(
        self,
        test_id: str,
        name: str,
        target_route: str,
        covered_elements: Optional[List[str]] = None,
        covered_endpoints: Optional[List[str]] = None,
        verdict: str = "PASS",
        failure_class: Optional[str] = None,
        executed_at: Optional[float] = None
    ) -> HistoricalTestRecord:
        """Records a completed test execution into the coverage history."""
        rec = HistoricalTestRecord(
            test_id=test_id,
            name=name,
            target_route=target_route,
            covered_elements=covered_elements or [],
            covered_endpoints=covered_endpoints or [],
            verdict=verdict,
            failure_class=failure_class,
            executed_at=executed_at or time.time()
        )
        self.records[test_id] = rec
        return rec

    def seed_from_existing_live_suite(self):
        """Seeds knowledge base with the 5 foundational Phase 8.5/9/10 live tests."""
        t0 = time.time() - 3600
        self.record_test(
            test_id="UI-SAFE-01-DASHBOARD-SMOKE",
            name="Real Dashboard Smoke",
            target_route="/",
            covered_elements=["#nav-header", "/"],
            covered_endpoints=["/api/v1/time"],
            verdict="PASS",
            executed_at=t0
        )
        self.record_test(
            test_id="UI-SAFE-02-NAV-RESILIENCE",
            name="Real Navigation Resilience",
            target_route="/trade/BTC",
            covered_elements=["/", "/trade/BTC", "button:has-text('Trade')"],
            covered_endpoints=["/candles"],
            verdict="PASS",
            executed_at=t0 + 10
        )
        self.record_test(
            test_id="UI-SAFE-03-MARKET-DATA-CONSISTENCY",
            name="Real UI/API Market Data Consistency",
            target_route="/trade/BTC",
            covered_elements=["#trade-panel", "/trade/BTC"],
            covered_endpoints=["/candles"],
            verdict="PASS",
            executed_at=t0 + 20
        )
        self.record_test(
            test_id="UI-SAFE-04-INVALID-ORDER-BOUNDARY",
            name="Real Invalid Order Boundary",
            target_route="/trade/BTC",
            covered_elements=["#order-amount-input", "/trade/BTC"],
            covered_endpoints=[],
            verdict="PASS",
            executed_at=t0 + 30
        )
        self.record_test(
            test_id="UI-SAFE-05-CROSS-LAYER-HONESTY",
            name="Real Fault-Free Cross-Layer Honesty",
            target_route="/",
            covered_elements=["#root", "/"],
            covered_endpoints=[],
            verdict="PASS",
            executed_at=t0 + 40
        )

    def get_covered_routes(self) -> Set[str]:
        """Returns set of all routes covered by at least one passing test."""
        covered = set()
        for r in self.records.values():
            if r.verdict == "PASS":
                covered.add(r.target_route)
        return covered

    def get_covered_elements(self) -> Set[str]:
        """Returns set of all DOM selectors/elements covered by passing tests."""
        covered = set()
        for r in self.records.values():
            if r.verdict == "PASS":
                covered.update(r.covered_elements)
        return covered

    def get_covered_endpoints(self) -> Set[str]:
        """Returns set of all API endpoints exercised by passing tests."""
        covered = set()
        for r in self.records.values():
            if r.verdict == "PASS":
                covered.update(r.covered_endpoints)
        return covered

    def identify_coverage_gaps(self, model: ApplicationCapabilityModel) -> List[CoverageGap]:
        """
        Deterministically compares ApplicationCapabilityModel against execution history.
        Emits formal CoverageGap entries with explicit references.
        """
        gaps: List[CoverageGap] = []
        covered_routes = self.get_covered_routes()
        covered_elements = self.get_covered_elements()
        covered_endpoints = self.get_covered_endpoints()

        # 1. Route gaps
        for path, route in model.routes.items():
            if path not in covered_routes and route.path not in covered_routes:
                gap_id = f"COVERAGE-GAP-ROUTE-{route.reference_id}"
                self.known_gap_ids.add(gap_id)
                gaps.append(CoverageGap(
                    gap_id=gap_id,
                    gap_type="UNTESTED_ROUTE",
                    target_identifier=path,
                    description=f"Route '{path}' ({route.title}) has never been exercised by regression suite.",
                    safety_class=route.safety_class,
                    evidence_refs=[route.reference_id],
                    priority_weight=1.0 if route.safety_class == SafetyClass.READ_ONLY else 0.5
                ))

        # 2. Interactive Navigation Element gaps
        for selector, elem in model.interactive_elements.items():
            if elem.element_type == "navigation" and selector not in covered_elements:
                gap_id = f"COVERAGE-GAP-ELEM-{elem.reference_id}"
                self.known_gap_ids.add(gap_id)
                gaps.append(CoverageGap(
                    gap_id=gap_id,
                    gap_type="UNTESTED_ELEMENT",
                    target_identifier=selector,
                    description=f"Navigation control '{elem.label}' ({selector}) has no dedicated interaction test.",
                    safety_class=elem.safety_class,
                    evidence_refs=[elem.reference_id],
                    priority_weight=0.9
                ))

        # 3. Endpoint gaps
        for key, op in model.network_operations.items():
            if op.endpoint not in covered_endpoints:
                gap_id = f"COVERAGE-GAP-NET-{op.reference_id}"
                self.known_gap_ids.add(gap_id)
                gaps.append(CoverageGap(
                    gap_id=gap_id,
                    gap_type="UNTESTED_ENDPOINT",
                    target_identifier=op.endpoint,
                    description=f"Observed network endpoint '{op.method} {op.endpoint}' has zero wire verification.",
                    safety_class=op.safety_class,
                    evidence_refs=[op.reference_id],
                    priority_weight=0.85 if op.safety_class == SafetyClass.READ_ONLY else 0.3
                ))

        return gaps

    def get_historical_failure_rate(self, target_identifier: str) -> float:
        """Calculates historical failure rate for a specific route or endpoint."""
        total = 0
        failures = 0
        for r in self.records.values():
            if r.target_route == target_identifier or target_identifier in r.covered_endpoints:
                total += 1
                if r.verdict == "FAIL":
                    failures += 1
        if total == 0:
            return 0.0  # Untested
        return failures / total

    def to_prompt_context(self, model: ApplicationCapabilityModel) -> str:
        """Produces constrained coverage telemetry prompt for candidate planning."""
        covered_routes = self.get_covered_routes()
        covered_endpoints = self.get_covered_endpoints()
        gaps = self.identify_coverage_gaps(model)

        lines = [
            "=== HISTORICAL TEST COVERAGE & GAPS (PHASE 11B) ===",
            f"Total Tests Executed: {len(self.records)}",
            "",
            "ROUTE COVERAGE AUDIT:"
        ]
        for path, r in sorted(model.routes.items(), key=lambda x: x[1].reference_id):
            status = "✓ COVERED" if path in covered_routes else "? UNTESTED GAP"
            lines.append(f"  • {path:<16} {status:<15} [{r.reference_id}]")

        lines.append("\nAPI ENDPOINT COVERAGE AUDIT:")
        for key, op in sorted(model.network_operations.items(), key=lambda x: x[1].reference_id):
            status = "✓ COVERED" if op.endpoint in covered_endpoints else "? UNTESTED GAP"
            lines.append(f"  • {op.method} {op.endpoint:<28} {status:<15} [{op.reference_id}]")

        lines.append(f"\nIDENTIFIED COVERAGE GAPS ({len(gaps)} total):")
        for g in gaps:
            refs = ", ".join(f"[{r}]" for r in g.evidence_refs)
            lines.append(f"  • [{g.gap_id}] ({g.gap_type}) {g.target_identifier} -> {g.description} {refs}")

        return "\n".join(lines)
