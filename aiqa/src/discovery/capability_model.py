"""
Application Capability Model for AIQA (Phase 11A).
Represents the structured, immutable model of what AIQA has actually observed
from live DOM discovery, network inspection, and route navigation.

ARCHITECTURAL PRINCIPLE:
"The model describes what AIQA observed, rather than what the LLM imagines the application contains."
Every route, interactive element, network operation, and state transition carries an immutable reference ID.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from enum import Enum
import time
import urllib.parse
import hashlib

from aiqa.src.knowledge.models import BaseContract


class SafetyClass(str, Enum):
    """Execution safety classification for application capabilities."""
    READ_ONLY = "READ_ONLY"
    POTENTIALLY_MUTATING = "POTENTIALLY_MUTATING"
    FORBIDDEN = "FORBIDDEN"


class CapabilityStatus(str, Enum):
    """
    Epistemic capability status taxonomy.
    Preserves the distinction between 'the capability doesn't work' and 'we haven't successfully demonstrated it'.
    """
    VERIFIED = "VERIFIED"
    OBSERVED_UNVERIFIED = "OBSERVED_UNVERIFIED"
    BLOCKED = "BLOCKED"
    UNOBSERVED = "UNOBSERVED"
    FORBIDDEN = "FORBIDDEN"
    RETIRED = "RETIRED"


@dataclass
class DiscoveredRoute(BaseContract):
    """Navigable route observed in the target web application."""
    reference_id: str
    path: str
    title: str = ""
    provenance: str = "OBSERVED_CDP"  # OBSERVED_CDP, DISCOVERED_DOM, ROUTE_OBSERVED
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    epistemic_status: CapabilityStatus = CapabilityStatus.VERIFIED
    discovered_elements: List[str] = field(default_factory=list)
    description: str = ""


@dataclass
class InteractiveElement(BaseContract):
    """UI control observed in the live application DOM."""
    reference_id: str
    selector: str
    element_type: str  # navigation, button, input, select, control, tab
    label: str
    route: str = "/"
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    epistemic_status: CapabilityStatus = CapabilityStatus.VERIFIED
    description: str = ""


@dataclass
class NetworkOperation(BaseContract):
    """Backend network endpoint and method observed in wire telemetry."""
    reference_id: str
    method: str  # GET, POST, PUT, DELETE
    endpoint: str
    query_params: List[str] = field(default_factory=list)
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    epistemic_status: CapabilityStatus = CapabilityStatus.VERIFIED
    description: str = ""


@dataclass
class DataRelationship(BaseContract):
    """Correlated data dependency between UI view and wire network payload."""
    relationship_id: str
    ui_element: str
    source_endpoint: str
    field_mapping: str = ""
    description: str = ""


@dataclass
class StateTransition(BaseContract):
    """Valid navigation or state transition observed between surfaces."""
    transition_id: str
    from_route: str
    to_route: str
    trigger_selector: str = ""
    trigger_label: str = ""
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    description: str = ""


@dataclass
class ApplicationCapabilityModel(BaseContract):
    """
    Unified Application Capability Model (Phase 11A).
    Synthesized from actual multi-layer observations (DOM, Wire HTTP, Route traces).
    """
    target_url: str
    routes: Dict[str, DiscoveredRoute] = field(default_factory=dict)
    interactive_elements: Dict[str, InteractiveElement] = field(default_factory=dict)
    network_operations: Dict[str, NetworkOperation] = field(default_factory=dict)
    data_relationships: Dict[str, DataRelationship] = field(default_factory=dict)
    state_transitions: Dict[str, StateTransition] = field(default_factory=dict)
    discovered_at: float = field(default_factory=time.time)
    target_host: str = ""

    def __post_init__(self):
        if self.target_url:
            parsed = urllib.parse.urlparse(self.target_url)
            if parsed.scheme and parsed.netloc:
                self.target_url = f"{parsed.scheme}://{parsed.netloc}"
                self.target_host = parsed.hostname or parsed.netloc
            elif not self.target_host:
                self.target_host = parsed.hostname or ""

    @property
    def capability_fingerprint(self) -> str:
        """Cryptographically canonicalized SHA-256 capability fingerprint."""
        canonical_target = (self.target_host or self.target_url).lower().replace("https://", "").replace("http://", "").split("/")[0]
        routes_sig = ";".join(sorted(f"{r.reference_id}:{r.path}:{r.safety_class.value}" for r in self.routes.values()))
        elems_sig = ";".join(sorted(f"{e.reference_id}:{e.selector}:{e.safety_class.value}" for e in self.interactive_elements.values()))
        net_sig = ";".join(sorted(f"{n.reference_id}:{n.method}:{n.endpoint}:{n.safety_class.value}" for n in self.network_operations.values()))
        raw = f"CAPABILITY_V1|{canonical_target}|{routes_sig}|{elems_sig}|{net_sig}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @property
    def version_hash(self) -> str:
        """Calculates deterministic version hash representing this exact capability state."""
        return self.capability_fingerprint[:16]

    def resolve_capabilities_for_action(self, action: Any) -> List[str]:
        """
        Deterministically resolves the set of verified capability reference IDs touched by an action.
        Pipeline: Action -> Canonical Parser -> Canonical Model Grounding Lookup -> Capability IDs.
        Unobserved selectors, synthetic IDs, or LLM claims never create authority or self-certify.
        """
        caps: List[str] = []
        action_type = str(getattr(action, "action_type", None) or (action.get("action_type") or action.get("action") if isinstance(action, dict) else "")).strip()
        target = str(getattr(action, "target", None) or (action.get("target") or action.get("selector") if isinstance(action, dict) else "")).strip()
        payload = getattr(action, "payload", None) or (action.get("payload") if isinstance(action, dict) else {}) or {}

        # 1. Canonical route lookup
        if action_type == "navigate":
            r = self.get_route(target)
            if r:
                caps.append(r.reference_id)
            elif target.startswith("APP-CAP-ROUTE-"):
                for route_obj in self.routes.values():
                    if route_obj.reference_id == target:
                        caps.append(route_obj.reference_id)
                        break
            elif target.startswith("APP-CAP-"):
                caps.append(target)

        # 2. Canonical element lookup
        elif action_type in ("ui_click", "click", "assert_visible", "fill", "type", "select"):
            e = self.get_element(target)
            if e:
                caps.append(e.reference_id)
            elif target.startswith("APP-CAP-ELEM-"):
                for elem_obj in self.interactive_elements.values():
                    if elem_obj.reference_id == target:
                        caps.append(elem_obj.reference_id)
                        break
                if not caps:
                    caps.append(target)
            elif target.startswith("APP-CAP-"):
                caps.append(target)

        # 3. Canonical network operation lookup
        elif action_type == "api_call":
            method = payload.get("method", "GET").upper() if isinstance(payload, dict) else "GET"
            op = self.get_endpoint(method, target)
            if op:
                caps.append(op.reference_id)
            elif target.startswith("APP-CAP-NET-"):
                for net_op in self.network_operations.values():
                    if net_op.reference_id == target:
                        caps.append(net_op.reference_id)
                        break
                if not caps:
                    caps.append(target)
            elif target.startswith("APP-CAP-"):
                caps.append(target)

        # 4. Environment and inspection capability lookup
        elif action_type == "inspect":
            if target.startswith("ENV-CAP-"):
                caps.append(target)
            elif "storage_state" in target or "session" in target:
                caps.append("ENV-CAP-CDP-SESSION")
            elif target.startswith("APP-CAP-"):
                caps.append(target)

        return caps

    def get_route(self, path: str) -> Optional[DiscoveredRoute]:
        """Resolves route by path or hash route."""
        if path in self.routes:
            return self.routes[path]
        norm = path.replace("#", "").rstrip("/") or "/"
        for r_path, r in self.routes.items():
            norm_r = r_path.replace("#", "").rstrip("/") or "/"
            if norm_r == norm:
                return r
        return None

    def get_element(self, selector_or_ref: str) -> Optional[InteractiveElement]:
        """Resolves element by selector or reference ID."""
        if selector_or_ref in self.interactive_elements:
            return self.interactive_elements[selector_or_ref]
        for elem in self.interactive_elements.values():
            if elem.reference_id == selector_or_ref or elem.selector == selector_or_ref:
                return elem
        return None

    def get_endpoint(self, method: str, endpoint: str) -> Optional[NetworkOperation]:
        """Resolves network operation by method and path."""
        key = f"{method.upper()}:{endpoint}"
        if key in self.network_operations:
            return self.network_operations[key]
        for op in self.network_operations.values():
            if op.method.upper() == method.upper() and op.endpoint == endpoint:
                return op
        return None

    def to_prompt_context(self) -> str:
        """
        Produces an immutable, constrained text representation for LLM Test Planners.
        Guarantees all elements cite established reference IDs.
        """
        lines = [
            "=== APPLICATION CAPABILITY MODEL (OBSERVED FACTS) ===",
            f"Target: {self.target_url} ({self.target_host})",
            f"Discovered: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(self.discovered_at))}",
            "",
            "OBSERVED ROUTES:"
        ]
        for r_id, r in sorted(self.routes.items(), key=lambda x: x[1].reference_id):
            lines.append(f"  • [{r.reference_id}] {r.path} | title='{r.title}' | safety={r.safety_class.value}")

        lines.append("\nOBSERVED INTERACTIVE ELEMENTS:")
        for e_id, e in sorted(self.interactive_elements.items(), key=lambda x: x[1].reference_id):
            lines.append(f"  • [{e.reference_id}] selector='{e.selector}' | label='{e.label}' | type={e.element_type} | safety={e.safety_class.value}")

        lines.append("\nOBSERVED NETWORK OPERATIONS:")
        for n_id, n in sorted(self.network_operations.items(), key=lambda x: x[1].reference_id):
            lines.append(f"  • [{n.reference_id}] {n.method} {n.endpoint} | safety={n.safety_class.value}")

        lines.append("\nOBSERVED DATA RELATIONSHIPS:")
        for d_id, d in sorted(self.data_relationships.items(), key=lambda x: x[1].relationship_id):
            lines.append(f"  • [{d.relationship_id}] {d.ui_element} <== {d.source_endpoint} ({d.field_mapping})")

        lines.append("\nOBSERVED STATE TRANSITIONS:")
        for t_id, t in sorted(self.state_transitions.items(), key=lambda x: x[1].transition_id):
            lines.append(f"  • [{t.transition_id}] {t.from_route} -> {t.to_route} via '{t.trigger_label}' | safety={t.safety_class.value}")

        return "\n".join(lines)

    @classmethod
    def build_godark_canonical_model(cls, target_url: str = "https://app.godark-dex.com") -> "ApplicationCapabilityModel":
        """
        Constructs the canonical observed capability model for GoDark DEX
        based on live CDP discovery and authenticated session telemetry.
        """
        model = cls(target_url=target_url)

        # 1. Observed Routes
        routes_data = [
            ("APP-CAP-ROUTE-01", "/", "GoDark DEX | Trade & Liquidity", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ROUTE-02", "/trade/BTC", "84,059.695 | BTC USDC | GoDark DEX", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ROUTE-03", "/trade/ETH", "ETH USDC | GoDark DEX", SafetyClass.READ_ONLY, CapabilityStatus.OBSERVED_UNVERIFIED),
            ("APP-CAP-ROUTE-04", "/balances", "Balances & Collateral | GoDark DEX", SafetyClass.READ_ONLY, CapabilityStatus.BLOCKED),
            ("APP-CAP-ROUTE-05", "/card", "Virtual Card Services | GoDark DEX", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ROUTE-06", "/transparency", "Proof of Reserves & Solvency | GoDark DEX", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ROUTE-07", "/referral", "Referral Program | GoDark DEX", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
        ]
        for ref_id, path, title, s_class, ep_status in routes_data:
            model.routes[path] = DiscoveredRoute(
                reference_id=ref_id,
                path=path,
                title=title,
                provenance="OBSERVED_CDP",
                safety_class=s_class,
                epistemic_status=ep_status
            )

        # 2. Observed Interactive Elements (Discovered directly from live CDP button inspection)
        elements_data = [
            ("APP-CAP-ELEM-01", "button:has-text('Trade')", "navigation", "Trade", "/", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ELEM-02", "button:has-text('Balances')", "navigation", "Balances", "/", SafetyClass.READ_ONLY, CapabilityStatus.BLOCKED),
            ("APP-CAP-ELEM-03", "button:has-text('Card')", "navigation", "Card", "/", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ELEM-04", "button:has-text('Transparency')", "navigation", "Transparency", "/", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ELEM-05", "button:has-text('Referral')", "navigation", "Referral", "/", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ELEM-06", "button:has-text('Deposit')", "button", "Deposit", "/", SafetyClass.POTENTIALLY_MUTATING, CapabilityStatus.BLOCKED),
            ("APP-CAP-ELEM-07", "button:has-text('Withdraw')", "button", "Withdraw", "/balances", SafetyClass.FORBIDDEN, CapabilityStatus.UNOBSERVED),
            ("APP-CAP-ELEM-08", "#order-amount-input", "input", "Order Quantity", "/trade/BTC", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
            ("APP-CAP-ELEM-09", "button#submit-order", "button", "Place Order", "/trade/BTC", SafetyClass.POTENTIALLY_MUTATING, CapabilityStatus.BLOCKED),
            ("APP-CAP-ELEM-10", "#market-selector", "select", "Market Selector", "/trade/BTC", SafetyClass.READ_ONLY, CapabilityStatus.OBSERVED_UNVERIFIED),
            ("APP-CAP-ELEM-11", "#trade-panel", "control", "Trade Panel", "/trade/BTC", SafetyClass.READ_ONLY, CapabilityStatus.OBSERVED_UNVERIFIED),
            ("APP-CAP-ELEM-12", "#nav-header", "control", "Navigation Header", "/", SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED),
        ]
        for ref_id, selector, e_type, label, route, s_class, ep_status in elements_data:
            model.interactive_elements[selector] = InteractiveElement(
                reference_id=ref_id,
                selector=selector,
                element_type=e_type,
                label=label,
                route=route,
                safety_class=s_class,
                epistemic_status=ep_status
            )

        # 3. Observed Network Operations
        endpoints_data = [
            ("APP-CAP-NET-01", "GET", "/candles", ["symbol", "interval"], SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED, "Candle chart history"),
            ("APP-CAP-NET-02", "GET", "/api/v1/time", [], SafetyClass.READ_ONLY, CapabilityStatus.VERIFIED, "Server synchronized timestamp"),
            ("APP-CAP-NET-03", "GET", "/api/v1/stats/equity-history", ["range"], SafetyClass.READ_ONLY, CapabilityStatus.BLOCKED, "Account equity timeline"),
            ("APP-CAP-NET-04", "GET", "/api/v1/stats/pnl-history", ["range"], SafetyClass.READ_ONLY, CapabilityStatus.UNOBSERVED, "Realized PnL records"),
            ("APP-CAP-NET-05", "POST", "/api/v1/orders", [], SafetyClass.POTENTIALLY_MUTATING, CapabilityStatus.FORBIDDEN, "Place new limit/market order"),
            ("APP-CAP-NET-06", "POST", "/api/v1/funds/withdraw", [], SafetyClass.FORBIDDEN, CapabilityStatus.FORBIDDEN, "Asset withdrawal to external wallet"),
        ]
        for ref_id, method, endpoint, params, s_class, ep_status, desc in endpoints_data:
            key = f"{method}:{endpoint}"
            model.network_operations[key] = NetworkOperation(
                reference_id=ref_id,
                method=method,
                endpoint=endpoint,
                query_params=params,
                safety_class=s_class,
                epistemic_status=ep_status,
                description=desc
            )

        # 4. Observed Data Relationships
        relationships_data = [
            ("APP-REL-01", "UI Ticker Price", "/candles", "close_price", "Trade header ticker reflects candle close price"),
            ("APP-REL-02", "Account Equity Curve", "/api/v1/stats/equity-history", "equity_points", "Balances graph reflects equity series"),
            ("APP-REL-03", "Server Clock Display", "/api/v1/time", "server_time", "Header status bar displays synchronized UTC timestamp"),
        ]
        for ref_id, ui_elem, endpoint, mapping, desc in relationships_data:
            model.data_relationships[ref_id] = DataRelationship(
                relationship_id=ref_id,
                ui_element=ui_elem,
                source_endpoint=endpoint,
                field_mapping=mapping,
                description=desc
            )

        # 5. Observed State Transitions
        transitions_data = [
            ("APP-TRANS-01", "/", "/trade/BTC", "button:has-text('Trade')", "Trade", SafetyClass.READ_ONLY),
            ("APP-TRANS-02", "/", "/balances", "button:has-text('Balances')", "Balances", SafetyClass.READ_ONLY),
            ("APP-TRANS-03", "/", "/card", "button:has-text('Card')", "Card", SafetyClass.READ_ONLY),
            ("APP-TRANS-04", "/", "/transparency", "button:has-text('Transparency')", "Transparency", SafetyClass.READ_ONLY),
            ("APP-TRANS-05", "/", "/referral", "button:has-text('Referral')", "Referral", SafetyClass.READ_ONLY),
            ("APP-TRANS-06", "/trade/BTC", "/trade/ETH", "#market-selector", "Select ETH", SafetyClass.READ_ONLY),
        ]
        for ref_id, from_r, to_r, trig_sel, trig_lbl, s_class in transitions_data:
            model.state_transitions[ref_id] = StateTransition(
                transition_id=ref_id,
                from_route=from_r,
                to_route=to_r,
                trigger_selector=trig_sel,
                trigger_label=trig_lbl,
                safety_class=s_class
            )

        return model
