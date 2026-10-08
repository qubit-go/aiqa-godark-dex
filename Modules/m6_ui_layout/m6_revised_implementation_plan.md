# Module 6 Revised Implementation Plan: UI, Layout & Modes

**Target Feature Vector**: `Modules/m6_ui_layout/`  
**Test Suite File**: [`Modules/m6_ui_layout/test_ui_layout_flows.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_flows.py)  
**Test Skeleton File**: [`Modules/m6_ui_layout/test_ui_layout_skeleton.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_skeleton.py)  
**Specification Source of Truth**: [`Modules/m6_ui_layout/ui_layout_spec.md`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/ui_layout_spec.md)  
**Target Environment**: Desktop Web (Native Google Chrome over CDP `http://127.0.0.1:9222`), Testnet  
**Safety Invariant**: `INV-GLOB-01` — *"No order, cancel, deposit or withdrawal request is sent except those explicitly approved in the seeding fixture."*  
**Scope Accounting**: Exactly **18 Steps** (A1–A5, B1–B2, C1–C2, D1–D2, E1–E4, E6–E8; Step E5 retired per worksheet).

---

## 1. Requirements Traceability Matrix

Status Accounting: **18 steps: 0 pass / 0 fail / 0 blocked / 18 not executed (Implementation Plan & Skeleton Ready for Execution)**.

