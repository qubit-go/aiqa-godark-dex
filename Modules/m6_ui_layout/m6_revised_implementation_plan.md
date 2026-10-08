# Module 6 Revised Implementation Plan: UI, Layout & Modes

**Target Feature Vector**: `Modules/m6_ui_layout/`  
**Test Suite File**: [`Modules/m6_ui_layout/test_ui_layout_flows.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_flows.py)  
**Test Skeleton File**: [`Modules/m6_ui_layout/test_ui_layout_skeleton.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/test_ui_layout_skeleton.py)  
**Mock Fixture**: [`Modules/m6_ui_layout/m6_mock_fixture.py`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/m6_mock_fixture.py)  
**Discovered Config Cache**: [`Modules/m6_ui_layout/.m6_discovered_config.json`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/.m6_discovered_config.json)  
**Specification Source of Truth**: [`Modules/m6_ui_layout/ui_layout_spec.md`](file:///Users/abhishek/Desktop/agy2_projects/testsuite-godark/Modules/m6_ui_layout/ui_layout_spec.md)  
**Target Environments**: Desktop Web (Native Chrome over CDP `http://127.0.0.1:9222`, Chromium, Firefox, WebKit, Microsoft Edge)  
**Safety Invariant**: `INV-GLOB-01` — *"No order, cancel, deposit or withdrawal request is sent except those explicitly approved in the seeding fixture."* Actively enforced via method/path-aware route abortion, approved stub segregation, and parsed WebSocket frame routing.  
**Scope Accounting**: Exactly **18 Worksheet Steps** (A1–A5, B1–B2, C1–C2, D1–D2, E1–E4, E6–E8; Step E5 retired per worksheet) + **1 Defect Regression Test** (`M6-X-DEF1`) + **29 Extended Scenario Tests** (`M6-X-LS1` to `M6-X-TS9`).

---

## 1. Requirements Traceability Matrix

> **Execution Vocabulary**:
> - **Type**: `Assert` (strict pass/fail verification), `Record` (records app behavior/metrics per worksheet instructions), `Hybrid` (records metrics and asserts critical UI invariants like reachability and overflow).
> - **Status**: `NOT EXECUTED` (pre-run state), `PASS` (fully met), `PASS (MOCKED)` (verified against deterministic mock data), `RECORDED` (data recorded), `FAIL` (defect detected), `BLOCKED` (external dependency unavailable), `N/A` (feature absent or unsupported on driver).
>
> **Accounting Summary**:  
> - **18 Worksheet Steps**: `0 pass / 0 fail / 0 recorded / 0 blocked / 0 N/A / 18 not executed`  
> - **31 Extended Scenarios**: `0 pass / 0 fail / 0 recorded / 0 blocked / 0 N/A / 31 not executed`  
> - **Total Test Suite**: `49 test cases: 0 pass / 0 fail / 0 recorded / 0 blocked / 0 N/A / 49 not executed`

### Section 1.1: Core Worksheet Steps (18 Steps)

| Step ID | Test Function | Type | Measurable Assertion(s) | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M6-A1** | `test_m6_a1_pro_layout_panels_and_resize_handles` | Assert | 1. Zero bounding-box intersection between sibling panels (`overlap <= 1.0px²`).<br>2. Measured geometry: controls inside panel bounds, no unscrollable overflow (`scrollWidth <= clientWidth`), interactive buttons hit via `elementFromPoint`.<br>3. Drag handles $\pm 50$px preserves usable adjacent content. | Panel/handle inventory + `m6_a1_chrome_1440_pro.png` | **NOT EXECUTED** |
| **M6-A2** | `test_m6_a2_balanced_layout_panels_and_tabs` | Assert | 1. Zero bounding-box intersection between sibling panels (`overlap <= 1.0px²`).<br>2. Frozen price fixture ensures account balance, working orders count, and market ticker identical before/after switch.<br>3. Centre tab toggling unhides active panel and hides sibling. | Panel/tab inventory + state snapshot diff + `m6_a2_chrome_1440_balanced.png` | **NOT EXECUTED** |
| **M6-A3** | `test_m6_a3_basic_layout_full_width_chart` | Assert | 1. Reference Order Book count == 0.<br>2. Reference Trades count == 0.<br>3. $\Delta(\text{chart\_box.width}, \text{chart\_container.clientWidth}) \le 2$px. | Element absence log + chart width delta + `m6_a3_chrome_1440_basic.png` | **NOT EXECUTED** |
| **M6-A4** | `test_m6_a4_layout_selector_popover_cards_and_no_paywall` | Assert | 1. Exactly 3 mode cards (Basic, Balanced, Pro) each containing graphical diagram.<br>2. Current mode highlighted (`border-primary` active border class confirmed on live app).<br>3. Click card switches mode and closes popover.<br>4. Zero paywall indicators: no lock icons, no "Premium"/"Unlock" badges, zero commercial paywall regex matches (`r"\b(upgrade plan\|paid subscription\|billing portal\|pricing tier\|\$\d+/month)\b"`), zero billing network calls. | Card inventory + DOM scan + network log + `m6_a4_chrome_1440_popover.png` | **NOT EXECUTED** |
| **M6-A5** | `test_m6_a5_account_metrics_position_per_mode` | Assert | 1. In Balanced: $\text{metrics.y} < \text{ticket.y}$ (above trade panel).<br>2. In Pro & Basic: $\text{metrics.y} > \text{ticket.y}$ (at $y=602$px below trade panel on live app).<br>3. Dynamic text snapshot: all metrics rendered in Balanced are identical in Pro and Basic under frozen account fixture. | Coordinates table across 3 modes + value diff log + `m6_a5_chrome_1440_{mode}.png` | **NOT EXECUTED** |
| **M6-B1** | `test_m6_b1_layout_mode_localstorage_persistence_and_defaults` | Assert | 1. `localStorage.getItem("gdx-layout-mode") == "pro"` survives hard reload.<br>2. Switching to Basic updates key to `"basic"`.<br>3. Clearing key and reload defaults to **Balanced** (header reflects Balanced, not Basic).<br>4. First render writes `"balanced"` back to localStorage. | Key/render log + header state + `m6_b1_chrome_1440_refresh.png` | **NOT EXECUTED** |
| **M6-B2** | `test_m6_b2_market_venue_selection_consistency_across_cycling` | Record | 1. Selected market and selected venues persist across Balanced $\to$ Pro $\to$ Basic $\to$ Balanced.<br>2. Zero stale values from prior market appear under new market.<br>3. Record (do not fail) whether draft inputs (Price/Size) and tab state persist or reset. | Market/venue log + draft retention record + `m6_b2_chrome_1440_cycling.png` | **NOT EXECUTED** |
| **M6-C1** | `test_m6_c1_incremental_responsive_sweep_pro` | Hybrid | 1. Sweep from 1920px down to narrowest width (20px steps with 1px binary-search refinement around transitions).<br>2. Controls from initial inventory remain reachable via `elementFromPoint`.<br>3. Zero body horizontal overflow (`scrollWidth <= clientWidth`).<br>4. Discovered narrowest width persisted to `.m6_discovered_config.json`. | Transition width table + narrowest width metric + `m6_c1_chrome_{w}_pro.png` | **NOT EXECUTED** |
| **M6-C2** | `test_m6_c2_basic_and_pro_at_full_half_narrow_viewports_and_balances` | Assert | 1. Basic & Pro tested at 1440px, 720px, and dynamically discovered narrowest width from `.m6_discovered_config.json`.<br>2. Balances amount entry: `input.scrollWidth <= input.clientWidth` (no overflow typing `123456.78`).<br>3. Confirm button reachable and visible in viewport at all widths.<br>4. Zero element overlap across header, ticket, tables. | Amount input scrollWidth metrics + Confirm reachability log + `m6_c2_chrome_{w}_{m}.png` | **NOT EXECUTED** |
| **M6-D1** | `test_m6_d1_order_book_venue_deselection_prevention_and_independence` | Assert | 1. Deselection guard: at least 1 venue button remains selected in Order Book (all-off prevented).<br>2. Order Book and Reference Trades maintain independent venue state.<br>3. Basic mode confirms absence of Order Book. | Venue toggle state matrix + independence diff log + `m6_d1_chrome_1440_venues.png` | **NOT EXECUTED** |
| **M6-D2** | `test_m6_d2_size_header_global_unit_flip_and_persistence` | Assert | 1. Clicking Size header in Order Book flips global size unit (dynamically detected base $\leftrightarrow$ quote).<br>2. Trade panel size unit label flips simultaneously.<br>3. Unit flip persists across layout switches and browser reload. | Unit string before/after click + post-reload persistence log + `m6_d2_chrome_1440_unit.png` | **NOT EXECUTED** |
| **M6-E1** | `test_m6_e1_header_navigation_element_spacing` | Hybrid | 1. Adjacent header item spacing is 8–16px across full desktop width.<br>2. Zero elements touching or overlapping (`gap > 0`).<br>3. Binary-search refinement records exact narrowest width where spacing holds, and width where it breaks. | Element gap measurement table + threshold boundary log + `m6_e1_chrome_spacing.png` | **NOT EXECUTED** |
| **M6-E2** | `test_m6_e2_orders_area_tabs_sort_controls_and_live_indicators` | Assert | 1. Table headers and row cells align based on measured text extents via `createRange().getBoundingClientRect()` across first 5 rows.<br>2. Sort carets do not collide with column text labels.<br>3. Live status indicator does not collide with adjacent tabs/buttons.<br>4. Tables populated deterministically via mock fixture (50 rows, long IDs). | Text extent coordinate matrix + collision log + `m6_e2_chrome_alignment.png` | **NOT EXECUTED** |
| **M6-E3** | `test_m6_e3_order_table_horizontal_scroll_and_sticky_identifiers` | Record | 1. Table values remain aligned under headers during horizontal scroll.<br>2. Critical identifiers (`Symbol`, `Side`, `Order ID`) remain visible in viewport or clearly identifiable.<br>3. Record maximum scroll distance (`scrollWidth - clientWidth`). | Scroll distance metric + identifier visibility check + `m6_e3_chrome_scroll.png` | **NOT EXECUTED** |
| **M6-E4** | `test_m6_e4_order_summary_and_history_expandability_basic_and_pro` | Assert | 1. Order Summary panel and History details readable, scrollable, expandable in Basic and Pro.<br>2. No text truncation obscuring price/size values.<br>3. Container dimensions usable (`width > 0`, `height > 0`). | Dimensions table + scrollability check + `m6_e4_chrome_{mode}_history.png` | **NOT EXECUTED** |
| **M6-E6** | `test_m6_e6_modal_dialogs_single_close_lifecycle_and_cta_disabled` | Assert | 1. Reachable modals (Deposit, Withdrawal, Referral, Tier, Leverage, Settings) have exactly 1 close control (`button:has-text("Close dialog")` on live app).<br>2. Close button does not overlap any modal button/title.<br>3. CTA disables immediately upon click (double-click guard) tested with 200 (success) and 500 (error) approved stubs.<br>4. Visible success/error state rendered. | Modal audit table + close coordinate check + CTA disabled state log + screenshots | **NOT EXECUTED** |
| **M6-E7** | `test_m6_e7_trading_pair_switcher_dropdown_bounds_and_count` | Assert | 1. Dropdown has explicit max-height (`scrollHeight > clientHeight`).<br>2. Stays within viewport bounds (`box.y + height <= window.innerHeight`).<br>3. Scroll-to-last-item works; last item reachable.<br>4. Item count matches dynamic baseline from markets API. | Dropdown bounds vs viewport + market count + last symbol + `m6_e7_chrome_pair_drop.png` | **NOT EXECUTED** |
| **M6-E8** | `test_m6_e8_panel_loading_indicators_and_contextual_tooltips` | Assert | 1. Panel loading states asserted during active fetch by holding both REST and WebSocket responses until explicit release.<br>2. State diff compares held DOM against blank DOM and loaded DOM.<br>3. Hover over contextual labels: Fee, Margin health, Liquidation price, Oracle, Funding, Points.<br>4. List which labels have tooltips and which don't. | Loading state DOM diff log + tooltip inventory table + screenshots | **NOT EXECUTED** |

---

### Section 1.2: Defect-Candidate Regression & Extended Scenarios (31 Steps)

| Step ID | Test Function | Type | Measurable Assertion(s) | Evidence Artifact | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M6-X-DEF1** | `test_m6_defect_popover_hash_route_collision` | Assert | 1. Open layout popover on `#/trade/BTC`.<br>2. Dispatch real click on "Open Positions" tab and browser Back navigation.<br>3. Zero unhandled exceptions (`pageerror` == 0).<br>4. Popover unmounts cleanly without test runner timeout. | Defect candidate execution log + console error log + `m6_x_def1_popover_route.png` | **NOT EXECUTED** |
| **M6-X-LS1** | `test_m6_ls1_mode_switch_during_unsubmitted_order_draft` | Assert | Input draft preserved or cleanly reset without NaN or form crash across mode switches. | Draft state comparison log + screenshot | **NOT EXECUTED** |
| **M6-X-LS2** | `test_m6_ls2_mode_switch_mid_chart_load` | Assert | Throttled chart load interrupted by mode switch mounts cleanly without blank canvas. | Canvas mount check + screenshot | **NOT EXECUTED** |
| **M6-X-LS3** | `test_m6_ls3_rapid_repeated_layout_switching_thrash` | Assert | Rapid mode switching (<2s) settles into final selected mode without race conditions. | Settle state metric + screenshot | **NOT EXECUTED** |
| **M6-X-LS4** | `test_m6_ls4_browser_zoom_scaling_125_150_200` | Assert | Zoom at 125%, 150%, 200% emulated via viewport/device scale preserves reachable controls. | Reachability log + screenshots | **NOT EXECUTED** |
| **M6-X-LS5** | `test_m6_ls5_ultra_wide_and_short_viewports` | Assert | $2560\times 1440$px and $1440\times 500$px viewports maintain usable layouts. | Dimension logs + screenshots | **NOT EXECUTED** |
| **M6-X-LS6** | `test_m6_ls6_corrupt_localstorage_fallback_to_balanced` | Assert | *(Exploratory)* Values `"foo"`, `""`, `"{bad:json}"` fallback cleanly to Balanced. | Key readback log + screenshot | **NOT EXECUTED** |
| **M6-X-TR1** | `test_m6_tr1_unit_round_trip_drift` | Assert | Toggling size unit base $\to$ quote $\to$ base under frozen price fixture preserves precision within half a unit of displayed precision. | Precision delta metric $\le 0.5 \times 10^{-\text{dec}}$ | **NOT EXECUTED** |
| **M6-X-TR2** | `test_m6_tr2_venue_aggregation_sum` | Assert | Reference depth aggregated volume equals the mathematical sum of selected venues. | Volume summation diff == 0 | **NOT EXECUTED** |
| **M6-X-TR3** | `test_m6_tr3_order_book_precision_and_spread` | Hybrid | 1. Asks descending, bids descending.<br>2. Per-venue spread non-negative ($\ge 0$).<br>3. Record aggregate spread (may be crossed due to multi-venue arbitrage). | Sort order check + per-venue spread metric | **NOT EXECUTED** |
| **M6-X-TR4** | `test_m6_tr4_leverage_bounds_and_cancel_invariance` | Assert | Slider bounds 1x to max; clicking Cancel leaves leverage strictly unmutated. | Pre/post leverage comparison log | **NOT EXECUTED** |
| **M6-X-TR5** | `test_m6_tr5_buy_sell_cta_disabled_states` | Assert | Submit button has `disabled` or `aria-disabled="true"` under zero balance, and click fires 0 network calls. | Disabled attribute + mutation count == 0 | **NOT EXECUTED** |
| **M6-X-TR6** | `test_m6_tr6_chart_symbol_sync_on_market_switch` | Assert | Chart title immediately synchronizes with newly selected market ticker. | Chart title string diff == 0 | **NOT EXECUTED** |
| **M6-X-NW1** | `test_m6_nw1_slow_3g_loading_skeletons` | Assert | Under Slow 3G network conditions (Chromium only), all panels display loading skeletons. | Skeleton visibility log + screenshot | **NOT EXECUTED** |
| **M6-X-NW2** | `test_m6_nw2_blocked_api_graceful_error_state` | Assert | Blocked `/api/v1/ticker` displays an informative error card rather than white screen. | Error card text + screenshot | **NOT EXECUTED** |
| **M6-X-NW3** | `test_m6_nw3_websocket_drop_and_reconnect_indicators` | Assert | Terminating WebSocket updates indicator to disconnected; reconnect restores green state. | Status dot color / class check | **NOT EXECUTED** |
| **M6-X-NW4** | `test_m6_nw4_new_account_empty_states` | Assert | Empty states for zero orders and zero history display clean placeholder graphics. | Empty state container verification | **NOT EXECUTED** |
| **M6-X-AC1** | `test_m6_ac1_keyboard_navigation_popover_dropdown_modal` | Assert | Popovers, dropdowns, and modals operate completely via `Tab`, `Enter`, and `Escape`. | Focus element sequence log | **NOT EXECUTED** |
| **M6-X-AC2** | `test_m6_ac2_focus_reachable_tooltips` | Assert | Tooltips trigger upon keyboard focus (`:focus-visible`), not exclusively mouse hover. | Tooltip visibility on focus | **NOT EXECUTED** |
| **M6-X-AC3** | `test_m6_ac3_aria_semantics_on_mode_cards` | Assert | Mode cards carry valid `role="button"` and `aria-pressed` / active border attributes. | ARIA attribute audit table | **NOT EXECUTED** |
| **M6-X-AC4** | `test_m6_ac4_global_console_error_capture` | Assert | Monitored across all flows with allowlist filter: zero unhandled JavaScript exceptions. | Filtered unhandled error count == 0 | **NOT EXECUTED** |
| **M6-X-TS1** | `test_m6_ts1_timezone_utc_labeling_consistency` | Assert | Header, tooltips, and chart axis show consistent UTC / local timezone labeling. | Timezone string scan log | **NOT EXECUTED** |
| **M6-X-TS2** | `test_m6_ts2_cross_panel_order_timestamp_equality` | Assert | Identical order displays exact same timestamp in Working Orders, History, and Modal. | Timestamp string diff == 0 | **NOT EXECUTED** |
| **M6-X-TS3** | `test_m6_ts3_sort_stability_for_same_second_executions` | Assert | History rows with identical timestamps maintain deterministic, stable order under mock fixture. | Row ID sequence comparison | **NOT EXECUTED** |
| **M6-X-TS4** | `test_m6_ts4_live_inserts_stability_without_jumping_rows` | Assert | Live WebSocket order fills insert at top without disrupting table scroll offset. | Scroll top offset invariance check | **NOT EXECUTED** |
| **M6-X-TS5** | `test_m6_ts5_funding_countdown_accuracy_and_rollover` | Assert | Funding counter decrements accurately and rolls over without negative/frozen values. | Counter progression delta log | **NOT EXECUTED** |
| **M6-X-TS6** | `test_m6_ts6_dst_and_month_year_boundary_transitions` | Assert | Under controlled clock across DST and month/year boundaries, computes expected display string matching timezone_id (`Asia/Kolkata`, `America/New_York`). | Formatted date string comparison | **NOT EXECUTED** |
| **M6-X-TS7** | `test_m6_ts7_chart_candle_open_times_and_timeframe_sync` | Assert | Candle open times align with UTC/local zone and visible range is preserved on change. | Axis timestamp coordinate check | **NOT EXECUTED** |
| **M6-X-TS8** | `test_m6_ts8_reference_trades_venue_vs_receive_time_drift` | Record | Compares venue timestamp vs client receive time; records observed latency drift. | Latency drift metric log | **NOT EXECUTED** |
| **M6-X-TS9** | `test_m6_ts9_gtd_tif_order_expiry_validation` | Assert | Validates past-date rejection on GTD orders if feature present; reports `N/A` if absent. | Rejection toast / field check | **NOT EXECUTED** |
| **INV-GLOB-01** | `test_m6_i1_financial_safety_invariant` | Assert | Zero unexpected financial mutations. Unexpected mutation requests == 0; blocked WS frames == 0. | Network mutation log == 0 | **NOT EXECUTED** |

---

## 2. Granular Cross-Browser $\times$ Step Execution Grid

Every step has its own row across all 5 browser runners. All cells default to `NOT EXECUTED` (or `N/A` for driver-incompatible capabilities). Artifact filenames follow `{step_id}_{browser}_{width}_{mode}.png`:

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
| **M6-X-LS1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-LS2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-LS3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-LS4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-LS5** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-LS6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR5** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TR6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-NW1** | NOT EXECUTED | NOT EXECUTED | **N/A (CDP only)** | **N/A (CDP only)** | NOT EXECUTED |
| **M6-X-NW2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-NW3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-NW4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-AC1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-AC2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-AC3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-AC4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS1** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS2** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS3** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS4** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS5** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS6** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS7** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS8** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **M6-X-TS9** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |
| **INV-GLOB-01** | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED | NOT EXECUTED |

> *Driver Caveat Note*: Playwright WebKit uses Apple's open-source WebKit rendering engine, but does not replicate Safari's proprietary browser shell or macOS native extension runtime. CDP-specific commands (`Network.emulateNetworkConditions`) operate exclusively on Chromium-based runners and are marked `N/A (CDP only)` on Firefox and WebKit.

---

## 3. Defect-Candidate Regression: Popover & Hash Route Collision

### Hypothesis
*Hypothesis*: Navigating between view tabs (e.g. from Trade to Open Positions) while a Radix popover (e.g. Layout Selector) is open triggers an unmount race condition where popper portal nodes detach before Radix event listeners clean up, causing an unhandled JavaScript exception and subsequent test runner timeout.

### Test ID: `M6-X-DEF1` (`test_m6_defect_popover_hash_route_collision`)
- **Preconditions**: Attached Chrome, fresh isolated context, user on `#/trade/BTC`.
- **Reproduction Sequence**:
  1. Click top navigation button `Layout` to open the popover.
  2. With the popover mounted on screen, dispatch a real user click on the bottom tab `button:has-text("Open Positions")`.
  3. Click browser Back button to return to `#/trade/BTC`.
  4. Measure popper unmount and monitor `page.on("pageerror")`.
- **Measurable Assertions**:
  1. `unhandled_errors.length == 0` (zero uncaught exceptions).
  2. Popover unmounts cleanly without runner hang.
  3. Trade panel and positions tab remain interactive.
- **Reporting Format**:
  ```
  [DEFECT CANDIDATE] Popover Hash Route Mutation Collision
  Repro Steps: (1) Open Layout Popover on #/trade/BTC, (2) Click 'Open Positions' tab, (3) Click Browser Back.
  Browser: Chrome CDP (127.0.0.1:9222) | Viewport: 1440x900 | Mode: Balanced
  Observed: [PASS or DEFECT with stack trace]
  ```

---

## 4. Safety Invariant (`INV-GLOB-01`) Architecture

### 1. Segregation of Approved Stubs vs Unexpected Mutations
- Steps like M6-E6 click Deposit/Withdrawal CTAs to verify button disabling.
- These endpoints (`/api/v1/deposit*`, `/api/v1/withdraw*`) are declared in `approved_stub_routes` with both 200 (success) and 500 (error) variants.
- `INV-GLOB-01` verifies that `len(unexpected_mutations) == 0`.

### 2. Method and Path Aware HTTP Route Rules
- Interception filters strictly by mutation method: `request.method in ["POST", "PUT", "DELETE", "PATCH"]` AND matching financial endpoints (`/orders`, `/trades`, `/deposits`, `/withdrawals`, `/transfers`, `/positions/close`).
- Read requests (`GET /api/v1/trades`, `GET /api/v1/orders`, `GET /api/v1/depth`) are never aborted, eliminating read breakages.

### 3. Parsed WebSocket Frame Routing
- JSON payloads sent over WebSocket are parsed:
  - Allowed: `type` or `action` matching `subscribe`, `sub`, `unsubscribe`, `unsub`, `ping`, `pong`, `auth`, `query` (permitting `channel: orders`, `channel: trades`, `channel: orderbook`).
  - Blocked: `type` or `action` containing `create`, `place`, `new`, `cancel`, `submit`, `execute`, `withdraw`, `deposit`.

---

## 5. Mock Fixture Infrastructure & Calibrated Oracles

1. **Deterministic Mock Fixture (`m6_mock_fixture.py`)**:
   - Frozen prices (`BTC-USDC`: `65000.00`, `ETH-USDC`: `3500.00`) and account balance (`$1,000,000.00`) eliminate ticking balances during A5 and TR1.
   - Deterministic 50-order table with long IDs (`ORD-20261009-SEC88371928374619283746-0001`), large sizes, and known epochs (`1791500000`).
2. **Oracle Calibrations**:
   - **TR3 (Reference Order Book Spread)**: Asserts per-venue spread $\ge 0$ (Binance ask > bid, Coinbase ask > bid); records aggregate spread (which may be crossed due to multi-venue arbitrage).
   - **TR1 (Unit Round-Trip Drift)**: Tolerance set to half a unit of displayed precision at frozen price ($\Delta \le 0.5 \times 10^{-\text{decimals}}$).
   - **TS5 (Funding Countdown)**: Reads interval dynamically from DOM; verifies decrement and rollover without negative or frozen states.
   - **TS8 (Reference Trades Drift)**: Records observed latency delta between venue timestamp and client receive time.
   - **TS9 (GTD/TIF Validation)**: Conditional on GTD/TIF inputs existing; reports `N/A` if absent.
   - **AC3 (ARIA Semantics)**: Verifies active border class (`border-primary`) or `aria-pressed` on native buttons.
   - **AC4 (Console Errors)**: Filters errors against `ALLOWED_CONSOLE_ERRORS` allowlist (ignoring third-party noise and expected 4xx/5xx responses).
   - **TR5 (Buy/Sell CTA Disabled)**: Verifies `disabled` or `aria-disabled="true"` attribute and confirms clicking fires 0 mutation requests.
   - **A1 (Usable Panels Geometry)**: Records dimensions, verifies controls inside panel bounds, verifies `scrollWidth <= clientWidth`, and verifies buttons hit via `elementFromPoint`.
   - **E8 (Loading State Detection)**: Holds both REST and WebSocket feeds until explicit release; compares held DOM state against blank DOM and loaded DOM.
   - **E2 (Table Alignment Text Extents)**: Measures rendered text extents using `document.createRange().getBoundingClientRect()` across headers and first 5 rows to catch virtualized grid or separate-scroll misalignments without inspecting CSS styles.

---

## 6. Harness Isolation & Environment Protection

1. **Context Isolation**:
   - Tests run in `browser.new_context()` with dedicated storage state, clock, and timezone (`Asia/Kolkata`, `UTC`, `America/New_York`), preventing corruption of the user's default Chrome profile.
2. **Narrowest-Width Discovery Cache**:
   - Stored in `Modules/m6_ui_layout/.m6_discovered_config.json`, keyed by browser engine and stamped with app build version. If missing or stale, automatically falls back to re-running the sweep.
3. **Zoom Emulation**:
   - Emulated by dividing viewport width by zoom factor (`viewport_width = nominal / zoom`) and setting device scale factor.
4. **Retry Logging**:
   - Every retry is explicitly logged: `[RETRY OBSERVATION] Step {step_id} attempt {n}`. Zero retries permitted on layout geometry violations.

---

## 7. Standardized One-Line Bug Report Template

Per worksheet rules, each reported finding includes a mandatory one-line summary followed by structured details:

```markdown
### M6 Defect Report: [M6-E3: Symbol column hidden on horizontal scroll]
- **Module**: M6 — UI, Layout & Modes
- **Step**: M6-E3
- **Browser**: Chrome CDP (127.0.0.1:9222)
- **Width**: 1024px
- **Mode**: Balanced
- **Observed Defect**: Symbol column scrolled completely out of view at scrollLeft = 180px instead of remaining visible or clearly identifiable.
- **Evidence Screenshot**: `m6_e3_chrome_1024_balanced.png`
- **Reproduction Steps**:
  1. Set viewport to 1024x768.
  2. Populate Working Orders table with 20+ rows.
  3. Scroll table horizontally by 180px.
  4. Inspect visibility of Symbol column cells.
```
