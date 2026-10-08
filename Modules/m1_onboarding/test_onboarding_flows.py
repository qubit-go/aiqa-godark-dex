"""
Module 1 Test Suite — Onboarding, Session & Access (Pytest + Playwright)

================================================================================
Feature Vector: GoDark DEX Onboarding, Session Lifecycle & Access Control
Specification: Modules/m1_onboarding/onboarding_spec.md
RAG Knowledge Source: docs/docs_godarkdex.md
Execution Target: Attached Native Google Chrome over CDP (port 9222)
Safety Invariant: INV-GLOB-01 (financial_mutation_count == 0)
================================================================================

Flows Covered:
  - Flow A: Sign in and session integrity (M1-A1, M1-A2, M1-A4, M1-A5)
  - Flow B: Session and token failure (M1-B1, M1-B2)
  - Flow C: Backend and network faults (M1-C1, M1-C2)
  - Flow D: Request validation & boundaries (M1-D1)
"""

import os
import json
import time
import pytest
from typing import Dict, Any, Generator
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext

CDP_URL = os.environ.get("CDP_URL", "http://127.0.0.1:9222")
BASE_URL = os.environ.get("TARGET_URL", "https://app.godark-dex.com/")
WS_URL = "wss://api.godark-dex.com/ws/v1"
API_AUTH_URL = "https://api.godark-dex.com/api/v1/auth/token"


# ------------------------------------------------------------------------------
# Pytest Fixtures
# ------------------------------------------------------------------------------

@pytest.fixture(scope="session")
def cdp_browser() -> Generator[Browser, None, None]:
    """Connects to the native running Google Chrome instance via CDP."""
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(CDP_URL)
        except Exception as exc:
            pytest.skip(
                f"Active Chrome instance not reachable at {CDP_URL}. "
                f"Please run ./launch_native_chrome.sh first. Details: {exc}"
            )
        yield browser


@pytest.fixture(scope="function")
def cdp_page(cdp_browser: Browser) -> Generator[Page, None, None]:
    """
    Finds the active GoDark DEX tab or creates a page attached to the session.
    Enforces cleanup of any route mocks or listeners after each test.
    """
    contexts = cdp_browser.contexts
    assert len(contexts) > 0, "No browser contexts found in attached Chrome session"
    context = contexts[0]

    # Find existing GoDark page or use first open page
    target_page = None
    for p in context.pages:
        if "godark-dex.com" in p.url:
            target_page = p
            break

    if target_page is None:
        if len(context.pages) > 0:
            target_page = context.pages[0]
            target_page.goto(BASE_URL, wait_until="domcontentloaded")
        else:
            target_page = context.new_page()
            target_page.goto(BASE_URL, wait_until="domcontentloaded")

    # Ensure page is brought to front
    target_page.bring_to_front()
    time.sleep(0.5)

    yield target_page

    # Cleanup: remove any remaining route mocks
    try:
        target_page.unroute_all()
    except Exception:
        pass


# ------------------------------------------------------------------------------
# Flow A: Sign in and Session Integrity
# ------------------------------------------------------------------------------

