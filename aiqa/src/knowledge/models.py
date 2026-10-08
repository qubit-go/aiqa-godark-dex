"""
Canonical Domain Models and Contracts for Generative QA Engineering System (AIQA).
Provides Pydantic-like declarative contracts with validation, serialization,
provenance tracking, first-class invariants, composable testing perspectives,
universal policy models, and structured evidence bundles.

HARD ARCHITECTURAL INVARIANTS:
1. AI components MUST NOT:
   - Execute requests against production or live targets directly
   - Modify application state
   - Determine raw test verdicts (PASS/FAIL/INCONCLUSIVE)
   - Fabricate evidence
2. Execution components MUST:
   - Operate on structured TestCase objects
   - Emit machine-readable EvidenceBundle objects
   - Remain deterministic where possible
"""

from dataclasses import dataclass, field, asdict, is_dataclass
from typing import List, Dict, Any, Optional, Union, Callable
from enum import Enum
import hashlib
import json
import time


# ==============================================================================
# Hard Architectural Invariants
# ==============================================================================
ARCHITECTURAL_INVARIANTS = {
    "AI_COMPONENTS_PROHIBITIONS": [
        "MUST_NOT_EXECUTE_REQUESTS_DIRECTLY",
        "MUST_NOT_MODIFY_APPLICATION_STATE",
        "MUST_NOT_DETERMINE_RAW_VERDICTS",
        "MUST_NOT_FABRICATE_EVIDENCE"
    ],
    "EXECUTION_COMPONENTS_MANDATES": [
        "MUST_OPERATE_ON_STRUCTURED_TESTCASE",
        "MUST_EMIT_MACHINE_READABLE_EVIDENCE_BUNDLE",
        "MUST_REMAIN_DETERMINISTIC"
    ]
}


class BaseContract:
    """Base model providing Pydantic-compatible serialization, validation, and introspection."""

    @classmethod
    def model_validate(cls, data: Union[dict, "BaseContract"]):
        if isinstance(data, cls):
            return data
        if not isinstance(data, dict):
            raise ValueError(f"Expected dict for {cls.__name__}, got {type(data)}")

        kwargs = {}
        for f_name, f_def in cls.__dataclass_fields__.items():
            if f_name in data:
                kwargs[f_name] = data[f_name]
        return cls(**kwargs)

    def model_dump(self) -> Dict[str, Any]:
        """Convert model instance to python dictionary."""
        def _serialize(obj):
            if is_dataclass(obj):
                return {k: _serialize(v) for k, v in asdict(obj).items()}
            elif isinstance(obj, Enum):
                return obj.value
            elif isinstance(obj, list):
                return [_serialize(item) for item in obj]
            elif isinstance(obj, dict):
                return {k: _serialize(v) for k, v in obj.items()}
            elif hasattr(obj, "model_dump") and callable(obj.model_dump) and not isinstance(obj, type) and obj is not self:
                return obj.model_dump()
            return obj

        return _serialize(self)

    def to_dict(self) -> Dict[str, Any]:
        """Alias for model_dump()."""
        return self.model_dump()

    def model_dump_json(self, indent: int = 2) -> str:
        """Convert model instance to formatted JSON string."""
        return json.dumps(self.model_dump(), indent=indent, default=str)


class RiskSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ExecutionType(str, Enum):
    API = "api"
    UI = "ui"
    SECURITY = "security"
    PERFORMANCE = "performance"
    RELIABILITY = "reliability"
    EXPLORATORY = "exploratory"


class TestStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    INCONCLUSIVE = "INCONCLUSIVE"


class FindingSource(str, Enum):
    SIMULATION = "SIMULATION"
    STAGING = "STAGING"
    LIVE = "LIVE"


class ExecutionMode(str, Enum):
    SIMULATION = "SIMULATION"
    STAGING = "STAGING"
    LIVE = "LIVE"


class TargetEnvironment(str, Enum):
    SIMULATION = "SIMULATION"
    STAGING = "STAGING"
    LIVE = "LIVE"


class BrowserExecutionChannel(str, Enum):
    MANAGED = "MANAGED"
    ATTACHED_CDP = "ATTACHED_CDP"
    VIRTUAL = "VIRTUAL"


class FindingStatus(str, Enum):
    HYPOTHESIS = "HYPOTHESIS"
    CONFIRMED = "CONFIRMED"


class InvalidExecutionConfiguration(ValueError):
    """Raised when execution mode and target environment conflict or are invalid."""
    pass