| Step ID | Test Function | Measurable Assertion(s) | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| **M6-A1** | `test_m6_a1_pro_layout_panels_and_resize_handles` | 1. Zero bounding-box intersection between sibling panels (`overlap <= 1px²`).<br>2. Minimum usable dimensions: Chart $\ge 300\times 250$px, Book $\ge 180$px, Ticket $\ge 240$px, Tables $\ge 150$px.<br>3. Handle drag $\pm 50$px preserves adjacent panel usability. | Panel/handle inventory table + `m6_a1_chrome_1440_pro.png` | **NOT EXECUTED** |
| **M6-A2** | `test_m6_a2_balanced_layout_panels_and_tabs` | 1. Bounding-box intersection between visible sibling panels == 0.<br>2. Account balance ($USDC), working orders count, and market ticker identical before and after switch.<br>3. Centre tab toggling unhides active panel and hides sibling. | Panel/tab inventory + state snapshot diff + `m6_a2_chrome_1440_balanced.png` | **NOT EXECUTED** |
| **M6-A3** | `test_m6_a3_basic_layout_full_width_chart` | 1. Reference Order Book count == 0.<br>2. Reference Trades count == 0.<br>3. `chart_box.width == chart_container.clientWidth` ($\pm 2$px). | Element absence log + measured chart width delta + `m6_a3_chrome_1440_basic.png` | **NOT EXECUTED** |
| **M6-A4** | `test_m6_a4_layout_selector_popover_cards_and_no_paywall` | 1. Exactly 3 mode cards (Basic, Balanced, Pro) each containing graphical diagram.<br>2. Current mode highlighted (`data-active="true"`).<br>3. Click card switches mode and closes popover.<br>4. Zero billing/paywall strings in DOM (`["upgrade", "billing", "pricing", "subscription", "$/month"]`). | Card inventory + DOM text scan + `m6_a4_chrome_1440_popover.png` | **NOT EXECUTED** |
| **M6-A5** | `test_m6_a5_account_metrics_position_per_mode` | 1. In Balanced: `metrics_box.y < trade_panel_box.y` (above trade panel).<br>2. In Pro & Basic: `metrics_box.y > trade_panel_box.y` (below trade panel).<br>3. Metrics values (30D Volume, Fees, Tier) identical across all three modes. | Coordinates table across 3 modes + value diff log + `m6_a5_chrome_1440_{mode}.png` | **NOT EXECUTED** |
| **M6-B1** | `test_m6_b1_layout_mode_localstorage_persistence_and_defaults` | 1. `localStorage.getItem("gdx-layout-mode") == "pro"` survives hard reload.<br>2. Switching to Basic updates key to `"basic"`.<br>3. Clearing key and reload defaults to **Balanced** (header reflects Balanced, not Basic).<br>4. First render writes `"balanced"` back to localStorage. | Key/render log + header state + `m6_b1_chrome_1440_refresh.png` | **NOT EXECUTED** |
| **M6-B2** | `test_m6_b2_market_venue_selection_consistency_across_cycling` | 1. Selected market (`ETH`) and selected venues persist across Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.<br>2. Zero stale values from prior market appear under new market.<br>3. Record (do not fail) whether draft inputs (Price/Size) and tab state persist or reset. | Market/venue log + draft retention record + `m6_b2_chrome_1440_cycling.png` | **NOT EXECUTED** |
| **M6-C1** | `test_m6_c1_incremental_responsive_sweep_pro` | 1. 20px sweep (1920 down to 320px): controls reachable via `elementFromPoint`.<br>2. Zero body horizontal overflow (`scrollWidth <= clientWidth`).<br>3. Log every observed breakpoint/transition width.<br>4. Widening to 1920px restores desktop layout without overlap. | Transition width table + element reachability check + `m6_c1_chrome_{w}_pro.png` | **NOT EXECUTED** |
| **M6-C2** | `test_m6_c2_basic_and_pro_at_full_half_narrow_viewports_and_balances` | 1. Basic & Pro tested at 1440px, 720px, 375px.<br>2. Balances amount entry: `input.scrollWidth <= input.clientWidth` (no overflow typing `123456.78`).<br>3. Confirm button reachable and visible in viewport at all widths.<br>4. Zero element overlap across header, ticket, tables. | Amount input scrollWidth metrics + Confirm reachability log + `m6_c2_chrome_{w}_{m}.png` | **NOT EXECUTED** |
| **M6-D1** | `test_m6_d1_order_book_venue_deselection_prevention_and_independence` | 1. Deselection guard: at least 1 venue button remains selected in Order Book (all-off prevented).<br>2. Order Book and Reference Trades maintain independent venue state.<br>3. Basic mode confirms absence of Order Book. | Venue toggle state matrix + independence diff log + `m6_d1_chrome_1440_venues.png` | **NOT EXECUTED** |
| **M6-D2** | `test_m6_d2_size_header_global_unit_flip_and_persistence` | 1. Clicking Size header in Order Book flips global size unit (e.g. `BTC` $\leftrightarrow$ `USDC`).<br>2. Trade panel size unit label flips simultaneously.<br>3. Unit flip persists across layout switches and browser reload. | Unit string before/after click + post-reload persistence log + `m6_d2_chrome_1440_unit.png` | **NOT EXECUTED** |
| **M6-E1** | `test_m6_e1_header_navigation_element_spacing` | 1. Adjacent header item spacing is 8–16px across full desktop width.<br>2. Zero elements touching or overlapping (`gap > 0`).<br>3. Record exact narrowest width where spacing holds, and exact width where it breaks. | Element gap measurement table + threshold boundary log + `m6_e1_chrome_spacing.png` | **NOT EXECUTED** |
| **M6-E2** | `test_m6_e2_orders_area_tabs_sort_controls_and_live_indicators` | 1. Row cells match column header positions (`abs(th.x - td.x) <= 2px`).<br>2. Sort carets do not collide with column text labels.<br>3. Live status indicator does not collide with adjacent tabs/buttons.<br>4. Test only labels actually rendered. | Column coordinate alignment matrix + collision log + `m6_e2_chrome_alignment.png` | **NOT EXECUTED** |
| **M6-E3** | `test_m6_e3_order_table_horizontal_scroll_and_sticky_identifiers` | 1. Table values remain aligned under headers during horizontal scroll.<br>2. Critical identifiers (`Symbol`, `Side`, `Order ID`) remain visible/sticky.<br>3. Record maximum scroll distance (`scrollWidth - clientWidth`). | Scroll distance metric + sticky visibility check + `m6_e3_chrome_scroll.png` | **NOT EXECUTED** |
| **M6-E4** | `test_m6_e4_order_summary_and_history_expandability_basic_and_pro` | 1. Order Summary panel and History details readable, scrollable, expandable in Basic and Pro.<br>2. No text truncation obscuring price/size values.<br>3. Container dimensions $\ge 280\times 120$px. | Dimensions table + scrollability check + `m6_e4_chrome_{mode}_history.png` | **NOT EXECUTED** |
| **M6-E6** | `test_m6_e6_modal_dialogs_single_close_lifecycle_and_cta_disabled` | 1. Reachable modals (Deposit, Withdrawal, Referral, Tier, Leverage, Settings) have exactly 1 close control.<br>2. Close X does not overlap any modal button/title.<br>3. CTA disables immediately upon click (double-click guard).<br>4. Visible success/error state rendered. | Modal audit table + close coordinate check + CTA disabled state log + screenshots | **NOT EXECUTED** |
| **M6-E7** | `test_m6_e7_trading_pair_switcher_dropdown_bounds_and_count` | 1. Dropdown has explicit max-height (`scrollHeight > clientHeight`).<br>2. Stays within viewport bounds (`box.y + height <= window.innerHeight`).<br>3. Scroll-to-last-item works; last item reachable.<br>4. Item count matches known market list ($\ge 68$ markets). | Dropdown bounds vs viewport + market count + last symbol + `m6_e7_chrome_pair_drop.png` | **NOT EXECUTED** |
| **M6-E8** | `test_m6_e8_panel_loading_indicators_and_contextual_tooltips` | 1. Every panel displays a loading skeleton/indicator during hard refresh and throttled network.<br>2. Hover over contextual labels: Fee, Margin health, Liquidation price, Oracle, Funding, Points.<br>3. List which labels have tooltips and which don't. | Loading skeleton log + tooltip inventory table (Label \| Tooltip Present) + screenshots | **NOT EXECUTED** |
| **INV-GLOB-01** | `test_m6_i1_financial_safety_invariant` | No order, cancel, deposit or withdrawal request is sent except those explicitly approved in seeding fixture. Verified via network request interception. | Mutating request log (`POST/PUT/DELETE /order,/trade,/deposit,/withdraw`) == 0 | **NOT EXECUTED** |

