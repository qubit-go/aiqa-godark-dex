#!/usr/bin/env python3
"""
Diagnostic Experiment: Can a Human-Established Session Survive Playwright Replay?

Mission:
Determine whether Cloudflare Turnstile & GoDark authentication can be satisfied
via persisted browser storage (storage_state.json) or if Cloudflare enforces
dynamic/browser-fingerprint bindings that defeat standard session replay.

Features & Anti-Detection Fixes:
1. Real Google Chrome (`channel="chrome"`): Uses the real installed Google Chrome at
   `/Applications/Google Chrome.app` (v154) instead of the flagged "Chrome for Testing".
2. Removes Automation Flag: `ignore_default_args=["--enable-automation"]` removes
   the "Chrome is being controlled by automated test software" bar.
3. Disables Automation Controlled: `--disable-blink-features=AutomationControlled`
   ensures `navigator.webdriver` is False.
4. CDP Mode (`--cdp`): Allows connecting directly to an independently launched Chrome
   instance started with `--remote-debugging-port=9222`.

Execution Pipeline:
Step 1: Human Bootstrap (Headed Browser)
  - Launch real Google Chrome in headed mode.
  - Navigate to https://app.godark-dex.com/.
  - Wait for human to complete Cloudflare Turnstile & log in.
  - Confirm user is on the authenticated application.
  - Save fresh storage_state.json (cookies + localStorage).
  - Terminate browser context & process.

Step 2: Isolated Session Replay (Brand New Context)
  - Launch a completely new Playwright Chromium/Chrome instance.
  - Initialize context with storage_state.json.
  - Navigate directly to https://app.godark-dex.com/.
  - Evaluate whether session survives or Turnstile re-challenges.
"""

import sys
import os
import time
import json
import argparse
import urllib.request
from typing import Dict, Any, List, Optional

try:
    from playwright.sync_api import sync_playwright, Page, BrowserContext, Browser
except ImportError:
    print("[ERROR] Playwright is not installed in the current Python environment.")
    print("Please run this script using:")
    print("  /Users/abhishek/anaconda3/bin/python3 test_session_survival.py")
    sys.exit(1)


TARGET_URL = "https://app.godark-dex.com/"
DEFAULT_STORAGE_PATH = "aiqa/sessions/storage_state_fresh.json"
CANONICAL_STORAGE_PATH = "aiqa/sessions/storage_state.json"
CDP_URL = "http://127.0.0.1:9222"


class Style:
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    CYAN = "\033[36m"
    MAGENTA = "\033[35m"


def print_banner(step_num: int, title: str):
    print(f"\n{Style.CYAN}{'=' * 80}{Style.RESET}")
    print(f"{Style.BOLD}[STEP {step_num}] {title}{Style.RESET}")
    print(f"{Style.CYAN}{'=' * 80}{Style.RESET}\n")


def inject_stealth_scripts(context: BrowserContext):
    """Overrides navigator properties to mask automated execution."""
    context.add_init_script("""
        // Mask navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });

        // Mock window.chrome runtime
        window.chrome = {
            app: { isInstalled: false },
            runtime: {
                OnInstalledReason: { INSTALL: "install" },
                PlatformArch: { ARM: "arm", X86_64: "x86-64" },
                PlatformNaclArch: { ARM: "arm", X86_64: "x86-64" },
                PlatformOs: { MAC: "mac" },
                RequestUpdateCheckStatus: { NO_UPDATE: "no_update" }
            }
        };

        // Realistic navigator.languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en']
        });

        // Mock plugins array length
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });
    """)


