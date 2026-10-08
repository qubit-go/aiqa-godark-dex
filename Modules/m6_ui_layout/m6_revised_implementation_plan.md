# Module 6 Revised Implementation Plan: UI, Layout & Modes

**Target Feature Vector**: `Modules/m6_ui_layout/`  
**Test Suite File**: [`Modules/m6_ui_layout/test_ui_layout_flows.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_flows.py)  
**Test Skeleton File**: [`Modules/m6_ui_layout/test_ui_layout_skeleton.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_skeleton.py)  
**Specification Source of Truth**: [`Modules/m6_ui_layout/ui_layout_spec.md`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/ui_layout_spec.md)  
**Target Environments**: Desktop Web (Chrome / Chromium over CDP `http://127.0.0.1:9222`, Firefox, WebKit / Safari, Microsoft Edge), Testnet  
**Safety Invariant**: `INV-GLOB-01` — *"No order, cancel, deposit or withdrawal request is sent except those explicitly approved in the seeding fixture."* Actively enforced via `page.route` request abortion and WebSocket frame inspection.  
**Scope Accounting**: Exactly **18 Steps** (A1–A5, B1–B2, C1–C2, D1–D2, E1–E4, E6–E8; Step E5 retired per worksheet) + Defect Regression Suite + Scenario Groups A–E.

---

## 1. Requirements Traceability Matrix

> **Worksheet Status Accounting**: **`18 steps: 0 pass / 0 fail / 0 blocked / 18 not executed`**

