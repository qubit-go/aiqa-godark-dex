
# Module 2 Worksheet — Funds & Balances

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 50–65 min
Goal: work the funding screens — amount entry, validation, fees, quick-fill — confirm every balance surface in the app agrees with what's actually on chain, then take funds back out again.

## Before you start

Complete Module 1 first — you need a signed-in session so your GoDark wallet exists before you fund it.
Get test funds into your wallet before you start this module. Accounts are not funded automatically. Three steps:
Copy your GoDark wallet address from the app.
Paste it into the faucet at https://faucet.godark-dex.com/ and request test USDC.
Confirm the balance appears in the GoDark UI — this is your wallet balance.
Leave the deposit itself for M2-A2. Steps 1 to 3 are all you need before starting; the deposit is the first real exercise of this module.
Funds sitting in your wallet are not tradable. Nothing in Modules 3 onward will work until you've completed the deposit at M2-A2.
You can only fund once. You'll receive enough to work through every module comfortably, so there's no need to be sparing — but there's no second allocation, so don't discard the account or switch wallets partway through.
Flow E needs a withdrawable balance and a whitelisted destination address. Complete M8-B1 first if you haven't.
Have some existing transaction history in the account so Flow C has rows to check.
DevTools open. Flows D and E need the Network tab.
A calculator. Several steps check a displayed figure against arithmetic.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick the box only if all parts match, and say which part failed if one does.
In the report form pick Module = M2 — Funds & Balances and Step = the exact step (e.g. M2-B2). Both fields are required.
One line = one report. Keep summaries short (e.g. "M2-B2: header and Wallet Holdings disagree by 40 USDC").
Where a step asks you to compare two figures, record both. A balance mismatch is only actionable with the actual numbers.

## Scope notes (do NOT report these as bugs)

Funding is a one-time action per account. A second faucet request being refused is expected behaviour, not a bug.
Your wallet balance and your trading balance are two different numbers, and they are expected to differ. Funds only become tradable once you've deposited them. Don't report the two disagreeing — do report either one being wrong on its own terms.
Deposit and withdrawal routes present fees differently. There is no universal "receive equals send minus fees" rule, and a route that shows no fee field is not automatically wrong.
Several steps ask you to reconcile balances. Where a term isn't exposed anywhere in the UI or a documented public example, say which term was missing rather than substituting a zero.

## Flow A — Deposit

M2-A1 Open the Assets or funding surface from navigation, start entering a deposit amount, then close or navigate away using every available control → Expected: the surface closes cleanly, leaves no spinner running, and either preserves the draft or clearly discards it according to the navigation behaviour it implements. No modal dimming or unsaved-change confirmation is required unless one is present. Report a surface you can't close, or one that leaves a spinner behind.
M2-A2 Do your deposit here as the first real exercise of this screen: read the wallet balance shown for the selected asset, deposit part of it into your trading wallet — leave enough behind to run A3 and A4 — then read both balances again → Expected: the wallet balance matches what the faucet sent, the deposit confirms, your trading balance increases by the deposited amount, and your wallet balance decreases by it. Both figures update once the deposit completes rather than needing a refresh. Record all four numbers: wallet and trading balance, before and after. Report a deposit that confirms without moving either figure, or a total that doesn't reconcile.
M2-A3 In the amount field, enter each of these in turn: letters, zero, a negative number, an amount larger than your balance, a value with more decimals than the asset supports (USDC is 6), and finally a valid amount → Expected: non-numeric rejected, zero and negative rejected, over-balance blocked with a clear error, decimals respecting asset precision, valid amount accepted. Note anything that got through, and try pasting as well as typing.
M2-A4 Identify every quick-fill control the deposit form actually renders. For each one, check the amount it populates → Expected: the populated amount equals that control's displayed fraction of the spendable wallet balance, respects asset precision and fees, and stays synchronized with manual input both ways. Record your balance and what each control filled in. If no quick-fill control is rendered, record that and move on — don't report it missing.
M2-A5 For each available deposit route, enter two valid amounts and record every fee or receive estimate the route exposes → Expected: any displayed estimate updates with the amount and matches that route's quoted network or bridge calculation. CCTP and Solana paths present fees differently. Don't require a fee field or a receive field on a route that doesn't expose one.

## Flow B — Balance accuracy