---

## 2. Full Test Designs for the 9 Missing Steps

### Step M6-A5: Account Metrics Position per Mode
- **Preconditions**: Desktop viewport ($1440\times 900$px), user on `#/trade/BTC`, Account Metrics visible on screen.
- **Actions**:
  1. Set layout to `Balanced`. Locate Account Metrics container (`div` with Notional Volume/Tier) and Trade Panel (`[data-testid="trade-panel"]` or form container). Record bounding boxes: `metrics_box_balanced`, `ticket_box_balanced`.
  2. Set layout to `Pro`. Record bounding boxes: `metrics_box_pro`, `ticket_box_pro`.
  3. Set layout to `Basic`. Record bounding boxes: `metrics_box_basic`, `ticket_box_basic`.
  4. Extract numerical values for 30D Notional Volume, Maker/Taker fees, and Tier name in each mode.
- **Measurable Assertions**:
  1. `metrics_box_balanced['y'] < ticket_box_balanced['y']` (Metrics sit strictly above Trade Panel in Balanced).
  2. `metrics_box_pro['y'] > ticket_box_pro['y']` (Metrics sit strictly below Trade Panel in Pro).
  3. `metrics_box_basic['y'] > ticket_box_basic['y']` (Metrics sit strictly below Trade Panel in Basic).
  4. Numerical values for Notional Volume and Tier name are identical across Balanced, Pro, and Basic.
- **Evidence**: Coordinate log table across all three modes, metric values comparison table, full-page screenshots `m6_a5_chrome_1440_balanced.png`, `m6_a5_chrome_1440_pro.png`, `m6_a5_chrome_1440_basic.png`.

---

### Step M6-B2: Market and Venue Selection Consistency Across Layout Cycling
- **Preconditions**: User on `#/trade/BTC`, Balanced layout active.
- **Actions**:
  1. Switch market to `ETH` (`#/trade/ETH`).
  2. In Reference Order Book, configure venue selection to a distinct state (e.g. toggle Binance and Coinbase).
  3. Enter an unsubmitted order draft: Price = `2500.5`, Size = `250`.
  4. Select the Reference Trades tab.
  5. Cycle layouts: Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.
  6. Inspect current market ticker, Order Book venue toggles, unsubmitted order draft inputs, and active tab.
- **Measurable Assertions**:
  1. Current market remains `ETH` (URL hash `#/trade/ETH`, header ticker shows `ETH`).
  2. Order Book venue selections in Pro and Balanced match the configured state (Binance + Coinbase).
  3. Zero stale values from prior market appear under ETH (assert no BTC price metrics in DOM).
  4. Record (do not fail) whether draft inputs (Price, Size) and tab selection persist or reset.
- **Evidence**: Market and venue state comparison log, draft retention record, full-page screenshot `m6_b2_chrome_1440_cycling.png`.

---

### Step M6-C2: Basic and Pro at Full, Half, and Narrowest Viewports + Balances Screen
- **Preconditions**: User on GoDark DEX, test run across both Basic and Pro modes.
- **Actions**:
  1. For each mode (`basic`, `pro`):
     a. Test at widths: `1440px` (Full), `720px` (~Half), `375px` (Narrowest mobile) with `height=900`.
     b. Navigate to Balances screen / Deposit modal.
     c. Type amount `123456.78` into the amount input field.
     d. Locate Confirm / Submit button.
     e. Check for horizontal overflow inside input and across the page.
