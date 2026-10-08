"""
Deterministic HTTPX API Test Runner for AIQA.
Executes structured API test hypotheses deterministically against the target service or simulation engine.
Adheres strictly to the architectural pipeline:
TestCase -> PolicyResolver -> HTTPXRunner -> EvidenceBundle -> VerdictEngine.
Enforces credential redaction and captures comprehensive HTTP wire telemetry.
"""

import time
import copy
import hashlib
import json
from typing import Dict, Any, Optional, List, Union

from aiqa.src.knowledge.models import (
    TestCase, EvidenceBundle, HTTPEvent, StateSnapshot, LogEntry, Metrics, PolicyValidationResult,
    ExecutionMode
)
from aiqa.src.execution.policy_gate import PolicyResolver
from aiqa.src.execution.godark_sim import GoDarkSimulationEngine
from aiqa.src.execution.curl_generator import CurlGenerator


class HTTPXRunner:
    """
    Deterministic HTTPX-compatible API test runner.
    Self-contained and deterministic with built-in zero-dependency simulation engine integration.
    """

    ALLOWED_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"}
    SENSITIVE_HEADERS = {"authorization", "x-api-key", "cookie", "set-cookie", "x-auth-token"}

    def __init__(
        self,
        engine: Optional[GoDarkSimulationEngine] = None,
        policy_resolver: Optional[PolicyResolver] = None,
        default_timeout: float = 10.0,
        redact_secrets: bool = True,
        storage_state_path: Optional[str] = "aiqa/sessions/storage_state.json",
        execution_mode: Union[ExecutionMode, str] = ExecutionMode.SIMULATION,
        base_url: str = "https://api.godark-dex.com"
    ):
        self.engine = engine or GoDarkSimulationEngine()
        self.policy_resolver = policy_resolver or PolicyResolver()
        self.default_timeout = default_timeout
        self.redact_secrets = redact_secrets
        self.storage_state_path = storage_state_path
        self.execution_mode = execution_mode if isinstance(execution_mode, str) else execution_mode.value
        self.base_url = base_url

    def execute(self, test: TestCase) -> EvidenceBundle:
        """
        Executes a single TestCase after evaluating the universal policy gate.
        Returns a canonical machine-readable EvidenceBundle.
        """
        start_time = time.time()

        # Extract effective execution mode and environment
        eff_mode = getattr(test, "execution_mode", None) or test.parameters.get("execution_mode") or self.execution_mode
        if hasattr(eff_mode, "value"):
            eff_mode = eff_mode.value
        eff_mode = str(eff_mode).upper()
        target_env = getattr(test, "target_environment", None) or test.parameters.get("target_environment") or ("LIVE" if eff_mode == "LIVE" else "SIMULATION")
        if hasattr(target_env, "value"):
            target_env = target_env.value
        target_env = str(target_env).upper()

        endpoint_val = str(test.parameters.get("endpoint", "") or test.endpoint or "").strip()
        is_live = (eff_mode == "LIVE") or endpoint_val.startswith("http://") or endpoint_val.startswith("https://") or bool(test.parameters.get("live_target", False))

        test_run_id = getattr(test, "run_id", "")
        id_hash = hashlib.sha256((test.id or "test").encode("utf-8")).hexdigest()[:6]
        if is_live:
            eff_mode = "LIVE"
            runner_type = "HTTPXRunner"
            target_env = "LIVE"
            exec_id = f"httpx_{int(start_time * 1000)}_{id_hash}"
        else:
            eff_mode = "SIMULATION"
            runner_type = "SimulationRunner"
            target_env = "SIMULATION"
            exec_id = f"sim_exec_{int(start_time * 1000)}_{id_hash}"

        logs: List[LogEntry] = [
            LogEntry(level="INFO", message=f"Initiating {runner_type} test run for test: {test.id}", source=runner_type)
        ]

        # 1. Gatekeeper: Universal Policy Resolution
        policy_res: PolicyValidationResult = self.policy_resolver.resolve(test)
        if not policy_res.approved:
            logs.append(LogEntry(level="WARN", message=f"Test rejected by policy: {policy_res.reason}", source=runner_type))
            return EvidenceBundle(
                execution_id=exec_id,
                test_id=test.id,
                policy_decision={
                    "approved": False,
                    "policy_name": policy_res.policy_name,
                    "reason": policy_res.reason
                },
                logs=logs,
                timestamps=[start_time, time.time()],
                execution_mode=eff_mode,
                runner_type=runner_type,
                target_environment=target_env,
                target_url=getattr(test, "target_url", "") or test.endpoint,
                network_execution=False,
                run_id=test_run_id
            )

        # 2. Extract and Normalize Parameters
        params = test.parameters
        endpoint = str(params.get("endpoint", "") or test.endpoint or "").strip()
        method = str(params.get("method", "GET")).upper().strip()
        variant = params.get("variant", "valid")

        # 3. Input Validation: Method & Endpoint checks
        if not endpoint:
            logs.append(LogEntry(level="ERROR", message="Validation error: Missing request endpoint.", source="HTTPXRunner"))
            return self._build_error_bundle(
                exec_id=exec_id,
                test_id=test.id,
                status_code=400,
                error_msg="BAD_REQUEST: Missing target endpoint URL",
                logs=logs,
                start_time=start_time,
                execution_mode=eff_mode,
                runner_type="HTTPXRunner" if eff_mode == "LIVE" else "SimulationRunner",
                target_environment=target_env,
                target_url=endpoint,
                network_execution=False
            )

        if method not in self.ALLOWED_METHODS:
            logs.append(LogEntry(level="ERROR", message=f"Validation error: Unsupported HTTP method '{method}'.", source="HTTPXRunner"))
            return self._build_error_bundle(
                exec_id=exec_id,
                test_id=test.id,
                status_code=405,
                error_msg=f"METHOD_NOT_ALLOWED: Unsupported HTTP method '{method}'",
                logs=logs,
                start_time=start_time,
                execution_mode=eff_mode,
                runner_type="HTTPXRunner" if eff_mode == "LIVE" else "SimulationRunner",
                target_environment=target_env,
                target_url=endpoint,
                network_execution=False
            )

        # 4. Simulated Network / Timeout Fault Injection
        if params.get("simulate_timeout") or params.get("timeout_ms", 10000) <= 0:
            logs.append(LogEntry(level="ERROR", message="HTTPX client timeout waiting for response headers.", source="HTTPXRunner"))
            return self._build_error_bundle(
                exec_id=exec_id,
                test_id=test.id,
                status_code=408,
                error_msg="REQUEST_TIMEOUT: ReadTimeout: Client socket timed out",
                logs=logs,
                start_time=start_time,
                execution_mode=eff_mode,
                runner_type="HTTPXRunner" if eff_mode == "LIVE" else "SimulationRunner",
                target_environment=target_env,
                target_url=endpoint,
                network_execution=False
            )

        if params.get("simulate_network_error") or params.get("connection_failure"):
            logs.append(LogEntry(level="ERROR", message="HTTPX ConnectError: Connection refused by target daemon.", source="HTTPXRunner"))
            return self._build_error_bundle(
                exec_id=exec_id,
                test_id=test.id,
                status_code=503,
                error_msg="CONNECT_ERROR: ConnectionRefused: [Errno 61] Connection refused",
                logs=logs,
                start_time=start_time,
                execution_mode=eff_mode,
                runner_type="HTTPXRunner" if eff_mode == "LIVE" else "SimulationRunner",
                target_environment=target_env,
                target_url=endpoint,
                network_execution=False
            )

        # 5. Token & Identity Resolution
        token = "jwt_valid_user_a_1"
        mut_strs = [str(m) for m in test.mutations]
        if variant == "unauthorized" or any("auth" in m.lower() for m in mut_strs) or params.get("strip_auth"):
            token = ""
            logs.append(LogEntry(level="INFO", message="Stripped Authorization header for unauthorized test probe.", source="HTTPXRunner"))
        elif variant == "expired_token" or any("expired" in m.lower() for m in mut_strs) or params.get("revoked_session"):
            token = "jwt_expired_user_a_old"
            logs.append(LogEntry(level="INFO", message="Supplied expired session token.", source="HTTPXRunner"))
        elif any("idor" in m.lower() for m in mut_strs) or variant == "idor_victim_resource" or params.get("actor") == "user_b":
            token = "jwt_valid_user_b_1"
            logs.append(LogEntry(level="INFO", message="Identity swapped to user_b for IDOR test.", source="HTTPXRunner"))

        req_headers = {"User-Agent": "AIQA-HTTPX/2.0", "Accept": "application/json"}
        if token:
            req_headers["Authorization"] = f"Bearer {token}"
        if "headers" in params and isinstance(params["headers"], dict):
            req_headers.update(params["headers"])

        # Inject session & Cloudflare cookies from storage_state if available
        if self.storage_state_path:
            import os
            if os.path.exists(self.storage_state_path):
                try:
                    with open(self.storage_state_path, "r", encoding="utf-8") as f:
                        sdata = json.load(f)
                    c_parts = [f"{c['name']}={c['value']}" for c in sdata.get("cookies", []) if "godark" in c.get("domain", "") or "cf" in c.get("name", "")]
                    if c_parts:
                        req_headers["Cookie"] = "; ".join(c_parts)
                        logs.append(LogEntry(level="INFO", message=f"Injected {len(c_parts)} session/Cloudflare cookies from {self.storage_state_path}", source="HTTPXRunner"))
                except Exception:
                    pass

        # 6. Dispatch Request: Live Target or GoDarkSimulationEngine
        req_body: Any = params.get("body") if isinstance(params.get("body"), dict) else {}
        resp_status = 200
        resp_headers = {"Content-Type": "application/json", "X-Server-Time": str(time.time())}
        resp_body: Any = {}

        is_live = (eff_mode == "LIVE") or endpoint.startswith("http://") or endpoint.startswith("https://") or bool(params.get("live_target", False))
        network_executed = False
        full_url = endpoint

        if not is_live:
            eff_mode = "SIMULATION"
            runner_type = "SimulationRunner"

        if is_live:
            eff_mode = "LIVE"
            runner_type = "HTTPXRunner"
            target_env = "LIVE"
            full_url = endpoint if endpoint.startswith("http") else f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
            req_data = None
            if req_body and method in ("POST", "PUT", "PATCH", "DELETE"):
                req_headers["Content-Type"] = "application/json"
                req_data = json.dumps(req_body).encode("utf-8")

            import urllib.request, urllib.error, ssl
            from aiqa.src.execution.preflight import create_robust_ssl_context
            ctx = create_robust_ssl_context() if full_url.startswith("https") else None
            urllib_req = urllib.request.Request(full_url, data=req_data, headers=req_headers, method=method)
            try:
                urlopen_kwargs = {"timeout": self.default_timeout}
                if ctx is not None:
                    urlopen_kwargs["context"] = ctx
                with urllib.request.urlopen(urllib_req, **urlopen_kwargs) as live_resp:
                    resp_status = live_resp.getcode()
                    resp_headers = dict(live_resp.headers)
                    raw_content = live_resp.read().decode("utf-8", errors="replace")
                    try:
                        resp_body = json.loads(raw_content)
                    except Exception:
                        resp_body = {"raw": raw_content[:1000]}
                network_executed = True
            except urllib.error.HTTPError as he:
                resp_status = he.code
                resp_headers = dict(he.headers)
                raw_content = he.read().decode("utf-8", errors="replace")
                try:
                    resp_body = json.loads(raw_content)
                except Exception:
                    resp_body = {"raw": raw_content[:1000]}
                network_executed = True
            except urllib.error.URLError as ue:
                logs.append(LogEntry(level="ERROR", message=f"Live network error connecting to {full_url}: {ue.reason}", source="HTTPXRunner"))
                return self._build_error_bundle(
                    exec_id=exec_id,
                    test_id=test.id,
                    status_code=503,
                    error_msg=f"LIVE_EXECUTION_BLOCKED: {ue.reason}",
                    logs=logs,
                    start_time=start_time,
                    execution_mode="LIVE",
                    runner_type="HTTPXRunner",
                    target_environment="LIVE",
                    target_url=full_url,
                    network_execution=False
                )
            except Exception as e:
                logs.append(LogEntry(level="ERROR", message=f"Unexpected error on live request: {e}", source="HTTPXRunner"))
                return self._build_error_bundle(
                    exec_id=exec_id,
                    test_id=test.id,
                    status_code=500,
                    error_msg=f"LIVE_EXECUTION_BLOCKED: {e}",
                    logs=logs,
                    start_time=start_time,
                    execution_mode="LIVE",
                    runner_type="HTTPXRunner",
                    target_environment="LIVE",
                    target_url=full_url,
                    network_execution=False
                )

        elif endpoint == "/api/v1/auth/token":
            grant_type = params.get("grant_type", "client_credentials")
            if variant == "missing_required_field":
                grant_type = ""
            req_body = {"grant_type": grant_type, "client_id": "key_a", "client_secret": "sec_a"}
            res = self.engine.exchange_token(grant_type, "key_a", "sec_a", "pass_a")
            resp_status = res["status"]
            resp_body = res["body"]

        elif endpoint == "/api/v1/funds/deposit":
            amount = params.get("amount", 250.0)
            if variant == "missing_required_field":
                amount = None
            elif variant == "wrong_type":
                amount = "INVALID_STRING"
            elif any("boundary" in m.lower() for m in mut_strs) or amount == -100.0:
                amount = -50.0

            req_body = {"asset": "USDC", "amount": amount}
            res = self.engine.deposit_funds(token, "USDC", amount)
            resp_status = res["status"]
            resp_body = res["body"]

        elif endpoint == "/api/v1/funds/withdraw":
            dest = params.get("destination", "0x999...whitelisted_dest")
            if variant == "idor_victim_resource" or "victim_dest" in str(params):
                dest = "0x888...victim_dest"
            totp = params.get("two_factor_code", "123456")
            amt = params.get("amount", 50.0)

            req_body = {"asset": "USDC", "amount": amt, "destination": dest, "two_factor_code": totp}
            res = self.engine.withdraw_funds(token, "USDC", amt, dest, totp)
            resp_status = res["status"]
            resp_body = res["body"]

        elif "place_order" in endpoint or endpoint == "/api/v1/orders":
            order_payload = {
                "client_order_id": params.get("client_order_id", f"cid_{test.id}"),
                "symbol": params.get("symbol", "ETH-PERP"),
                "side": params.get("side", "BUY"),
                "order_type": params.get("order_type", "LIMIT"),
                "quantity": params.get("quantity", 0.5),
                "price": params.get("price", 3400.0),
                "leverage": params.get("leverage", 5)
            }
            if variant == "missing_required_field":
                order_payload["quantity"] = None
            elif variant == "duplicate_request":
                self.engine.place_order(token, order_payload)
            elif any("reduce_only" in m.lower() for m in mut_strs):
                order_payload["reduce_only"] = True
                order_payload["side"] = "SELL"
                order_payload["quantity"] = 5.0

            req_body = order_payload
            res = self.engine.place_order(token, order_payload)
            resp_status = res["status"]
            resp_body = res["body"]

        elif "cancel_order" in endpoint or endpoint.startswith("/api/v1/orders/cancel"):
            oid = params.get("victim_order_id", "ord_000001")
            req_body = {"order_id": oid}
            res = self.engine.cancel_order(token, oid)
            resp_status = res["status"]
            resp_body = res["body"]

        elif endpoint == "/api/v1/positions":
            target_user = "user_b" if (variant == "idor_victim_resource" or params.get("actor") == "user_b") else None
            res = self.engine.get_positions(token, target_user=target_user)
            resp_status = res["status"]
            resp_body = res["body"]

        elif variant == "malformed_json":
            resp_status = 400
            resp_body = {"error": "PARSER_ERROR", "message": "SyntaxError: Unexpected token in JSON"}

        else:
            resp_status = 200
            resp_body = {"status": "ok", "endpoint": endpoint, "timestamp": time.time()}

        duration_ms = (time.time() - start_time) * 1000.0
        logs.append(LogEntry(level="INFO", message=f"HTTPX wire response: status={resp_status} in {duration_ms:.2f}ms", source="HTTPXRunner"))

        # 7. Redact Sensitive Credentials for Evidence Storage
        logged_headers = dict(req_headers)
        if self.redact_secrets:
            if "Authorization" in logged_headers:
                logged_headers["Authorization"] = "Bearer <REDACTED>"
            if isinstance(req_body, dict) and "two_factor_code" in req_body:
                req_body = dict(req_body)
                req_body["two_factor_code"] = "<REDACTED>"

        # 8. Compute Cryptographic Wire Hash
        wire_repr = f"{method}:{endpoint}:{resp_status}:{json.dumps(resp_body, sort_keys=True, default=str)}"
        wire_hash = hashlib.sha256(wire_repr.encode("utf-8")).hexdigest()
        resp_body_hash = hashlib.sha256(json.dumps(resp_body, sort_keys=True, default=str).encode("utf-8")).hexdigest()

        import urllib.parse
        target_resolved_url = full_url if is_live else endpoint
        parsed_host = urllib.parse.urlparse(target_resolved_url).hostname or (self.base_url.split("//")[-1].split(":")[0] if not is_live else "localhost")
        end_time = time.time()

        http_evt = HTTPEvent(
            method=method,
            url=target_resolved_url,
            status_code=resp_status,
            request_headers=logged_headers,
            request_body=req_body,
            response_headers=resp_headers,
            response_body=resp_body,
            latency_ms=duration_ms,
            request_started_at=start_time,
            request_completed_at=end_time,
            response_body_hash=resp_body_hash,
            target_host=parsed_host
        )

        return EvidenceBundle(
            execution_id=exec_id,
            test_id=test.id,
            policy_decision={"approved": True, "policy_name": "PolicyResolver", "reason": policy_res.reason},
            http_events=[http_evt],
            ui_events=[],
            state_snapshots=[StateSnapshot(entity="engine_state", state_before={}, state_after={}, diff={})],
            logs=logs,
            metrics=Metrics(execution_time_ms=duration_ms, network_calls_count=1 if network_executed else 0),
            screenshots=[],
            timestamps=[start_time, end_time],
            hashes={"wire_hash": wire_hash},
            execution_mode=eff_mode,
            runner_type=runner_type,
            target_environment=target_env,
            target_url=target_resolved_url,
            target_host=parsed_host,
            target_identity=f"{target_env}:{parsed_host}",
            network_execution=network_executed,
            run_id=test_run_id
        )

    def _build_error_bundle(
        self,
        exec_id: str,
        test_id: str,
        status_code: int,
        error_msg: str,
        logs: List[LogEntry],
        start_time: float,
        execution_mode: str = "SIMULATION",
        runner_type: str = "SimulationRunner",
        target_environment: str = "SIMULATION",
        target_url: str = "",
        network_execution: bool = False,
        run_id: str = ""
    ) -> EvidenceBundle:
        """Helper to construct clean error evidence bundles without unhandled crashes."""
        duration_ms = (time.time() - start_time) * 1000.0
        end_time = time.time()
        import urllib.parse
        parsed_host = urllib.parse.urlparse(target_url).hostname or "unresolved"
        http_evt = HTTPEvent(
            method="ERROR",
            url=target_url or "error",
            status_code=status_code,
            request_headers={},
            request_body={},
            response_headers={"Content-Type": "application/json"},
            response_body={"error": error_msg},
            latency_ms=duration_ms,
            request_started_at=start_time,
            request_completed_at=end_time,
            response_body_hash=hashlib.sha256(error_msg.encode("utf-8")).hexdigest(),
            target_host=parsed_host
        )
        return EvidenceBundle(
            execution_id=exec_id,
            test_id=test_id,
            policy_decision={"approved": True, "policy_name": "PolicyResolver"},
            http_events=[http_evt],
            logs=logs,
            metrics=Metrics(execution_time_ms=duration_ms, network_calls_count=0),
            timestamps=[start_time, end_time],
            hashes={"error_hash": hashlib.sha256(error_msg.encode("utf-8")).hexdigest()},
            execution_mode=execution_mode,
            runner_type=runner_type,
            target_environment=target_environment,
            target_url=target_url,
            target_host=parsed_host,
            target_identity=f"{target_environment}:{parsed_host}",
            network_execution=network_execution,
            run_id=run_id
        )