@dataclass
class ExecutionConfig(BaseContract):
    """Execution configuration specifying execution mode, target environment, and routing."""
    mode: ExecutionMode = ExecutionMode.SIMULATION
    target_environment: TargetEnvironment = TargetEnvironment.SIMULATION
    target_url: str = ""
    run_id: str = ""

    def __post_init__(self):
        if isinstance(self.mode, str):
            self.mode = ExecutionMode(self.mode.upper())
        if isinstance(self.target_environment, str):
            self.target_environment = TargetEnvironment(self.target_environment.upper())


def validate_execution_config(config: ExecutionConfig) -> None:
    """
    Validates execution configuration before dispatching candidate generation or execution.
    Fail-closed:
    - LIVE mode cannot target SIMULATION environment.
    - SIMULATION mode cannot target LIVE environment (conflicting intent).
    """
    mode = config.mode if isinstance(config.mode, ExecutionMode) else ExecutionMode(str(config.mode).upper())
    env = config.target_environment if isinstance(config.target_environment, TargetEnvironment) else TargetEnvironment(str(config.target_environment).upper())

    if mode == ExecutionMode.LIVE and env == TargetEnvironment.SIMULATION:
        raise InvalidExecutionConfiguration(
            "Invalid Execution Configuration: LIVE execution mode cannot target SIMULATION environment."
        )
    if mode == ExecutionMode.SIMULATION and env == TargetEnvironment.LIVE:
        raise InvalidExecutionConfiguration(
            "Invalid Execution Configuration: SIMULATION mode cannot target LIVE environment (ambiguous config)."
        )


# ==============================================================================
# Invariant Taxonomy: Definitions, Executable Invariants, Semantic Expectations
# ==============================================================================
@dataclass
class InvariantDefinition(BaseContract):
    """Base invariant specification discovered from specifications or architecture."""
    id: str
    description: str
    scope: str  # withdrawal, authorization, order_margin, idempotency, etc.
    severity: str = "CRITICAL"  # CRITICAL, HIGH, MEDIUM, LOW
    expression: str = ""  # Human-readable rule expression
    rule_type: str = "state_assertion"  # state_assertion, wire_status, identity_boundary, performance_slo
    module_id: str = "general"
    category: str = "semantic"  # "executable" vs "semantic"


@dataclass
class ExecutableInvariant(InvariantDefinition):
    """First-class formal invariant with deterministic, machine-evaluated oracle logic."""
    category: str = "executable"
    error_code_expected: Optional[str] = None
    assertion_type: str = "predicate"  # predicate, equality, threshold, bounds
    formula: str = ""


@dataclass
class SemanticExpectation(InvariantDefinition):
    """High-level domain or UX expectation pending formal executable oracle code."""
    category: str = "semantic"
    rationale: str = ""


# Backward-compatible alias for existing code
Invariant = InvariantDefinition


# ==============================================================================
# Project Knowledge / Documentation Evidence Contract
# ==============================================================================
@dataclass
class DocumentationEvidence(BaseContract):
    """
    Structured retrieval contract for official company/project documentation and metadata.
    Preserves exact provenance (document_id, version, section, chunk_id, content_hash).
    RAG / Documentation is documented reference truth; it is NEVER execution evidence.
    """
    document_id: str
    version: str
    section: str
    chunk_id: str
    text: str
    source: str
    content_hash: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Feature(BaseContract):
    feature_id: str
    name: str
    description: str
    category: str
    business_criticality: float = 5.0  # 1.0 to 10.0
    tags: List[str] = field(default_factory=list)


@dataclass
class WorkflowStep(BaseContract):
    step_id: str
    action: str
    target: str
    expected_state: str = ""


@dataclass
class Workflow(BaseContract):
    workflow_id: str
    name: str
    module_id: str
    description: str
    steps: List[WorkflowStep] = field(default_factory=list)
    entry_state: str = "UNAUTHENTICATED"
    exit_state: str = "COMPLETED"


@dataclass
class APIParameter(BaseContract):
    name: str
    type: str
    required: bool = True
    location: str = "body"  # query, path, header, body
    description: str = ""
    constraints: Dict[str, Any] = field(default_factory=dict)


@dataclass
class APIContract(BaseContract):
    endpoint: str
    method: str  # GET, POST, PUT, DELETE, WS
    description: str
    headers: Dict[str, str] = field(default_factory=dict)
    parameters: List[APIParameter] = field(default_factory=list)
    request_schema: Dict[str, Any] = field(default_factory=dict)
    response_schema: Dict[str, Any] = field(default_factory=dict)
    auth_required: bool = True
    rate_limit: Optional[str] = None
    error_codes: List[str] = field(default_factory=list)
    invariants: List[str] = field(default_factory=list)
    idor_risk: bool = False
    websocket: bool = False


@dataclass
class UIElement(BaseContract):
    element_id: str
    selector: str
    type: str  # button, input, modal, dropdown, table, indicator
    label: str
    description: str = ""
    actions: List[str] = field(default_factory=list)


