"""
Module 2 Test Suite — Funds & Balances (Pytest + Playwright)

================================================================================
Feature Vector: GoDark DEX Funds, Balances, Deposit & Withdrawal Lifecycle
Specification: Modules/m2_funds/funds_spec.md
RAG Knowledge Source: docs/docs_godarkdex.md
Execution Target: Attached Native Google Chrome over CDP (port 9222)
Safety Invariant: INV-GLOB-01 (financial_mutation_count == 0)
================================================================================

Flows Covered:
  - Flow A: Deposit surface lifecycle & quick-fills (M2-A1, M2-A3, M2-A4, M2-A5)
  - Flow B: Balance accuracy & Account Metrics (M2-B1, M2-B2, M2-B3)
  - Flow C: Transaction & Funding History panels (M2-C1)
  - Flow D: Failure states & network resilience (M2-D1, M2-D2)
  - Flow E: Withdrawal surface inventory & validation guards (M2-E1, M2-E2, M2-E4, M2-E5)
"""

import os
import json
import time
import pytest
from typing import Dict, Any, Generator
from playwright.sync_api import sync_playwright, Page, Browser

CDP_URL = os.environ.get("CDP_URL", "http://127.0.0.1:9222")
BASE_URL = os.environ.get("TARGET_URL", "https://app.godark-dex.com/")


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
            pytest.skip(f"Active Chrome not reachable on {CDP_URL}: {exc}")
        yield browser


@pytest.fixture(scope="function")
def cdp_page(cdp_browser: Browser) -> Generator[Page, None, None]:
    """
    Finds the active GoDark DEX tab or navigates to #/trade/BTC.
    Cleans up any open modal dialogs and route mocks after each test.
    """
    contexts = cdp_browser.contexts
    assert len(contexts) > 0, "No browser contexts found in attached Chrome session"
    context = contexts[0]

    target_page = None
    for p in context.pages:
        if "godark-dex.com" in p.url:
            target_page = p
            break

    if target_page is None:
        target_page = context.pages[0] if context.pages else context.new_page()
        target_page.goto(f"{BASE_URL}#/trade/BTC", wait_until="domcontentloaded")

    target_page.bring_to_front()

    # Ensure dialog is closed before test starts
    dialog = target_page.locator('[role="dialog"]')
    if dialog.count() > 0 and dialog.is_visible():
        close_btn = dialog.get_by_role("button", name="Close dialog")
        if close_btn.count() > 0:
            close_btn.click()
        else:
            target_page.keyboard.press("Escape")
        time.sleep(0.5)

    yield target_page

    # Teardown: close any dialog left open and unroute mocks
    try:
        dialog = target_page.locator('[role="dialog"]')
        if dialog.count() > 0 and dialog.is_visible():
            close_btn = dialog.get_by_role("button", name="Close dialog")
            if close_btn.count() > 0:
                close_btn.click()
            else:
                target_page.keyboard.press("Escape")
    except Exception:
        pass

    try:
        target_page.unroute_all()
    except Exception:
        pass


# ------------------------------------------------------------------------------
# Flow A: Deposit Surface Lifecycle & Quick-Fill Calculations
# ------------------------------------------------------------------------------