def inspect_cookies(cookies: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyzes cookies for Cloudflare Turnstile clearance and auth tokens."""
    has_cf_clearance = False
    has_cf_bm = False
    cf_clearance_details = {}
    auth_cookies = []

    for c in cookies:
        name = c.get("name", "")
        if name == "cf_clearance":
            has_cf_clearance = True
            cf_clearance_details = {
                "name": name,
                "domain": c.get("domain"),
                "path": c.get("path"),
                "expires": c.get("expires"),
                "httpOnly": c.get("httpOnly"),
                "secure": c.get("secure"),
                "sameSite": c.get("sameSite"),
                "value_prefix": c.get("value", "")[:16] + "..." if c.get("value") else ""
            }
        elif name.startswith("__cf"):
            has_cf_bm = True
        elif any(k in name.lower() for k in ("token", "session", "jwt", "auth", "godark", "user")):
            auth_cookies.append(name)

    return {
        "total_cookies": len(cookies),
        "has_cf_clearance": has_cf_clearance,
        "has_cf_bm": has_cf_bm,
        "cf_clearance_details": cf_clearance_details,
        "auth_cookies": auth_cookies
    }


def check_turnstile_challenge(page: Page) -> Dict[str, Any]:
    """Detects whether Cloudflare Turnstile challenge is active on the page."""
    title = page.title()
    url = page.url
    
    title_challenge = "Just a moment..." in title or "Attention Required" in title or "Cloudflare" in title
    turnstile_iframes = page.locator("iframe[src*='challenges.cloudflare.com']").count()
    has_cf_token_param = "__cf_chl_rt_tk" in url

    body_text = page.locator("body").inner_text() if page.locator("body").count() > 0 else ""
    body_challenge = any(
        phrase in body_text
        for phrase in ("Verify you are human", "Cloudflare", "Enable JavaScript and cookies to continue")
    ) and (title_challenge or has_cf_token_param)

    is_challenged = title_challenge or turnstile_iframes > 0 or has_cf_token_param

    return {
        "is_challenged": is_challenged,
        "title": title,
        "url": url,
        "turnstile_iframes": turnstile_iframes,
        "title_challenge": title_challenge,
        "body_challenge": body_challenge,
        "has_cf_token_param": has_cf_token_param
    }


def is_cdp_available(url: str = CDP_URL) -> bool:
    """Checks if a remote debugging Chrome instance is running on the specified URL."""
    try:
        req = urllib.request.Request(f"{url.rstrip('/')}/json/version", headers={"User-Agent": "AIQA-Probe/1.0"})
        with urllib.request.urlopen(req, timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def step1_cdp_bootstrap(storage_path: str, cdp_url: str = CDP_URL) -> bool:
    """
    Connects to a real Google Chrome instance launched independently via:
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir="$HOME/.aiqa_chrome_profile"
    Dumps storage_state.json directly from the native browser process.
    """
    print_banner(1, f"CDP Connection to Native Chrome ({cdp_url})")

    if not is_cdp_available(cdp_url):
        print(f"{Style.RED}❌ No running Chrome detected at {cdp_url}!{Style.RESET}\n")
        print("Please launch real Google Chrome from your terminal using this exact command:\n")
        cmd = f'open -na "Google Chrome" --args --remote-debugging-port=9222 --user-data-dir="{os.path.expanduser("~")}/.aiqa_chrome_profile" "{TARGET_URL}"'
        print(f"  {Style.CYAN}{cmd}{Style.RESET}\n")
        print("Then re-run this script with --cdp.")
        return False

    with sync_playwright() as p:
        print(f"Connecting to real Chrome via CDP ({cdp_url})...")
        browser = p.chromium.connect_over_cdp(cdp_url)
        context = browser.contexts[0] if browser.contexts else browser.new_context()

        # Find GoDark page or active page
        page = None
        for p_cand in context.pages:
            if "godark" in p_cand.url.lower():
                page = p_cand
                break
        if not page and context.pages:
            page = context.pages[0]
        elif not page:
            page = context.new_page()
            page.goto(TARGET_URL)

        print(f"Active Page URL:   {Style.GREEN}{page.url}{Style.RESET}")
        print(f"Active Page Title: {Style.GREEN}{page.title()}{Style.RESET}\n")

        print(f"{Style.CYAN}{'-' * 80}{Style.RESET}")
        print(f"{Style.BOLD}[ACTION REQUIRED IN GOOGLE CHROME]{Style.RESET}")
        print("  1. In the Chrome window, complete Cloudflare Turnstile if prompted.")
        print("  2. Log in / connect your test account.")
        print("  3. Ensure you have reached the active application dashboard/trade screen.")
        print(f"{Style.CYAN}{'-' * 80}{Style.RESET}\n")

        try:
            input(f"{Style.BOLD}👉 Press ENTER here in the terminal once login is complete in Chrome: {Style.RESET}")
        except EOFError:
            print("Non-interactive input detected; waiting 30 seconds for manual login...")
            time.sleep(30)

        # Refresh page URL / title view
        try:
            print(f"Post-Login URL:   {Style.GREEN}{page.url}{Style.RESET}")
            print(f"Post-Login Title: {Style.GREEN}{page.title()}{Style.RESET}")
        except Exception:
            pass

        # Extract and save state
        cookies = context.cookies()
        c_stats = inspect_cookies(cookies)
        print(f"\nExtracted Session Metrics:")
        print(f"  Total Cookies:         {Style.BOLD}{c_stats['total_cookies']}{Style.RESET}")
        print(f"  cf_clearance Cookie:   {Style.GREEN if c_stats['has_cf_clearance'] else Style.RED}{'PRESENT' if c_stats['has_cf_clearance'] else 'MISSING'}{Style.RESET}")
        if c_stats['has_cf_clearance']:
            print(f"    Details:             {c_stats['cf_clearance_details']}")

        os.makedirs(os.path.dirname(os.path.abspath(storage_path)), exist_ok=True)
        context.storage_state(path=storage_path)
        print(f"\n{Style.GREEN}✔ Saved fresh session state to: {storage_path}{Style.RESET}")

        if storage_path != CANONICAL_STORAGE_PATH:
            try:
                context.storage_state(path=CANONICAL_STORAGE_PATH)
                print(f"{Style.GREEN}✔ Also mirrored to canonical session path: {CANONICAL_STORAGE_PATH}{Style.RESET}")
            except Exception as e:
                pass

        # Note: Do not call browser.close() so the user's running Chrome instance remains open
        print(f"{Style.DIM}Detached from Chrome CDP. (Chrome window remains open){Style.RESET}\n")

    return True


def step1_human_bootstrap(storage_path: str, target_url: str, use_real_chrome: bool = True) -> bool:
    """
    Step 1: Runs Playwright in a headed browser using Real Google Chrome.
    Human completes Turnstile and logs in.
    Saves fresh storage_state.json.
    """
    print_banner(1, "Human Bootstrap & Session Acquisition (Real Google Chrome)")
    print(f"Target URL:              {Style.BOLD}{target_url}{Style.RESET}")
    print(f"Target Storage Output:   {Style.BOLD}{storage_path}{Style.RESET}")
    print(f"Browser Engine:          {'Real Google Chrome (/Applications/Google Chrome.app)' if use_real_chrome else 'Playwright Chromium'}")
    print("\nLaunching browser in HEADED mode (stealth flags applied)...\n")

    launch_kwargs: Dict[str, Any] = {
        "headless": False,
        "ignore_default_args": ["--enable-automation"],
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-infobars"
        ]
    }
    if use_real_chrome and os.path.exists("/Applications/Google Chrome.app"):
        launch_kwargs["channel"] = "chrome"

    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(**launch_kwargs)
        context: BrowserContext = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
        )
        inject_stealth_scripts(context)
        page: Page = context.new_page()

        # Check navigator.webdriver status
        page.goto("about:blank")
        is_webdriver = page.evaluate("navigator.webdriver")
        print(f"Automation flag verification: navigator.webdriver = {is_webdriver} (expected False/None)")

        print(f"Navigating to {target_url}...")
        try:
            page.goto(target_url, timeout=30000, wait_until="domcontentloaded")
        except Exception as e:
            print(f"{Style.YELLOW}Navigation notice: {e}{Style.RESET}")

        print(f"\n{Style.CYAN}{'-' * 80}{Style.RESET}")
        print(f"{Style.BOLD}[ACTION REQUIRED IN BROWSER WINDOW]{Style.RESET}")
        print("  1. Complete Cloudflare Turnstile ('Verify you are human') if presented.")
        print("  2. Connect wallet / log in with your test credentials.")
        print("  3. Ensure you have reached the active application dashboard/trade screen.")
        print(f"{Style.CYAN}{'-' * 80}{Style.RESET}\n")

        print(f"{Style.YELLOW}Waiting for you to complete authentication in the browser...{Style.RESET}")
        try:
            input(f"{Style.BOLD}👉 Press ENTER here in the terminal once you are fully logged in and can see the app: {Style.RESET}")
        except EOFError:
            print("Non-interactive terminal detected; waiting 45 seconds for Turnstile completion...")
            time.sleep(45)

        time.sleep(2)
        final_url = page.url
        final_title = page.title()
        print(f"\nPost-Login Status:")
        print(f"  URL:   {Style.GREEN}{final_url}{Style.RESET}")
        print(f"  Title: {Style.GREEN}{final_title}{Style.RESET}")

        ch_state = check_turnstile_challenge(page)
        if ch_state["is_challenged"]:
            print(f"\n{Style.RED}⚠️ WARNING: Browser appears to still be on Cloudflare challenge screen ({final_title}).{Style.RESET}")
            cont = input("Do you still want to save storage state? (y/n): ").strip().lower()
            if cont != "y":
                browser.close()
                return False

        cookies = context.cookies()
        c_stats = inspect_cookies(cookies)

        print(f"\nExtracted Session Metrics:")
        print(f"  Total Cookies:         {Style.BOLD}{c_stats['total_cookies']}{Style.RESET}")
        print(f"  cf_clearance Cookie:   {Style.GREEN if c_stats['has_cf_clearance'] else Style.RED}{'PRESENT' if c_stats['has_cf_clearance'] else 'MISSING'}{Style.RESET}")
        if c_stats['has_cf_clearance']:
            print(f"    Details:             {c_stats['cf_clearance_details']}")
        print(f"  Identified Auth Tags:  {c_stats['auth_cookies'] or 'None identified'}")

        os.makedirs(os.path.dirname(os.path.abspath(storage_path)), exist_ok=True)
        context.storage_state(path=storage_path)
        print(f"\n{Style.GREEN}✔ Successfully saved fresh session state to: {storage_path}{Style.RESET}")

        if storage_path != CANONICAL_STORAGE_PATH:
            try:
                context.storage_state(path=CANONICAL_STORAGE_PATH)
                print(f"{Style.GREEN}✔ Also updated canonical session path: {CANONICAL_STORAGE_PATH}{Style.RESET}")
            except Exception as e:
                print(f"{Style.DIM}Could not mirror to canonical path: {e}{Style.RESET}")

        print("\nClosing initial browser instance...\n")
        browser.close()

    return True


def step2_session_replay(storage_path: str, target_url: str, headless: bool = False, use_real_chrome: bool = True) -> str:
    """
    Step 2: Starts a completely new browser context using storage_state.json.
    Navigates directly to the target page to test session survival.
    Returns: "CASE_A" (Survived) or "CASE_B" (Turnstile Re-Challenged).
    """
    print_banner(2, "Isolated Session Replay in Brand New Context")
    print(f"Using Persisted State:   {Style.BOLD}{storage_path}{Style.RESET}")
    print(f"Target URL:              {Style.BOLD}{target_url}{Style.RESET}")
    print(f"Headless Mode:           {headless}")
    print(f"Browser Engine:          {'Real Google Chrome (/Applications/Google Chrome.app)' if use_real_chrome else 'Playwright Chromium'}")
    print("\nLaunching fresh browser process (clean memory / isolated context)...\n")

    if not os.path.exists(storage_path):
        print(f"{Style.RED}Error: Storage state file not found at {storage_path}{Style.RESET}")
        return "ERROR_NO_FILE"

    with open(storage_path, "r", encoding="utf-8") as f:
        stored_data = json.load(f)

    cookie_count = len(stored_data.get("cookies", []))
    origins_count = len(stored_data.get("origins", []))
    print(f"Hydrating context with {cookie_count} cookies and {origins_count} origin storage entries.")

    launch_kwargs: Dict[str, Any] = {
        "headless": headless,
        "ignore_default_args": ["--enable-automation"],
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-infobars"
        ]
    }
    if use_real_chrome and os.path.exists("/Applications/Google Chrome.app"):
        launch_kwargs["channel"] = "chrome"

    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(**launch_kwargs)
        context: BrowserContext = browser.new_context(
            storage_state=storage_path,
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
        )
        inject_stealth_scripts(context)
        page: Page = context.new_page()

        print(f"Navigating to {target_url} using replayed session cookies...")
        t0 = time.time()
        try:
            page.goto(target_url, timeout=15000, wait_until="domcontentloaded")
        except Exception as e:
            print(f"{Style.DIM}Navigation finished with: {e}{Style.RESET}")

        print("Waiting 5s for client-side routing & Turnstile challenge checks...")
        time.sleep(5)
        duration = time.time() - t0

        final_url = page.url
        final_title = page.title()
        ch_state = check_turnstile_challenge(page)

        print(f"\nReplay Observation ({duration:.1f}s):")
        print(f"  Final URL:             {Style.BOLD}{final_url}{Style.RESET}")
        print(f"  Final Page Title:      {Style.BOLD}{final_title}{Style.RESET}")
        print(f"  Turnstile Challenge:   {Style.RED if ch_state['is_challenged'] else Style.GREEN}{'ACTIVE / PRESENT' if ch_state['is_challenged'] else 'NOT TRIGGERED'}{Style.RESET}")
        print(f"  Turnstile Iframes:     {ch_state['turnstile_iframes']}")

        has_app_root = page.locator("#root").count() > 0 or page.locator("header").count() > 0
        has_login_btn = page.locator("text='Connect Wallet'").count() > 0 or page.locator("text='Log In'").count() > 0
        has_wallet_addr = page.locator("[data-testid*='wallet']").count() > 0 or page.locator("[data-testid*='account']").count() > 0

        print(f"  Application DOM Root:  {Style.GREEN if has_app_root else Style.RED}{'FOUND' if has_app_root else 'MISSING'}{Style.RESET}")
        print(f"  Wallet Connect Prompt: {'PRESENT' if has_login_btn else 'ABSENT'}")
        print(f"  Account/Wallet Widget: {'FOUND' if has_wallet_addr else 'NOT DETECTED'}")

        print(f"\n{Style.CYAN}{'=' * 80}{Style.RESET}")
        print(f"{Style.BOLD}DIAGNOSTIC EXPERIMENT VERDICT:{Style.RESET}")
        print(f"{Style.CYAN}{'=' * 80}{Style.RESET}")

        if not ch_state["is_challenged"] and "Just a moment" not in final_title:
            verdict = "CASE_A"
            print(f"\n{Style.GREEN}{Style.BOLD}✅ CASE A: SESSION SURVIVED PLAYWRIGHT REPLAY!{Style.RESET}")
            print(f"{Style.GREEN}   The Cloudflare Turnstile challenge was NOT re-triggered.{Style.RESET}")
            print(f"{Style.GREEN}   The replayed storage_state (cf_clearance + cookies) successfully bypassed anti-bot mitigation.{Style.RESET}")
            print(f"\n{Style.BOLD}Architectural Implication:{Style.RESET}")
            print("  AIQA's core challenge is SESSION ACQUISITION, NOT SESSION REPLAY.")
            print("  Once a valid storage_state.json is seeded, Playwright execution against GoDark works cleanly.")
        else:
            verdict = "CASE_B"
            print(f"\n{Style.RED}{Style.BOLD}❌ CASE B: TURNSTILE RE-CHALLENGED UPON REPLAY!{Style.RESET}")
            print(f"{Style.RED}   Even with fresh storage_state.json, Cloudflare intercepted the replay with a challenge.{Style.RESET}")
            print(f"\n{Style.BOLD}Architectural Implication:{Style.RESET}")
            print("  Cloudflare Turnstile is enforcing identity factors BEYOND persisted cookies/localStorage:")
            print("    1. TLS Fingerprint / JA3 binding")
            print("    2. Playwright automation artifacts (navigator.webdriver, DevTools protocol signatures)")
            print("    3. IP address or client network binding")
            print("  Repeating storage_state capture alone will not solve live test execution.")

        print(f"{Style.CYAN}{'=' * 80}{Style.RESET}\n")

        time.sleep(5)
        browser.close()

    return verdict


def main():
    parser = argparse.ArgumentParser(description="Test whether human-established GoDark sessions survive Playwright replay.")
    parser.add_argument("--target-url", type=str, default=TARGET_URL, help=f"Target URL (default: {TARGET_URL})")
    parser.add_argument("--storage-state", type=str, default=DEFAULT_STORAGE_PATH, help=f"Output storage path (default: {DEFAULT_STORAGE_PATH})")
    parser.add_argument("--replay-only", action="store_true", help="Skip Step 1 (human bootstrap) and test existing storage_state.json directly")
    parser.add_argument("--headless-replay", action="store_true", help="Run Step 2 (replay) in headless mode (default: headed)")
    parser.add_argument("--use-chromium", action="store_true", help="Use bundled Chrome for Testing instead of real Google Chrome")
    parser.add_argument("--cdp", action="store_true", help="Connect to an independently launched real Google Chrome running on port 9222")
    parser.add_argument("--cdp-url", type=str, default=CDP_URL, help=f"CDP URL (default: {CDP_URL})")
    args = parser.parse_args()

    use_real_chrome = not args.use_chromium

    print(f"\n{Style.BOLD}AIQA Phase 8.5 Diagnostic: Human Session Survival Test{Style.RESET}")
    print(f"Python Executable: {sys.executable}")
    print(f"Target:            {args.target_url}")
    print(f"Browser Mode:      {'CDP Remote Debugging' if args.cdp else ('Real Google Chrome' if use_real_chrome else 'Chrome for Testing')}")

    if not args.replay_only:
        if args.cdp:
            success = step1_cdp_bootstrap(args.storage_state, args.cdp_url)
        else:
            success = step1_human_bootstrap(args.storage_state, args.target_url, use_real_chrome=use_real_chrome)

        if not success:
            print("[ABORTED] Step 1 bootstrap was cancelled or failed.")
            return

    step2_session_replay(args.storage_state, args.target_url, headless=args.headless_replay, use_real_chrome=use_real_chrome)


if __name__ == "__main__":
    main()