@dataclass
class UISurface(BaseContract):
    surface_id: str
    name: str
    route: str
    description: str
    layout_modes: List[str] = field(default_factory=lambda: ["Basic", "Balanced", "Pro"])
    elements: List[UIElement] = field(default_factory=list)
    flows: List[str] = field(default_factory=list)
    state_dependencies: List[str] = field(default_factory=list)


@dataclass
class StateTransition(BaseContract):
    transition_id: str
    entity: str
    from_state: str
    to_state: str
    trigger: str
    guards: List[str] = field(default_factory=list)
    failure_states: List[str] = field(default_factory=list)
    description: str = ""


@dataclass
class DataEntity(BaseContract):
    name: str
    fields: Dict[str, str] = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)
    relations: List[str] = field(default_factory=list)
    sensitivity: str = "INTERNAL"  # PUBLIC, INTERNAL, CONFIDENTIAL, SECRET


@dataclass
class RiskPolicy(BaseContract):
    """Configurable weights for dynamic risk score computation."""
    business_criticality: float = 0.25
    attack_surface: float = 0.20
    test_gap: float = 0.20
    failure_rate: float = 0.15
    dependency_risk: float = 0.10
    complexity: float = 0.05
    change_frequency: float = 0.05


@dataclass
class RiskProfile(BaseContract):
    business_criticality: float = 5.0  # 1 to 10
    change_frequency: float = 5.0      # 1 to 10
    dependency_count: int = 1
    historical_failure_rate: float = 0.1  # 0.0 to 1.0
    attack_surface: float = 5.0       # 1 to 10
    complexity: float = 5.0           # 1 to 10
    test_gap: float = 5.0             # 1 to 10
    calculated_risk_score: float = 50.0  # 0 to 100


# ==============================================================================
# Testing Perspectives (Atomic & Composable Sets)
# ==============================================================================
@dataclass
class TestingPerspective(BaseContract):
    """Testing Perspective definition, cleanly separated from autonomous agent implementation."""
    name: str  # e.g. "API", "SECURITY", "RELIABILITY", "EXPLORATORY", "PERFORMANCE", "UI"
    description: str
    prompt_instructions: str
    applicable_test_types: List[str] = field(default_factory=list)
    required_evidence: List[str] = field(default_factory=list)
    mutation_compatibility: List[str] = field(default_factory=list)

    def __add__(self, other: Union["TestingPerspective", "PerspectiveSet"]) -> "PerspectiveSet":
        return PerspectiveSet(self) + other

    def __or__(self, other: Union["TestingPerspective", "PerspectiveSet"]) -> "PerspectiveSet":
        return PerspectiveSet(self) + other


class PerspectiveSet(BaseContract):
    """Composable set of testing perspectives (e.g. SECURITY + API, RELIABILITY + PERFORMANCE)."""
    perspectives: List[TestingPerspective]

    def __init__(self, *perspectives: Union[TestingPerspective, "PerspectiveSet"]):
        flat = []
        for p in perspectives:
            if isinstance(p, PerspectiveSet):
                flat.extend(p.perspectives)
            elif isinstance(p, TestingPerspective):
                flat.append(p)
        self.perspectives = flat

    @property
    def name(self) -> str:
        names = sorted(list({p.name for p in self.perspectives}))
        return "+".join(names) if names else "GENERAL"

    def __add__(self, other: Union[TestingPerspective, "PerspectiveSet"]) -> "PerspectiveSet":
        if isinstance(other, TestingPerspective):
            return PerspectiveSet(*(self.perspectives + [other]))
        elif isinstance(other, PerspectiveSet):
            return PerspectiveSet(*(self.perspectives + other.perspectives))
        return self

    def __or__(self, other: Union[TestingPerspective, "PerspectiveSet"]) -> "PerspectiveSet":
        return self.__add__(other)

    def model_dump(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "perspectives": [p.model_dump() for p in self.perspectives]
        }


@dataclass
class TestReference(BaseContract):
    test_id: str
    name: str
    description: str
    category: str
    original_flow: str
    expected_behavior: str
    error_codes: List[str] = field(default_factory=list)


@dataclass
class ModuleProfile(BaseContract):
    module_id: str
    name: str
    description: str
    features: List[Feature] = field(default_factory=list)
    apis: List[APIContract] = field(default_factory=list)
    ui_surfaces: List[UISurface] = field(default_factory=list)
    workflows: List[Workflow] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    state_transitions: List[StateTransition] = field(default_factory=list)
    data_entities: List[DataEntity] = field(default_factory=list)
    invariants: List[InvariantDefinition] = field(default_factory=list)
    risk_profile: RiskProfile = field(default_factory=RiskProfile)
    existing_tests: List[TestReference] = field(default_factory=list)