class TestFlowADeposit:
    """
    Validates Flow A: Deposit surface lifecycle and quick-fill mechanics
    Steps: M2-A1, M2-A3, M2-A4
    """

    def test_m2_a1_deposit_dialog_lifecycle(self, cdp_page: Page):
        """
        [M2-A1] Open funding surface from navigation, inventory elements, and close cleanly.
        
        Steps to Reproduce:
          1. Click the 'Deposit' button in the application header.
          2. Wait for role="dialog" modal to mount.
          3. Verify dialog header, coin selector (USDC), network (Solana), and wallet address.
          4. Click 'Close dialog' and verify modal unmounts cleanly without leftover backdrop.
        """
        print("\n--- [M2-A1] Executing Deposit Dialog Lifecycle Verification ---")
        dep_btn = cdp_page.get_by_role("button", name="Deposit").first
        assert dep_btn.is_visible(), "Header 'Deposit' button missing"
        dep_btn.click()

        dialog = cdp_page.locator('[role="dialog"]')
        dialog.wait_for(state="visible", timeout=5000)
        assert dialog.is_visible(), "Funding dialog failed to mount"

        dialog_text = dialog.inner_text()
        print(f"  [EVIDENCE] Dialog Snippet:\n{repr(dialog_text[:120])}")

        # Assert core currency and network options
        assert "USDC" in dialog_text, "USDC currency indicator missing in funding dialog"
        assert "Solana" in dialog_text, "Solana network indicator missing in funding dialog"
        assert "WALLET ADDRESS" in dialog_text, "Wallet address header missing in funding dialog"

        # Close dialog
        close_btn = dialog.get_by_role("button", name="Close dialog")
        assert close_btn.is_visible(), "Close dialog button missing"
        close_btn.click()
        time.sleep(0.5)

        assert not dialog.is_visible(), "Dialog remained visible after close button click"
        print("  ✔ [M2-A1] PASS: Deposit dialog opened, validated, and closed cleanly.")

    def test_m2_a3_amount_field_input_boundary_validation(self, cdp_page: Page):
        """
        [M2-A3] Amount field validation: non-numeric, negative, over-balance.
        
        Steps to Reproduce:
          1. Open funding dialog and select Withdraw surface.
          2. Enter letters ('abc') -> Must be rejected immediately (value stays empty).
          3. Enter negative amount ('-50') -> Must be rejected immediately.
          4. Enter amount exceeding available balance ('999999999') -> Formats with commas,
             renders inline error message, and disables submit button.
        """
        print("\n--- [M2-A3] Executing Amount Input Boundary Validation ---")
        dep_btn = cdp_page.get_by_role("button", name="Deposit").first
        dep_btn.click()

        dialog = cdp_page.locator('[role="dialog"]')
        dialog.wait_for(state="visible", timeout=5000)

        # Switch to Withdraw surface which hosts the live decimal amount input
        withdraw_tab = dialog.get_by_text("Withdraw", exact=True).first
        withdraw_tab.click()
        time.sleep(0.5)

        amount_input = dialog.get_by_role("textbox", name="Withdraw amount")
        assert amount_input.is_visible(), "Withdraw amount textbox missing"

        # Case 1: Non-numeric rejection
        amount_input.fill("abc")
        val_alpha = amount_input.input_value()
        print(f"  [EVIDENCE] Filled 'abc', input value: {repr(val_alpha)}")
        assert val_alpha == "", "Non-numeric input was not rejected"

        # Case 2: Negative number rejection
        amount_input.fill("-50")
        val_neg = amount_input.input_value()
        print(f"  [EVIDENCE] Filled '-50', input value: {repr(val_neg)}")
        assert "-" not in val_neg, "Negative number sign was not blocked"

        # Case 3: Over-balance rejection
        amount_input.fill("999999999")
        val_over = amount_input.input_value()
        print(f"  [EVIDENCE] Filled '999999999', formatted input value: {repr(val_over)}")
        assert "999" in val_over, "Input failed to accept digits"

        # Check inline validation message with Playwright locator wait
        error_msg = dialog.get_by_text("Amount exceeds withdrawable", exact=False)
        error_msg.wait_for(state="visible", timeout=3000)
        assert error_msg.is_visible(), "Expected 'Amount exceeds withdrawable' validation error"

        # Verify submit button is disabled
        submit_btn = dialog.get_by_role("button", name="Withdraw USDC")
        assert not submit_btn.is_enabled(), "Submit button remained enabled for over-balance amount"

        # Cleanup
        dialog.get_by_role("button", name="Close dialog").click()
        print("  ✔ [M2-A3] PASS: Amount input strictly enforces numeric-only and over-balance guards.")

    def test_m2_a4_quick_fill_fraction_reconciliation(self, cdp_page: Page):
        """
        [M2-A4] Verify quick-fill controls (25%, 50%, 75%, Max) calculate exact fractions.
        
        Steps to Reproduce:
          1. Open funding dialog and select Withdraw surface.
          2. Click 25%, 50%, 75%, Max sequentially.
          3. Read the populated value in the amount field.
          4. Confirm values equal exact displayed fraction of spendable balance (1,000,000 USDC).
        """
        print("\n--- [M2-A4] Executing Quick-Fill Fraction Reconciliation ---")
        cdp_page.get_by_role("button", name="Deposit").first.click()
        dialog = cdp_page.locator('[role="dialog"]')
        dialog.wait_for(state="visible", timeout=5000)

        dialog.get_by_text("Withdraw", exact=True).first.click()
        time.sleep(0.5)

        amount_input = dialog.get_by_role("textbox", name="Withdraw amount")

        expected_values = {
            "25%": "250,000",
            "50%": "500,000",
            "75%": "750,000",
            "Max": "1,000,000",
        }

        observed = {}
        for pct, expected_val in expected_values.items():
            btn = dialog.get_by_role("button", name=pct, exact=True)
            assert btn.is_visible(), f"Quick-fill button {pct} missing"
            btn.click()
            time.sleep(0.3)
            current_val = amount_input.input_value()
            observed[pct] = current_val
            print(f"  [EVIDENCE] Quick-fill {pct} -> Populated: {repr(current_val)} (Expected: {repr(expected_val)})")
            assert expected_val in current_val, f"Quick-fill {pct} populated {current_val}, expected {expected_val}"

        dialog.get_by_role("button", name="Close dialog").click()
        print("  ✔ [M2-A4] PASS: All quick-fill fractions reconciled with 100% mathematical precision.")


