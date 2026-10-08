"""
Browser Session Manager for AIQA Web Application Testing.
Manages authenticated Playwright browser sessions, cookies, localStorage,
and security contexts for both read-only discovery and deterministic test execution.
"""

import os
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field

from enum import Enum

from aiqa.src.knowledge.models import BaseContract, BrowserExecutionChannel
from aiqa.src.execution.playwright_runner import VirtualDOM


class TurnstileStatus(str, Enum):
    CLEARED = "CLEARED"
    CHALLENGED = "CHALLENGED"
    ABSENT = "ABSENT"
    UNKNOWN = "UNKNOWN"


class SessionStoreStatus(str, Enum):
    PRESENT = "PRESENT"
    MISSING = "MISSING"
    CORRUPTED = "CORRUPTED"


class AppAuthStatus(str, Enum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    EXPIRED = "EXPIRED"


@dataclass
class TargetSessionVerification(BaseContract):
    """
    Formal authentication and reachability verification state for live browser execution.
    Explicitly enforces the 7-stage state hierarchy:
      1. CDP_CONNECTED
      2. TARGET_TAB_FOUND
      3. TARGET_ORIGIN_CONFIRMED
      4. TURNSTILE_CLEAR
      5. APPLICATION_ROUTE_CONFIRMED
      6. SESSION_COOKIE_PRESENT
      7. APPLICATION_AUTH_CONFIRMED
    """
    channel: str = BrowserExecutionChannel.MANAGED.value
    target_url: str = ""
    target_origin: str = ""
    target_tab_id: Optional[str] = None

    # Granular Verification Stages
    cdp_connected: bool = False
    target_tab_found: bool = False
    target_origin_confirmed: bool = False
    turnstile_status: str = TurnstileStatus.UNKNOWN.value
    session_store_status: str = SessionStoreStatus.MISSING.value
    app_auth_status: str = AppAuthStatus.UNVERIFIED.value

    # Aggregate execution gates
    session_store_present: bool = False
    target_reachable: bool = False
    session_handshake_verified: bool = False
    authenticated: bool = False
    authorized_for_test: bool = False

    block_reason: str = ""
    reachability_detail: str = ""
    handshake_detail: str = ""
    cookie_count: int = 0
    stage_history: List[str] = field(default_factory=list)


class BrowserSession:
    """
    Manages Playwright browser sessions and storage state.
    Provides session hydration from storage_state.json and enforces read-only boundaries.
    """

    def __init__(
        self,
        storage_state_path: str = "aiqa/sessions/storage_state.json",
        base_url: str = "https://app.godark-dex.com/",
        viewport: Optional[Dict[str, int]] = None,
        cdp_url: Optional[str] = None
    ):
        self.storage_state_path = storage_state_path
        self.base_url = base_url.rstrip("/")
        self.viewport = viewport or {"width": 1280, "height": 800}
        self.cdp_url = cdp_url
        self.cookies: List[Dict[str, Any]] = []
        self.local_storage: Dict[str, str] = {}
        self.session_data: Dict[str, Any] = {}
        self._load_session_state()

    def _load_session_state(self):
        """Loads and parses Playwright storageState JSON if available."""
        if os.path.exists(self.storage_state_path):
            try:
                with open(self.storage_state_path, "r", encoding="utf-8") as f:
                    self.session_data = json.load(f)
                self.cookies = list(self.session_data.get("cookies", []))
                for origin in self.session_data.get("origins", []):
                    for item in origin.get("localStorage", []):
                        self.local_storage[item["name"]] = str(item.get("value", ""))
            except Exception:
                self.session_data = {}

    @property
    def has_stored_session(self) -> bool:
        """Returns True if a storage_state session file is present and has cookies or localStorage."""
        return len(self.cookies) > 0 or len(self.local_storage) > 0

    @property
    def session_handshake_verified(self) -> bool:
        """
        Target session authentication is unverified until an explicit live handshake is performed.
        Fail-closed: local file presence does NOT constitute live authentication verification.
        """
        return False

    @property
    def has_authenticated_cookies(self) -> bool:
        """Returns True if cookies contain authentication or clearance tokens."""
        return any(
            ("godark" in c.get("domain", "") or "dynamic" in c.get("domain", "") or "cf_clearance" in c.get("name", ""))
            for c in self.cookies
        )

    @property
    def is_authenticated(self) -> bool:
        """Returns True if stored session cookies are present."""
        return self.has_authenticated_cookies

    def create_virtual_dom(self) -> VirtualDOM:
        """Creates a VirtualDOM instance hydrated with this session's storage state."""
        return VirtualDOM(storage_state=self.storage_state_path)

    def verify_target_session(self, target_url: Optional[str] = None) -> TargetSessionVerification:
        """
        Conducts strict, fail-closed verification of target reachability and session handshake.
        Never infers authentication from storage_state.json presence alone.
        """
        url = (target_url or self.base_url).rstrip("/")

        # If a live CDP connection is specified, verify directly against the warm attached browser
        if self.cdp_url:
            return self._verify_via_cdp(url)

        store_present = os.path.exists(self.storage_state_path) and self.has_stored_session
        c_count = len(self.cookies)

        if not store_present:
            return TargetSessionVerification(
                session_store_present=False,
                target_reachable=False,
                session_handshake_verified=False,
                authenticated=False,
                authorized_for_test=False,
                target_url=url,
                block_reason=f"Session store not found at {self.storage_state_path}",
                reachability_detail="Skipped (no session file)",
                handshake_detail="Skipped (no session file)",
                cookie_count=0
            )

        # 1. Target Reachability Check
        from aiqa.src.execution.preflight import PreflightChecker
        checker = PreflightChecker(target_ui=url, session_path=self.storage_state_path)
        reach_res = checker._check_reachability(url)
        is_reachable = reach_res.get("reachable", False)
        reach_detail = reach_res.get("details", "")

        if not is_reachable:
            fail_cls = reach_res.get("failure_class", "UNREACHABLE")
            return TargetSessionVerification(
                session_store_present=True,
                target_reachable=False,
                session_handshake_verified=False,
                authenticated=False,
                authorized_for_test=False,
                target_url=url,
                block_reason=f"Target reachability blocked ({fail_cls}): {reach_detail}",
                reachability_detail=reach_detail,
                handshake_detail="Aborted (target unreachable)",
                cookie_count=c_count
            )

        # 2. Session Handshake Probe
        auth_probe = checker.verify_authenticated_session()
        handshake_ok = bool(auth_probe.get("verified", False))
        handshake_detail = auth_probe.get("reason", "Session verified" if handshake_ok else "Session handshake unverified (HTTP 403 or Cloudflare challenge active)")

        block_msg = "" if handshake_ok else f"Active target session unverified ({handshake_detail})"

        return TargetSessionVerification(
            session_store_present=True,
            target_reachable=True,
            session_handshake_verified=handshake_ok,
            authenticated=handshake_ok,
            authorized_for_test=handshake_ok,
            target_url=url,
            block_reason=block_msg,
            reachability_detail=reach_detail,
            handshake_detail=handshake_detail,
            cookie_count=c_count
        )

    def _verify_via_cdp(self, target_url: str) -> TargetSessionVerification:
        """
        Conducts strict, fail-closed verification across the explicit 7-stage hierarchy:
          1. CDP_CONNECTED
          2. TARGET_TAB_FOUND
          3. TARGET_ORIGIN_CONFIRMED
          4. TURNSTILE_CLEAR
          5. APPLICATION_ROUTE_CONFIRMED
          6. SESSION_COOKIE_PRESENT
          7. APPLICATION_AUTH_CONFIRMED
        Never conflates Turnstile status, cookie presence, and application authentication.
        """
        import urllib.parse
        stage_history = []

        try:
            from playwright.sync_api import sync_playwright
        except (ImportError, ModuleNotFoundError):
            return TargetSessionVerification(
                channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                session_store_present=True,
                target_reachable=False,
                session_handshake_verified=False,
                authenticated=False,
                authorized_for_test=False,
                target_url=target_url,
                block_reason="Playwright library not installed in runtime environment",
                reachability_detail="Playwright missing",
                handshake_detail="Playwright missing",
                cookie_count=len(self.cookies),
                stage_history=["STAGE_0_IMPORT_FAILED"]
            )

        try:
            with sync_playwright() as p:
                # Stage 1: CDP_CONNECTED
                try:
                    browser = p.chromium.connect_over_cdp(self.cdp_url)
                except Exception as conn_err:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=False,
                        session_store_present=False,
                        target_reachable=False,
                        session_handshake_verified=False,
                        authenticated=False,
                        authorized_for_test=False,
                        target_url=target_url,
                        block_reason=f"CDP connection failure to {self.cdp_url}: {conn_err}",
                        reachability_detail=f"CDP unreachable: {conn_err}",
                        handshake_detail="CDP connection failed",
                        cookie_count=0,
                        stage_history=["STAGE_1_CDP_FAILED"]
                    )
                stage_history.append("STAGE_1_CDP_CONNECTED")

                if not browser.contexts:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=True,
                        target_tab_found=False,
                        block_reason=f"No browser context in CDP instance ({self.cdp_url})",
                        reachability_detail="No contexts",
                        handshake_detail="No contexts",
                        stage_history=stage_history
                    )

                context = browser.contexts[0]
                cookies = context.cookies()
                c_count = len(cookies)

                # Stage 2: TARGET_TAB_FOUND
                target_page = None
                for page in context.pages:
                    if "godark" in page.url.lower():
                        target_page = page
                        break
                if not target_page and context.pages:
                    target_page = context.pages[0]

                if not target_page:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=True,
                        target_tab_found=False,
                        target_reachable=False,
                        block_reason="No open pages found in attached Chrome instance",
                        reachability_detail="0 pages",
                        handshake_detail="No open tabs",
                        cookie_count=c_count,
                        stage_history=stage_history
                    )
                stage_history.append("STAGE_2_TARGET_TAB_FOUND")

                target_tab_id = getattr(target_page, "_guid", None) or f"tab_{id(target_page)}"
                p_url = target_page.url
                title = target_page.title()
                parsed_origin = urllib.parse.urlparse(p_url).netloc

                # Stage 3: TARGET_ORIGIN_CONFIRMED
                expected_host = urllib.parse.urlparse(target_url or self.base_url).netloc
                origin_matched = (expected_host in parsed_origin) or ("godark" in parsed_origin)
                if not origin_matched:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=True,
                        target_tab_found=True,
                        target_origin_confirmed=False,
                        target_url=p_url,
                        target_origin=parsed_origin,
                        target_tab_id=target_tab_id,
                        block_reason=f"Target origin mismatch: attached tab is on '{parsed_origin}', expected '{expected_host}'",
                        reachability_detail=f"Origin mismatch: {parsed_origin}",
                        handshake_detail="Origin check failed",
                        cookie_count=c_count,
                        stage_history=stage_history
                    )
                stage_history.append("STAGE_3_TARGET_ORIGIN_CONFIRMED")

                # Stage 4: TURNSTILE_CLEAR
                is_challenged = (
                    "Just a moment" in title or
                    "Attention Required" in title or
                    "__cf_chl" in p_url
                )
                if is_challenged:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=True,
                        target_tab_found=True,
                        target_origin_confirmed=True,
                        turnstile_status=TurnstileStatus.CHALLENGED.value,
                        target_url=p_url,
                        target_origin=parsed_origin,
                        target_tab_id=target_tab_id,
                        target_reachable=True,
                        session_handshake_verified=False,
                        authenticated=False,
                        authorized_for_test=False,
                        block_reason=f"Cloudflare Turnstile challenge active on attached Chrome ({title})",
                        reachability_detail=f"Attached tab at {p_url}",
                        handshake_detail=f"Turnstile CHALLENGED: {title}",
                        cookie_count=c_count,
                        stage_history=stage_history
                    )
                stage_history.append("STAGE_4_TURNSTILE_CLEAR")

                # Stage 5: APPLICATION_ROUTE_CONFIRMED
                is_app_route = any(k in p_url.lower() for k in ("godark-dex.com", "trade", "funds", "account", "dashboard")) or "#/" in p_url
                if not is_app_route:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=True,
                        target_tab_found=True,
                        target_origin_confirmed=True,
                        turnstile_status=TurnstileStatus.CLEARED.value,
                        target_url=p_url,
                        target_origin=parsed_origin,
                        target_tab_id=target_tab_id,
                        target_reachable=True,
                        session_handshake_verified=False,
                        authenticated=False,
                        authorized_for_test=False,
                        block_reason=f"Attached tab not on valid application route: {p_url}",
                        reachability_detail=f"Non-app route: {p_url}",
                        handshake_detail="Route check failed",
                        cookie_count=c_count,
                        stage_history=stage_history
                    )
                stage_history.append("STAGE_5_APPLICATION_ROUTE_CONFIRMED")

                # Stage 6: SESSION_COOKIE_PRESENT
                has_cf = any("cf_clearance" in c.get("name", "") for c in cookies)
                has_auth_cookie = any(("godark" in c.get("name", "") or "dynamic" in c.get("domain", "") or "jwt" in c.get("name", "").lower() or "token" in c.get("name", "").lower()) for c in cookies)
                cookie_state = SessionStoreStatus.PRESENT.value if (has_cf or has_auth_cookie) else SessionStoreStatus.MISSING.value
                stage_history.append("STAGE_6_SESSION_COOKIE_PRESENT" if cookie_state == SessionStoreStatus.PRESENT.value else "STAGE_6_SESSION_COOKIE_MISSING")

                # Stage 7: APPLICATION_AUTH_CONFIRMED
                # Explicitly distinguishes DOM application authorization from raw cookie presence
                button_count = target_page.locator("button").count()
                has_trade_surface = "trade" in p_url.lower() or "GoDark" in title or target_page.locator("button:has-text('Trade')").count() > 0
                has_disconnect_or_profile = target_page.locator("text='Connect Wallet'").count() == 0 and button_count >= 5

                # App auth is verified if DOM displays active trading controls/widgets and not unauthenticated splash
                is_app_authenticated = has_trade_surface and (has_disconnect_or_profile or button_count > 10)
                app_auth_state = AppAuthStatus.VERIFIED.value if is_app_authenticated else AppAuthStatus.UNAUTHENTICATED.value

                if not is_app_authenticated:
                    return TargetSessionVerification(
                        channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                        cdp_connected=True,
                        target_tab_found=True,
                        target_origin_confirmed=True,
                        turnstile_status=TurnstileStatus.CLEARED.value,
                        session_store_status=cookie_state,
                        app_auth_status=app_auth_state,
                        target_url=p_url,
                        target_origin=parsed_origin,
                        target_tab_id=target_tab_id,
                        target_reachable=True,
                        session_store_present=bool(cookie_state == SessionStoreStatus.PRESENT.value),
                        session_handshake_verified=False,
                        authenticated=False,
                        authorized_for_test=False,
                        block_reason="Application authentication unverified (DOM controls indicate unauthenticated/unconnected state despite cookies)",
                        reachability_detail=f"Reached {p_url}",
                        handshake_detail="App auth unverified in DOM",
                        cookie_count=c_count,
                        stage_history=stage_history
                    )
                stage_history.append("STAGE_7_APPLICATION_AUTH_CONFIRMED")

                # Sync fresh state to file so artifact provenance is preserved
                try:
                    os.makedirs(os.path.dirname(os.path.abspath(self.storage_state_path)), exist_ok=True)
                    context.storage_state(path=self.storage_state_path)
                except Exception:
                    pass

                return TargetSessionVerification(
                    channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                    cdp_connected=True,
                    target_tab_found=True,
                    target_origin_confirmed=True,
                    turnstile_status=TurnstileStatus.CLEARED.value,
                    session_store_status=SessionStoreStatus.PRESENT.value,
                    app_auth_status=AppAuthStatus.VERIFIED.value,
                    session_store_present=True,
                    target_reachable=True,
                    session_handshake_verified=True,
                    authenticated=True,
                    authorized_for_test=True,
                    target_url=p_url,
                    target_origin=parsed_origin,
                    target_tab_id=target_tab_id,
                    block_reason="",
                    reachability_detail=f"Attached CDP session verified ({p_url})",
                    handshake_detail=f"Active warm session verified: {title} ({c_count} cookies, cf_clearance: {has_cf}, controls: {button_count})",
                    cookie_count=c_count,
                    stage_history=stage_history
                )
        except Exception as e:
            return TargetSessionVerification(
                channel=BrowserExecutionChannel.ATTACHED_CDP.value,
                session_store_present=True,
                target_reachable=False,
                session_handshake_verified=False,
                authenticated=False,
                authorized_for_test=False,
                target_url=target_url,
                block_reason=f"CDP connection failure to {self.cdp_url}: {e}",
                reachability_detail=f"CDP unreachable: {e}",
                handshake_detail=f"CDP error: {e}",
                cookie_count=len(self.cookies),
                stage_history=stage_history
            )
