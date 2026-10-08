
# Module 5 Worksheet — Order Management & Positions

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 65–80 min
Goal: manage orders after they're placed, follow a position from open to close, then deliberately break things and confirm every failure surfaces a clear reason instead of a stuck screen.

## Before you start

Complete Modules 1 through 4 first.
DevTools open with the Network tab visible. Flow D needs request blocking.
You'll need more working orders than a single cancel-all request can contain for B1, so plan to place a batch of small resting limit orders.
You'll need several positions open, including at least two at once for F3. Keep them small.
A calculator for Flow E.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick only if all parts match, and say which part failed if one does.
In the report form pick Module = M5 — Order Management & Positions and Step = the exact step (e.g. M5-D3). Both fields are required.
One line = one report. Keep summaries short (e.g. "M5-D3: cancel of terminal order returned no code").
Always record the actual wire or REST code you observed, including when it differs from the code named in the step. A different code is a finding, not a reason to skip the report.
Where a step gives you a formula, show your working. A PnL or liquidation-price bug is only actionable with the numbers.

## Scope notes (do NOT report these as bugs)

Never try to stop, slow or fault a shared service. Where a step needs a failure, interrupt your own browser connection — DevTools offline mode or request-domain blocking. Nothing in this module requires server logs, internal state, or an induced backend fault.
Use only your own orders and positions. Don't guess another user's order ID or probe orders you can't see.
A request the browser blocked will not return an HTTP status or a server error envelope. That's expected.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — Working orders and history

M5-A1 Place several orders of different types, then open the Working Orders tab → Expected: all open orders listed with correct details, updating in real time as things change. Report a missing order, a wrong detail, or a list that only updates on refresh.
M5-A2 With a mix of filled and unfilled orders, check the Fill / Order Price column, then refresh the page → Expected: filled orders show their fill price and it persists through the refresh; unfilled orders show their order price; Order History survives with everything previously placed still visible. Report a fill price that appears then vanishes, or history that empties out.
M5-A3 Trigger a safe rejection on one of your own orders, let the toast go or dismiss it, then open order history → Expected: the row retains a readable reason and enough order identity to correlate it with the acknowledgement you saw. If the public response or SDK output includes a numeric code and a symbolic name, record and reconcile both; a UI row exposing only human-readable text need not carry a numeric code. Report a failure with no reason available once the toast has gone.

## Flow B — Cancel and modify

M5-B1 Cancel an open working order. Then create more working orders than one cancel-all request can contain, invoke Cancel All once, and watch the acknowledgements and updates → Expected: a single cancel removes the order from Working Orders and puts it in Order History as Cancelled. Cancel All either clears the full supported batch, or continues through bounded batches until complete, clearly reporting any remainder or failure. No order may be orphaned. Don't require exactly ten per action — the batch size depends on the client and server command limit. Record how many you created, how many cleared per action, and what was reported.
M5-B2 Modify the price on an open limit order → Expected: the price updates and the order stays in Working Orders at the new price. Report a modify that silently fails, cancels the order instead, or leaves two orders behind.
M5-B3 Place an order likely to fill soon, then try to cancel it as it's filling → Expected: one outcome or the other, never a stuck state. If it filled first, "Cannot cancel - order already filled". If the cancel won, the order is removed and no position opened. On a partial fill, the remainder is cancelled and the filled portion becomes a position. Record which outcome you got.

## Flow C — Duplicate submission

M5-C1 Double-submit one UI action — double-click the Buy button, then try again with rapid repeated clicks while the first submit is in flight → Expected: only one logical order is created, the button disables immediately, and balance is deducted once. If the second frame is suppressed client-side, no error is required. If the same client order id does reach the server twice, 2004 DUPLICATE_ORDER_ID is a valid response and must not create a second order — this step tests idempotency, not the absence of that code. Do not require REST 1404. Record how many orders appeared and any code you got.
M5-C2 Place five separate orders in quick succession, then read each order ID from the Status column in Working Orders or Order History → Expected: all five created, each with a unique order ID, total margin locked equal to the sum, and no race-condition errors. Record all five IDs and the margin figures.

## Flow D — Rejections and failures

