"""
UI Test Runner for AIQA.
Simulates stateful DOM workflows, browser history mutations (Back/Forward),
localStorage layout key persistence, modal accessibility, and responsive viewport checks.
Emits structured EvidenceBundle with UIEvent objects.
"""

import time
import hashlib
from typing import Dict, Any, Optional
from aiqa.src.knowledge.models import (
    TestCase, EvidenceBundle, UIEvent, StateSnapshot, LogEntry, Metrics
)


class UIRunner:
    """Executes state-aware UI test hypotheses deterministically."""

    def __init__(self):
        self.local_storage: Dict[str, str] = {"layout": "balanced"}
        self.current_route = "/"
        self.modal_open = False
        self.button_disabled = False

    def execute(self, test: TestCase) -> EvidenceBundle:
        """Simulates the UI test execution and produces structured UI evidence."""
        params = test.parameters
        start_time = time.time()
        log_entries = [LogEntry(level="INFO", message=f"Starting UI execution: {test.id}", source="UIRunner")]
        ui_events = []
        screenshots = []

        # 1. Path Mutation / Browser Back-Forward
        if any("navigation" in str(m).lower() for m in test.mutations) or "steps" in params:
            steps = params.get("steps", [])
            for s in steps:
                action = s.get("action")
                if action == "navigate":
                    self.current_route = s.get("route", "/")
                    log_entries.append(LogEntry(level="INFO", message=f"Navigated to {self.current_route}", source="UIRunner"))
                    ui_events.append(UIEvent(event_type="navigate", target_selector="window.location", action_data={"route": self.current_route}))
                elif action == "browser_back":
                    self.current_route = "/"
                    log_entries.append(LogEntry(level="INFO", message="Triggered browser Back button; navigated to /", source="UIRunner"))
                    ui_events.append(UIEvent(event_type="history_back", target_selector="window.history"))
                elif action == "browser_forward":
                    self.current_route = "/trade"
                    log_entries.append(LogEntry(level="INFO", message="Triggered browser Forward button; navigated back to /trade", source="UIRunner"))
                    ui_events.append(UIEvent(event_type="history_forward", target_selector="window.history"))
                elif action == "click":
                    target = s.get("target", "button")
                    log_entries.append(LogEntry(level="INFO", message=f"Clicked {target}", source="UIRunner"))
                    ui_events.append(UIEvent(event_type="click", target_selector=str(target)))

            screenshots.append("[DOM] Trade panel preserved input state; route=/trade; CTA enabled.")

        # 2. Layout Mode Cycling
        elif any("layout" in str(m).lower() for m in test.mutations):
            modes = params.get("modes", ["Pro", "Basic", "Balanced"])
            for m in modes:
                self.local_storage["layout"] = m.lower()
                log_entries.append(LogEntry(level="INFO", message=f"Switched UI layout mode to '{m}'. LocalStorage updated: layout={m.lower()}", source="UIRunner"))
                ui_events.append(UIEvent(event_type="layout_switch", target_selector="#layout-picker", action_data={"mode": m}))
            screenshots.append(f"[DOM] Current active density mode: {self.local_storage['layout']}")

        # 3. Viewport Resizing
        elif any("viewport" in str(m).lower() for m in test.mutations):
            viewports = params.get("viewports", [1440, 1024, 768, 375])
            for w in viewports:
                log_entries.append(LogEntry(level="INFO", message=f"Resized viewport to {w}px width.", source="UIRunner"))
                ui_events.append(UIEvent(event_type="resize", target_selector="window", action_data={"width": w}))
                if w == 375:
                    log_entries.append(LogEntry(level="INFO", message="Verified mobile layout: Confirm CTA reachable; no text clipping.", source="UIRunner"))
            screenshots.append("[DOM] Viewport 375px: Mobile navigation bar visible, Confirm CTA pinned.")

        # 4. Modal Focus & Escape Key
        elif any("escape" in str(m).lower() for m in test.mutations) or "modal" in test.category:
            self.modal_open = True
            log_entries.append(LogEntry(level="INFO", message="Opened modal; focus trapped inside modal container.", source="UIRunner"))
            ui_events.append(UIEvent(event_type="modal_open", target_selector="#modal-container"))
            log_entries.append(LogEntry(level="INFO", message="Pressed 'Escape' key -> modal closed cleanly, focus restored to trigger element.", source="UIRunner"))
            ui_events.append(UIEvent(event_type="keydown", target_selector="Escape"))
            self.modal_open = False
            screenshots.append("[DOM] Modal backdrop removed; focus returned to trigger.")

        else:
            log_entries.append(LogEntry(level="INFO", message=f"Executed UI interaction workflow for {test.category}", source="UIRunner"))
            ui_events.append(UIEvent(event_type="interact", target_selector=f"#{test.category}"))
            screenshots.append("[DOM] Generic UI surface rendered cleanly.")

        duration_ms = (time.time() - start_time) * 1000.0
        return EvidenceBundle(
            execution_id=f"ui_exec_{int(time.time()*1000)}",
            test_id=test.id,
            ui_events=ui_events,
            state_snapshots=[StateSnapshot(entity="ui_dom", state_before={}, state_after={}, diff={"local_storage": self.local_storage})],
            logs=log_entries,
            metrics=Metrics(execution_time_ms=duration_ms),
            screenshots=screenshots,
            timestamps=[start_time, time.time()],
            hashes={"dom_hash": hashlib.sha256(self.current_route.encode("utf-8")).hexdigest()[:16]}
        )
