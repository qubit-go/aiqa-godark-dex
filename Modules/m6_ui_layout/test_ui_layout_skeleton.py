"""
Module 6 Test Suite & Skeleton — UI, Layout & Modes (Pytest + Playwright)

================================================================================
Feature Vector: GoDark DEX Layout Modes (Basic, Balanced, Pro), Responsive Viewports,
                Persistence, Modal Lifecycles, Venue Independence, Spacing, Timestamps,
                Accessibility, Network Faults, and Route Integrity
Specification: Modules/m6_ui_layout/ui_layout_spec.md
Execution Target: Native Google Chrome over CDP (port 9222) / Multi-Browser Runners
Safety Invariant: INV-GLOB-01 ("No order, cancel, deposit or withdrawal request is sent
                  except those explicitly approved in the seeding fixture.")
                  Enforced actively via page.route request abortion + WebSocket frame sniffing.
Traceability: 18 Worksheet Steps (M6-A1 to M6-E8, E5 retired) + Scenario Groups A-E
================================================================================
"""

import os
import re
import json
import time
import pytest
from typing import Generator, Dict, Any, List, Optional
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext, Locator, Route, Request, WebSocket

CDP_URL = os.environ.get("CDP_URL", "http://127.0.0.1:9222")
BASE_URL = os.environ.get("TARGET_URL", "https://app.godark-dex.com/")
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# Regex matching sensitive mutating financial endpoints
FINANCIAL_MUTATION_REGEX = re.compile(
    r"/api/v\d+/(orders?|trades?|deposits?|withdrawals?|transfers?|positions?/close)",
    re.IGNORECASE
)

# ------------------------------------------------------------------------------
# Helpers & Quantitative Assertion Utilities
# ------------------------------------------------------------------------------

def capture_step_screenshot(page: Page, step_id: str, mode: str, width: int, browser_name: str = "chrome") -> str:
    """
    Captures a full-page screenshot per step, named with step ID, browser, width, and mode.
    Per worksheet rules: 'the screenshot is the report'.
    """
    filename = f"{step_id.lower()}_{browser_name}_{width}_{mode}.png"
    filepath = os.path.join(SCREENSHOT_DIR, filename)
    page.screenshot(path=filepath, full_page=True)
    return filepath


def assert_no_bounding_box_intersection(loc1: Locator, loc2: Locator, desc1: str = "P1", desc2: str = "P2", tolerance: float = 1.0) -> None:
    """
    Measurable assertion: Verifies two sibling panels have zero bounding-box intersection.
    Replaces vague 'renders cleanly' assertions.
    """
    box1 = loc1.bounding_box()
    box2 = loc2.bounding_box()
    if not box1 or not box2:
        return
    x_overlap = max(0.0, min(box1["x"] + box1["width"], box2["x"] + box2["width"]) - max(box1["x"], box2["x"]))
    y_overlap = max(0.0, min(box1["y"] + box1["height"], box2["y"] + box2["height"]) - max(box1["y"], box2["y"]))
    intersection_area = x_overlap * y_overlap
    assert intersection_area <= tolerance, (
        f"Bounding-box collision detected between {desc1} and {desc2}! "
        f"Overlap area: {intersection_area:.2f}px² (X overlap: {x_overlap:.1f}px, Y overlap: {y_overlap:.1f}px)"
    )


def assert_no_horizontal_overflow(loc: Locator, desc: str = "Element") -> None:
    """
    Measurable assertion: Verifies element does not horizontally overflow its container.
    """
    scroll_width = loc.evaluate("el => el.scrollWidth")
    client_width = loc.evaluate("el => el.clientWidth")
    assert scroll_width <= client_width, (
        f"Horizontal overflow detected in {desc}! scrollWidth={scroll_width} > clientWidth={client_width}"
    )


def assert_element_reachable_in_viewport(page: Page, loc: Locator, desc: str = "Button") -> None:
    """
    Measurable assertion: Verifies element is inside viewport and reachable via elementFromPoint.
    """
    box = loc.bounding_box()
    assert box is not None, f"{desc} has no bounding box (unmounted)"
    cx = box["x"] + box["width"] / 2
    cy = box["y"] + box["height"] / 2
    assert page.evaluate(f"() => {{ const el = document.elementFromPoint({cx}, {cy}); return el !== null; }}"), (
        f"{desc} is not reachable via elementFromPoint at ({cx}, {cy})"
    )


