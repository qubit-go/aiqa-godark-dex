"""
UI Testing Agent for AIQA.
State-aware UI testing agent.
Understands state machines, path mutations (Back/Forward, multi-refresh mid-flight, layout density switching),
modal focus trapping, and responsive viewport degradation.
"""

from typing import List, Dict, Any
from aiqa.src.knowledge.models import ModuleProfile, TestCase, RiskSeverity


class UIAgent:
    """Generates state-aware UI test hypotheses with path mutations and layout stress."""

    def __init__(self, profile: ModuleProfile):
        self.profile = profile

    def generate_hypotheses(self, limit: int = 6) -> List[TestCase]:
        """Generates state-aware UI workflow hypotheses."""
        tests = []
        mod_id = self.profile.module_id

        # 1. State Path Mutation: Draft -> Back -> Forward -> Submit
        tests.append(TestCase(
            id=f"UI-{mod_id.upper()}-PATH-001",
            module_id=mod_id,
            category="path_mutation_history",
            hypothesis="User fills order draft, clicks browser Back to home, then Forward to trade, and submits.",
            source=["M6-B2", "Trade Panel draft persistence"],
            mutations=["browser_back_forward_navigation"],
            execution_type="ui",
            parameters={
                "steps": [
                    {"action": "navigate", "route": "/trade"},
                    {"action": "fill_input", "target": "input_size", "value": "1.5"},
                    {"action": "browser_back"},
                    {"action": "browser_forward"},
                    {"action": "click", "target": "btn_buy"}
                ]
            },
            expected_behavior="Order draft either preserved or cleanly reset; submission submits exact current visible inputs without stale ghost values.",
            risk=RiskSeverity.HIGH.value,
            generated_by="ui_agent"
        ))

        # 2. Layout Density Switching Mid-Order (Pro <-> Balanced <-> Basic)
        tests.append(TestCase(
            id=f"UI-{mod_id.upper()}-LAYOUT-002",
            module_id=mod_id,
            category="layout_mode_switch",
            hypothesis="User inputs limit price and size in Pro mode, switches to Basic mode, then Balanced mode.",
            source=["M6 Flow A", "M6 Flow B", "localStorage layout key"],
            mutations=["layout_mode_cycling"],
            execution_type="ui",
            parameters={
                "modes": ["Pro", "Basic", "Balanced"],
                "initial_values": {"symbol": "ETH-PERP", "size": "2.0", "price": "3500.0"}
            },
            expected_behavior="Mode transitions smoothly; localStorage persists 'balanced' or selected mode; trade values don't leak or corrupt.",
            risk=RiskSeverity.MEDIUM.value,
            generated_by="ui_agent"
        ))

        # 3. Responsive Viewport Stress (Desktop 1440px -> Tablet 768px -> Mobile 375px)
        tests.append(TestCase(
            id=f"UI-{mod_id.upper()}-VIEWPORT-003",
            module_id=mod_id,
            category="responsive_degradation",
            hypothesis="Narrowing viewport from 1440px to 375px while deposit/withdrawal modal is open.",
            source=["M6 Flow C", "M6-C2", "M3-G1"],
            mutations=["viewport_resizing_375px"],
            execution_type="ui",
            parameters={
                "viewports": [1440, 1024, 768, 375],
                "target_surface": "deposit_or_trade_modal"
            },
            expected_behavior="Primary CTA Confirm button remains reachable; no horizontal overflow clipping; no element collisions.",
            risk=RiskSeverity.MEDIUM.value,
            generated_by="ui_agent"
        ))

        # 4. Modal Accessibility and Focus Trapping
        tests.append(TestCase(
            id=f"UI-{mod_id.upper()}-MODAL-004",
            module_id=mod_id,
            category="modal_integrity",
            hypothesis="Opening modal (Settings / Card / Deposit), cycling Tab keys, and verifying focus trap + single close control.",
            source=["M6-E6", "M7-H1", "Modal accessibility"],
            mutations=["keyboard_tab_cycling", "escape_key_dismissal"],
            execution_type="ui",
            parameters={"actions": ["open_modal", "tab_cycle", "press_escape"]},
            expected_behavior="Focus trapped within modal; background dimmed; Esc closes modal; exactly one close button; CTA disables upon click.",
            risk=RiskSeverity.LOW.value,
            generated_by="ui_agent"
        ))

        return tests[:limit]