- **Measurable Assertions**:
  1. `input.scrollWidth <= input.clientWidth` (no horizontal overflow when typing amount).
  2. Confirm button is visible in viewport (`box['y'] + box['height'] <= window.innerHeight`) and reachable via `elementFromPoint`.
  3. Zero bounding-box intersection between sibling panels across header, trade panel, and tables at all 3 widths.
- **Evidence**: Input scrollWidth vs clientWidth measurements, Confirm reachability log, full-page screenshots named `m6_c2_chrome_1440_{mode}.png`, `m6_c2_chrome_720_{mode}.png`, `m6_c2_chrome_375_{mode}.png`.

---

### Step M6-D1: Order Book Venue De-selection Prevention & Independence
- **Preconditions**: Pro or Balanced layout active (where Order Book is present).
- **Actions**:
  1. Locate venue toggle buttons inside Reference Order Book (e.g. Binance, Bybit, Coinbase, OKX).
  2. Click each active venue button sequentially in an attempt to deselect every single venue.
  3. Change the Order Book venue selection (e.g. toggle Binance OFF and Bybit ON).
  4. Switch to the Reference Trades pane and inspect venue toggles.
  5. Switch to Basic mode and inspect Order Book.
- **Measurable Assertions**:
  1. UI strictly prevents turning all venues off: at least 1 venue button maintains `data-state="active"` / `aria-pressed="true"`.
  2. Order Book and Reference Trades maintain independent venue state: changing Order Book venues does not mutate Reference Trades venue selection.
  3. In Basic mode, Order Book is completely absent (`text="Reference Order Book"` count == 0).
- **Evidence**: Venue toggle state matrix after all-deselect attempt, Order Book vs Reference Trades venue comparison table, screenshot `m6_d1_chrome_1440_venues.png`.

---

### Step M6-D2: Size Header Global Unit Flip & Cross-Session Persistence
- **Preconditions**: Balanced or Pro mode active.
- **Actions**:
  1. Locate the "Size" column header in the Reference Order Book table. Record initial unit displayed in column header and in Trade Panel size input adornment/label (e.g. base `BTC`).
  2. Click the Size header. Record new unit in Order Book and Trade Panel (e.g. quote `USDC`).
  3. Switch layout mode: Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.
  4. Hard reload browser page (`cdp_page.reload()`).
- **Measurable Assertions**:
  1. Clicking Size header flips the global size unit from base crypto to quote USDC (or vice versa).
  2. Trade panel size unit label flips simultaneously to match Order Book.
  3. Unit selection persists across layout mode switches.
  4. Unit selection persists across browser reload without resetting to default.
- **Evidence**: Unit text before click, after click, after mode switch, and after reload; screenshot `m6_d2_chrome_1440_unit_flip.png`.

---

### Step M6-E1: Header Navigation Element Spacing (8–16px) & Narrowest Holding Width
- **Preconditions**: Desktop viewport ($1920\times 900$px), user on `#/trade/BTC`.
- **Actions**:
  1. Identify all sibling items in top navigation header: Logo, Pair selector, Stats bar, Layout switcher, Locale menu, Account menu, Deposit button.
  2. Measure horizontal gap between each adjacent pair: $\text{gap} = \text{box}_{i+1}.\text{x} - (\text{box}_i.\text{x} + \text{box}_i.\text{width})$.
  3. Sweep window width down from 1920px to 320px in 10px decrements.
  4. At each width, calculate adjacent gaps and check for negative gaps (touching or overlapping).
- **Measurable Assertions**:
  1. At 1920px, spacing between adjacent elements is between 8px and 16px ($\forall i, 8\text{px} \le \text{gap}_i \le 16\text{px}$), with zero touching or overlapping ($\text{gap}_i > 0$).
  2. Record exact narrowest viewport width where the 8–16px spacing holds.
  3. Record exact width where spacing breaks, elements touch, or header items wrap/collapse.
- **Evidence**: Gap measurement table across viewports (1920, 1440, 1200, 1024, 768px), recorded holding/breaking width metrics, screenshot `m6_e1_chrome_header_spacing.png`.

---

### Step M6-E2: Orders Area Alignment, Sort Controls & Live Indicators Collision Audit
- **Preconditions**: Working orders and trade history populated in bottom management tables.
- **Actions**:
  1. Inventory all actually rendered tabs (e.g. "Open Positions", "Working Orders", "Order History", "Trade History").
  2. Inventory sort controls (table headers with sort carets $\updownarrow$).
  3. Inventory live status indicators (WebSocket connection status dot, live feed pulse indicator).
  4. Click each tab; measure horizontal alignment of `<th>` column headers vs `<td>` row cells.
  5. Click sort controls on Order Time, Price, Size; inspect sort caret bounding boxes.
