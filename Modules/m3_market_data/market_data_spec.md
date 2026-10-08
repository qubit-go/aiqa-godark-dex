
# Module 3 Worksheet — Market Data, Charts, Oracle & Funding

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 75–90 min
Goal: exercise every read-only surface a trader uses — pair bar, chart, order book, oracle, funding, transparency dashboard — and confirm each shows correct data and degrades cleanly when its source fails.

## Before you start

Complete Modules 1 and 2 first.
You need an open position for Flows D and E. A single small market order is enough.
Flow E is time-gated. E2 and E3 need you present at an hourly funding boundary. Read Flow E first and plan around the next boundary, or you'll be waiting.
DevTools open. Flows D, F and G need the Network tab.
Flow G is the transparency dashboard, opened from the sidebar. Do Flow E before it — G8 compares the annualized funding rate against the per-interval rate you record there.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick only if all parts match, and say which part failed if one does.
In the report form pick Module = M3 — Market Data, Charts, Oracle & Funding and Step = the exact step (e.g. M3-E3). Both fields are required.
One line = one report. Keep summaries short (e.g. "M3-E3: long position charged funding on a negative rate").
Where you compare a GoDark value against an external source, screenshot both side by side with timestamps visible.
Funding steps ask for numbers. Record them exactly — a funding bug is only actionable with position size, rate, and before/after balances.

## Scope notes (do NOT report these as bugs)

The Reference Order Book, Reference Trades and Reference Chart show data from outside venues (Hyperliquid, Binance, Pyth) for comparison. They are not GoDark's own book. That's intentional.
Never try to stop, slow or fault a shared service. Where a step needs a data source to fail, block that request domain in your own browser only. Blocking client-side is the whole method — a request the browser blocked will not return a server status or error code, and that's expected.
Fees are tier- and role-dependent. There's no universal rate to check against.
Staleness thresholds and circuit actions are configuration values, not fixed constants. Record what you observe rather than testing against a number printed here.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — Market info

M3-A1 Open the Trading Pair Bar and read Mark price, Oracle price and 24h Change % → Expected: Mark updates live, Oracle matches the same asset on an external source, and 24h Change % is correct against the price a day ago. Report a value that's static, blank, or wrong against an external check.
M3-A2 Use the market search — full symbol, partial symbol, base asset, quote asset → Expected: search filters the list on each input. Report inputs returning nothing when a matching market exists.
M3-A3 In the trade panel, enter two order sizes and record every fee estimate and label shown → Expected: each estimate reconciles against order notional and the account's applicable maker or taker tier, updates with size, and there are no duplicate fee fields. Don't require a fixed 0.05% rate — the rate depends on your tier and whether the order makes or takes liquidity. Record the order notional and every fee figure for both sizes.

## Flow B — Chart

M3-B1 Load the page and watch the chart appear, then switch between Line and Candle, then find the dropdown icon next to the settings icon → Expected: the chart loads within 3 seconds with candlestick data, both styles render price data correctly, and the dropdown opens additional chart options. Report a blank chart, a slow load, a style that won't render, or a missing dropdown.
M3-B2 Change the timeframe, use zoom, use the navigation buttons to pan, open Settings, and switch style between Gradient / Line / Candle → Expected: every control does what it says — timeframe reloads data, zoom zooms, navigation pans, Settings opens, and each style applies. There is no Show Volume toggle in this build; don't report its absence. List any control that does nothing.
M3-B3 Add EMA and MA alongside RSI, MACD and OBV, check their values, then remove each → Expected: each selected indicator renders on the chart with a correct calculation, the chart visibly changes, and each can be removed. There is no FX indicator in this build; don't report it missing. List which appeared and which didn't. Report indicators reading n/a or 0.

## Flow C — Order book and trades

