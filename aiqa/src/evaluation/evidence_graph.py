"""
Phase 9D: Causal Evidence Graph for AIQA.
Constructs a deterministic DAG linking Actions, DOM Events, Wire Requests,
Responses, Visual Frames, Assertions, and Final Verdicts.

Enables AIQA to answer:
"Why did AIQA decide this passed?" with verifiable causal evidence lineage.
"""

from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field
import json

from aiqa.src.knowledge.models import BaseContract, TestCase, EvidenceBundle
from aiqa.src.evaluation.assertion_engine import EvidenceAssertion, AssertionVerdict


@dataclass
class EvidenceNode(BaseContract):
    """Atomic node in the causal evidence graph."""
    node_id: str
    node_type: str  # ACTION, DOM_EVENT, REQUEST, RESPONSE, SCREENSHOT, DOM_STATE, ASSERTION, VERDICT
    label: str
    timestamp_ms: float = 0.0
    evidence_id: Optional[str] = None
    status: str = "OK"  # OK, WARN, FAIL, DISPATCHED
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvidenceEdge(BaseContract):
    """Directed causal edge in the evidence graph."""
    edge_id: str
    source_id: str
    target_id: str
    relationship: str  # TRIGGERED, CAUSED, RESPONDED_WITH, CAPTURED, PROVES, VERIFIES, DERIVED_FROM
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvidenceGraph(BaseContract):
    """
    Causal DAG formalizing evidence provenance, interaction consequences,
    and assertion lineage.
    """
    run_id: str = ""
    test_id: str = ""
    nodes: Dict[str, EvidenceNode] = field(default_factory=dict)
    edges: List[EvidenceEdge] = field(default_factory=list)

    def add_node(self, node: EvidenceNode) -> None:
        self.nodes[node.node_id] = node

    def add_edge(self, source_id: str, target_id: str, relationship: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        e_id = f"e_{source_id}_{target_id}"
        self.edges.append(EvidenceEdge(
            edge_id=e_id,
            source_id=source_id,
            target_id=target_id,
            relationship=relationship,
            metadata=metadata or {}
        ))

    @classmethod
    def build_from_bundle(
        cls,
        bundle: EvidenceBundle,
        assertions: List[EvidenceAssertion],
        verdict: str = "PASS"
    ) -> "EvidenceGraph":
        """
        Builds a comprehensive causal DAG from an EvidenceBundle and its evaluated Assertions.
        """
        test_id = getattr(bundle, "test_id", "test")
        run_id = getattr(bundle, "run_id", "")
        graph = cls(run_id=run_id, test_id=test_id)

        prev_node_id: Optional[str] = None

        # 1. Action Nodes (UI Actions)
        action_node_ids = []
        for idx, ui_evt in enumerate(getattr(bundle, "ui_events", [])):
            act_name = getattr(ui_evt, "event_type", "") or getattr(ui_evt, "action", "") or "action"
            target = getattr(ui_evt, "target_selector", "") or getattr(ui_evt, "selector", "") or ""
            n_id = f"act_{idx+1:02d}"
            label = f"{act_name} {target}".strip()
            node = EvidenceNode(
                node_id=n_id,
                node_type="ACTION",
                label=label,
                timestamp_ms=getattr(ui_evt, "duration_ms", 0.0),
                status=getattr(ui_evt, "status", "OK"),
                data={"selector": target, "action": act_name}
            )
            graph.add_node(node)
            action_node_ids.append(n_id)

            if prev_node_id:
                graph.add_edge(prev_node_id, n_id, "TRIGGERED")
            prev_node_id = n_id

        # If no UI events, create a root Action node from test endpoint
        if not action_node_ids:
            root_id = "act_01"
            graph.add_node(EvidenceNode(
                node_id=root_id,
                node_type="ACTION",
                label=f"execute {bundle.target_url or test_id}",
                status="OK"
            ))
            action_node_ids.append(root_id)
            prev_node_id = root_id

        # 2. DOM Events (Routes, Elements)
        dom_node_ids = []
        for idx, dom_ev in enumerate(getattr(bundle, "dom_evidence", [])):
            d_id = f"dom_{idx+1:02d}"
            node = EvidenceNode(
                node_id=d_id,
                node_type="DOM_EVENT",
                label=f"DOM: {dom_ev.selector} ({'visible' if dom_ev.visible else 'hidden'})",
                evidence_id=dom_ev.evidence_id,
                status="OK" if dom_ev.visible else "FAIL",
                data={"selector": dom_ev.selector, "visible": dom_ev.visible}
            )
            graph.add_node(node)
            dom_node_ids.append(d_id)
            if action_node_ids:
                # Link each DOM observation to the corresponding or latest action
                src_act = action_node_ids[min(idx, len(action_node_ids) - 1)]
                graph.add_edge(src_act, d_id, "CAUSED")

        # 3. Network Request & Response Nodes
        req_node_ids = []
        resp_node_ids = []
        for idx, net_ev in enumerate(getattr(bundle, "network_evidence", [])):
            if net_ev.direction in ("REQUEST", "DISPATCHED"):
                req_id = f"req_{idx+1:02d}"
                graph.add_node(EvidenceNode(
                    node_id=req_id,
                    node_type="REQUEST",
                    label=f"{net_ev.method} {net_ev.path or net_ev.url}",
                    evidence_id=net_ev.evidence_id,
                    status="DISPATCHED",
                    data={"url": net_ev.url, "method": net_ev.method}
                ))
                req_node_ids.append(req_id)
                # Link from preceding action or DOM event
                src = dom_node_ids[-1] if dom_node_ids else (action_node_ids[-1] if action_node_ids else None)
                if src:
                    graph.add_edge(src, req_id, "TRIGGERED")
            elif net_ev.direction in ("RESPONSE", "RECEIVED"):
                resp_id = f"resp_{idx+1:02d}"
                graph.add_node(EvidenceNode(
                    node_id=resp_id,
                    node_type="RESPONSE",
                    label=f"HTTP {net_ev.status_code or 200} ({net_ev.path or net_ev.url})",
                    evidence_id=net_ev.evidence_id,
                    status="OK" if (net_ev.status_code or 200) < 400 else "ERROR",
                    data={"status_code": net_ev.status_code, "latency_ms": net_ev.latency_ms}
                ))
                resp_node_ids.append(resp_id)
                # Link from corresponding request if available
                if req_node_ids:
                    graph.add_edge(req_node_ids[-1], resp_id, "RESPONDED_WITH")

        # 4. Screenshot Nodes (Visual proof)
        shot_node_ids = []
        for idx, shot_ev in enumerate(getattr(bundle, "screenshot_evidence", [])):
            s_id = f"shot_{idx+1:02d}"
            import os
            base_f = os.path.basename(shot_ev.file_path)
            graph.add_node(EvidenceNode(
                node_id=s_id,
                node_type="SCREENSHOT",
                label=f"Visual: {base_f}",
                evidence_id=shot_ev.evidence_id,
                status="OK",
                data={"path": shot_ev.file_path, "size": shot_ev.byte_size}
            ))
            shot_node_ids.append(s_id)
            # Link from action or state
            src = dom_node_ids[-1] if dom_node_ids else (action_node_ids[-1] if action_node_ids else None)
            if src:
                graph.add_edge(src, s_id, "CAPTURED")

        # 5. Assertion Nodes
        assertion_node_ids = []
        for idx, ass in enumerate(assertions):
            ass_id = f"ass_{idx+1:02d}"
            is_pass = ass.verdict == AssertionVerdict.PASS
            graph.add_node(EvidenceNode(
                node_id=ass_id,
                node_type="ASSERTION",
                label=f"ASSERT: {ass.claim[:45]}...",
                status="PASS" if is_pass else "FAIL",
                data={
                    "assertion_id": ass.assertion_id,
                    "claim": ass.claim,
                    "verdict": ass.verdict.value,
                    "confidence": ass.confidence.value,
                    "rationale": ass.rationale
                }
            ))
            assertion_node_ids.append(ass_id)

            # Link evidence refs to assertion node
            linked = False
            for ref in ass.evidence_refs:
                for n_id, n_obj in graph.nodes.items():
                    if n_obj.evidence_id == ref or ref in n_id:
                        graph.add_edge(n_id, ass_id, "PROVES")
                        linked = True
            if not linked:
                # Link from relevant layer nodes by default
                if ass.layer == "DOM" and dom_node_ids:
                    graph.add_edge(dom_node_ids[-1], ass_id, "VERIFIES")
                elif ass.layer == "NETWORK" and resp_node_ids:
                    graph.add_edge(resp_node_ids[-1], ass_id, "VERIFIES")
                elif ass.layer == "VISUAL" and shot_node_ids:
                    graph.add_edge(shot_node_ids[-1], ass_id, "VERIFIES")
                elif action_node_ids:
                    graph.add_edge(action_node_ids[-1], ass_id, "VERIFIES")

        # 6. Verdict Node (Root of verification)
        verdict_id = "verdict_final"
        graph.add_node(EvidenceNode(
            node_id=verdict_id,
            node_type="VERDICT",
            label=f"VERDICT: {verdict}",
            status=verdict,
            data={"verdict": verdict, "assertion_count": len(assertions)}
        ))

        # Link all assertions to the final verdict
        for ass_id in assertion_node_ids:
            graph.add_edge(ass_id, verdict_id, "DETERMINES")

        bundle.evidence_graph = graph
        return graph

    def get_lineage(self, target_node_id: str = "verdict_final") -> List[EvidenceNode]:
        """
        Extracts the causal upstream lineage for a node using reverse graph traversal.
        Answers: 'Why did AIQA decide this passed / failed?'
        """
        lineage: List[EvidenceNode] = []
        visited: Set[str] = set()
        queue = [target_node_id]

        # Reverse adjacency map
        incoming: Dict[str, List[str]] = {}
        for edge in self.edges:
            incoming.setdefault(edge.target_id, []).append(edge.source_id)

        while queue:
            curr = queue.pop(0)
            if curr in visited:
                continue
            visited.add(curr)
            if curr in self.nodes:
                lineage.append(self.nodes[curr])
            for parent_id in incoming.get(curr, []):
                if parent_id not in visited:
                    queue.append(parent_id)

        return lineage

    def format_ascii_lineage(self) -> str:
        """
        Renders a clean human-readable ASCII causal lineage representation.
        """
        lines = [
            f"Evidence Lineage Graph ({len(self.nodes)} nodes, {len(self.edges)} causal edges):",
            "-" * 80
        ]

        # Group by node type
        actions = [n for n in self.nodes.values() if n.node_type == "ACTION"]
        doms = [n for n in self.nodes.values() if n.node_type == "DOM_EVENT"]
        nets = [n for n in self.nodes.values() if n.node_type in ("REQUEST", "RESPONSE")]
        shots = [n for n in self.nodes.values() if n.node_type == "SCREENSHOT"]
        asserts = [n for n in self.nodes.values() if n.node_type == "ASSERTION"]
        verdicts = [n for n in self.nodes.values() if n.node_type == "VERDICT"]

        if actions:
            lines.append("  [1. USER / RUNNER ACTIONS]")
            for a in actions:
                lines.append(f"     ▶ {a.label}")

        if doms:
            lines.append("        │")
            lines.append("        ▼")
            lines.append("  [2. OBSERVED DOM MUTATIONS]")
            for d in doms[:3]:
                lines.append(f"     • {d.label}")
            if len(doms) > 3:
                lines.append(f"     • ... ({len(doms)-3} additional DOM events)")

        if nets or shots:
            lines.append("        │")
            lines.append("        ├────────────────────────┐")
            lines.append("        ▼                        ▼")
            lines.append("  [3A. WIRE TELEMETRY]      [3B. VISUAL FRAMES]")
            for net in nets[:3]:
                lines.append(f"     • {net.label}")
            for shot in shots[:1]:
                lines.append(f"                               • {shot.label}")
            lines.append("        │                        │")
            lines.append("        └───────────┬────────────┘")
            lines.append("                    ▼")

        if asserts:
            lines.append("  [4. DETERMINISTIC ASSERTIONS]")
            for ass in asserts:
                icon = "✓" if ass.status == "PASS" else "❌"
                lines.append(f"     [{icon}] {ass.label}")

        if verdicts:
            lines.append("                    │")
            lines.append("                    ▼")
            lines.append(f"  [5. FINAL VERDICT: {verdicts[0].status}]")

        lines.append("-" * 80)
        return "\n".join(lines)

    def to_mermaid(self) -> str:
        """Renders GitHub Flavored Markdown compatible Mermaid graph."""
        lines = ["```mermaid", "graph TD"]
        for n_id, n in self.nodes.items():
            safe_label = n.label.replace('"', "'")
            lines.append(f'    {n_id}["{safe_label}"]')
        for e in self.edges:
            rel = f"|{e.relationship}|" if e.relationship else ""
            lines.append(f"    {e.source_id} -->{rel} {e.target_id}")
        lines.append("```")
        return "\n".join(lines)
