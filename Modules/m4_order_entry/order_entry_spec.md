
# Module 4 Worksheet — Order Entry & Order Types

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 70–85 min
Goal: work the order form until every pre-trade rule rejects what it should, then place every order type and time-in-force the platform supports.

## Before you start

Complete Modules 1 through 3 first.
DevTools open with the Network tab visible. Order traffic is encrypted — several steps ask you to confirm that sensitive order values are not readable on the wire, which is the opposite of pasting a payload. Never attempt to decrypt, decode or inspect the structure of an encrypted frame.
Keep order sizes small. You'll place a lot of them.
F1 needs a second tester. Coordinate in Discord before you start, or leave it and come back.
Several steps ask you to repeat the check in Basic mode. The Basic trade panel is a different component, so the same calculation has to be proved twice. When you report, always say which mode you were in.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick only if all parts match, and say which part failed if one does.
In the report form pick Module = M4 — Order Entry & Order Types and Step = the exact step (e.g. M4-B1). Both fields are required.
One line = one report. Keep summaries short (e.g. "M4-B1: order below minimum notional accepted").
Where a step names an error code, put the actual code in your report — including when it differs from the one listed here. A different code is a finding.
Where a step gives you a formula, show your working: the displayed figure, your calculated figure, and the inputs.

## Scope notes (do NOT report these as bugs)

Peg: only one peg behaviour is available in this build. Don't report missing peg variants.
GoDark is a dark pool. A market order fills against whatever is top of book. The price shown on screen is a reference only — your fill will differ from it, and that is not a bug.
There is no minimum fee floor in the system. Small orders pay a proportionally small fee rather than being rounded up or blocked.
Trading payloads are encrypted end to end. Order fields will not appear as cleartext in DevTools, and no REST trading response is available. That's by design — verifying that values are not readable is the check, and a missing plaintext payload is never a finding.
Quantity may be expressed as base size or as quote notional, depending on the unit mode. Don't assume a number in the size field is dollars.
Minimum notional, leverage caps and precision are instrument configuration. Read them from the instrument rather than testing against a number printed here.
Fee rate depends on your account tier and whether the order makes or takes liquidity.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — Leverage

M4-A1 Move the leverage slider across its full range, then set leverage numerically. Repeat in Basic mode. → Expected: every option from 1x to 10x is visible and selectable, the slider moves smoothly, and the handle position always matches the displayed value in both directions. Report missing steps, a handle that lags or snaps wrong, or a range stopping short — and say which mode.
M4-A2 Select a market with a known mark price, enter a size in each supported unit, and set two different leverage values. Repeat in Basic mode. → Expected: notional equals base quantity × the applicable estimate price, and initial margin equals notional ÷ leverage before fees and configured buffers. All dependent fields update in every rendered trade mode. Record the unit you used, the price, the size, the leverage and both computed figures. Report any field that stays static, or an arithmetic mismatch.
M4-A3 For several markets, attempt leverage above each configured maximum — by dragging, by typing, and through a direct order request. Confirm the cap applies in Basic and Balanced too. → Expected: each market has its own maximum and it's clearly displayed; the UI prevents or warns on a value above it; high leverage warns you; and a server-side rejection carries 2008 LEVERAGE_EXCEEDS_MAX. Record HTTP 400 or 422 where applicable. Do not require REST 1413. Record the actual code.

## Flow B — Size and validation

