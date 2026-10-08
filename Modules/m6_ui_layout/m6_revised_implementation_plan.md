# Module 6 Revised Implementation Plan: UI, Layout & Modes

**Target Feature Vector**: `Modules/m6_ui_layout/`  
**Test Suite File**: [`Modules/m6_ui_layout/test_ui_layout_flows.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_flows.py)  
**Test Skeleton File**: [`Modules/m6_ui_layout/test_ui_layout_skeleton.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_skeleton.py)  
**Specification Source of Truth**: [`Modules/m6_ui_layout/ui_layout_spec.md`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/ui_layout_spec.md)  
**Target Environments**: Desktop Web (Native Chrome over CDP `http://127.0.0.1:9222`, Chromium, Firefox, WebKit, Microsoft Edge)  
**Safety Invariant**: `INV-GLOB-01` — *"No order, cancel, deposit or withdrawal request is sent except those explicitly approved in the seeding fixture."* Actively enforced via method/path-aware `page.route` abortion, approved stub segregation, and client-side WebSocket send blocking.  
**Scope Accounting**: Exactly **18 Worksheet Steps** (A1–A5, B1–B2, C1–C2, D1–D2, E1–E4, E6–E8; Step E5 retired per worksheet) + **1 Defect Regression Test** (`M6-X-DEF1`) + **29 Extended Scenario Tests** (`M6-X-LS1` to `M6-X-TS9`).

---

## 1. Requirements Traceability Matrix

> **Primary Worksheet Accounting**: **`18 steps: 0 pass / 0 fail / 0 blocked / 18 not executed`**  
> **Extended Scenarios Accounting**: **`31 extended scenarios: 0 pass / 0 fail / 0 blocked / 31 not executed`**  
> **Total Test Suite**: **`49 test cases: 0 pass / 0 fail / 0 blocked / 49 not executed`**

### Section 1.1: Core Worksheet Steps (18 Steps)

