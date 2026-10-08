"""
Deterministic Fingerprinting & Volatility Normalization Engine for AIQA (Phase 12C.2).

Guarantees:
1. "Layered fingerprints: Capability, DOM Capability, Network Contract, Behavioral Evidence, Observation."
2. "Distinguish 'Expected Behavior' from 'Observed State' (e.g. BTC price change is not a regression)."
3. "Normalize known volatile runtime fields: prices, timestamps, UUIDs, request IDs, latencies."
4. "Determinism: Identical semantic states produce identical cryptographic fingerprints."
"""

import re
import json
import hashlib
from typing import Dict, Any, List, Optional, Set, Tuple


class FingerprintEngine:
    """
    Computes deterministically masked, layered fingerprints across capability models,
    behavioral contracts, network wires, and runtime observations.

    ARCHITECTURAL INVARIANTS:
    1. Behavioral Evidence Fingerprints are AUTHORITATIVE for behavioral equivalence.
       They establish whether a capability satisfies its behavioral contract.
    2. Observation Fingerprints are DESCRIPTIVE, NOT AUTHORITATIVE for behavioral equivalence.
       They record concrete runtime state (e.g. current live market price), allowing
       the system to detect runtime data variation (EXPECTED_CHANGE) without false regressions.
    3. Volatility normalization operates ONLY on explicitly classified volatile fields or
       structurally identified volatile tokens (currencies, timestamps, UUIDs, hashes);
       it NEVER globally erases semantically meaningful numbers, status codes, or invariant values.
    """

    VOLATILE_HEADER_KEYS: Set[str] = {
        "date", "expires", "etag", "age", "cf-ray", "cf-cache-status",
        "set-cookie", "x-request-id", "traceparent", "report-to", "nel"
    }

    VOLATILE_FIELD_KEYS: Set[str] = {
        "timestamp", "time", "created_at", "updated_at", "request_id",
        "latency_ms", "duration_ms", "offset_ms", "trace_id", "nonce"
    }

    VOLATILE_NUMERIC_FIELD_KEYS: Set[str] = {
        "price", "btc_price", "eth_price", "usd_value", "last_price",
        "quote_price", "mark_price", "index_price", "oracle_price"
    }

    # Structurally identified volatile token patterns
    # CRITICAL: Requires currency prefix OR currency unit suffix. Standalone integers (e.g. 200, 404, 0) MUST NOT match.
    PRICE_PATTERN = re.compile(r"((\$|₿|€|£)\s*(\d{1,3}(,\d{3})*|\d+)(\.\d+)?|\b(\d{1,3}(,\d{3})*|\d+)(\.\d+)?\s*(USDC|USD|BTC|ETH|pts)\b)")
    TIMESTAMP_ISO_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?")
    TIMESTAMP_TIME_PATTERN = re.compile(r"\b\d{2}:\d{2}:\d{2}(\s*UTC)?\b")
    UUID_PATTERN = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
    HEX_HASH_PATTERN = re.compile(r"\b(0x)?[0-9a-fA-F]{24,64}\b")

    @classmethod
    def normalize_text(cls, text: str) -> str:
        """
        Replaces volatile tokens (prices with currency symbols, timestamps, UUIDs, hashes)
        with deterministic placeholders. Preserves HTTP status codes (200, 404) and non-volatile numbers.
        """
        if not text:
            return ""
        s = text
        s = cls.TIMESTAMP_ISO_PATTERN.sub("<TIMESTAMP>", s)
        s = cls.TIMESTAMP_TIME_PATTERN.sub("<TIME>", s)
        s = cls.UUID_PATTERN.sub("<UUID>", s)
        s = cls.HEX_HASH_PATTERN.sub("<HASH>", s)
        s = cls.PRICE_PATTERN.sub("<NUMERIC_VOLATILE>", s)
        s = re.sub(r"\s+", " ", s).strip()
        return s

    @classmethod
    def normalize_dict(cls, data: Any) -> Any:
        """
        Recursively normalizes a dictionary or list, stripping or masking volatile fields.
        Field-aware: Normalizes numeric values in VOLATILE_NUMERIC_FIELD_KEYS without affecting other numbers.
        """
        if isinstance(data, dict):
            normalized = {}
            for k, v in sorted(data.items()):
                k_lower = str(k).lower()
                if k_lower in cls.VOLATILE_FIELD_KEYS or k_lower in cls.VOLATILE_HEADER_KEYS:
                    continue  # Strip volatile timestamps/latencies from behavioral baseline
                if k_lower in cls.VOLATILE_NUMERIC_FIELD_KEYS and isinstance(v, (int, float, str)):
                    normalized[k] = "<NUMERIC_VOLATILE>"
                else:
                    normalized[k] = cls.normalize_dict(v)
            return normalized
        elif isinstance(data, list):
            return [cls.normalize_dict(item) for item in data]
        elif isinstance(data, str):
            return cls.normalize_text(data)
        elif isinstance(data, (int, float, bool)) or data is None:
            return data
        else:
            return cls.normalize_text(str(data))

    @classmethod
    def compute_sha256(cls, content: str, length: int = 16) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:length]

    @classmethod
    def compute_dom_capability_fingerprint(
        cls,
        elements: List[Dict[str, Any]],
        route: str = "/"
    ) -> str:
        """
        Fingerprints interactive DOM structure excluding volatile inner text.
        Structure: sorted (selector, role, tag, safety_class).
        """
        sig_parts = [f"ROUTE:{route}"]
        for e in sorted(elements, key=lambda x: (x.get("selector") or "", x.get("reference_id") or "")):
            sel = e.get("selector") or ""
            role = e.get("role") or ""
            safety = e.get("safety_class") or "READ_ONLY"
            norm_label = cls.normalize_text(e.get("label") or "")
            sig_parts.append(f"{sel}|{role}|{norm_label}|{safety}")
        return cls.compute_sha256(";".join(sig_parts))

    @classmethod
    def compute_network_contract_fingerprint(
        cls,
        http_events: List[Dict[str, Any]]
    ) -> str:
        """
        Fingerprints network contracts: (method, endpoint, status_code, schema_keys).
        Excludes response bodies with volatile prices.
        """
        sig_parts = []
        for ev in sorted(http_events, key=lambda x: (x.get("url") or "", x.get("method") or "")):
            m = str(ev.get("method") or "GET").upper()
            url = str(ev.get("url") or "")
            # Strip query params with volatile timestamps
            base_url = url.split("?")[0]
            status = str(ev.get("status_code") or 200)

            # Response schema keys
            resp_body = ev.get("response_body")
            keys_sig = ""
            if isinstance(resp_body, dict):
                keys_sig = ",".join(sorted(resp_body.keys()))
            elif isinstance(resp_body, list) and resp_body and isinstance(resp_body[0], dict):
                keys_sig = ",".join(sorted(resp_body[0].keys()))

            sig_parts.append(f"{m}:{base_url}:{status}:{keys_sig}")

        if not sig_parts:
            return cls.compute_sha256("NO_NETWORK_CONTRACT")
        return cls.compute_sha256(";".join(sig_parts))

    @classmethod
    def compute_behavioral_evidence_fingerprint(
        cls,
        behavior_type: str,
        surface: str,
        capability_id: str,
        evidence_summary: Dict[str, Any]
    ) -> str:
        """
        Computes fingerprint over evidence strictly relevant to the atomic behavior milestone:
        - initial_render: surface route, layout mount, container element
        - navigation_resilience: initial route, final route, target element presence
        - surface_inspection: target selector, visibility, interaction capability
        - wire_verification: endpoint, method, status code 200, key fields
        - state_transition: state change type, transition target
        - error_boundary: zero fatal error overlays
        """
        norm_summary = cls.normalize_dict(evidence_summary)
        # Deterministic canonical serialization
        raw = f"{behavior_type}|{surface}|{capability_id}|{json.dumps(norm_summary, sort_keys=True)}"
        return cls.compute_sha256(raw)

    @classmethod
    def compute_observation_fingerprint(
        cls,
        observations: Dict[str, Any]
    ) -> str:
        """
        Computes fingerprint over concrete observations (without volatile field masking),
        allowing detection of expected dynamic runtime changes (e.g. price, timestamp).
        """
        raw = json.dumps(observations, sort_keys=True, default=str)
        return cls.compute_sha256(raw)