M3-C1 Load the Reference Order Book and watch it for two minutes while the market moves → Expected: it loads within 5 seconds, bids green on the buy side and asks red on the sell side, and prices update in real time with nothing lagging more than about 2 seconds. Report a slow load, wrong colours, a freeze, or a dead connection indicator while data still shows.
M3-C2 Switch to Limit mode and click a price row in the order book → Expected: the price field captures and holds that exact static value (clicking 78,362.00 puts 78,362.00 in the field and it stays). Report a click that does nothing, or a captured price that drifts.
M3-C3 Open the Reference Trades panel, then change the venue selector separately for the book and for trades → Expected: recent executions show Price, Amount and Time with new trades appearing live; changing venue changes the data source and a green dot marks the active venue. Report an empty panel, a missing column, a stopped feed, or a selector that doesn't change the data.

## Flow D — Oracle

M3-D2 Record the displayed price timestamp, then use DevTools to block only the client-side market/oracle request domain. Wait until the UI identifies the data as stale or unavailable, then attempt a small risk-increasing order only if the UI still permits it. Unblock and verify recovery → Expected: old data is never presented as live, a stale or disconnected state appears once the client's threshold is reached, an order is not accepted from stale client data, and the page recovers on unblocking without a reload loop. Record the observed client threshold — don't assume 30 seconds, and don't infer anything about liquidation behaviour.
M3-D3 With your own position open, record every oracle, index and mark/risk price the public UI or a documented market-data example exposes, across several updates → Expected: the labels stay distinct from each other and the values update consistently. If the UI shows a deviation warning or blocks an order, capture that; otherwise mark the guard "not observed." Record every value you saw. Don't create an extreme market move, and don't infer the liquidation source or a global trading pause.

## Flow E — Funding

Plan this around the next hourly boundary.
M3-E1 Read the funding rate on the pair bar and note its sign → Expected: displayed with a clear sign or colour, matching the rate actually applied to positions. Record the exact rate and timestamp — you need it for E3. Note whether the figure is labelled as an eight-hour or an hourly rate.
M3-E2 Keep your own position open across a naturally occurring UTC hourly funding boundary, watching the countdown against a clock as it approaches zero → Expected: the countdown is accurate to the second, funding applies even if you're offline, and at most one settlement is recorded for that boundary, using the documented hourly rate — which is one eighth of the eight-hour premium TWAP, not a minutes-held proration. If the public surfaces don't expose enough to calculate the amount, verify the timestamp, the direction and the single-settlement behaviour, and mark the amount conditional. Report drift of more than a few seconds, a double settlement, or a boundary passing with nothing happening.
M3-E3 Across a naturally occurring hourly boundary, record your position size, every funding-rate and reference-price input the UI or a documented example exposes, and your balances before and after → Expected: the payment matches the documented public formula using the settlement rate, which may differ from the eight-hour TWAP on display. On a positive rate LONG pays and SHORT receives; negative is the reverse. Record your side, size, every rate input, and your balance before and after. If a required input isn't public, mark exact reconciliation conditional and still verify direction, timestamp and balance delta.
M3-E4 Open your funding history and inspect each visible settlement → Expected: each row identifies enough context to understand market, time, direction and amount. Recalculate only where the row and the documentation expose every input needed, and reconcile against the hourly committed rate rather than an annualized display rate. Numeric protocol codes are not required in a human-readable history row. Test filters and export only if they're rendered.

## Flow F — Degraded data sources

For each, block the relevant request domain in your own browser: DevTools → Network, find the request, right-click → Block requests → Block request domain. Unblock before the next step. A request the browser blocked will not return an HTTP status or a server error envelope — that is expected, not a finding.
M3-F1 Block the tier/status request domain, then open the tier panel → Expected: the panel shows an unavailable or retry state rather than real-looking cached data, and recovers after unblocking. If a public response naturally returns an error before you block, record it and accept 1401, 1500, 1502 or 1503 as applicable. Do not require 1002, 1004 or 1100 — 1004 is MPC_TIMEOUT and belongs to a different failure. Record what the panel displayed. Report a figure that looks like real data when the call failed.
M3-F2 Block the points request domain, then the stats/series request domain, reloading each affected panel → Expected: each panel shows a clear unavailable state, avoids presenting stale values as current, avoids an infinite retry loop, and recovers after unblocking. If a public response naturally returns an error, record 1500, 1502 or 1503 as applicable; do not require 1100. Report a stale cached value shown as current, a crash, or a retry loop.
M3-F3 Using only your own credentials, repeat the least destructive documented read at a gradually increasing pace. Stop immediately at the first HTTP 429 or other explicit rate-limit response. → Expected: the response is readable, any Retry-After guidance is honoured, the client doesn't retry in a tight loop, and normal use recovers after the stated wait. Record the response and the headers you saw. If no limit appears within the documented safe run, record "not observed" and stop — do not increase load further.

