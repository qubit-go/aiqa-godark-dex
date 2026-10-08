
# Module 7 Worksheet — Interaction, Connection & Resilience

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 55–70 min
Goal: work the interactive parts of the interface, then break your own connection in every way you can and confirm the app tells you the truth about it — no false "Connected", no fake success messages, no orders that look placed but aren't.

## Before you start

Complete the earlier modules first. You need to be comfortable placing, editing and cancelling orders.
Have working orders and an open position in place before you start — most of Flow E acts on existing orders.
DevTools open throughout: Network tab (offline mode and request blocking) and Console tab.
Two ways to break the connection — you'll use both:
Go offline: DevTools → Network → set throttling to Offline. Kills all network access, like unplugging wifi.
Block the backend: DevTools → Network, find a request to the backend, right-click → Block requests → Block request domain. Blocks only backend calls while the rest of the page keeps working. Unblock afterwards.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick only if all parts match, and say which part failed if one does.
In the report form pick Module = M7 — Interaction, Connection & Resilience and Step = the exact step (e.g. M7-E1). Both fields are required.
One line = one report. Keep summaries short (e.g. "M7-E1: 'Leverage updated' toast shown while offline").
The failure we care most about is a false success. Any time the app says something worked while you were disconnected, that's a high-value report — quote the exact message.
Restore your connection between steps unless a step says otherwise.

## Scope notes (do NOT report these as bugs)

You interrupt only your own browser connection. Nothing here asks you to stop a service, kill a process, saturate a queue or read a server log — and you must not attempt any of those. Offline mode and request-domain blocking are the whole toolkit.
A request your browser blocked will not come back with an HTTP status or a server error envelope. That's expected, not a finding.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — Navigation and copy

M7-A1 From the Docs page click Trade, then the GoDark logo. Then click the Docs link in the navigation bar. Then in the referral area click View referral terms → Expected: every one navigates where it says, without needing the browser back button, and the destinations actually load. Say which of the four failed, if any.
M7-A2 Find every copy button in the app and use each one, pasting the result to verify — referral code, order ID, wallet address, referral link, and any others → Expected: each copies the right value and shows a success toast. Critically, the success feedback should only appear if the copy actually worked. List every button you tried and whether the paste matched. Report any button claiming success while leaving the clipboard empty — that's the failure mode we most want.

## Flow B — Input validation and error quality

M7-B1 In the quantity field enter letters, symbols, a negative, zero, and a valid decimal. Then on a Limit order enter zero, a negative, an unrealistic price far from market, and a valid price → Expected: non-numeric, negative and zero rejected in both; valid decimals and prices accepted; the unrealistic price shows a warning. Note anything that got through, try pasting as well as typing, and record what counted as "unrealistic".
M7-B2 Trigger a validation error on the price field and leave it alone → Expected: the message stays visible until you fix the problem, the field is highlighted in red, and the error persists until a valid price is entered. Report an error that fades on its own, or a field that isn't visibly marked.
M7-B3 Trigger several different error toasts — insufficient balance, invalid input, a failed action — and read each closely → Expected: plain language, no technical jargon, a clear explanation of what went wrong and what to do, and no request_id in the toast. Internal codes may appear in the API response in DevTools, but not in the toast. Quote the exact text of anything unclear. Report raw error objects, internal bucket names, or stack traces reaching the user.
M7-B4 Switch the language to Hindi and walk the whole interface — header, trade panel, order tables, modals, settings, error messages → Expected: the entire interface is localised with no untranslated English strings. List the specific screens or elements that didn't translate, individually rather than as one report.

## Flow D — Connection honesty

M7-D2 While offline, try to trade → Expected: trading actions are blocked. Report any that appears to go through.
M7-D4 Check in DevTools → Network → WS that the trading socket connects to wss://api.godark-dex.com/ws/v1 — the testnet target for this programme. Then go offline briefly and restore, watching the Console and Network during the cycle → Expected: it connects to that endpoint; reconnection is automatic and orderly, with data streams, order book and trades resuming without a manual refresh and without an unbounded reconnect loop. If authentication is rejected, expect 7001 NOT_AUTHENTICATED; if the session has expired, 3008 SESSION_EXPIRED. Record the WebSocket URL and any code you saw. Report a connection to an unexpected host, or a reconnect loop — say roughly how many attempts per minute.
M7-D5 Stay logged in on the trade page and leave it completely untouched until the idle heartbeat closes the connection. Separately, open the app in two tabs and place an order in one → Expected: the idle connection auto-reconnects and streams resume without a manual refresh; and the order appears in both tabs with balances in sync. The idle check takes patience — start it and go do something else.