# ==============================================================================
# First-Class TestCase Contract
# ==============================================================================
@dataclass
class Precondition(BaseContract):
    description: str
    required_state: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TestAction(BaseContract):
    action_type: str  # "api_call", "ui_click", "navigate", "wait", "chaos"
    target: str
    payload: Dict[str, Any] = field(default_factory=dict)
    sequence_index: int = 0
    description: str = ""


@dataclass
class ExpectedOutcome(BaseContract):
    status_code: Optional[int] = None
    expected_state: Dict[str, Any] = field(default_factory=dict)
    expected_error_code: Optional[str] = None
    max_latency_ms: Optional[float] = None
    description: str = ""


@dataclass
class TestProvenance(BaseContract):
    source_module: str = "general"
    perspective: str = "API"
    generated_by: str = "strategist"
    generation_reason: str = "initial_seed"
    fitness_score: float = 0.0
    timestamp: float = field(default_factory=time.time)
    documentation_sources: List[str] = field(default_factory=list)


@dataclass
class Mutation(BaseContract):
    operator: str  # "CONCURRENCY", "BOUNDARY", "IDOR", "SEQUENCE", "TIMING", "AUTH"
    description: str
    target_field: str = ""
    original_value: Any = None
    mutated_value: Any = None


@dataclass
class TestCase(BaseContract):
    """
    First-Class TestCase Contract.
    Every experiment is fully serializable and reproducible without an LLM.
    """
    test_id: str = ""
    id: str = ""
    name: str = ""
    module_id: str = "general"
    perspective: str = "API"  # string identifier or PerspectiveSet composite
    hypothesis: str = ""

    # Structured actions, preconditions, and expectations
    preconditions: List[Precondition] = field(default_factory=list)
    actions: List[TestAction] = field(default_factory=list)
    expected_outcomes: List[ExpectedOutcome] = field(default_factory=list)
    invariant_ids: List[str] = field(default_factory=list)
    target_invariants: List[str] = field(default_factory=list)
    mutations: List[Union[str, Mutation]] = field(default_factory=list)

    # Lineage and provenance
    source: List[str] = field(default_factory=list)
    provenance: TestProvenance = field(default_factory=TestProvenance)
    parent_test_id: Optional[str] = None
    generation_reason: Optional[str] = "initial_seed"
    generated_by: str = "strategist"

    # Execution routing parameters (backward-compatible)
    category: str = "functional"
    workflow: str = "general"
    transition: str = "none"
    endpoint: str = ""
    entities: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    execution_type: str = "api"
    execution_mode: str = "SIMULATION"  # SIMULATION, STAGING, LIVE
    target_environment: str = "SIMULATION"  # SIMULATION, STAGING, LIVE
    target_url: str = ""
    run_id: str = ""
    expected_behavior: str = ""
    risk: str = "HIGH"
    fitness_score: float = 0.0
    execution_grant_id: Optional[str] = None
    created_at: float = field(default_factory=time.time)

    def __post_init__(self):
        if not self.test_id and self.id:
            self.test_id = self.id
        elif not self.id and self.test_id:
            self.id = self.test_id

        if not self.execution_grant_id and isinstance(self.parameters, dict) and "execution_grant_id" in self.parameters:
            self.execution_grant_id = self.parameters["execution_grant_id"]

        if not self.invariant_ids and self.target_invariants:
            self.invariant_ids = list(self.target_invariants)
        elif not self.target_invariants and self.invariant_ids:
            self.target_invariants = list(self.invariant_ids)

        if not self.provenance.source_module and self.module_id:
            self.provenance.source_module = self.module_id
        if self.generated_by and self.provenance.generated_by == "strategist":
            self.provenance.generated_by = self.generated_by

    def calculate_fingerprint(self) -> str:
        """Computes deterministic fingerprint to prevent redundant tests."""
        payload_keys = sorted(list(self.parameters.keys()))
        mut_strs = [m if isinstance(m, str) else m.operator for m in self.mutations]
        ident = (
            f"{self.module_id}:{self.workflow}:{self.transition}:{self.endpoint}:"
            f"{self.category}:{self.perspective}:{','.join(sorted(mut_strs))}:"
            f"{','.join(payload_keys)}"
        )
        return hashlib.sha256(ident.encode("utf-8")).hexdigest()[:16]


# ==============================================================================
# Structured Evidence Bundle (Emitted ONLY by Deterministic Runners)
# ==============================================================================
@dataclass
class HTTPEvent(BaseContract):
    method: str
    url: str
    status_code: int
    request_headers: Dict[str, str] = field(default_factory=dict)
    request_body: Any = None
    response_headers: Dict[str, str] = field(default_factory=dict)
    response_body: Any = None
    latency_ms: float = 0.0
    request_started_at: float = 0.0
    request_completed_at: float = 0.0
    response_body_hash: str = ""
    target_host: str = ""