## Flow G — Transparency dashboard

The transparency dashboard is a modal — open it from the sidebar. Every metric here should be real platform data, so the recurring question in this flow is whether a figure is genuinely computed or just sitting there.
One display rule applies to every tile and chart below, so check it each time rather than only in G8:
— means not loaded. $0.00 or 0 means loaded and genuinely zero. These must look different. A dash where there should be a zero, or a zero where nothing has loaded, is reportable.
M3-G1 Open the transparency modal, leave it open for a few minutes, then close it with the X and reopen. Narrow the browser to tablet and mobile widths while it's open → Expected: the modal opens cleanly, data refreshes while it stays open — you shouldn't have to close and reopen to get current figures — and it closes and returns you to where you were. The layout stays usable at every width. Screenshot any width where tiles or charts overlap or get clipped, with the pixel width.
M3-G2 Read the platform 24h volume headline, then select each chart range the view offers → Expected: the headline is currency-formatted with a K/M/B suffix and is not static across refreshes. The chart renders within 3 seconds with a date range on the X axis, tooltips identify their period, and the date label includes the year so buckets from different years can't be confused. The headline and the chart must be internally consistent at equivalent timestamps — but remember the selected chart range, not the headline label, determines what history is plotted, so a 24h headline beside a 30-day chart is not by itself a defect. Compare against the API only where a corresponding public field exists; otherwise mark the cross-surface check conditional. Record the headline, the chart range you selected, and one tooltip label.
M3-G3 Read the open interest figure, then open a position yourself and check it again → Expected: a real value, correctly formatted, that changes as positions are opened and closed rather than staying fixed. Record the value before and after.
M3-G4 Read the funding figure → Expected: a real value with a clear unit or sign, correctly formatted, and not a placeholder or static number. Leave the modal open and check whether it moves. Record the value.
M3-G5 Read the four all-time platform totals — total users, total volume, monthly active users, quarterly active users → Expected: total users and the two active-user counts are integers with no currency prefix; total volume is currency-formatted with a suffix. All four are plausible for the platform's actual activity, not placeholder or demo figures. MAU should not exceed QAU, and neither should exceed total users. Record all four values and report any that fail those relationships or look fabricated.
M3-G6 Read the combined chart — it plots two series, total volume and open interest → Expected: both series render together and are clearly distinguishable, and it's obvious which is which. Since the two are on very different scales you'd expect separate axes, or a legend plus distinct colours. The X axis shows a date range, it loads within 3 seconds, and hovering shows the date plus both values with each labelled. Report a chart where one series is missing, flat at zero, unlabelled, or where you can't tell the two apart. Note that the volume series here is total volume, not the 24h figure from G2 — report it if the two look like the same number.
M3-G7 Read the standalone open interest chart → Expected: it renders within 3 seconds with a date range on the X axis and tooltips showing date and value with the year included. Its values should agree with the open interest series in the combined chart from G6 and with the headline figure in G3. Report any disagreement between the three, with the figures from each.
M3-G8 Read the annualized funding rate chart → Expected: it renders within 3 seconds with a date range on the X axis and tooltips showing date and value. The rate is expressed as an annualized percentage, and its sign matches the funding direction you observed in Flow E. Record the current annualized rate and the per-interval rate from E1 — an annualized figure that doesn't reconcile with the hourly rate is reportable.
M3-G9 Block the stats endpoint (DevTools → Network → Block request domain), reload, and reopen the modal. Then unblock, log out, and try to open the transparency modal → Expected: with the endpoint blocked, every tile and chart shows a clear error or loading state rather than a stale figure presented as current, with no console spam and no crash. Logged out, the dashboard is either publicly accessible or cleanly gated — no crash, no blank modal. Say what each tile displayed when blocked, and what you saw logged out.