| Step ID | Test Function | Measurable Assertion(s) | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| **M6-A1** | `test_m6_a1_pro_layout_panels_and_resize_handles` | 1. Zero bounding-box intersection between sibling panels (`overlap <= 1.0px²`).<br>2. Dynamic dimension recording: log all panel dimensions; assert non-zero, non-collapsed (`width > 0`, `height > 0`).<br>3. Handle drag $\pm 50$px preserves adjacent panel usability. | Panel/handle inventory + `m6_a1_chrome_1440_pro.png` | **NOT EXECUTED** |
| **M6-A2** | `test_m6_a2_balanced_layout_panels_and_tabs` | 1. Bounding-box intersection between visible sibling panels == 0.<br>2. Account balance ($USDC), working orders count, and market ticker identical before and after switch.<br>3. Centre tab toggling unhides active panel and hides sibling. | Panel/tab inventory + state snapshot diff + `m6_a2_chrome_1440_balanced.png` | **NOT EXECUTED** |
| **M6-A3** | `test_m6_a3_basic_layout_full_width_chart` | 1. Reference Order Book count == 0.<br>2. Reference Trades count == 0.<br>3. $\Delta(\text{chart\_box.width}, \text{chart\_container.clientWidth}) \le 2$px. | Element absence log + chart width delta + `m6_a3_chrome_1440_basic.png` | **NOT EXECUTED** |
| **M6-A4** | `test_m6_a4_layout_selector_popover_cards_and_no_paywall` | 1. Exactly 3 mode cards (Basic, Balanced, Pro) each containing graphical diagram.<br>2. Current mode highlighted (`aria-selected="true"`, `data-active="true"`, or active class).<br>3. Click card switches mode and closes popover.<br>4. Zero commercial paywall strings matching regex `r"\b(upgrade plan\|paid subscription\|billing portal\|pricing tier\|\$\d+/month)\b"`. | Card inventory + DOM text scan + `m6_a4_chrome_1440_popover.png` | **NOT EXECUTED** |
| **M6-A5** | `test_m6_a5_account_metrics_position_per_mode` | 1. In Balanced: $\text{metrics.y} < \text{ticket.y}$ (above trade panel).<br>2. In Pro & Basic: $\text{metrics.y} > \text{ticket.y}$ (below trade panel).<br>3. Dynamic text snapshot: all metrics rendered in Balanced are identical in Pro and Basic. | Coordinates table across 3 modes + value diff log + `m6_a5_chrome_1440_{mode}.png` | **NOT EXECUTED** |
| **M6-B1** | `test_m6_b1_layout_mode_localstorage_persistence_and_defaults` | 1. `localStorage.getItem("gdx-layout-mode") == "pro"` survives hard reload.<br>2. Switching to Basic updates key to `"basic"`.<br>3. Clearing key and reload defaults to **Balanced** (header reflects Balanced, not Basic).<br>4. First render writes `"balanced"` back to localStorage. | Key/render log + header state + `m6_b1_chrome_1440_refresh.png` | **NOT EXECUTED** |
| **M6-B2** | `test_m6_b2_market_venue_selection_consistency_across_cycling` | 1. Selected market (`ETH`) and selected venues persist across Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.<br>2. Zero stale values from prior market appear under new market.<br>3. Record (do not fail) whether draft inputs (Price/Size) and tab state persist or reset. | Market/venue log + draft retention record + `m6_b2_chrome_1440_cycling.png` | **NOT EXECUTED** |
| **M6-C1** | `test_m6_c1_incremental_responsive_sweep_pro` | 1. 20px sweep (1920 down to narrowest): controls reachable via `elementFromPoint`.<br>2. Zero body horizontal overflow (`scrollWidth <= clientWidth`).<br>3. Log every observed breakpoint/transition width and record narrowest supported width.<br>4. Widening to 1920px restores desktop layout without overlap. | Transition width table + element reachability check + `m6_c1_chrome_{w}_pro.png` | **NOT EXECUTED** |
| **M6-C2** | `test_m6_c2_basic_and_pro_at_full_half_narrow_viewports_and_balances` | 1. Basic & Pro tested at 1440px, 720px, and dynamically discovered narrowest width from M6-C1.<br>2. Balances amount entry: `input.scrollWidth <= input.clientWidth` (no overflow typing `123456.78`).<br>3. Confirm button reachable and visible in viewport at all widths.<br>4. Zero element overlap across header, ticket, tables. | Amount input scrollWidth metrics + Confirm reachability log + `m6_c2_chrome_{w}_{m}.png` | **NOT EXECUTED** |
| **M6-D1** | `test_m6_d1_order_book_venue_deselection_prevention_and_independence` | 1. Deselection guard: at least 1 venue button remains selected in Order Book (all-off prevented).<br>2. Order Book and Reference Trades maintain independent venue state.<br>3. Basic mode confirms absence of Order Book. | Venue toggle state matrix + independence diff log + `m6_d1_chrome_1440_venues.png` | **NOT EXECUTED** |
| **M6-D2** | `test_m6_d2_size_header_global_unit_flip_and_persistence` | 1. Clicking Size header in Order Book flips global size unit (e.g. `BTC` $\leftrightarrow$ `USDC`).<br>2. Trade panel size unit label flips simultaneously.<br>3. Unit flip persists across layout switches and browser reload. | Unit string before/after click + post-reload persistence log + `m6_d2_chrome_1440_unit.png` | **NOT EXECUTED** |
| **M6-E1** | `test_m6_e1_header_navigation_element_spacing` | 1. Adjacent header item spacing is 8–16px across full desktop width.<br>2. Zero elements touching or overlapping (`gap > 0`).<br>3. Record exact narrowest width where spacing holds, and exact width where it breaks. | Element gap measurement table + threshold boundary log + `m6_e1_chrome_spacing.png` | **NOT EXECUTED** |
| **M6-E2** | `test_m6_e2_orders_area_tabs_sort_controls_and_live_indicators` | 1. Row cells match column headers based on `textAlign`: right edges match for numeric, centers match for center, left edges match for left ($|\Delta| \le 3$px).<br>2. Sort carets do not collide with column text labels.<br>3. Live status indicator does not collide with adjacent tabs/buttons.<br>4. Tables populated deterministically via CDP mock data. | Column coordinate alignment matrix + collision log + `m6_e2_chrome_alignment.png` | **NOT EXECUTED** |
| **M6-E3** | `test_m6_e3_order_table_horizontal_scroll_and_sticky_identifiers` | 1. Table values remain aligned under headers during horizontal scroll.<br>2. Critical identifiers (`Symbol`, `Side`, `Order ID`) remain visible in viewport or clearly identifiable.<br>3. Record maximum scroll distance (`scrollWidth - clientWidth`). | Scroll distance metric + identifier visibility check + `m6_e3_chrome_scroll.png` | **NOT EXECUTED** |
| **M6-E4** | `test_m6_e4_order_summary_and_history_expandability_basic_and_pro` | 1. Order Summary panel and History details readable, scrollable, expandable in Basic and Pro.<br>2. No text truncation obscuring price/size values.<br>3. Container dimensions usable (`width > 0`, `height > 0`). | Dimensions table + scrollability check + `m6_e4_chrome_{mode}_history.png` | **NOT EXECUTED** |
| **M6-E6** | `test_m6_e6_modal_dialogs_single_close_lifecycle_and_cta_disabled` | 1. Reachable modals (Deposit, Withdrawal, Referral, Tier, Leverage, Settings) have exactly 1 close control.<br>2. Close X does not overlap any modal button/title.<br>3. CTA disables immediately upon click (double-click guard) with stubbed deposit/withdraw route.<br>4. Visible success/error state rendered. | Modal audit table + close coordinate check + CTA disabled state log + screenshots | **NOT EXECUTED** |
| **M6-E7** | `test_m6_e7_trading_pair_switcher_dropdown_bounds_and_count` | 1. Dropdown has explicit max-height (`scrollHeight > clientHeight`).<br>2. Stays within viewport bounds (`box.y + height <= window.innerHeight`).<br>3. Scroll-to-last-item works; last item reachable.<br>4. Item count dynamically matches known markets list baseline. | Dropdown bounds vs viewport + market count + last symbol + `m6_e7_chrome_pair_drop.png` | **NOT EXECUTED** |
| **M6-E8** | `test_m6_e8_panel_loading_indicators_and_contextual_tooltips` | 1. Panel loading states asserted during active fetch by holding API response via `page.route` artificial delay (1000–3000ms).<br>2. Hover over contextual labels: Fee, Margin health, Liquidation price, Oracle, Funding, Points.<br>3. List which labels have tooltips and which don't. | Loading skeleton log during hold + tooltip inventory table + screenshots | **NOT EXECUTED** |
| **INV-GLOB-01** | `test_m6_i1_financial_safety_invariant` | No order, cancel, deposit or withdrawal request is sent except those explicitly approved in seeding fixture. Verified via active route abortion + WebSocket frame sniffing. | Mutating request attempts aborted == 0; Mutating WS frames == 0 | **NOT EXECUTED** |