@dataclass
class UIEvent(BaseContract):
    event_type: str
    target_selector: str
    action_data: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    status: str = "SUCCESS"  # "SUCCESS" or "ERROR"
    error_message: Optional[str] = None
    duration_ms: float = 0.0


@dataclass
class StateSnapshot(BaseContract):
    entity: str
    state_before: Dict[str, Any] = field(default_factory=dict)
    state_after: Dict[str, Any] = field(default_factory=dict)
    diff: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LogEntry(BaseContract):
    level: str
    message: str
    source: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class Metrics(BaseContract):
    execution_time_ms: float = 0.0
    memory_delta_kb: float = 0.0
    network_calls_count: int = 0


@dataclass
class CrossLayerTraceEvent(BaseContract):
    """
    Correlated cross-layer timeline entry capturing relative ordering of UI actions,
    network requests, wire responses, toasts, and state transitions.
    """
    seq: int
    offset_ms: float
    source: str  # "UI" or "HTTP"
    event_type: str  # "click", "fill", "request", "response", "toast", "nav"
    target: str  # CSS selector or endpoint URL
    status: str  # "SUCCESS", "ERROR", HTTP status code string
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvidenceBundle(BaseContract):
    """
    Formal machine-readable evidence bundle emitted solely by deterministic execution.
    Consumed by: Oracle, Failure Analyzer, Report Generator, Reproduction Generator.
    """
    execution_id: str = ""
    test_id: str = ""
    policy_decision: Optional[Dict[str, Any]] = None
    http_events: List[HTTPEvent] = field(default_factory=list)
    ui_events: List[UIEvent] = field(default_factory=list)
    cross_layer_trace: List[CrossLayerTraceEvent] = field(default_factory=list)
    state_snapshots: List[StateSnapshot] = field(default_factory=list)
    logs: List[Any] = field(default_factory=list)
    metrics: Metrics = field(default_factory=Metrics)
    screenshots: List[str] = field(default_factory=list)
    timestamps: List[float] = field(default_factory=list)
    hashes: Dict[str, str] = field(default_factory=dict)

    execution_mode: str = "SIMULATION"  # SIMULATION, STAGING, LIVE
    runner_type: str = "SimulationRunner"  # SimulationRunner, HTTPXRunner, PlaywrightRunner, etc.
    target_environment: str = "SIMULATION"  # SIMULATION, STAGING, LIVE
    target_url: str = ""
    target_host: str = ""
    target_identity: str = ""
    network_execution: bool = False  # True ONLY if actual network I/O took place
    run_id: str = ""

    # Fault Injection Provenance
    fault_injection: bool = False
    fault_source: str = ""  # e.g. "LOCAL_BROWSER_INTERCEPTION"

    # Backward compatibility attributes
    request: Dict[str, Any] = field(default_factory=dict)
    response: Dict[str, Any] = field(default_factory=dict)
    traces: List[Dict[str, Any]] = field(default_factory=list)
    state_diff: Dict[str, Any] = field(default_factory=dict)
    execution_time_ms: float = 0.0
    # Phase 9: Typed Evidence Hierarchy & Assertions
    dom_evidence: List[Any] = field(default_factory=list)
    network_evidence: List[Any] = field(default_factory=list)
    screenshot_evidence: List[Any] = field(default_factory=list)
    route_evidence: List[Any] = field(default_factory=list)
    session_evidence: List[Any] = field(default_factory=list)
    timing_evidence: List[Any] = field(default_factory=list)
    assertions: List[Any] = field(default_factory=list)
    evidence_graph: Optional[Any] = None

    def __post_init__(self):
        if not self.execution_id:
            self.execution_id = f"exec_{int(time.time()*1000)}"
        if not self.test_id:
            self.test_id = "test"

        if not self.target_host and self.target_url:
            import urllib.parse
            self.target_host = urllib.parse.urlparse(self.target_url).hostname or ""
        if not self.target_identity and self.target_host:
            self.target_identity = f"{self.target_environment}:{self.target_host}"

        if not self.http_events and (self.request or self.response):
            status = self.response.get("status_code", 200) if isinstance(self.response, dict) else 200
            self.http_events.append(HTTPEvent(
                method=self.request.get("method", "POST") if isinstance(self.request, dict) else "POST",
                url=self.request.get("endpoint", "") if isinstance(self.request, dict) else "",
                status_code=status,
                request_body=self.request,
                response_body=self.response,
                latency_ms=self.execution_time_ms
            ))
        elif self.http_events:
            first = self.http_events[0]
            if not self.response:
                body_val = first.response_body if isinstance(first.response_body, dict) else {"data": first.response_body}
                self.response = dict(body_val)
                self.response["status_code"] = first.status_code
                if "body" not in self.response and first.response_body is not None:
                    self.response["body"] = first.response_body
            if not self.request:
                self.request = {
                    "method": first.method,
                    "endpoint": first.url,
                    "body": first.request_body,
                    "headers": first.request_headers
                }
            if not self.execution_time_ms:
                self.execution_time_ms = first.latency_ms

        try:
            from aiqa.src.knowledge.evidence_model import synthesize_structured_evidence
            synthesize_structured_evidence(self)
        except Exception:
            pass

    def format_timeline(self) -> str:
        """Renders the correlated cross-layer chronological execution timeline."""
        if not self.cross_layer_trace:
            return "No cross-layer timeline events recorded."
        lines = [
            f"Cross-Layer Correlated Trace Timeline ({len(self.cross_layer_trace)} events):",
            "-" * 80
        ]
        for ev in self.cross_layer_trace:
            lines.append(f"T+{int(ev.offset_ms):04d}ms  {ev.event_type:<12} {ev.summary}")
        lines.append("-" * 80)
        return "\n".join(lines)


