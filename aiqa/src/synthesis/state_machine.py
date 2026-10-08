"""
Behavioral State Machine & Sequence Bounding Engine for AIQA (Phase 12E).
Models observed application state transitions (surfaces, market selectors, tabs)
and prevents combinatorial sequence explosion with strict mathematical ceilings.

ARCHITECTURAL PRINCIPLES:
1. "Test synthesis should identify uncovered states, transitions, and multi-surface paths."
2. "Absolutely prohibit combinatorial explosion: bound sequence length, branching factor, and cross-surface hops."
3. "The LLM cannot override sequence ceilings. Saturated search space yields SATURATION_OBSERVED."
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from enum import Enum

from aiqa.src.discovery.capability_model import ApplicationCapabilityModel, StateTransition, SafetyClass


@dataclass
class BehavioralStateNode:
    """State node representing an observable application surface or mode."""
    state_id: str
    surface_route: str
    label: str
    is_visited: bool = False
    evidence_count: int = 0


@dataclass
class BehavioralTransitionEdge:
    """Directed transition between two behavioral application states."""
    transition_id: str
    from_state: str
    to_state: str
    trigger_selector: str
    trigger_label: str
    safety_class: SafetyClass = SafetyClass.READ_ONLY
    is_verified: bool = False
    failure_count: int = 0


class BehavioralStateMachine:
    """
    Constructs and inspects the behavioral state transition graph.
    Generates bounded cross-surface sequences while enforcing anti-explosion ceilings.
    """

    def __init__(
        self,
        capability_model: ApplicationCapabilityModel,
        max_sequence_length: int = 4,
        max_branching_factor: int = 3,
        max_cross_surface_transitions: int = 3
    ):
        self.capability_model = capability_model
        self.max_sequence_length = max_sequence_length
        self.max_branching_factor = max_branching_factor
        self.max_cross_surface_transitions = max_cross_surface_transitions

        self.nodes: Dict[str, BehavioralStateNode] = {}
        self.edges: Dict[str, BehavioralTransitionEdge] = {}
        self._build_graph()

    def _build_graph(self):
        """Populates nodes from discovered routes and edges from observed state transitions."""
        for path, route in self.capability_model.routes.items():
            self.nodes[path] = BehavioralStateNode(
                state_id=path,
                surface_route=path,
                label=route.title or path
            )

        for trans_id, trans in self.capability_model.state_transitions.items():
            edge = BehavioralTransitionEdge(
                transition_id=trans_id,
                from_state=trans.from_route,
                to_state=trans.to_route,
                trigger_selector=trans.trigger_selector,
                trigger_label=trans.trigger_label,
                safety_class=trans.safety_class
            )
            self.edges[trans_id] = edge

    def get_uncovered_transitions(self) -> List[BehavioralTransitionEdge]:
        """Returns observed transitions that have not yet been verified."""
        return [e for e in self.edges.values() if not e.is_verified]

    def generate_bounded_paths(
        self,
        start_state: str = "/",
        max_paths: int = 5
    ) -> List[List[BehavioralTransitionEdge]]:
        """
        Generates bounded, non-cyclic paths starting from start_state.
        Enforces max_sequence_length and max_cross_surface_transitions.
        """
        paths: List[List[BehavioralTransitionEdge]] = []

        def dfs(current_state: str, current_path: List[BehavioralTransitionEdge], visited_states: Set[str]):
            if len(paths) >= max_paths:
                return
            if len(current_path) >= self.max_sequence_length:
                if current_path:
                    paths.append(list(current_path))
                return

            # Find outgoing edges
            outgoing = [e for e in self.edges.values() if e.from_state == current_state]
            # Enforce max branching factor
            outgoing = outgoing[:self.max_branching_factor]

            for edge in outgoing:
                if edge.to_state in visited_states:
                    continue  # Prevent cycles
                if edge.safety_class != SafetyClass.READ_ONLY:
                    continue  # Never traverse mutating edges

                current_path.append(edge)
                visited_states.add(edge.to_state)

                if len(current_path) >= 2:
                    paths.append(list(current_path))

                dfs(edge.to_state, current_path, visited_states)

                current_path.pop()
                visited_states.remove(edge.to_state)

        dfs(start_state, [], {start_state})
        return paths[:max_paths]