---

## 2. Cross-Browser Execution Matrix

Per worksheet instructions, testing spans desktop web on Chrome, Firefox, Safari (WebKit), and Edge:

| Step ID | Native Chrome (CDP `9222`) | Chromium (Playwright) | Firefox (Gecko) | WebKit (Safari) | Microsoft Edge (Blink) | Notes / Driver Constraints |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **M6-A1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Drag handle interaction |
| **M6-A2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Layout mode switch |
| **M6-A3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Full width chart measurement |
| **M6-A4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Popover cards & paywall scan |
| **M6-A5** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Metrics bounding box coordinates |
| **M6-B1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | `localStorage` persistence |
| **M6-B2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Market & venue cycling |
| **M6-C1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Viewport width incremental sweep |
| **M6-C2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Full/half/narrowest viewports |
| **M6-D1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Venue deselect guard |
| **M6-D2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Size header global unit flip |
| **M6-E1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Header item 8–16px spacing |
| **M6-E2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Alignment (text-align aware) |
| **M6-E3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Horizontal scroll & identifiers |
| **M6-E4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Order summary & history expansion |
| **M6-E6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Modal close lifecycle & stubbed CTA |
| **M6-E7** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Pair switcher dropdown bounds |
| **M6-E8** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | *CDP throttling Chromium-only; Firefox/WebKit use `page.route` delay hold* |
| **INV-GLOB-01**| NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | Active route abortion & WS sniffing |

---

## 3. Explicit Defect-Candidate Regression Design: Popover & Hash Route Collision