# Backward compatibility alias
Evidence = EvidenceBundle


# ==============================================================================
# Test Execution Outcomes & Policy Results
# ==============================================================================
@dataclass
class PolicyValidationResult(BaseContract):
    approved: bool
    policy_name: str = "ExecutionPolicy"
    reason: str = "Policy check passed"
    sanitized_parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TestExecutionResult(BaseContract):
    """Outcome of deterministic test execution, invariant evaluation, and AI failure triage."""
    test_id: str
    status: str  # PASS, FAIL, ERROR, INCONCLUSIVE
    evidence: EvidenceBundle = field(default_factory=lambda: EvidenceBundle(execution_id="init", test_id="init"))
    violated_invariants: List[str] = field(default_factory=list)
    verified_invariants: List[str] = field(default_factory=list)
    judgment_reason: str = ""
    defect_hypothesis: Optional[str] = None
    severity: Optional[str] = None
    confidence: float = 1.0
    reproduction_recipe: Optional[str] = None
    run_id: str = ""
    timestamp: float = field(default_factory=time.time)

    def to_finding(
        self,
        test: "TestCase",
        source: FindingSource = FindingSource.SIMULATION,
        target: str = "",
        reproduction_count: str = "1/1",
        curl_cmd: Optional[str] = None
    ) -> Optional["Finding"]:
        if self.status != TestStatus.FAIL.value:
            return None
        exec_id = self.evidence.execution_id or f"exec_{self.test_id}"
        inv_id = self.violated_invariants[0] if self.violated_invariants else None
        eff_run_id = self.run_id or getattr(test, "run_id", "") or getattr(self.evidence, "run_id", "")
        is_live = (source == FindingSource.LIVE or source == "LIVE") and getattr(self.evidence, "network_execution", False) and (getattr(self.evidence, "execution_mode", "SIMULATION") == "LIVE")
        
        # Strict contract for CONFIRMED status:
        # real execution + violated invariant + machine-readable telemetry
        has_telemetry = bool(getattr(self.evidence, "http_events", []) or getattr(self.evidence, "ui_events", []))
        if is_live and inv_id and has_telemetry:
            finding_status = FindingStatus.CONFIRMED
            prefix = "DEFECT"
        else:
            finding_status = FindingStatus.HYPOTHESIS
            prefix = "SIM-HYP"

        eff_target_host = getattr(self.evidence, "target_host", "")
        eff_target_identity = getattr(self.evidence, "target_identity", "")
        return Finding(
            finding_id=f"{prefix}-{test.id}-{exec_id[:8]}",
            test_id=test.id,
            run_id=eff_run_id,
            finding_status=finding_status,
            execution_ids=[exec_id],
            evidence_bundle_ids=[exec_id],
            invariant_id=inv_id,
            verdict=self.status,
            severity=self.severity or "HIGH",
            title=self.defect_hypothesis or test.hypothesis or f"Failure on {test.id}",
            details=self.judgment_reason,
            source=source,
            target=target or str(test.parameters.get("endpoint") or test.endpoint or ""),
            target_host=eff_target_host,
            target_identity=eff_target_identity,
            reproduction_count=reproduction_count,
            reproduction_recipe=self.reproduction_recipe,
            curl_reproduction=curl_cmd,
            evidence_hashes=self.evidence.hashes,
            execution_mode=getattr(self.evidence, "execution_mode", "SIMULATION"),
            runner_type=getattr(self.evidence, "runner_type", "SimulationRunner"),
            network_execution=getattr(self.evidence, "network_execution", False),
            timestamp=time.time()
        )


