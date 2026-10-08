"""
API Test Runner for AIQA.
Executes deterministic API and WebSocket test hypotheses against the GoDark engine.
Gathers machine-readable EvidenceBundle objects (http_events, state_snapshots, logs, metrics).
"""

import time
import copy
import hashlib
from typing import Dict, Any, Optional
from aiqa.src.knowledge.models import (
    TestCase, EvidenceBundle, HTTPEvent, StateSnapshot, LogEntry, Metrics
)
from aiqa.src.execution.godark_sim import GoDarkSimulationEngine


class APIRunner:
    """Executes deterministic API test cases and emits structured EvidenceBundle objects."""

    def __init__(self, engine: Optional[GoDarkSimulationEngine] = None):
        self.engine = engine or GoDarkSimulationEngine()

    def execute(self, test: TestCase) -> EvidenceBundle:
        """Executes a single test case against the simulation engine."""
        params = test.parameters
        endpoint = params.get("endpoint", "") or test.endpoint
        method = params.get("method", "GET")
        variant = params.get("variant", "valid")

        start_time = time.time()
        log_entries = [LogEntry(level="INFO", message=f"Executing API test: {test.id} on {method} {endpoint}", source="APIRunner")]

        req_record = {
            "endpoint": endpoint,
            "method": method,
            "headers": {},
            "body": {}
        }
        resp_record = {
            "status_code": 200,
            "headers": {"Content-Type": "application/json"},
            "body": {}
        }

        # Token selection
        token = "jwt_valid_user_a_1"
        mut_strs = [str(m) for m in test.mutations]
        if variant == "unauthorized" or any("auth" in m.lower() for m in mut_strs) or params.get("strip_auth"):
            token = ""
            log_entries.append(LogEntry(level="INFO", message="Stripped Authorization token for unauthorized test", source="APIRunner"))
        elif variant == "expired_token" or any("expired" in m.lower() for m in mut_strs) or params.get("revoked_session"):
            token = "jwt_expired_user_a_old"
            log_entries.append(LogEntry(level="INFO", message="Supplied expired session token", source="APIRunner"))
        elif any("identity" in m.lower() or "idor" in m.lower() for m in mut_strs) or variant == "idor_victim_resource" or params.get("actor") == "user_b":
            token = "jwt_valid_user_b_1"
            log_entries.append(LogEntry(level="INFO", message="Swapped actor identity to User B", source="APIRunner"))

        req_record["headers"]["Authorization"] = f"Bearer {token}" if token else ""

        # Dispatch API calls to GoDarkSimulationEngine
        if endpoint == "/api/v1/auth/token":
            grant_type = "client_credentials"
            if variant == "missing_required_field":
                grant_type = ""
            resp = self.engine.exchange_token(grant_type, "key_a", "sec_a", "pass_a")
            resp_record["status_code"] = resp["status"]
            resp_record["body"] = resp["body"]

        elif endpoint == "/api/v1/funds/deposit":
            amount = 100.0
            if variant == "missing_required_field":
                amount = None
            elif variant == "wrong_type":
                amount = "INVALID_STRING"
            elif any("boundary" in m.lower() for m in mut_strs) or params.get("amount") == -100.0:
                amount = -50.0
            elif variant == "valid":
                amount = 250.0

            req_record["body"] = {"asset": "USDC", "amount": amount}
            resp = self.engine.deposit_funds(token, "USDC", amount)
            resp_record["status_code"] = resp["status"]
            resp_record["body"] = resp["body"]

        elif endpoint == "/api/v1/funds/withdraw":
            dest = "0x999...whitelisted_dest"
            if variant == "idor_victim_resource" or "victim_dest" in str(params):
                dest = "0x888...victim_dest"
            two_factor = "123456"
            req_record["body"] = {"asset": "USDC", "amount": 50.0, "destination": dest, "two_factor_code": two_factor}
            resp = self.engine.withdraw_funds(token, "USDC", 50.0, dest, two_factor)
            resp_record["status_code"] = resp["status"]
            resp_record["body"] = resp["body"]

        elif "place_order" in endpoint:
            payload = {
                "client_order_id": params.get("client_order_id", f"cid_{test.id}"),
                "symbol": "ETH-PERP",
                "side": "BUY",
                "order_type": "LIMIT",
                "quantity": 0.5,
                "price": 3400.0,
                "leverage": 5
            }
            if variant == "missing_required_field":
                payload["quantity"] = None
            elif variant == "duplicate_request":
                self.engine.place_order(token, payload)
            elif any("reduce_only" in m.lower() for m in mut_strs):
                payload["reduce_only"] = True
                payload["side"] = "SELL"
                payload["quantity"] = 5.0

            req_record["body"] = payload
            resp = self.engine.place_order(token, payload)
            resp_record["status_code"] = resp["status"]
            resp_record["body"] = resp["body"]

        elif "cancel_order" in endpoint:
            oid = params.get("victim_order_id", "ord_000001")
            resp = self.engine.cancel_order(token, oid)
            resp_record["status_code"] = resp["status"]
            resp_record["body"] = resp["body"]

        elif endpoint == "/api/v1/positions":
            target_user = "user_b" if (variant == "idor_victim_resource" or params.get("actor") == "user_b") else None
            resp = self.engine.get_positions(token, target_user=target_user)
            resp_record["status_code"] = resp["status"]
            resp_record["body"] = resp["body"]

        elif variant == "malformed_json":
            resp_record["status_code"] = 400
            resp_record["body"] = {"error": "PARSER_ERROR", "message": "SyntaxError: Unexpected token in JSON"}

        else:
            resp_record["status_code"] = 200
            resp_record["body"] = {"status": "ok", "message": "Simulated endpoint response"}

        duration_ms = (time.time() - start_time) * 1000.0
        log_entries.append(LogEntry(level="INFO", message=f"Received status {resp_record['status_code']} in {duration_ms:.2f}ms", source="APIRunner"))

        http_evt = HTTPEvent(
            method=method,
            url=endpoint,
            status_code=resp_record["status_code"],
            request_headers=req_record["headers"],
            request_body=req_record["body"],
            response_headers=resp_record["headers"],
            response_body=resp_record["body"],
            latency_ms=duration_ms
        )

        wire_hash = hashlib.sha256(f"{resp_record['status_code']}:{resp_record['body']}".encode("utf-8")).hexdigest()

        return EvidenceBundle(
            execution_id=f"exec_{int(time.time()*1000)}",
            test_id=test.id,
            http_events=[http_evt],
            ui_events=[],
            state_snapshots=[StateSnapshot(entity="funds", state_before={}, state_after={}, diff={})],
            logs=log_entries,
            metrics=Metrics(execution_time_ms=duration_ms, network_calls_count=1),
            screenshots=[],
            timestamps=[start_time, time.time()],
            hashes={"wire_hash": wire_hash}
        )