M2-B1 With no trades open, check Account Metrics against your funded balance — Available Balance and P&L → Expected: Available matches your actual balance, P&L is $0 with no trades, and nothing looks like a placeholder or demo figure. Report any value that looks fabricated, and say where you saw it.
M2-B2 Record every balance component the frontend or a documented account-read example exposes — header bar, Account Metrics, Wallet Popover, Wallet Holdings — before and after one deposit, one order reservation and cancellation, and one completed fill → Expected: displayed totals move in the expected direction at each step, no component changes twice for the same event, and the public example output agrees with the UI at equivalent timestamps. Note which surfaces show your wallet balance and which show your trading balance; each must be right for what it claims to show and unambiguous about which it means. Reconcile an exact equation only where every term is exposed — otherwise list the terms you couldn't see and test direction instead. Report the exact figure from each surface if any disagree.
M2-B3 With your own position open, record equity, position margin, working-order reserves, and every fee or funding adjustment exposed in the UI or a documented public account-read example → Expected: Available Balance updates without a refresh and agrees across those surfaces. Equity minus margin used is not the whole formula — collateral is also reserved for working orders, and fees, realised PnL and funding all apply. Reconcile the full equation only if every term is exposed; otherwise verify direction and deltas and list the terms you couldn't see.

## Flow C — History

M2-C1 Complete an action, then open Account Overview → Transaction History. Then close the browser tab entirely and reopen the app → Expected: the entry appears with the correct Type, amount, timestamp and status, is findable under the relevant filter tab, and is still there after the tab close. Report a missing entry, a wrong type, or rows that vanish when the tab closes.
Note on realised PnL: realised PnL and the entries in Transaction History are related but not the same figure — PnL is settled against your balance, while history records the individual movements. Reconcile them at equivalent timestamps rather than expecting a line-for-line match.

## Flow D — Failure states

M2-D1 Go offline (DevTools → Network → Offline), open the deposit flow, enter a valid amount, and attempt confirmation → Expected: the operation is not reported as successful, no balance moves, and the UI leaves any pending state with a readable network error. A disabled Confirm button is acceptable but not required — don't report a live button as a defect on its own. Report a submission that appears to go through.
M2-D2 Block the wallet or identity provider and begin a fresh login — DevTools → Network, find a request to the wallet/identity provider, right-click → Block requests → Block request domain → Expected: provisioning times out according to the client configuration, shows a readable error and a retry action, and recovers once the provider is restored. It must not crash, create duplicate identities, or show the account as ready before provisioning succeeds. Don't assert a 35-second milestone or a forced reload — record the timing you see.

## Flow E — Withdrawal

Withdrawal is enabled for this round. These steps are deliberately open-ended: record what the build actually does rather than assuming a particular control set or limit.
M2-E1 Find the withdrawal surface from navigation, then inventory what it renders — destination field, amount field, asset or network selector, any quick-fill control, any fee or receive estimate, and the submit control → Expected: the surface opens cleanly and every control you list is usable. Record the controls actually present — the rest of this flow tests only what you find here. Report a surface you can't reach from navigation, or a control that renders but does nothing.
M2-E2 In the amount field, enter letters, zero, a negative number, more than your withdrawable balance, and more decimal places than the asset supports; then enter a valid amount → Expected: each invalid entry is refused or flagged before submission with a readable reason, and the valid one is accepted. Record what you entered and what came back for each. Don't assume a particular minimum, maximum or precision — record the limits the UI enforces.
M2-E3 Submit to a whitelisted destination, then attempt one that isn't whitelisted → Expected: the whitelisted destination is accepted and the other is refused with a reason naming the whitelist. If this build doesn't enforce a whitelist on withdrawals, record that plainly rather than reporting it as a defect. Cross-reference M8-B1, which covers whitelist entry persistence.
M2-E4 If the surface exposes a fee or receive estimate, enter two different valid amounts and record every figure shown for each → Expected: any displayed estimate updates with the amount and is internally consistent. Don't require a fee field, a receive field, or a send-minus-fee relationship on a route that doesn't expose one.
M2-E5 Advance a valid withdrawal to the point of submission → Expected: a 2FA challenge is presented and the withdrawal can't complete without passing it. Record the challenge method you were given.
M2-E6 Complete one small withdrawal, recording your balances before and after, then open Transaction History → Expected: the balance moves in the expected direction by the expected amount; an entry appears with the correct type, amount, timestamp and status; and the two agree at equivalent timestamps. Record all figures. If the withdrawal settles asynchronously, record the state shown while pending rather than treating pending as a failure.
M2-E7 Start a withdrawal, then go offline or block the withdrawal request domain in DevTools before confirmation completes → Expected: it isn't reported as successful, no balance moves, and the UI leaves any pending state with a readable error. Restore connectivity and confirm from Transaction History that no duplicate or partial withdrawal was created, before retrying manually.