| Step ID | Test Function | Measurable Assertion(s) | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| **M6-A1** | `test_m6_a1_pro_layout_panels_and_resize_handles` | 1. Zero bounding-box intersection between sibling panels (`overlap <= 1.0px²`).<br>2. Dynamic panel dimensions logged; assert no clipping and all interactive controls reachable via `elementFromPoint`.<br>3. Dragging rendered handles $\pm 50$px preserves usable adjacent content without overflow. | Panel/handle inventory + `m6_a1_chrome_1440_pro.png` | **NOT EXECUTED** |
| **M6-A2** | `test_m6_a2_balanced_layout_panels_and_tabs` | 1. Zero bounding-box intersection between sibling panels (`overlap <= 1.0px²`).<br>2. Account balance, working orders count, and market ticker identical before and after layout switch.<br>3. Centre tab toggling unhides active panel and hides sibling. | Panel/tab inventory + state snapshot diff + `m6_a2_chrome_1440_balanced.png` | **NOT EXECUTED** |
| **M6-A3** | `test_m6_a3_basic_layout_full_width_chart` | 1. Reference Order Book count == 0.<br>2. Reference Trades count == 0.<br>3. $\Delta(\text{chart\_box.width}, \text{chart\_container.clientWidth}) \le 2$px. | Element absence log + chart width delta + `m6_a3_chrome_1440_basic.png` | **NOT EXECUTED** |
| **M6-A4** | `test_m6_a4_layout_selector_popover_cards_and_no_paywall` | 1. Exactly 3 mode cards (Basic, Balanced, Pro) each containing graphical diagram.<br>2. Current mode highlighted (`aria-selected="true"`, `data-active="true"`, or computed active border).<br>3. Click card switches mode and closes popover.<br>4. Zero paywall indicators: no lock icons (`svg[data-icon="lock"]`), no "Premium"/"Unlock" badges, zero commercial paywall regex matches (`r"\b(upgrade plan\|paid subscription\|billing portal\|pricing tier\|\$\d+/month)\b"`), and zero billing network calls. | Card inventory + DOM scan + network log + `m6_a4_chrome_1440_popover.png` | **NOT EXECUTED** |
| **M6-A5** | `test_m6_a5_account_metrics_position_per_mode` | 1. In Balanced: $\text{metrics.y} < \text{ticket.y}$ (above trade panel).<br>2. In Pro & Basic: $\text{metrics.y} > \text{ticket.y}$ (below trade panel).<br>3. Dynamic text snapshot: all metrics rendered in Balanced are identical in Pro and Basic. | Coordinates table across 3 modes + value diff log + `m6_a5_chrome_1440_{mode}.png` | **NOT EXECUTED** |
| **M6-B1** | `test_m6_b1_layout_mode_localstorage_persistence_and_defaults` | 1. `localStorage.getItem("gdx-layout-mode") == "pro"` survives hard reload.<br>2. Switching to Basic updates key to `"basic"`.<br>3. Clearing key and reload defaults to **Balanced** (header reflects Balanced, not Basic).<br>4. First render writes `"balanced"` back to localStorage. | Key/render log + header state + `m6_b1_chrome_1440_refresh.png` | **NOT EXECUTED** |
| **M6-B2** | `test_m6_b2_market_venue_selection_consistency_across_cycling` | 1. Selected market and selected venues persist across Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.<br>2. Zero stale values from prior market appear under new market.<br>3. Record (do not fail) whether draft inputs (Price/Size) and tab state persist or reset. | Market/venue log + draft retention record + `m6_b2_chrome_1440_cycling.png` | **RECORDED** |
| **M6-C1** | `test_m6_c1_incremental_responsive_sweep_pro` | 1. Sweep from 1920px down to narrowest width (20px steps with 1px binary-search refinement around transitions).<br>2. Controls from initial inventory remain reachable via `elementFromPoint`.<br>3. Zero body horizontal overflow (`scrollWidth <= clientWidth`).<br>4. Discovered narrowest width persisted to `.m6_discovered_config.json`. | Transition width table + narrowest width metric + `m6_c1_chrome_{w}_pro.png` | **RECORDED** |
| **M6-C2** | `test_m6_c2_basic_and_pro_at_full_half_narrow_viewports_and_balances` | 1. Basic & Pro tested at 1440px, 720px, and dynamically discovered narrowest width from `.m6_discovered_config.json`.<br>2. Balances amount entry: `input.scrollWidth <= input.clientWidth` (no overflow typing `123456.78`).<br>3. Confirm button reachable and visible in viewport at all widths.<br>4. Zero element overlap across header, ticket, tables. | Amount input scrollWidth metrics + Confirm reachability log + `m6_c2_chrome_{w}_{m}.png` | **NOT EXECUTED** |
| **M6-D1** | `test_m6_d1_order_book_venue_deselection_prevention_and_independence` | 1. Deselection guard: at least 1 venue button remains selected in Order Book (all-off prevented).<br>2. Order Book and Reference Trades maintain independent venue state.<br>3. Basic mode confirms absence of Order Book. | Venue toggle state matrix + independence diff log + `m6_d1_chrome_1440_venues.png` | **NOT EXECUTED** |
| **M6-D2** | `test_m6_d2_size_header_global_unit_flip_and_persistence` | 1. Clicking Size header in Order Book flips global size unit (dynamically detected base $\leftrightarrow$ quote).<br>2. Trade panel size unit label flips simultaneously.<br>3. Unit flip persists across layout switches and browser reload. | Unit string before/after click + post-reload persistence log + `m6_d2_chrome_1440_unit.png` | **NOT EXECUTED** |
| **M6-E1** | `test_m6_e1_header_navigation_element_spacing` | 1. Adjacent header item spacing is 8–16px across full desktop width.<br>2. Zero elements touching or overlapping (`gap > 0`).<br>3. Binary-search refinement records exact narrowest width where spacing holds, and width where it breaks. | Element gap measurement table + threshold boundary log + `m6_e1_chrome_spacing.png` | **RECORDED** |
| **M6-E2** | `test_m6_e2_orders_area_tabs_sort_controls_and_live_indicators` | 1. Column headers and row cells align based on `textAlign`: right edges match for numeric, centers match for center, left edges match for left ($|\Delta| \le 3$px).<br>2. Sort carets do not collide with column text labels.<br>3. Live status indicator does not collide with adjacent tabs/buttons.<br>4. Tables populated deterministically via mock data. | Column coordinate alignment matrix + collision log + `m6_e2_chrome_alignment.png` | **NOT EXECUTED** |
| **M6-E3** | `test_m6_e3_order_table_horizontal_scroll_and_sticky_identifiers` | 1. Table values remain aligned under headers during horizontal scroll.<br>2. Critical identifiers (`Symbol`, `Side`, `Order ID`) remain visible in viewport or clearly identifiable.<br>3. Record maximum scroll distance (`scrollWidth - clientWidth`). | Scroll distance metric + identifier visibility check + `m6_e3_chrome_scroll.png` | **RECORDED** |
| **M6-E4** | `test_m6_e4_order_summary_and_history_expandability_basic_and_pro` | 1. Order Summary panel and History details readable, scrollable, expandable in Basic and Pro.<br>2. No text truncation obscuring price/size values.<br>3. Container dimensions usable (`width > 0`, `height > 0`). | Dimensions table + scrollability check + `m6_e4_chrome_{mode}_history.png` | **NOT EXECUTED** |
| **M6-E6** | `test_m6_e6_modal_dialogs_single_close_lifecycle_and_cta_disabled` | 1. Reachable modals (Deposit, Withdrawal, Referral, Tier, Leverage, Settings) have exactly 1 close control.<br>2. Close button does not overlap any modal button/title.<br>3. CTA disables immediately upon click (double-click guard) with approved stub route.<br>4. Visible success/error state rendered. | Modal audit table + close coordinate check + CTA disabled state log + screenshots | **NOT EXECUTED** |
| **M6-E7** | `test_m6_e7_trading_pair_switcher_dropdown_bounds_and_count` | 1. Dropdown has explicit max-height (`scrollHeight > clientHeight`).<br>2. Stays within viewport bounds (`box.y + height <= window.innerHeight`).<br>3. Scroll-to-last-item works; last item reachable.<br>4. Item count matches dynamic baseline from markets API. | Dropdown bounds vs viewport + market count + last symbol + `m6_e7_chrome_pair_drop.png` | **NOT EXECUTED** |
| **M6-E8** | `test_m6_e8_panel_loading_indicators_and_contextual_tooltips` | 1. Panel loading states asserted during active fetch by holding API response via `page.route` until explicit release.<br>2. State diff compares held DOM against blank DOM and loaded DOM.<br>3. Hover over contextual labels: Fee, Margin health, Liquidation price, Oracle, Funding, Points.<br>4. List which labels have tooltips and which don't. | Loading state DOM diff log + tooltip inventory table + screenshots | **NOT EXECUTED** |

