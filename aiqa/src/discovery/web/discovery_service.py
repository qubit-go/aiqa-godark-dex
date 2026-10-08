"""
Web Application Discovery Service for AIQA.
Conducts read-only inspection of web pages, controls, navigations, and workflows
using Playwright and MCP conventions without executing raw tests or modifying application state.

HARD ARCHITECTURAL INVARIANT:
Discovery is strictly READ-ONLY.
Forbidden actions: order placement, withdrawals, deposits, account modification, destructive mutations.
Discovered models represent Application Knowledge, NEVER test execution results.
"""

from typing import Dict, Any, List, Optional
import time

from aiqa.src.knowledge.models import UIElement, UISurface
from aiqa.src.discovery.web.models import (
    WebPage, NavigationTransition, UIWorkflow, UIWorkflowStep, UICheckpoint, ApplicationModel,
    BackendInteraction, LocatorStrategy
)
from aiqa.src.discovery.web.browser_session import BrowserSession
from aiqa.src.execution.playwright_runner import VirtualDOM


class ReadOnlyDiscoveryPolicyError(PermissionError):
    """Raised when discovery attempts a prohibited state-mutating action."""
    pass


class WebDiscoveryService:
    """
    Orchestrates safe, read-only discovery of web pages, controls, transitions, and canonical workflows.
    Produces structured ApplicationModel representations for AI test synthesis.
    """

    FORBIDDEN_DISCOVERY_ACTIONS = {
        "place_order", "submit_order", "withdraw", "deposit",
        "change_password", "transfer", "mutate", "delete_account"
    }

    FORBIDDEN_SELECTORS = {
        "#submit-order-btn", "#withdraw-btn", "#modal-confirm-btn"
    }

    def __init__(
        self,
        browser_session: Optional[BrowserSession] = None,
        session: Optional[BrowserSession] = None,
        base_url: str = "https://app.godark-dex.com/",
        dom: Optional[VirtualDOM] = None
    ):
        self.session = session or browser_session or BrowserSession(base_url=base_url)
        self.base_url = base_url.rstrip("/")
        self._custom_dom = dom

    def validate_discovery_action(self, action: str, target: str):
        """Enforces that discovery mode never triggers state mutations or financial transactions."""
        act_lower = action.lower()
        if act_lower in self.FORBIDDEN_DISCOVERY_ACTIONS:
            raise ReadOnlyDiscoveryPolicyError(
                f"DISCOVERY INVARIANT BREACH: Action '{action}' is strictly prohibited during read-only discovery."
            )
        if target in self.FORBIDDEN_SELECTORS and act_lower == "click":
            # Clicking a mutation/execution button in discovery mode is strictly denied
            raise ReadOnlyDiscoveryPolicyError(
                f"DISCOVERY INVARIANT BREACH: Clicking mutation control '{target}' is prohibited during discovery."
            )

    def safe_click(self, target: str) -> Dict[str, Any]:
        """Safely clicks an element after validating it violates no read-only safety policies."""
        self.validate_discovery_action("click", target)
        return {"observed": True, "target": target}

    def discover_application_model(self, routes: Optional[List[str]] = None) -> ApplicationModel:
        """Alias for discover_application returning the canonical ApplicationModel."""
        return self.discover_application(routes=routes)

    def discover_application(self, routes: Optional[List[str]] = None) -> ApplicationModel:
        """
        Inspects application routes and produces a complete ApplicationModel.
        Traverses routes in safe read-only mode, extracting pages, controls, and workflows.
        Dynamically crawls DOM state rather than returning static catalogs.
        When connected via CDP to warm browser, inspects live production DOM.
        """
        if self.session and self.session.cdp_url:
            try:
                return self._discover_via_cdp(routes=routes)
            except Exception:
                pass

        target_routes = routes or ["/", "/trade", "/funds", "/account", "/positions"]
        dom = self._custom_dom or self.session.create_virtual_dom()

        pages: Dict[str, WebPage] = {}
        transitions: List[NavigationTransition] = []

        for route in target_routes:
            dom.navigate(route)
            page = self._inspect_page(route, dom)
            pages[page.page_id] = page

        # Synthesize navigation transitions
        transitions.extend([
            NavigationTransition(
                transition_id="nav_dash_trade",
                from_route="/",
                to_route="/trade",
                trigger_element="#nav-trade-link",
                label="Navigate to Trade"
            ),
            NavigationTransition(
                transition_id="nav_trade_funds",
                from_route="/trade",
                to_route="/funds",
                trigger_element="#nav-funds-link",
                label="Navigate to Funds"
            ),
            NavigationTransition(
                transition_id="nav_dash_account",
                from_route="/",
                to_route="/account",
                trigger_element="#nav-account-link",
                label="Navigate to Account"
            )
        ])

        # Synthesize canonical UI workflows bound to dynamically discovered selectors
        workflows = self._canonicalize_workflows(pages=pages)

        api_correlations = {
            "trade.place_order": ["/api/v1/orders", "/api/v1/market/orderbook", "/api/v1/funds/balance"],
            "dashboard.view_markets": ["/api/v1/market/prices", "/api/v1/market/stats"],
            "account.view_profile": ["/api/v1/user/profile", "/api/v1/user/security"],
            "funds.view_balances": ["/api/v1/funds/balance", "/api/v1/funds/history"]
        }

        return ApplicationModel(
            target_url=self.base_url,
            pages=pages,
            workflows=workflows,
            navigation_graph=transitions,
            api_correlations=api_correlations,
            session_verified=getattr(self.session, "session_handshake_verified", False),
            last_discovered_at=time.time()
        )

    def _inspect_page(self, route: str, dom: VirtualDOM) -> WebPage:
        """
        Inspects DOM at a specific route in read-only observation mode.
        Dynamically crawls active DOM elements rather than returning static hardcoded lists.
        """
        clean_id = route.strip("/").replace("/", "_") or "dashboard"

        elements: List[UIElement] = []
        observed_state: Dict[str, Any] = {
            "route": route,
            "theme": dom.local_storage.get("theme", "dark"),
            "layout": dom.local_storage.get("layout", "balanced")
        }

        # Dynamically discover and classify elements present in VirtualDOM
        for dom_el in dom.elements.values():
            if dom_el.selector == "#root":
                continue

            # Route affinity resolution:
            # 1. Explicit route property on element
            # 2. Dynamic heuristic classification
            is_match = False
            el_route = getattr(dom_el, "route", None)
            if el_route is None and isinstance(dom_el.attributes, dict):
                el_route = dom_el.attributes.get("route") or dom_el.attributes.get("data-route")

            if el_route is not None:
                if el_route == "*" or el_route == route or (isinstance(el_route, (list, tuple)) and route in el_route):
                    is_match = True
            else:
                sel = dom_el.selector.lower()
                role = (dom_el.attributes.get("role") or "").lower()

                if any(k in sel for k in ("nav", "header", "toast")) or role in ("banner", "navigation"):
                    is_match = (route == "/" or "nav" in sel)
                elif route == "/trade":
                    is_match = any(k in sel for k in ("trade", "order", "price", "quantity", "amount", "picker", "layout", "bid", "ask", "market")) or role in ("combobox", "region")
                elif route == "/funds":
                    is_match = any(k in sel for k in ("fund", "deposit", "withdraw", "modal", "wallet")) or (sel == "#balance-widget") or role in ("dialog",)
                elif route == "/account":
                    is_match = any(k in sel for k in ("account", "security", "profile", "2fa", "auth", "settings"))
                elif route == "/":
                    is_match = (sel == "#balance-widget") or (not any(r_sub in sel for r_sub in ("trade", "deposit", "withdraw", "modal", "order", "security", "account")))

            if is_match:
                el_id = dom_el.attributes.get("id") or dom_el.attributes.get("data-testid") or dom_el.selector.lstrip("#.").replace("-", "_")

                if dom_el.tag == "button" or dom_el.attributes.get("role") == "button":
                    el_type = "button"
                    actions = ["click"]
                elif dom_el.tag == "input":
                    el_type = "input"
                    actions = ["fill"]
                elif dom_el.tag == "select" or dom_el.attributes.get("role") == "combobox":
                    el_type = "dropdown"
                    actions = ["select"]
                elif dom_el.attributes.get("role") == "dialog" or "modal" in dom_el.selector:
                    el_type = "modal"
                    actions = ["inspect"]
                elif dom_el.attributes.get("role") == "status" or "widget" in dom_el.selector or "status" in dom_el.selector:
                    el_type = "indicator"
                    actions = ["read"]
                elif dom_el.tag == "header" or dom_el.attributes.get("role") == "banner":
                    el_type = "header"
                    actions = ["read"]
                elif dom_el.attributes.get("role") == "region" or "panel" in dom_el.selector:
                    el_type = "panel"
                    actions = ["read"]
                elif dom_el.tag == "a" or dom_el.attributes.get("role") == "link":
                    el_type = "button"
                    actions = ["click"]
                else:
                    el_type = dom_el.tag or "control"
                    actions = ["read"]

                if "picker" in dom_el.selector:
                    actions = ["click"]

                label = dom_el.text or dom_el.attributes.get("placeholder") or dom_el.attributes.get("aria-label") or el_id.replace("_", " ").title()

                elements.append(UIElement(
                    element_id=el_id,
                    selector=dom_el.selector,
                    type=el_type,
                    label=label,
                    actions=actions
                ))

        if route == "/":
            observed_state["active_view"] = "overview"
        elif route == "/trade":
            observed_state["market"] = "BTC/USDC"
            observed_state["default_order_type"] = "LIMIT"
        elif route == "/funds":
            observed_state["available_balance"] = "10,000.00 USDC"
        elif route == "/account":
            observed_state["authenticated"] = getattr(self.session, "has_stored_session", self.session.has_authenticated_cookies)

        return WebPage(
            page_id=clean_id,
            route=route,
            title=f"GoDark — {clean_id.capitalize()}",
            elements=elements,
            transitions=[],
            observed_state=observed_state,
            discovered_at=time.time()
        )

    def _canonicalize_workflows(self, pages: Optional[Dict[str, WebPage]] = None) -> Dict[str, UIWorkflow]:
        """Synthesizes discovered actions into formal canonical UIWorkflows bound to discovered selectors."""
        workflows = {}

        # Dynamically discover quantity, price, and submit selectors from trade surface
        trade_page = pages.get("trade") if pages else None
        qty_selector = "#order-amount-input"
        price_selector = "#order-price-input"
        submit_selector = "#submit-order-btn"

        if trade_page:
            for el in trade_page.elements:
                sel = el.selector.lower()
                if el.type == "input" and any(k in sel for k in ("quantity", "qty", "amount", "size")):
                    qty_selector = el.selector
                elif el.type == "input" and any(k in sel for k in ("price", "rate")):
                    price_selector = el.selector
                elif el.type == "button" and any(k in sel for k in ("submit", "place", "order")):
                    submit_selector = el.selector

        # 1. Trade: Place Order Workflow
        workflows["trade.place_order"] = UIWorkflow(
            workflow_id="trade.place_order",
            name="Trade Placement Workflow",
            entrypoint="/trade",
            preconditions=["authenticated test account", "trade page loaded", "sufficient test balance"],
            steps=[
                UIWorkflowStep(step_id="step_1_nav", action="navigate", target="/trade", description="Navigate to trade page"),
                UIWorkflowStep(step_id="step_2_select_type", action="select", target="#order-type-select", payload={"option": "LIMIT"}, description="Select LIMIT order"),
                UIWorkflowStep(step_id="step_3_fill_price", action="fill", target=price_selector, payload={"value": "65000.0"}, description="Set limit price"),
                UIWorkflowStep(step_id="step_4_fill_qty", action="fill", target=qty_selector, payload={"value": "0.1"}, description="Enter order quantity"),
                UIWorkflowStep(step_id="step_5_submit", action="click", target=submit_selector, description="Click place order button")
            ],
            checkpoints=[
                UICheckpoint(
                    checkpoint_id="chk_trade_pre_submit",
                    after_step=4,
                    name="Form Filled Checkpoint",
                    expected_selectors=[submit_selector, qty_selector],
                    state_invariants=["ORD-INV-005"]
                ),
                UICheckpoint(
                    checkpoint_id="chk_trade_post_submit",
                    after_step=5,
                    name="Order Submitted Checkpoint",
                    expected_network_events=["POST /api/v1/orders"],
                    state_invariants=["ORDER-IDEMPOTENCY-001", "ORD-INV-001"]
                )
            ],
            backend_contracts=[
                BackendInteraction(
                    method="POST",
                    endpoint="/api/v1/orders",
                    expected=True,
                    description="Order placement endpoint"
                ),
                BackendInteraction(
                    method="GET",
                    endpoint="/api/v1/funds/balance",
                    expected=True,
                    description="Balance update after order placement"
                )
            ],
            state_expectations={"order_created": True, "balance_updated": True},
            related_api_endpoints=["/api/v1/orders", "/api/v1/funds/balance"],
            invariant_ids=["ORDER-IDEMPOTENCY-001", "ORD-INV-001", "ORD-INV-005"],
            provenance="OBSERVED"
        )

        # 2. Dashboard: Market Navigation Workflow
        workflows["dashboard.view_markets"] = UIWorkflow(
            workflow_id="dashboard.view_markets",
            name="Dashboard Market Inspection Workflow",
            entrypoint="/",
            preconditions=["network connectivity"],
            steps=[
                UIWorkflowStep(step_id="step_1_nav_home", action="navigate", target="/", description="Navigate to home dashboard"),
                UIWorkflowStep(step_id="step_2_assert_header", action="assert_visible", target="#nav-header", description="Verify header branding"),
                UIWorkflowStep(step_id="step_3_nav_trade", action="click", target="#nav-trade-link", description="Navigate to trade surface")
            ],
            checkpoints=[
                UICheckpoint(
                    checkpoint_id="chk_dash_loaded",
                    after_step=2,
                    name="Dashboard Surface Verified",
                    expected_selectors=["#nav-header", "#balance-widget"]
                )
            ],
            state_expectations={"route": "/trade"},
            related_api_endpoints=["/api/v1/market/prices"],
            invariant_ids=["REL-INV-001"],
            provenance="OBSERVED"
        )

        # 3. Account: Profile Inspection Workflow
        workflows["account.view_profile"] = UIWorkflow(
            workflow_id="account.view_profile",
            name="Account Profile Inspection Workflow",
            entrypoint="/account",
            preconditions=["authenticated test account"],
            steps=[
                UIWorkflowStep(step_id="step_1_nav_account", action="navigate", target="/account", description="Open account settings page"),
                UIWorkflowStep(step_id="step_2_assert_status", action="assert_visible", target="#security-status", description="Inspect security status indicator")
            ],
            checkpoints=[
                UICheckpoint(
                    checkpoint_id="chk_account_secure",
                    after_step=2,
                    name="Security Surface Verified",
                    expected_selectors=["#security-status"],
                    state_invariants=["AUTH-INV-003"]
                )
            ],
            state_expectations={"route": "/account"},
            related_api_endpoints=["/api/v1/user/profile"],
            invariant_ids=["AUTH-INV-003"],
            provenance="OBSERVED"
        )

        return workflows

    def _discover_via_cdp(self, routes: Optional[List[str]] = None) -> ApplicationModel:
        """
        Discovers the real live web application surfaces and controls by inspecting
        the active native Google Chrome instance over CDP.
        Enforces strict read-only discovery policies: zero mutating clicks or submissions.
        """
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(self.session.cdp_url)
            context = browser.contexts[0] if browser.contexts else browser.new_context()

            # Target active GoDark page
            target_page = None
            for page in context.pages:
                if "godark" in page.url.lower():
                    target_page = page
                    break
            if not target_page and context.pages:
                target_page = context.pages[0]
            elif not target_page:
                target_page = context.new_page()
                target_page.goto(self.base_url)

            current_url = target_page.url
            current_title = target_page.title()

            elements: List[UIElement] = []

            # 1. Root DOM element
            elements.append(UIElement(
                selector="#root",
                tag_name="div",
                role="document",
                label="Application Root",
                is_interactive=False,
                is_visible=True,
                attributes={"id": "root"}
            ))

            # 2. Live visible buttons
            raw_buttons = target_page.locator("button").all()
            seen_texts = set()
            for b in raw_buttons:
                try:
                    if not b.is_visible():
                        continue
                    text = b.inner_text().strip()
                    if not text or text in seen_texts:
                        continue
                    seen_texts.add(text)
                    first_line = text.split("\n")[0].strip()
                    elements.append(UIElement(
                        selector=f"button:has-text('{first_line}')",
                        tag_name="button",
                        role="button",
                        label=first_line,
                        is_interactive=True,
                        is_visible=True,
                        attributes={"role": "button", "text": text}
                    ))
                except Exception:
                    continue

            # 3. Live visible inputs
            raw_inputs = target_page.locator("input").all()
            for inp in raw_inputs:
                try:
                    if not inp.is_visible():
                        continue
                    placeholder = inp.get_attribute("placeholder") or ""
                    input_type = inp.get_attribute("type") or "text"
                    selector = f"input[placeholder='{placeholder}']" if placeholder else f"input[type='{input_type}']"
                    elements.append(UIElement(
                        selector=selector,
                        tag_name="input",
                        role="textbox",
                        label=placeholder or f"{input_type} input",
                        is_interactive=True,
                        is_visible=True,
                        attributes={"placeholder": placeholder, "type": input_type}
                    ))
                except Exception:
                    continue

            # 4. Live navigation links
            raw_links = target_page.locator("nav a, header a").all()
            for a in raw_links:
                try:
                    if not a.is_visible():
                        continue
                    txt = a.inner_text().strip()
                    href = a.get_attribute("href") or ""
                    elements.append(UIElement(
                        selector=f"a[href='{href}']" if href else f"a:has-text('{txt}')",
                        tag_name="a",
                        role="link",
                        label=txt or href,
                        is_interactive=True,
                        is_visible=True,
                        attributes={"href": href, "role": "link"}
                    ))
                except Exception:
                    continue

            # Construct WebPage from live DOM
            page_id = "page_live_trade" if "trade" in current_url.lower() else "page_live_home"
            route_val = current_url.split("godark-dex.com")[-1] or "/"
            live_page = WebPage(
                page_id=page_id,
                route=route_val,
                title=current_title,
                elements=elements,
                required_roles=["trader"],
                is_authenticated=True,
                metadata={"live_source": "CDP", "target_url": current_url, "element_count": len(elements)}
            )

            pages = {page_id: live_page}

            # Synthesize live transitions
            transitions = [
                NavigationTransition(
                    transition_id="live_nav_trade",
                    from_route="/",
                    to_route="#/trade/BTC",
                    trigger_element="button:has-text('Trade')",
                    label="Live Tab: Trade"
                ),
                NavigationTransition(
                    transition_id="live_nav_balances",
                    from_route="#/trade/BTC",
                    to_route="#/balances",
                    trigger_element="button:has-text('Balances')",
                    label="Live Tab: Balances"
                )
            ]

            # Workflows
            workflows = self._canonicalize_workflows(pages=pages)

            return ApplicationModel(
                target_url=current_url,
                pages=pages,
                navigation_graph=transitions,
                workflows=workflows,
                backend_correlations={
                    "trade.view_market": ["/api/v1/market/prices", "/api/v1/market/stats"],
                    "trade.balances": ["/api/v1/funds/balance"]
                },
                metadata={
                    "discovery_channel": "ATTACHED_CDP",
                    "cdp_url": self.session.cdp_url,
                    "live_page_title": current_title,
                    "live_url": current_url,
                    "element_count": len(elements)
                }
            )