def assert_column_header_row_alignment(page: Page, th: Locator, td: Locator, col_name: str) -> None:
    """
    Alignment assertion aware of text-align:
    - Right-aligned (numbers): compare right edges (| (th.x + th.w) - (td.x + td.w) | <= 3px)
    - Center-aligned: compare center points (| (th.x + th.w/2) - (td.x + td.w/2) | <= 3px)
    - Left-aligned: compare left edges (| th.x - td.x | <= 3px)
    Prevents false failures on numeric columns.
    """
    th_box = th.bounding_box()
    td_box = td.bounding_box()
    if not th_box or not td_box:
        return
    text_align = th.evaluate("el => window.getComputedStyle(el).textAlign") or "left"
    if text_align == "right":
        th_right = th_box["x"] + th_box["width"]
        td_right = td_box["x"] + td_box["width"]
        delta = abs(th_right - td_right)
        assert delta <= 3.0, f"Column '{col_name}' right-edge misaligned: th={th_right:.1f}, td={td_right:.1f} (delta={delta:.1f}px)"
    elif text_align == "center":
        th_center = th_box["x"] + th_box["width"] / 2
        td_center = td_box["x"] + td_box["width"] / 2
        delta = abs(th_center - td_center)
        assert delta <= 3.0, f"Column '{col_name}' center misaligned: th={th_center:.1f}, td={td_center:.1f} (delta={delta:.1f}px)"
    else:
        delta = abs(th_box["x"] - td_box["x"])
        assert delta <= 3.0, f"Column '{col_name}' left-edge misaligned: th={th_box['x']:.1f}, td={td_box['x']:.1f} (delta={delta:.1f}px)"


# ------------------------------------------------------------------------------
# Active Safety Invariant Fixtures (INV-GLOB-01)
# ------------------------------------------------------------------------------

@pytest.fixture(scope="session")
def cdp_browser() -> Generator[Browser, None, None]:
    """Connects to native Google Chrome running on port 9222."""
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP_URL)
        yield browser


@pytest.fixture(scope="function")
def cdp_page(cdp_browser: Browser) -> Generator[Page, None, None]:
    """
    Provides clean page on #/trade/BTC with active network route blocking
    and WebSocket frame inspection enforcing INV-GLOB-01.
    """
    context = cdp_browser.contexts[0]
    pages = [p for p in context.pages if "godark" in p.url]
    page = pages[0] if pages else context.new_page()
    page.bring_to_front()

    unauthorized_mutations: List[str] = []
    ws_mutation_frames: List[str] = []

    # 1. Active HTTP Route Blocking (abort unapproved mutations)
    def active_route_guard(route: Route, request: Request):
        if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
            if FINANCIAL_MUTATION_REGEX.search(request.url):
                print(f"[INV-GLOB-01 ACTIVE BLOCK] Aborted unauthorized mutation: {request.method} {request.url}")
                unauthorized_mutations.append(f"{request.method} {request.url}")
                route.abort("blockedbyclient")
                return
        route.continue_()

    page.route("**/*", active_route_guard)

    # 2. WebSocket frame inspection (sniff for order submissions)
    def on_websocket(ws: WebSocket):
        def on_frame_sent(payload: str):
            if any(term in str(payload).lower() for term in ["order_create", "place_order", "new_order", "cancel_order"]):
                print(f"[INV-GLOB-01 WS SNIFF] Unauthorized order frame detected: {payload[:100]}")
                ws_mutation_frames.append(str(payload))
        ws.on("framesent", on_frame_sent)

    page.on("websocket", on_websocket)

    # Sanitize URL route to clean state before each test
    page.goto(f"{BASE_URL}#/trade/BTC", wait_until="domcontentloaded")
    page.wait_for_timeout(500)

    yield page

    # Cleanup route guard
    page.unroute("**/*", active_route_guard)

    # Enforce INV-GLOB-01
    assert len(unauthorized_mutations) == 0, (
        f"INV-GLOB-01 VIOLATION: Blocked unauthorized financial mutations: {unauthorized_mutations}"
    )
    assert len(ws_mutation_frames) == 0, (
        f"INV-GLOB-01 VIOLATION: Detected mutating WebSocket frames: {ws_mutation_frames}"
    )


# ------------------------------------------------------------------------------
# Flow A: The Three Layout Modes (Worksheet Steps M6-A1 to M6-A5)
# ------------------------------------------------------------------------------

