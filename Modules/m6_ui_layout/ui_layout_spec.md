
# Module 6 Worksheet — UI, Layout & Modes

Track: QA · Environment: testnet, desktop web (Chrome / Firefox / Safari / Edge) · Est. time: 55–70 min
Goal: confirm all three layout modes render what they should and remember your preferences, then hunt layout defects — overlapping elements, cut-off content, misaligned tables, panels too small to use.

## Before you start

Complete the earlier modules first. You need a funded account with working orders and some history, or most of these panels will be empty.
Place a batch of small resting limit orders across at least two markets first. Several steps need a populated Working Orders table with enough rows to scroll.
You'll be clearing localStorage in Flow B: DevTools → Application → Local Storage → your site.
You'll be resizing the browser a lot. DevTools shows the pixel width as you resize — you'll need it.

## How to use this sheet

Work top to bottom. Several steps bundle related checks — tick only if all parts match, and say which part failed if one does.
In the report form pick Module = M6 — UI, Layout & Modes and Step = the exact step (e.g. M6-E3). Both fields are required.
One line = one report. Keep summaries short (e.g. "M6-E3: Symbol column hidden on horizontal scroll").
This module is all visual, so a screenshot is the report. Every finding needs one, plus your browser, your window width, and which mode you were in. Without those three we can't reproduce it.

## Scope notes (do NOT report these as bugs)

Several steps ask you to inventory what the layout actually renders rather than checking against a fixed list of panels or positions. Panel composition and breakpoints are defined by the current frontend, not by this sheet — so a panel in a different place, or a breakpoint at a different width, is something to record rather than report.
Don't inspect client stores or stylesheets to answer a step. Everything here is checkable from what's on screen.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — The three layouts

M6-A1 Switch to Pro and inventory the panels and resize handles actually rendered → Expected: every visible panel is non-overlapping and usable, and exercising each rendered handle preserves minimum usable dimensions and the adjacent content. List the panels and handles you found. Don't require a fixed top-right or far-right placement. Report a panel that overlaps another, or a handle that doesn't work.
M6-A2 Switch to Balanced and inventory the panels, tabs and resize controls actually rendered → Expected: each works without overlap, and switching modes does not mutate account or market data. List what you found. Don't require a panel solely because a layout declaration mentions it. Report a centre tab that doesn't switch, or data that changes on a mode switch.
M6-A3 Switch to Basic → Expected: the simplified trade panel renders with no Pro panels — no order book, no reference trades — and the chart runs full width. Report any Pro panel still showing, or a chart that doesn't fill the width.
M6-A4 Open the layout selector popover, then look for any paywall, upgrade prompt or billing flow around Pro → Expected: three mode cards — Basic, Balanced, Pro — each with a diagram, current mode highlighted, and clicking one switches mode and closes the popover. Pro is a UI density mode, not a paid subscription: no upgrade prompts, no billing flow anywhere. Report a missing card or diagram, the wrong one highlighted, a popover that stays open, or anything implying Pro costs money.
M6-A5 Check where account metrics sit in each mode → Expected: above the trade panel in Balanced; below it in Pro and Basic. Values identical in all three. Report metrics in the wrong place, or values that change on switch.

## Flow B — Persistence

M6-B1 Switch to Pro and refresh, checking the layout key in localStorage. Then clear the key and reload → Expected: it reloads in Pro with the key reading pro, and the stored value updates immediately when you switch again. With the key cleared it defaults to Balanced, not Basic, and writes balanced back after the first render. Report a layout that resets on refresh, a stored value that lags, or a different default.
M6-B2 Select a market and venue state, enter an unsubmitted order draft, choose any book/trades tab, then cycle through all public layouts → Expected: shared market and venue selections stay consistent, and stale values never leak into a different market. Record whether the draft and the tab state persist or reset — either behaviour is acceptable, so don't report a form that keeps its draft or a Balanced tab that doesn't return to Order Book. Report selections that are lost, or a value from one market appearing under another.

## Flow C — Viewports

M6-C1 Starting in Pro, use DevTools responsive mode to narrow and widen the viewport in small steps, recording each observed layout transition → Expected: at every tested width controls stay reachable, dense panels collapse or are replaced cleanly rather than overflowing, and widening restores the selected desktop layout without overlap. Record the width at each transition you observe. Don't require transitions specifically at 1024px and 768px, and don't inspect styles to find them.
M6-C2 Work through the app at several widths — full screen, roughly half, and as narrow as the layout goes — in both Basic and Pro. Include the Balances screen and its amount entry → Expected: all elements stay visible and usable with nothing overlapping at any width, no horizontal overflow when typing an amount, and the Confirm button always reachable. Screenshot each width where something breaks and record the pixel width. Focus on the trade panel, order tables, header and chart.

## Flow D — Order book venue state

M6-D1 In Pro or Balanced, try to deselect every venue on the Order Book, then change the Order Book venue and check the Reference Trades pane → Expected: at least one venue must always stay selected — the UI prevents turning them all off — and each pane keeps independent venue state, so changing one doesn't change the other. Basic has no order book, which is expected. Report a book with zero venues selected, or the two panes moving together.
M6-D2 Click the Size header on the Order Book → Expected: it flips the global size unit, the trade panel's unit flips with it, and the change persists across a layout switch and a browser session. Report a toggle that only affects the order book, or resets on refresh.

## Flow E — Layout defects

M6-E1 Look at the header navigation elements across the full width, then narrow the window → Expected: spacing is consistent between all elements — roughly 8–16px — with clear separation and nothing touching or overlapping. Record the narrowest width at which spacing still looks right, and the width where it breaks.
M6-E2 Populate the orders area and exercise every rendered order, position and history tab, sort control and live-status indicator → Expected: switching and sorting preserve row and header alignment, everything stays readable at supported widths, and the active feed state displays without colliding with anything. Test only the labels the frontend actually renders — don't require a tab called "Live Order" or an indicator called "Volume Live". Report any two elements that collide.
M6-E3 Scroll the order table horizontally → Expected: every column value stays aligned with its header — price, quantity and value each under the right label — and critical identifiers (Symbol, Side, Order ID) stay visible or clearly identifiable rather than scrolling out of view. Report misalignment or a key column that disappears, and say how far you'd scrolled.
M6-E4 Look at the order summary panel and Order History section in both Basic and Pro, and try to expand or resize them → Expected: details visible and scrollable, panels usable rather than too narrow to read. Report a panel you can't read or expand, and note the mode.
M6-E6 Open every modal you can reach — deposit, withdrawal, referral, VIP tier, leverage, settings — and find a primary CTA in one, click it, and watch → Expected: each modal has exactly one visible close button that works, with no duplicate close icons. The CTA disables after clicking, the close (X) doesn't overlap it, and a clear success or error state appears. List the modals you checked. Report a modal with two close controls, a button that stays live and can be double-clicked, or an X sitting on top of a button.
M6-E7 Open the trading pair dropdown → Expected: it has a maximum height with scrolling, you can scroll to every pair, and all symbols are reachable. Report a dropdown running off screen, that can't be scrolled, or that hides pairs you know exist.
M6-E8 Hard-refresh and watch each panel populate, then hover over the labels and icons that need explaining — fee fields, margin health, liquidation price, oracle, funding, points → Expected: every panel shows a loading indicator while fetching, completing in reasonable time; and each of those labels has a tooltip with a useful explanation. Report any panel with no loading state at all — a blank panel and a loading panel look identical to a user, and that's the bug. List which labels had tooltips and which didn't.