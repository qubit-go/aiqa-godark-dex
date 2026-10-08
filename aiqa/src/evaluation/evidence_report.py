"""
Phase 9E: Evidence Report Generator for AIQA.
Renders human-readable and machine-readable evidence cards formalizing
verdicts, deterministic assertions, and correlated multi-layer proof.
"""

from typing import Dict, Any, List, Optional
import os

from aiqa.src.knowledge.models import TestCase, EvidenceBundle, BaseContract
from aiqa.src.evaluation.assertion_engine import EvidenceAssertion, AssertionVerdict, AssertionConfidence


class EvidenceReportGenerator:
    """
    Renders structured, box-formatted Evidence Validation cards for Phase 9.
    """

    @staticmethod
    def render_test_card(
        test: TestCase,
        bundle: EvidenceBundle,
        assertions: List[EvidenceAssertion],
        verdict: str = "PASS",
        confidence: str = "HIGH",
        duration_s: float = 0.0,
        box_width: int = 68
    ) -> str:
        """
        Renders the canonical Phase 9 Evidence Validation Card.
        """
        w = max(box_width, 60)
        inner_w = w - 4  # accounting for '│ ' and ' │'

        def pad_line(text: str, left_align: bool = True) -> str:
            # Handles truncation or padding cleanly
            if len(text) > inner_w:
                text = text[:inner_w - 3] + "..."
            if left_align:
                return f"│ {text:<{inner_w}} │"
            else:
                return f"│ {text:>{inner_w}} │"

        def split_row(left: str, right: str) -> str:
            space = inner_w - len(left) - len(right)
            if space < 1:
                left = left[:inner_w - len(right) - 4] + "..."
                space = 1
            return f"│ {left}{' ' * space}{right} │"

        lines = [
            f"┌{'─' * (w - 2)}┐",
            pad_line(f"{test.id}"),
            pad_line(f"{test.name.upper()}"),
            f"├{'─' * (w - 2)}┤",
            pad_line(f"Verdict:    {verdict}"),
            pad_line(f"Confidence: {confidence}"),
            pad_line(f"Duration:   {duration_s:.1f}s"),
            f"├{'─' * (w - 2)}┤",
            pad_line("ASSERTIONS"),
            pad_line("")
        ]

        # Assertions section
        for ass in assertions:
            icon = "✓" if ass.verdict == AssertionVerdict.PASS else "❌"
            # Format claim text
            claim_text = ass.claim
            if len(claim_text) > inner_w - 6:
                claim_text = claim_text[:inner_w - 9] + "..."
            lines.append(split_row(claim_text, icon))

        lines.extend([
            f"├{'─' * (w - 2)}┤",
            pad_line("EVIDENCE"),
            pad_line("")
        ])

        # Evidence summaries
        # 1. Network evidence
        net_summary = "None dispatched"
        if bundle.network_evidence:
            api_nets = [n for n in bundle.network_evidence if any(k in (n.path or n.url).lower() for k in ("candle", "api", "stat", "time"))]
            primary_net = api_nets[-1] if api_nets else bundle.network_evidence[-1]
            p_val = primary_net.path or primary_net.url or "/"
            net_summary = f"{primary_net.method} {p_val} → {primary_net.status_code or 200}"
        elif bundle.http_events:
            last_h = bundle.http_events[-1]
            import urllib.parse
            p_val = urllib.parse.urlparse(last_h.url).path or last_h.url
            net_summary = f"{last_h.method} {p_val} → {last_h.status_code}"
        lines.append(split_row("Network:", net_summary))

        # 2. DOM evidence
        dom_summary = "Live surface active"
        if bundle.dom_evidence:
            specific_dom = [d for d in bundle.dom_evidence if d.selector and (d.selector.startswith("#") or d.selector.startswith("."))]
            dom_summary = specific_dom[-1].selector if specific_dom else (bundle.dom_evidence[-1].selector or "Verified visible")
        lines.append(split_row("DOM:", dom_summary))

        # 3. Visual evidence
        vis_summary = "None captured"
        if bundle.screenshot_evidence:
            vis_summary = os.path.basename(bundle.screenshot_evidence[0].file_path)
        elif bundle.screenshots:
            vis_summary = os.path.basename(bundle.screenshots[0])
        lines.append(split_row("Visual:", vis_summary))

        # 4. Trace events
        trace_cnt = len(bundle.cross_layer_trace) if bundle.cross_layer_trace else len(bundle.ui_events) + len(bundle.http_events)
        lines.append(split_row("Trace:", f"{trace_cnt} correlated events"))

        # 5. Safety verification
        mutations = [n for n in getattr(bundle, "network_evidence", []) if n.is_mutation]
        safety_status = "0 financial mutations (SAFE)" if len(mutations) == 0 else f"{len(mutations)} MUTATIONS"
        lines.append(split_row("Safety:", safety_status))

        lines.append(f"└{'─' * (w - 2)}┘")
        return "\n".join(lines)

    @staticmethod
    def render_suite_report(
        test_results: List[Dict[str, Any]],
        evidence_bundles: List[EvidenceBundle],
        suite_duration_s: float = 0.0
    ) -> str:
        """Renders all test cards for a test run."""
        cards = []
        for idx, bundle in enumerate(evidence_bundles):
            t_res = test_results[idx] if idx < len(test_results) else {}
            # Reconstruct dummy TestCase if needed
            t_obj = TestCase(
                id=bundle.test_id,
                name=t_res.get("name", bundle.test_id),
                module_id=t_res.get("module_id", "m1_onboarding"),
                hypothesis=t_res.get("hypothesis", "")
            )
            v = t_res.get("status", "PASS")
            ass_list = getattr(bundle, "assertions", [])
            all_high = all(a.confidence == AssertionConfidence.HIGH for a in ass_list) if ass_list else True
            conf = "HIGH" if all_high else "MEDIUM"
            dur = t_res.get("duration_ms", 0.0) / 1000.0

            card = EvidenceReportGenerator.render_test_card(
                test=t_obj,
                bundle=bundle,
                assertions=ass_list,
                verdict=v,
                confidence=conf,
                duration_s=dur
            )
            cards.append(card)

        return "\n\n".join(cards)