M4-B1 Read the selected instrument's minimum notional and current estimate price. Submit one order whose calculated notional falls below the minimum and one at or above it, in every supported size unit → Expected: the first fails, carrying 2013 BELOW_MIN_NOTIONAL when it's rejected server-side; the second doesn't fail for minimum notional. Also check whether the minimum is stated anywhere in the trading UI before you try. Record the instrument's minimum, the price, and the notional you calculated for each order. Report a below-minimum order that goes through, or a different threshold per unit.
M4-B2 Using an API client — not the browser — submit an order below minimum notional, then a separate request with a required field missing → Expected: the notional case returns 2013 BELOW_MIN_NOTIONAL if it reaches order validation; the malformed case identifies the bad field through HTTP 400 or 422, or WebSocket admission code 7103. Do not require 1430, and 1403 is the insufficient-permission envelope, not missing-field validation. Record both actual codes and which field was named. Order traffic from the web app is encrypted — don't try to run this from the Network tab.
M4-B3 Increase order size substantially — 10 ETH to 100 ETH — and watch margin requirement, position value and liquidation price. Then hold leverage steady and change quantity only. Repeat in Basic mode. → Expected: all three change proportionally with size, and all three respond to quantity as well as to leverage. Report any figure that stays fixed, moves the wrong way, or responds only to leverage.
M4-B4 Switch the order type between Market, Limit and Peg. Then, for each public order form or SDK example that exposes a minimum fill quantity, submit zero, a negative value, a value greater than the order size, an over-precision value, and a valid one → Expected: Market shows quantity and side only, Limit adds price, Peg shows quantity, offset and reference source. Minimum fill is a quantity in the order's size domain, not a percentage — only a positive, precision-valid quantity no greater than total order quantity may be accepted. Verify the acknowledgement or resulting order preserves the intended quantity after any visible unit conversion. Note which specific inputs got through, including anything pasted rather than typed.

## Flow C — Units, fees and funds

M4-C1 Place equivalent small orders in quote-notional and base-quantity modes → Expected: conversion uses the displayed execution estimate and instrument precision. Verify by comparing the values you entered against the UI estimate, the acknowledgement, and the resulting order or fill. In DevTools Network, confirm the sensitive order values are not readable as cleartext in the trading frame. Record what you entered and what came back in each mode. Report a unit selection that's ignored, or a conversion using a stale estimate. Do not decrypt, decode or inspect ciphertext structure.
M4-C2 For limit, market, base-sized and quote-sized orders as the current trade form renders them, check the estimated notional. Then in Basic mode enter a limit price and quantity and read the estimated order value → Expected: estimated notional uses the appropriate limit price, execution estimate, or entered quote amount depending on the order — a market order uses an execution estimate, and a quote-sized order already expresses notional. The displayed fee uses your applicable account tier and expected maker/taker role, and updates when size or price changes. Record your tier, the order type, each size and fee, and your own calculation.
M4-C3 Submit an order whose initial margin exceeds your free collateral → Expected: it does not open or rest. A server rejection carries 2002 INSUFFICIENT_COLLATERAL, and the UI or SDK exposes a readable insufficient-balance or collateral message. Do not require REST 1410. Record the actual code. Report an order that submits and only fails silently.
M4-C4 Place a market order and watch Account Metrics as it fills, then check Available Balance and Margin Used once the position is open → Expected: metrics update immediately — Available Balance, Margin usage, spot balance if applicable, P&L impact — and afterwards Available has decreased with Margin Used reflecting the locked margin. Record both figures plus your position size and leverage. Report values that only refresh on reload.

## Flow D — Order types