@dataclass
class Finding(BaseContract):
    """
    First-Class Finding Contract.
    Strictly bound to machine-readable execution evidence and deterministic invariant evaluation.
    No finding may exist without real execution records.
    """
    finding_id: str
    test_id: str
    execution_ids: List[str]
    evidence_bundle_ids: List[str]
    invariant_id: Optional[str] = None
    verdict: str = "FAIL"
    severity: str = "HIGH"
    title: str = ""
    details: str = ""
    source: FindingSource = FindingSource.SIMULATION
    target: str = ""
    target_host: str = ""
    target_identity: str = ""
    reproduction_count: str = "1/1"
    reproduction_recipe: Optional[str] = None
    curl_reproduction: Optional[str] = None
    evidence_hashes: Dict[str, str] = field(default_factory=dict)
    execution_mode: str = "SIMULATION"
    runner_type: str = "SimulationRunner"
    network_execution: bool = False
    run_id: str = ""
    module_id: str = ""
    finding_status: FindingStatus = FindingStatus.HYPOTHESIS
    timestamp: float = field(default_factory=time.time)

    def is_execution_backed(self, available_evidence_bundles: Optional[Dict[str, Any]] = None) -> bool:
        """
        Validates the strict invariant:
        execution_id exists AND EvidenceBundle exists AND EvidenceBundle corresponds to execution_id
        AND EvidenceBundle belongs to test_id AND verdict == FAIL.
        Also validates that any claimed M/N reproduction count has at least M actual execution records.
        Also validates that LIVE findings MUST have execution_mode == LIVE and network_execution == True.
        Also validates that SIMULATION findings CAN NEVER claim CONFIRMED finding_status or LIVE source.
        Also validates that CONFIRMED findings MUST have a formally evaluated invariant_id.
        Also validates that LIVE findings contain genuine machine-readable telemetry (not fabricated).
        Also validates that localhost/127.0.0.1 CANNOT masquerade as production GoDark target.
        """
        if not self.execution_ids or len(self.execution_ids) == 0:
            return False
        if not self.evidence_bundle_ids or len(self.evidence_bundle_ids) == 0:
            return False
        if self.verdict != TestStatus.FAIL.value:
            return False

        # Invariant: Simulation finding cannot claim CONFIRMED status or LIVE source
        if self.source == FindingSource.SIMULATION or self.execution_mode == "SIMULATION":
            if self.finding_status == FindingStatus.CONFIRMED or self.source == FindingSource.LIVE:
                return False

        # Invariant: CONFIRMED finding MUST have a violated invariant evaluated
        if self.finding_status == FindingStatus.CONFIRMED and not self.invariant_id:
            return False

        # Enforce that LIVE findings MUST be backed by genuine LIVE execution with network_execution=True
        if self.source == FindingSource.LIVE or self.source == "LIVE" or self.execution_mode == "LIVE":
            if not self.network_execution:
                return False
            if self.execution_mode != "LIVE":
                return False
            if "127.0.0.1" in self.target_identity or "localhost" in self.target_identity or "LOCAL_HARNESS" in self.target_identity:
                if "godark-dex.com" in (self.target or "") or "godark-dex.com" in self.target_identity:
                    return False
            if "godark-dex.com" in (self.target or "") and ("127.0.0.1" in self.target_host or "localhost" in self.target_host):
                return False

        # Validate reproduction claim (e.g. "6/6")
        if "/" in self.reproduction_count:
            try:
                parts = self.reproduction_count.split("/")
                m = int(parts[0])
                n = int(parts[1])
                if len(self.execution_ids) < m:
                    return False
            except Exception:
                return False

        # If evidence bundle store is provided, verify matching bundles
        if available_evidence_bundles is not None:
            for eid in self.execution_ids:
                if eid not in available_evidence_bundles:
                    return False
                bundle = available_evidence_bundles[eid]
                b_test_id = getattr(bundle, "test_id", "") or (bundle.get("test_id") if isinstance(bundle, dict) else "")
                if b_test_id != self.test_id:
                    return False
                b_mode = getattr(bundle, "execution_mode", "") or (bundle.get("execution_mode") if isinstance(bundle, dict) else "")
                b_net = getattr(bundle, "network_execution", False) or (bundle.get("network_execution") if isinstance(bundle, dict) else False)
                if (self.source == FindingSource.LIVE or self.source == "LIVE" or self.execution_mode == "LIVE"):
                    if b_mode != "LIVE" or not b_net:
                        return False

                    # ADVERSARIAL TELEMETRY CHECK:
                    # Live network execution MUST have real machine-readable HTTP or UI events
                    events = getattr(bundle, "http_events", []) or (bundle.get("http_events") if isinstance(bundle, dict) else [])
                    ui_evs = getattr(bundle, "ui_events", []) or (bundle.get("ui_events") if isinstance(bundle, dict) else [])
                    if not events and not ui_evs:
                        return False  # Fake network execution without telemetry
                    if events:
                        first_ev = events[0]
                        ev_url = getattr(first_ev, "url", "") if hasattr(first_ev, "url") else (first_ev.get("url") if isinstance(first_ev, dict) else "")
                        ev_status = getattr(first_ev, "status_code", 0) if hasattr(first_ev, "status_code") else (first_ev.get("status_code", 0) if isinstance(first_ev, dict) else 0)
                        ev_host = getattr(first_ev, "target_host", "") if hasattr(first_ev, "target_host") else (first_ev.get("target_host", "") if isinstance(first_ev, dict) else "")
                        if not ev_url or ev_status <= 0:
                            return False  # Telemetry missing URL or HTTP status
                        # Wire telemetry cannot point to localhost when claiming LIVE production target
                        if "127.0.0.1" in ev_url or "localhost" in ev_url or "127.0.0.1" in ev_host or "localhost" in ev_host:
                            if "godark-dex.com" in self.target_identity or "godark-dex.com" in self.target_host:
                                return False  # Localhost telemetry masquerading as LIVE target

                    # TARGET IDENTITY INTEGRITY:
                    # A finding claiming to be LIVE for target host (e.g. api.godark-dex.com)
                    # CANNOT be pointing to 127.0.0.1 or localhost if target is declared as godark-dex.com
                    b_host = getattr(bundle, "target_host", "") or (bundle.get("target_host") if isinstance(bundle, dict) else "")
                    b_ident = getattr(bundle, "target_identity", "") or (bundle.get("target_identity") if isinstance(bundle, dict) else "")
                    f_target = self.target or ""
                    if "godark-dex.com" in f_target and ("127.0.0.1" in b_host or "localhost" in b_host or "127.0.0.1" in b_ident):
                        return False  # Localhost cannot masquerade as godark-dex.com production target
                    if "127.0.0.1" in b_ident or "LOCAL_HARNESS" in b_ident:
                        if "godark-dex.com" in self.target_identity or "godark-dex.com" in self.target_host:
                            return False

                    # EXPECTED-VS-OBSERVED INTERACTION INTEGRITY:
                    # If finding claims a defect on a specific endpoint, that endpoint MUST be observed in telemetry
                    if f_target.startswith("/api/") or "orders" in f_target:
                        observed_urls = [
                            (getattr(e, "url", "") if hasattr(e, "url") else e.get("url", ""))
                            for e in events
                        ]
                        if not any(f_target in u or u in f_target for u in observed_urls):
                            return False  # Expected interaction was never observed on wire

        return True