- **Context & Symptom**: During rapid tab switching or navigating directly to `#/trade/BTC?tab=positions`, opening the layout selector popover resulted in Radix popover unmount collisions and subsequent test runner timeouts (30s hang).
- **Test ID**: `test_m6_defect_popover_hash_route_collision`
- **Actions**:
  1. Navigate directly to deep link `#/trade/BTC?tab=positions`.
  2. Without clicking intermediate controls, click the layout selector popover button.
  3. Cycle layout to Balanced.
  4. Press Escape to dismiss.
  5. Click bottom tab "Working Orders" (mutating route back to `#/trade/BTC`).
  6. Reopen layout selector popover immediately.
- **Measurable Assertions**:
  1. Zero console errors matching `Radix`, `Popper`, `Cannot read properties of null`, or unhandled promise rejections.
  2. Popover mounts and unmounts within 1000ms without timing out.
  3. Page DOM remains fully mounted (`header`, `main` visible).
- **Evidence**: Network/console log, screenshot `m6_defect_popover_route_collision.png`.

---

## 4. Test Designs for the 9 Missing Worksheet Steps

### Step M6-A5: Account Metrics Position per Mode
- **Preconditions**: Desktop viewport ($1440\times 900$px), user on `#/trade/BTC`.
- **Actions**:
  1. In `Balanced`: Locate metrics container (`div` with Notional Volume/Tier) and Trade Panel (`form` or `[data-testid="trade-panel"]`). Record bounding boxes: `metrics_box_balanced`, `ticket_box_balanced`. Snapshot visible metric labels and text dynamically without guessing names.
  2. In `Pro`: Record bounding boxes: `metrics_box_pro`, `ticket_box_pro`. Snapshot text.
  3. In `Basic`: Record bounding boxes: `metrics_box_basic`, `ticket_box_basic`. Snapshot text.
- **Measurable Assertions**:
  1. `metrics_box_balanced.y < ticket_box_balanced.y` (Metrics sit strictly above Trade Panel in Balanced).
  2. `metrics_box_pro.y > ticket_box_pro.y` (Metrics sit strictly below Trade Panel in Pro).
  3. `metrics_box_basic.y > ticket_box_basic.y` (Metrics sit strictly below Trade Panel in Basic).
  4. Dynamic text snapshots match across Balanced, Pro, and Basic.
- **Evidence**: Coordinate log table, metric values comparison table, full-page screenshots `m6_a5_chrome_1440_{mode}.png`.

### Step M6-B2: Market and Venue Selection Consistency Across Layout Cycling
- **Preconditions**: User on `#/trade/BTC`, Balanced layout active.
- **Actions**:
  1. Switch market to `ETH` (`#/trade/ETH`).
  2. Configure venue selection on Reference Order Book.
  3. Enter an unsubmitted order draft: Price = `2500.5`, Size = `250`.
  4. Cycle layouts: Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.
  5. Inspect current market ticker, Order Book venue toggles, unsubmitted order draft inputs, and active tab.
- **Measurable Assertions**:
  1. Current market remains `ETH` (URL hash `#/trade/ETH`, header ticker shows `ETH`).
  2. Order Book venue selections in Pro and Balanced match the configured state.
  3. Zero stale values from prior market appear under ETH.
  4. Record (do not fail) whether draft inputs (Price, Size) and tab selection persist or reset.
- **Evidence**: Market and venue state comparison log, draft retention record, full-page screenshot `m6_b2_chrome_1440_cycling.png`.

### Step M6-C2: Basic and Pro at Full, Half, and Dynamically Discovered Narrowest Viewports
- **Preconditions**: User on GoDark DEX, test run across both Basic and Pro modes.
- **Actions**:
  1. Reuse narrowest supported width dynamically discovered in M6-C1 (e.g. 360px or 320px).
  2. For each mode (`basic`, `pro`):
     a. Test at widths: `1440px` (Full), `720px` (~Half), and discovered `narrowest` width.
     b. Navigate to Balances screen / Deposit modal.
     c. Type amount `123456.78` into amount input field.
     d. Locate Confirm / Submit button.
     e. Check for horizontal overflow inside input and across the page.
