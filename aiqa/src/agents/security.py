"""
Security Testing Agent for AIQA.
Security Test Hypothesis Generator + Controlled Security Test Executor.
Strictly bounded by a Security Testing Policy to prevent destructive payloads.
Enforces multi-identity testing: User A, User B, and Admin.
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import ModuleProfile, TestCase, RiskSeverity


class SecurityTestingPolicy:
    """Explicit safety boundaries preventing arbitrary destructive testing."""

    ALLOWED_INPUT_PROBES = {
        "sqli": ["' OR '1'='1", "1; SELECT 1--", "1' AND SLEEP(0.01)--"],
        "xss": ["<script>console.log('xss-probe')</script>", "\"><svg/onload=console.log(1)>", "javascript:void(0)"],
        "path_traversal": ["../../etc/passwd", "..%2F..%2Fetc%2Fpasswd", "/..\\../etc/passwd"],
        "header_injection": ["test\r\nInjected-Header: evil", "Bearer evil\r\nX-Forwarded-For: 127.0.0.1"],
        "template_injection": ["{{7*7}}", "${7*7}", "<%= 7*7 %>"]
    }

    DISALLOWED_PATTERNS = [
        "DROP TABLE", "DELETE FROM", "rm -rf", "shutdown", "wget ", "curl ", "cat /dev/urandom", "mkfs"
    ]

    @classmethod
    def validate_payload(cls, payload_str: str) -> bool:
        """Ensures no destructive payloads breach the boundary."""
        upper = payload_str.upper()
        for pattern in cls.DISALLOWED_PATTERNS:
            if pattern in upper:
                return False
        return True


class SecurityAgent:
    """Generates and controls security test hypotheses across Auth, Authorization, and Input validation."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def generate_hypotheses(self, limit: int = 10) -> List[TestCase]:
        """Generates bounded security testing hypotheses for the module."""
        tests = []
        mod_id = self.profile.module_id

        # 1. Multi-identity Authorization: User A vs User B (IDOR)
        tests.append(TestCase(
            id=f"SEC-{mod_id.upper()}-AUTHZ-001",
            module_id=mod_id,
            category="authorization_idor",
            hypothesis="Can User A view or query private balances, positions, or orders belonging to User B?",
            source=["Multi-tenant isolation model", "API authorization gate", "Module dependency graph"],
            mutations=["replace_bearer_user_a_with_user_b_resource"],
            execution_type="security",
            parameters={
                "actor": "user_a",
                "victim": "user_b",
                "target_resource": "orders_and_positions",
                "probe": "access_victim_private_state"
            },
            expected_behavior="HTTP 403 Forbidden or 404 Not Found; zero cross-tenant leakage.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="security_agent"
        ))

        # 2. Multi-identity Authorization: User A modifying/cancelling User B's order
        tests.append(TestCase(
            id=f"SEC-{mod_id.upper()}-AUTHZ-002",
            module_id=mod_id,
            category="authorization_idor_mutation",
            hypothesis="Can User A cancel or modify an active working order placed by User B?",
            source=["M5-D3", "Authorization model", "StateTransition TR_ORD_4"],
            mutations=["mutate_victim_order_id"],
            execution_type="security",
            parameters={
                "actor": "user_a",
                "victim_order_id": "ord_user_b_999888",
                "action": "cancel_order"
            },
            expected_behavior="Rejection with 2003 ORDER_NOT_FOUND or 1403 PERMISSION_DENIED; User B order remains active.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="security_agent"
        ))

        # 3. Privilege Escalation: Normal user invoking admin endpoints
        tests.append(TestCase(
            id=f"SEC-{mod_id.upper()}-PRIVESC-003",
            module_id=mod_id,
            category="privilege_escalation",
            hypothesis="Can a normal authenticated trader invoke administrative endpoints (e.g. oracle override, circuit breaker pause)?",
            source=["Role-based access control (RBAC)", "Admin routes"],
            mutations=["role_spoofing_claim"],
            execution_type="security",
            parameters={
                "endpoint": "/api/v1/admin/pause-trading",
                "method": "POST",
                "actor_role": "TRADER_BASIC"
            },
            expected_behavior="HTTP 403 Forbidden; edge code 1403; administrative action blocked.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="security_agent"
        ))

        # 4. Authentication: Token replay after logout / session revocation
        tests.append(TestCase(
            id=f"SEC-{mod_id.upper()}-AUTHN-004",
            module_id=mod_id,
            category="authentication_invalidation",
            hypothesis="Token replay: User logs out or revokes session, then reuses previously valid bearer token.",
            source=["M1-B1", "M8-C1", "Session lifecycle TR_AUTH_3"],
            mutations=["token_replay_post_revocation"],
            execution_type="security",
            parameters={"action": "revoke_then_replay"},
            expected_behavior="HTTP 401 Unauthorized; code 3008 SESSION_EXPIRED; immediate blacklisting.",
            risk=RiskSeverity.CRITICAL.value,
            generated_by="security_agent"
        ))

        # 5. Controlled Input Probes: SQL Injection on input fields
        tests.append(TestCase(
            id=f"SEC-{mod_id.upper()}-INJECT-005",
            module_id=mod_id,
            category="input_security_sqli",
            hypothesis="Controlled SQL injection probe in search/symbol/label parameters behind safety policy.",
            source=["OWASP Top 10 A03", "Security Testing Policy"],
            mutations=["controlled_sqli_probes"],
            execution_type="security",
            parameters={
                "probes": SecurityTestingPolicy.ALLOWED_INPUT_PROBES["sqli"],
                "target_field": "symbol_or_search"
            },
            expected_behavior="HTTP 400 Bad Request; parameterized query or strict regex; no DB syntax errors in body.",
            risk=RiskSeverity.HIGH.value,
            generated_by="security_agent"
        ))

        # 6. Controlled Input Probes: Stored / Reflected XSS
        tests.append(TestCase(
            id=f"SEC-{mod_id.upper()}-INJECT-006",
            module_id=mod_id,
            category="input_security_xss",
            hypothesis="Injecting script tag in API key label or order client ID to test HTML escaping in UI.",
            source=["OWASP Top 10 A03", "UI rendering safety"],
            mutations=["controlled_xss_probe"],
            execution_type="security",
            parameters={
                "probes": SecurityTestingPolicy.ALLOWED_INPUT_PROBES["xss"],
                "target_field": "api_key_label"
            },
            expected_behavior="Input is escaped or sanitized; script never executes; safely rendered as plain text.",
            risk=RiskSeverity.HIGH.value,
            generated_by="security_agent"
        ))

        return tests[:limit]
