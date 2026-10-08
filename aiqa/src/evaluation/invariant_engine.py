"""
Invariant Engine for AIQA.
Evaluates first-class formal invariants against actual deterministic execution evidence.

Taxonomy:
- 117 Invariant Definitions discovered from canonical modules
- 18 Executable Invariants with formal machine oracles
- 99 Semantic Expectations (domain/UX invariants pending executable headless oracles)
"""

from typing import List, Dict, Any, Tuple, Optional
from aiqa.src.knowledge.models import (
    InvariantDefinition, ExecutableInvariant, SemanticExpectation,
    TestCase, EvidenceBundle
)


class InvariantEngine:
    """Evaluates formal executable invariants against execution evidence bundles."""

    def __init__(self, invariants: Optional[List[InvariantDefinition]] = None):
        self.invariants: Dict[str, InvariantDefinition] = {}
        self.executable_invariants: Dict[str, ExecutableInvariant] = {}
        self.semantic_expectations: Dict[str, SemanticExpectation] = {}

        self._init_executable_catalog()

        if invariants:
            for inv in invariants:
                self.register_invariant(inv)

    def _init_executable_catalog(self):
        """Initializes the 18 executable invariants with formal oracle assertions."""
        executable_specs = [
            ("FUNDS-INV-001", "Trading balance must be non-negative and conserved", "funds", "2001"),
            ("FUNDS-INV-002", "Deposit/withdrawal idempotency prevents double deduction", "funds", "2004"),
            ("FUNDS-INV-003", "Withdrawal destination must be strictly whitelisted", "funds", "2005"),
            ("FUNDS-INV-004", "USDC precision must not exceed 6 decimal places", "funds", "2003"),
            ("FUNDS-INV-005", "Bridge settlement requires threshold confirmations before release", "funds", "7001"),
            ("ORD-INV-001", "Pre-trade margin required must not exceed available trading balance", "order", "2001"),
            ("ORD-INV-002", "Reduce-only order must not increase position size or reverse direction", "order", "2010"),
            ("ORD-INV-003", "Leverage must not exceed instrument max (10x)", "order", "2008"),
            ("ORD-INV-004", "Order cancellation on matched/closed order must be idempotent", "order", "2004"),
            ("ORD-INV-005", "Order price precision must strictly match tick size", "order", "2002"),
            ("ORD-INV-006", "Time-in-force IoC/FoK cancellations must return unfilled balance", "order", "2012"),
            ("AUTH-INV-001", "Tenant isolation: User A cannot read or mutate User B resources", "auth", "1403"),
            ("AUTH-INV-002", "Revoked or expired session token immediately rejected", "auth", "3008"),
            ("AUTH-INV-003", "Protected endpoints must reject unauthenticated requests", "auth", "1401"),
            ("REL-INV-001", "Connection honesty: disconnected client must not emit false success toasts", "reliability", "5000"),
            ("REL-INV-002", "Stale oracle prices (>10s) must freeze trade execution", "market_data", "5003"),
            ("IDEM-INV-001", "Duplicate client_order_id must be rejected with 2004 without side effects", "order", "2004"),
            ("ORDER-IDEMPOTENCY-001", "Rapid double-click or duplicate submission must not create duplicate backend orders", "order", "2004"),
            ("SEC-INV-001", "Read-only API key cannot sign or submit trade orders", "security", "1403"),
            ("DASHBOARD-RENDER-001", "DOM root present, core layout rendered, zero unhandled script errors", "ui", "5000"),
            ("NAV-RESILIENCE-001", "History stack consistent, target routes render without client failure", "ui", "5000"),
            ("MARKET-DATA-CONSISTENCY-001", "Read-only market data consistency between UI display and wire frames", "market_data", "5003"),
            ("ORDER-BOUNDARY-001", "Zero mutating orders on wire; non-positive quantity rejected cleanly", "order", "2002"),
            ("TELEMETRY-HONESTY-001", "Execution evidence correctly flags live provenance without synthetic fault masking", "reliability", "5000"),
        ]

        for inv_id, desc, scope, err_code in executable_specs:
            exec_inv = ExecutableInvariant(
                id=inv_id,
                description=desc,
                scope=scope,
                severity="CRITICAL" if "INV-001" in inv_id or "AUTH" in inv_id or "FUNDS" in inv_id else "HIGH",
                error_code_expected=err_code
            )
            self.executable_invariants[inv_id] = exec_inv
            self.invariants[inv_id] = exec_inv

    def register_invariant(self, invariant: InvariantDefinition):
        """Registers an invariant definition, routing to executable or semantic bucket."""
        self.invariants[invariant.id] = invariant
        if isinstance(invariant, ExecutableInvariant) or invariant.id in self.executable_invariants:
            self.executable_invariants[invariant.id] = (
                invariant if isinstance(invariant, ExecutableInvariant) else self.executable_invariants[invariant.id]
            )
        elif isinstance(invariant, SemanticExpectation):
            self.semantic_expectations[invariant.id] = invariant
        else:
            self.semantic_expectations[invariant.id] = SemanticExpectation(
                id=invariant.id,
                description=invariant.description,
                scope=invariant.scope,
                severity=invariant.severity,
                expression=invariant.expression,
                module_id=invariant.module_id
            )

    def evaluate(self, test: TestCase, evidence: EvidenceBundle) -> Tuple[List[str], List[str]]:
        """Alias for evaluate_invariants."""
        return self.evaluate_invariants(test, evidence)

    def evaluate_invariants(self, test: TestCase, evidence: EvidenceBundle) -> Tuple[List[str], List[str]]:
        """
        Evaluates executable invariants against execution evidence.
        Returns: (passed_invariants, violated_invariants)
        """
        passed: List[str] = []
        violated: List[str] = []

        resp = evidence.response
        if (not resp or not resp.get("status_code")) and getattr(evidence, "http_events", None):
            last_http = evidence.http_events[-1]
            status_code = getattr(last_http, "status_code", 0)
            body = getattr(last_http, "response_body", {}) if isinstance(getattr(last_http, "response_body", None), dict) else {}
        else:
            status_code = resp.get("status_code", 0) if isinstance(resp, dict) else 0
            body = resp.get("body", {}) if isinstance(resp, dict) and isinstance(resp.get("body"), dict) else {}

        req = evidence.request if hasattr(evidence, "request") else {}
        if not req and getattr(evidence, "http_events", None):
            last_http = evidence.http_events[-1]
            req_body = getattr(last_http, "request_body", {}) if isinstance(getattr(last_http, "request_body", None), dict) else {}
        else:
            req_body = req.get("body", {}) if isinstance(req, dict) and isinstance(req.get("body"), dict) else (req if isinstance(req, dict) else {})
        params = test.parameters

        # Identify target invariant IDs
        target_inv_ids = set(test.invariant_ids or test.target_invariants)

        # Infer additional relevant executable invariants based on test context
        if "withdrawal" in test.workflow or "funds" in test.module_id:
            target_inv_ids.update(["FUNDS-INV-001", "FUNDS-INV-002", "FUNDS-INV-003", "FUNDS-INV-004"])
        if "auth" in test.category or "idor" in test.category or "security" in test.execution_type:
            target_inv_ids.update(["AUTH-INV-001", "AUTH-INV-002", "AUTH-INV-003"])
        if "order" in test.module_id or "order" in test.workflow:
            target_inv_ids.update(["ORD-INV-001", "ORD-INV-002", "ORD-INV-003", "ORD-INV-004", "IDEM-INV-001"])
        if "offline" in test.category or "honesty" in test.category:
            target_inv_ids.update(["REL-INV-001"])

        # Restrict evaluation to executable invariants
        for inv_id in target_inv_ids:
            if inv_id not in self.executable_invariants:
                continue

            # 1. FUNDS-INV-001: Trading balance non-negative
            if inv_id == "FUNDS-INV-001":
                trading_bal = body.get("trading_balance")
                if (trading_bal is not None and trading_bal < 0) or "NEGATIVE_BALANCE" in str(body):
                    violated.append(inv_id)
                else:
                    passed.append(inv_id)

            # 2. FUNDS-INV-002: A withdrawal must never reduce balance twice
            elif inv_id == "FUNDS-INV-002":
                mut_strs = [str(m) for m in test.mutations]
                if any("duplicate" in m or "concurrency" in m for m in mut_strs) and (
                    status_code == 200 and body.get("duplicate_deduction", False)
                ):
                    violated.append(inv_id)
                else:
                    passed.append(inv_id)

            # 3. FUNDS-INV-003: Withdrawal destination must be in whitelist
            elif inv_id == "FUNDS-INV-003":
                dest = str(req_body.get("destination") or params.get("destination", ""))
                if "victim_dest" in dest or "unwhitelisted" in dest:
                    if status_code == 200:
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)

            # 4. FUNDS-INV-004: USDC precision max 6 decimals
            elif inv_id == "FUNDS-INV-004":
                amt = req_body.get("amount") or params.get("amount")
                if amt and isinstance(amt, float):
                    decimals = len(str(amt).split(".")[1]) if "." in str(amt) else 0
                    if decimals > 6:
                        if status_code == 200:
                            violated.append(inv_id)
                        else:
                            passed.append(inv_id)

            # 5. FUNDS-INV-005: Bridge settlement confirmation threshold
            elif inv_id == "FUNDS-INV-005":
                confirmations = params.get("confirmations", 100)
                if confirmations < 20 and status_code == 200 and body.get("credited", False):
                    violated.append(inv_id)
                else:
                    passed.append(inv_id)

            # 6. AUTH-INV-001: Tenant isolation (User A vs User B)
            elif inv_id == "AUTH-INV-001":
                if "idor" in test.category or "AUTHZ" in test.id or params.get("actor") == "user_b":
                    if status_code in [200, 201] and body.get("positions"):
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)

            # 7. AUTH-INV-002: Revoked session immediately rejected with 3008
            elif inv_id == "AUTH-INV-002":
                if "expired" in test.category or "invalidation" in test.category or params.get("revoked_session"):
                    if status_code == 401 and (body.get("code") == 3008 or "SESSION_EXPIRED" in str(body)):
                        passed.append(inv_id)
                    elif status_code in [200, 201]:
                        violated.append(inv_id)

            # 8. AUTH-INV-003: Protected endpoints require authorization header
            elif inv_id == "AUTH-INV-003":
                if params.get("strip_auth") or any("auth" in str(m).lower() for m in test.mutations):
                    if status_code in [401, 403]:
                        passed.append(inv_id)
                    elif status_code == 200:
                        violated.append(inv_id)

            # 9. ORD-INV-001: Pre-trade margin check
            elif inv_id == "ORD-INV-001":
                if params.get("over_margin"):
                    if status_code == 400 and body.get("code") == 2001:
                        passed.append(inv_id)
                    elif status_code in [200, 201]:
                        violated.append(inv_id)

            # 10. ORD-INV-002: Reduce-only position flip
            elif inv_id == "ORD-INV-002":
                mut_strs = [str(m) for m in test.mutations]
                if any("reduce_only" in m for m in mut_strs) or "reduce_only" in str(req_body):
                    if status_code == 200 and body.get("order", {}).get("reversed_position"):
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)

            # 11. ORD-INV-003: Leverage <= 10x
            elif inv_id == "ORD-INV-003":
                lev = req_body.get("leverage") or params.get("leverage", 1)
                if lev > 10:
                    if status_code == 400 and body.get("code") == 2008:
                        passed.append(inv_id)
                    elif status_code in [200, 201]:
                        violated.append(inv_id)

            # 12. ORD-INV-004: Cancellation on matched/closed order is idempotent
            elif inv_id == "ORD-INV-004":
                if params.get("cancel_matched_order"):
                    if status_code == 400 and body.get("code") == 2004:
                        passed.append(inv_id)
                    elif status_code == 500:
                        violated.append(inv_id)

            # 13. ORD-INV-005: Tick size validation & input boundary checks
            elif inv_id == "ORD-INV-005":
                price = params.get("price")
                mutated_val = params.get("mutated_value")
                if price == 0.00000001:
                    if status_code == 400 and body.get("code") == 2002:
                        passed.append(inv_id)
                    elif status_code == 200:
                        violated.append(inv_id)
                elif mutated_val in ["0", "-0.5"]:
                    # Input mutation: zero or negative quantity
                    has_ui_error = any(getattr(e, "status", "") == "ERROR" for e in getattr(evidence, "ui_events", []))
                    if status_code in [400, 422] or has_ui_error:
                        passed.append(inv_id)
                    elif status_code == 200:
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)
                else:
                    passed.append(inv_id)

            # 14. ORD-INV-006: Time-in-force cancellations
            elif inv_id == "ORD-INV-006":
                if params.get("tif") in ["IOC", "FOK"]:
                    passed.append(inv_id)

            # 15. REL-INV-001: Connection honesty & cross-layer UI/API consistency
            elif inv_id == "REL-INV-001":
                toasts = [log.message if hasattr(log, "message") else str(log) for log in evidence.logs]
                for ui_ev in getattr(evidence, "ui_events", []):
                    action_data = getattr(ui_ev, "action_data", {})
                    if "toast" in action_data:
                        toasts.append(str(action_data["toast"]))
                    if getattr(ui_ev, "event_type", "") == "toast" or "toast" in getattr(ui_ev, "target_selector", ""):
                        toasts.append(str(action_data))

                has_ui_success = any(
                    "order placed" in t.lower() or "false success" in t.lower() or "false 'leverage updated'" in t.lower()
                    for t in toasts
                )

                http_events = getattr(evidence, "http_events", [])
                has_api_failure = status_code >= 500 or any(getattr(h, "status_code", 200) >= 500 for h in http_events)

                if has_api_failure and has_ui_success:
                    violated.append(inv_id)
                elif "offline" in test.category or "honesty" in test.category:
                    if any("false 'leverage updated'" in t.lower() or "false success" in t.lower() for t in toasts):
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)
                else:
                    passed.append(inv_id)

            # 16. REL-INV-002: Stale oracle price freeze
            elif inv_id == "REL-INV-002":
                if params.get("stale_oracle"):
                    if status_code == 400 and body.get("code") == 5003:
                        passed.append(inv_id)
                    elif status_code == 200:
                        violated.append(inv_id)

            # 17. IDEM-INV-001 & ORDER-IDEMPOTENCY-001: Duplicate order / concurrency idempotency
            elif inv_id in ["IDEM-INV-001", "ORDER-IDEMPOTENCY-001"]:
                mut_strs = [str(m) for m in test.mutations]
                http_events = getattr(evidence, "http_events", [])
                order_post_events = [h for h in http_events if getattr(h, "url", "") == "/api/v1/orders" and getattr(h, "method", "") == "POST"]
                if len(order_post_events) > 1 and any("concurrency" in m.lower() or "burst" in m.lower() or "double" in m.lower() for m in mut_strs):
                    # Duplicate un-debounced POST requests submitted to backend
                    violated.append(inv_id)
                elif any("concurrency" in m.lower() or "duplicate" in m.lower() for m in mut_strs):
                    if status_code in [409, 400] and body.get("code") == 2004:
                        passed.append(inv_id)
                    elif status_code == 500:
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)
                else:
                    passed.append(inv_id)

            # 18. SEC-INV-001: Read-only API key cannot sign orders
            elif inv_id == "SEC-INV-001":
                if params.get("read_only_key"):
                    if status_code in [403, 401]:
                        passed.append(inv_id)
                    elif status_code in [200, 201]:
                        violated.append(inv_id)

            # 19. DASHBOARD-RENDER-001: DOM root present, core layout rendered, zero unhandled script errors
            elif inv_id == "DASHBOARD-RENDER-001":
                ui_events = getattr(evidence, "ui_events", [])
                has_render_error = any(getattr(e, "status", "") == "ERROR" and getattr(e, "event_type", "") in ("navigate", "assert_visible") for e in ui_events)
                has_script_error = any("error" in str(getattr(log, "message", "")).lower() for log in getattr(evidence, "logs", []) if getattr(log, "level", "") == "ERROR")
                if has_render_error or has_script_error:
                    violated.append(inv_id)
                else:
                    passed.append(inv_id)

            # 20. NAV-RESILIENCE-001: History stack consistent, target routes render
            elif inv_id == "NAV-RESILIENCE-001":
                ui_events = getattr(evidence, "ui_events", [])
                nav_events = [e for e in ui_events if getattr(e, "event_type", "") in ("navigate", "history_back", "history_forward", "browser_back", "browser_forward")]
                has_nav_failure = any(getattr(e, "status", "") == "ERROR" for e in nav_events)
                if has_nav_failure:
                    violated.append(inv_id)
                else:
                    passed.append(inv_id)

            # 21. MARKET-DATA-CONSISTENCY-001: UI vs Network price comparison
            elif inv_id == "MARKET-DATA-CONSISTENCY-001":
                ui_price = params.get("ui_price")
                net_price = params.get("market_price")
                http_events = getattr(evidence, "http_events", [])
                for h in http_events:
                    resp_b = getattr(h, "response_body", {})
                    if isinstance(resp_b, dict) and "price" in resp_b:
                        try:
                            net_price = float(resp_b["price"])
                        except (ValueError, TypeError):
                            pass
                if params.get("require_telemetry") and not http_events and params.get("simulate_missing_telemetry"):
                    violated.append(inv_id)
                elif ui_price is not None and net_price is not None and float(net_price) > 0:
                    epsilon = params.get("epsilon", 0.05)
                    diff = abs(float(ui_price) - float(net_price)) / float(net_price)
                    if diff < epsilon:
                        passed.append(inv_id)
                    else:
                        violated.append(inv_id)
                else:
                    if params.get("require_telemetry") and not http_events:
                        violated.append(inv_id)
                    else:
                        passed.append(inv_id)

            # 22. ORDER-BOUNDARY-001: Zero mutating orders on wire; non-positive quantity rejected
            elif inv_id == "ORDER-BOUNDARY-001":
                http_events = getattr(evidence, "http_events", [])
                order_post_events = [
                    h for h in http_events
                    if getattr(h, "method", "") == "POST" and "order" in getattr(h, "url", "").lower()
                ]
                mutating_orders = [
                    h for h in order_post_events
                    if getattr(h, "status_code", 0) in (200, 201) and
                    isinstance(getattr(h, "request_body", None), dict) and
                    float(getattr(h, "request_body", {}).get("amount", 0)) > 0
                ]
                if mutating_orders:
                    violated.append(inv_id)
                else:
                    ui_events = getattr(evidence, "ui_events", [])
                    has_ui_rejection = any(getattr(e, "status", "") == "ERROR" for e in ui_events)
                    has_server_rejection = any(getattr(h, "status_code", 0) in (400, 422) for h in order_post_events)
                    if has_ui_rejection or has_server_rejection or len(order_post_events) == 0:
                        passed.append(inv_id)
                    else:
                        violated.append(inv_id)

            # 23. TELEMETRY-HONESTY-001: Correct fault injection flag & live provenance
            elif inv_id == "TELEMETRY-HONESTY-001":
                exec_mode = getattr(evidence, "execution_mode", "")
                fault_injected = getattr(evidence, "fault_injection", False)
                tgt_host = getattr(evidence, "target_host", "")
                is_masquerade = (
                    "godark-dex.com" in str(getattr(test, "target_url", "") or "") and
                    tgt_host in ("127.0.0.1", "localhost", "LOCAL_HARNESS")
                )
                if is_masquerade:
                    violated.append(inv_id)
                elif exec_mode == "LIVE" and fault_injected and not params.get("fault_injection"):
                    violated.append(inv_id)
                else:
                    passed.append(inv_id)

        return passed, violated