@dataclass
class ExplorationReport(BaseContract):
    module_id: str
    run_id: str = ""
    candidate_experiments_generated: int = 0
    candidate_applicable: int = 0
    candidate_unique: int = 0
    candidate_policy_approved: int = 0
    candidate_budget_selected: int = 0
    tests_planned: int = 0
    tests_evolved: int = 0
    tests_executed: int = 0

    unique_paths: int = 0
    api_endpoints_discovered: int = 0
    api_endpoints_exercised: int = 0
    api_endpoints_covered: float = 0.0

    ui_workflows_discovered: int = 0
    ui_workflows_exercised: int = 0
    ui_workflows_covered: float = 0.0

    state_transitions_discovered: int = 0
    state_transitions_exercised: int = 0
    state_transitions_covered: float = 0.0

    executable_invariants_total: int = 18
    executable_invariants_exercised: int = 0
    executable_invariants_covered: float = 0.0

    semantic_expectations_total: int = 99
    security_hypotheses_covered: float = 0.0
    mutation_operators_covered: float = 0.0

    # Backward compatibility fields
    tests_generated: int = 0
    invariants_verified: int = 0
    security_hypotheses: int = 0
    performance_scenarios: int = 0

    # Target and execution environment transparency
    target_environment: str = "SIMULATION"  # SIMULATION, STAGING, LIVE
    execution_mode: str = "SIMULATION"      # SIMULATION, STAGING, LIVE
    runner_type: str = "SimulationRunner"   # SimulationRunner, HTTPXRunner, PlaywrightRunner
    target_url: str = ""
    network_execution: bool = False

    findings: List[Dict[str, Any]] = field(default_factory=list)
    coverage_gaps: List[str] = field(default_factory=list)
    evolution_tree: Optional[str] = None
    duration_seconds: float = 0.0

    def __post_init__(self):
        if not self.tests_generated and self.candidate_experiments_generated:
            self.tests_generated = self.candidate_experiments_generated
        elif not self.candidate_experiments_generated and self.tests_generated:
            self.candidate_experiments_generated = self.tests_generated