- **Measurable Assertions**:
  1. `input.scrollWidth <= input.clientWidth` (no horizontal overflow when typing amount).
  2. Confirm button is visible in viewport (`box.y + box.height <= window.innerHeight`) and reachable via `elementFromPoint`.
  3. Zero bounding-box intersection between sibling panels across header, trade panel, and tables at all 3 widths.
- **Evidence**: Input scrollWidth vs clientWidth measurements, Confirm reachability log, full-page screenshots `m6_c2_{browser}_{w}_{mode}.png`.

### Step M6-D1: Order Book Venue De-selection Prevention & Independence
- **Preconditions**: Pro or Balanced layout active.
- **Actions**:
  1. Locate venue toggle buttons inside Reference Order Book.
  2. Click each active venue button sequentially in an attempt to deselect every single venue.
  3. Change Order Book venue selection.
  4. Switch to Reference Trades pane and inspect venue toggles.
  5. Switch to Basic mode and inspect Order Book.
- **Measurable Assertions**:
  1. UI strictly prevents turning all venues off: at least 1 venue button maintains `data-state="active"` / `aria-pressed="true"`.
  2. Order Book and Reference Trades maintain independent venue state.
  3. In Basic mode, Order Book is completely absent (`text="Reference Order Book"` count == 0).
- **Evidence**: Venue toggle state matrix after all-deselect attempt, Order Book vs Reference Trades venue comparison table, screenshot `m6_d1_chrome_1440_venues.png`.

### Step M6-D2: Size Header Global Unit Flip & Cross-Session Persistence
- **Preconditions**: Balanced or Pro mode active.
- **Actions**:
  1. Locate "Size" column header in Reference Order Book table. Record initial unit displayed in column header and in Trade Panel size input adornment/label (e.g. base `BTC`).
  2. Click Size header. Record new unit in Order Book and Trade Panel (e.g. quote `USDC`).
  3. Switch layout mode: Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.
  4. Hard reload browser page (`cdp_page.reload()`).
- **Measurable Assertions**:
  1. Clicking Size header flips global size unit from base crypto to quote USDC (or vice versa).
  2. Trade panel size unit label flips simultaneously to match Order Book.
  3. Unit selection persists across layout mode switches and browser reload.
- **Evidence**: Unit text before click, after click, after mode switch, and after reload; screenshot `m6_d2_chrome_1440_unit_flip.png`.

### Step M6-E1: Header Navigation Element Spacing (8–16px) & Narrowest Holding Width
- **Preconditions**: Desktop viewport ($1920\times 900$px), user on `#/trade/BTC`.
- **Actions**:
  1. Identify all sibling items in top navigation header: Logo, Pair selector, Stats bar, Layout switcher, Locale menu, Account menu, Deposit button.
  2. Measure horizontal gap between each adjacent pair: $\text{gap} = \text{box}_{i+1}.\text{x} - (\text{box}_i.\text{x} + \text{box}_i.\text{width})$.
  3. Sweep window width down from 1920px to 320px in 10px decrements.
- **Measurable Assertions**:
  1. At 1920px, spacing between adjacent elements is between 8px and 16px ($\forall i, 8\text{px} \le \text{gap}_i \le 16\text{px}$), with zero touching or overlapping ($\text{gap}_i > 0$).
  2. Record exact narrowest viewport width where the 8–16px spacing holds.
  3. Record exact width where spacing breaks, elements touch, or header items wrap/collapse.
- **Evidence**: Gap measurement table, recorded holding/breaking width metrics, screenshot `m6_e1_chrome_header_spacing.png`.

### Step M6-E2: Orders Area Alignment, Sort Controls & Live Indicators Collision Audit
- **Preconditions**: Tables populated deterministically via CDP mock data injection (`GET /api/v1/orders`).
- **Actions**:
  1. Inventory all actually rendered tabs (e.g. "Open Positions", "Working Orders", "Order History", "Trade History").
  2. Inventory sort controls and live status indicators.
  3. Click each tab; query `window.getComputedStyle(th).textAlign` for each column header.