- **Measurable Assertions**:
  1. Column headers and row cells have matching horizontal alignment: $|\text{th.x} - \text{td.x}| \le 2$px.
  2. Zero collisions between sort carets and column text labels: intersection area == 0.
  3. Live status indicator does not overlap adjacent tabs or buttons.
  4. Test only labels actually rendered by frontend.
- **Evidence**: Column alignment coordinate matrix, collision inspection log (0 collisions), screenshot `m6_e2_chrome_table_alignment.png`.

---

### Step M6-E3: Order Table Horizontal Scroll, Alignment & Sticky Identifiers
- **Preconditions**: Viewport width constrained to trigger horizontal table overflow (e.g. 1024px or 800px) where `table_container.scrollWidth > table_container.clientWidth`.
- **Actions**:
  1. Scroll table horizontally by 100px, 200px, and maximum scroll distance.
  2. At each scroll position, verify that numerical values (price, quantity, value) remain directly under their respective column headers.
  3. Inspect critical identifiers (`Symbol`, `Side`, `Order ID`) during horizontal scrolling.
  4. Measure and record maximum scroll distance: $\Delta x_{\max} = \text{scrollWidth} - \text{clientWidth}$.
- **Measurable Assertions**:
  1. Values stay strictly aligned with column headers throughout horizontal scroll.
  2. Critical identifiers (`Symbol`, `Side`) remain visible or clearly identifiable (via sticky CSS positioning or identifiable column indicator).
  3. Record exact horizontal scroll distance in pixels.
- **Evidence**: Alignment delta at 0px, 100px, 200px scroll; sticky identifier visibility check; scroll distance measurement; screenshot `m6_e3_chrome_horizontal_scroll.png`.

---

### Step M6-E4: Order Summary and History Readability & Expansion in Basic and Pro
- **Preconditions**: Basic and Pro layout modes.
- **Actions**:
  1. In Pro mode: Locate Order Summary panel and Order History section.
  2. Measure container dimensions (width, height), font size, and line height.
  3. Scroll through history rows; test panel expansion / resize if available.
  4. Switch to Basic mode: Locate simplified order summary and history. Repeat measurements.
- **Measurable Assertions**:
  1. Details are visible and usable; panel dimensions meet minimum thresholds (width $\ge 280$px, height $\ge 120$px).
  2. Numerical values (order price, size, filled amount) are completely readable without truncating significant digits.
  3. Scroll container operates smoothly when row count exceeds container height.
- **Evidence**: Panel dimensions table across Basic and Pro, scrollability verification log, full-page screenshots `m6_e4_chrome_pro_history.png`, `m6_e4_chrome_basic_history.png`.

---

## 3. Deepening of the 9 Partially Covered Steps

### Step M6-A1: Pro Layout Panels & Resize Handles Inventory
- **Deepening Additions**:
  - Build comprehensive inventory of all rendered panels (Chart, Reference Order Book, Reference Trades, Trade Ticket, Management Tables).
  - Locate all resize handles (`div[data-panel-resize-handle-id]`, `div[role="separator"]`).
  - Drag each handle by $\pm 50$px; assert adjacent panels preserve minimum usable dimensions (Chart $\ge 300\times 250$px, Book $\ge 180$px, Ticket $\ge 240$px).
  - Assert zero bounding-box intersection between any sibling panels after resize.

### Step M6-A2: Balanced Layout Inventory, Tabs & Data Invariance
- **Deepening Additions**:
  - Inventory panels, centre tabs (Order Book vs Trades), and resize handles.
  - Exercise each centre tab and assert active tab toggles cleanly.
  - Assert that switching modes leaves account balance, open positions count, and market ticker data strictly unchanged.

### Step M6-A3: Basic Mode Simplified Panels & Full-Width Chart
- **Deepening Additions**:
  - Assert that Reference Order Book AND Reference Trades are completely absent from DOM (count == 0).
  - Measure chart width and compare to container clientWidth: assert `chart_box.width == chart_container.clientWidth` ($\pm 2$px).

### Step M6-A4: Layout Selector Popover Cards & No Paywall Audit
- **Deepening Additions**:
  - Assert popover displays exactly 3 cards (`Basic`, `Balanced`, `Pro`), each with a graphical diagram.
  - Assert active mode has visual highlight (`data-active="true"`).
  - Assert clicking any card switches mode AND closes popover cleanly.
  - Assert 0 occurrences of paywall/billing copy (`["upgrade", "billing", "pricing", "subscription", "$/month"]`).