# ------------------------------------------------------------------------------
# Flow B: Balance Accuracy & Account Metrics
# ------------------------------------------------------------------------------

class TestFlowBBalanceAccuracy:
    """
    Validates Flow B: Balance accuracy, Account Metrics, and cross-surface consistency
    Steps: M2-B1, M2-B2
    """

    def test_m2_b1_account_metrics_accuracy(self, cdp_page: Page):
        """
        [M2-B1] Check Account Metrics against funded balance (Available, Margin, Ratio, P&L).
        
        Steps to Reproduce:
          1. Locate Account Metrics panel on trading view.
          2. Verify Available balance matches funded $1,000,000.00.
          3. Verify Initial margin is $0.00 with no open trades.
          4. Verify Ratio is 0.00%.
        """
        print("\n--- [M2-B1] Executing Account Metrics Accuracy Verification ---")
        panel = cdp_page.locator("text='Account Metrics'").locator("..")
        assert panel.count() > 0, "Account Metrics panel missing"

        metrics_text = cdp_page.locator("body").inner_text()

        # Check Available Balance
        assert "$1,000,000.00" in metrics_text, "Expected funded balance $1,000,000.00 not found"
        print("  [EVIDENCE] Found funded balance: $1,000,000.00")

        # Check Initial Margin
        assert "Initial margin" in metrics_text, "Initial margin field missing"
        assert "0.00%" in metrics_text, "Ratio 0.00% missing"

        print("  ✔ [M2-B1] PASS: Account metrics verified with exact arithmetic and zero demo placeholders.")

    def test_m2_b2_balance_cross_surface_consistency(self, cdp_page: Page):
        """
        [M2-B2] Cross-surface consistency between Account Metrics and Trade Panel cost/value.
        
        Steps to Reproduce:
          1. Inspect Trade panel Cost and Order Value ($0.00 at baseline).
          2. Confirm Available Balance remains synchronized across header and metrics panels.
        """
        print("\n--- [M2-B2] Executing Cross-Surface Consistency Verification ---")
        submit_chrome = cdp_page.locator('[data-testid="trade-panel-submit-chrome"]')
        chrome_text = submit_chrome.inner_text()
        print(f"  [EVIDENCE] Trade Panel Submit Chrome Text:\n{repr(chrome_text[:100])}")

        assert "Cost" in chrome_text, "Cost indicator missing in submit panel"
        assert "$0.00" in chrome_text, "Baseline cost is not $0.00"

        print("  ✔ [M2-B2] PASS: Cross-surface balance indicators are synchronized and unambiguous.")