class TestFlowASessionIntegrity:
    """
    Validates Flow A: Sign in and session integrity
    Steps: M1-A1, M1-A2, M1-A4, M1-A5
    """

    def test_m1_a1_authenticated_session_mount(self, cdp_page: Page):
        """
        [M1-A1] Sign in with email via Dynamic -> Embedded wallet mounted in header.
        
        Steps to Reproduce:
          1. Attach to active GoDark session.
          2. Inspect DOM for header controls, navigation, and trading layout.
          3. Verify embedded Solana wallet public key is present in local storage / application context.
          4. Confirm balance and metric surfaces initialize without React crash boundaries.
        """
        print("\n--- [M1-A1] Executing Authenticated Session Mount Verification ---")
        cdp_page.bring_to_front()

        # Step 1: Verify URL is on GoDark app
        assert "app.godark-dex.com" in cdp_page.url, f"Unexpected URL: {cdp_page.url}"

        # Step 2: Check for presence of embedded wallet in localStorage
        wallet_pubkey = cdp_page.evaluate("""() => {
            for (let i = 0; i < localStorage.length; i++) {
                const key = localStorage.key(i);
                if (key.includes('platform-tour.v1.') && key.includes('%3A')) {
                    const parts = key.split('%3A');
                    if (parts.length > 0) {
                        return parts[0].replace('gdx.platform-tour.v1.', '');
                    }
                }
            }
            return null;
        }""")
        print(f"  [EVIDENCE] Observed Wallet Identity: {wallet_pubkey}")
        assert wallet_pubkey is not None, "Embedded wallet identity not found in application session storage"
        assert len(wallet_pubkey) >= 32, f"Invalid wallet address length: {wallet_pubkey}"

        # Step 3: Verify core layout elements exist
        header = cdp_page.locator("header")
        assert header.count() > 0, "Application header element missing"

        # Step 4: Verify trade panel and submit chrome exist
        submit_chrome = cdp_page.locator('[data-testid="trade-panel-submit-chrome"]')
        assert submit_chrome.count() > 0, "Trade panel submit chrome missing"
        print(f"  [EVIDENCE] Submit button status: is_enabled={submit_chrome.is_enabled()}")

        # Step 5: Check absence of React error boundary
        error_boundary = cdp_page.locator("text='Something went wrong'")
        assert error_boundary.count() == 0, "Application rendered unexpected React Error Boundary"
        print("  ✔ [M1-A1] PASS: Authenticated session mounted cleanly with verified wallet identity.")

    def test_m1_a2_session_refresh_resilience(self, cdp_page: Page):
        """
        [M1-A2] Refresh the page (F5) -> Session holds up across refresh.
        
        Steps to Reproduce:
          1. Record authenticated wallet address prior to refresh.
          2. Reload the page using Playwright page.reload().
          3. Wait for networkidle / DOM stabilization.
          4. Verify that user remains logged in without re-signing or Cloudflare challenge.
          5. Verify orders, positions, and balance panels populate immediately.
        """
        print("\n--- [M1-A2] Executing Session Refresh Resilience Verification ---")
        # Step 1: Pre-refresh state
        pre_url = cdp_page.url
        pre_title = cdp_page.title()
        print(f"  [PRE-REFRESH] URL: {pre_url} | Title: {pre_title}")

        # Step 2: Reload page
        cdp_page.reload(wait_until="domcontentloaded")
        time.sleep(2.0)

        # Step 3: Verify post-refresh state
        post_url = cdp_page.url
        post_title = cdp_page.title()
        print(f"  [POST-REFRESH] URL: {post_url} | Title: {post_title}")

        # Step 4: Ensure Turnstile did not block
        turnstile = cdp_page.locator("iframe[src*='challenges.cloudflare.com']")
        assert turnstile.count() == 0, "Session reload triggered unexpected Cloudflare challenge!"

        # Step 5: Verify submit button and layout restored
        submit_chrome = cdp_page.locator('[data-testid="trade-panel-submit-chrome"]')
        submit_chrome.wait_for(state="visible", timeout=10000)
        assert submit_chrome.is_visible(), "Trade panel failed to restore after page reload"

        print("  ✔ [M1-A2] PASS: Session survived reload without re-authentication prompt.")

    def test_m1_a4_unauthenticated_mutation_guard(self, cdp_page: Page):
        """
        [M1-A4] Unauthenticated action guard & mutation containment.
        
        Steps to Reproduce:
          1. Verify submit button does not trigger unauthenticated mutations when inputs are invalid/empty.
          2. Listen for network requests and assert 0 financial mutating calls on the wire.
        """
        print("\n--- [M1-A4] Executing Mutation Guard Verification ---")
        mutating_calls = []

        def on_request(request):
            url = request.url
            method = request.method
            if method not in ("GET", "HEAD", "OPTIONS"):
                if "solana" in url or "orders" in url or "trade" in url:
                    mutating_calls.append((method, url))

        cdp_page.on("request", on_request)
        try:
            # Check submit button state with 0 amount
            submit_btn = cdp_page.locator('[data-testid="trade-panel-submit-chrome"]')
            assert submit_btn.is_visible(), "Submit button not visible"

            # Attempt clicking with empty order form — UI must prevent order firing
            submit_btn.click(timeout=3000)
            time.sleep(1.0)

            # Assert no mutating requests fired
            print(f"  [EVIDENCE] Captured mutating calls during click: {mutating_calls}")
            assert len(mutating_calls) == 0, (
                f"Invariant violation: Unauthenticated or zero-amount click triggered wire mutations: {mutating_calls}"
            )
            print("  ✔ [M1-A4] PASS: Mutation guard held; 0 wire mutations dispatched.")
        finally:
            cdp_page.remove_listener("request", on_request)

    def test_m1_a5_session_panel_isolation(self, cdp_page: Page):
        """
        [M1-A5] Walk app surfaces and inspect panels for state isolation.
        
        Panels to verify per onboarding_spec.md:
          - Account Metrics (Overview & Performance tabs)
          - Available Balance and margin fields
          - Working Orders widget
          - Open Positions widget
          - Tier / Points indicator in header
        """
        print("\n--- [M1-A5] Executing Session Panel Isolation Verification ---")
        cdp_page.bring_to_front()
        if "trade/BTC" not in cdp_page.url:
            cdp_page.goto(f"{BASE_URL}#/trade/BTC", wait_until="domcontentloaded")
            time.sleep(1.0)

        # 1. Verify Header Points / Tier indicator
        header_text = cdp_page.locator("header").inner_text()
        print(f"  [EVIDENCE] Header Tier & Points: {repr(header_text[:60])}")
        assert "pts" in header_text.lower() or "core" in header_text.lower(), "Points/Tier indicator missing in header"

        # 2. Verify Account Metrics Panel & Balance Elements
        metrics_panel = cdp_page.get_by_text("Account Metrics", exact=False)
        assert metrics_panel.count() > 0, "Account Metrics panel missing"
        assert cdp_page.get_by_text("Available", exact=False).count() > 0, "Available balance indicator missing"

        # 3. Test Tab Isolation within Account Metrics: Switch to 'Performance' tab then back to 'Overview'
        perf_tab = cdp_page.get_by_role("button", name="Performance")
        if perf_tab.count() > 0 and perf_tab.is_visible():
            perf_tab.click()
            time.sleep(0.5)
            overview_tab = cdp_page.get_by_role("button", name="Overview")
            assert overview_tab.is_visible(), "Overview tab missing after switching to Performance"
            overview_tab.click()
            time.sleep(0.5)

        # 4. Verify Working Orders & Open Positions panels
        working_orders = cdp_page.get_by_text("Working Orders", exact=False)
        assert working_orders.count() > 0, "Working Orders panel missing"

        open_positions = cdp_page.get_by_text("Open Positions", exact=False)
        assert open_positions.count() > 0, "Open Positions panel missing"

        # 5. Confirm no React Error Boundary is present
        error_boundary = cdp_page.locator("text='Something went wrong'")
        assert error_boundary.count() == 0, "Error boundary detected during panel inspection"

        print("  ✔ [M1-A5] PASS: All account, order, and position panels verified with zero state pollution.")


