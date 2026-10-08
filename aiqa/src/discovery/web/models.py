"""
Web Application Discovery & UI Workflow Models for AIQA.
Defines formal schemas for pages, UI elements, navigation transitions,
canonical UI workflows, checkpoints, and application models.

ARCHITECTURAL PRINCIPLE:
Discovery discovers; AI hypothesizes; AIQA compiles into TestCase; Playwright executes.
Discovery output represents application knowledge, NOT test execution results.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import time
import hashlib

from aiqa.src.knowledge.models import BaseContract, UIElement, UISurface


@dataclass
class NavigationTransition(BaseContract):
    """Represents a navigable transition between two UI surfaces."""
    transition_id: str
    from_route: str
    to_route: str
    trigger_element: str  # selector or element_id
    trigger_action: str = "click"  # click, select, url_change
    label: str = ""
    guards: List[str] = field(default_factory=list)


@dataclass
class UICheckpoint(BaseContract):
    """Verification checkpoint within a UI workflow."""
    checkpoint_id: str
    after_step: int
    name: str
    expected_selectors: List[str] = field(default_factory=list)
    forbidden_selectors: List[str] = field(default_factory=list)
    state_invariants: List[str] = field(default_factory=list)
    expected_network_events: List[str] = field(default_factory=list)


@dataclass
class UIWorkflowStep(BaseContract):
    """Atomic step in a canonical UI workflow."""
    step_id: str
    action: str  # navigate, click, fill, select, assert_visible, assert_text, wait
    target: str  # CSS selector or element identifier
    payload: Dict[str, Any] = field(default_factory=dict)
    expected_state: str = ""
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "action": self.action,
            "target": self.target,
            "payload": self.payload,
            "expected_state": self.expected_state,
            "description": self.description
        }


@dataclass
class LocatorStrategy(BaseContract):
    """
    Robust multi-tier element locator hierarchy to prevent selector brittleness.
    Priority:
    1. Accessibility role & name (e.g. role="button", name="Place Order")
    2. Stable test identifier (e.g. [data-testid="submit-order"])
    3. Semantic label / placeholder / aria-label
    4. CSS selector (e.g. "#submit-order-btn")
    5. XPath fallback
    """
    primary: str
    fallbacks: List[str] = field(default_factory=list)
    role: Optional[str] = None
    name: Optional[str] = None
    test_id: Optional[str] = None
    label: Optional[str] = None
    tag: str = ""

    def resolve(self) -> str:
        if self.role and self.name:
            return f"role={self.role}[name='{self.name}']"
        if self.test_id:
            return f"[data-testid='{self.test_id}']"
        return self.primary


@dataclass
class BackendInteraction(BaseContract):
    """
    Formal contract for expected backend network interactions triggered by UI actions.
    Provides deterministic foundation for cross-layer UI ↕ API trace correlation.
    """
    method: str
    endpoint: str
    expected: bool = True
    payload_matcher: Optional[Dict[str, Any]] = None
    response_matcher: Optional[Dict[str, Any]] = None
    description: str = ""


@dataclass
class UIWorkflow(BaseContract):
    """
    First-Class UI Workflow Contract.
    Captures multi-step user workflows (e.g. trade.place_order, funds.deposit, account.view_profile)
    with checkpoints, expected state transitions, formal backend contracts, and invariants.
    """
    workflow_id: str
    name: str
    entrypoint: str
    preconditions: List[str] = field(default_factory=list)
    steps: List[UIWorkflowStep] = field(default_factory=list)
    checkpoints: List[UICheckpoint] = field(default_factory=list)
    backend_contracts: List[BackendInteraction] = field(default_factory=list)
    state_expectations: Dict[str, Any] = field(default_factory=dict)
    related_api_endpoints: List[str] = field(default_factory=list)
    invariant_ids: List[str] = field(default_factory=list)
    provenance: str = "OBSERVED"  # OBSERVED, CANONICAL, SPECIFIED
    created_at: float = field(default_factory=time.time)

    @property
    def related_apis(self) -> List[str]:
        if self.backend_contracts:
            return [b.endpoint for b in self.backend_contracts]
        return self.related_api_endpoints

    def calculate_fingerprint(self) -> str:
        step_repr = ":".join(f"{s.action}@{s.target}" for s in self.steps)
        ident = f"{self.workflow_id}:{self.entrypoint}:{step_repr}"
        return hashlib.sha256(ident.encode("utf-8")).hexdigest()[:16]


@dataclass
class WebPage(BaseContract):
    """Structured representation of a discovered web page / route."""
    page_id: str
    route: str
    title: str
    elements: List[UIElement] = field(default_factory=list)
    transitions: List[NavigationTransition] = field(default_factory=list)
    observed_state: Dict[str, Any] = field(default_factory=dict)
    discovered_at: float = field(default_factory=time.time)


@dataclass
class ApplicationModel(BaseContract):
    """
    Unified client-side UI application model discovered through Playwright / MCP inspection.
    Provides structured ground truth for AI Test Synthesis without running tests.
    """
    target_url: str
    pages: Dict[str, WebPage] = field(default_factory=dict)
    workflows: Dict[str, UIWorkflow] = field(default_factory=dict)
    navigation_graph: List[NavigationTransition] = field(default_factory=list)
    api_correlations: Dict[str, List[str]] = field(default_factory=dict)
    session_verified: bool = False
    last_discovered_at: float = field(default_factory=time.time)
    provenance: str = "OBSERVED"
    target_host: str = ""

    def __post_init__(self):
        if not self.target_host and self.target_url:
            import urllib.parse
            self.target_host = urllib.parse.urlparse(self.target_url).hostname or ""

    def calculate_fingerprint(self) -> str:
        pages_key = ",".join(sorted(self.pages.keys()))
        wf_key = ",".join(sorted(self.workflows.keys()))
        ident = f"{self.target_url}:{pages_key}:{wf_key}"
        return hashlib.sha256(ident.encode("utf-8")).hexdigest()[:16]