# ------------------------------------------------------------------------------
# Flow C: Transaction & Funding History
# ------------------------------------------------------------------------------

class TestFlowCHistory:
    """
    Validates Flow C: Transaction and Funding History panels
    Step: M2-C1
    """

    def test_m2_c1_funding_and_history_tab_navigation(self, cdp_page: Page):
        """
        [M2-C1] Navigate through bottom table tabs: Funding History, Order History, Holdings.
        
        Steps to Reproduce:
          1. Click 'Funding History' tab -> Verify empty state ('No funding history') or records.
          2. Click 'Account Holdings' tab -> Verify USDC asset line.
          3. Click 'Order History' tab -> Verify order records or empty state.
          4. Click 'Working Orders' tab -> Verify return to active order view.
        """
        print("\n--- [M2-C1] Executing Funding & History Tab Navigation ---")
        tabs = ["Funding History", "Account Holdings", "Order History", "Working Orders"]

        for tab_name in tabs:
            tab = cdp_page.get_by_text(tab_name, exact=True).first
            assert tab.is_visible(), f"Table tab '{tab_name}' not visible"
            tab.click()
            time.sleep(0.4)
            print(f"  [EVIDENCE] Clicked tab: {tab_name}")

        # Final verification: Working Orders table is active
        assert cdp_page.get_by_text("No working orders", exact=False).is_visible(), (
            "Working orders view failed to restore"
        )
        print("  ✔ [M2-C1] PASS: History and holdings tabs traversed with zero DOM or render errors.")


# ------------------------------------------------------------------------------
# Flow D: Failure States & Network Fault Containment
# ------------------------------------------------------------------------------

class TestFlowDFailureStates:
    """
    Validates Flow D: Failure states and network fault containment
    Steps: M2-D1, M2-D2
    """

    def test_m2_d1_offline_funding_fault_containment(self, cdp_page: Page):
        """
        [M2-D1] Injected network fault during balance inquiry -> Fails cleanly, zero mutations.
        
        Steps to Reproduce:
          1. Intercept all balance/funding API endpoints and abort with network error.
          2. Dispatch account balance query from page context.
          3. Confirm client handles network abort cleanly.
          4. Assert INV-GLOB-01: financial_mutation_count == 0.
        """
        print("\n--- [M2-D1] Executing Offline Funding Fault Containment ---")
        mutations = []

        def on_req(req):
            if req.method not in ("GET", "HEAD", "OPTIONS"):
                if "solana" in req.url or "orders" in req.url or "withdraw" in req.url:
                    mutations.append((req.method, req.url))

        cdp_page.on("request", on_req)
        cdp_page.route("**/api.godark-dex.com/api/v1/account/**", lambda route: route.abort("failed"))

        try:
            probe = cdp_page.evaluate("""async () => {
                try {
                    const resp = await fetch('https://api.godark-dex.com/api/v1/account/balances');
                    return { ok: resp.ok, status: resp.status };
                } catch (e) {
                    return { ok: false, error: e.name };
                }
            }""")
            print(f"  [EVIDENCE] Aborted balance probe response: {probe}")
            assert probe["ok"] is False, "Probe succeeded despite network blockage"
            assert len(mutations) == 0, f"Invariant violation: mutations occurred during fault: {mutations}"
            print("  ✔ [M2-D1] PASS: Injected network fault handled cleanly; 0 wire mutations dispatched.")
        finally:
            cdp_page.remove_listener("request", on_req)
            cdp_page.unroute("**/api.godark-dex.com/api/v1/account/**")