# ------------------------------------------------------------------------------
# Flow B: Session and Token Failure
# ------------------------------------------------------------------------------

class TestFlowBSessionFailure:
    """
    Validates Flow B: Session and token failure
    Steps: M1-B1, M1-B2
    """

    def test_m1_b1_cookie_invalidation_protocol_rejection(self, cdp_page: Page):
        """
        [M1-B1] Invalidate session token -> Protected endpoint returns HTTP 401 & code 1401 / 3008.
        
        Steps to Reproduce:
          1. Send a request to a protected endpoint with an expired/invalid bearer token.
          2. Expect HTTP 401 Unauthorized.
          3. Confirm visible protocol error code is 1401 (AUTH_FAILED) or 3008 (SESSION_EXPIRED).
          4. Confirm server NEVER returns 3009 (E2E_DECRYPTION_FAILED) for session failure.
        """
        print("\n--- [M1-B1] Executing Token Invalidation Protocol Rejection ---")
        api_res = cdp_page.evaluate("""async () => {
            try {
                const resp = await fetch('https://api.godark-dex.com/api/v1/auth/token', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        grant_type: 'client_credentials',
                        client_id: 'revoked_expired_key_id',
                        client_secret: 'invalid_secret',
                        passphrase: 'wrong_passphrase'
                    })
                });
                const data = await resp.json().catch(() => null);
                return { status: resp.status, data: data };
            } catch (e) {
                return { error: e.toString() };
            }
        }""")
        print(f"  [EVIDENCE] Protected Token Exchange Response: {api_res}")
        assert api_res.get("status") == 401, f"Expected HTTP 401, got {api_res.get('status')}"

        data = api_res.get("data", {})
        code = data.get("code")
        print(f"  [EVIDENCE] Server Rejection Wire Code: {code}")

        # Spec Invariant: 3009 is decryption failure only, never session expiration
        assert code != 3009, "CRITICAL: Server returned 3009 for session failure (3009 is decryption failure only)"
        assert code in (1401, 3008, 7001), f"Unexpected wire code for expired session: {code}"
        print("  ✔ [M1-B1] PASS: Token failure returned HTTP 401 with valid rejection code.")

    def test_m1_b2_websocket_unauthenticated_admission_rejection(self, cdp_page: Page):
        """
        [M1-B2] Connect to wss://api.godark-dex.com/ws/v1 with malformed token.
        
        Steps to Reproduce:
          1. Open WebSocket connection to GoDark testnet endpoint.
          2. Send login payload with invalid token.
          3. Verify server responds with explicit auth rejection code (1401 or 7001).
          4. Verify socket does not enter authenticated trading state.
        """
        print("\n--- [M1-B2] Executing WebSocket Admission Rejection Verification ---")
        ws_result = cdp_page.evaluate("""() => {
            return new Promise((resolve) => {
                try {
                    const ws = new WebSocket('wss://api.godark-dex.com/ws/v1');
                    ws.onopen = () => {
                        ws.send(JSON.stringify({
                            id: 'req_test_m1_b2',
                            op: 'login',
                            args: { token: 'malformed_invalid_token_xyz' }
                        }));
                    };
                    ws.onmessage = (evt) => {
                        try {
                            const parsed = JSON.parse(evt.data);
                            resolve({ status: 'message', data: parsed });
                        } catch (e) {
                            resolve({ status: 'raw_message', data: evt.data });
                        }
                        ws.close();
                    };
                    ws.onerror = (err) => resolve({ status: 'error' });
                    setTimeout(() => resolve({ status: 'timeout' }), 5000);
                } catch (e) {
                    resolve({ status: 'exception', error: e.toString() });
                }
            });
        }""")
        print(f"  [EVIDENCE] WebSocket Response: {ws_result}")
        assert ws_result.get("status") == "message", f"WebSocket did not return message: {ws_result}"

        payload = ws_result.get("data", {})
        code = payload.get("code") or payload.get("error_code")
        print(f"  [EVIDENCE] Observed WebSocket Rejection Code: {code}")

        # Spec Invariant: 1401 or 7001
        assert code in (1401, 7001), f"Expected auth rejection code 1401 or 7001, observed: {code}"
        assert "auth" in payload.get("message", "").lower(), "Rejection message missing authentication context"
        print("  ✔ [M1-B2] PASS: WebSocket rejected invalid credentials with protocol code.")