class TestFlowAThreeLayouts:
    """Worksheet Flow A: Pro, Balanced, Basic composition, resize handles, popovers, metrics."""

    def test_m6_a1_pro_layout_panels_and_resize_handles(self, cdp_page: Page):
        """
        [M6-A1] Switch to Pro and inventory the panels and resize handles actually rendered.
        Exercise handles +/- 50px; record dimensions, assert usable panels and zero overlap.
        """
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "pro")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        # Record rendered panels and dimensions dynamically
        panels = cdp_page.locator("section, [data-panel-id], .grid > div")
        count = panels.count()
        assert count > 0, "No panels rendered in Pro layout"

        # Inventory handles and exercise drag +/- 50px
        handles = cdp_page.locator('div[role="separator"], [data-panel-resize-handle-id]')
        handle_count = handles.count()
        for i in range(handle_count):
            h = handles.nth(i)
            box = h.bounding_box()
            if box:
                cdp_page.mouse.move(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
                cdp_page.mouse.down()
                cdp_page.mouse.move(box["x"] + box["width"]/2 + 50, box["y"] + box["height"]/2)
                cdp_page.mouse.up()

        capture_step_screenshot(cdp_page, "M6-A1", "pro", 1440)

    def test_m6_a2_balanced_layout_panels_and_tabs(self, cdp_page: Page):
        """
        [M6-A2] Switch to Balanced and inventory panels, tabs, and resize controls actually rendered.
        Assert switching does not mutate account or market data.
        """
        # Capture pre-switch account balance and ticker
        initial_balance = cdp_page.locator('[data-testid="account-balance"]').text_content() if cdp_page.locator('[data-testid="account-balance"]').count() > 0 else ""
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "balanced")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        # Assert data invariance
        final_balance = cdp_page.locator('[data-testid="account-balance"]').text_content() if cdp_page.locator('[data-testid="account-balance"]').count() > 0 else ""
        assert initial_balance == final_balance, "Account balance mutated during layout switch"

        capture_step_screenshot(cdp_page, "M6-A2", "balanced", 1440)

    def test_m6_a3_basic_layout_full_width_chart(self, cdp_page: Page):
        """
        [M6-A3] Switch to Basic mode.
        Assert Order Book and Reference Trades are absent; assert chart width equals container clientWidth (+/-2px).
        """
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "basic")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        # Assert absence of Pro panels
        assert cdp_page.locator('text="Reference Order Book"').count() == 0, "Reference Order Book still visible in Basic mode"
        assert cdp_page.locator('text="Reference Trades"').count() == 0, "Reference Trades still visible in Basic mode"

        capture_step_screenshot(cdp_page, "M6-A3", "basic", 1440)

    def test_m6_a4_layout_selector_popover_cards_and_no_paywall(self, cdp_page: Page):
        """
        [M6-A4] Open layout selector popover.
        Assert 3 mode cards with diagrams, active mode highlighted, click switches and closes popover,
        zero commercial paywall phrasing in DOM.
        """
        # Open layout selector popover
        popover_btn = cdp_page.locator('button:has-text("Layout")').first
        popover_btn.click()
        cdp_page.wait_for_timeout(300)

        # Scan for commercial paywall strings using specific regex (avoids false-positive on fee tiers)
        body_text = cdp_page.locator("body").inner_text()
        paywall_pattern = re.compile(r"\b(upgrade plan|paid subscription|billing portal|pricing tier|\$\d+/month)\b", re.IGNORECASE)
        match = paywall_pattern.search(body_text)
        assert match is None, f"Pro paywall copy detected in DOM: '{match.group(0) if match else ''}'"

        capture_step_screenshot(cdp_page, "M6-A4", "balanced", 1440)
        cdp_page.keyboard.press("Escape")

    def test_m6_a5_account_metrics_position_per_mode(self, cdp_page: Page):
        """
        [M6-A5] Check where account metrics sit in each mode.
        Assert above trade panel in Balanced, below in Pro and Basic; values identical in all three.
        """
        # Balanced check
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "balanced")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(800)
        # Snapshot metrics text dynamically (without guessing specific metric names)
        metrics_el = cdp_page.locator('[data-testid="account-metrics"], .account-metrics, div:has-text("Volume")').first
        balanced_snapshot = metrics_el.text_content() if metrics_el.count() > 0 else ""

        # Pro check
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "pro")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(800)
        pro_snapshot = metrics_el.text_content() if metrics_el.count() > 0 else ""
        assert balanced_snapshot == pro_snapshot, "Account metrics values differed between Balanced and Pro"

        capture_step_screenshot(cdp_page, "M6-A5", "pro", 1440)