### Step M6-B1: LocalStorage Mode Persistence & Default Fallback
- **Deepening Additions**:
  - Verify `localStorage.getItem("gdx-layout-mode") == "pro"` survives hard refresh.
  - Verify switching to Basic updates key to `"basic"`.
  - Clear key from `localStorage`, reload page, and assert it defaults to **Balanced** (not Basic).
  - Assert application automatically writes `"balanced"` back to `localStorage` after first render.

### Step M6-C1: Incremental Responsive Sweep (20px Steps from 1920px)
- **Deepening Additions**:
  - Replace fixed 1440/1200/1024 viewports with an incremental sweep in 20px steps from 1920px down to 320px.
  - Log every width where the layout transitions (e.g. sidebar collapse, multi-column collapse).
  - Do not hardcode expected breakpoints; record observed transitions.
  - Assert controls remain reachable and widening back to 1920px restores desktop layout without overlap.

### Step M6-E6: Reachable Modal Dialogs Single-Close & CTA Guard
- **Deepening Additions**:
  - Audit every reachable modal: Deposit, Withdrawal, Referral, VIP Tier, Leverage, Settings.
  - Assert each modal has exactly 1 working close control with no duplicate close icons.
  - Assert close (X) button does not overlap modal title or action buttons.
  - Test CTA double-click guard: clicking primary CTA disables button immediately.
  - Assert visible success or controlled error state.

### Step M6-E7: Trading Pair Switcher Dropdown Max-Height & Bounds
- **Deepening Additions**:
  - Assert dropdown has explicit max-height with scrolling (`scrollHeight > clientHeight`).
  - Assert dropdown stays strictly within viewport bounds (`y + height <= window.innerHeight`).
  - Assert scroll-to-last-item works and last market row is reachable.
  - Assert rendered item count matches known market list ($\ge 68$ markets).

### Step M6-E8: Panel Loading Indicators & Contextual Tooltips Audit
- **Deepening Additions**:
  - Hard refresh under network throttling (Fast 3G); assert every panel displays a loading skeleton/indicator during fetch.
  - Hover over contextual labels: Fee fields, Margin health, Liquidation price, Oracle, Funding rate, Points.
  - Record tooltip presence and compile an inventory table listing which have tooltips and which don't (without asserting exact wording).

---

## 4. Measurable Assertions & Scope Rules

### 1. Banned Vague Phrases
The following ambiguous assertions are strictly prohibited across all tests:
- ❌ *"Renders cleanly"*
- ❌ *"DOM integrity maintained"*
- ❌ *"Looks good"*

### 2. Mandatory Measurable Assertions
Every test must assert one or more of the following quantitative checks:
1. **Bounding-Box Intersection Checks**:
   ```python
   x_overlap = max(0.0, min(b1.x + b1.width, b2.x + b2.width) - max(b1.x, b2.x))
   y_overlap = max(0.0, min(b1.y + b1.height, b2.y + b2.height) - max(b1.y, b2.y))
   assert (x_overlap * y_overlap) <= 1.0  # Zero overlap tolerance
   ```
2. **Horizontal Overflow Detection**:
   ```python
   assert loc.evaluate("el => el.scrollWidth <= el.clientWidth")
   ```
3. **Minimum Usable Dimension Thresholds**:
   - Chart: width $\ge 300$px, height $\ge 250$px.
   - Order Book: width $\ge 180$px.
   - Trade Ticket: width $\ge 240$px.
   - Tables: height $\ge 150$px.
4. **Element Reachability via Viewport Coordinates**:
   ```python
   cx = box["x"] + box["width"] / 2
   cy = box["y"] + box["height"] / 2
   assert page.evaluate(f"() => {{ const el = document.elementFromPoint({cx}, {cy}); return el !== null; }}")
   ```
5. **Full-Page Screenshot per Step**:
   - Every step must save a full-page screenshot named: `{step_id}_{browser}_{width}_{mode}.png` (e.g. `m6_a1_chrome_1440_pro.png`).

### 3. Scope Rules Compliance
- Do NOT inspect client stores (e.g. Redux / Zustand internal state) or CSS stylesheets.
- Only read `localStorage` keys where explicitly mandated by the worksheet (`gdx-layout-mode`).
- Record observed layout transitions rather than asserting fixed arbitrary breakpoints.

---

## 5. Missing Scenario Groups

