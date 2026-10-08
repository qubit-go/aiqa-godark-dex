"""
Deterministic Curl Reproduction & Export Utility for AIQA.
Translates API test hypotheses and recorded execution evidence into copy-pasteable curl commands.
Provides automated credential redaction by default for safe issue reporting and audit logs.
"""

import json
import re
from typing import Dict, Any, Optional, Union
from aiqa.src.knowledge.models import TestCase, EvidenceBundle, HTTPEvent


class CurlGenerator:
    """
    Generates exact curl commands for reproducing API findings.
    Enforces security redaction on sensitive authentication credentials and secret payloads.
    """

    SENSITIVE_HEADERS = {"authorization", "x-api-key", "cookie", "set-cookie", "x-auth-token"}
    SENSITIVE_BODY_KEYS = {
        "password", "secret", "api_secret", "private_key", "seed_phrase",
        "two_factor_code", "totp", "passphrase", "token", "refresh_token"
    }

    @classmethod
    def generate_curl(
        cls,
        source: Union[TestCase, EvidenceBundle, Dict[str, Any]],
        base_url: Union[str, EvidenceBundle] = "https://api.godark-dex.com",
        redact_secrets: bool = True,
        multiline: bool = True
    ) -> str:
        """
        Extracts HTTP parameters from TestCase or EvidenceBundle and formats curl command.
        """
        evidence_source = None
        if isinstance(base_url, EvidenceBundle):
            evidence_source = base_url
            base_url = "https://api.godark-dex.com"

        method = "GET"
        url = ""
        headers: Dict[str, str] = {}
        body: Any = None

        if evidence_source and evidence_source.http_events:
            evt: HTTPEvent = evidence_source.http_events[0]
            method = evt.method.upper()
            url = evt.url
            headers = dict(evt.request_headers)
            body = evt.request_body

        if isinstance(source, TestCase):
            params = dict(source.parameters)
            endpoint = source.endpoint or params.get("endpoint", "")
            method = params.get("method", "GET").upper()

            # Check if there are explicit actions
            if source.actions:
                for act in source.actions:
                    if act.action_type in ("api_call", "http_request"):
                        endpoint = act.target or endpoint
                        method = act.payload.get("method", method).upper()
                        body = act.payload.get("body", body)
                        headers.update(act.payload.get("headers", {}))

            if not body and "body" in params:
                body = params["body"]
            elif not body and any(k not in ("endpoint", "method", "variant", "actor") for k in params):
                # Clean params payload
                clean_payload = {k: v for k, v in params.items() if k not in ("endpoint", "method", "variant", "actor", "concurrency")}
                if clean_payload:
                    body = clean_payload

            # Headers
            if "headers" in params and isinstance(params["headers"], dict):
                headers.update(params["headers"])

            # Default simulated token if not provided
            if "Authorization" not in headers:
                token = "jwt_valid_user_a_1"
                mut_strs = [str(m) for m in source.mutations]
                if params.get("variant") == "unauthorized" or any("auth" in m.lower() for m in mut_strs) or params.get("strip_auth"):
                    token = ""
                elif params.get("variant") == "expired_token" or any("expired" in m.lower() for m in mut_strs):
                    token = "jwt_expired_user_a_old"
                elif any("idor" in m.lower() for m in mut_strs) or params.get("actor") == "user_b":
                    token = "jwt_valid_user_b_1"

                if token:
                    headers["Authorization"] = f"Bearer {token}"

            url = endpoint

        elif isinstance(source, EvidenceBundle):
            if source.http_events:
                evt: HTTPEvent = source.http_events[0]
                method = evt.method.upper()
                url = evt.url
                headers = dict(evt.request_headers)
                body = evt.request_body
            elif source.request:
                req = source.request
                method = req.get("method", "GET").upper()
                url = req.get("endpoint", "")
                headers = dict(req.get("headers", {}))
                body = req.get("body")

        elif isinstance(source, dict):
            method = source.get("method", "GET").upper()
            url = source.get("url") or source.get("endpoint", "")
            headers = dict(source.get("headers", {}))
            body = source.get("body")

        # Format full URL
        if not url.startswith("http://") and not url.startswith("https://"):
            clean_endpoint = "/" + url.lstrip("/") if url else ""
            full_url = f"{base_url.rstrip('/')}{clean_endpoint}"
        else:
            full_url = url

        # Redact secrets
        clean_headers = cls._sanitize_headers(headers, redact_secrets)
        clean_body = cls._sanitize_body(body, redact_secrets) if body is not None else None

        # Build curl command parts
        parts = ["curl"]
        if method != "GET":
            parts.append(f"-X {method}")

        parts.append(f'"{full_url}"')

        for h_key, h_val in sorted(clean_headers.items()):
            parts.append(f'-H "{h_key}: {h_val}"')

        if clean_body is not None and method in ("POST", "PUT", "PATCH", "DELETE"):
            if "Content-Type" not in [k.title() for k in clean_headers]:
                parts.append('-H "Content-Type: application/json"')
            if isinstance(clean_body, (dict, list)):
                body_json = json.dumps(clean_body, separators=(",", ":"), default=str)
                parts.append(f"-d '{body_json}'")
            else:
                parts.append(f"-d '{clean_body}'")

        # Determine provenance comments
        is_live = False
        if isinstance(source, EvidenceBundle):
            is_live = getattr(source, "execution_mode", "") == "LIVE" and getattr(source, "network_execution", False)
        elif isinstance(source, TestCase):
            is_live = getattr(source, "execution_mode", "") == "LIVE" and bool(source.parameters.get("live_target"))

        comment_header = ""
        if not is_live:
            comment_header = "# NOTE: Generated from SIMULATION run. NOT executed against live target.\n# Execution performed: NO\n"
        else:
            comment_header = "# NOTE: Generated from LIVE execution run against live target.\n# Execution performed: YES\n"

        if multiline:
            return comment_header + " \\\n  ".join(parts)
        return comment_header + " ".join(parts)

    @classmethod
    def _sanitize_headers(cls, headers: Dict[str, str], redact: bool) -> Dict[str, str]:
        if not redact:
            return dict(headers)

        sanitized = {}
        for k, v in headers.items():
            if k.lower() in cls.SENSITIVE_HEADERS:
                if "bearer" in v.lower():
                    sanitized[k] = "Bearer <REDACTED>"
                else:
                    sanitized[k] = "<REDACTED>"
            else:
                sanitized[k] = v
        return sanitized

    @classmethod
    def _sanitize_body(cls, body: Any, redact: bool) -> Any:
        if not redact or not isinstance(body, dict):
            return body

        sanitized = {}
        for k, v in body.items():
            if k.lower() in cls.SENSITIVE_BODY_KEYS:
                sanitized[k] = "<REDACTED>"
            elif isinstance(v, dict):
                sanitized[k] = cls._sanitize_body(v, redact)
            else:
                sanitized[k] = v
        return sanitized