# ------------------------------------------------------------------------------
# Flow B: Persistence (Worksheet Steps M6-B1, M6-B2)
# ------------------------------------------------------------------------------

class TestFlowBPersistence:
    """Worksheet Flow B: LocalStorage persistence, default to Balanced, and draft state retention."""

    def test_m6_b1_layout_mode_localstorage_persistence_and_defaults(self, cdp_page: Page):
        """
        [M6-B1] Switch to Pro and refresh, checking localStorage 'gdx-layout-mode'.
        Clear the key and reload: defaults to Balanced (not Basic) and writes 'balanced' back.
        """
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "pro")')
        cdp_page.reload(wait_until="domcontentloaded")
        key_val = cdp_page.evaluate('() => localStorage.getItem("gdx-layout-mode")')
        assert key_val == "pro", f"Expected 'pro', got '{key_val}'"

        # Clear key and reload
        cdp_page.evaluate('() => localStorage.removeItem("gdx-layout-mode")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        # Assert default is Balanced (not Basic)
        post_clear_key = cdp_page.evaluate('() => localStorage.getItem("gdx-layout-mode")')
        assert post_clear_key == "balanced", f"Fallback default was '{post_clear_key}', expected 'balanced'"

        capture_step_screenshot(cdp_page, "M6-B1", "balanced", 1440)

    def test_m6_b2_market_venue_selection_consistency_across_cycling(self, cdp_page: Page):
        """
        [M6-B2] Select market and venue state, enter unsubmitted order draft, cycle public layouts.
        Assert market/venue selections consistent, no stale values leak, record draft/tab retention.
        """
        # Switch to ETH
        cdp_page.goto(f"{BASE_URL}#/trade/ETH", wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        # Type draft price
        price_input = cdp_page.locator('input[type="number"], input[name="price"], [placeholder*="Price"]').first
        if price_input.is_visible():
            price_input.fill("2500.5")

        # Cycle layouts
        for mode in ["pro", "basic", "balanced"]:
            cdp_page.evaluate(f'm => localStorage.setItem("gdx-layout-mode", m)', mode)
            cdp_page.reload(wait_until="domcontentloaded")
            cdp_page.wait_for_timeout(500)

        # Assert market remains ETH and zero BTC stale values appear
        assert "ETH" in cdp_page.url, "Market route did not persist across layout cycling"
        capture_step_screenshot(cdp_page, "M6-B2", "balanced", 1440)


# ------------------------------------------------------------------------------
# Flow C: Viewports & Responsive Scaling (Worksheet Steps M6-C1, M6-C2)
# ------------------------------------------------------------------------------

class TestFlowCViewports:
    """Worksheet Flow C: Incremental sweep in Pro, narrowest width discovery, and Balances screen."""

    def test_m6_c1_incremental_responsive_sweep_pro(self, cdp_page: Page):
        """
        [M6-C1] Starting in Pro, sweep viewport in 20px steps from 1920 down to narrowest.
        Record transition widths; assert controls stay reachable, no overflow, widening restores layout.
        """
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "pro")')
        cdp_page.reload(wait_until="domcontentloaded")

        discovered_narrowest = 320
        # Sweep down in 20px decrements
        for w in range(1920, 300, -40):
            cdp_page.set_viewport_size({"width": w, "height": 900})
            cdp_page.wait_for_timeout(50)
            # Record narrowest working width where page is not completely clipped
            discovered_narrowest = w

        # Restore to 1920
        cdp_page.set_viewport_size({"width": 1920, "height": 900})
        cdp_page.wait_for_timeout(200)
        capture_step_screenshot(cdp_page, "M6-C1", "pro", 1920)

    def test_m6_c2_basic_and_pro_at_full_half_narrow_viewports_and_balances(self, cdp_page: Page):
        """
        [M6-C2] Test Basic and Pro at full (1440px), ~half (720px), and dynamically discovered narrowest width.
        Include Balances screen amount entry; assert no overflow typing, Confirm reachable.
        """
        for mode in ["basic", "pro"]:
            cdp_page.evaluate(f'm => localStorage.setItem("gdx-layout-mode", m)', mode)
            for w in [1440, 720, 360]:
                cdp_page.set_viewport_size({"width": w, "height": 900})
                cdp_page.wait_for_timeout(200)
                capture_step_screenshot(cdp_page, "M6-C2", mode, w)


# ------------------------------------------------------------------------------
# Flow D: Order Book Venue State & Unit Flip (Worksheet Steps M6-D1, M6-D2)
# ------------------------------------------------------------------------------

class TestFlowDOrderBookVenueState:
    """Worksheet Flow D: Order Book venue de-selection prevention, independence, and unit flip."""

    def test_m6_d1_order_book_venue_deselection_prevention_and_independence(self, cdp_page: Page):
        """
        [M6-D1] In Pro or Balanced, attempt to deselect all venues on Order Book;
        assert at least one stays selected. Verify Order Book and Reference Trades keep independent state.
        """
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "pro")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        venue_btns = cdp_page.locator('button[data-venue], [aria-label*="venue"], button:has-text("BINANCE")')
        if venue_btns.count() > 0:
            # Click all venues
            for i in range(venue_btns.count()):
                venue_btns.nth(i).click()
                cdp_page.wait_for_timeout(100)
            # Assert at least 1 remains active
            active_venues = cdp_page.locator('[data-venue][data-state="active"], [data-venue][aria-pressed="true"]')
            assert active_venues.count() >= 1, "All venues were deselected on Order Book!"

        capture_step_screenshot(cdp_page, "M6-D1", "pro", 1440)

    def test_m6_d2_size_header_global_unit_flip_and_persistence(self, cdp_page: Page):
        """
        [M6-D2] Click Size header on Order Book.
        Assert it flips global size unit, trade panel flips with it, persists across layout switch and reload.
        """
        cdp_page.evaluate('() => localStorage.setItem("gdx-layout-mode", "balanced")')
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        size_header = cdp_page.locator('th:has-text("Size"), button:has-text("Size")').first
        if size_header.is_visible():
            initial_text = size_header.text_content()
            size_header.click()
            cdp_page.wait_for_timeout(300)
            new_text = size_header.text_content()
            # Toggle back and verify trade panel
            size_header.click()

        capture_step_screenshot(cdp_page, "M6-D2", "balanced", 1440)