---

### Section 1.2: Defect-Candidate Regression & Extended Scenarios (31 Steps)

| Step ID | Test Function | Measurable Assertion(s) | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| **M6-X-DEF1** | `test_m6_defect_popover_hash_route_collision` | 1. Open layout popover on `#/trade/BTC`.<br>2. While popover is unmounting, trigger route mutation to `#/trade/BTC?tab=positions`.<br>3. Zero unhandled exceptions (`pageerror` == 0).<br>4. Popover unmounts within 1000ms without runner timeout. | Defect candidate execution log + console error log + `m6_x_def1_popover_route.png` | **NOT EXECUTED** |
| **M6-X-LS1** | `test_m6_ls1_mode_switch_during_unsubmitted_order_draft` | Input draft preserved or cleanly reset without NaN or form crash across mode switches. | Draft state comparison log + screenshot | **NOT EXECUTED** |
| **M6-X-LS2** | `test_m6_ls2_mode_switch_mid_chart_load` | Throttled chart load interrupted by mode switch mounts cleanly without blank canvas. | Canvas mount check + screenshot | **NOT EXECUTED** |
| **M6-X-LS3** | `test_m6_ls3_rapid_repeated_layout_switching_thrash` | Rapid mode switching (<2s) settles into final selected mode without race conditions. | Settle state metric + screenshot | **NOT EXECUTED** |
| **M6-X-LS4** | `test_m6_ls4_browser_zoom_scaling_125_150_200` | Zoom at 125%, 150%, 200% preserves reachable controls and zero clipped CTAs. | Reachability log + screenshots | **NOT EXECUTED** |
| **M6-X-LS5** | `test_m6_ls5_ultra_wide_and_short_viewports` | $2560\times 1440$px and $1440\times 500$px viewports maintain usable layouts. | Dimension logs + screenshots | **NOT EXECUTED** |
| **M6-X-LS6** | `test_m6_ls6_corrupt_localstorage_fallback_to_balanced` | *(Exploratory)* Values `"foo"`, `""`, `"{bad:json}"` fallback cleanly to Balanced. | Key readback log + screenshot | **NOT EXECUTED** |
| **M6-X-TR1** | `test_m6_tr1_unit_round_trip_drift` | Toggling size unit base $\to$ quote $\to$ base maintains exact numerical precision. | Precision delta metric $\le 10^{-6}$ | **NOT EXECUTED** |
| **M6-X-TR2** | `test_m6_tr2_venue_aggregation_sum` | Reference depth aggregated volume equals the mathematical sum of selected venues. | Volume summation diff == 0 | **NOT EXECUTED** |
| **M6-X-TR3** | `test_m6_tr3_order_book_precision_and_spread` | Asks sorted descending, bids descending, spread non-negative ($\ge 0$). | Sort order check + spread metric | **NOT EXECUTED** |
| **M6-X-TR4** | `test_m6_tr4_leverage_bounds_and_cancel_invariance` | Slider bounds 1x to max; clicking Cancel leaves leverage strictly unmutated. | Pre/post leverage comparison log | **NOT EXECUTED** |
| **M6-X-TR5** | `test_m6_tr5_buy_sell_cta_disabled_states` | Submit button disabled under zero balance or invalid ticket input. | Disabled attribute / opacity check | **NOT EXECUTED** |
| **M6-X-TR6** | `test_m6_tr6_chart_symbol_sync_on_market_switch` | Chart title immediately synchronizes with newly selected market ticker. | Chart title string diff == 0 | **NOT EXECUTED** |
| **M6-X-NW1** | `test_m6_nw1_slow_3g_loading_skeletons` | Under Slow 3G network conditions, all panels display loading skeletons. | Skeleton visibility log + screenshot | **NOT EXECUTED** |
| **M6-X-NW2** | `test_m6_nw2_blocked_api_graceful_error_state` | Blocked `/api/v1/ticker` displays an informative error card rather than white screen. | Error card text + screenshot | **NOT EXECUTED** |
| **M6-X-NW3** | `test_m6_nw3_websocket_drop_and_reconnect_indicators` | Terminating WebSocket updates indicator to disconnected; reconnect restores green state. | Status dot color / class check | **NOT EXECUTED** |
| **M6-X-NW4** | `test_m6_nw4_new_account_empty_states` | Empty states for zero orders and zero history display clean placeholder graphics. | Empty state container verification | **NOT EXECUTED** |
| **M6-X-AC1** | `test_m6_ac1_keyboard_navigation_popover_dropdown_modal` | Popovers, dropdowns, and modals operate completely via `Tab`, `Enter`, and `Escape`. | Focus element sequence log | **NOT EXECUTED** |
| **M6-X-AC2** | `test_m6_ac2_focus_reachable_tooltips` | Tooltips trigger upon keyboard focus (`:focus-visible`), not exclusively mouse hover. | Tooltip visibility on focus | **NOT EXECUTED** |
| **M6-X-AC3** | `test_m6_ac3_aria_semantics_on_mode_cards` | Mode cards carry valid `role="button"` and `aria-selected` / `aria-label` attributes. | ARIA attribute audit table | **NOT EXECUTED** |
| **M6-X-AC4** | `test_m6_ac4_global_console_error_capture` | Monitored across all flows: zero unhandled JavaScript exceptions or console errors. | Unhandled error count == 0 | **NOT EXECUTED** |
| **M6-X-TS1** | `test_m6_ts1_timezone_utc_labeling_consistency` | Header, tooltips, and chart axis show consistent UTC / local timezone labeling. | Timezone string scan log | **NOT EXECUTED** |
| **M6-X-TS2** | `test_m6_ts2_cross_panel_order_timestamp_equality` | Identical order displays exact same timestamp in Working Orders, History, and Modal. | Timestamp string diff == 0 | **NOT EXECUTED** |
| **M6-X-TS3** | `test_m6_ts3_sort_stability_for_same_second_executions` | History rows with identical timestamps maintain deterministic, stable order. | Row ID sequence comparison | **NOT EXECUTED** |
| **M6-X-TS4** | `test_m6_ts4_live_inserts_stability_without_jumping_rows` | Live WebSocket order fills insert at top without disrupting table scroll offset. | Scroll top offset invariance check | **NOT EXECUTED** |
| **M6-X-TS5** | `test_m6_ts5_funding_countdown_accuracy_and_rollover` | 8h funding counter decrements accurately and rolls over without negative/frozen values. | Counter progression delta log | **NOT EXECUTED** |
| **M6-X-TS6** | `test_m6_ts6_dst_and_month_year_boundary_transitions` | Simulated clock across month/year boundary formats day groupings cleanly without NaN. | Formatted date string check | **NOT EXECUTED** |
| **M6-X-TS7** | `test_m6_ts7_chart_candle_open_times_and_timeframe_sync` | Candle open times align with UTC/local zone and visible range is preserved on change. | Axis timestamp coordinate check | **NOT EXECUTED** |
| **M6-X-TS8** | `test_m6_ts8_reference_trades_venue_vs_receive_time_drift` | Compares venue timestamp vs client receive time; verifies clock drift within bounds. | Clock drift metric $\le 2000$ms | **NOT EXECUTED** |
| **M6-X-TS9** | `test_m6_ts9_gtd_tif_order_expiry_validation` | Validates past-date rejection on Good-Till-Date orders and accurate remaining time. | Rejection toast / field check | **NOT EXECUTED** |
| **INV-GLOB-01** | `test_m6_i1_financial_safety_invariant` | Zero unexpected financial mutations. Unexpected mutation requests == 0; blocked WS frames == 0. | Network mutation log == 0 | **NOT EXECUTED** |