- **Measurable Assertions**:
  1. Alignment assertion:
     - Right-aligned: $|\text{th.right} - \text{td.right}| \le 3$px.
     - Center-aligned: $|\text{th.center} - \text{td.center}| \le 3$px.
     - Left-aligned: $|\text{th.left} - \text{td.left}| \le 3$px.
  2. Zero collisions between sort carets and column text labels.
  3. Live status indicator does not overlap adjacent tabs or buttons.
  4. Test only labels actually rendered by frontend.
- **Evidence**: Alignment coordinate matrix, collision inspection log, screenshot `m6_e2_chrome_table_alignment.png`.

### Step M6-E3: Order Table Horizontal Scroll, Alignment & Identifiers Visibility
- **Preconditions**: Viewport width constrained to trigger horizontal table overflow (e.g. 800px).
- **Actions**:
  1. Scroll table horizontally by 100px, 200px, and maximum scroll distance.
  2. At each scroll position, verify numerical values remain directly under their respective column headers.
  3. Inspect critical identifiers (`Symbol`, `Side`, `Order ID`).
  4. Measure maximum scroll distance: $\Delta x_{\max} = \text{scrollWidth} - \text{clientWidth}$.
- **Measurable Assertions**:
  1. Values stay strictly aligned with column headers throughout horizontal scroll.
  2. Critical identifiers (`Symbol`, `Side`) remain visible in the viewport or clearly identifiable without mandating CSS `position: sticky`.
  3. Record exact horizontal scroll distance in pixels.
- **Evidence**: Alignment delta at 0px, 100px, 200px scroll; identifier visibility check; scroll distance measurement; screenshot `m6_e3_chrome_horizontal_scroll.png`.

### Step M6-E4: Order Summary and History Readability & Expansion in Basic and Pro
- **Preconditions**: Basic and Pro layout modes.
- **Actions**:
  1. In Pro mode: Locate Order Summary panel and Order History section.
  2. Measure container dimensions (width, height), font size, and line height. Record actual rendered dimensions.
  3. Scroll through history rows; test panel expansion / resize if available.
  4. Switch to Basic mode: Repeat measurements.
- **Measurable Assertions**:
  1. Details are visible and usable; panels are non-collapsed (`width > 0`, `height > 0`).
  2. Numerical values are readable without truncating significant digits.
  3. Scroll container operates smoothly when row count exceeds container height.
- **Evidence**: Panel dimensions table across Basic and Pro, scrollability verification log, full-page screenshots `m6_e4_chrome_{mode}_history.png`.

---

## 5. Methodological Solutions & Safety Net

### 1. Active Safety Invariant (`INV-GLOB-01`) Enforcement
Rather than passive request counting, safety is enforced actively at two layers:
1. **Active HTTP Mutation Abortion**:
   ```python
   FINANCIAL_MUTATION_REGEX = re.compile(
       r"/api/v\d+/(orders?|trades?|deposits?|withdrawals?|transfers?|positions?/close)",
       re.IGNORECASE
   )
   def active_route_guard(route: Route, request: Request):
       if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
           if FINANCIAL_MUTATION_REGEX.search(request.url):
               print(f"[BLOCKED] Aborted unauthorized mutation: {request.method} {request.url}")
               route.abort("blockedbyclient")
               unauthorized_mutations.append(f"{request.method} {request.url}")
               return
       route.continue_()
   page.route("**/*", active_route_guard)
   ```
2. **WebSocket Frame Inspection**:
   ```python
   def on_websocket(ws: WebSocket):
       def on_frame_sent(payload: str):
           if any(term in str(payload).lower() for term in ["order_create", "place_order", "new_order", "cancel_order"]):
               ws_mutation_frames.append(str(payload))
       ws.on("framesent", on_frame_sent)
   page.on("websocket", on_websocket)
   ```

### 2. Seeding Strategy Clarification
- **Policy**: Steps M6-E2, M6-E3, and M6-E4 test table geometry and scrolling using **deterministic mock data injected via `page.route`** (`GET /api/v1/orders`, `GET /api/v1/positions`).
- **Rationale**: Real live orders would violate `INV-GLOB-01` or require manual testnet fund manipulation that fluctuates row counts. Injecting standardized JSON mock rows guarantees consistent table height, scrollable widths, and reproducible header alignment across all browser runners.