M5-D3 Using only your own account, copy the ID of one of your already-terminal orders from the Status column, then try to cancel or modify it → Expected: it fails without changing any active order, and exposes 2003 ORDER_NOT_FOUND where the public response includes a protocol code. An unexpected public failure may instead expose 9999 INTERNAL_ERROR, which is reserved for exactly that. Do not require REST 1400, and don't guess another user's order ID. Record the code you got.
M5-D4 Submit a market or FOK order beyond available depth → Expected: it is not reported as fully filled. A liquidity rejection carries 2005 INSUFFICIENT_LIQUIDITY; an unfillable FOK may instead carry 2025 FOK_NOT_FILLED where that more specific rule applies. Do not require REST 1407. Record the code and the depth you were trading against.
M5-D5 Log out or revoke your own session in another tab, then submit a small order from the stale tab or a public SDK example → Expected: the request fails, the client stops trading and requires reauthentication or renewal, and a retry does not duplicate the order. Where a visible protocol code is returned, expect 3008 SESSION_EXPIRED — 3009 is decryption failure only, so don't manufacture an encryption-key mismatch to reach it. Record the code.
M5-D6 Block the backend and try to trade. DevTools → Network, find a request to the backend, right-click → Block requests → Block request domain → Expected: the app detects the disconnection quickly, shows a clear error, disables the Buy/Sell buttons so they can't be clicked, shows network status as Disconnected, and won't let you submit. Report buttons that stay live, an order that appears to submit, or a UI that looks normal while disconnected. Unblock when done.

## Flow E — Position data

M5-E1 Place an order that fills, then open the Open Positions tab → Expected: the position appears immediately after the fill. The table shows Symbol, Side, Leverage, Entry Price, Mark Price, Size, Value, Margin, Margin Alert, UPL, Liq. Price, ADL and TP/SL. Unrealised PnL is the column labelled UPL — it is present, not missing. Report a missing column, a blank field, or a position that only shows up after a refresh.
M5-E2 Check the unrealised PnL against the arithmetic: PnL = (Mark Price − Entry Price) × Size, sign-adjusted for your side → Expected: the displayed UPL matches your calculation. Record entry, mark, size, side, displayed UPL and your calculated PnL. Report a mismatch, or a value with the wrong sign for your direction.
M5-E3 Watch the margin health indicator while the mark price moves, then refresh → Expected: the ratio or health percentage updates live, the visual indicator moves green → amber → red as risk increases, updates land within a few seconds, the value survives the refresh, and it appears in both the Open Positions table and Account Metrics. Report an indicator that's stuck, only moves on refresh, or disagrees between the two places.

## Flow F — Closing and reducing

M5-F1 Close a position using the Close button → Expected: it closes at market price and the realised PnL is added to your balance. Record your balance before and after, and the PnL shown. Report a close leaving a residual position, or a balance that doesn't move by the PnL.
M5-F2 Open a position, then partially close it — take 1 BTC down to 0.5 BTC. There is no dedicated partial-close control: place an order on the opposite side for less than your position size (a long of 0.3 BTC is partially closed by shorting any amount under 0.3) → Expected: the partial close executes, the size reduces to exactly what you asked for, and the remainder stays open with its entry price intact. Report a partial close that shuts the whole position, or leaves a size you didn't ask for.
M5-F3 With at least two of your own positions open, invoke Close All Positions and confirm → Expected: closing generates independent reduce-only market orders, so use only the public acknowledgements, fills, position rows and history to verify each position is tracked separately, no position flips direction, and the final table reflects the actual fills. Any position left unclosed stays visible with a readable reason. Reconcile realised PnL from the exposed fill data rather than expecting one combined figure. Record each position, its fills and its PnL.
M5-F4 With a long position open, place a Reduce Only sell larger than your position size → Expected: only the position size executes — you close the position and no short opens. Reduce Only cannot flip your direction, and its status is clearly indicated on the order. Report a Reduce Only order that reverses your position or opens one from flat.

## Flow G — Margin and liquidation

M5-G1 With a position open, add margin to it → Expected: the margin is added and the liquidation price moves further away from the mark. Record the liquidation price before and after, and how much margin you added. Report a liquidation price that doesn't move, or moves the wrong way.
M5-G2 Get a position into a state where a margin banner or alert is showing, then refresh → Expected: the banner persists while the alert condition is active. Report a banner that vanishes on refresh while the position is still at risk, or one that persists after the risk has cleared.
M5-G3 Open a long and note its liquidation price, then a short, then change the leverage on each → Expected: the price is calculated dynamically — below entry on a long, above entry on a short — and recalculates each time leverage changes. It is never a fixed number, never blank, never --. Record the liquidation price at three different leverage settings.