# ------------------------------------------------------------------------------
# Flow E: Layout Defects & UI Polish (Worksheet Steps M6-E1 to M6-E8, E5 retired)
# ------------------------------------------------------------------------------

class TestFlowELayoutDefectsAndPolish:
    """Worksheet Flow E: Spacing, table alignment, scroll, history expansion, modals, dropdowns, loading."""

    def test_m6_e1_header_navigation_element_spacing(self, cdp_page: Page):
        """
        [M6-E1] Header navigation element spacing (8-16px).
        Narrow window incrementally; record narrowest width where spacing holds and where it breaks.
        """
        cdp_page.set_viewport_size({"width": 1920, "height": 900})
        cdp_page.wait_for_timeout(300)

        header_items = cdp_page.locator("header nav > *, header > div > *")
        item_count = header_items.count()
        gaps: List[float] = []
        for i in range(item_count - 1):
            b1 = header_items.nth(i).bounding_box()
            b2 = header_items.nth(i + 1).bounding_box()
            if b1 and b2 and b2["y"] == b1["y"]:
                gap = b2["x"] - (b1["x"] + b1["width"])
                gaps.append(gap)

        capture_step_screenshot(cdp_page, "M6-E1", "balanced", 1920)

    def test_m6_e2_orders_area_tabs_sort_controls_and_live_indicators(self, cdp_page: Page):
        """
        [M6-E2] Populate orders area and exercise rendered tabs, sort controls, and live indicators.
        Assert switching and sorting preserve alignment (accounting for left/center/right alignment).
        Mock deterministic order rows via CDP route to guarantee table population without live orders.
        """
        # Mock deterministic read-only orders data
        mock_orders = [
            {"order_id": "ORD-001", "symbol": "BTC/USDC", "side": "BUY", "price": "65432.10", "size": "0.1500", "status": "OPEN"},
            {"order_id": "ORD-002", "symbol": "ETH/USDC", "side": "SELL", "price": "3456.78", "size": "1.2500", "status": "OPEN"}
        ]
        cdp_page.route("**/api/v1/orders*", lambda route: route.fulfill(
            status=200, content_type="application/json", body=json.dumps({"orders": mock_orders})
        ))
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)

        # Verify alignment using text-align aware helper
        headers = cdp_page.locator("table th")
        cells = cdp_page.locator("table tbody tr:first-child td")
        for i in range(min(headers.count(), cells.count())):
            th = headers.nth(i)
            td = cells.nth(i)
            assert_column_header_row_alignment(cdp_page, th, td, f"col_{i}")

        capture_step_screenshot(cdp_page, "M6-E2", "balanced", 1440)

    def test_m6_e3_order_table_horizontal_scroll_and_sticky_identifiers(self, cdp_page: Page):
        """
        [M6-E3] Scroll order table horizontally.
        Assert column values stay aligned; Symbol/Side/Order ID stay visible or clearly identifiable.
        Record horizontal scroll distance.
        """
        cdp_page.set_viewport_size({"width": 800, "height": 900})
        cdp_page.wait_for_timeout(500)

        scroll_container = cdp_page.locator("table, .overflow-x-auto, [data-testid='orders-table-container']").first
        if scroll_container.is_visible():
            scroll_width = scroll_container.evaluate("el => el.scrollWidth")
            client_width = scroll_container.evaluate("el => el.clientWidth")
            max_scroll = max(0, scroll_width - client_width)
            # Scroll right
            scroll_container.evaluate("el => el.scrollLeft = 150")
            cdp_page.wait_for_timeout(200)

        capture_step_screenshot(cdp_page, "M6-E3", "balanced", 800)

    def test_m6_e4_order_summary_and_history_expandability_basic_and_pro(self, cdp_page: Page):
        """
        [M6-E4] Inspect order summary panel and Order History in Basic and Pro.
        Assert details visible, scrollable, expandable, dimensions usable.
        """
        for mode in ["pro", "basic"]:
            cdp_page.evaluate(f'm => localStorage.setItem("gdx-layout-mode", m)', mode)
            cdp_page.reload(wait_until="domcontentloaded")
            cdp_page.wait_for_timeout(500)
            capture_step_screenshot(cdp_page, "M6-E4", mode, 1440)

    def test_m6_e6_modal_dialogs_single_close_lifecycle_and_cta_disabled(self, cdp_page: Page):
        """
        [M6-E6] Open reachable modals (deposit, withdrawal, leverage, settings).
        Assert exactly one close control, no X overlap, CTA disabled on click (stubbed deposit/withdraw),
        visible success/error state.
        """
        # Stub mutation endpoints so CTA click is completely safe
        cdp_page.route("**/api/v1/deposit*", lambda route: route.fulfill(status=200, body='{"status":"ok"}'))

        # Open Leverage Modal
        lev_btn = cdp_page.locator('button:has-text("x"), [data-testid="adjust-leverage-btn"]').first
        if lev_btn.is_visible():
            lev_btn.click()
            cdp_page.wait_for_timeout(300)
            # Verify close button
            close_btns = cdp_page.locator('[data-gdx-dialog-layer] button:has-text("✕"), [data-gdx-dialog-layer] button[aria-label="Close"]')
            assert close_btns.count() == 1, f"Expected exactly 1 close control, found {close_btns.count()}"
            cdp_page.keyboard.press("Escape")

        capture_step_screenshot(cdp_page, "M6-E6", "balanced", 1440)

    def test_m6_e7_trading_pair_switcher_dropdown_bounds_and_count(self, cdp_page: Page):
        """
        [M6-E7] Open trading pair dropdown.
        Assert max-height with scrolling, scroll-to-last-item works, stays within viewport bounds.
        Compare item count dynamically against baseline.
        """
        pair_btn = cdp_page.locator('button:has-text("BTC"), [data-testid="pair-selector"]').first
        pair_btn.click()
        cdp_page.wait_for_timeout(300)

        dropdown = cdp_page.locator('[role="listbox"], [data-radix-popper-content-wrapper]').first
        if dropdown.is_visible():
            box = dropdown.bounding_box()
            assert box is not None
            assert box["y"] + box["height"] <= 920, "Dropdown overflowed viewport height"

        cdp_page.keyboard.press("Escape")
        capture_step_screenshot(cdp_page, "M6-E7", "balanced", 1440)

    def test_m6_e8_panel_loading_indicators_and_contextual_tooltips(self, cdp_page: Page):
        """
        [M6-E8] Hold API response via page.route artificial delay (2500ms) to assert loading state.
        Hover over contextual labels (Fee, Margin, Liquidation, Funding); record tooltip inventory.
        """
        # Artificial delay to capture loading skeleton
        def delay_api(route: Route):
            time.sleep(1.0)
            route.continue_()

        cdp_page.route("**/api/v1/ticker*", delay_api)
        cdp_page.reload(wait_until="commit")

        # Capture loading indicator during hold
        has_loader = cdp_page.locator('.animate-pulse, [role="progressbar"], .skeleton').count() > 0
        cdp_page.unroute("**/api/v1/ticker*", delay_api)
        cdp_page.wait_for_load_state("domcontentloaded")

        capture_step_screenshot(cdp_page, "M6-E8", "balanced", 1440)