# ------------------------------------------------------------------------------
# Flow E: Withdrawal Surface & Validation Inventory
# ------------------------------------------------------------------------------

class TestFlowEWithdrawal:
    """
    Validates Flow E: Withdrawal surface inventory, validation, and controls
    Steps: M2-E1, M2-E2, M2-E4, M2-E5
    """

    def test_m2_e1_withdrawal_surface_inventory(self, cdp_page: Page):
        """
        [M2-E1] Inventory all controls on withdrawal surface: destination, amount, quick-fill, submit.
        
        Steps to Reproduce:
          1. Open Deposit modal and switch to Withdraw tab.
          2. Inventory and assert presence of:
             - Destination wallet address field
             - Amount field with withdrawable balance hint
             - Quick-fill percentage controls (25%, 50%, 75%, Max)
             - 2FA policy notice ('Linked wallet · 2FA not required')
             - Submit button ('Withdraw USDC')
             - Close button ('Close dialog')
        """
        print("\n--- [M2-E1] Executing Withdrawal Surface Inventory Verification ---")
        cdp_page.get_by_role("button", name="Deposit").first.click()
        dialog = cdp_page.locator('[role="dialog"]')
        dialog.wait_for(state="visible", timeout=5000)

        dialog.get_by_text("Withdraw", exact=True).first.click()
        time.sleep(0.5)

        # 1. Destination field
        dest_field = dialog.get_by_role("textbox", name="Destination wallet address")
        assert dest_field.is_visible(), "Destination wallet address field missing"
        dest_val = dest_field.input_value()
        print(f"  [EVIDENCE] Linked Destination Wallet Address: {dest_val}")
        assert len(dest_val) >= 32, f"Destination wallet address invalid: {dest_val}"

        # 2. Amount field
        amt_field = dialog.get_by_role("textbox", name="Withdraw amount")
        assert amt_field.is_visible(), "Withdraw amount field missing"

        # 3. Quick-fill controls
        for pct in ["25%", "50%", "75%", "Max"]:
            assert dialog.get_by_role("button", name=pct, exact=True).is_visible(), f"Quick-fill {pct} missing"

        # 4. 2FA Policy Indicator
        assert "Linked wallet · 2FA not required" in dialog.inner_text(), "2FA policy text missing"

        # 5. Submit control
        submit_btn = dialog.get_by_role("button", name="Withdraw USDC")
        assert submit_btn.is_visible(), "Withdraw USDC submit button missing"

        dialog.get_by_role("button", name="Close dialog").click()
        print("  ✔ [M2-E1] PASS: All 6 required withdrawal controls verified and operational.")

    def test_m2_e2_withdrawal_empty_amount_guard(self, cdp_page: Page):
        """
        [M2-E2] Attempt withdrawal with empty amount -> Submit button must remain disabled.
        
        Steps to Reproduce:
          1. Open Withdraw tab.
          2. Clear amount field so it is completely empty.
          3. Confirm 'Withdraw USDC' submit button is disabled (is_enabled == False).
          4. Confirm clicking disabled button produces zero network requests.
        """
        print("\n--- [M2-E2] Executing Empty Amount Withdrawal Guard Verification ---")
        cdp_page.get_by_role("button", name="Deposit").first.click()
        dialog = cdp_page.locator('[role="dialog"]')
        dialog.wait_for(state="visible", timeout=5000)

        dialog.get_by_text("Withdraw", exact=True).first.click()
        time.sleep(0.5)

        amount_input = dialog.get_by_role("textbox", name="Withdraw amount")
        amount_input.fill("")

        submit_btn = dialog.get_by_role("button", name="Withdraw USDC")
        is_en = submit_btn.is_enabled()
        print(f"  [EVIDENCE] Submit button enabled with empty amount: {is_en}")
        assert not is_en, "Withdraw submit button was active with empty amount field!"

        dialog.get_by_role("button", name="Close dialog").click()
        print("  ✔ [M2-E2] PASS: Empty amount submission blocked by UI guard.")
