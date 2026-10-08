
# Module 8 Worksheet — Account, Settings & Guide

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 60–75 min
Goal: create and manage API keys, work every Settings tab, check your account records, sessions and referral surfaces, then run the platform tour.

## Before you start

Complete the earlier modules first. You need trading activity in the account — filled orders across at least two markets — so history has something to show.
An API client — Postman, Insomnia, or curl — for Flow A.
Somewhere to open a CSV and a PDF, for Flow D.
A second browser for Flow C, and a phone if you can manage it for C5.
You'll log out for E3, so save that until you've finished the rest.
Keep any API key you create. You'll need it for the SDK and API work later.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick only if all parts match, and say which part failed if one does.
In the report form pick Module = M8 — Account, Settings & Guide and Step = the exact step (e.g. M8-A2). Both fields are required.
One line = one report. Keep summaries short (e.g. "M8-A2: Create button stays enabled after submit, key created twice").
Never put a real API key or secret in a bug report. Describe what happened — "the key was created", "the secret stayed visible" — and redact any screenshot. Don't paste values.
Several steps test whether something actually reached the server rather than just changed on screen. The check is always the same: do the thing, refresh, see whether it survived.

## Scope notes (do NOT report these as bugs)

Use only credentials, keys, sessions and wallets you own. Never borrow another account's credentials, and never ask for an administrator to change something on your behalf — where a step needs a credential revoked or restricted, do it yourself through the public settings flow, and if that isn't offered, mark the step conditional and move on.
Referrals show your unique code, total referrals and total earned. A breakdown of where those earnings came from is not implemented — don't report the missing per-source metrics.
You will stay on the basic tier for the whole programme. Bootcamp volume isn't enough to move up, so don't report being unable to reach a higher tier, and don't test tier-specific benefits you don't have.
2FA management is out of scope. There is no surface for enrolling, resetting, disabling or recovering 2FA in this build, and its absence is known — don't report it. C-flow and F-flow steps that encounter a 2FA gate only ask you to confirm the gate exists; you don't need to pass the challenge.
Steps C7 and C8 sit next to an irreversible action. Read them before you start them.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — API keys

M8-A1 From a documented public example or a DevTools request made by your own account, remove the bearer token and call the same protected REST endpoint → Expected: it returns HTTP 401, returns no protected data, and exposes edge code 1401 where the response includes a code. Do not require 1004 — that is MPC_TIMEOUT and belongs to a different failure. Record the endpoint, the actual code, and the HTTP status. Don't probe another account. Report a protected endpoint returning data without a token — that's the highest-severity finding available in this module.
M8-A2 Create an API key, watching the Create button closely as you submit, and check the screen for duplicate controls → Expected: the key generates, appears in the management list, shows a success confirmation, and can be copied (verify by pasting). The Create button disables or disappears after submission with loading then success feedback, the close (✕) icon doesn't overlap it, and only one Create API Key button exists on the screen. Report a button that stays live after submit, and say whether clicking again created a second key.
M8-A4 Revoke an API key, and try dismissing the confirmation → Expected: a confirmation modal opens first, the key is only revoked after you confirm, and dismissing leaves the key intact. Report a revoke that happens immediately with no confirmation.
M8-A6 Create a key so the secret is displayed, then navigate to a different Settings tab and come back → Expected: the secret is hidden once you've left the tab, or dismisses on a timer. It should not still be on screen where anyone walking past could read it. Report a secret that stays visible across tab navigation.
M8-A7 If the public settings UI lets you create your own restricted credential, use it for a documented operation outside its granted permission. Then block the keys request domain and try to open the tab and create a key → Expected: the restricted call returns HTTP 403, performs no action, and exposes edge code 1403 where present. Do not require 1006 — that is MPC_OPS_LIMIT_EXCEEDED. The blocked-domain case shows a message in the modal explaining the failure rather than a blank modal or an unresolving spinner. If participant-managed scopes aren't available in this build, mark the permission branch conditional and move on — don't borrow credentials or request an admin change. Record the code and the operation you tried. Report a call that succeeds despite lacking the scope. Unblock afterwards.

## Flow B — Persistence

M8-B1 Add an entry to the Address Whitelist, watching the Network tab, then refresh. Then add an API key too and refresh, log out, and log back in → Expected: adding a whitelist entry fires a request and persists server-side rather than only updating local state, and both the key and the whitelist entry survive a refresh, a logout and a fresh login. Say whether a request fired, which items survived, and at which step anything disappeared. An entry that vanishes on refresh was never saved. (M2-E3 covers whether the whitelist is actually enforced at withdrawal — this step is only about persistence.)

## Flow C — Sessions and account controls