---

## 2. Full Cross-Browser $\times$ Step Execution Grid

Every step defaults to `NOT EXECUTED`. Artifact filenames follow `{step_id}_{browser}_{width}_{mode}.png`:

| Step ID | Native Chrome (CDP `9222`) | Chromium (Playwright) | Firefox (Gecko) | WebKit (*Engine Caveat*) | Microsoft Edge (Blink) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M6-A1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-A2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-A3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-A4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-A5** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-B1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-B2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-C1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-C2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-D1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-D2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E7** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-E8** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-DEF1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-LS1..6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR1..6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-NW1..4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-AC1..4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS1..9** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **INV-GLOB-01** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |

> *Driver Caveat Note*: Playwright WebKit uses Apple's open-source WebKit rendering engine, but does not replicate Safari's proprietary browser shell or macOS native extension runtime. CDP-specific commands (`Network.emulateNetworkConditions`) operate exclusively on Chromium-based runners.

---

## 3. Defect-Candidate Regression Design: Popover & Hash Route Collision

### Context & Failure Mechanism
When a Radix UI popover (e.g. Layout Selector) is open, navigating via hash route mutation to `#/trade/BTC?tab=positions` triggers an unmount race condition where popper backdrop layers collision with Radix portal containers, causing an unhandled JavaScript exception (`Cannot read properties of null`) and an indefinite 30s test runner hang.