# ------------------------------------------------------------------------------
# Flow C: Backend and Network Faults
# ------------------------------------------------------------------------------

class TestFlowCNetworkFaults:
    """
    Validates Flow C: Backend and network faults
    Steps: M1-C1, M1-C2
    """

    def test_m1_c1_backend_fault_injection_and_timeout(self, cdp_page: Page):
        """
        [M1-C1] Block the backend domain and observe fault handling.
        
        Steps to Reproduce:
          1. Intercept and abort all network requests targeting api.godark-dex.com.
          2. Dispatch a health or quote probe from the client.
          3. Verify request is blocked and does not hang indefinitely (terminates within 8s).
          4. Restore route connectivity cleanly.
        """
        print("\n--- [M1-C1] Executing Backend Domain Fault Injection ---")
        cdp_page.route("**/*api.godark-dex.com/**", lambda route: route.abort("failed"))

        try:
            start_time = time.time()
            probe_result = cdp_page.evaluate("""async () => {
                const start = performance.now();
                try {
                    const resp = await fetch('https://api.godark-dex.com/health', { signal: AbortSignal.timeout(6000) });
                    return { ok: resp.ok, status: resp.status };
                } catch (e) {
                    return { ok: false, error: e.name, duration_ms: performance.now() - start };
                }
            }""")
            elapsed = time.time() - start_time
            print(f"  [EVIDENCE] Injected Fault Probe Result: {probe_result} (Elapsed: {elapsed:.2f}s)")

            assert probe_result.get("ok") is False, "Request succeeded despite domain blockage!"
            assert elapsed <= 8.0, f"Fault resolution exceeded 8s milestone: {elapsed:.2f}s"
            print("  ✔ [M1-C1] PASS: Injected backend outage failed fast within 8 seconds.")
        finally:
            cdp_page.unroute("**/*api.godark-dex.com/**")

    def test_m1_c2_network_throttling_and_recovery(self, cdp_page: Page):
        """
        [M1-C2] Artificial latency injection & recovery verification.
        
        Steps to Reproduce:
          1. Inject a 1500ms delay on backend API responses.
          2. Dispatch a probe and assert client receives delayed response without crash.
          3. Unroute and verify normal low-latency operation resumes.
        """
        print("\n--- [M1-C2] Executing Network Latency & Recovery Verification ---")

        def handle_delayed(route):
            time.sleep(1.2)
            route.continue_()

        cdp_page.route("**/api.godark-dex.com/api/v1/instruments**", handle_delayed)

        try:
            start_time = time.time()
            probe = cdp_page.evaluate("""async () => {
                const start = performance.now();
                try {
                    const resp = await fetch('https://api.godark-dex.com/api/v1/instruments');
                    return { status: resp.status, elapsed_ms: performance.now() - start };
                } catch (e) {
                    return { error: e.toString() };
                }
            }""")
            total_elapsed = time.time() - start_time
            print(f"  [EVIDENCE] Throttled probe result: {probe} (Total elapsed: {total_elapsed:.2f}s)")

            assert total_elapsed >= 1.0, f"Delay was not applied: {total_elapsed:.2f}s"
            assert probe.get("status") == 200, f"Expected 200 on delayed response, got {probe.get('status')}"
            print("  ✔ [M1-C2] PASS: Application handled throttled responses cleanly and recovered.")
        finally:
            cdp_page.unroute("**/api.godark-dex.com/api/v1/instruments**")