## Flow E — Actions while offline

M7-E1 Go offline, then attempt each of the following in turn. Watch for false success messages.
Click Close and then Close All on an open position
Cancel a working order from the orders table
Edit a working order's price or quantity and click Save
Change leverage on a symbol and click Save
Open the Tier and Points panels
Look at the trade panel's Place / Buy / Sell control
→ Expected: every action is blocked or gives a friendly offline message, with no jargon like "edge ws". The position stays open, the order remains, edited values stay unchanged, no false "Leverage updated", Tier and Points show a clear unavailable message rather than a blank panel or a stale figure presented as current, and the Place control shows as disconnected and is disabled. Report each false success separately, quoting the message — those are the findings that matter here.

## Flow F — Failures mid-action

M7-F1 Start placing an order, then go offline just after you click. Then start cancelling a position or order and drop the connection before it completes → Expected: a controlled error and the UI recovers rather than hanging — no stuck Submitting state. Note the final state of each, and after reconnecting check whether the action actually went through. Report a UI left inconsistent.
M7-F2 Block the trading request or WebSocket domain in your own browser, then attempt a small placement → Expected: it fails closed with a readable retry or unavailable state, and no locally invented resting order. Record any protocol or HTTP envelope actually returned before you blocked — accept 1500 INTERNAL, 1502 BAD_GATEWAY or 1503 SERVICE_UNAVAILABLE. There is no 1501 — never require it. A browser-blocked request need not produce a server code at all. Restore connectivity and reconcile your public order state afterwards. Record what you saw.
M7-F3 Modify one of your own stale or risk-invalid working orders, and separately use offline mode during the save → Expected: no false success, and the original order stays visible when the modification fails. Record any visible public code: 2003 ORDER_NOT_FOUND, 2001 RISK_CHECK_FAILED, or 3008 SESSION_EXPIRED as applicable. Note that 2001 is RISK_CHECK_FAILED, not a generic order rejection, and 3009 is decryption failure — don't induce one to obtain it. Record the code.

## Flow G — Recovery and integrity

M7-G2 Refresh the page while the open-orders snapshot is slow or failing — throttle heavily, or block the backend as it loads. Then place several orders and refresh normally → Expected: a graceful waiting state that recovers once the connection is back, and all orders still visible after a normal refresh with no data loss. Report a permanently empty order table, an error it never recovers from, or anything missing after reload.

## Flow H — Card

Card is a pre-launch placeholder. There's no working card product, so this is short: check the modal behaves and that nothing behind it is live.
M7-H1 Click Card in the sidebar, close it with the X, reopen and press Esc, then reopen and Tab through it — all while watching the Console → Expected: the modal opens with the background dimmed, the title reads Card, the sidebar item highlights; X and Esc both close it and return you to the prior screen; focus stays trapped inside the modal rather than escaping to the page behind; the close button is keyboard-reachable; and no console errors on open or close. Paste any error.
M7-H2 With the Card modal open, look for any actionable control — Apply, Link Card, Activate. Then clear the Network tab, reopen the modal, and watch → Expected: no live controls unless deliberately enabled, no wallet signature prompt from clicking anything present, and no calls to a card or spend backend on load. Report any live control and exactly what happened when you clicked it, and list any requests that fire. A wallet signature prompt from a pre-launch page is the highest-value finding here.
M7-H3 Look at the card graphic, then narrow the browser to tablet and mobile widths. Then log out and open Card again → Expected: the graphic loads with no broken image, the GoDark G logo visible, ANONYMOUS emboss readable, scaling responsively rather than stretching or clipping. Logged out, either the Coming Soon content shows without a wallet or you're asked to log in — either way no crash and no blank screen. Screenshot any width where the card breaks.