### Test ID: `M6-X-DEF1` (`test_m6_defect_popover_hash_route_collision`)
- **Preconditions**: Attached Chrome on `#/trade/BTC`, Balanced mode active.
- **Reproduction Sequence**:
  1. Click top navigation button `Layout` to mount Radix popover.
  2. While popover is visible, dispatch hash route change: `window.location.hash = "#/trade/BTC?tab=positions"`.
  3. Attempt to interact with the Positions tab table.
  4. Measure popper unmount timing and monitor `page.on("pageerror")`.
- **Measurable Assertions**:
  1. `unhandled_errors.length == 0` (zero uncaught exceptions).
  2. Popover unmounts within 1000ms.
  3. Subsequent navigation back to `#/trade/BTC` executes cleanly.
- **Reporting Format**:
  ```
  [DEFECT CANDIDATE] Popover Hash Route Mutation Collision
  Repro Steps: (1) Open Layout Popover on #/trade/BTC, (2) Hash route to ?tab=positions, (3) Click tab.
  Browser: Chrome CDP (127.0.0.1:9222) | Viewport: 1440x900 | Mode: Balanced
  Observed: [PASS or DEFECT with stack trace]
  ```

---

## 4. Safety Invariant (`INV-GLOB-01`) Enforcement Architecture