### Group A: Layout & State Integrity
1. **Mode Switch During Open Draft**: Enter price/size in trade ticket, switch mode; assert input values are preserved or cleanly reset without NaN/crash.
2. **Mode Switch with Open Popover**: Switch mode while a dropdown/popover is open; assert popper closes cleanly without leaving orphan backdrop layers.
3. **Mode Switch Mid-Chart-Load**: Throttle network, trigger layout switch while TradingView chart is loading; assert chart mounts cleanly without blank canvas.
4. **Rapid Repeated Switching**: Thrash Balanced $\to$ Pro $\to$ Basic $\to$ Pro in $<2$s; assert UI settles into final selected mode without race conditions.
5. **Corrupt LocalStorage Fallback**: Set `localStorage.setItem("gdx-layout-mode", "foo")` and `"{bad:json}"`; hard reload; assert defaults cleanly to Balanced.
6. **Multi-Tab Layout Independence**: Tab 1 in Pro, Tab 2 in Basic; assert each tab maintains its layout mode independently.
7. **Deep Links**: Navigate directly to `#/trade/BTC?tab=positions` in Basic, Balanced, and Pro; assert Positions tab mounts cleanly in all three.
8. **Browser Back/Forward Navigation**: Use `page.go_back()` and `page.go_forward()`; assert view mounts without blank screen.
9. **Browser Zoom Levels**: Test viewports at 125%, 150%, 200% zoom; assert controls stay reachable and no button is clipped off screen.
10. **Ultra-Wide and Short Viewports**: Test $2560\times 1440$px (ultra-wide) and $1440\times 500$px (short); assert no vertical clipping of submit button.

### Group B: Trading UI Correctness
1. **Decimal & Tick Size Isolation**: Switch from BTC (1 decimal) to DOGE (5 decimals); assert price field never leaks prior market decimals or tick sizes.
2. **Base/Quote Unit Round-Trip**: Toggle size unit from BTC to USDC and back; assert numerical values round-trip without floating-point drift.
3. **Order Book Precision & Depth Bars**: Verify asks are sorted descending, bids descending, spread is non-negative, and depth bars scale relative to max cumulative volume.
4. **Venue Aggregation Sum**: When multiple venues are selected, assert total aggregated volume equals the sum of individual venue volumes.
5. **Ticket Validation Edge Cases**: Test input rejection on zero, negative numbers, `NaN`, scientific notation (`1e3`), pasted non-numeric values, and locale comma separators.
6. **Chart Symbol & Timeframe Sync**: Switch market; assert chart header symbol immediately updates to match selected market.
7. **Leverage Dialog Bounds & Cancel Invariance**: Test slider bounds (1x to max leverage); click Cancel; assert leverage value remains unchanged.
8. **Buy/Sell Actionable States**: Verify submit button states under zero balance, reduce-only mode, and delisted market.

### Group C: Network & Data Resilience
1. **Slow 3G Simulation**: Throttle network to Slow 3G; verify loading skeleton states display across all panels.
2. **Blocked API Endpoints**: Block `/api/v1/ticker`; verify UI fails closed with informative error rather than white screen.
3. **WebSocket Drop & Reconnection**: Terminate WebSocket; assert connection status indicator updates to yellow/red disconnected state; restore network; assert green connected state resumes.
4. **New Account Empty States**: Verify clean empty states for accounts with zero working orders and zero trade history.

### Group D: Accessibility & Robustness
1. **Keyboard-Only Navigation**: Navigate layout selector, modals, and dropdowns using `Tab`, `Enter`, and `Escape`; assert Tab focus is strictly trapped inside open modals.
2. **Tooltip Keyboard Reachability**: Assert tooltips are triggered upon keyboard focus (`:focus-visible`), not solely mouse hover.
3. **ARIA Semantics on Mode Cards**: Assert mode cards contain appropriate `role="button"` and `aria-label` or `aria-selected` attributes.
4. **Console Error & Uncaught Exception Monitoring**: Listen to `page.on("console")` and `page.on("pageerror")`; assert zero unhandled exceptions throughout execution.