### 3. Step M6-E8: Loading State Detection via API Hold
- **Detection Method**: To avoid false positives where a blank panel looks identical to a loading panel, `page.route` intercepts the ticker and depth endpoints (`/api/v1/ticker*`, `/api/v1/depth*`) and delays fulfillment by 2000ms.
- **Verification**: During this 2-second hold, the test queries the DOM for skeleton loaders (`.animate-pulse`, `[role="progressbar"]`, `.skeleton`).
- **Multi-Browser Driver Caveat**: CDP network throttling (`Network.emulateNetworkConditions`) operates only on Chromium/Chrome. On Firefox and WebKit, network delay simulation uses this `page.route` hold method.

---

## 6. Full Coverage for Scenario Groups A through E

### Group A: Layout & State Integrity
1. `test_m6_ga1_corrupt_localstorage_fallback_to_balanced`: Values `"foo"`, `""`, `"{bad:json}"` fallback cleanly to Balanced.
2. `test_m6_ga2_rapid_repeated_layout_switching_thrash`: Rapid switching (<2s) settles into final selected mode without race conditions.
3. `test_m6_ga3_browser_zoom_scaling`: Zoom at 125%, 150%, 200% preserves reachable controls and zero clipped CTAs.
4. `test_m6_ga4_ultra_wide_and_short_viewports`: $2560\times 1440$px and $1440\times 500$px maintain usable layouts.

### Group B: Trading UI Correctness
1. `test_m6_gb1_decimal_and_tick_size_isolation`: Switching BTC $\to$ ETH $\to$ DOGE never leaks prior market decimals or tick sizes.
2. `test_m6_gb2_ticket_validation_edge_cases`: Input rejection on zero, negative, `NaN`, scientific notation (`1e3`), and non-numeric pasted strings.

### Group C: Network & Data Resilience
1. `test_m6_gc1_blocked_api_graceful_error_state`: Blocked `/api/v1/ticker` displays an informative error card rather than an uncaught white screen.

### Group D: Accessibility & Robustness
1. `test_m6_gd1_keyboard_modal_focus_trap_and_escape`: Modals trap Tab focus and dismiss cleanly via Escape.

### Group E: Timestamps & Timezone Consistency
1. `test_m6_ge1_timezone_utc_labeling_consistency`: Header, tooltips, and chart axis show consistent UTC / local timezone labeling.
2. `test_m6_ge2_client_clock_skew_simulation`: Using `page.clock` (or mock timestamps), skew client clock $+5$m, $-5$m, $\pm 1$d; assert no `NaN` or negative relative time tags (`-2m ago`).

---

## 7. Risks, Owners, Approvals & Flake Policy

### 1. Risk Ownership Matrix

| Risk / Dependency | Owner | Required Approval / Action | Contingency / Denial Fallback |
| :--- | :--- | :--- | :--- |
| **Financial Mutation Guard (`INV-GLOB-01`)** | Lead QA Automation Engineer | Zero live mutation policy | Strict active route abort (`blockedbyclient`) and WebSocket frame interception. |
| **Testnet Seed Order Exemption** | Security & Core Trading Lead | Approval for live testnet seeding orders | If denied, all table alignment tests strictly run against mock data via `page.route`. |
| **Radix UI Route Collision (`?tab=positions`)** | Frontend Architect | Code fix for popover unmount lifecycle | Sanitize hash URL before each test step to prevent Radix unmount state leaks. |
| **Cloudflare Language Chunk 403 Errors** | DevOps / Infra Lead | WAF whitelisting for language chunk CDN | Retain English locale default (`godark-language = en`) during layout execution. |

### 2. Flake and Retry Policy
1. **Network Timing / CDP Connection**:
   - A maximum of **2 retries** is permitted for transient CDP websocket drops or slow chunk downloads, with exponential backoff (1s, 2s).
2. **Layout Geometry Failures (Overlap, Horizontal Overflow, Alignment)**:
   - **Zero retries** permitted. If two sibling panels collide, an element horizontally overflows, or a column misaligns, the test fails immediately as a verified layout defect.