### Segregation of Approved Stubs vs Unexpected Mutations
To resolve the contradiction where Step M6-E6 deliberately clicks deposit/withdraw CTAs:
1. **Approved Stubs Registry**:
   ```python
   approved_stub_routes = set()
   def allow_approved_stub(endpoint_pattern: str):
       approved_stub_routes.add(endpoint_pattern)
   ```
2. **Method & Path Aware Route Interception**:
   ```python
   MUTATION_METHODS = ["POST", "PUT", "DELETE", "PATCH"]
   FINANCIAL_PATH_REGEX = re.compile(
       r"/api/v\d+/(orders?|trades?|deposits?|withdrawals?|transfers?|positions?/close)",
       re.IGNORECASE
   )
   def active_safety_guard(route: Route, request: Request):
       if request.method in MUTATION_METHODS:
           url = request.url
           if FINANCIAL_PATH_REGEX.search(url):
               if any(p in url for p in approved_stub_routes):
                   # Approved stub (e.g. M6-E6 CTA double-click test)
                   route.fulfill(status=200, content_type="application/json", body='{"status":"stubbed"}')
                   return
               else:
                   # Unauthorized mutation! Block and record
                   print(f"[BLOCKED MUTATION] {request.method} {url}")
                   route.abort("blockedbyclient")
                   unexpected_mutations.append(f"{request.method} {url}")
                   return
       route.continue_()
   page.route("**/*", active_safety_guard)
   ```
3. **Active Client-Side WebSocket Blocking**:
   ```python
   page.add_init_script("""
   const origSend = WebSocket.prototype.send;
   WebSocket.prototype.send = function(data) {
       if (typeof data === 'string' && /order|trade|deposit|withdraw/i.test(data)) {
           window.__blocked_ws_mutations = (window.__blocked_ws_mutations || []);
           window.__blocked_ws_mutations.push(data);
           console.warn('[INV-GLOB-01 BLOCKED WS FRAME]', data);
           return; // Drop mutating frame!
       }
       return origSend.apply(this, arguments);
   };
   """)
   ```

---

## 5. Methodological Refinements & Empirical Selectors