M8-C1 Sign in on a second browser, then open Settings → Sessions and end the other session from the list → Expected: the Sessions tab lists every active session on the account, each as its own row, with your current session clearly marked and distinguishable from the others. Ending one signs that browser out and its authenticated calls are rejected. There is no "log out from all devices" control in this build — don't report it missing. Report a session that stays active after you end it, or a list showing only your current browser.
M8-C2 Look for the ability to link an additional wallet → Expected: either you can link one with a confirmation step, or single-wallet-only is clearly documented in the UI. Report a linking flow that starts but can't be completed.
M8-C3 With sessions open in two different browsers, compare each row's browser and OS label against the browser it was actually created from, and each row's timestamp against the wall-clock time you signed in → Expected: labels match reality, timestamps match, and the timezone is labelled and consistent across rows. Record what each row claimed and what was actually true. Report a row attributing a session to the wrong browser, or an unlabelled timezone.
M8-C4 From session A, revoke session B, then refresh Settings → Sessions. Then log out of A and open Settings → Sessions from B → Expected: the revoked row is gone or clearly marked revoked and the count decrements; and after self sign-out, A's own row is removed from the list. Report a row that lingers after revoke, a count that doesn't move, or your own entry surviving a sign-out.
M8-C5 Sign in on the mobile web app, then open Settings → Sessions on desktop → Expected: a distinct row appears identifying the mobile device. This one needs a phone — if you don't have one available, skip it and say so rather than reporting a failure.
M8-C6 Sign in from a third browser, leave it idle until its token expires, then re-check the list → Expected: the expired session no longer appears as active. Record roughly how long you left it. Cross-reference M1-B1, which covers the same expiry from the client side.
M8-C7 Open Settings → Account → Manage account → Danger zone and read what's there. Stop at that screen. → Expected: a "Close account" row appears under Danger zone with a permanence warning and a Close button. Do not click through the flow. Closing is permanent, and a closed account can't be reused for the rest of the programme — so this step is a read-only check of the entry point and its warning copy. Quote the warning text you see.
M8-C8 Open Danger zone → Close, then click "Keep account" at the first step. Reload and re-check Settings → Account → Expected: the modal dismisses cleanly, nothing changes, the account is fully functional, and no partial-close flag is set anywhere. Do not advance past the first step to test this. Report any state change at all after dismissing.

## Flow D — Account data

M8-D1 Open Settings → Account Management and read your account ID and email, using the copy button next to the ID → Expected: both displayed in full rather than truncated, and the copy button copies the actual complete value (paste to verify). Report a truncated ID with no way to see the whole thing, or a copy that returns a shortened version.
M8-D2 Download your Account Data as CSV, then as PDF, and open both → Expected: real files download and open, containing your actual statement data. Report a success toast with no file, an empty or malformed file, or a PDF that won't open.

## Flow E — Settings navigation

M8-E1 Read every Settings tab label with the language set to something other than English → Expected: all labels translated, including Address Whitelisting and Account Data. List any label still in English.
M8-E2 Open a Settings tab that isn't the first, close Settings, reopen it. Then narrow the browser to a mobile width and try to reach every tab → Expected: it returns to the tab you were last on (or reset behaviour is clearly intended — it should not always snap back to linked-wallet), and at mobile width all tabs are reachable by swipe or chevron with the last tab not clipped. Say what it did, and screenshot any tab you can't reach with the pixel width.
M8-E3 Log out, then try to open Settings. Then log back in and open every modal and popup in Settings → Expected: gating is consistent — either every sensitive tab is blocked, or you get a Guide-only mode, not a mix where the Guide is public and some tabs are gated inconsistently. Every modal has a working close button and closes cleanly after an action. List which tabs you could reach while logged out, and which modals you checked. Report any modal you can only escape by refreshing.

## Flow F — History and activity

M8-F1 Open the Activity tab → Expected: real login history showing previous sessions, not just your current one. Say how many entries you saw and whether any predate today's session. Report a single row that's just your current browser.
M8-F3 Open Settings → Audit Log → Expected: the log content is gated — you see an "Unlock audit log" control rather than open content, confirming a challenge stands between you and the entries. You don't need to pass the challenge; confirming the gate exists is the check. Report audit entries readable with no gate at all.

## Flow G — Referrals

M8-G1 Open the referrals area and find your code, check your statistics, then use the Share on X button → Expected: a unique code displayed, a QR code generated, and a referral link containing your code; total referrals and total earned both displayed and accurate; Share on X opens a share dialog pre-populated with a referral message and a link carrying your code. There is one share control, not a set — don't report other networks as missing. Record the figures. Report a missing QR code, a count clearly wrong against your activity, or a share link without your code.

## Flow H — Platform tour

M8-H1 Find the Platform Tour, run it, and use every control — Next, Back, and Skip, trying Skip from the first step and from the middle → Expected: the tour option is visible and reachable, Next advances, Back returns to previous sections, and Skip exits at any point. Report a tour you can't find (say where you looked), a control that does nothing, a tour you can't exit, or a step that won't go back.