### Group E: Timestamps & Timezone Consistency (Complete Section)
1. **Timezone Display & Labeling**: Verify UTC vs Local timezone indicator in header (`20:02:08 UTC`); assert consistent labeling across tables, tooltips, and chart axis.
2. **Order Timestamp Consistency**: Verify that the exact same order displays an identical timestamp across Working Orders, Order History, and Detail modals.
3. **Format, Locale & Truncation**: Test 12h/24h formatting, date order (`MM-DD` vs `DD-MM`), and assert narrow columns never truncate time digits.
4. **History Sorting**: Verify history table is sorted strictly newest-first, with deterministic tie-breaking for same-second executions.
5. **Live Socket Insertion Stability**: Stream live socket fills; assert new rows insert at the top without causing existing rows to jump while user is scrolling.
6. **Reference Trades Latency & Drift**: Compare venue trade timestamp against client receive timestamp; assert clock drift does not exceed acceptable thresholds after tab backgrounding.
7. **Client Clock Skew Simulation**: Using Playwright `page.clock.set_fixed_time()`:
   - Skew client clock $+5$ minutes: assert no premature "expired" or negative relative time tags.
   - Skew client clock $-5$ minutes: assert no future-dated timestamp anomalies.
   - Skew client clock $\pm 1$ day: assert graceful date formatting without NaN.
8. **Funding Countdown Accuracy**: Verify 8-hour funding countdown counter; assert rollover at boundary without negative or frozen countdowns.
9. **DST & Month/Year Transitions**: Simulate clock at DST boundary and year-end boundary (`Dec 31 23:59:59`); assert correct day grouping.
10. **Chart Candle Timestamps**: Verify candle open timestamp aligns with local/UTC zone; assert live candle updates in real time.
11. **Session & Preference Expiry**: Verify stored layout mode preference does not prematurely expire after long idle.
12. **Order Expiry (GTD/TIF) Validation**: Verify past-date rejection on GTD orders and accurate calculation of remaining time.

---

## 6. Safety Invariant (INV-GLOB-01) Rewording & Enforcement

### Reworded Invariant Statement:
> **INV-GLOB-01**: *"No order, cancel, deposit or withdrawal request is sent except those explicitly approved in the seeding fixture."*

### Enforcement Mechanism:
Rather than relying on a passive local counter, `INV-GLOB-01` is actively enforced at the network layer:
1. **Network Interception Fixture**:
   ```python
   mutating_requests: List[str] = []
   def on_request(req):
       if req.method in ["POST", "PUT", "DELETE"]:
           url_lower = req.url.lower()
           if any(ep in url_lower for ep in ["/order", "/trade", "/deposit", "/withdraw", "/transfer"]):
               mutating_requests.append(f"{req.method} {req.url}")
   page.on("request", on_request)
   ```
2. **Teardown Assertion**:
   ```python
   assert len(mutating_requests) == 0, (
       f"INV-GLOB-01 VIOLATION: Unauthorized mutating financial requests dispatched: {mutating_requests}"
   )
   ```
3. **Step M6-E6 Modal CTA Isolation**:
   - In Step M6-E6, when testing the primary CTA double-click guard on deposit/withdrawal modals, network requests are explicitly intercepted and mocked/stubbed (`page.route("**/deposit**", lambda r: r.fulfill(status=200, body='{"status":"ok"}'))`) or run against an approved, isolated testnet fixture. Zero unapproved live transactions reach the blockchain or matching engine.

---

## 7. Risks, Blocked Steps & Open Questions

1. **Risk 1: Cloudflare 403 on Localisation Chunks during Language Switching**:
   - *Observation*: During M7-B4, Cloudflare returned HTTP 403 on language chunk downloads (`assets/hi-*.js`).
   - *Impact on M6*: M6 focuses on desktop layouts in English (`localStorage.getItem('godark-language') == 'en'`), so language switching is isolated; however, locale dropdown bounds in M6-E1/E6 must not trigger chunk errors.
2. **Risk 2: Dark Pool Architecture vs Reference Order Book**:
   - *Clarification*: GoDark DEX executes orders in a dark pool (zero public orders in DOM). The Order Book rendered in Pro and Balanced is a **Reference Order Book** aggregating external venues (Binance, Coinbase, Bybit, OKX). Step M6-D1 tests the venue toggles of this Reference Order Book.
3. **Risk 3: Seeding Dependency for Orders Table (M6-E2, M6-E3, M6-E4)**:
   - *Requirement*: Steps M6-E2, M6-E3, and M6-E4 require populated rows in the Working Orders and History tables to test alignment, expansion, and horizontal scrolling.
   - *Mitigation*: Ensure approved testnet seed orders are present or utilize seeded mock data via CDP route interception to populate tables without financial mutation.
4. **Open Question: Exact Breakpoint Behavior on Mobile Viewports (<375px)**:
   - *Assumption*: Below 768px, GoDark DEX collapses desktop multi-column panels into a mobile single-column trade view with a bottom navigation bar. We record the exact observed transition widths rather than asserting hardcoded desktop layouts.