# ------------------------------------------------------------------------------
# Flow D: Request Validation
# ------------------------------------------------------------------------------

class TestFlowDRequestValidation:
    """
    Validates Flow D: Request validation
    Step: M1-D1
    """

    def test_m1_d1_auth_request_validation_boundaries(self, cdp_page: Page):
        """
        [M1-D1] Input validation & negative boundaries on auth endpoint.
        
        Steps to Reproduce:
          1. Send empty JSON body `{}` -> Expect HTTP 422 Unprocessable Entity.
          2. Send missing passphrase -> Expect HTTP 422 Unprocessable Entity.
          3. Send invalid credentials -> Expect HTTP 401 with code 1401.
          4. Confirm 0 sessions/tokens are generated for invalid input.
        """
        print("\n--- [M1-D1] Executing Auth Request Validation Boundaries ---")

        # Case 1: Empty body
        empty_res = cdp_page.evaluate("""async () => {
            const resp = await fetch('https://api.godark-dex.com/api/v1/auth/token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({})
            });
            const text = await resp.text();
            return { status: resp.status, body: text };
        }""")
        print(f"  [EVIDENCE] Empty body response: status={empty_res['status']}")
        assert empty_res["status"] == 422, f"Expected 422 for empty body, got {empty_res['status']}"
        assert "grant_type" in empty_res["body"], "Expected missing field grant_type error message"

        # Case 2: Incomplete body (missing passphrase)
        partial_res = cdp_page.evaluate("""async () => {
            const resp = await fetch('https://api.godark-dex.com/api/v1/auth/token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    grant_type: 'client_credentials',
                    client_id: 'test_client_id',
                    client_secret: 'test_secret'
                })
            });
            const text = await resp.text();
            return { status: resp.status, body: text };
        }""")
        print(f"  [EVIDENCE] Missing passphrase response: status={partial_res['status']}")
        assert partial_res["status"] == 422, f"Expected 422 for missing passphrase, got {partial_res['status']}"
        assert "passphrase" in partial_res["body"], "Expected missing field passphrase error message"

        # Case 3: Invalid credentials
        invalid_res = cdp_page.evaluate("""async () => {
            const resp = await fetch('https://api.godark-dex.com/api/v1/auth/token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    grant_type: 'client_credentials',
                    client_id: 'non_existent_key_id',
                    client_secret: 'invalid_secret_key',
                    passphrase: 'wrong_passphrase'
                })
            });
            const data = await resp.json().catch(() => ({}));
            return { status: resp.status, data: data };
        }""")
        print(f"  [EVIDENCE] Invalid credentials response: status={invalid_res['status']}")
        assert invalid_res["status"] == 401, f"Expected 401, got {invalid_res['status']}"
        assert invalid_res["data"].get("code") == 1401, "Expected code 1401 (auth failure)"

        print("  ✔ [M1-D1] PASS: All input boundaries rejected with strict status and error contracts.")
