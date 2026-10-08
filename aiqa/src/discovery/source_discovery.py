"""
Source Discovery Engine for AIQA.
Parses module specifications (Markdown / DOCX), extracts canonical contracts,
APIs, UI surfaces, state transitions, data entities, workflows, first-class invariants,
and existing test cases.
"""

import os
import re
from typing import Dict, List, Set, Optional
from aiqa.src.knowledge.models import (
    ModuleProfile,
    Feature,
    APIContract,
    APIParameter,
    UISurface,
    UIElement,
    StateTransition,
    DataEntity,
    Workflow,
    WorkflowStep,
    Invariant,
    RiskProfile,
    TestReference,
)


class SourceDiscovery:
    """Discovers module definitions and builds structured canonical contracts."""

    def __init__(self, modules_dir: str = "modules"):
        self.modules_dir = modules_dir

    def discover_all(self) -> Dict[str, ModuleProfile]:
        """Discovers all modules and returns a mapping of module_id -> ModuleProfile."""
        profiles = {}
        if not os.path.exists(self.modules_dir):
            return profiles

        for entry in sorted(os.listdir(self.modules_dir)):
            module_path = os.path.join(self.modules_dir, entry)
            spec_path = os.path.join(module_path, "spec.md")
            if os.path.isdir(module_path) and os.path.exists(spec_path):
                profile = self.parse_module_spec(entry, spec_path)
                profiles[profile.module_id] = profile

        # Post-process: establish dependencies and cross-module references
        self._enrich_dependencies(profiles)
        self._enrich_invariants_and_workflows(profiles)
        self._calculate_risk_profiles(profiles)
        return profiles

    def parse_module_spec(self, folder_name: str, spec_path: str) -> ModuleProfile:
        """Parses a single module spec.md into a canonical ModuleProfile."""
        with open(spec_path, "r", encoding="utf-8") as f:
            content = f.read()

        lines = content.splitlines()
        title = ""
        goal = ""
        features = []
        existing_tests = []
        error_codes_found = set()

        for line in lines:
            line_str = line.strip()
            if line_str.startswith("# Module"):
                title = line_str.lstrip("#").strip()
            elif line_str.startswith("Goal:"):
                goal = line_str.replace("Goal:", "").strip()

        step_pattern = re.compile(r"^(M\d+-[A-Z]\d+)\s+(.+?)(?:→\s*Expected:\s*(.+))?$")
        error_code_pattern = re.compile(r"\b([1-9]\d{3})\b")

        current_flow = "General"
        for line in lines:
            line_str = line.strip()
            if line_str.startswith("## Flow"):
                current_flow = line_str.lstrip("#").strip()
                flow_title = current_flow.split("—")[-1].strip() if "—" in current_flow else current_flow
                features.append(Feature(
                    feature_id=f"{folder_name}_{len(features)+1}",
                    name=flow_title,
                    description=f"Workflows and rules under {current_flow}",
                    category="Workflow",
                    business_criticality=7.0,
                    tags=[folder_name, current_flow.lower().replace(" ", "_")]
                ))

            match = step_pattern.match(line_str)
            if match:
                step_id, action, expected = match.groups()
                step_errors = error_code_pattern.findall(line_str)
                for ec in step_errors:
                    error_codes_found.add(ec)

                existing_tests.append(TestReference(
                    test_id=step_id,
                    name=action[:60] if action else step_id,
                    description=action or "",
                    category=current_flow,
                    original_flow=current_flow,
                    expected_behavior=expected or "Clean operation per contract",
                    error_codes=step_errors
                ))

        apis = self._synthesize_apis(folder_name, content, error_codes_found)
        ui_surfaces = self._synthesize_ui_surfaces(folder_name, content)
        state_transitions = self._synthesize_state_transitions(folder_name)
        data_entities = self._synthesize_data_entities(folder_name)

        return ModuleProfile(
            module_id=folder_name,
            name=title or folder_name.replace("_", " ").title(),
            description=goal or f"Specification and testing for {folder_name}",
            features=features,
            apis=apis,
            ui_surfaces=ui_surfaces,
            workflows=[],
            dependencies=[],
            state_transitions=state_transitions,
            data_entities=data_entities,
            invariants=[],
            risk_profile=RiskProfile(),
            existing_tests=existing_tests
        )

    def _enrich_invariants_and_workflows(self, profiles: Dict[str, ModuleProfile]):
        """Populates first-class formal invariants and workflow graphs for each module."""
        for mod_id, profile in profiles.items():
            if "m1_onboarding" in mod_id:
                profile.invariants = [
                    Invariant("AUTH-INV-001", "A user may only access resources they own", "authorization", "CRITICAL", "resource.owner_id == session.user_id", "identity_boundary"),
                    Invariant("AUTH-INV-002", "A revoked session token must immediately return 3008 SESSION_EXPIRED", "session", "CRITICAL", "session.is_active == True", "wire_status"),
                    Invariant("AUTH-INV-003", "Unauthenticated request to protected endpoints must return 401/1401", "session", "CRITICAL", "http.status == 401", "wire_status"),
                ]
                profile.workflows = [
                    Workflow("WF_AUTH_SIGNIN", "Sign in via Dynamic", mod_id, "User email sign-in and session minting", [
                        WorkflowStep("s1", "enter_email", "input_email"),
                        WorkflowStep("s2", "submit_credentials", "btn_submit", "AUTHENTICATED")
                    ], "UNAUTHENTICATED", "AUTHENTICATED"),
                    Workflow("WF_AUTH_LOGOUT", "Session Logout", mod_id, "Logout and session invalidation", [
                        WorkflowStep("s1", "click_logout", "btn_logout", "UNAUTHENTICATED")
                    ], "AUTHENTICATED", "UNAUTHENTICATED")
                ]

            elif "m2_funds" in mod_id:
                profile.invariants = [
                    Invariant("FUNDS-INV-001", "Available trading balance cannot fall below zero", "balance", "CRITICAL", "trading_balance >= 0.0", "state_assertion"),
                    Invariant("FUNDS-INV-002", "A withdrawal must never reduce available balance twice (idempotency)", "withdrawal", "CRITICAL", "deductions == 1", "state_assertion"),
                    Invariant("FUNDS-INV-003", "A withdrawal destination must belong to confirmed whitelist", "withdrawal", "CRITICAL", "dest in user.whitelist", "identity_boundary"),
                    Invariant("FUNDS-INV-004", "USDC decimal precision cannot exceed 6 decimal places", "deposit", "HIGH", "decimals(amount) <= 6", "state_assertion"),
                    Invariant("FUNDS-INV-005", "Funding faucet allocation is strictly one-time per wallet", "faucet", "HIGH", "faucet_claims <= 1", "state_assertion"),
                ]
                profile.workflows = [
                    Workflow("WF_FUNDS_DEPOSIT", "Deposit USDC", mod_id, "Deposit on-chain wallet funds to trading balance", [
                        WorkflowStep("s1", "open_modal", "btn_open_deposit"),
                        WorkflowStep("s2", "enter_amount", "input_amount"),
                        WorkflowStep("s3", "click_confirm", "btn_confirm_deposit", "DEPOSITED")
                    ], "WALLET_HELD", "TRADING_DEPOSITED"),
                    Workflow("WF_FUNDS_WITHDRAW", "Withdraw to Whitelist", mod_id, "Withdraw trading balance to whitelisted destination", [
                        WorkflowStep("s1", "open_modal", "btn_open_withdraw"),
                        WorkflowStep("s2", "select_destination", "input_dest"),
                        WorkflowStep("s3", "enter_amount", "input_amount"),
                        WorkflowStep("s4", "verify_2fa", "input_2fa"),
                        WorkflowStep("s5", "confirm_withdraw", "btn_confirm_withdraw", "SETTLED")
                    ], "TRADING_DEPOSITED", "WITHDRAWAL_SETTLED"),
                    Workflow("WF_FUNDS_FAUCET", "Faucet Claim", mod_id, "Request test USDC from faucet", [
                        WorkflowStep("s1", "submit_address", "faucet_request", "FUNDED")
                    ], "UNFUNDED", "WALLET_HELD")
                ]

            elif "m4_order_entry" in mod_id:
                profile.invariants = [
                    Invariant("ORD-INV-001", "Total margin locked must equal sum of active working orders and open positions", "margin", "CRITICAL", "locked_margin == sum(order.margin)", "state_assertion"),
                    Invariant("ORD-INV-002", "A reduce-only order must never increase position size or reverse direction", "matching", "CRITICAL", "pos.size <= initial.size and pos.side == initial.side", "state_assertion"),
                    Invariant("ORD-INV-003", "Leverage requested must not exceed instrument max leverage (10x -> 2008)", "leverage", "CRITICAL", "leverage <= max_leverage", "wire_status"),
                    Invariant("ORD-INV-004", "Order notional must meet or exceed instrument minimum ($10 -> 2013)", "notional", "HIGH", "quantity * price >= min_notional", "wire_status"),
                    Invariant("ORD-INV-005", "Post-only limit order must never cross top-of-book liquidity (2018)", "maker_taker", "HIGH", "post_only implies maker", "wire_status"),
                ]
                profile.workflows = [
                    Workflow("WF_ORDER_LIMIT", "Place Limit Order", mod_id, "Place resting limit order away from market", [
                        WorkflowStep("s1", "select_market", "dropdown_market"),
                        WorkflowStep("s2", "enter_price", "input_price"),
                        WorkflowStep("s3", "enter_size", "input_size"),
                        WorkflowStep("s4", "click_buy", "btn_buy", "OPEN")
                    ], "DRAFT", "RESTING_OPEN"),
                    Workflow("WF_ORDER_MARKET", "Place Market Order", mod_id, "Place and fill market order immediately", [
                        WorkflowStep("s1", "enter_size", "input_size"),
                        WorkflowStep("s2", "click_buy", "btn_buy", "FILLED")
                    ], "DRAFT", "FILLED")
                ]

            elif "m5_order_management" in mod_id:
                profile.invariants = [
                    Invariant("POS-INV-001", "Liquidation price must be strictly below entry on Long and above entry on Short", "liquidation", "CRITICAL", "long: liq < entry; short: liq > entry", "state_assertion"),
                    Invariant("ORD-INV-006", "Terminal orders (Filled/Cancelled) cannot be cancelled again (2003)", "cancel", "HIGH", "cancel_status == 404 or 2003", "wire_status"),
                    Invariant("IDEM-INV-001", "Identical client_order_id must never produce multiple orders (2004)", "idempotency", "CRITICAL", "unique(client_order_id)", "state_assertion")
                ]
                profile.workflows = [
                    Workflow("WF_CANCEL_SINGLE", "Cancel Working Order", mod_id, "Cancel single resting order", [
                        WorkflowStep("s1", "click_cancel", "btn_cancel", "CANCELLED")
                    ], "RESTING_OPEN", "CANCELLED"),
                    Workflow("WF_CLOSE_POSITION", "Market Close Position", mod_id, "Market close open position and settle PnL", [
                        WorkflowStep("s1", "click_close", "btn_close_pos", "CLOSED")
                    ], "OPEN", "CLOSED")
                ]

            elif "m7_interaction_resilience" in mod_id:
                profile.invariants = [
                    Invariant("REL-INV-001", "Disconnected/offline client state must never display false success notifications", "honesty", "CRITICAL", "offline implies no false success", "wire_status"),
                    Invariant("REL-INV-002", "Orders must be blocked when oracle feed exceeds staleness threshold", "oracle", "CRITICAL", "stale_oracle implies orders blocked", "wire_status")
                ]
                profile.workflows = [
                    Workflow("WF_OFFLINE_RESILIENCE", "Offline Disconnect & Reconnect", mod_id, "Cut network connection, verify rejection, restore and reconnect", [
                        WorkflowStep("s1", "kill_network", "devtools_offline", "DISCONNECTED"),
                        WorkflowStep("s2", "restore_network", "devtools_online", "RECONNECTED")
                    ], "CONNECTED", "CONNECTED")
                ]

            elif "m8_account_settings" in mod_id:
                profile.invariants = [
                    Invariant("SEC-INV-001", "API key secret must never be displayed more than once or survive tab navigation", "secrets", "CRITICAL", "secret_hidden_on_unmount", "identity_boundary"),
                    Invariant("SEC-INV-002", "Whitelisted address entries must persist across fresh sessions and logouts", "persistence", "HIGH", "whitelist_survives_login", "state_assertion")
                ]
                profile.workflows = [
                    Workflow("WF_CREATE_API_KEY", "Create API Key", mod_id, "Generate new scoped API key and passphrase", [
                        WorkflowStep("s1", "enter_label", "input_label"),
                        WorkflowStep("s2", "click_create", "btn_create_key", "KEY_GENERATED")
                    ], "SETTINGS", "SETTINGS")
                ]

    def _synthesize_apis(self, module_id: str, content: str, error_codes: set) -> List[APIContract]:
        """Synthesizes structured API contracts based on the module domain knowledge."""
        apis = []

        if "m1_onboarding" in module_id:
            apis.append(APIContract(
                endpoint="/api/v1/auth/token",
                method="POST",
                description="OAuth 2.0 client_credentials exchange for 15-min JWT session token",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                parameters=[
                    APIParameter("grant_type", "string", True, "body", "OAuth grant type (client_credentials)"),
                    APIParameter("client_id", "string", True, "body", "API Key ID"),
                    APIParameter("client_secret", "string", True, "body", "API Key Secret"),
                    APIParameter("passphrase", "string", True, "body", "API Passphrase"),
                ],
                error_codes=["1401", "3008", "7001"],
                invariants=["AUTH-INV-002", "AUTH-INV-003"],
                auth_required=False
            ))
            apis.append(APIContract(
                endpoint="wss://api.godark-dex.com/ws/v1",
                method="WS",
                description="Authenticated trading and private events WebSocket stream",
                headers={"Authorization": "Bearer <token>"},
                websocket=True,
                invariants=["AUTH-INV-001", "AUTH-INV-002"],
                error_codes=["7001", "3008", "3009", "7103"]
            ))

        elif "m2_funds" in module_id:
            apis.append(APIContract(
                endpoint="/api/v1/faucet/request",
                method="POST",
                description="Request test USDC allocation from faucet (one-time per wallet)",
                parameters=[APIParameter("wallet_address", "string", True, "body", "GoDark Wallet Address")],
                error_codes=["429", "400"],
                invariants=["FUNDS-INV-005"],
                auth_required=False
            ))
            apis.append(APIContract(
                endpoint="/api/v1/account/balances",
                method="GET",
                description="Fetch wallet holdings and available trading balances",
                error_codes=["1401", "3008"],
                invariants=["AUTH-INV-001", "FUNDS-INV-001"],
                auth_required=True
            ))
            apis.append(APIContract(
                endpoint="/api/v1/funds/deposit",
                method="POST",
                description="Deposit USDC from wallet into trading balance",
                parameters=[
                    APIParameter("asset", "string", True, "body", "Asset symbol e.g. USDC"),
                    APIParameter("amount", "number", True, "body", "Amount with up to 6 decimals"),
                    APIParameter("route", "string", False, "body", "CCTP or Solana bridge"),
                ],
                error_codes=["400", "2002", "1500", "1503"],
                invariants=["FUNDS-INV-001", "FUNDS-INV-004"],
                auth_required=True
            ))
            apis.append(APIContract(
                endpoint="/api/v1/funds/withdraw",
                method="POST",
                description="Withdraw USDC to whitelisted external destination address",
                parameters=[
                    APIParameter("asset", "string", True, "body", "Asset symbol"),
                    APIParameter("amount", "number", True, "body", "Withdrawable amount"),
                    APIParameter("destination", "string", True, "body", "Whitelisted destination address"),
                    APIParameter("two_factor_code", "string", True, "body", "2FA challenge verification code"),
                ],
                error_codes=["400", "403", "2002", "1403"],
                invariants=["FUNDS-INV-001", "FUNDS-INV-002", "FUNDS-INV-003"],
                idor_risk=True,
                auth_required=True
            ))
            apis.append(APIContract(
                endpoint="/api/v1/account/transactions",
                method="GET",
                description="Fetch transaction history across deposits, withdrawals, and settlements",
                error_codes=["1401", "3008"],
                invariants=["AUTH-INV-001"],
                auth_required=True
            ))

        elif "m3_market_data" in module_id:
            apis.append(APIContract(
                endpoint="/api/v1/market/prices",
                method="GET",
                description="Live mark price, oracle price, and 24h change %",
                parameters=[APIParameter("symbol", "string", True, "query", "Market symbol e.g. ETH-PERP")],
                auth_required=False,
                invariants=["REL-INV-002"],
                error_codes=["404", "1500", "1502", "1503"]
            ))
            apis.append(APIContract(
                endpoint="/api/v1/market/funding",
                method="GET",
                description="Hourly funding settlement rate and 8-hour TWAP estimate",
                auth_required=False,
                error_codes=["1500", "1503"]
            ))
            apis.append(APIContract(
                endpoint="/api/v1/transparency/stats",
                method="GET",
                description="Platform statistics: total volume, open interest, user counts, funding",
                auth_required=False,
                error_codes=["1500", "1502"]
            ))

        elif "m4_order_entry" in module_id:
            apis.append(APIContract(
                endpoint="/ws/v1:place_order",
                method="WS",
                description="HPKE encrypted order placement (MARKET, LIMIT, PEG)",
                parameters=[
                    APIParameter("client_order_id", "string", True, "body", "Unique client UUID"),
                    APIParameter("symbol", "string", True, "body", "Market pair"),
                    APIParameter("side", "string", True, "body", "BUY or SELL"),
                    APIParameter("order_type", "string", True, "body", "MARKET, LIMIT, PEG"),
                    APIParameter("quantity", "number", True, "body", "Order size"),
                    APIParameter("price", "number", False, "body", "Limit price"),
                    APIParameter("leverage", "number", False, "body", "1x to 10x"),
                    APIParameter("time_in_force", "string", False, "body", "GTC, IOC, FOK, GTD"),
                    APIParameter("post_only", "boolean", False, "body", "Post-only maker flag"),
                    APIParameter("reduce_only", "boolean", False, "body", "Reduce-only flag"),
                    APIParameter("expiry_ts", "integer", False, "body", "GTD Unix timestamp"),
                ],
                error_codes=["2001", "2002", "2004", "2005", "2008", "2013", "2018", "2025", "2026", "7103"],
                invariants=["ORD-INV-001", "ORD-INV-002", "ORD-INV-003", "ORD-INV-004", "ORD-INV-005", "IDEM-INV-001"],
                auth_required=True,
                websocket=True
            ))

        elif "m5_order_management" in module_id:
            apis.append(APIContract(
                endpoint="/ws/v1:cancel_order",
                method="WS",
                description="Cancel resting working order by ID",
                parameters=[APIParameter("order_id", "string", True, "body", "Working order ID")],
                error_codes=["2003", "2016", "3008", "9999"],
                invariants=["ORD-INV-006", "AUTH-INV-001"],
                auth_required=True,
                websocket=True
            ))
            apis.append(APIContract(
                endpoint="/ws/v1:cancel_all",
                method="WS",
                description="Batch cancel all open working orders",
                parameters=[APIParameter("symbol", "string", False, "body", "Optional filter by market")],
                error_codes=["3008", "9999"],
                auth_required=True,
                websocket=True
            ))
            apis.append(APIContract(
                endpoint="/ws/v1:modify_order",
                method="WS",
                description="Modify price or quantity of open resting limit order",
                parameters=[
                    APIParameter("order_id", "string", True, "body", "Order ID"),
                    APIParameter("new_price", "number", False, "body", "Updated price"),
                    APIParameter("new_quantity", "number", False, "body", "Updated size")
                ],
                error_codes=["2001", "2003", "2008", "2013"],
                invariants=["ORD-INV-001", "AUTH-INV-001"],
                auth_required=True,
                websocket=True
            ))
            apis.append(APIContract(
                endpoint="/api/v1/positions",
                method="GET",
                description="Fetch current open positions, margin health, UPL, and liquidation prices",
                auth_required=True,
                idor_risk=True,
                invariants=["AUTH-INV-001", "POS-INV-001"],
                error_codes=["1401", "3008"]
            ))

        elif "m8_account_settings" in module_id:
            apis.append(APIContract(
                endpoint="/api/v1/account/api-keys",
                method="POST",
                description="Create new scoped API key, secret, and one-time passphrase",
                parameters=[
                    APIParameter("label", "string", True, "body", "Key description"),
                    APIParameter("scopes", "array", False, "body", "Permission scopes")
                ],
                auth_required=True,
                invariants=["SEC-INV-001"],
                error_codes=["400", "401", "403"]
            ))
            apis.append(APIContract(
                endpoint="/api/v1/account/api-keys/{id}",
                method="DELETE",
                description="Revoke existing API key",
                parameters=[APIParameter("id", "string", True, "path", "API Key ID")],
                auth_required=True,
                error_codes=["1401", "1403", "404"]
            ))
            apis.append(APIContract(
                endpoint="/api/v1/account/whitelist",
                method="POST",
                description="Add address to withdrawal destination whitelist",
                parameters=[
                    APIParameter("address", "string", True, "body", "Destination wallet address"),
                    APIParameter("network", "string", True, "body", "Network identifier")
                ],
                auth_required=True,
                invariants=["SEC-INV-002"],
                error_codes=["400", "1401"]
            ))
            apis.append(APIContract(
                endpoint="/api/v1/account/sessions",
                method="GET",
                description="List all active user sessions across browsers and devices",
                auth_required=True,
                invariants=["AUTH-INV-001", "AUTH-INV-002"],
                error_codes=["1401", "3008"]
            ))
            apis.append(APIContract(
                endpoint="/api/v1/account/sessions/{id}",
                method="DELETE",
                description="Revoke remote user session",
                parameters=[APIParameter("id", "string", True, "path", "Session ID")],
                auth_required=True,
                invariants=["AUTH-INV-002"],
                error_codes=["1401", "3008"]
            ))

        return apis

    def _synthesize_ui_surfaces(self, module_id: str, content: str) -> List[UISurface]:
        """Synthesizes UI surfaces, controls, and layout modes."""
        surfaces = []
        if "m1_onboarding" in module_id:
            surfaces.append(UISurface(
                surface_id="auth_modal",
                name="Dynamic Authentication Modal",
                route="/",
                description="Sign-in modal with email and embedded wallet creation",
                elements=[
                    UIElement("input_email", "input[type='email']", "input", "Email", "Sign in email input", ["type", "paste"]),
                    UIElement("btn_submit", "button[type='submit']", "button", "Continue", "Submit credentials", ["click"]),
                    UIElement("btn_logout", "button#logout", "button", "Log Out", "Clear session", ["click"]),
                ],
                flows=["Flow A", "Flow B"]
            ))
        elif "m2_funds" in module_id:
            surfaces.append(UISurface(
                surface_id="funds_deposit_modal",
                name="Deposit Modal",
                route="/assets/deposit",
                description="Deposit USDC modal with amount, quick-fill, and fee estimates",
                elements=[
                    UIElement("input_amount", "input#deposit-amount", "input", "Deposit Amount", "USDC amount input", ["type", "paste"]),
                    UIElement("btn_quick_fill_25", "button[data-ratio='0.25']", "button", "25%", "Fill 25% of balance", ["click"]),
                    UIElement("btn_quick_fill_50", "button[data-ratio='0.50']", "button", "50%", "Fill 50% of balance", ["click"]),
                    UIElement("btn_quick_fill_max", "button[data-ratio='1.0']", "button", "Max", "Fill 100% of balance", ["click"]),
                    UIElement("btn_confirm_deposit", "button#confirm-deposit", "button", "Confirm Deposit", "Execute deposit", ["click"]),
                    UIElement("btn_close", "button[aria-label='Close']", "button", "Close", "Close modal", ["click"]),
                ],
                flows=["Flow A", "Flow D"]
            ))
            surfaces.append(UISurface(
                surface_id="funds_withdrawal_modal",
                name="Withdrawal Modal",
                route="/assets/withdraw",
                description="Withdrawal modal with destination whitelist and 2FA challenge",
                elements=[
                    UIElement("input_destination", "input#dest-addr", "input", "Destination Address", "Whitelisted address", ["type", "paste"]),
                    UIElement("input_amount", "input#withdraw-amount", "input", "Amount", "Withdrawal amount", ["type", "paste"]),
                    UIElement("input_2fa", "input#two-factor-code", "input", "2FA Code", "Two-factor verification", ["type"]),
                    UIElement("btn_confirm_withdraw", "button#confirm-withdraw", "button", "Confirm Withdrawal", "Submit withdrawal", ["click"]),
                ],
                flows=["Flow E"]
            ))
        elif "m4_order_entry" in module_id or "m6_ui_layout" in module_id:
            surfaces.append(UISurface(
                surface_id="trade_panel",
                name="Trade Entry Panel",
                route="/trade",
                description="Order placement panel supporting Basic, Balanced, and Pro modes",
                layout_modes=["Basic", "Balanced", "Pro"],
                elements=[
                    UIElement("slider_leverage", "input#leverage-slider", "input", "Leverage Slider", "Adjust 1x to 10x leverage", ["slide", "type"]),
                    UIElement("tab_market", "button#tab-market", "button", "Market", "Switch to Market order", ["click"]),
                    UIElement("tab_limit", "button#tab-limit", "button", "Limit", "Switch to Limit order", ["click"]),
                    UIElement("tab_peg", "button#tab-peg", "button", "Peg", "Switch to Peg order", ["click"]),
                    UIElement("input_price", "input#order-price", "input", "Price", "Limit order price", ["type", "paste"]),
                    UIElement("input_size", "input#order-size", "input", "Size", "Order size", ["type", "paste"]),
                    UIElement("btn_buy", "button#btn-buy", "button", "Buy / Long", "Submit buy order", ["click", "double_click"]),
                    UIElement("btn_sell", "button#btn-sell", "button", "Sell / Short", "Submit sell order", ["click", "double_click"]),
                    UIElement("chk_post_only", "input#post-only", "input", "Post Only", "Maker-only flag", ["toggle"]),
                    UIElement("chk_reduce_only", "input#reduce-only", "input", "Reduce Only", "Reduce exposure flag", ["toggle"]),
                ],
                flows=["Flow A", "Flow B", "Flow C", "Flow D"]
            ))
        elif "m5_order_management" in module_id:
            surfaces.append(UISurface(
                surface_id="orders_and_positions_tabs",
                name="Orders and Positions Table",
                route="/trade",
                description="Tables for Working Orders, Open Positions, and Order History",
                elements=[
                    UIElement("tab_working_orders", "button#tab-working", "button", "Working Orders", "View resting orders", ["click"]),
                    UIElement("tab_open_positions", "button#tab-positions", "button", "Open Positions", "View active positions", ["click"]),
                    UIElement("tab_order_history", "button#tab-history", "button", "Order History", "View past executions", ["click"]),
                    UIElement("btn_cancel_order", "button.btn-cancel", "button", "Cancel", "Cancel single order", ["click"]),
                    UIElement("btn_cancel_all", "button#btn-cancel-all", "button", "Cancel All", "Batch cancel all open orders", ["click"]),
                    UIElement("btn_close_position", "button.btn-close-pos", "button", "Close", "Market close position", ["click"]),
                    UIElement("btn_close_all_positions", "button#btn-close-all-pos", "button", "Close All Positions", "Close all open positions", ["click"]),
                ],
                flows=["Flow A", "Flow B", "Flow E", "Flow F"]
            ))
        elif "m8_account_settings" in module_id:
            surfaces.append(UISurface(
                surface_id="settings_modal",
                name="Settings & Account Management",
                route="/settings",
                description="API keys, Whitelist, Sessions, Danger Zone, and Audit Log",
                elements=[
                    UIElement("tab_api_keys", "button#tab-api-keys", "button", "API Keys", "Manage API keys", ["click"]),
                    UIElement("btn_create_key", "button#btn-create-key", "button", "Create API Key", "Generate key", ["click"]),
                    UIElement("tab_sessions", "button#tab-sessions", "button", "Sessions", "Manage active sessions", ["click"]),
                    UIElement("tab_whitelist", "button#tab-whitelist", "button", "Address Whitelist", "Manage destinations", ["click"]),
                    UIElement("tab_danger_zone", "button#tab-danger", "button", "Danger Zone", "Account closure", ["click"]),
                ],
                flows=["Flow A", "Flow B", "Flow C"]
            ))

        return surfaces

    def _synthesize_state_transitions(self, module_id: str) -> List[StateTransition]:
        """Synthesizes key state transitions."""
        transitions = []
        if "m1_onboarding" in module_id:
            transitions.extend([
                StateTransition("TR_AUTH_1", "Session", "UNAUTHENTICATED", "AUTHENTICATED", "sign_in_success", ["valid_credentials"], ["3008", "7001"]),
                StateTransition("TR_AUTH_2", "Session", "AUTHENTICATED", "EXPIRED", "token_timeout", ["15_min_elapsed"], ["3008 SESSION_EXPIRED"]),
                StateTransition("TR_AUTH_3", "Session", "AUTHENTICATED", "UNAUTHENTICATED", "logout_clicked", ["active_session"], []),
            ])
        elif "m2_funds" in module_id:
            transitions.extend([
                StateTransition("TR_FUNDS_1", "Funds", "WALLET_HELD", "TRADING_DEPOSITED", "confirm_deposit", ["amount <= wallet_balance", "numeric_valid"], ["2002"]),
                StateTransition("TR_FUNDS_2", "Funds", "TRADING_DEPOSITED", "WITHDRAWAL_PENDING", "confirm_withdraw", ["2fa_verified", "whitelisted_dest"], ["403", "1403"]),
                StateTransition("TR_FUNDS_3", "Funds", "WITHDRAWAL_PENDING", "WITHDRAWAL_SETTLED", "blockchain_confirmed", [], ["1500"]),
            ])
        elif "m4_order_entry" in module_id or "m5_order_management" in module_id:
            transitions.extend([
                StateTransition("TR_ORD_1", "Order", "DRAFT", "PENDING_ADMISSION", "submit_order", ["valid_schema", "authenticated"], ["7103", "7001"]),
                StateTransition("TR_ORD_2", "Order", "PENDING_ADMISSION", "RESTING_OPEN", "admitted_limit", ["sufficient_collateral", "within_leverage_cap", "not_crossing_post_only"], ["2002", "2008", "2018", "2013"]),
                StateTransition("TR_ORD_3", "Order", "RESTING_OPEN", "FILLED", "match_executed", ["price_crossed"], []),
                StateTransition("TR_ORD_4", "Order", "RESTING_OPEN", "CANCELLED", "cancel_submitted", ["order_is_active"], ["2003 ORDER_NOT_FOUND", "2016 CANCEL_TOO_SOON"]),
                StateTransition("TR_ORD_5", "Order", "PENDING_ADMISSION", "FILLED", "market_order_fill", ["depth_available"], ["2005 INSUFFICIENT_LIQUIDITY"]),
            ])
        return transitions

    def _synthesize_data_entities(self, module_id: str) -> List[DataEntity]:
        """Synthesizes data entities and constraints."""
        entities = []
        if "m1_onboarding" in module_id:
            entities.append(DataEntity("SessionToken", {"access_token": "string", "expires_in": "integer", "token_type": "string"}, ["JWT format", "15 min expiry"], [], "SECRET"))
            entities.append(DataEntity("WalletIdentity", {"address": "string", "provider": "string"}, ["0x hex address"], ["SessionToken"], "CONFIDENTIAL"))
        elif "m2_funds" in module_id:
            entities.append(DataEntity("Balance", {"wallet_balance": "decimal", "trading_balance": "decimal", "reserved_collateral": "decimal"}, ["USDC 6 decimals", "balance >= 0"], ["WalletIdentity"], "CONFIDENTIAL"))
            entities.append(DataEntity("WhitelistEntry", {"address": "string", "network": "string", "created_at": "timestamp"}, ["valid address format"], ["WalletIdentity"], "CONFIDENTIAL"))
        elif "m4_order_entry" in module_id or "m5_order_management" in module_id:
            entities.append(DataEntity("Order", {"order_id": "string", "client_order_id": "string", "symbol": "string", "side": "BUY|SELL", "price": "decimal", "quantity": "decimal", "leverage": "integer", "status": "string"}, ["quantity > 0", "notional >= min_notional", "leverage <= 10"], ["Balance"], "CONFIDENTIAL"))
            entities.append(DataEntity("Position", {"symbol": "string", "side": "LONG|SHORT", "size": "decimal", "entry_price": "decimal", "mark_price": "decimal", "upl": "decimal", "liq_price": "decimal"}, ["margin_health > 0"], ["Order", "Balance"], "CONFIDENTIAL"))
        elif "m8_account_settings" in module_id:
            entities.append(DataEntity("APIKey", {"api_key_id": "string", "api_secret": "string", "passphrase": "string", "scopes": "list[string]"}, ["passphrase shown once only"], ["WalletIdentity"], "SECRET"))
        return entities

    def _enrich_dependencies(self, profiles: Dict[str, ModuleProfile]):
        """Sets realistic cross-module dependencies."""
        deps_map = {
            "m1_onboarding": [],
            "m2_funds": ["m1_onboarding"],
            "m3_market_data": ["m1_onboarding"],
            "m4_order_entry": ["m1_onboarding", "m2_funds", "m3_market_data"],
            "m5_order_management": ["m4_order_entry", "m2_funds", "m3_market_data"],
            "m6_ui_layout": ["m1_onboarding", "m4_order_entry", "m5_order_management"],
            "m7_interaction_resilience": ["m1_onboarding", "m4_order_entry", "m5_order_management"],
            "m8_account_settings": ["m1_onboarding", "m2_funds"],
            "m9_sdk_testing": ["m1_onboarding", "m4_order_entry", "m5_order_management", "m8_account_settings"],
        }
        for mod_id, deps in deps_map.items():
            if mod_id in profiles:
                profiles[mod_id].dependencies = deps

    def _calculate_risk_profiles(self, profiles: Dict[str, ModuleProfile]):
        """Calculates dynamic risk profile input factors for each module."""
        criticality_weights = {
            "m2_funds": 9.5,
            "m4_order_entry": 9.2,
            "m5_order_management": 9.0,
            "m1_onboarding": 8.7,
            "m7_interaction_resilience": 8.5,
            "m9_sdk_testing": 8.0,
            "m8_account_settings": 7.5,
            "m3_market_data": 7.0,
            "m6_ui_layout": 5.5,
        }

        for mod_id, profile in profiles.items():
            crit = criticality_weights.get(mod_id, 6.0)
            dep_count = len(profile.dependencies) + 1
            attack_surf = len(profile.apis) * 1.5 + len(profile.ui_surfaces) * 1.0
            complexity = len(profile.state_transitions) * 1.2 + len(profile.features) * 0.8
            test_gap = max(1.0, 10.0 - min(9.0, len(profile.existing_tests) / 3.0))

            profile.risk_profile = RiskProfile(
                business_criticality=crit,
                change_frequency=6.5,
                dependency_count=dep_count,
                historical_failure_rate=0.15,
                attack_surface=round(min(10.0, attack_surf), 1),
                complexity=round(min(10.0, complexity), 1),
                test_gap=round(test_gap, 1),
                calculated_risk_score=50.0  # Will be calculated by RiskEngine
            )
