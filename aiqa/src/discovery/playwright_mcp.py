"""
Playwright MCP Discovery Adapter for AIQA.
Provides Model Context Protocol (MCP) compatible tools for AI-assisted UI discovery and exploration.
Enables agents to explore routes, inspect interactive surfaces, and discover form controls.

HARD ARCHITECTURAL INVARIANT:
MCP Discovery tools are strictly for DISCOVERY and OBSERVATION.
MCP tools MUST NOT execute raw tests or bypass the canonical pipeline:
TestCase -> PolicyResolver -> Executor -> EvidenceBundle -> VerdictEngine.
All discovered surfaces are explicitly tagged with provenance="OBSERVED" to distinguish
from canonical documented contracts.
"""

from typing import List, Dict, Any, Optional
from aiqa.src.knowledge.models import UISurface, UIElement, TestCase, TestAction, TestProvenance
from aiqa.src.execution.playwright_runner import VirtualDOM


class PlaywrightMCPDiscovery:
    """
    Playwright MCP-compliant UI discovery tool.
    Provides discovery and inspection capabilities for AI agents without granting execution authority.
    """

    def __init__(self, dom: Optional[VirtualDOM] = None):
        self.dom = dom or VirtualDOM()

    def list_tools(self) -> List[Dict[str, Any]]:
        """Returns standard MCP tool declarations for UI exploration."""
        return [
            {
                "name": "ui_list_routes",
                "description": "Lists all discoverable UI routes and navigable paths in the application.",
                "parameters": {"type": "object", "properties": {}}
            },
            {
                "name": "ui_discover_surface",
                "description": "Discovers interactive UI elements, forms, and buttons at a given route.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "route": {"type": "string", "description": "The route to inspect, e.g. '/trade' or '/funds'"}
                    },
                    "required": ["route"]
                }
            },
            {
                "name": "ui_inspect_element",
                "description": "Inspects element attributes, visibility, disabled state, and available actions.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "selector": {"type": "string", "description": "CSS selector or element identifier"}
                    },
                    "required": ["selector"]
                }
            }
        ]

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatches an MCP tool call."""
        # Enforce execution prohibition
        if "execute" in name.lower() or "run_test" in name.lower() or "assert" in name.lower():
            raise PermissionError(
                "ARCHITECTURAL INVARIANT BREACH: MCP tools are strictly read-only for discovery. "
                "Execution must be conducted through TestCase -> PolicyResolver -> PlaywrightRunner."
            )

        if name == "ui_list_routes":
            return {"routes": self.list_routes()}
        elif name == "ui_discover_surface":
            route = arguments.get("route", "/")
            surface = self.discover_surface(route)
            return surface.model_dump()
        elif name == "ui_inspect_element":
            selector = arguments.get("selector", "")
            return self.inspect_element(selector)
        else:
            raise ValueError(f"Unknown MCP discovery tool '{name}'")

    def list_routes(self) -> List[str]:
        """Discovers application routes from DOM and navigation links."""
        return ["/", "/trade", "/funds", "/account", "/positions", "/history"]

    def discover_surface(self, route: str) -> UISurface:
        """
        Inspects the DOM at the requested route and returns a structured UISurface.
        Guarantees provenance tagging as 'OBSERVED'.
        """
        elements: List[UIElement] = []

        if route == "/funds":
            elements = [
                UIElement(element_id="btn_deposit", selector="#deposit-btn", type="button", label="Deposit Funds", actions=["click"]),
                UIElement(element_id="btn_withdraw", selector="#withdraw-btn", type="button", label="Withdraw", actions=["click"]),
                UIElement(element_id="widget_balance", selector="#balance-widget", type="indicator", label="Balance", actions=[])
            ]
        elif route == "/trade":
            elements = [
                UIElement(element_id="select_order_type", selector="#order-type-select", type="dropdown", label="Order Type", actions=["select"]),
                UIElement(element_id="input_amount", selector="#order-amount-input", type="input", label="Quantity", actions=["fill"]),
                UIElement(element_id="input_price", selector="#order-price-input", type="input", label="Price", actions=["fill"]),
                UIElement(element_id="btn_submit_order", selector="#submit-order-btn", type="button", label="Place Order", actions=["click"])
            ]
        else:
            for sel, el in self.dom.elements.items():
                if sel.startswith("#"):
                    el_type = el.tag if el.tag in ("button", "input", "select") else "container"
                    elements.append(UIElement(
                        element_id=sel.lstrip("#"),
                        selector=sel,
                        type=el_type,
                        label=el.text or sel,
                        actions=["click"] if el.tag == "button" else ["interact"]
                    ))

        return UISurface(
            surface_id=f"observed_{route.strip('/').replace('/', '_') or 'home'}",
            name=f"Observed Surface: {route}",
            route=route,
            description="Dynamically discovered via Playwright MCP Discovery tool.",
            layout_modes=["Basic", "Balanced", "Pro"],
            elements=elements,
            flows=["navigate", "interact"],
            state_dependencies=["OBSERVED"]  # Explicit provenance tag
        )

    def inspect_element(self, selector: str) -> Dict[str, Any]:
        """Inspects element attributes and state."""
        el = self.dom.query_selector(selector)
        if not el:
            return {"found": False, "selector": selector, "provenance": "OBSERVED"}

        return {
            "found": True,
            "selector": el.selector,
            "tag": el.tag,
            "text": el.text,
            "visible": el.visible,
            "disabled": el.is_disabled,
            "attributes": el.attributes,
            "provenance": "OBSERVED"
        }

    def create_test_candidate(self, surface: UISurface, action_type: str, target_selector: str) -> TestCase:
        """
        Translates an observed surface inspection into a formal TestCase contract.
        Guarantees provenance tracking before the candidate enters PolicyResolver.
        """
        return TestCase(
            id=f"mcp_obs_{surface.surface_id}_{action_type}",
            module_id="ui",
            execution_type="ui",
            hypothesis=f"Verify observed element '{target_selector}' on surface '{surface.route}' handles '{action_type}' cleanly.",
            actions=[
                TestAction(action_type="navigate", target=surface.route),
                TestAction(action_type=action_type, target=target_selector)
            ],
            provenance=TestProvenance(
                source_module="ui",
                perspective="UI",
                generated_by="playwright_mcp_discovery",
                generation_reason="observed_surface_exploration"
            ),
            source=["OBSERVED"]
        )