M4-D1 Place a Limit Buy and a Limit Sell, both away from the market so they won't fill, and leave them for a few minutes → Expected: both are accepted, appear in Working Orders with status Open, every detail matches what you entered, and they stay open until the price is reached or you cancel. Report a detail that comes back different, or an order that changes state on its own.
M4-D2 Place a market buy and a market sell sized within visible executable liquidity, then one larger than available depth → Expected: the successful quantities move through acknowledgements and updates to fills, without resting as open limit orders. Insufficient depth must be represented either by a partial-fill outcome or by 2005 INSUFFICIENT_LIQUIDITY — never by a false full fill. Record the fill price, the quantity filled, and the PnL figure for each. The reference price on screen is a reference only; your fill won't match it.
M4-D3 Place a small market order, recording the selected leverage and every order input before you submit. Then correlate the visible acknowledgement and the order and fill updates against those inputs → Expected: they agree; the order executes and moves to Open Positions or Order History rather than sitting in Working Orders as Open; and after the fill the status reads Filled with remaining quantity 0. In DevTools, verify the trading frame does not expose order fields as cleartext. Do not decrypt or decode the frame, and don't expect a REST response or a named inner message. Report a market order left pending, or a remaining quantity still showing the original size.
M4-D4 Place a supported Peg order with a known signed offset, and record the Pyth-derived mark and the computed peg price over several updates → Expected: the working price tracks mark plus the offset, rounded to the instrument's tick size, until it fills, is cancelled or is rejected. Do not compare the peg to the order-book midpoint — that is not what the protocol pegs to. Record the mark and the peg price at placement and at each check. Report an order sitting static while the mark moves.
M4-D5 Submit a Post Only order priced so it would cross, then one priced to rest → Expected: the crossing order does not execute and is rejected with 2018 POST_ONLY_WOULD_CROSS; the resting order is accepted with its post-only attribute preserved in subsequent updates, and pays maker rather than taker fees. Record the actual code. Report a Post Only order that takes liquidity, or a missing indicator.

## Flow E — Time in force

M4-E1 Submit one IOC away from executable liquidity and one that can partially execute → Expected: neither rests. The first ends cancelled or unfilled; the second fills the available quantity and cancels the remainder. Status reads Cancelled or Filled, never Open. An IOC must never return 2025 FOK_NOT_FILLED — that code belongs to FOK only, and seeing it here is a finding.
M4-E2 Submit a fully fillable FOK and one larger than executable liquidity → Expected: the first fills completely. The second produces no partial fill and is rejected or cancelled with 2025 FOK_NOT_FILLED. Record the actual code. Report any FOK that partially fills — that breaks the all-or-nothing guarantee.
M4-E3 Place a GTC limit order away from the market, then log out, close the browser, and come back → Expected: the order is still in Working Orders, still active, and will still fill if the price is reached. GTC orders don't expire, or a very long expiry is disclosed. Report an order that vanishes across a session.
M4-E4 Select GTD → Expected: a missing or past expiry is rejected, a future expiry is encoded and accepted, and the order cannot fill after that timestamp. Expiration surfaces as 2026 GTD_EXPIRED, or as a cancellation reason of EXPIRED. The protocol value is GTD, not GTT — if you see GTT anywhere in the UI or the docs, report it. Work with whatever the date selector actually offers.

## Flow F — Matching and Basic mode

M4-F1 With a second tester, place opposite orders at an identical price — you buy, they sell, same symbol, price and size → Expected: the orders match and execute, creating a position for both of you. Record both order IDs, the price, and the fill each side got. Report orders sitting unmatched at the same price, or a match where only one side gets a position.
M4-F2 In every rendered trade mode, place a market order and watch it for a minute → Expected: it transitions to fills, to a terminal partial-fill outcome, or to a typed rejection — and never remains as an open working order, because market orders do not rest. Verify it stays traceable in history and in any resulting position. Report an order you can't find in any state, or one that shows as placed then silently turns up cancelled.
M4-F3 In each current trade layout, vary side, size, price where applicable, and leverage → Expected: every estimate field actually rendered recalculates from the same order inputs and is never a hardcoded placeholder. Estimate fields differ by mode and by order context, so inventory what the layout shows rather than expecting a fixed set. Require a liquidation price estimate only where the current order and account state make one meaningful. Report any rendered field that stays static, or a hardcoded estimate.
M4-F4 Submit equivalent small orders from each publicly available trade mode → Expected: side, market, size, price, leverage, time-in-force and flags all match across the confirmation, the acknowledgement, and the resulting order or history row. Equivalent inputs must produce equivalent public results. DevTools need only confirm that sensitive values are not cleartext on the wire — do not decrypt or decode frames, and don't expect a readable response body. Record the inputs and results for each mode and list any field that differs between them.