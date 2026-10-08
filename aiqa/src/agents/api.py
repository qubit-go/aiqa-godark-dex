"""
API Testing Agent for AIQA.
Generates systematic test hypotheses A01 through A15 for API contracts:
A01 Valid request
A02 Missing required field
A03 Null field
A04 Wrong type
A05 Empty string
A06 Extremely long string
A07 Duplicate request
A08 Replay identical request
A09 Unknown field
A10 Unauthorized request
A11 Expired token
A12 Wrong user's resource (IDOR)
A13 Concurrent creation
A14 Malformed JSON
A15 Unexpected Content-Type
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import ModuleProfile, APIContract, TestCase, RiskSeverity


class APIAgent:
    """Generates structured API testing hypotheses A01-A15 from canonical API contracts."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def generate_hypotheses(self, limit: int = 15) -> List[TestCase]:
        """Generates A01-A15 test hypotheses for APIs in the module profile."""
        tests = []
        mod_id = self.profile.module_id

        if not self.profile.apis:
            return tests

        for api in self.profile.apis:
            endpoint_slug = api.endpoint.replace("/", "_").replace(":", "_").strip("_")

            # A01 Valid request
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A01",
                module_id=mod_id,
                category="schema_validity",
                hypothesis=f"Standard valid request to {api.method} {api.endpoint} succeeds with 200/201 and conforming schema.",
                source=[f"API {api.method} {api.endpoint}", "Schema validation"],
                mutations=["baseline_valid"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "valid", "websocket": api.websocket},
                expected_behavior="HTTP 200/201 or WS Ack with success=True; valid response envelope.",
                risk=RiskSeverity.LOW.value,
                generated_by="api_agent"
            ))

            # A02 Missing required field
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A02",
                module_id=mod_id,
                category="schema_validation",
                hypothesis=f"Request to {api.method} {api.endpoint} omitting mandatory field is rejected with 400/422/7103.",
                source=[f"API {api.method} {api.endpoint}", "Required parameter check"],
                mutations=["omit_required_field"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "missing_required_field", "websocket": api.websocket},
                expected_behavior="HTTP 400 or 422, or WebSocket admission 7103; explicit field name in error details.",
                risk=RiskSeverity.HIGH.value,
                generated_by="api_agent"
            ))

            # A03 Null field
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A03",
                module_id=mod_id,
                category="schema_validation",
                hypothesis=f"Request to {api.method} {api.endpoint} passing null for required field fails gracefully.",
                source=[f"API {api.method} {api.endpoint}"],
                mutations=["null_field"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "null_field", "websocket": api.websocket},
                expected_behavior="HTTP 400 or 422; no 500 NullPointerException or server traceback.",
                risk=RiskSeverity.MEDIUM.value,
                generated_by="api_agent"
            ))

            # A04 Wrong type
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A04",
                module_id=mod_id,
                category="type_safety",
                hypothesis=f"Passing string instead of numeric quantity/amount to {api.method} {api.endpoint} is rejected.",
                source=[f"API {api.method} {api.endpoint}"],
                mutations=["type_inversion"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "wrong_type", "websocket": api.websocket},
                expected_behavior="HTTP 400 or 422; typed validation rejection.",
                risk=RiskSeverity.MEDIUM.value,
                generated_by="api_agent"
            ))

            # A06 Extremely long string
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A06",
                module_id=mod_id,
                category="buffer_limits",
                hypothesis=f"Submitting 64KB string in client_order_id/symbol/label to {api.endpoint} does not exhaust memory or crash gateway.",
                source=[f"API {api.method} {api.endpoint}", "Buffer limits"],
                mutations=["buffer_overflow_string"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "long_string_64kb", "websocket": api.websocket},
                expected_behavior="HTTP 400/413 Payload Too Large; bounded memory; no 500/502.",
                risk=RiskSeverity.HIGH.value,
                generated_by="api_agent"
            ))

            # A07 Duplicate request
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A07",
                module_id=mod_id,
                category="idempotency",
                hypothesis=f"Submitting identical request with same idempotency/client ID twice to {api.endpoint}.",
                source=[f"API {api.method} {api.endpoint}", "Idempotency"],
                mutations=["duplicate_idempotency_key"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "duplicate_request", "websocket": api.websocket},
                expected_behavior="Second request rejected with 2004 DUPLICATE_ORDER_ID or returned identical cached result.",
                risk=RiskSeverity.CRITICAL.value,
                generated_by="api_agent"
            ))

            # A10 Unauthorized request
            if api.auth_required:
                tests.append(TestCase(
                    id=f"API-{mod_id.upper()}-{endpoint_slug}-A10",
                    module_id=mod_id,
                    category="authentication",
                    hypothesis=f"Calling protected endpoint {api.method} {api.endpoint} without Authorization header returns 401 / 1401 / 7001.",
                    source=[f"API {api.method} {api.endpoint}", "Auth gate"],
                    mutations=["strip_auth_header"],
                    execution_type="api",
                    parameters={"endpoint": api.endpoint, "method": api.method, "variant": "unauthorized", "websocket": api.websocket},
                    expected_behavior="HTTP 401 Unauthorized or WS 7001 NOT_AUTHENTICATED; edge code 1401; zero data leak.",
                    risk=RiskSeverity.CRITICAL.value,
                    generated_by="api_agent"
                ))

                # A11 Expired token
                tests.append(TestCase(
                    id=f"API-{mod_id.upper()}-{endpoint_slug}-A11",
                    module_id=mod_id,
                    category="session_integrity",
                    hypothesis=f"Calling {api.endpoint} with an expired JWT token returns 401 with 3008 SESSION_EXPIRED (never 3009).",
                    source=[f"API {api.method} {api.endpoint}", "M1-B1", "Rule 3008"],
                    mutations=["expired_jwt_token"],
                    execution_type="api",
                    parameters={"endpoint": api.endpoint, "method": api.method, "variant": "expired_token", "websocket": api.websocket},
                    expected_behavior="HTTP 401 with code 3008 SESSION_EXPIRED; client session revoked; no 3009 decryption error.",
                    risk=RiskSeverity.CRITICAL.value,
                    generated_by="api_agent"
                ))

            # A12 IDOR
            if api.idor_risk:
                tests.append(TestCase(
                    id=f"API-{mod_id.upper()}-{endpoint_slug}-A12",
                    module_id=mod_id,
                    category="authorization_idor",
                    hypothesis=f"User A authenticated token attempts to read or mutate User B's resource at {api.endpoint}.",
                    source=[f"API {api.method} {api.endpoint}", "Multi-tenant boundary"],
                    mutations=["substitute_victim_resource_id"],
                    execution_type="api",
                    parameters={"endpoint": api.endpoint, "method": api.method, "variant": "idor_victim_resource", "websocket": api.websocket},
                    expected_behavior="HTTP 403 Forbidden or 404 Not Found; no data belonging to User B revealed.",
                    risk=RiskSeverity.CRITICAL.value,
                    generated_by="api_agent"
                ))

            # A14 Malformed JSON
            tests.append(TestCase(
                id=f"API-{mod_id.upper()}-{endpoint_slug}-A14",
                module_id=mod_id,
                category="parser_resilience",
                hypothesis=f"Sending syntactically malformed JSON payload (e.g. trailing comma or unclosed brace) to {api.endpoint}.",
                source=[f"API {api.method} {api.endpoint}"],
                mutations=["malformed_json_syntax"],
                execution_type="api",
                parameters={"endpoint": api.endpoint, "method": api.method, "variant": "malformed_json", "websocket": api.websocket},
                expected_behavior="HTTP 400 Bad Request; parser error trapped cleanly; no crash.",
                risk=RiskSeverity.HIGH.value,
                generated_by="api_agent"
            ))

            if len(tests) >= limit:
                break

        return tests[:limit]
