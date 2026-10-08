
# Module 1 Worksheet — Onboarding, Session & Access

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 40–55 min
Goal: get into GoDark, confirm the session holds up across refresh, expiry and logout, then break the auth path on purpose and confirm it fails cleanly.

## Before you start

A supported desktop browser, and DevTools open — you'll need the Network and Application tabs.
An email address you can receive mail at, for Dynamic sign-in.
No real funds are needed — this is testnet. Do not use a mainnet wallet with real assets.

## How to use this sheet

Work top to bottom. Each line is one action and the behavior you should see.
Several steps bundle a few related checks. Tick the box only if all parts match. If one part fails, leave it unticked, file that part, and say which part in your summary.
In the report form pick Module = M1 — Onboarding, Session & Access and Step = the exact step (e.g. M1-C1). Both fields are required.
One line = one report. Keep summaries short (e.g. "M1-C1: no readable error, spinner never resolves").

## Scope notes (do NOT report these as bugs)

No KYC / identity check, sanctions screening, or geofence on testnet.
The sign-in surface belongs to Dynamic and cannot be changed by us. Where a step covers sign-in or account creation, judge it only on whether the action errors or fails — don't report a missing message, a missing control, or particular timing.
Step numbering has gaps where steps were retired. That's expected; use the ID as printed.

## Flow A — Sign in and session integrity

M1-A1 Sign in with email via Dynamic → Expected: sign-in completes, an embedded wallet address appears in the header, and balance surfaces load with no console errors.
M1-A2 Refresh the page (F5) → Expected: you stay logged in with no re-signing. Wallet address and balances return, and the orders and positions widgets populate rather than sitting on placeholders.
M1-A4 Log out, then try to place an order, cancel an order, and close a position → Expected: each action is blocked and no order or position state changes. The controls are simply disabled — there is no "Please log in" message, and its absence is not a bug. If DevTools shows a public WebSocket rejection, record it and expect 7001 NOT_AUTHENTICATED; if the UI blocks the action before a frame is sent, a readable sign-in message is enough. Report a control that stays live, an action that partially completes, or a request that fires while logged out.
M1-A5 While logged out, walk the app and inspect every panel that would normally show account data — balance, orders, positions, account metrics, points, referral, tier progress → Expected: no real account values anywhere; placeholders or empty states only. Report any surface showing a live value, a cached value from a previous session, or an identifier such as a referral code.

## Flow B — Session and token failure

M1-B1 Clear the site cookies (DevTools → Application) while the app stays open, then take an action needing auth. Then, separately, log the same account out from a second browser and keep using the first tab → Expected: trading stops, protected HTTP calls return 401 when made, and any visible protocol error for an expired session is 3008 SESSION_EXPIRED — never 3009, which is decryption failure only. The client must not silently restore an invalid session. Report either case where you can keep trading.
M1-B2 Configure a public SDK example with a malformed token, then with your own expired or revoked token, and connect to wss://api.godark-dex.com/ws/v1 → Expected: authentication fails, commands are not accepted, and visible admission output reports 7001 NOT_AUTHENTICATED. Retries are bounded rather than looping indefinitely or leaving an apparently usable socket. Do not alter token claims or use anyone else's token.

## Flow C — Backend and network faults

How to disable the backend: DevTools → Network → find any request to the backend (e.g. a POST to api.godark-dex.com) → right-click → Block requests → Block request domain. That blocks every backend call and mimics the backend being down. Uncheck it in the request-blocking panel to restore.
M1-C1 Block the backend domain, then attempt a fresh login and watch for the timeout → Expected: login does not complete, and a readable connection error surfaces within about 8 seconds. You should not end up holding a wallet address with no working session. Report the state you actually land in — specifically whether a wallet address is displayed while the backend is unreachable, and what the app lets you do from there. Report silent failures, indefinite spinners, or raw error objects.
M1-C2 Unblock, throttle the network, and log in fresh so wallet provisioning is delayed beyond its configured request timeout → Expected: the UI leaves the pending state, shows a readable provisioning error, offers a retry path, and recovers once connectivity returns — without creating duplicate wallets or leaving a partially authenticated account. Don't assert a 35-second milestone or a forced reload; record the timing you actually see. Report a crash, an uncaught error, or a dead end with no retry path.

## Flow D — Request validation

M1-D1 At the Dynamic sign-in step, submit a malformed email (test@, test @mail.com, empty, 300 characters). Then start signup again using an email already registered to your account. Then, using an API tool, send a login request with missing or wrong fields, and separately with an empty body → Expected: every case either errors or fails to create a new account. Because the sign-in surface is Dynamic's, don't assert a particular message, control or timing — an already-registered email returning you to your existing account is acceptable. Record the HTTP status and response body for each API case — a malformed body and an invalid token do not fail the same way. Report anything returning 2xx that produces a usable session for credentials that shouldn't have one.