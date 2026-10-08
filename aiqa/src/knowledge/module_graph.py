"""
QA Knowledge Graph for AIQA.
The central heart of AIQA modeling:
- Modules
- Features
- APIs (endpoints, methods, auth, inputs, outputs, invariants)
- UI Surfaces
- Workflows
- States & State Transitions
- Data Entities
- First-Class Invariants
- Cross-module Dependencies
- Existing Tests & Historical Risks
"""

from typing import Dict, List, Set, Any, Optional
from aiqa.src.knowledge.models import ModuleProfile, StateTransition, APIContract, Invariant, Workflow


class ModuleGraph:
    """Canonical directed Knowledge Graph connecting application architecture with test provenance."""

    def __init__(self, profiles: Dict[str, ModuleProfile]):
        self.profiles = profiles
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: List[Dict[str, Any]] = []
        self._build_graph()

    def _build_graph(self):
        """Constructs the nodes and edges from discovered module profiles."""
        for mod_id, profile in self.profiles.items():
            # 1. Module Node
            self.nodes[mod_id] = {
                "type": "module",
                "label": profile.name,
                "data": profile
            }

            # 2. Dependency Edges
            for dep in profile.dependencies:
                self.edges.append({
                    "from": mod_id,
                    "to": dep,
                    "relationship": "DEPENDS_ON"
                })

            # 3. Feature Nodes & Edges
            for feat in profile.features:
                node_id = f"feat_{feat.feature_id}"
                self.nodes[node_id] = {
                    "type": "feature",
                    "label": feat.name,
                    "data": feat
                }
                self.edges.append({"from": mod_id, "to": node_id, "relationship": "CONTAINS_FEATURE"})

            # 4. API Nodes & Edges
            for api in profile.apis:
                node_id = f"api_{api.method}_{api.endpoint}"
                self.nodes[node_id] = {
                    "type": "api",
                    "label": f"{api.method} {api.endpoint}",
                    "data": api
                }
                self.edges.append({"from": mod_id, "to": node_id, "relationship": "EXPOSES_API"})

                # API Invariant Edges
                for inv_id in api.invariants:
                    self.edges.append({"from": node_id, "to": f"inv_{inv_id}", "relationship": "GOVERNED_BY_INVARIANT"})

            # 5. UI Surfaces
            for ui in profile.ui_surfaces:
                node_id = f"ui_{ui.surface_id}"
                self.nodes[node_id] = {
                    "type": "ui_surface",
                    "label": ui.name,
                    "data": ui
                }
                self.edges.append({"from": mod_id, "to": node_id, "relationship": "EXPOSES_UI"})

            # 6. Workflows
            for wf in profile.workflows:
                node_id = f"wf_{wf.workflow_id}"
                self.nodes[node_id] = {
                    "type": "workflow",
                    "label": wf.name,
                    "data": wf
                }
                self.edges.append({"from": mod_id, "to": node_id, "relationship": "SUPPORTS_WORKFLOW"})

            # 7. State Transitions
            for st in profile.state_transitions:
                st_id = f"trans_{st.transition_id}"
                self.nodes[st_id] = {
                    "type": "state_transition",
                    "label": f"{st.from_state} -> {st.to_state} ({st.trigger})",
                    "data": st
                }
                self.edges.append({"from": mod_id, "to": st_id, "relationship": "EXECUTES_TRANSITION"})

            # 8. Data Entities
            for ent in profile.data_entities:
                ent_id = f"entity_{ent.name}"
                self.nodes[ent_id] = {
                    "type": "data_entity",
                    "label": ent.name,
                    "data": ent
                }
                self.edges.append({"from": mod_id, "to": ent_id, "relationship": "MANAGES_ENTITY"})

            # 9. First-Class Invariants
            for inv in profile.invariants:
                inv_id = f"inv_{inv.id}"
                self.nodes[inv_id] = {
                    "type": "invariant",
                    "label": f"[{inv.id}] {inv.description}",
                    "data": inv
                }
                self.edges.append({"from": mod_id, "to": inv_id, "relationship": "ENFORCES_INVARIANT"})

    def get_module(self, module_id: str) -> Optional[ModuleProfile]:
        """Returns the profile for a given module ID."""
        return self.profiles.get(module_id)

    def get_invariants(self, module_id: Optional[str] = None) -> List[Invariant]:
        """Returns invariants for a module or across the entire graph."""
        invariants = []
        if module_id and module_id in self.profiles:
            return self.profiles[module_id].invariants

        for p in self.profiles.values():
            invariants.extend(p.invariants)
        return invariants

    def get_workflows(self, module_id: Optional[str] = None) -> List[Workflow]:
        """Returns workflows for a module or across the graph."""
        if module_id and module_id in self.profiles:
            return self.profiles[module_id].workflows
        wfs = []
        for p in self.profiles.values():
            wfs.extend(p.workflows)
        return wfs

    def get_provenance_context(self, module_id: str, endpoint: str = "", workflow_id: str = "") -> Dict[str, Any]:
        """Resolves application provenance for test execution."""
        profile = self.get_module(module_id)
        if not profile:
            return {}

        matching_api = None
        if endpoint:
            for api in profile.apis:
                if api.endpoint == endpoint:
                    matching_api = api
                    break

        matching_wf = None
        if workflow_id:
            for wf in profile.workflows:
                if wf.workflow_id == workflow_id or workflow_id.lower() in wf.name.lower():
                    matching_wf = wf
                    break

        invariants = [inv.id for inv in profile.invariants]
        entities = [ent.name for ent in profile.data_entities]

        return {
            "module_id": module_id,
            "module_name": profile.name,
            "api": matching_api.endpoint if matching_api else None,
            "workflow": matching_wf.name if matching_wf else "default",
            "invariants": invariants,
            "entities": entities,
            "dependencies": profile.dependencies
        }

    def get_downstream_dependents(self, module_id: str) -> List[str]:
        """Finds all modules that depend on this module (blast radius)."""
        dependents = []
        for mod_id, profile in self.profiles.items():
            if module_id in profile.dependencies:
                dependents.append(mod_id)
        return dependents

    def get_upstream_dependencies(self, module_id: str) -> List[str]:
        """Finds all modules that this module depends on."""
        profile = self.profiles.get(module_id)
        return profile.dependencies if profile else []

    def get_attack_surface(self, module_id: str) -> Dict[str, Any]:
        """Computes the attack surface for a module."""
        profile = self.profiles.get(module_id)
        if not profile:
            return {}

        apis = profile.apis
        surfaces = profile.ui_surfaces
        idor_apis = [api.endpoint for api in apis if api.idor_risk]
        unauthenticated_apis = [api.endpoint for api in apis if not api.auth_required]
        total_parameters = sum(len(api.parameters) for api in apis)

        return {
            "module_id": module_id,
            "total_apis": len(apis),
            "unauthenticated_endpoints": unauthenticated_apis,
            "idor_sensitive_endpoints": idor_apis,
            "input_parameter_count": total_parameters,
            "interactive_ui_surfaces": len(surfaces),
            "invariants_count": len(profile.invariants),
            "attack_surface_score": profile.risk_profile.attack_surface
        }

    def export_mermaid(self) -> str:
        """Exports the module dependency and workflow graph as Mermaid."""
        lines = ["flowchart TD"]
        for mod_id, profile in self.profiles.items():
            clean_name = profile.name.replace('"', '')
            lines.append(f'    {mod_id}["{clean_name}"]')

        for edge in self.edges:
            if edge["relationship"] == "DEPENDS_ON":
                lines.append(f'    {edge["from"]} -->|depends on| {edge["to"]}')

        return "\n".join(lines)