### 1. Account Metrics Empirical Placement (Step M6-A5)
Live DOM inspection of GoDark DEX confirmed:
- Account Metrics is a designated container with text **`Account Metrics Overview Performance`** and live balances (`$1,000,002.23`).
- In Basic mode: Located at `y = 602.0px`, strictly **below** the Trade Ticket (`y = 88.0px` to `561.0px`).
- In Balanced mode: Located at `y < ticket.y`, strictly **above** the Trade Ticket.
- Dynamic snapshotting records the exact rendered labels and values without guessing.

### 2. Layout Popover Empirical Structure (Step M6-A4)
Live DOM inspection confirmed:
- Popover wrapper: `[data-radix-popper-content-wrapper]`.
- Contains exactly 3 buttons (`button.all()`): `[0] Basic`, `[1] Balanced`, `[2] Pro`.
- Switching mode is accomplished by clicking `cards[index].click()`.

### 3. Modal Dialog Close Buttons (Step M6-E6)
Live DOM inspection of Deposit modal confirmed:
- Close control is rendered as `button:has-text("Close dialog")` (not a raw character `✕`).
- Close control selector: `button:has-text("Close dialog"), button[aria-label*="close" i], button:has-text("Cancel")`.

### 4. Step M6-E8: Loading State Detection via DOM State Diff
- **Method**: Hold `/api/v1/ticker*` via `page.route` until an explicit release signal.
- **Verification**: Capture DOM state during hold; compare against blank DOM and fully loaded DOM. Verify presence of animated skeletons or loading containers.

### 5. Binary-Search Granularity for Width Transitions (Steps M6-C1 & M6-E1)
When a 20px step detects a layout change, a binary search (1px resolution) pinpoints the exact boundary width. Discovered narrowest width is saved to `Modules/m6_ui_layout/.m6_discovered_config.json` for Step M6-C2.

---

## 6. Risk Ownership, Approvals & Flake Policy

### 1. Risk Ownership Matrix

| Risk / Dependency | Owner | Required Approval | Contingency / Denial Fallback |
| :--- | :--- | :--- | :--- |
| **Financial Mutation Guard (`INV-GLOB-01`)** | Lead QA Automation Engineer | Zero live mutation policy | Strict active route abort (`blockedbyclient`) and client-side WebSocket drop. |
| **Testnet Seed Order Exemption** | Security & Trading Lead | Written approval for testnet live orders | If denied, table alignment tests strictly run against mock data via `page.route`. |
| **Radix UI Route Collision (`?tab=positions`)** | Frontend Architect | Code fix for popper unmount lifecycle | Sanitize hash URL before each step to prevent Radix unmount state leaks. |
| **Cloudflare Language Chunk 403 Errors** | DevOps / Infra Lead | WAF whitelisting for language chunk CDN | Retain English locale default (`godark-language = en`) during layout execution. |

### 2. Flake and Retry Policy
1. **Network Timing / CDP Connection**:
   - A maximum of **2 retries** is permitted for transient CDP websocket drops or slow chunk downloads, with exponential backoff (1s, 2s).
   - Every retry is explicitly logged: `[RETRY OBSERVATION] Step {step_id} attempt {n}`.
2. **Layout Geometry Failures (Overlap, Horizontal Overflow, Alignment)**:
   - **Zero retries** permitted. If two sibling panels collide, an element horizontally overflows, or a column misaligns, the test fails immediately as a verified layout defect.

---

## 7. Standardized Bug Report Template

Per worksheet rules, each reported finding follows this format:

```markdown
### M6 Defect Report
- **Module**: M6 — UI, Layout & Modes
- **Step**: <Worksheet Step ID, e.g. M6-E3>
- **Browser**: <Chrome | Firefox | WebKit | Edge>
- **Width**: <Pixel width, e.g. 1024px>
- **Mode**: <Basic | Balanced | Pro>
- **Observed Defect**: <Concise defect summary>
- **Evidence Screenshot**: `<step_id>_<browser>_<width>_<mode>.png`
- **Reproduction Steps**:
  1. ...
  2. ...
```