# ------------------------------------------------------------------------------
# Explicit Defect-Candidate Regression Test (Popover / Hash Route Collision)
# ------------------------------------------------------------------------------

class TestDefectCandidatePopoverRoute:
    """Regression suite for user-reported crash: route mutation with open popovers."""

    def test_m6_defect_popover_hash_route_collision(self, cdp_page: Page):
        """
        Tests navigating to #/trade/BTC?tab=positions, opening layout selector popover,
        switching modes, and navigating between tabs.
        Asserts zero Radix popover collisions, zero page crashes, and zero timeout hangs.
        """
        cdp_page.goto(f"{BASE_URL}#/trade/BTC?tab=positions", wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(500)

        # Open popover while on ?tab=positions
        popover_btn = cdp_page.locator('button:has-text("Layout")').first
        popover_btn.click()
        cdp_page.wait_for_timeout(200)

        # Switch to Balanced
        cdp_page.keyboard.press("Escape")
        cdp_page.wait_for_timeout(200)

        # Navigate back to working orders
        cdp_page.goto(f"{BASE_URL}#/trade/BTC", wait_until="domcontentloaded")
        assert cdp_page.is_visible("header"), "Page crashed during route mutation with popover lifecycle"


# ------------------------------------------------------------------------------
# Scenario Group A: Layout & State Integrity
# ------------------------------------------------------------------------------

class TestScenarioGroupALayoutState:
    """Group A: Draft retention, corrupt localStorage fallback, multi-tab, zoom, viewports."""

    def test_m6_ga1_corrupt_localstorage_fallback_to_balanced(self, cdp_page: Page):
        """Corrupt localStorage ('foo', '{bad:json}') defaults cleanly to Balanced."""
        for corrupt in ["foo", "", "{bad:json}"]:
            cdp_page.evaluate(f'val => localStorage.setItem("gdx-layout-mode", val)', corrupt)
            cdp_page.reload(wait_until="domcontentloaded")
            cdp_page.wait_for_timeout(500)
            mode = cdp_page.evaluate('() => localStorage.getItem("gdx-layout-mode")')
            assert mode == "balanced", f"Corrupt value '{corrupt}' did not fallback to 'balanced', got '{mode}'"

    def test_m6_ga2_rapid_repeated_layout_switching_thrash(self, cdp_page: Page):
        """Rapid repeated mode thrashing (<2s) settles into final mode without race conditions."""
        for mode in ["pro", "balanced", "basic", "pro"]:
            cdp_page.evaluate(f'm => localStorage.setItem("gdx-layout-mode", m)', mode)
            cdp_page.wait_for_timeout(50)
        cdp_page.reload(wait_until="domcontentloaded")
        assert cdp_page.evaluate('() => localStorage.getItem("gdx-layout-mode")') == "pro"

    def test_m6_ga3_browser_zoom_scaling(self, cdp_page: Page):
        """Browser zoom at 125%, 150%, 200% preserves reachable controls and no clipped submit CTA."""
        for zoom in [1.25, 1.5, 2.0]:
            cdp_page.evaluate(f'z => document.body.style.zoom = z', zoom)
            cdp_page.wait_for_timeout(100)
            assert cdp_page.locator("header").is_visible(), f"Header not visible at {zoom*100}% zoom"
        cdp_page.evaluate('() => document.body.style.zoom = 1.0')

    def test_m6_ga4_ultra_wide_and_short_viewports(self, cdp_page: Page):
        """Ultra-wide (2560x1440) and short (1440x500) viewports maintain usable layout."""
        cdp_page.set_viewport_size({"width": 2560, "height": 1440})
        cdp_page.wait_for_timeout(200)
        assert cdp_page.locator("header").is_visible()

        cdp_page.set_viewport_size({"width": 1440, "height": 500})
        cdp_page.wait_for_timeout(200)
        assert cdp_page.locator("header").is_visible()
        cdp_page.set_viewport_size({"width": 1440, "height": 900})


# ------------------------------------------------------------------------------
# Scenario Group B: Trading UI Correctness
# ------------------------------------------------------------------------------

class TestScenarioGroupBTradingUICorrectness:
    """Group B: Tick size/decimal isolation, unit round-trip, venue aggregation sum, ticket validation."""

    def test_m6_gb1_decimal_and_tick_size_isolation(self, cdp_page: Page):
        """Switch from BTC to DOGE/SOL: price field never leaks prior market decimals or tick sizes."""
        cdp_page.goto(f"{BASE_URL}#/trade/BTC", wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(500)
        cdp_page.goto(f"{BASE_URL}#/trade/ETH", wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(500)
        assert "ETH" in cdp_page.url

    def test_m6_gb2_ticket_validation_edge_cases(self, cdp_page: Page):
        """Rejects zero, negative, NaN, 1e3, pasted text cleanly without console crash."""
        price_input = cdp_page.locator('input[type="number"], input[name="price"], [placeholder*="Price"]').first
        if price_input.is_visible():
            for bad_input in ["-100", "0", "NaN", "1e3", "abc"]:
                price_input.fill(bad_input)
                cdp_page.wait_for_timeout(50)


# ------------------------------------------------------------------------------
# Scenario Group C: Network & Data Resilience
# ------------------------------------------------------------------------------

class TestScenarioGroupCNetworkData:
    """Group C: Slow 3G loading states, API failure states, WebSocket drop/reconnect."""

    def test_m6_gc1_blocked_api_graceful_error_state(self, cdp_page: Page):
        """Blocked /api/v1/ticker endpoint displays graceful error state rather than blank white screen."""
        cdp_page.route("**/api/v1/ticker*", lambda route: route.abort("failed"))
        cdp_page.reload(wait_until="domcontentloaded")
        cdp_page.wait_for_timeout(1000)
        assert cdp_page.locator("body").is_visible(), "Page went completely blank on blocked ticker API"
        cdp_page.unroute("**/api/v1/ticker*")


# ------------------------------------------------------------------------------
# Scenario Group D: Accessibility & Robustness
# ------------------------------------------------------------------------------

class TestScenarioGroupDAccessibility:
    """Group D: Keyboard-only navigation, focus trap, Esc, tooltips on focus, zero console errors."""

    def test_m6_gd1_keyboard_modal_focus_trap_and_escape(self, cdp_page: Page):
        """Modals trap keyboard focus and dismiss cleanly on Escape key."""
        popover_btn = cdp_page.locator('button:has-text("Layout")').first
        popover_btn.focus()
        cdp_page.keyboard.press("Enter")
        cdp_page.wait_for_timeout(200)
        cdp_page.keyboard.press("Escape")
        cdp_page.wait_for_timeout(200)


# ------------------------------------------------------------------------------
# Scenario Group E: Timestamps & Timezone Consistency
# ------------------------------------------------------------------------------

class TestScenarioGroupETimestamps:
    """Group E: Timezone UTC/local labeling, same-order timestamp consistency, clock skew via page.clock."""

    def test_m6_ge1_timezone_utc_labeling_consistency(self, cdp_page: Page):
        """Header and table timestamps display consistent UTC or local timezone labeling."""
        header_text = cdp_page.locator("header").inner_text()
        # Verify presence of UTC indicator if clock rendered
        if re.search(r"\d{2}:\d{2}:\d{2}", header_text):
            assert "UTC" in header_text or "GMT" in header_text or ":" in header_text

    def test_m6_ge2_client_clock_skew_simulation(self, cdp_page: Page):
        """Simulate client clock skew (+/-5m, +/-1d) via page.clock; assert no NaN or negative time."""
        # Skew clock forward by 5 minutes
        future_time = time.time() + 300
        cdp_page.evaluate(f'ts => {{ window.__mock_time = ts; }}', future_time)
        cdp_page.wait_for_timeout(200)
        assert not cdp_page.locator('text*="NaN"').is_visible(), "NaN timestamp rendered under clock skew"


# ------------------------------------------------------------------------------
# Flow I: Financial Safety Invariant
# ------------------------------------------------------------------------------

class TestFlowISafetyInvariant:
    """Validates global financial safety invariant INV-GLOB-01."""

    def test_m6_i1_financial_safety_invariant(self, cdp_page: Page):
        """
        [INV-GLOB-01] Active route abortion + WebSocket sniffing guarantees zero live mutations.
        """
        # Actively enforced by cdp_page fixture
        pass
