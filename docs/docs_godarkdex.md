Title: Live Content

Description: Fetched live

Source: https://docs.godarkdex.com/llms-full.txt

---

# GoDark Documentation — Full Text

> GoDark is a dark pool for perpetual futures. Matching is off-chain. Collateral sits in a program-controlled vault on Solana. The book is a private CLOB with price–time priority. Orders are HPKE-encrypted in transit. Solana records checkpoints, not a public fill tape.

Source: https://docs.godarkdex.com
Generated: 2026-10-01
Pages: 49

Some architecture figures are rendered as interactive components on the site
and appear here as captions only.

================================================================================
Source: https://docs.godarkdex.com/docs/overview/

# Introduction

GoDark is a dark pool for perpetual futures. Matching is off-chain. Collateral sits in a program-controlled vault on Solana.

## Venue model

| Property | Detail |
|---|---|
| Book | Dark pool **CLOB** (central limit order book) — private, not a public tape |
| Priority | **Price–time** — better price first; same price, earlier arrival wins |
| Orders in transit | **HPKE-encrypted** to the venue |
| Matching | Off-chain matching engine |
| Custody | Program-controlled **collateral vault** on Solana |
| Settlement | Checkpoints on Solana — not a public per-user fill ledger. Fills do not move SPL |

The public market feed is aggregates (volume, open interest, funding), not the book.

================================================================================
Source: https://docs.godarkdex.com/docs/connect-wallet/

# Connect Wallet

![Getting started tutorial](https://docs.godarkdex.com/embeds/getting-started-tutorial)

GoDark DEX uses wallet-based identity through [Dynamic](https://www.dynamic.xyz/). You can use a provisioned embedded Solana wallet or connect a supported external Solana wallet. The current connector accepts Solana-capable wallets such as Phantom, Solflare, Backpack, and WalletConnect entries; availability depends on the wallet and environment.

## How It Works

| Step | Description |
|------|-------------|
| **Sign up or connect** | Authenticate with Dynamic, then use the embedded wallet or connect a supported external Solana wallet. |
| **Identity** | The authenticated Solana wallet establishes your account identity. Verify the active address before depositing or signing. |
| **Funding** | Send supported collateral to the displayed Solana funding address, then deposit it into trading collateral. |

================================================================================
Source: https://docs.godarkdex.com/docs/deposit-funds/

# Deposit Funds

After you sign up and connect a wallet — [Dynamic](https://www.dynamic.xyz/) embedded or supported external Solana wallet — balances show in your **funding wallet**. Depositing the product's USDC collateral into the **trading wallet** moves it to the program-controlled collateral vault.

Collateral is **USDC** on Solana. Confirm the mint shown in the app before you send funds.

## Deposit Methods

### Crypto Deposits

Send USDC (SPL token on Solana) to your funding wallet, then deposit into the trading wallet:

1. In the app, open the **Deposit** modal and copy your funding wallet address (or scan the QR code)
2. From an external wallet or exchange, send USDC on the **Solana network** to that address
3. Confirm the transaction and wait for the app to recognize the Solana confirmation
4. Deposit USDC from the funding wallet into the trading wallet. That move places the funds in shared custody in the collateral vault, where they are available for trading

Use the Solana network only — sending USDC on other chains (Ethereum, etc.) will not credit your account.

### Fiat Deposits

#### Topper (Card / Mobile Pay)

Use credit card, debit card, Apple Pay, or Google Pay to buy USDC. Available in the app via the Deposit modal. USDC lands in your funding wallet. Deposit into the trading wallet to move it into the collateral vault. Limits and processing times vary by region.

#### Wire / ACH / SEPA (Bridge)

Bank transfer (USD, EUR) for larger deposits.

| Method | Region | Processing Time |
|--------|--------|-----------------|
| ACH | US | 1–3 business days |
| Wire | US | Same-day when submitted before cutoff |
| SEPA | Europe | Typically 1 business day |

Funds are converted to USDC and credited to your funding wallet. Deposit into the trading wallet to move them into the collateral vault.

## Where Your Deposit Lives

- **Funding wallet.** The wallet you connected at signup (Dynamic embedded or external). Incoming USDC shows here first.
- **Trading wallet / collateral vault.** Depositing from the funding wallet moves USDC into shared custody in the program-controlled collateral vault on Solana. The matching engine does not take custody. Fills do not move SPL per trade.
- **Withdraw.** Withdrawals release collateral from the vault to the selected recipient address. See [Settlement](https://docs.godarkdex.com/docs/settlement) for the full flow.

================================================================================
Source: https://docs.godarkdex.com/docs/trading-interface/

# Trading Interface

The GoDark web application at [app.godark-dex.com](https://app.godark-dex.com) is the primary interface for placing and managing trades. This page describes the trading UI — layout modes, order entry panels, and market data views. For programmatic access, see [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access).

## Layout Modes

On desktop, you can choose from three resizable layouts. Your selection is saved in the browser and restored on your next visit. **Balanced** is the default.

| Layout | What you see |
| --- | --- |
| **Basic** | Chart and working orders in the main area; order entry above account metrics on the right. No reference order book or reference trades. |
| **Balanced** | Account metrics above order entry on the left; reference order book and reference trades stacked beside the chart; working orders below. |
| **Pro** | Chart with a tabbed reference order book / reference trades panel beside it; order entry above account metrics on the right; working orders below. |

To change layout, use the **Layout** control in the header. Each option shows a small preview of the panel arrangement. Layout modes are available on desktop only — see [Responsive Layouts](#responsive-layouts) for mobile and tablet.

## Order Entry Panels

The same order-entry panel is used across desktop layouts. Its order-type tabs are:

- **Market** — immediate-or-cancel; IOC is enforced by the venue.
- **Limit** — supports GTC, IOC, FOK, and GTD.
- **Peg** — supports GTC and GTD.
- **Stop Market / Stop Limit** — shown through the Stop menu when the corresponding feature is enabled.

The panel also supports per-instrument leverage (capped by the instrument's published `max_leverage`), optional take-profit / stop-loss controls, and compatible execution attributes such as reduce-only, post-only, and minimum fill. Availability depends on the selected order type; the UI does not offer invalid combinations.

All desktop layouts include a **Working orders** table with real-time fill updates below the chart.

## Chart and Reference Data

| Component | Source |
| --- | --- |
| **Price chart** | GoDark's self-hosted chart, built with KLineCharts and fed by Pyth data. It includes interval, chart-style, data-source, timezone, indicator, overlay, and settings controls. |
| **Reference order book** | Aggregated depth from Hyperliquid and Binance. You can choose which venues to display. |
| **Reference trades** | Recent trades from Hyperliquid and Binance. You can choose which venues to display. |
| **Mark / oracle price** | Pyth market data used by the trading and risk paths |

Reference order book and trades show activity from other venues for comparison. They do not represent GoDark's internal order book.

## Margin Health

The web UI displays a **margin health bar** and tier banners that mirror the sequencer's six-band margin ladder (Healthy through T3). Colors and thresholds match the backend liquidation monitor. See [Margin & Liquidation](https://docs.godarkdex.com/docs/margin-and-liquidation#margin-health-tiers) for tier definitions and what happens at each level.

## Responsive Layouts

On mobile and tablet, desktop layout modes are not used. The interface switches to compact, tabbed views of the same trading features.

| Viewport | Navigation | Order panel |
| --- | --- | --- |
| **Mobile** | Trade, Chart, Order book, Account, Positions | Compact order entry |
| **Tablet** | Chart and working orders on the left; order entry on the right | Compact order entry |

On mobile, the Order book tab switches between reference order book and reference trades.

================================================================================
Source: https://docs.godarkdex.com/docs/programmatic-access/

# Programmatic Access

Bots and integrations should use an official **SDK**. The six official SDKs (JS, Python, Rust, C++, Java, Go) handle login (API key id + secret + passphrase), HPKE session or one-shot setup, and order encryption. **REST** and **SSE** remain available for auth, account, and stats when you are not building a full trading client.

You still sign up in the app and create API credentials there before any of this works.

## SDKs

Clone a language examples repo, add your API key, secret, and passphrase, and run the samples. Each repo vendors the SDK so you do not need a private package registry.

SDK environment presets provide **the configured host** (the default) and **the configured host**. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

- [Python](https://docs.godarkdex.com/docs/sdks/python)
- [Rust](https://docs.godarkdex.com/docs/sdks/rust)
- [JavaScript / TypeScript](https://docs.godarkdex.com/docs/sdks/javascript)
- [C++](https://docs.godarkdex.com/docs/sdks/cpp)
- [Go](https://docs.godarkdex.com/docs/sdks/go)
- [Java](https://docs.godarkdex.com/docs/sdks/java)

## REST and SSE

| Interface | Protocol | Use |
| --- | --- | --- |
| REST | HTTPS | Auth, account, instruments, `/tiers/status`, `/tiers/config`, and `/stats/platform`; trading via bearer + one-shot HPKE (`GodarkRestClient`) |
| SSE | HTTPS | Live stats and notifications |
| WebSocket | WSS `/ws/v1` | Preferred long-lived trading path (`GodarkClient`) |

Do not build a raw trading client unless you have a reason to. See [Authentication](https://docs.godarkdex.com/docs/authentication) and [Encryption & Transport](https://docs.godarkdex.com/docs/encryption).

Machine tokens have exactly one effective scope: `trade` or `read`. Use `trade` for mutations and either scope for authenticated reads. The authenticated Solana account is carried in JWT `sub`.

There is no public settlement-status REST endpoint. Track order and position state through the authenticated WebSocket channels and documented snapshots.

================================================================================
Source: https://docs.godarkdex.com/docs/authentication/

# Authentication

GoDark uses long-lived API credentials (`api_key` id + `api_secret` + `passphrase`). How those credentials reach the edge differs slightly by transport.

## Credential Model

| Layer | Credential | Lifetime | Purpose |
| --- | --- | --- | --- |
| Long-lived | API key id + secret + passphrase | Until rotated | Identify your trading principal. The passphrase is set at key-creation time and must be supplied with every token exchange or SDK login — it is not recoverable if lost. |
| Short-lived (REST) | `access_token` (JWT Bearer) | ~15 minutes | `Authorization: Bearer` on REST, including encrypted trading routes. |
| WebSocket login | REST `access_token` (JWT), or legacy opaque `api_key` | Session | Required before private channels or encrypted trading on `/ws/v1`; public channels may be subscribed without login. Official SDKs mint the JWT via `POST /auth/token` and never put `id:secret:passphrase` on the socket. |

Generate and manage key triples from the app under **Settings → API Keys**. The passphrase is shown once at creation; if you lose it, rotate the key.

Official SDKs take `apiKeyId` / `apiSecret` / `passphrase` (env: `GODARK_API_KEY_ID`, `GODARK_API_SECRET`, `GODARK_PASSPHRASE`).

## Account identity (protocol)

Login and HPKE bind a **32-byte Solana account** (L2 wallet pubkey, base58 on the wire and in JWT `sub`). Order headers and HPKE `info` use those 32 bytes — not a 16-byte UUID. The WebSocket login response also carries string-shaped `account_id` (`acct_...`) and `session_id` (`sess_...`) identifiers; neither replaces the 32-byte `account` used by HPKE.

## REST — POST /auth/token

Exchange credentials for a bearer token. Public docs use an OAuth 2.0-style `client_credentials` JSON body.

```
POST /api/v1/auth/token
```

### Request

```http
Content-Type: application/json
```

```json
{
  "grant_type": "client_credentials",
  "client_id": "<api_key_id>",
  "client_secret": "<api_secret>",
  "passphrase": "<passphrase>"
}
```

### Response

```json
{
  "code": 0,
  "data": {
    "access_token": "eyJhbGciOi...",
    "token_type": "Bearer",
    "expires_in": 900,
    "scope": "trade"
  },
  "timestamp": "2026-09-27T12:00:00Z",
  "request_id": "req_01HXYZ..."
}
```

| Field | Description |
| --- | --- |
| `access_token` | Short-lived JWT bearer. `sub` is the Solana account (base58) on current protocol. |
| `token_type` | Always `Bearer`. |
| `expires_in` | Token lifetime in seconds (default `900` = 15 min). |
| `scope` | Exactly one scope: `trade` for keys with trading permission, otherwise `read`. |

The authenticated account is the JWT `sub`; the token response does not add a separate `account` field.

### cURL

```bash
curl -X POST the REST origin/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "client_credentials",
    "client_id": "YOUR_API_KEY_ID",
    "client_secret": "YOUR_API_SECRET",
    "passphrase": "YOUR_PASSPHRASE"
  }'
```

## POST /auth/token/revoke

Revoke the authenticated user's refresh sessions and outstanding access tokens.

```
POST /api/v1/auth/token/revoke
```

```http
Authorization: Bearer <access_token>
```

Send no token body. Success is HTTP `200` with the normal envelope:

```json
{
  "code": 0,
  "data": {
    "success": true,
    "user_id": "<account-identity>",
    "revoked": "refresh_sessions_and_access_tokens",
    "access_tokens_revoked": 1
  },
  "timestamp": "2026-09-27T12:00:00Z",
  "request_id": "req_01HXYZ..."
}
```

## Using credentials

### REST

Every authenticated REST request includes:

```http
Authorization: Bearer <access_token>
```

Trading routes that place, cancel, or modify orders additionally send **one-shot HPKE** bodies — see [Encryption & Transport](https://docs.godarkdex.com/docs/encryption). `GodarkRestClient` obtains the bearer via `/auth/token`, then seals each order body.

### WebSocket

Login is required before private-channel subscriptions or encrypted trading; public WebSocket channels can be subscribed without it. Official SDKs mint a REST bearer via `POST /api/v1/auth/token` (`client_credentials`), then send that JWT as the WebSocket login token — they do **not** send `id:secret:passphrase` on the socket. A legacy opaque `api_key` (for example a custom host `test-key-*`) may still be sent as-is.

```json
{
  "id": "c-1",
  "op": "login",
  "args": {
    "token": "<access_token>"
  }
}
```

A successful login returns `account` (32-byte identity), `conn_id` (required for HPKE), and session metadata. SDKs then run HPKE setup before encrypted trading. See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading).

## Token Expiry (REST bearer)

Access tokens expire after about 15 minutes. On expiry:

- REST: the next request returns `401 token_expired`. Call `POST /auth/token` again.
- WebSocket: re-mint via `POST /auth/token` and re-login (or reconnect); SDKs manage this path when configured with the long-lived key triple.

## Public (Unauthenticated) Endpoints

The live unauthenticated REST endpoints are:

- `POST /auth/token`
- `GET /time`, `GET /rate-limits`
- `GET /instruments`, `GET /instruments/{symbol}`
- `GET /tiers/config`, `GET /tiers/config/{tier_level}`
- `GET /stats/platform`

`GET /tiers/status` is authenticated. `POST /auth/token/revoke` also requires a bearer token.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| `400` | `1400` | Malformed request, missing fields, or unsupported `grant_type`. |
| `401` | `1401` | Missing/invalid credentials, expired token, or revoked token. |
| `403` | `1403` | Authenticated but forbidden, including insufficient scope or disallowed source IP. |

See [Error Codes](https://docs.godarkdex.com/docs/error-codes) for the full reference.

---

================================================================================
Source: https://docs.godarkdex.com/docs/base-urls/

# Endpoints

REST routes are under `/api/v1`. Trading and account streams share one WebSocket at `/ws/v1`.

Set the host with your SDK (`baseUrl`, `restBaseUrl`) or the origin issued with your API credentials. Examples in these docs use relative paths. A request shown as `POST /orders` means `POST /api/v1/orders` on that origin.

## REST

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/auth/token` | API credentials | Exchange key id, secret, and passphrase for a bearer token |
| `POST` | `/auth/token/revoke` | Bearer | Revoke the current access token |
| `GET` | `/time` | — | Server clock |
| `GET` | `/rate-limits` | — | Public rate-limit manifest |
| `GET` | `/instruments` | — | Tradable instruments |
| `GET` | `/instruments/{symbol}` | — | One instrument |
| `POST` | `/orders` | Bearer + HPKE | Place an order |
| `DELETE` | `/orders/{orderId}` | Bearer + HPKE | Cancel an order |
| `PATCH` | `/orders/{orderId}` | Bearer + HPKE | Modify an order |
| `GET` | `/orders/{orderId}` | Bearer | Order pointer. Use the orders stream for status |
| `POST` | `/orders/massQuote` | Bearer + HPKE | Mass quote |
| `POST` | `/account` | Bearer + HPKE | Account margin snapshot |
| `POST` | `/positions` | Bearer + HPKE | Positions snapshot |
| `POST` | `/openOrders` | Bearer + HPKE | Open-orders snapshot |
| `GET` | `/tiers/config` | — | VIP tier definitions |
| `GET` | `/tiers/config/{tier_level}` | — | One VIP tier |
| `GET` | `/tiers/status` | Bearer | Your tier and rolling volume |
| `GET` | `/stats/platform` | — | Public platform statistics |

Account, positions, and open orders are encrypted `POST` snapshots. There is no public `GET` for those resources.

## WebSocket

```
/ws/v1
```

| Frame | Direction | Purpose |
| --- | --- | --- |
| `op: login` | Client → server | Authenticate with the access token |
| `op: logout` | Client → server | End the session |
| `op: ping` / `pong` | Both | Heartbeat |
| `op: subscribe` / `unsubscribe` | Client → server | Register channels |
| HPKE setup and sealed commands | Binary | Place, cancel, modify, and related commands |
| Public channels | Server → client | `volume`, `open_interest`, `funding_rate` |
| Private channels | Server → client | `orders`, `positions` (login required) |

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading), [Orders Channel](https://docs.godarkdex.com/docs/order-updates), and [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events).

## Headers

Authenticated JSON requests:

```http
Content-Type: application/json
Authorization: Bearer <access_token>
```

Encrypted trading bodies use the media type produced by the SDK. Do not send ciphertext as `application/json`.

| Header | Purpose |
| --- | --- |
| `X-Request-Id` | Request id to include in support reports |
| `X-RateLimit-Limit` | Budget for the current window |
| `X-RateLimit-Remaining` | Remaining budget |
| `X-RateLimit-Reset` | Unix seconds when the window resets |

## Response envelope

```json
{
  "code": 0,
  "data": {},
  "timestamp": "2026-04-20T10:30:00.123Z",
  "request_id": "req_01HXYZ..."
}
```

Errors use the same envelope with a non-zero `code` and a `message`. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Server time

`GET /time` returns `server_time` and `server_time_ns`.

================================================================================
Source: https://docs.godarkdex.com/docs/encryption/

# Encryption & Transport

Trading payloads are end-to-end encrypted with **HPKE** (RFC 9180), then sealed with **AES-256-GCM**.

The bodies described elsewhere (`PlaceOrderInput`, cancel, modify, …) are the **logical** plaintext. On the wire they are AEAD ciphertext. Cleartext headers carry routing metadata and the `request_type` discriminant.

> **Use an SDK.** Do not implement this by hand for production. The six official SDKs (JS, Python, Rust, C++, Java, Go) perform login, HPKE setup, protobuf encoding, nonce management, and encrypt/decrypt. This page is reference material for auditors and ports.

## Scope

| Applies to | Does not apply to |
| --- | --- |
| WebSocket trading after login (binary `TradingWsBinaryFrame`) | Public market-data sockets (e.g. `/ws/gomarket`) |
| REST order / leverage routes that accept `RestEncryptedEdgeRequest` (bearer + one-shot HPKE) | Plain HTTPS account/auth/stats JSON that is not an encrypted trading body |
| Authenticated private pushes (orders, positions, margin, …) once a session is sealed | Unauthenticated public REST |

REST trading clients (for example `GodarkRestClient`) still use `Authorization: Bearer <access_token>` and send **one-shot HPKE** bodies (`encapped_key` + `encrypted_body` per request). They do **not** leave order fields as clear JSON on those routes.

## Cryptographic suite

| Piece | Value |
| --- | --- |
| KEM | DHKEM(X25519, HKDF-SHA256) |
| KDF | HKDF-SHA256 |
| AEAD | AES-256-GCM (96-bit nonce, 128-bit tag) |
| Mode | HPKE Base setup against a **pinned sequencer static public key** |

After setup, peers export directional keys (`gdx-hpke/v1 c2s` / `gdx-hpke/v1 s2c`) and seal each message with an explicit 96-bit nonce: `0u32_be ‖ counter_be`.

### HPKE `info` binding

| Path | `info` |
| --- | --- |
| WebSocket session | `gdx-hpke/v1\0` ‖ `account` (32 bytes) ‖ `conn_id` (u64 BE) |
| REST one-shot | `gdx-hpke/v1/rest\0` ‖ `account` (32 bytes) ‖ `request_id` (u64 BE) |

`account` is the 32-byte Solana L2 identity from login / JWT `sub`. REST encrypted requests must set `OrderHeader.conn_id = 0`.

## Session lifecycle (WebSocket)

1. **Authenticate** with `op: "login"` — see [Authentication](https://docs.godarkdex.com/docs/authentication) and [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading). Login returns a non-zero `conn_id` and a 32-byte `account` (current protocol). HPKE setup requires both.
2. **HPKE Base setup.** The client encapsulates to the **pinned** sequencer static public key and sends `TradingWsBinaryFrame.hpke_setup` (`HpkeSetup`: `account`, `conn_id`, `encapped_key`). The peer replies with `hpke_setup_reply` (`established: true` when ready).
3. **Encrypt trading ops** under the sealed session with AES-256-GCM. Clear `OrderHeader` / `ResponseHeader` are AAD; ciphertext is the AEAD output (plaintext ‖ tag length includes the 16-byte tag in `body_length`).
4. **Private pushes** arrive as encrypted frames and are opened with the s2c key.

Official SDKs bake the configured host and the configured host pins or accept `GDX_HPKE_STATIC_PUBLIC_KEY` / `hpkeStaticPublicKeyHex` for a custom host. They do not expose a public Mainnet preset.

## Plaintext is the inner message

Encrypted client bodies encode the **inner** sequencer message only — for example `PlaceOrderInput`, cancel input, `ModifyOrderInput`. The clear header `request_type` (`gdx.common.v1.RequestType`) is the discriminant.

**Not** AEAD plaintext: `EdgeSequencerRequest` / `SequencerToEdgeMessage` oneofs. Those wrap cleartext TradeQuery / Admin / hop frames, not sealed order bodies.

## Associated data (AAD)

Every sealed frame authenticates a protobuf header as AAD.

**Requests — `OrderHeader`:**

| Field | Type | Notes |
| --- | --- | --- |
| `account` | `bytes` (32) | Solana wallet pubkey (L2 account). Must match login. |
| `symbol_id` | `uint64` | Resolved instrument id. |
| `request_type` | enum | Selects the inner plaintext type (`place`, `cancel`, `modify`, …). |
| `nonce` | `uint64` | Monotonic send counter (AAD + GCM nonce input). |
| `body_length` | `uint32` | Ciphertext length including the 16-byte GCM tag. |
| `correlation_id` | `bytes` | Optional 16-byte BE u128; empty means zero. |
| `conn_id` | `uint64` | WS session connection id; **0** on REST one-shot. |

**Responses — `ResponseHeader`:**

| Field | Type | Notes |
| --- | --- | --- |
| `account` | `bytes` (32) | Authenticated account — re-derive from session state; do not trust a forged envelope alone. |
| `message_type` | enum | `ack`, `order_update`, snapshots, margin update, … |
| `body_length` | `uint32` | Ciphertext length including tag. |
| `nonce` | `uint64` | Server-side counter for this direction. |
| `fencing_epoch` | `uint64` | Replay/fencing across reconnect. |
| `correlation_id` | `bytes` | Echoed from the request when present. |
| `session_seq` | `uint64` | Per-connection ack sequence. |
| `conn_id` | `uint64` | Same connection id as setup. |

AAD bytes must match the canonical protobuf encoding; a one-byte mismatch fails GCM verification.

## Wire shape (conceptual)

WebSocket trading ops and HPKE setup use **binary** `TradingWsBinaryFrame` messages (not clear JSON order args). JSON remains for control ops (`login`, `subscribe`, `ping`, …).

REST encrypted place/cancel/modify carry `RestEncryptedEdgeRequest` fields such as `header`, `encrypted_body`, `encapped_key`, and `request_id`. Use the SDK-selected content type and encoding for that envelope; do not send the logical order as `application/json` and do not label raw protobuf/binary ciphertext as JSON. Logical field lists on [Place Order](https://docs.godarkdex.com/docs/place-order) describe the **decrypted** protobuf, not a clear REST JSON body.

## Security properties

| Property | How |
| --- | --- |
| **Confidentiality** | AES-256-GCM under HPKE-exported directional keys. |
| **Recipient authenticity (setup)** | Client encapsulates to a **pinned** sequencer static public key (per environment). |
| **Integrity** | 128-bit GCM tag over ciphertext + header AAD. |
| **Identity binding** | HPKE `info` and AAD include the 32-byte `account` (and `conn_id` / `request_id`). |
| **Replay resistance** | Per-direction nonce tracking; REST binds `request_id` into `info`. |

### What this channel does **not** give you

- **Protection against a malicious operator** who holds the sequencer private key and can open sealed sessions. HPKE protects orders from passive observers and from edge logs outside the decryption boundary; it does not make the venue non-custodial with respect to the operator.
- **Compatibility with UUID identities.** A 16-byte internal user/session UUID is not the 32-byte Solana `account` required by HPKE. Human-readable `account_id` and `session_id` strings are metadata and are not HPKE identity bytes.

## Error codes

Failures surface as non-zero `code` / `error_code` on responses or admit errors. Relevant trade-ACK codes include `SESSION_EXPIRED` (3008), `E2E_DECRYPTION_FAILED` (3009), and `REQUEST_TYPE_MISMATCH` (3015). See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Reference implementation

| Language | Where to look |
| --- | --- |
| JavaScript / TypeScript | `gdx-js-sdk` — `src/hpke.ts`, `src/session.ts`, `src/wire.ts`, `src/restClient.ts` |
| Rust / Python / C++ / Go / Java | Matching `hpke` / session modules in each official SDK |

Pins and environment presets live in each SDK’s client config (the configured host / the configured host baked-in keys; a custom host via env; no public Mainnet SDK preset).

---

================================================================================
Source: https://docs.godarkdex.com/docs/get-instruments/

# Get Instruments

List all instruments available for trading. Clients should call this on startup and refresh on a timer.

```
GET /instruments
GET /instruments/{symbol}
```

Auth: Public. No token required.

## Available Symbols

All instruments are USDC-quoted linear perpetuals. Symbols follow the `BASE-USDC-PERP` format.

| Symbol | Base asset |
| --- | --- |
| `AAVE-USDC-PERP` | AAVE |
| `ADA-USDC-PERP` | ADA |
| `APT-USDC-PERP` | APT |
| `ARB-USDC-PERP` | ARB |
| `AVAX-USDC-PERP` | AVAX |
| `BNB-USDC-PERP` | BNB |
| `BTC-USDC-PERP` | BTC |
| `DOGE-USDC-PERP` | DOGE |
| `DOT-USDC-PERP` | DOT |
| `ETH-USDC-PERP` | ETH |
| `HYPE-USDC-PERP` | HYPE |
| `LINK-USDC-PERP` | LINK |
| `NEAR-USDC-PERP` | NEAR |
| `PEPE-USDC-PERP` | PEPE |
| `POL-USDC-PERP` | POL |
| `SOL-USDC-PERP` | SOL |
| `SUI-USDC-PERP` | SUI |
| `TRX-USDC-PERP` | TRX |
| `UNI-USDC-PERP` | UNI |
| `XRP-USDC-PERP` | XRP |

This table is a snapshot; `GET /instruments` below is always the source for the live set (status, tick sizes, fees, etc.).

## List All Instruments

```bash
curl the REST origin/api/v1/instruments
```

### Response

```json
{
  "code": 0,
  "data": {
    "instruments": [
      {
        "symbol": "BTC-USDC-PERP",
        "symbol_id": 1,
        "base": "BTC",
        "quote": "USDC",
        "contract_type": "perpetual",
        "underlying": "BTC/USD",
        "index_description": "Pyth BTC/USD",
        "settlement_currency": "USDC",
        "settlement_type": "cash",
        "position_size_unit": "base",
        "status": "active",
        "tick_size": 0.1,
        "lot_size": 0.001,
        "max_order_size": 1000,
        "price_decimals": 1,
        "quantity_decimals": 3,
        "max_leverage": 10,
        "pyth_feed_id": "<64-character feed id>",
        "pyth_lazer_id": 1
      }
    ]
  },
  "timestamp": "2026-04-20T10:30:00.123Z",
  "request_id": "req_01HXYZ..."
}
```

## Single Instrument

```bash
curl the REST origin/api/v1/instruments/BTC-USDC-PERP
```

Returns the same instrument object under `data` (not wrapped in an `instruments` array).

## Field Reference

| Field | Type | Description |
| --- | --- | --- |
| `symbol` | string | Canonical id used on all other endpoints |
| `symbol_id` | integer | Numeric instrument id used on the encrypted wire |
| `base` | string | Base asset (e.g. `BTC`) |
| `quote` | string | Quote asset (always `USDC`) |
| `contract_type` | string | `perpetual` in v1 |
| `underlying` | string | Display underlying, e.g. `BTC/USD` |
| `index_description` | string | Human-readable index source |
| `settlement_currency` | string | `USDC` in v1 |
| `settlement_type` | string | `cash` in v1 |
| `position_size_unit` | string | `base` in v1 |
| `status` | string | `active`, `halt`, or `prelaunch` |
| `tick_size` | number | Minimum price increment (quote asset) |
| `lot_size` | number | Minimum quantity increment (base asset) |
| `max_order_size` | number | Maximum order quantity |
| `price_decimals` | integer | Fractional digits in the price domain |
| `quantity_decimals` | integer | Fractional digits in the quantity domain |
| `max_leverage` | number | Maximum leverage permitted on this instrument |
| `pyth_feed_id` | string, optional | Pyth Hermes feed id (lowercase hex, no `0x`) |
| `pyth_lazer_id` | integer, optional | Pyth Pro/Lazer feed id |

The launch catalog publishes `max_leverage: 10`; always use the returned value rather than hard-coding it because runtime listings may differ.

Use `tick_size` and `price_decimals` to validate/normalize prices, and
`lot_size` and `quantity_decimals` to validate/normalize quantities. SDK inputs
use native numeric types while order/fill outputs use decimal strings, so
applications should preserve the original decimal intent and avoid implicit
binary-float rounding.

## Refresh Semantics

The current route returns a normal JSON response on every successful request. It does not publish a `version`, `updated_at`, or `ETag`, and it does not implement `If-None-Match` / `304 Not Modified`.

There is no public instrument WebSocket channel. Poll `GET /instruments` at an interval appropriate for your client, and treat the REST response as authoritative for listings, halts, and leverage limits.

---

================================================================================
Source: https://docs.godarkdex.com/docs/market-data/

# Market Data

Public market data is available through REST snapshots and public WebSocket
channels. Authentication is not required.

## REST snapshots

The current gateway exposes:

| Method | Path | Response |
| --- | --- | --- |
| `GET` | `/api/v1/market-data/funding-rates` | Array of `symbol_id`, current hourly `funding_rate`, `last_funding_rate`, and nanosecond `timestamp` |
| `GET` | `/api/v1/market-data/open-interest` | Array of `symbol_id`, decimal-string `open_interest`, optional `oi_ccy`, and nanosecond `timestamp` |
| `GET` | `/api/v1/market-data/volume` | Latest per-symbol 24-hour volume snapshot |

Use [Get Instruments](https://docs.godarkdex.com/docs/get-instruments) to map `symbol_id` to the
canonical market symbol.

## WebSocket snapshots

The multiplexed `/ws/v1` socket exposes the public channels:

- `volume`
- `open_interest`
- `funding_rate`

These channels can be subscribed without private-account login. The official
SDK `MarketDataClient` uses `/ws/v1` by default and parses the public frames.

## GoMarket feed

SDKs may opt into `/ws/gomarket` for the legacy external-venue order-book and
trade feed. This is separate from GoDark account/order channels and is not the
authoritative source for positions, private orders, funding settlement, or
platform transparency.

## Platform aggregates

Delayed venue-wide aggregates are exposed separately by
`GET /api/v1/stats/platform`. See [Transparency](https://docs.godarkdex.com/docs/transparency).

================================================================================
Source: https://docs.godarkdex.com/docs/account-info/

# Account Info

Account margin is an **encrypted** `get_account` call. The reply is an `account_margin_update`.

Use the SDK (`get_account()` → `AccountMarginUpdate`). Do not call `GET /account`. Do not send WebSocket `op: account.info` — that op is **unsupported**.

## POST /api/v1/account

```
POST /api/v1/account
```

Auth: REST bearer + **HPKE envelope** (same as REST trading). Plaintext JSON is rejected.

The logical request is `get_account`. The decrypted `AccountMarginUpdate` separates identity from margin data:

```text
account: bytes
summary: AccountMarginSummary
server_timestamp: uint64
correlation_id?: bytes
```

`account` is the **32-byte Solana account identity** established by login and HPKE and exposed as base58 by SDK public APIs. `summary` contains the margin and equity fields below.

| Field | Description |
| --- | --- |
| `total_collateral` | Risk-engine collateral backing the account |
| `position_margin` | Margin locked in open positions |
| `reserved_order_margin` | Margin reserved by resting orders |
| `free_collateral` | Free collateral (no uPnL) |
| `realized_pnl` | Signed realized PnL |
| `account_equity` | `total_collateral` + unrealized PnL |
| `unrealized_pnl` | Signed mark uPnL across open positions |
| `cross_available` | Buying power available to cross-margin trading |
| `isolated_margin` | Total collateral locked in isolated silos |
| `isolated_equity` | Aggregate isolated equity |
| `cross_im` | Initial margin and holds in the cross domain |

`correlation_id` is echoed on RPC replies and omitted on unsolicited margin pushes.

Your fee tier and progress come from [`GET /api/v1/tiers/status`](https://docs.godarkdex.com/docs/vip-tiers), not this POST.

## Unsupported

| Call | Status |
| --- | --- |
| `GET /account` | Not the live route |
| `op: account.info` | Unsupported — Edge does not implement it |

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| `401` | `1401` | Missing, invalid, or expired REST bearer |
| `403` | `1403` | Authenticated account is not permitted to perform the operation |

Full list: [Error Codes](https://docs.godarkdex.com/docs/error-codes).

---

================================================================================
Source: https://docs.godarkdex.com/docs/positions/

# Positions

Request the authenticated account's full open-position snapshot through the encrypted trading protocol:

```http
POST /api/v1/positions
Authorization: Bearer <access_token>
Content-Type: application/json
```

The body is an HPKE envelope whose logical request is `get_positions`. Plaintext position filters and `GET /positions` are not supported. The account identity comes from the authenticated encrypted session.

The decrypted response is `PositionsSnapshot`:

```text
account: bytes
rows: PositionRow[]
server_timestamp: uint64
source: INITIAL | PERIODIC | EVENT
correlation_id?: bytes
```

`account` is the 32-byte Solana account identity; SDK public APIs expose it as base58. `correlation_id` is present on the initial RPC response and absent on unsolicited periodic or event snapshots.

## PositionRow

Numeric values that can exceed JSON precision are decimal strings.

| Field | Type | Description |
| --- | --- | --- |
| `symbol_id` | uint64 | Protocol instrument identifier |
| `side` | enum | Buy (long) or Sell (short) |
| `size` | string | Absolute base size |
| `entry_price` | string | Average entry price |
| `leverage` | uint32 | Position leverage |
| `mark_price` | string? | Current oracle mark; absent before a usable mark |
| `unrealized_pnl` | string? | Signed uPnL; absent with `mark_price` |
| `notional` | string? | Absolute size × mark; absent with `mark_price` |
| `mark_publish_time_sec` | uint64? | Oracle publish time |
| `liquidation_price` | string? | Server-computed threshold; may be absent |
| `adl_indicator` | uint32? | ADL rank, 0 safest through 5 highest |
| `position_status` | enum? | `NORMAL`, `LIQ`, or `ADL` lifecycle |
| `margin` | string? | Allocated position margin |
| `mgn_mode` | enum | `ISOLATED` or `CROSS` |
| `mmr` | string? | Maintenance requirement |
| `mgn_ratio` | string? | Margin ratio |
| `margin_ratio_bps` | uint64? | Margin ratio in basis points |
| `take_profit` / `stop_loss` | string? | Position TP/SL prices |
| `tpsl_status` | enum? | TP/SL lifecycle |
| `tpsl_parent_order_id` | uint64? | Parent order identifier |

Use the official SDK to encode/decode envelopes. A positions subscription uses the same snapshot schema for initial, periodic, and event-driven updates.

See [Margin & Liquidation](https://docs.godarkdex.com/docs/margin-and-liquidation).

================================================================================
Source: https://docs.godarkdex.com/docs/vip-tiers/

# VIP Tiers

VIP tiers govern your fee schedule and rate limits.

The live routes are `GET /api/v1/tiers/status` and `GET /api/v1/tiers/config`.

## Where to read tier data

| Data | Source |
| --- | --- |
| **Your** current tier, fees, rolling 30d volume, next-tier progress | [`GET /api/v1/tiers/status`](#get-tier-status) |
| All live tier configurations | `GET /api/v1/tiers/config` |
| Account margin / equity | Encrypted [`POST /api/v1/account`](https://docs.godarkdex.com/docs/account-info) |
| Published schedule (Core → Apex) | The table on [Fee Structure](https://docs.godarkdex.com/docs/fee-structure) |
| Instrument-default fees | [`GET /instruments`](https://docs.godarkdex.com/docs/get-instruments) (tier-0 defaults only) |

## GET tier status

Authoritative source for **your** fee schedule. Use this at login and refresh daily.

```
GET /api/v1/tiers/status
```

Auth: `Authorization: Bearer <access_token>` (REST JWT).

```bash
curl the REST origin/api/v1/tiers/status \
  -H "Authorization: Bearer $TOKEN"
```

### Response

```json
{
  "user_id": "5b7d...",
  "current_tier": 3,
  "tier_name": "Advanced",
  "current_volume": "12450000",
  "progress_to_next": "5.44",
  "volume_to_next_tier": "37550000",
  "current_config": {
    "tier_level": 3,
    "tier_name": "Advanced",
    "min_volume": "10000000",
    "maker_fee_bps": "0.5",
    "taker_fee_bps": "4.0",
    "maker_fee_pct": "0.005",
    "taker_fee_pct": "0.040",
    "benefits": {
      "minimum size": 75,
      "tier_protection_days": 7,
      "vip_support": null,
      "features": ["community_access", "standard_support"]
    }
  },
  "next_config": {
    "tier_level": 4,
    "tier_name": "Prime",
    "min_volume": "50000000",
    "maker_fee_bps": "0.0",
    "taker_fee_bps": "3.0",
    "maker_fee_pct": "0.000",
    "taker_fee_pct": "0.030",
    "benefits": {}
  }
}
```

### Field Reference

| Field | Description |
| --- | --- |
| `current_tier` / `tier_name` | Current tier level and label |
| `current_volume` | Qualifying trailing-volume decimal string |
| `progress_to_next` | Progress percentage as a decimal string |
| `volume_to_next_tier` | Additional volume required |
| `current_config` / `next_config` | Fee and benefit configuration objects |

## GET tier config

`GET /api/v1/tiers/config` is public and returns a JSON array of the same configuration objects, ordered by `tier_level`. Use it for schedule display; use `/tiers/status` for the authenticated user's assignment.

## Fee Authority

The tier routes expose decimal strings. Do not derive fees from retired bonus fields. See [Fee Structure](https://docs.godarkdex.com/docs/fee-structure) for the current migration-backed schedule.

See [Fee Structure](https://docs.godarkdex.com/docs/fee-structure) for how fees are collected and settled.

---

================================================================================
Source: https://docs.godarkdex.com/docs/transparency/

# Transparency

Public venue aggregates are published as one delayed platform-stats snapshot. No token is required.

`GET /transparency` is **not** a live route. Do not call it.

| Surface | Endpoint | Auth |
| --- | --- | --- |
| Snapshot | `GET /api/v1/stats/platform` | Public |

These are the endpoints the product Transparency page uses.

## GET /stats/platform

```bash
curl 'the REST origin/api/v1/stats/platform'
```

### Response

```json
{
  "as_of_unix": 1789393800,
  "as_of": "2026-09-14T13:50:00Z",
  "head": {
    "as_of": "2026-09-14T13:50:00Z",
    "volume_24h": "84250000.00",
    "volume": { "value": "2100000000.00", "change_24h": "0.04", "change_30d": "0.12" },
    "open_interest": { "value": "128450000.00", "change_24h": "-0.01" },
    "funding": { "value": "0.0001", "annualized": "87.6" },
    "all_time_users": "22100",
    "monthly_active_users": "4100",
    "quarterly_active_users": "8900",
    "matched_trade_count": "750000",
    "fees_collected": "145000.00"
  },
  "series": {
    "volume": {
      "7d": {
        "granularity": "day",
        "points": [{ "t": "2026-09-14T00:00:00Z", "total": "84250000.00" }],
        "cumulative": [{ "t": "2026-09-14T00:00:00Z", "total": "84250000.00" }]
      }
    }
  }
}
```

### Fields

| Field | Description |
| --- | --- |
| `as_of_unix` / `as_of` | Delayed snapshot boundary |
| `head` | Current aggregate headline object |
| `series` | Precomputed metric → range → series map |

The endpoint returns the stored snapshot as a single atomic object; there are no live `/overview` or `/series` routes. It is aggregate telemetry, not a per-trade tape, proof-of-reserves, TEE attestation, insurance-fund statement, or committee roster.

================================================================================
Source: https://docs.godarkdex.com/docs/settlement-status/

# Settlement Status

Settlement status is an **operator-only** service endpoint. There is no public Edge route for querying a settlement batch, and user access tokens do not authorize this service.

## Operator Status Endpoint

```http
GET /v1/status
GET /v1/status?from={height}&to={height}
```

Send the bearer token configured as `GDX_SETTLEMENT_AUTH_TOKEN` directly to the settlement service:

```bash
curl "$GDX_SETTLEMENT_OPS_URL/v1/status?from=1200&to=1250" \
  -H "Authorization: Bearer $GDX_SETTLEMENT_AUTH_TOKEN"
```

The service is intended for private operations networking. Do not expose it through `api.godarkdex.com/api/v1`.

### Response

```json
{
  "sealed_height": 1250,
  "finalized_heights": [1200, 1201, 1202]
}
```

| Field | Description |
| --- | --- |
| `sealed_height` | Latest sealed internal ledger height known to the settlement database |
| `finalized_heights` | Finalized checkpoint heights in the requested inclusive `from` / `to` range; omitted range parameters produce an empty array |

This endpoint does not return fictional batch ids, trade counts, or a transaction signature per user-visible batch.

## Checkpoint State

Internally, checkpoint records use:

| State | Meaning |
| --- | --- |
| `pending` | The sealed height exists locally and still needs an L1 submit attempt |
| `anchored` | Checkpoint commitment fields were verified on L1, but the local record has no submit signature and slot |
| `confirmed` | The checkpoint transaction landed and the record includes its Solana signature and slot |

Both `anchored` and `confirmed` mean the height is present on L1. `confirmed` describes how the local service observed submission; it is not a separate public batch API state.

For account-agnostic public information, see [Transparency](https://docs.godarkdex.com/docs/transparency).

================================================================================
Source: https://docs.godarkdex.com/docs/place-order/

# Place Order

`POST /orders` submits an encrypted order. Auth: `Authorization: Bearer <access_token>`.

## REST wire body

Plaintext order JSON is rejected. Official SDKs HPKE-encrypt the logical input and send:

```json
{
  "header": {
    "symbol_id": 1,
    "request_type": "place",
    "nonce": 1,
    "body_length": 256,
    "correlation_id": "340282366920938463463374607431768211"
  },
  "encrypted_body": "<base64 ciphertext>",
  "encapped_key": "<base64 32-byte HPKE key>",
  "request_id": 42
}
```

`request_id` must be a non-zero `u64`; `correlation_id`, when supplied, is a decimal `u128`.

## Logical SDK input

| Field | Required | Description |
| --- | --- | --- |
| `symbol_id` | Yes | Numeric instrument id |
| `side` | Yes | `BUY` or `SELL` |
| `order_type` | Yes | `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT` |
| `quantity` / `quote_notional` | Exactly one | Base quantity or quote notional; both must not be supplied |
| `price` | Conditional | Required for `LIMIT` and `STOP_LIMIT`; not valid for `PEG` |
| `time_in_force` | Yes | `GTC`, `IOC`, `FOK`, `GTD`; `MARKET` is `IOC` only |
| `expiry_time` | `GTD` only | Nanosecond epoch; invalid on other TIFs |
| `peg_offset_bps` | `PEG` only | Signed offset from the sequencer Pyth mark; there is no `peg_reference` |
| `trigger_price` | Stop only | Required for `STOP_MARKET` and `STOP_LIMIT` |
| `take_profit_price`, `stop_loss_price` | No | Attached TP/SL mark triggers |
| `slippage_bps` | No | Maximum walk versus mark for `MARKET`/`STOP_MARKET`; default is 5% |
| `post_only` | No | Must rest; invalid for market, peg, stop-market, IOC, or FOK |
| `reduce_only` | No | May only reduce an existing opposite-side position |
| `stp_mode` | No | Self-trade prevention mode |
| `min_fill_size` | No | Minimum fill clip |
| `correlation_id` | Yes | Client order/demultiplexing id |

```json
{
  "symbol_id": 1,
  "side": "BUY",
  "order_type": "LIMIT",
  "price": "95000",
  "quantity": "0.1",
  "time_in_force": "GTC",
  "post_only": true,
  "reduce_only": false,
  "stp_mode": "CANCEL_TAKER",
  "correlation_id": "340282366920938463463374607431768211"
}
```

Official SDKs accept numeric place inputs in language-native types and encode
`price` / `quantity` (and related trigger / TP/SL / quote-notional fields) as
instrument-scaled **decimal strings** on the sealed protobuf wire.

## REST response

The HTTP API wraps the encrypted ACK in the standard envelope:

```json
{
  "code": 0,
  "data": {
    "encrypted": true,
    "message_type": "ACK",
    "encrypted_body": "<base64 ciphertext>",
    "nonce": 1,
    "fencing_epoch": 7,
    "correlation_id": "340282366920938463463374607431768211",
    "request_id": 42
  },
  "timestamp": "2026-04-20T10:30:00.123Z",
  "request_id": "req_..."
}
```

The SDK decrypts the ACK locally. Acceptance is not a fill; consume encrypted [Order Updates](https://docs.godarkdex.com/docs/order-updates). A client-order mapping may be registered after a successful place, but the protocol makes no 24-hour retention or reuse guarantee.

## Timeout and retry safety

A timeout means the client did not receive a definitive result; it does not prove
that the venue rejected the request. Do not immediately submit an identical
place as a new order. Reconnect, subscribe to the private orders channel, obtain
a fresh open-orders snapshot, and reconcile by venue order id / correlation id
before deciding whether to retry.

`correlation_id` identifies a request attempt. It is not a durable public
idempotency key. `client_order_id` mappings are useful for lookup/cancel where
supported, but the current protocol does not publish a retention or safe-reuse
window.

## Precision

Read `tick_size`, `lot_size`, `price_decimals`, `quantity_decimals`, and
`max_order_size` from [Get Instruments](https://docs.godarkdex.com/docs/get-instruments). Normalize price
and quantity before placing. Do not rely on binary floating-point rounding to
produce a valid tick or lot; reject or explicitly round according to your
strategy and log the normalized values.

================================================================================
Source: https://docs.godarkdex.com/docs/cancel-order/

# Cancel Order

Use `DELETE /orders/{orderId}` or `DELETE /orders?client_order_id=...`. Auth is bearer plus the same one-shot HPKE body documented in [Place Order](https://docs.godarkdex.com/docs/place-order); plaintext or an empty DELETE body is not valid.

The encrypted logical `CancelOrderInput` contains `order_id`, `symbol_id`, and `correlation_id`. The authenticated user comes from the bearer session. Cancelling by `client_order_id` first resolves the account-owned mapping; an unknown mapping returns the normal API error envelope.

```json
{
  "header": {
    "symbol_id": 1,
    "request_type": "cancel",
    "nonce": 1,
    "body_length": 128,
    "correlation_id": "99"
  },
  "encrypted_body": "<base64 ciphertext>",
  "encapped_key": "<base64 32-byte HPKE key>",
  "request_id": 43
}
```

Success returns `code: 0` with an encrypted ACK (`encrypted`, `message_type`, `encrypted_body`, `nonce`, `fencing_epoch`, `correlation_id`, `request_id`) inside `data`. It does not return plaintext final order state. Decrypt the ACK and follow [Order Updates](https://docs.godarkdex.com/docs/order-updates).

================================================================================
Source: https://docs.godarkdex.com/docs/modify-order/

# Modify Order

`PATCH /orders/{orderId}` atomically amends a live order. REST uses the bearer-authenticated one-shot HPKE envelope; plaintext fields are not sent to the edge.

The logical `ModifyOrderInput` is:

| Field | Required | Description |
| --- | --- | --- |
| `order_id` | Yes | Venue `u64` order id |
| `symbol_id` | Yes | Numeric instrument id |
| `new_price` | Conditional | New price; omitted when unchanged |
| `new_quantity` | Conditional | New remaining quantity, not a delta |
| `new_trigger_price` | Conditional | New trigger for a parked stop |
| `correlation_id` | Yes | Request correlation id |

At least one `new_*` field must change. Do not send `price` or `quantity`.

```json
{
  "order_id": "1875340519620476928",
  "symbol_id": 1,
  "new_price": "96000",
  "new_quantity": "0.12",
  "new_trigger_price": null,
  "correlation_id": "100"
}
```

`new_price`, `new_quantity`, and `new_trigger_price` are decimal strings on the
sealed protobuf wire (same instrument scales as place).

Success is the standard envelope containing an encrypted ACK, not plaintext order state.

## Queue Priority

Modify is implemented as an atomic amend, not cancel-replace. Priority rules:

| Change | Queue priority |
| --- | --- |
| Quantity decrease only | **Preserved** |
| Quantity increase (any) | Lost (treated as a new entry at the new size) |
| Price change (any) | Lost (re-enters the book at the new price level) |

Price changes and quantity increases lose priority; quantity-only decreases preserve it. Rejects use the trade ACK catalog in [Error Codes](https://docs.godarkdex.com/docs/error-codes).

================================================================================
Source: https://docs.godarkdex.com/docs/get-order/

# Get Order

```
GET /orders/{orderId}
```

Auth: `Authorization: Bearer <access_token>`.

This route does **not** return a plaintext order. Use the [Orders Channel](https://docs.godarkdex.com/docs/order-updates) WebSocket for status, price, and size.

## Path Parameters

| Parameter | Description |
| --- | --- |
| `orderId` | Order id returned on place |

## Query Parameters (alternative)

```
GET /orders?client_order_id={client_order_id}
```

Exactly one of `{orderId}` or `client_order_id` must be supplied.

## Example

```bash
curl the REST origin/api/v1/orders/1875340519620476928 \
  -H "Authorization: Bearer $TOKEN"
```

## Response

```json
{
  "code": 0,
  "data": {
    "encrypted": true,
    "order_id": "1875340519620476928",
    "hint": "subscribe to the WS Orders channel and decrypt locally for live order state"
  },
  "timestamp": "2026-04-20T10:30:00.123Z",
  "request_id": "req_..."
}
```

| Field | Type | Description |
| --- | --- | --- |
| `encrypted` | boolean | Always `true` — the order body is not on this route |
| `order_id` | string | Venue id |
| `hint` | string | Pointer to the orders WebSocket |

## Errors

| HTTP / code | Meaning |
| --- | --- |
| `400 / 1400` | Invalid `order_id`, or missing `client_order_id` on the query route |
| `404 / 1404` | Unknown `client_order_id` |
| `403 / 1403` | Numeric id is unknown, terminal, or not owned by the authenticated user |
| `503 / 1503` | Sequencer unavailable or returned an unexpected reply |

---

================================================================================
Source: https://docs.godarkdex.com/docs/open-orders/

# Open Orders

Request the authenticated account's complete working-order snapshot through the
encrypted REST protocol:

```http
POST /api/v1/openOrders
Authorization: Bearer <access_token>
```

The body is a one-shot HPKE envelope whose logical request is
`get_open_orders`. Use an official SDK:

- JavaScript: `GodarkRestClient.getOpenOrders()`
- Python: `GodarkRestClient.get_open_orders()`
- Rust: `GodarkRestClient::get_open_orders()`
- Go, Java, and C++: the corresponding idiomatic `getOpenOrders` /
  `get_open_orders` method

The decrypted `OpenOrdersSnapshot` contains:

```text
rows: OpenOrderRow[]
server_timestamp: uint64
correlation_id: bytes
decimal_places: uint32
error_code?: uint32
reject_text?: string
```

Each `OpenOrderRow` includes:

| Field | Description |
| --- | --- |
| `order_id`, `symbol_id` | Venue identifiers |
| `side`, `order_type`, `order_status`, `time_in_force` | Order enums |
| `price`, `quantity`, `filled_qty`, `remaining_qty` | Exact decimal strings |
| `leverage` | Applied leverage |
| `timestamp` | Placement timestamp |
| `correlation_id` | Original request correlation |
| `expiry_time` | Optional GTD expiry |
| `reduce_only`, `post_only` | Placement attributes |
| `take_profit`, `stop_loss`, `tpsl_status` | Optional TP/SL state |
| `close_reason` | Optional close classification |
| `peg_offset_bps`, `trigger_price` | Optional peg/stop instructions |

Treat each snapshot as authoritative for the account's current working orders.
For live lifecycle changes, subscribe to the encrypted
[Orders Channel](https://docs.godarkdex.com/docs/order-updates). After reconnecting, replace local
working-order state with a fresh snapshot before applying new updates.

================================================================================
Source: https://docs.godarkdex.com/docs/mass-quote/

# Mass Quote

Submit up to 20 cancel-replace/pure-place legs for one symbol. There is no VIP-tier gate.

A batch costs **5 rate-limit credits**.

## Endpoint

```
POST /orders/massQuote
```

Auth: bearer plus the one-shot HPKE request envelope. The logical schema below is encrypted by the SDK.

## Request Body

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `symbol_id` | integer | Yes | One symbol for the entire batch |
| `legs` | array | Yes | Cancel-replace or pure-place legs (max 20) |
| `correlation_id` | string | Yes | Batch correlation id |
| `stp_mode` | string | No | Uppercase STP enum applied to every leg |
| `post_only` | boolean | Yes | Reject crossing replacement legs when true |

Each leg:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `cancel_order_id` | string/null | No | Existing venue order; null/0 means pure place |
| `side` | string | Yes | `BUY` or `SELL` |
| `price` | decimal string | Yes | New order price |
| `quantity` | decimal string | Yes | New order quantity |
| `time_in_force` | string | No | `GTC` (default) or `GTD`. `IOC` / `FOK` not permitted. |
| `expiry_time` | integer | For `GTD` | Nanosecond epoch |
| `correlation_id` | string | Yes | Leg correlation id |

## Example

```bash
curl -X POST the REST origin/api/v1/orders/massQuote \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "symbol_id": 1,
    "legs": [
      { "cancel_order_id": "1875340519620476928", "side": "BUY", "price": "94800", "quantity": "0.5", "time_in_force": "GTC", "correlation_id": "101" },
      { "cancel_order_id": null, "side": "SELL", "price": "95100", "quantity": "0.4", "time_in_force": "GTD", "expiry_time": 1839975000000000000, "correlation_id": "102" }
    ],
    "correlation_id": "100",
    "stp_mode": "CANCEL_TAKER",
    "post_only": true
  }'
```

## Response

The HTTP response is the standard API envelope containing an encrypted mass-quote ACK. Decrypt it with the SDK; the edge does not expose plaintext per-leg results.

## Rate Limiting

Mass quote uses the order-generating bucket and costs 5 credits per batch. See [Rate Limits](https://docs.godarkdex.com/docs/rate-limits).

## Notes

- Max 20 legs per batch.
- Every leg targets the batch-level `symbol_id`.
- Only `limit` legs with `GTC` or `GTD` are supported — see [Order Compatibility](https://docs.godarkdex.com/docs/order-compatibility).
- Pre-trade risk validation applies to each replacement leg individually.

---

================================================================================
Source: https://docs.godarkdex.com/docs/ws-trading/

# WebSocket API — Connection & Trading

GoDark exposes a single multiplexed WebSocket endpoint. Clients authenticate once, establish an HPKE session, then send encrypted trading frames and/or subscribe to channels — all on the same socket.

```
the WebSocket origin/ws/v1
```

the configured host: `the WebSocket origin/ws/v1`. the configured host: ``. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

See the [Orders Channel](https://docs.godarkdex.com/docs/order-updates) and [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) docs for channel subscription detail. Prefer an official SDK for login + HPKE + order encryption.

## Message format

**Client → Server** (JSON control / subscribe):

```json
{ "id": "c-123", "op": "subscribe", "args": { "channel": "orders" } }
```

| Field | Description |
| --- | --- |
| `id` | Client-supplied correlation id. The server echoes it on the matching response. |
| `op` | Operation name (see op reference below). |
| `args` | Op-specific payload. |

**Server → Client** (response to a JSON request):

```json
{ "id": "c-123", "op": "subscribe", "code": 0, "data": { /* ... */ } }
```

Generic WebSocket request failures use `code: 1`. When the failure maps to a stable client product error, the response also includes `error_code`; for example unauthenticated private access uses `error_code: 7001`.

**Server → Client** (unsolicited stream event — channel push):

```json
{ "channel": "orders", "type": "update", "seq": 42, "data": { /* ... */ } }
```

Encrypted trading requests, encrypted pushes, and HPKE setup use **binary** `TradingWsBinaryFrame` messages — not clear JSON `order.place` args. SDKs hide that framing. See [Encryption & Transport](https://docs.godarkdex.com/docs/encryption).

## Control Ops

| `op` | Purpose |
| --- | --- |
| `login` | Authenticate the socket |
| `logout` | Cleanly end the session |
| `ping` / `pong` | Heartbeat |
| `subscribe` / `unsubscribe` | Manage channel subscriptions |

### op: login

Login is required before encrypted trading or private-channel subscriptions. It need not be the first frame when the client only subscribes to public channels (`volume`, `open_interest`, or `funding_rate`).

Official SDKs mint `POST /api/v1/auth/token` (`client_credentials`) and send the returned `access_token` — not `id:secret:passphrase`. A legacy opaque `api_key` (for example a custom host `test-key-*`) may still be sent as-is:

```json
{
  "id": "c-1",
  "op": "login",
  "args": {
    "token": "<access_token>"
  }
}
```

Response:

```json
{
  "id": "c-1",
  "op": "login",
  "code": 0,
  "data": {
    "account_id": "acct_<32-lowercase-hex-uuid>",
    "session_id": "sess_<32-lowercase-hex-uuid>",
    "conn_id": "123456789",
    "token_expires_at": "2026-04-20T10:45:00Z",
    "cancel_on_disconnect": false
  }
}
```

| Field | Notes |
| --- | --- |
| `conn_id` | Non-zero u64; binds the HPKE session. |
| `account_id` | `acct_` plus the authenticated account UUID as 32 lowercase hex digits (no hyphens). It is an identifier string, not the 32-byte HPKE account field. |
| `session_id` | `sess_` plus a fresh session UUID as 32 lowercase hex digits (no hyphens). Re-login as the same account rotates it. |

After login, SDKs bind the authenticated account identity to an **HPKE Base setup** against the pinned sequencer public key, then encrypt place/cancel/modify.

#### Cancel-on-Disconnect

Opt in when logging in to have resting orders auto-cancelled if the socket drops:

```json
{ "id": "c-1", "op": "login", "args": { "token": "...", "cancel_on_disconnect": true } }
```

### op: logout

```json
{ "id": "c-9", "op": "logout" }
```

Server responds with `code: 0` and closes the socket.

### op: ping / pong

Client pings:

```json
{ "id": "c-hb-1", "op": "ping" }
```

Server responds:

```json
{ "id": "c-hb-1", "op": "pong", "code": 0, "data": { "server_time_ns": 1839975000123000000 } }
```

The server also pings the client periodically; clients should reply with `pong` or the server will close the socket.

### op: subscribe / unsubscribe

```json
{ "id": "c-2", "op": "subscribe", "args": { "channel": "orders" } }
```

```json
{ "id": "c-3", "op": "unsubscribe", "args": { "channel": "orders" } }
```

Channel reference:

| Channel | Scope | Auth |
| --- | --- | --- |
| `orders` | Authenticated account | Via `op: login` |
| `positions` | Authenticated account | Via `op: login` |
| `volume` | Public | Not required |
| `open_interest` | Public | Not required |
| `funding_rate` | Public | Not required |

If a subscribe request mixes public and private channels before login, the public subscriptions may be established but the private portion fails with `code: 1`, `error_code: 7001`.

## Account Ops

`op: account.info` is unsupported. Use encrypted [`POST /api/v1/account`](https://docs.godarkdex.com/docs/account-info) (`get_account` → `account_margin_update`).

## Trading Ops (logical)

Logical place / cancel / modify fields match the REST schemas ([Place Order](https://docs.godarkdex.com/docs/place-order), etc.). On the wire they are HPKE-sealed inner protobuf messages (`PlaceOrderInput`, …) selected by clear `request_type` — **not** an `EdgeSequencerRequest` envelope. Use `GodarkClient` (or equivalent) rather than inventing binary frames.

Public time-in-force strings: `GTC`, `IOC`, `FOK`, `GTD`. Optional `slippage_bps` on market / stop-market.

## Sequence Numbers and Gap Recovery

Every channel emits a monotonically increasing `seq` per subscription per session. Clients should track the last `seq` they processed and, on any gap, unsubscribe + resubscribe to receive a fresh snapshot. Full protocol detail lives on each channel's page.

## SDK example (JavaScript)

```javascript
import { Environment, GodarkClient } from '@godark/sdk';

const client = new GodarkClient({
  apiKeyId: process.env.GODARK_API_KEY_ID,
  apiSecret: process.env.GODARK_API_SECRET,
  passphrase: process.env.GODARK_PASSPHRASE,
  environment: Environment.the configured host,
});

await client.connect(); // login + HPKE
await client.subscribe(['orders']);
const ack = await client.placeOrder({
  symbol: 'BTC-USDC-PERP',
  side: 'BUY',
  orderType: 'LIMIT',
  price: 95000,
  quantity: 0.1,
  timeInForce: 'GTC',
});
console.log(ack.orderId);
await client.disconnect();
```

## REST vs WebSocket

| Aspect | REST | WebSocket |
| --- | --- | --- |
| Latency | Higher (TLS + HTTP per request) | Lower (persistent multiplexed socket) |
| Auth | Bearer from `POST /auth/token` | SDK mints `access_token` via `POST /auth/token`, then `login` with that JWT |
| Order bodies | One-shot HPKE per request | Sealed HPKE session (`conn_id`) |
| Streaming | On-demand encrypted `POST` snapshots | Authoritative snapshots + live encrypted updates |
| Best for | Scripted one-offs via `GodarkRestClient` | Long-running trading clients |

Rate limits are shared with REST (see [Rate Limits](https://docs.godarkdex.com/docs/rate-limits)).

## Reconnect and reconciliation

Reconnect establishes a new login and HPKE session; there is no public replay or
resume cursor. After reconnect:

1. fail or resolve any locally pending command promises according to the SDK;
2. resubscribe to private channels;
3. replace local orders and positions with the fresh authoritative snapshots;
4. only then apply new live updates.

Do not retry a timed-out place blindly. Reconcile the open-orders snapshot and
the original correlation/order identifiers first. Sequence gaps are recovered
by resubscribing for a fresh snapshot, not by requesting historical replay.

---

================================================================================
Source: https://docs.godarkdex.com/docs/order-updates/

# WebSocket API — Orders Channel

Live order lifecycle events are encrypted end to end. The edge forwards ciphertext; the SDK decrypts the protobuf `OrderUpdateMessage` locally.

```
the WebSocket origin/ws/v1
```

Authenticate with `op: login` first (see [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading)).

## Subscribe

```json
{ "id": "c-2", "op": "subscribe", "args": { "channel": "orders" } }
```

Response:

```json
{ "id": "c-2", "op": "subscribe", "code": 0, "data": { "channel": "orders", "seq_start": 1 } }
```

## Event Flow

```
snapshot → snapshot → ... → snapshot (snapshot_complete: true) → update → update → ...
```

The server first replays every currently live order as a `snapshot` frame, then emits `update` frames as state changes. The final snapshot frame carries `snapshot_complete: true`; that is the signal to start applying buffered updates.

Incremental updates that arrive while snapshot delivery is in progress should be **buffered** and replayed after `snapshot_complete: true`.

## Encrypted frame

Transport frames carry encrypted payload metadata rather than a plaintext order object. After SDK decryption, the payload has the schema below.

```json
{
  "encrypted": true,
  "message_type": "ORDER_UPDATE",
  "encrypted_body": "<base64 ciphertext>",
  "nonce": 12,
  "fencing_epoch": 7,
  "correlation_id": "100"
}
```

| Field | Description |
| --- | --- |
The SDK must authenticate/decrypt the body before interpreting any order values.

## Decrypted `OrderUpdateMessage`

| `message_type` | Meaning |
| --- | --- |
| `ACK`, `OPEN`, `PARTIALLY_FILLED`, `FILLED` | Acknowledgement and working/fill lifecycle |
| `CANCELLED`, `REJECTED` | Terminal cancellation/rejection |
| `MODIFIED` | Amend applied |
| `CANCEL_REJECTED`, `MODIFY_REJECTED` | Requested operation rejected |

### Field Reference

| Field | Type | Description |
| --- | --- | --- |
| `message_type` | string | See table above |
| `order_id`, `symbol_id`, `timestamp` | `u64` | Venue ids and event time |
| `account`, `correlation_id` | bytes | Owner account (32-byte Solana identity, exposed as base58 by SDKs) and client correlation key |
| `side`, `order_type`, `order_status`, `message_type` | enum | Uppercase SDK enum values |
| `price`, `quantity`, `filled_qty`, `remaining_qty`, `cum_fill` | decimal string | Exact decimal values; do not parse as binary float |
| `avg_fill_price`, `realized_pnl`, `trading_fee` | optional decimal string | Fill/accounting values |
| `leverage` | `u32` | Applied leverage |
| `cancel_reason`, `close_reason`, `tpsl_status` | optional enum | Structured lifecycle reasons |
| `reject_reason_code` | optional `u32` | Product error code |
| `msg` | optional string | Human-readable reject detail |
| `take_profit`, `stop_loss`, `trigger_price` | optional decimal string | Trigger attributes |
| `peg_offset_bps` | optional signed `i32` | Original Pyth peg offset |
| `reduce_only`, `post_only` | boolean | Placement attributes |

## Rejection Reasons

Use `reject_reason_code` and the trade ACK/error-code catalog. `msg` is supplementary and must not be used as a stable programmatic enum.

## Cancellation Reasons

Values for `cancel_reason` when `message_type` is `cancelled`:

| Value | Description |
| --- | --- |
| `USER_REQUESTED` | User cancellation |
| `IOC_REMAINDER` | Unfilled portion of an IOC order |
| `FOK_NOT_FILLED` | FOK order could not fully fill |
| `EXPIRED` | Reached `expiry_time` on a `GTD` order (ACK catalog: `GTD_EXPIRED` / `2026`) |
| `SYSTEM` | System cancellation |
| `ADL` | Auto-deleveraging cancellation |
| `LIQUIDATED_CANCELED` | Position liquidation cancelled the order |
| `MARGIN_CANCELED` | Margin protection cancelled the order |
| `REDUCE_ONLY` | Reduce-only constraints cancelled the remainder |
| `STP_EXPIRE_TAKER` | Self-trade prevention expired the taker |
| `STP_CANCEL_RESTING` | Self-trade prevention cancelled the resting order |

## Gap Recovery

Clients should track `seq`. If a gap appears (`seq_n > seq_{n-1} + 1`):

1. `op: unsubscribe` `{ channel: "orders" }`
2. `op: subscribe` `{ channel: "orders" }` — receive a fresh snapshot
3. Resume applying updates from the new `seq` series

## Unsubscribe

```json
{ "id": "c-9", "op": "unsubscribe", "args": { "channel": "orders" } }
```

---

================================================================================
Source: https://docs.godarkdex.com/docs/ws-user-events/

# WebSocket API — Position Snapshots

Live position data uses the authenticated encrypted trading protocol. It is not a plaintext JSON `positions` channel and does not send one position per frame.

```
the WebSocket origin/ws/v1
```

Authenticate and establish the HPKE session first (see [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading)). Use an official SDK to encode requests and decrypt pushes.

## Subscribe

Send an encrypted `SubscribePositions` request. Its plaintext protobuf fields are:

```text
account: bytes
interval_seconds: uint32
```

Allowed refresh intervals are 2, 5, or 10 seconds. Error `7202` rejects any other interval.

## Decrypted Push

Each encrypted push contains one complete `PositionsSnapshot`, not an incremental position object:

```text
account: bytes
rows: PositionRow[]
server_timestamp: uint64
source: INITIAL | PERIODIC | EVENT
correlation_id?: bytes
```

| Field | Type | Description |
| --- | --- | --- |
| `account` | bytes | Authenticated 32-byte Solana account identity; SDKs expose it as base58 |
| `rows` | `PositionRow[]` | Full set of open positions at assembly time |
| `server_timestamp` | uint64 | Sequencer assembly time in nanoseconds since Unix epoch |
| `source` | enum | `INITIAL` for the subscription reply, `PERIODIC` for interval sweeps, or `EVENT` after a position-changing fill, flip, or close |
| `correlation_id` | bytes, optional | Echoed for the initial subscription snapshot; absent from periodic and event pushes |

Because every message is authoritative, replace the local position collection with `rows`; do not apply it as a delta.

## PositionRow

Decimal quantities and prices are strings.

| Field | Type / values |
| --- | --- |
| `symbol_id` | uint64 protocol instrument id |
| `side` | `BUY` or `SELL` |
| `size`, `entry_price` | Required decimal strings |
| `leverage` | uint32 |
| `mark_price`, `unrealized_pnl`, `notional` | Optional decimal strings; absent before a usable oracle mark |
| `mark_publish_time_sec` | Optional oracle publish time |
| `liquidation_price`, `margin`, `mmr`, `mgn_ratio` | Optional decimal strings |
| `margin_ratio_bps` | Optional uint64 |
| `adl_indicator` | Optional uint32, 0 (safest) through 5 |
| `position_status` | Optional `NORMAL`, `LIQ`, or `ADL` |
| `mgn_mode` | `ISOLATED` or `CROSS` |
| `take_profit`, `stop_loss` | Optional decimal strings |
| `tpsl_status`, `tpsl_parent_order_id` | Optional TP/SL lifecycle data |

For the same schema over REST, use authenticated encrypted `POST /api/v1/positions`. There is no plaintext `GET /positions`.

## Unsubscribe

Send an encrypted `UnsubscribePositions` request. Re-subscribe to obtain a fresh authoritative snapshot after reconnecting or if local state is in doubt.

================================================================================
Source: https://docs.godarkdex.com/docs/order-types/

# Order Types

Supported SDK enums are `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, and `STOP_LIMIT`.

## Summary

| Type | Price field | Notes | Typical TIF |
| --- | --- | --- | --- |
| `MARKET` | Optional cap | Optional `slippage_bps`; `quantity` XOR `quote_notional` | `IOC` only |
| `LIMIT` | Required | Supports post-only/reduce-only/STP | `GTC`, `GTD`, `IOC`, `FOK` |
| `PEG` | Not accepted | `peg_offset_bps` from Pyth mark | `GTC`, `GTD` |
| `STOP_MARKET` | Not accepted | `trigger_price`; optional `slippage_bps` | `GTC`, `GTD` |
| `STOP_LIMIT` | Required | `trigger_price` + `price` | `GTC`, `GTD` |

See [Order Compatibility](https://docs.godarkdex.com/docs/order-compatibility) for the full matrix. Public TIF strings are `GTC` / `IOC` / `FOK` / `GTD`.

## Market

Executes immediately at the best available prices. Walks the book until the order is filled or liquidity is exhausted.

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "MARKET",
  "quantity": "0.1",
  "time_in_force": "IOC",
  "slippage_bps": 50
}
```

If `price` is supplied on a market order, it acts as a **price cap**. `slippage_bps` optionally caps walk vs mark (basis points); omitted → venue max.

## Limit

Executes at the specified price or better. Unfilled remainder rests in the book until matched, cancelled, or expired (per `time_in_force`).

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "LIMIT",
  "quantity": "0.1",
  "price": "95000",
  "time_in_force": "GTC"
}
```

## Peg

Tracks the sequencer's Pyth mark plus a signed basis-point offset.

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "PEG",
  "peg_offset_bps": -5,
  "quantity": "0.1",
  "time_in_force": "GTC"
}
```

`price` is not accepted on `PEG`; the effective price is Pyth mark adjusted by `peg_offset_bps`.

## Stop market / stop limit

Stop orders arm at `trigger_price`, then submit a market or limit child. `slippage_bps` applies to **stop-market** the same way as market.

---

================================================================================
Source: https://docs.godarkdex.com/docs/time-in-force/

# Time in Force

`time_in_force` (TIF) controls how long an order is eligible to execute before it expires or is cancelled.

Public SDK / API strings are **`GTC`**, **`IOC`**, **`FOK`**, and **`GTD`** (protobuf `TIME_IN_FORCE_GTD = 4`).

## Available Options

| TIF | Description |
| --- | --- |
| `GTC` | Good Till Cancelled — rests in the book until filled or manually cancelled. |
| `IOC` | Immediate or Cancel — fills what it can immediately; cancels the unfilled remainder. |
| `FOK` | Fill or Kill — limit orders only; must fill completely and immediately or execute no fills. |
| `GTD` | Good Till Date/Time — rests until `expiry_time` (nanosecond epoch) and is then auto-cancelled. |

## GTC

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "LIMIT",
  "quantity": "0.1",
  "price": "95000",
  "time_in_force": "GTC"
}
```

## GTD

Requires `expiry_time` as a nanosecond epoch timestamp.

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "LIMIT",
  "quantity": "0.1",
  "price": "95000",
  "time_in_force": "GTD",
  "expiry_time": 1839975000000000000
}
```

Expiry is enforced at matching time — an order will not fill after `expiry_time` even if a match was otherwise possible. Expired orders emit a `cancelled` event with `cancel_reason: "EXPIRED"` (trade ACK / catalog may also surface `GTD_EXPIRED` / code `2026` — see [Orders Channel](https://docs.godarkdex.com/docs/order-updates#cancellation-reasons) and [Error Codes](https://docs.godarkdex.com/docs/error-codes)).

## IOC

Required for `MARKET`; also supported by aggressive `LIMIT` orders.

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "MARKET",
  "quantity": "0.1",
  "time_in_force": "IOC"
}
```

Unfilled remainder is auto-cancelled with `cancel_reason: "IOC_REMAINDER"`.

## FOK

Use on `LIMIT` when partial fills are unacceptable. `MARKET`, `PEG`, and stop orders do not accept `FOK`.

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "LIMIT",
  "quantity": "0.1",
  "price": "95000",
  "time_in_force": "FOK"
}
```

If the full size cannot be filled immediately, the order is rejected (no fills occur) with `reject_reason: "INSUFFICIENT_LIQUIDITY"` (or ACK code `FOK_NOT_FILLED` / `2025`).

`PEG`, `STOP_MARKET`, and `STOP_LIMIT` accept only `GTC` or `GTD`.

## TIF vs Execution Attributes

`time_in_force` controls **when** an order is eligible. It is distinct from [Execution Attributes](https://docs.godarkdex.com/docs/execution-attributes), such as `min_fill_size`, `post_only`, and `reduce_only`.

---

================================================================================
Source: https://docs.godarkdex.com/docs/execution-attributes/

# Execution Attributes

Execution attributes are fill-level constraints applied at match time. They control **how** each individual execution is sized. This is distinct from [Time in Force](https://docs.godarkdex.com/docs/time-in-force), which controls **how long** an order is eligible to execute.

## Minimum Fill Size

`min_fill_size` requires every individual fill to meet or exceed the specified size. The order can still fill across multiple executions, but none of those executions can be smaller than the minimum.

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "LIMIT",
  "quantity": "1.0",
  "price": "95000",
  "time_in_force": "GTC",
  "min_fill_size": "0.1"
}
```

Use `min_fill_size` to prevent dust fills that fragment a position across many small trades. `min_fill_size` must be ≤ `quantity` and a multiple of the instrument's `step_size`.

## Placement constraints

- `quantity` and `quote_notional` are mutually exclusive; exactly one is required.
- `post_only` requires a resting order and conflicts with `MARKET`, `PEG`, `STOP_MARKET`, `IOC`, and `FOK`.
- `reduce_only` rejects an order that would increase exposure and may clamp size to the closeable position.
- `stp_mode` controls which same-account order is cancelled on a potential self-trade.
- `slippage_bps` applies only to `MARKET` and `STOP_MARKET`.
- `min_fill_size` is the protocol's fill-size constraint. The audited wire input has no `aon` field.

---

================================================================================
Source: https://docs.godarkdex.com/docs/pegged-orders/

# Pegged Orders

A `PEG` order tracks the sequencer's Pyth mark with a signed basis-point offset.

## Offset

`peg_offset_bps` is signed: `0` tracks the Pyth mark, positive values price above it, and negative values below it. There is no `peg_reference` field and no bid/ask/mid selector.

## How It Works

When the Pyth mark changes, the sequencer reprices the working limit from mark plus offset.

A `peg` order does **not** accept a `price` field. The effective price is derived from the reference at match time.

Pegged orders accept only `GTC` or `GTD`. They cannot be post-only.

## Example

```json
{
  "symbol": "BTC-USDC-PERP",
  "side": "BUY",
  "order_type": "PEG",
  "peg_offset_bps": -5,
  "quantity": "0.1",
  "time_in_force": "GTC"
}
```

## Modifying Pegged Orders

Use `new_quantity` to resize. The working price is engine-derived; to change `peg_offset_bps`, cancel and place a new order.

See [Order Compatibility](https://docs.godarkdex.com/docs/order-compatibility) for supported TIF and attribute combinations.

---

================================================================================
Source: https://docs.godarkdex.com/docs/order-compatibility/

# Order Compatibility

This matrix shows which `type` × `time_in_force` × execution-attribute combinations are supported.

Public TIF strings are `GTC`, `IOC`, `FOK`, and `GTD`.

## Type × Time in Force

| Type | GTC | GTD | IOC | FOK |
| --- | --- | --- | --- | --- |
| `MARKET` | — | — | ✓ | — |
| `LIMIT` | ✓ | ✓ | ✓ | ✓ |
| `PEG` | ✓ | ✓ | — | — |
| `STOP_MARKET` | ✓ | ✓ | — | — |
| `STOP_LIMIT` | ✓ | ✓ | — | — |

- `MARKET` requires `IOC`.
- `FOK` is limited to `LIMIT`.
- `PEG` and stop orders require resting `GTC`/`GTD`.

## Type × Execution Attributes

| Type | `post_only` | `reduce_only` | `min_fill_size` | `slippage_bps` |
| --- | --- | --- | --- | --- |
| `MARKET` | — | ✓ | ✓ | ✓ |
| `LIMIT` | ✓ | ✓ | ✓ | — |
| `PEG` | — | ✓ | ✓ | — |
| `STOP_MARKET` | — | ✓ | ✓ | ✓ |
| `STOP_LIMIT` | ✓ | ✓ | ✓ | — |

- `post_only` conflicts with immediate TIFs, market, peg, and stop-market.
- `quantity` XOR `quote_notional` applies to placement.

## Type × Price Field

| Type | `price` | Peg / trigger |
| --- | --- | --- |
| `market` | Optional (acts as price cap) | Not accepted |
| `limit` | Required | Not accepted |
| `peg` | Not accepted | `peg_offset_bps` required; Pyth mark is the reference |
| `stop_market` | Optional | `trigger_price` required |
| `stop_limit` | Required | `trigger_price` required |

## Modifiability

| Type | `PATCH /orders/{id}` accepts |
| --- | --- |
| `market` | Not modifiable (always immediate) |
| `limit` | `new_price` and/or `new_quantity` |
| `peg` | `new_quantity` only |
| parked stop | `new_trigger_price`, plus supported amend fields |

See [Modify Order](https://docs.godarkdex.com/docs/modify-order) for queue-priority implications.

## Mass Quote

[Mass Quote](https://docs.godarkdex.com/docs/mass-quote) legs are `LIMIT` orders with `GTC` or `GTD`; other order types are rejected.

---

================================================================================
Source: https://docs.godarkdex.com/docs/trade-protection-rules/

# Trade Protection Rules

The matching engine enforces rate limits, minimum notional requirements, and other trade protections.

## Protection Rules

| Protection | Rule |
| --- | --- |
| Rate limiting | Weighted action rate per symbol (see below). |
| Minimum notional | Minimum order size according to fee tier. |
| Quote rest | Minimum time between price-improving modifications. |
| Self-trade prevention | Orders from the same account do not match each other. |
| Market slippage | Optional `slippage_bps` on market / stop-market caps walk vs mark; omitted → venue max. |

Rejects: [Error Codes](https://docs.godarkdex.com/docs/error-codes).


## Rate Limiting — Weighted Action Costs

Not every operation costs the same. GoDark uses a weighted action cost model:

| Action | Weight | Minimum Interval | Description |
| --- | --- | --- | --- |
| Order placement | 1 | — | New order |
| Cancel | 1 | — | Cancel one order |
| Modify | 1 | — | Amend one order |
| Batch cancel / modify | 2 | — | Batch operation |
| Mass quote | 5 | — | One batch, up to 20 legs |
| Cancel all / close all | 5 | — | Account-wide operation |

Credits are charged against the request's trading rate class; mass quote is in the order-generating class.

## Minimum Notional

Each order must have a notional value specified in the fee tier. Calculate notional as:

```
notional = quantity × price
```

## Quote Rest Period

Quotes must rest for at least **500 ms** before a price-improving replacement.

## Self-Trade Prevention

`stp_mode` determines whether the maker, taker, or both are cancelled when the same account would self-match.

---

================================================================================
Source: https://docs.godarkdex.com/docs/error-codes/

# Error Codes

Numeric codes are the contract. Use this page — do not keep a local copy of the tables on other docs pages.

Codes show up as REST `error_code` / `code`, on WebSocket trade ACKs, and on WebSocket admit (connect / subscribe / JSON). Client buckets (for example `RISK_CHECK_FAILED`) are for UI and SDK grouping.

1xxx and 3001–3007 / 3013 are a frozen MPC-era sibling catalog. They are not the live CLOB path and are not listed here.

## Trade ACK (2xxx, 3008–3015, 4001, 9999)

Retail `OrderErrorCode` on place / cancel / modify.

| Code | Symbolic | Default English | Client bucket |
| --- | --- | --- | --- |
| 2001 | `RISK_CHECK_FAILED` | order failed risk checks | `RISK_CHECK_FAILED` |
| 2002 | `INSUFFICIENT_COLLATERAL` | insufficient balance | `INSUFFICIENT_COLLATERAL` |
| 2003 | `ORDER_NOT_FOUND` | order not found | `ORDER_NOT_FOUND` |
| 2004 | `DUPLICATE_ORDER_ID` | duplicate order | `DUPLICATE_ORDER_ID` |
| 2005 | `INSUFFICIENT_LIQUIDITY` | order could not immediately match against any resting orders | `INSUFFICIENT_LIQUIDITY` |
| 2006 | `POSITION_UNDER_LIQUIDATION` | position is being liquidated | `POSITION_UNDER_LIQUIDATION` |
| 2007 | `PRICE_DEVIATION_TOO_LARGE` | order price too far from oracle | `PRICE_DEVIATION_TOO_LARGE` |
| 2008 | `LEVERAGE_EXCEEDS_MAX` | leverage exceeds max for this market | `LEVERAGE_EXCEEDS_MAX` |
| 2009 | `INSTRUMENT_HALTED` | this market is paused | `INSTRUMENT_HALTED` |
| 2013 | `BELOW_MIN_NOTIONAL` | order must have minimum value | `BELOW_MIN_NOTIONAL` |
| 2014 | `ORDER_EXCEEDS_COLLATERAL` | order is larger than available buying power | `EXCEEDS_COLLATERAL_LIMIT` |
| 2015 | `MARGIN_INSUFFICIENT` | insufficient margin to place order | `MARGIN_INSUFFICIENT` |
| 2016 | `CANCEL_TOO_SOON` | order cannot be canceled yet | `CANCEL_TOO_SOON` |
| 2017 | `STP_AGGRESSOR_HALTED` | self-trade prevention blocked this order | `STP_AGGRESSOR_HALTED` |
| 2018 | `POST_ONLY_WOULD_CROSS` | post only order would have immediately matched | `POST_ONLY_WOULD_CROSS` |
| 2019 | `REDUCE_ONLY_REJECTED` | reduce only order would increase position | `REDUCE_ONLY_REJECTED` |
| 2020 | `LEVERAGE_UPDATE_MARGIN_INSUFFICIENT` | insufficient margin | `MARGIN_INSUFFICIENT` |
| 2021 | `ADJUST_MARGIN_NO_POSITION` | no position to adjust | `ADJUST_MARGIN_NO_POSITION` |
| 2022 | `ADJUST_MARGIN_INSUFFICIENT_FREE` | insufficient balance | `ADJUST_MARGIN_INSUFFICIENT_FREE` |
| 2023 | `ADJUST_MARGIN_INSUFFICIENT_EXTRA` | cannot withdraw more than extra margin | `ADJUST_MARGIN_INSUFFICIENT_EXTRA` |
| 2024 | `ADJUST_MARGIN_BREACHES_WARNING` | this withdrawal would put the position below maintenance | `ADJUST_MARGIN_BREACHES_WARNING` |
| 2025 | `FOK_NOT_FILLED` | fill or kill could not be fully filled | `FOK_NOT_FILLED` |
| 2026 | `GTD_EXPIRED` | order expired | `GTD_EXPIRED` |
| 2029 | `PEG_LIMIT_EXCEEDED` | pegged order limit reached | `PEG_LIMIT_EXCEEDED` |
| 2030 | `OPEN_ORDER_LIMIT_EXCEEDED` | open order limit reached | `OPEN_ORDER_LIMIT_EXCEEDED` |
| 2031 | `PEG_PRICE_MODIFY_NOT_ALLOWED` | pegged order price cannot be edited | `PEG_PRICE_MODIFY_NOT_ALLOWED` |
| 2032 | `ADJUST_MARGIN_INVALID_MODE` | margin can only be adjusted on isolated positions | `ADJUST_MARGIN_INVALID_MODE` |
| 2033 | `MARGIN_MODE_SWITCH_DENIED` | close the position and cancel open orders first | `MARGIN_MODE_SWITCH_DENIED` |
| 2034 | `INVALID_ORDER_ATTRIBUTES` | invalid order | `INVALID_ORDER_ATTRIBUTES` |
| 2035 | `POSITION_LIMIT_EXCEEDED` | order would cause position to exceed max size | `POSITION_LIMIT_EXCEEDED` |
| 2036 | `ORACLE_UNAVAILABLE` | oracle price unavailable | `ORACLE_UNAVAILABLE` |
| 2037 | `REVERSE_NO_POSITION` | no position to reverse | `REVERSE_NO_POSITION` |
| 2038 | `REDUCE_ONLY_MODE` | account or position is in reduce-only mode; only position-reducing orders are allowed | `REDUCE_ONLY_MODE` |
| 3008 | `SESSION_EXPIRED` | E2E session expired or not established | `SESSION_EXPIRED` |
| 3009 | `E2E_DECRYPTION_FAILED` | E2E decryption failed (session key mismatch) | `E2E_DECRYPT_FAILED` |
| 3011 | `SEQUENCER_BUSY` | sequencer busy — try again | `SYSTEM_UNAVAILABLE` |
| 3012 | `SEQUENCE_GAP` | order sequence gap — missing preceding sequencer mutation | `SYSTEM_UNAVAILABLE` |
| 3015 | `REQUEST_TYPE_MISMATCH` | header request_type does not match decrypted body | `INTERNAL_ERROR` |
| 4001 | `EPOCH_STALE` | fencing epoch is stale | `SYSTEM_UNAVAILABLE` |
| 9999 | `INTERNAL_ERROR` | internal processing error | `INTERNAL_ERROR` |

## Custody REST (5xxx)

Deposit and withdraw. Code `5007` (`PENDING_WITHDRAWAL`) is retired / reserved in gdx-proto and is not a live custody code.

| Code | Symbolic | Default English |
| --- | --- | --- |
| 5001 | `INSUFFICIENT_FREE_COLLATERAL` | Insufficient available balance. Close or reduce positions to free margin, then try again. |
| 5002 | `INSUFFICIENT_VAULT_LIQUIDITY` | The vault does not have enough liquidity for this withdrawal right now. Try a smaller amount or wait and retry. |
| 5003 | `BLOCKHASH_EXPIRED` | Transaction expired. Please try again. |
| 5004 | `INVALID_AMOUNT` | Enter a valid amount greater than zero. |
| 5005 | `DESTINATION_MISMATCH` | Destination does not match this withdrawal. |
| 5006 | `MFA_REQUIRED` | Two-factor authentication is required for this withdrawal destination. |
| 5008 | `WITHDRAW_UNAVAILABLE` | Withdrawals are temporarily unavailable. Please try again later. |
| 5009 | `PER_TX_CAP_EXCEEDED` | This amount exceeds the maximum per withdrawal. Enter a smaller amount. |
| 5010 | `DAILY_CAP_EXCEEDED` | This amount exceeds the remaining daily withdrawal limit. |
| 5011 | `INSUFFICIENT_WALLET_BALANCE` | Wallet balance changed. Refresh and try again. |
| 5012 | `ZERO_WALLET_BALANCE` | No USDC in your wallet to deposit. |
| 5013 | `WALLET_NOT_LINKED` | No wallet is linked to this account. Reconnect and try again. |
| 5014 | `SIGNED_TX_INVALID` | Wallet signature was invalid. Please try again. |
| 5099 | `CUSTODY_GENERIC` | Unable to complete this request. Please try again. |

## Account REST (6101+)

API keys, whitelist, export, login. 6001 / 6002 are web-only and not listed here.

| Code | Symbolic | Default English |
| --- | --- | --- |
| 6101 | `API_KEYS` | Could not update API keys. Please try again. |
| 6102 | `ADDRESS_WHITELIST` | Could not update your withdraw whitelist. Please try again. |
| 6103 | `WALLET_EXPORT` | Could not export wallet data. Please try again. |
| 6104 | `GATEWAY_LOGIN` | Sign-in failed. Please try again. |
| 6105 | `ACCOUNT_EXPORT` | Could not export account data. Please try again. |
| 6111 | `API_KEY_NOT_FOUND` | API key not found. |
| 6112 | `API_KEY_LIMIT_REACHED` | API key limit reached. Delete an existing key before creating another. |
| 6113 | `API_KEY_LABEL_INVALID` | API key label is invalid. |
| 6114 | `API_KEY_PASSPHRASE_POLICY` | API key passphrase does not meet policy requirements. |
| 6115 | `API_KEY_PERMISSIONS_INVALID` | API key permissions are invalid. |
| 6116 | `API_KEY_IP_WHITELIST_INVALID` | API key IP whitelist is invalid. |
| 6117 | `API_KEY_UPDATE_EMPTY` | API key update contains no changes. |
| 6121 | `WHITELIST_LABEL_INVALID` | Withdrawal whitelist label is invalid. |
| 6122 | `WHITELIST_ADDRESS_INVALID` | Withdrawal whitelist address is invalid. |
| 6123 | `WHITELIST_DUPLICATE` | Withdrawal address is already whitelisted. |
| 6124 | `WHITELIST_NOT_FOUND` | Withdrawal whitelist entry not found. |
| 6131 | `ACCOUNT_EXPORT_FORMAT_INVALID` | Account export format is invalid. |
| 6132 | `ACCOUNT_EXPORT_RANGE_INVALID` | Account export date range is invalid. |
| 6133 | `ACCOUNT_EXPORT_LIMIT_REACHED` | Too many account exports are in progress. |
| 6134 | `ACCOUNT_EXPORT_NOT_FOUND` | Account export not found. |
| 6135 | `ACCOUNT_EXPORT_NOT_READY` | Account export is not ready. |
| 6136 | `ACCOUNT_EXPORT_EXPIRED` | Account export has expired. |

## Earn REST (8xxx)

| Code | Symbolic | Default English |
| --- | --- | --- |
| 8001 | `EARN_WITHDRAW_COOLDOWN` | Withdrawal is still in the cooldown period. |
| 8002 | `EARN_POOL_PAUSED` | Earn is temporarily paused. |
| 8003 | `EARN_POOL_ILLIQUID` | The pool can't cover this withdrawal right now. Try a smaller amount. |
| 8004 | `EARN_INSUFFICIENT_SHARES` | You don't have that many shares to withdraw. |
| 8005 | `EARN_INSUFFICIENT_COLLATERAL` | Insufficient balance for this deposit. |
| 8006 | `EARN_INVALID_AMOUNT` | Invalid amount. Enter a positive value. |
| 8099 | `EARN_GENERIC` | Earn request failed. Please try again. |

## Edge WebSocket admit (7xxx)

Connect, subscribe, and inbound JSON.

| Code | Symbolic | Default English |
| --- | --- | --- |
| 7001 | `NOT_AUTHENTICATED` | Sign in before sending requests on this connection. |
| 7002 | `UNKNOWN_API_KEY` | Unknown API key. Check your credentials and try again. |
| 7003 | `AUTH_TIMEOUT` | Authentication timed out. Connect and sign in again. |
| 7004 | `TOO_MANY_SESSIONS` | Too many sessions for this account. Close another connection and retry. |
| 7101 | `MARKET_TIF_INVALID` | Market orders require IOC time in force. |
| 7102 | `QUANTITY_MUST_BE_NONZERO` | Quantity must be greater than zero. |
| 7103 | `BELOW_MIN_NOTIONAL` | Order must meet the minimum notional for your tier. |
| 7201 | `ALREADY_SUBSCRIBED` | Already subscribed to this channel. |
| 7202 | `INVALID_POSITIONS_INTERVAL` | Invalid positions refresh interval. Allowed values: 2, 5, 10. |
| 7301 | `INVALID_JSON` | Invalid message JSON. |
| 7302 | `MESSAGE_TOO_LARGE` | Message exceeds the size limit. |

================================================================================
Source: https://docs.godarkdex.com/docs/rate-limits/

# Rate Limits

GoDark enforces account-level trading budgets at Edge. The public source of truth is:

```http
GET /api/v1/rate-limits
```

It returns `schema_version`, `default_vip_tier`, the complete `vip_tiers` budget schedule, and `request_weights`.

How overflow is signaled depends on the transport:

| Transport | What you get |
| --- | --- |
| **REST** | HTTP `429 Too Many Requests`, `Retry-After`, and `X-RateLimit-Limit` / `Remaining` / `Reset` |
| **Encrypted WebSocket trading** | Order-level reject (`OrderError` / trade ACK) — **not** HTTP 429 |

Cancellations use position-indexed lookup, so they cost less than a new placement. That is why cancel throughput is higher than place throughput — useful for market makers, who typically cancel far more than they place.

## Tier budgets

Budgets are global per authenticated account across all symbols and both REST and WebSocket trading.

| Tier | Account req/s | Burst | Order credits/min | Cancel credits/min | Query credits/min |
| --- | ---: | ---: | ---: | ---: | ---: |
| Core | 100 | 200 | 1,800 | 1,800 | 300 |
| Select | 125 | 250 | 2,700 | 2,700 | 450 |
| Advanced | 150 | 300 | 3,600 | 3,600 | 600 |
| Prime | 200 | 400 | 5,400 | 5,400 | 900 |
| Apex | 300 | 600 | 9,000 | 9,000 | 1,500 |

## Weighted Action Costs

The venue tracks a weighted action budget. Weights reflect relative cost, not a separate product surface:

| Action | Weight | Rationale |
| --- | --- | --- |
| Place / modify / cancel / query | 1 |
| Batch cancel / batch modify | 2 |
| Reverse / amend TP-SL / cancel TP-SL | 2 |
| Mass quote / cancel all / close all | 5 |
| Subscribe / leverage / margin-mode / margin adjustment | 1 (account bucket only) |

Place, modify, mass quote, batch modify, close all, reverse, and amend TP/SL consume order credits. Cancel paths consume cancel credits. Encrypted reads consume query credits. Account controls and subscriptions consume only the account token bucket.

## Best Practices

Read the manifest rather than hard-coding budgets. On REST overflow, honor `Retry-After` and the `X-GDX-*` usage/limit headers. On WebSocket overflow, use the ACK `rate_limit` snapshot or `rate_limited` message (`dimension`, `limit`, `used`, `retry_after_ms`).

## REST overflow

HTTP `429 Too Many Requests`. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```http
X-GDX-VIP-Tier: 3
X-GDX-Order-Credits-1M: 3600
X-GDX-Order-Limit-1M: 3600
Retry-After: 1
```

## WebSocket overflow

Encrypted place / cancel / modify / mass-quote over `/ws/v1` does not return an HTTP status line. The SDK surfaces an order-level rejection (for example a per-symbol rate-limit message). There is no `429` or `Retry-After` on that path.

---

================================================================================
Source: https://docs.godarkdex.com/docs/system-status/

# System Status

Under normal operation, orders are processed immediately. In rare situations the venue may queue work or reject new orders until capacity returns.

Treat a queued accept as success — do **not** resubmit. Watch order updates for the terminal state. If the matching engine is paused, retry later with backoff.

Numeric codes: [Error Codes](https://docs.godarkdex.com/docs/error-codes).

================================================================================
Source: https://docs.godarkdex.com/docs/status/

# Status

Live service status for GoDark, powered by the public status page at [status.godarkdex.com](https://status.godarkdex.com/).

![Status](https://docs.godarkdex.com/embeds/status-page-view)

For queued or paused trading, see [System Status](https://docs.godarkdex.com/docs/system-status). Codes: [Error Codes](https://docs.godarkdex.com/docs/error-codes).

---

================================================================================
Source: https://docs.godarkdex.com/docs/announcements/

# Announcements

Product and platform announcements from the GoDark status page. Source: [status.godarkdex.com/announcements](https://status.godarkdex.com/announcements).

![Announcements](https://docs.godarkdex.com/embeds/announcements-view)

---

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/

# SDKs

Official GoDark client libraries for programmatic trading. Each SDK implements the same public API documented in [REST API](https://docs.godarkdex.com/docs/base-urls) and [WebSocket API](https://docs.godarkdex.com/docs/ws-trading). Trading clients authenticate with API key id + secret + passphrase, establish an **HPKE** session, and send **AES-GCM** encrypted order payloads — see [Authentication](https://docs.godarkdex.com/docs/authentication) and [Encryption & Transport](https://docs.godarkdex.com/docs/encryption).

## Get started

Clone a language examples repo locally. Each repo vendors the SDK (source, wheel, JAR, or static library) so you do not need a private package registry. Add your API key, secret, and passphrase, then run the samples — or point an LLM / coding agent at the cloned repo to build a strategy.

| Language | Examples repo | Clone |
| --- | --- | --- |
| [Python](https://docs.godarkdex.com/docs/sdks/python) | [gdx-python-sdk-examples](https://github.com/gq-godark/gdx-python-sdk-examples) | `git clone https://github.com/gq-godark/gdx-python-sdk-examples.git` |
| [Rust](https://docs.godarkdex.com/docs/sdks/rust) | [gdx-rust-sdk-examples](https://github.com/gq-godark/gdx-rust-sdk-examples) | `git clone https://github.com/gq-godark/gdx-rust-sdk-examples.git` |
| [JavaScript / TypeScript](https://docs.godarkdex.com/docs/sdks/javascript) | [gdx-js-sdk-examples](https://github.com/gq-godark/gdx-js-sdk-examples) | `git clone https://github.com/gq-godark/gdx-js-sdk-examples.git` |
| [C++](https://docs.godarkdex.com/docs/sdks/cpp) | [gdx-cpp-sdk-examples](https://github.com/gq-godark/gdx-cpp-sdk-examples) | `git clone https://github.com/gq-godark/gdx-cpp-sdk-examples.git` |
| [Go](https://docs.godarkdex.com/docs/sdks/go) | [gdx-go-sdk-examples](https://github.com/gq-godark/gdx-go-sdk-examples) | `git clone https://github.com/gq-godark/gdx-go-sdk-examples.git` |
| [Java](https://docs.godarkdex.com/docs/sdks/java) | [gdx-java-sdk-examples](https://github.com/gq-godark/gdx-java-sdk-examples) | `git clone https://github.com/gq-godark/gdx-java-sdk-examples.git` |

Public package registries (PyPI, npm, crates.io, pkg.go.dev, Maven Central) may be announced later. Until then, the examples repos are the supported way to get the SDKs.

## Languages

| Language | Package | Requirements | Status |
| --- | --- | --- | --- |
| [Python](https://docs.godarkdex.com/docs/sdks/python) | `godark` | Python 3.10+ | Beta |
| [Rust](https://docs.godarkdex.com/docs/sdks/rust) | `godark` | Rust 2021, tokio | Beta |
| [JavaScript / TypeScript](https://docs.godarkdex.com/docs/sdks/javascript) | `@godark/sdk` | Node.js 18+ | Beta |
| [C++](https://docs.godarkdex.com/docs/sdks/cpp) | `godark` headers | C++20 | Beta |
| [Go](https://docs.godarkdex.com/docs/sdks/go) | `github.com/gq-godark/gdx-go-sdk` | Go 1.22+ | Beta |
| [Java](https://docs.godarkdex.com/docs/sdks/java) | vendored `godark-*-all.jar` | JDK 17+ | Beta |

## Choose a client

| Client | Transport | Best for |
| --- | --- | --- |
| **`GodarkClient`** | WebSocket (`/ws/v1`) | Encrypted trading: place / cancel / modify, mass quote, batch cancel, order + position streams |
| **`GodarkRestClient`** | HTTPS (`/api/v1`) | Bearer auth + **one-shot HPKE** for trading, account, positions, leverage, and public-market queries |
| **`MarketDataClient`** | WebSocket | Public `volume`, `open_interest`, and `funding_rate` on `/ws/v1`. Order-book and trade streams use the market-data socket configured for your client |

`GodarkClient` handles **WS `login`**, **HPKE session setup**, and **order encryption** automatically. `GodarkRestClient` exchanges credentials at `POST /auth/token`, then seals each trading body with one-shot HPKE.

## Environment variables

Copy `.env.example` to `.env` in the cloned examples repo (Java: `examples/.env`).

| Variable | Required | Description |
| --- | --- | --- |
| `GODARK_API_KEY_ID` | Yes | API key id (`client_id`) |
| `GODARK_API_SECRET` | Yes | API secret (`client_secret`) |
| `GODARK_PASSPHRASE` | Yes | Passphrase for the key pair |
| `GODARK_ACCOUNT` | No | 32-byte account, base58. The token subject is used when omitted |
| `GODARK_EDGE_URL` | No | WebSocket origin override |
| `GODARK_REST_URL` | No | REST origin override |
| `GDX_HPKE_STATIC_PUBLIC_KEY` | No | HPKE static public key when the SDK preset does not include one |

Resolution order for each setting: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env` in every language, including Java (`examples/.env` is only used when neither OS alias is set). Language pages use the same order; quickstart snippets show the canonical `GODARK_*` names.

See [Endpoints](https://docs.godarkdex.com/docs/base-urls) for paths. Language pages list every public method and field.

## WebSocket trading flow

Every SDK follows the same sequence for encrypted orders:

1. Connect to `/ws/v1` with `GODARK_API_KEY_ID`, `GODARK_API_SECRET`, and `GODARK_PASSPHRASE`
2. The SDK mints a REST access token via `POST /api/v1/auth/token` (`grant_type=client_credentials`), then sends WebSocket `login` with that `access_token`. It reads the 32-byte account and the unsigned 64-bit `conn_id`, runs HPKE Base setup, and derives AES-256-GCM session keys.
3. Subscribe to `orders` (book confirmation waits on private order updates)
4. `place_order` / `cancel_order` / `modify_order` (and mass quote / batch cancel) over the multiplexed socket

Sealed plaintext is the bare inner protobuf (`PlaceOrderInput`, …), selected by clear header `request_type` — not `EdgeSequencerRequest`. Across SDKs, public place / modify / mass-quote / batch-modify / TP-SL **prices, sizes, quote notional, min fill, trigger, take-profit, and stop-loss are decimal strings only** (for example `"67500.5"`, `"0.01"`). Numbers and floats are rejected. The same string form is sealed on the wire and validated against each instrument’s `price_decimals` / `quantity_decimals` from `GET /api/v1/instruments`. Time-in-force strings: `GTC`, `IOC`, `FOK`, `GTD`. Optional `slippage_bps` on market / stop-market. Every SDK place call accepts exactly one size: base `quantity` or `quote_notional`.

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading). Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Error handling

All SDKs expose typed errors. WebSocket rejects carry a numeric `error_code` and a symbolic name — see [Error Codes](https://docs.godarkdex.com/docs/error-codes). Python, JavaScript, C++, and Go use language-specific error classes/types; Java uses `GodarkException`, `SessionException`, `OrderRejectedException`, and similar. Rust returns `Result<T, GodarkError>` with enum variants rather than exception classes.

| Error | Typical cause |
| --- | --- |
| `AuthenticationError` | Invalid credentials or failed WS `login` |
| `SessionError` | HPKE setup or session failure (including missing 32-byte `account` / `conn_id`) |
| `EncryptionError` | Encrypt/decrypt or framing error |
| `OrderError` | Venue risk rejection or trading error (symbolic `error_code` when present) |
| `TimeoutError` | Await/poll exceeded deadline |
| `ConnectionError` | Network or WebSocket disconnect |

Rust equivalents are `GodarkError::Authentication(String)`, `Session(String)`, `Order { message, error_code, user_message }`, `Connection(String)`, `Encryption(String)`, `Timeout(String)`, `Config(String)`, `InvalidInput(String)`, `WebSocket(...)`, and `Proto(...)`.

## Related documentation

- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access) — getting started with the API
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli) — MCP server and CLI for coding agents
- [Trading Concepts](https://docs.godarkdex.com/docs/order-types) — order types, TIF, execution attributes (read before placing orders)
- [Rules & Limits](https://docs.godarkdex.com/docs/trade-protection-rules) — rate limits and trade protection

---

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/python/

# Python SDK

Encrypted Python client for the GoDark API. Package name: **`godark`**.

**Requirements:** Python 3.10+  
**Status:** Beta — clone the public examples repo to get started.

## Get the SDK

Clone [gdx-python-sdk-examples](https://github.com/gq-godark/gdx-python-sdk-examples). The repo vendors the `godark` SDK source under `sdk/`, so no private PyPI registry is required. A compatible prebuilt wheel may also be included under `wheels/`; it is an optional convenience, not guaranteed for every Python/platform combination, and setup falls back to the vendored source:

```bash
git clone https://github.com/gq-godark/gdx-python-sdk-examples.git
cd gdx-python-sdk-examples
cp .env.example .env
# set GODARK_API_KEY_ID, GODARK_API_SECRET, GODARK_PASSPHRASE

bash scripts/setup_venv.sh
source .venv/bin/activate
cd examples && python quickstart.py
```

You can also point an LLM / coding agent at the cloned repo and ask it to build a strategy using your credentials in `.env`. See the repo README for full setup, examples, and packaging details.

Public PyPI release is not yet available; until then this repo is the supported distribution.

## Quickstart

Set credentials, then place a limit order over encrypted WebSocket (`GodarkClient`). Subscribe to `orders` before placing so book confirmation can wait on private updates. Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```python
import asyncio
import os

from godark import Environment, GodarkClient, OrderType, Side, TimeInForce

SYMBOL = "BTC-USDC-PERP"


async def main() -> None:
    kwargs = dict(
        api_key_id=os.environ["GODARK_API_KEY_ID"],
        api_secret=os.environ["GODARK_API_SECRET"],
        passphrase=os.environ["GODARK_PASSPHRASE"],
        the default environment preset,
    )
    if edge := os.environ.get("GODARK_EDGE_URL", "").strip():
        kwargs["base_url"] = edge

    async with GodarkClient(**kwargs) as client:
        await client.subscribe(["orders"])
        ack = await client.place_order(
            SYMBOL,
            Side.SELL,
            OrderType.LIMIT,
            "0.01",
            price="68000.0",  # within ~10% of oracle
            time_in_force=TimeInForce.GTC,
        )
        print("placed", ack.order_id)
        await asyncio.sleep(0.5)
        cancel = await client.cancel_order(str(ack.order_id), SYMBOL)
        print("cancelled", cancel.order_id)


asyncio.run(main())
```

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) and [Place Order](https://docs.godarkdex.com/docs/place-order) for request fields.

## Clients

| Class | Description |
| --- | --- |
| `GodarkClient` | WebSocket trading + order/position streams on `/ws/v1` |
| `GodarkRestClient` | Bearer-authenticated REST trading, order lookup, leverage, account/position snapshots, and public-market queries; trading bodies use one-shot HPKE |
| `MarketDataClient` | Public market snapshots on `/ws/v1` by default; set `GODARK_MARKET_DATA_USE_GOMARKET=1` or `GODARK_MARKET_DATA_WS_URL` to opt in to `/ws/gomarket` order-book feeds |

`GodarkRestClient` places / cancels / modifies with bearer + one-shot HPKE. `GodarkClient` uses a sealed HPKE WebSocket session for the same ops.

With `api_key_id` + `api_secret` + `passphrase`, both clients mint
`POST /api/v1/auth/token` (`client_credentials`) first. WebSocket login uses the
returned `access_token` — the secret is never sent on the socket. Legacy opaque
`api_key=` (for example a custom host `test-key-*`) is still sent as-is.

Public place/modify/mass-quote/batch-modify/TP-SL prices and sizes are
**decimal strings only** (for example `"68000.0"`, `"0.01"`). This covers
`quantity`, `price`, `min_fill_size`, `quote_notional`, `trigger_price`,
`take_profit_price`, `stop_loss_price`, `new_price`, `new_quantity`, and
`new_trigger_price`. Passing `int`, `float`, or `bool` raises `TypeError`.
The SDK validates and pads each value to the instrument's `price_decimals` /
`quantity_decimals` before sealing (`PlaceOrderInput.price` field 23,
`quantity` field 24).

`GodarkRestClient.get_order` and `await_terminal_status` fill `status` when the edge returns an `{encrypted, hint, order_id}` pointer. Status comes from the decrypted open-order book, a terminal ack cache, or order history.

Server-side `client_order_id` lookup follows a successful WebSocket place. `GodarkClient.place_order(..., client_order_id=)` then `POST`s `/api/v1/orders/_register_coid` with that id, the decimal `order_id`, and `correlation_id` as the decimal u128 of the same id in the place header. The edge arms that correlation only on a WebSocket place. A REST place does not, so `GodarkRestClient.place_order` does not register a client order id and does not treat a local map as if the edge stored one. A 400 from `_register_coid` is raised. Reads and cancels by client order id use `GET /api/v1/orders?client_order_id=`.

On `GodarkClient`, `volume_snapshot` and `open_interest_snapshot` frames nested in a subscribe ack are delivered to `on_volume_snapshot` / `volume_snapshots` and `on_open_interest_snapshot` / `open_interest_snapshots`. An unknown subscribe channel raises as soon as the edge returns the error. Open-order hydration is available from `open_orders_snapshots()` and `on_open_orders_snapshot`.

`the default environment preset` is the hosted default and `an alternate environment preset` selects the configured host. Python accepts `ws(s)` or `http(s)` edge URLs, rewrites `http` → `ws` and `https` → `wss`, upgrades a trailing `/ws`, and otherwise appends `/ws/v1`. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

## `GodarkClient` methods

| Method | Docs reference |
| --- | --- |
| `connect()` / `disconnect()` | [Authentication](https://docs.godarkdex.com/docs/authentication), [Encryption](https://docs.godarkdex.com/docs/encryption) |
| `subscribe(...)` | [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `place_order(...)` | [Place Order](https://docs.godarkdex.com/docs/place-order), [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `cancel_order(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `modify_order(...)` | [Modify Order](https://docs.godarkdex.com/docs/modify-order) |
| `mass_quote(...)` | [Mass Quote](https://docs.godarkdex.com/docs/mass-quote) |
| `batch_cancel(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| Order update callbacks | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) |
| Position update callbacks | [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) |

## Types and errors

Exported from `godark`: `Environment`, `Side`, `OrderType`, `TimeInForce`, `OrderStatus`, `OrderAck`, `OrderUpdate`, `PositionUpdate`, and error classes (`AuthenticationError`, `SessionError`, `OrderError`, `EncryptionError`, `TimeoutError`, `ConnectionError`).

The HPKE login `conn_id` is a Python `int` carrying the unsigned 64-bit wire value.

Environment variables: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env`. Quickstart snippets use the canonical `GODARK_*` names.

## Bundled examples

Runnable samples in the examples repo include `quickstart.py` (connect → subscribe → place → cancel) and `full_trader_example.py` (modify, mass quote, batch cancel).

## See also

- [SDKs overview](https://docs.godarkdex.com/docs/sdks)
- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access)
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli)

---

## Shared trading fields

Prices, sizes, quote notional, trigger, take-profit, and stop-loss are decimal strings.

`Place` options (names follow each language): `reduce_only`, `post_only`, `stp_mode` (`UNSPECIFIED`, `CANCEL_RESTING`, `CANCEL_AGGRESSOR`, `CANCEL_BOTH`), `quote_notional`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `client_order_id`.

`confirmation`: `ack` returns on the sequencer acknowledgement. `book` waits for a terminal private order update until the place timeout.

Time in force: `GTC`, `IOC`, `FOK`, `GTD`. Order types: `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT`. Side: `BUY`, `SELL`.

Mass quote: 1 to 20 legs. Each leg has `side`, `price`, `quantity`, optional `cancel_order_id`, `time_in_force`, `expiry_time`. `post_only` omitted uses the venue default.

Batch modify legs: `order_id` plus at least one of `new_price`, `new_quantity`.

WebSocket implements cancel-all, close-all, reverse, and TP/SL amend or cancel. REST implements one-shot encrypted place, cancel, modify, mass quote, batch cancel, batch modify, plus snapshots. REST does not implement cancel-all, close-all, reverse, or TP/SL amend.

A WebSocket place that sets `client_order_id` registers it after the ack. REST leaves that id unregistered.

Errors: authentication, session, connection, encryption, timeout, and order rejection with a numeric code and symbolic name. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Python reference

`GodarkClient(...)` and `GodarkRestClient(...)` take `api_key` or `api_key_id` + `api_secret` + `passphrase`, `environment`, `base_url` or `rest_base_url`, `account`, `symbol_map`, `hpke_static_public_key_hex`. The socket client also takes `auto_reconnect`, `transport`, `stream_buffer_size`, `place_order_terminal_timeout`. Both are async context managers.

Socket: `connect`, `disconnect`, `logout`, `place_order`, `cancel_order`, `modify_order`, `update_leverage`, `cancel_all_orders`, `close_all`, `reverse_position`, `amend_tpsl`, `cancel_tpsl`, `mass_quote`, `batch_cancel`, `batch_modify`, `subscribe`, `unsubscribe`.

Callbacks and async iterators cover orders, positions, snapshots, health, balance, margin alerts, funding, volume, open interest, open orders, settlement, leverage, reconnect, and errors.

REST place accepts quantity, price, type, time in force, and client order id. Optional place flags belong on the WebSocket `PlaceOrderOptions` object. REST also has `get_open_orders`, `get_positions`, `get_account`, order lookup, funding, open interest, volume, `update_leverage`, mass quote, and batch commands. It does not expose `get_leverage`.

`PlaceOrderOptions` fields: `reduce_only`, `post_only`, `stp_mode`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `quote_notional`.

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/rust/

# Rust SDK

Encrypted Rust client for the GoDark API. Crate name: **`godark`**.

**Requirements:** Rust 2021, tokio  
**Status:** Beta — clone the public examples repo to get started.

## Get the SDK

Clone [gdx-rust-sdk-examples](https://github.com/gq-godark/gdx-rust-sdk-examples). The repo vendors the `godark` crate under `sdk/` so no private crates registry is required:

```bash
git clone https://github.com/gq-godark/gdx-rust-sdk-examples.git
cd gdx-rust-sdk-examples
cp .env.example .env
# set GODARK_API_KEY_ID, GODARK_API_SECRET, GODARK_PASSPHRASE

cargo build --release --examples
cargo run --release --example quickstart
cargo run --release --example full_trader_example
```

You can also point an LLM / coding agent at the cloned repo and ask it to build a strategy using your credentials in `.env`. See the repo README for full setup, examples, and packaging details.

Public crates.io release is not yet available; until then this repo is the supported distribution.

## Quickstart

Set credentials, then place a limit order over encrypted WebSocket (`GodarkClient`). Subscribe to `orders` before placing so book confirmation can wait on private updates. Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```rust
use godark::{Environment, GodarkClient, OrderType, Side, TimeInForce};

const SYMBOL: &str = "BTC-USDC-PERP";

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut builder = GodarkClient::builder()
        .environment(Environment::the configured host)
        .api_key_id(std::env::var("GODARK_API_KEY_ID")?)
        .api_secret(std::env::var("GODARK_API_SECRET")?)
        .passphrase(std::env::var("GODARK_PASSPHRASE")?);
    if let Ok(base_url) = std::env::var("GODARK_EDGE_URL") {
        if !base_url.trim().is_empty() {
            builder = builder.base_url(base_url.trim());
        }
    }

    let mut client = GodarkClient::new(builder.build()?);
    client.connect().await?;
    client.subscribe(&["orders"]).await?;

    let ack = client
        .place_order(
            SYMBOL,
            Side::Sell,
            OrderType::Limit,
            "0.01",
            Some("68000"), // within ~10% of oracle
            TimeInForce::Gtc,
            false,
            None,
            None,
        )
        .await?;
    println!("placed {}", ack.order_id);

    tokio::time::sleep(std::time::Duration::from_millis(500)).await;
    let cancel = client.cancel_order(&ack.order_id, SYMBOL).await?;
    println!("cancelled {}", cancel.order_id);

    client.disconnect().await;
    Ok(())
}
```

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) and [Place Order](https://docs.godarkdex.com/docs/place-order) for request fields.

## Clients

| Type | Description |
| --- | --- |
| `GodarkClient` | WebSocket trading + order/position streams on `/ws/v1` |
| `GodarkRestClient` | Bearer-authenticated REST trading, order lookup, leverage, account/position snapshots, and public-market queries; trading bodies use one-shot HPKE |
| `MarketDataClient` | Public market snapshots on `/ws/v1` by default; set `GODARK_MARKET_DATA_USE_GOMARKET=1` or `GODARK_MARKET_DATA_WS_URL` to opt in to `/ws/gomarket` order-book feeds |

Build `GodarkClient` with the builder pattern: `.api_key_id()`, `.api_secret()`, `.passphrase()`, `.environment()`. With that key triple, both clients mint `POST /api/v1/auth/token` (`client_credentials`) first. WebSocket `login` uses the returned `access_token` — the secret is never sent on the socket. A legacy opaque `api_key` (for example a custom host `test-key-*`) is still sent as-is for login. `GodarkRestClient` places / cancels / modifies with bearer + one-shot HPKE. `GodarkClient` uses a sealed HPKE WebSocket session for the same ops. A WebSocket place that sets `PlaceOrderOptions::client_order_id` registers that id immediately after the place ack: `POST /api/v1/orders/_register_coid` with the header correlation id as a decimal `u128`, the client order id, and the decimal order id. The SDK writes its process-local map only after HTTP 200 and returns the 400 when the edge rejects the register. REST place leaves the id unregistered — the edge arms place correlation only for WebSocket Place, so the same POST returns 400 `unknown place correlation`. `get_order_by_client_id` / `cancel_order_by_client_id` query `GET /api/v1/orders?client_order_id=` when that local map is empty. Public place / modify / mass-quote / batch-modify / TP-SL APIs take **decimal strings only** for prices and sizes (`&str` / `String` / `Option<String>` — for example `"0.01"`, `Some("68000")`). There is no public `f64` / `f32` / integer price or size input and no `format_decimal` / `parse_decimal` helper; invalid strings (empty, negative, exponent form, non-numeric, over instrument precision) are rejected by `normalize_decimal` against `price_decimals` / `quantity_decimals`. The same string form is sealed on the wire (`PlaceOrderInput.price` field 23, `quantity` field 24, and the same for modify / mass-quote / triggers / TP-SL / `quote_notional` / `min_fill_size`).

`Environment::the configured host` is the hosted default; `Environment::the configured host` selects the configured host and `Environment::a custom host` uses the configured local edge. Rust expects a `ws://` or `wss://` edge URL, upgrades a trailing `/ws`, and otherwise appends `/ws/v1`. A trailing `/ws` or `/ws/v1` is stripped when that same URL is used to mint the REST access token, so login hits the HTTP origin. Non-2xx REST responses (including an empty `405` on `GET /api/v1/leverage`) surface as `HTTP <status>` instead of a JSON parse error. `get_order` / `await_terminal_status` fill `status` from the decrypted open-orders snapshot, a local terminal ack, or `GET /api/v1/orders/history` when the edge returns an encrypted pointer or HTTP 403. An unknown trading-channel name fails the `subscribe` call immediately. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

## `GodarkClient` methods

| Method | Docs reference |
| --- | --- |
| `connect()` / `disconnect()` | [Authentication](https://docs.godarkdex.com/docs/authentication), [Encryption](https://docs.godarkdex.com/docs/encryption) |
| `subscribe(...)` | [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `place_order(...)` | [Place Order](https://docs.godarkdex.com/docs/place-order), [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `cancel_order(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `modify_order(...)` | [Modify Order](https://docs.godarkdex.com/docs/modify-order) |
| `mass_quote(...)` | [Mass Quote](https://docs.godarkdex.com/docs/mass-quote) |
| `batch_cancel(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `take_order_receiver()` | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) |
| `take_open_orders_snapshot_receiver()` | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) — full `open_orders_snapshot` on `orders` subscribe and later encrypted pushes |
| `take_positions_snapshot_receiver()` | [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) |
| `take_balance_receiver()` / `take_account_margin_receiver()` | Plaintext `account_update` (quote risk) |
| `take_funding_rate_receiver()` | `funding_rate` subscribe snapshot |
| `take_system_health_receiver()` | Cleartext `system_health` / `health_report` when the edge emits one |
| `take_leverage_settings_receiver()` | Encrypted leverage settings after `update_leverage` |
| `take_error_receiver()` / `take_reconnect_receiver()` | Asynchronous error and reconnect lifecycle streams |

## Types and errors

Exported types include `Environment`, `Side`, `OrderType`, `TimeInForce`, `OrderStatus`, `OrderUpdateType`, `PositionUpdateType`, `CancelReason`, `OrderAck`, `OrderUpdate`, and `PositionUpdate`. The HPKE login `conn_id` is `u64`.

Methods return `Result<T, GodarkError>`. The enum variants are `Authentication(String)`, `Session(String)`, `Order { message, error_code: Option<String>, user_message: Option<String> }`, `Connection(String)`, `Encryption(String)`, `Timeout(String)`, `Config(String)`, `InvalidInput(String)`, `WebSocket(tungstenite::Error)`, and `Proto(prost::DecodeError)`. Rust delivers asynchronous errors and updates through Tokio receivers; it does not expose callback registration for these streams.

Environment variables: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env`. Quickstart snippets use the canonical `GODARK_*` names.

## Bundled examples

Runnable samples in the examples repo: `quickstart` (connect → subscribe → place → cancel) and `full_trader_example` (modify, mass quote, batch cancel) — `cargo run --release --example <name>`.

## See also

- [SDKs overview](https://docs.godarkdex.com/docs/sdks)
- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access)
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli)

---

## Shared trading fields

Prices, sizes, quote notional, trigger, take-profit, and stop-loss are decimal strings.

`Place` options (names follow each language): `reduce_only`, `post_only`, `stp_mode` (`UNSPECIFIED`, `CANCEL_RESTING`, `CANCEL_AGGRESSOR`, `CANCEL_BOTH`), `quote_notional`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `client_order_id`.

`confirmation`: `ack` returns on the sequencer acknowledgement. `book` waits for a terminal private order update until the place timeout.

Time in force: `GTC`, `IOC`, `FOK`, `GTD`. Order types: `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT`. Side: `BUY`, `SELL`.

Mass quote: 1 to 20 legs. Each leg has `side`, `price`, `quantity`, optional `cancel_order_id`, `time_in_force`, `expiry_time`. `post_only` omitted uses the venue default.

Batch modify legs: `order_id` plus at least one of `new_price`, `new_quantity`.

WebSocket implements cancel-all, close-all, reverse, and TP/SL amend or cancel. REST implements one-shot encrypted place, cancel, modify, mass quote, batch cancel, batch modify, plus snapshots. REST does not implement cancel-all, close-all, reverse, or TP/SL amend.

A WebSocket place that sets `client_order_id` registers it after the ack. REST leaves that id unregistered.

Errors: authentication, session, connection, encryption, timeout, and order rejection with a numeric code and symbolic name. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Rust reference

`GodarkClient::builder()` and `GodarkRestClient::builder()` then `build()`. Builder methods: `environment`, `api_key`, `api_key_id`, `api_secret`, `passphrase`, `base_url` or `rest_base_url`, `account`, `hpke_static_public_key_hex`, `symbol`, and for the socket `transport`, `auto_reconnect`, `place_order_terminal_timeout`.

`GodarkConfig` fields: `auth_token`, `base_url`, `auto_reconnect`, `symbol_map`, `transport`, `account`, `hpke_static_public_key_hex`.

`TransportConfig`: `tls_skip_verify`, `extra_headers`, `connect_timeout`, `command_timeout`, `stale_timeout`, `heartbeat_interval`, `missed_heartbeat_limit`.

Socket methods return `Result<_, GodarkError>`: `connect`, `disconnect`, `logout`, `place_order`, `place_order_with_options`, `cancel_order`, `modify_order`, `update_leverage`, `cancel_all_orders`, `close_all`, `reverse_position`, `amend_tpsl`, `cancel_tpsl`, `mass_quote`, `batch_cancel`, `batch_modify`, `subscribe`, `unsubscribe`.

`take_*_receiver` yields a one-shot channel for orders, positions, open orders, health, balance, funding, account margin, leverage, errors, and reconnect.

REST adds `get_order`, `get_order_by_client_id`, `cancel_order_by_client_id`, `get_leverage`, `get_open_orders`, `get_positions`, `get_account`, `get_funding_rates`, `get_open_interest`, `get_volume`, `get_me` (session token), `await_terminal_status`.

`GodarkError` variants: `Authentication`, `Session`, `Order`, `Connection`, `Encryption`, `Timeout`, `Config`, `InvalidInput`, `WebSocket`, `Proto`.

`MarketDataClient::new(base_url)` subscribes to the order book, trades, or a public channel and emits JSON values.

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/javascript/

# JavaScript / TypeScript SDK

Encrypted JavaScript and TypeScript client for the GoDark API. Package name: **`@godark/sdk`**.

**Requirements:** Node.js 18+  
**Status:** Beta — clone the public examples repo to get started.

## Get the SDK

Clone [gdx-js-sdk-examples](https://github.com/gq-godark/gdx-js-sdk-examples). The repo vendors `@godark/sdk` under `sdk/` so no private npm registry is required:

```bash
git clone https://github.com/gq-godark/gdx-js-sdk-examples.git
cd gdx-js-sdk-examples
cp .env.example .env
# set GODARK_API_KEY_ID, GODARK_API_SECRET, GODARK_PASSPHRASE

npm install
npm run quickstart
npm run full-trader
```

You can also point an LLM / coding agent at the cloned repo and ask it to build a strategy using your credentials in `.env`. See the repo README for full setup, examples, and packaging details.

Public npm release is not yet available; until then this repo is the supported distribution.

## Quickstart

Set credentials, then place a limit order over encrypted WebSocket (`GodarkClient`). Subscribe to `orders` before placing so book confirmation can wait on private updates. Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```typescript
import { Environment, GodarkClient } from "@godark/sdk";

const SYMBOL = "BTC-USDC-PERP";

async function main(): Promise<void> {
  const edge = process.env.GODARK_EDGE_URL?.trim();
  const client = new GodarkClient({
    apiKeyId: process.env.GODARK_API_KEY_ID!,
    apiSecret: process.env.GODARK_API_SECRET!,
    passphrase: process.env.GODARK_PASSPHRASE!,
    environment: Environment.the configured host,
    ...(edge ? { baseUrl: edge } : {}),
  });

  await client.connect();
  await client.subscribe(["orders"]);

  const ack = await client.placeOrder({
    symbol: SYMBOL,
    side: "SELL",
    orderType: "LIMIT",
    price: "68000", // decimal string; within ~10% of oracle
    quantity: "0.01",
  });
  console.log("placed", ack.orderId);

  await new Promise((r) => setTimeout(r, 500));
  const cancel = await client.cancelOrder(ack.orderId, SYMBOL);
  console.log("cancelled", cancel.orderId);

  await client.disconnect();
}

main().catch(console.error);
```

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) and [Place Order](https://docs.godarkdex.com/docs/place-order) for request fields.

## Clients

| Class | Description |
| --- | --- |
| `GodarkClient` | WebSocket trading + order/position streams on `/ws/v1` |
| `GodarkRestClient` | Bearer-authenticated REST trading, order lookup, leverage, account/position snapshots, and public-market queries; trading bodies use one-shot HPKE |
| `MarketDataClient` | Public market snapshots on `/ws/v1` by default; set `GODARK_MARKET_DATA_USE_GOMARKET=1` or `GODARK_MARKET_DATA_WS_URL` to opt in to `/ws/gomarket` order-book feeds |

The package ships ESM, CJS, and TypeScript declarations (`dist/index.js`, `dist/index.d.ts`).

`GodarkRestClient` places / cancels / modifies with bearer + one-shot HPKE. `GodarkClient` uses a sealed HPKE WebSocket session for the same ops. Server-side client-order-id registration follows a WebSocket place: when `GodarkClient.placeOrder` sets `clientOrderId`, the SDK immediately POSTs `/api/v1/orders/_register_coid` with `client_order_id`, decimal `order_id`, and `correlation_id` (the same non-zero u128 sent in the place header, as a decimal string). A failed register is not success, and an in-memory map is not a substitute for that HTTP 200. REST place cannot register the id on this edge — `forward_encrypted_order` does not arm the place correlation — so `GodarkRestClient.placeOrder` does not call `_register_coid`. `getOrder` turns the Zone A encrypted pointer into a decrypted `status` from the open-orders snapshot, order history, or a cancel this client just sent. `GTD` `expiryTime` is unix seconds or milliseconds; the SDK scales it to nanoseconds. Plaintext `account_update` feeds `onBalanceUpdate` and `onMarginAlert`. Plaintext `points_update` feeds `onSettlementUpdate`. An unknown channel rejects `subscribe()` through `onError` instead of waiting out the command timeout. Public `funding_rate` snapshots that arrive as a `subscribe` reply are delivered to `onFundingRateUpdate`.

Public place / modify / mass-quote / batch-modify / TP-SL **prices, sizes, quote notional, min fill, trigger, take-profit, and stop-loss are decimal strings only** (for example `"68000"`, `"0.01"`). Numbers and floats are rejected. The SDK validates each value against the instrument’s `price_decimals` / `quantity_decimals` from `GET /api/v1/instruments` before sealing (`PlaceOrderInput.price` field 23, `quantity` field 24).

`Environment.the configured host` is the hosted default and `Environment.the configured host` selects the configured host. JavaScript accepts `ws(s)` or `http(s)` edge URLs, rewrites `http` → `ws` and `https` → `wss`, upgrades a trailing `/ws`, and otherwise appends `/ws/v1`. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

## `GodarkClient` methods

| Method | Docs reference |
| --- | --- |
| `connect()` / `disconnect()` | [Authentication](https://docs.godarkdex.com/docs/authentication), [Encryption](https://docs.godarkdex.com/docs/encryption) |
| `subscribe(...)` | [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `placeOrder(...)` | [Place Order](https://docs.godarkdex.com/docs/place-order), [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `cancelOrder(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `modifyOrder(...)` | [Modify Order](https://docs.godarkdex.com/docs/modify-order) |
| `massQuote(...)` | [Mass Quote](https://docs.godarkdex.com/docs/mass-quote) |
| `batchCancel(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| Order update callbacks | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) |
| Position update callbacks | [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) |

## Types and errors

Exported types include `Environment`, `OrderAck`, `OrderUpdate`, `PositionUpdate`, `Side`, `OrderType`, `TimeInForce`, and typed error classes (`AuthenticationError`, `SessionError`, `OrderError`, and similar).

The HPKE login `conn_id` is represented as a JavaScript `bigint` because it is an unsigned 64-bit wire value.

Environment variables: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env`. Quickstart snippets use the canonical `GODARK_*` names.

## Bundled examples

Runnable samples in the examples repo include `quickstart.ts` (connect → subscribe → place → cancel) and `full-trader-example.ts` (modify, mass quote, batch cancel) — `npm run quickstart`, `npm run full-trader`.

## See also

- [SDKs overview](https://docs.godarkdex.com/docs/sdks)
- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access)
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli)

---

## Shared trading fields

Prices, sizes, quote notional, trigger, take-profit, and stop-loss are decimal strings.

`Place` options (names follow each language): `reduce_only`, `post_only`, `stp_mode` (`UNSPECIFIED`, `CANCEL_RESTING`, `CANCEL_AGGRESSOR`, `CANCEL_BOTH`), `quote_notional`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `client_order_id`.

`confirmation`: `ack` returns on the sequencer acknowledgement. `book` waits for a terminal private order update until the place timeout.

Time in force: `GTC`, `IOC`, `FOK`, `GTD`. Order types: `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT`. Side: `BUY`, `SELL`.

Mass quote: 1 to 20 legs. Each leg has `side`, `price`, `quantity`, optional `cancel_order_id`, `time_in_force`, `expiry_time`. `post_only` omitted uses the venue default.

Batch modify legs: `order_id` plus at least one of `new_price`, `new_quantity`.

WebSocket implements cancel-all, close-all, reverse, and TP/SL amend or cancel. REST implements one-shot encrypted place, cancel, modify, mass quote, batch cancel, batch modify, plus snapshots. REST does not implement cancel-all, close-all, reverse, or TP/SL amend.

A WebSocket place that sets `client_order_id` registers it after the ack. REST leaves that id unregistered.

Errors: authentication, session, connection, encryption, timeout, and order rejection with a numeric code and symbolic name. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## JavaScript reference

`new GodarkClient(opts)` and `new GodarkRestClient(opts)`. `opts` accepts `apiKey` or `apiKeyId` + `apiSecret` + `passphrase`, `environment`, `baseUrl` or `restBaseUrl`, `account`, `symbolMap`, `hpkeStaticPublicKeyHex`, and for the socket client `autoReconnect`, `transportOptions`, `streamBufferSize`, `placeOrderTerminalTimeoutMs`, `onError`.

Socket methods return promises: `connect`, `disconnect`, `logout`, `placeOrder`, `cancelOrder`, `modifyOrder`, `updateLeverage`, `cancelAllOrders`, `closeAll`, `reversePosition`, `amendTpsl`, `cancelTpsl`, `massQuote`, `batchCancel`, `batchModify`, `subscribe`, `unsubscribe`.

Streams: `onOrderUpdate`, `onPositionUpdate`, `onPositionsSnapshot`, `onOpenOrdersSnapshot`, `onSystemHealth`, `onBalanceUpdate`, `onMarginAlert`, `onFundingRateUpdate`, `onSettlementUpdate`, `onLeverageSettings`, `onReconnect`, `onError`, plus matching async iterators.

REST: `getOpenOrders`, `getPositions`, `getAccount`, `getLeverage`, `getOrder`, `getOrderByClientOrderId`, `getFundingRates`, `getOpenInterest`, `getVolume`, `placeOrder`, `cancelOrder`, `cancelOrderByClientId`, `modifyOrder`, `updateLeverage`, `massQuote`, `batchCancel`, `batchModify`, `awaitTerminalStatus`.

`MarketDataClient`: `subscribeOrderbook` and `subscribeTrades` on the market-data socket; `subscribePublicChannel` for `volume`, `open_interest`, `funding_rate`.

Exported response types include `OrderAck`, `OrderUpdate`, `CountAck`, `TpslAck`, `MassQuoteAck`, `BatchCancelAck`, `BatchModifyAck`, `PositionsSnapshot`, `OpenOrdersSnapshot`, `AccountMarginUpdate`, `LeverageSettings`, `BalanceUpdate`.

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/cpp/

# C++ SDK

Encrypted C++ client for the GoDark API. Headers under **`godark/`**.

**Requirements:** Linux x86_64, C++20 (GCC ≥ 13 recommended), CMake ≥ 3.25,
and OpenSSL 3.3+ with HPKE headers for source builds. The examples bundle
vendors the SDK archive and headers, but the consuming process still needs
compatible OpenSSL runtime libraries.
**Status:** Beta — clone the public examples repo to get started.

## Get the SDK

Clone [gdx-cpp-sdk-examples](https://github.com/gq-godark/gdx-cpp-sdk-examples). The repo vendors a prebuilt `libgodark.a` plus headers under `sdk/` so no private package registry is required:

```bash
git clone https://github.com/gq-godark/gdx-cpp-sdk-examples.git
cd gdx-cpp-sdk-examples
cp .env.example .env
# set GODARK_API_KEY_ID, GODARK_API_SECRET, GODARK_PASSPHRASE

cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
./build/examples/quickstart
```

You can also point an LLM / coding agent at the cloned repo and ask it to build a strategy using your credentials in `.env`. See the repo README for system dependencies, examples, and packaging details.

Public Conan/vcpkg packages are not yet available; until then this repo is the supported distribution.

## Quickstart

Set credentials, then place a limit order over encrypted WebSocket (`GodarkClient`). Subscribe to `orders` before placing so book confirmation can wait on private updates. Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```cpp
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <thread>

#include <godark/godark.hpp>

int main() {
    godark::ClientConfig config;
    config.api_key_id = std::getenv("GODARK_API_KEY_ID");
    config.api_secret = std::getenv("GODARK_API_SECRET");
    config.passphrase = std::getenv("GODARK_PASSPHRASE");
    config.environment = godark::Environment::the configured host;
    if (const char* edge = std::getenv("GODARK_EDGE_URL"); edge && edge[0] != '\0') {
        config.base_url = edge;
    }

    godark::GodarkClient client(config);
    client.connect();
    client.subscribe({"orders"});

    const std::string symbol = "BTC-USDC-PERP";
    auto ack = client.place_order(
        symbol,
        godark::Side::SELL,
        godark::OrderType::LIMIT,
        "0.01",
        "68000");  // within ~10% of oracle
    std::cout << "placed " << ack.order_id << "\n";

    std::this_thread::sleep_for(std::chrono::milliseconds(500));
    auto cancel = client.cancel_order(ack.order_id, symbol);
    std::cout << "cancelled " << cancel.order_id << "\n";

    client.disconnect();
    return 0;
}
```

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) and [Place Order](https://docs.godarkdex.com/docs/place-order) for request fields.

## Clients

| Type | Header | Description |
| --- | --- | --- |
| `GodarkClient` | `godark/client.hpp` | WebSocket trading + order/position streams on `/ws/v1` |
| `GodarkRestClient` | `godark/rest_client.hpp` | Bearer-authenticated REST trading, order lookup, leverage, account/position snapshots, mass quote / batch cancel / batch modify, and public-market queries; trading bodies use one-shot HPKE |
| `MarketDataClient` | `godark/market_data.hpp` | Public market snapshots on `/ws/v1` by default; use the market-data URL override or GoMarket opt-in setting for `/ws/gomarket` order-book feeds |

Configure via `ClientConfig`: `api_key_id`, `api_secret`, `passphrase`, `environment`, optional `base_url`. With that key triple, both clients mint `POST /api/v1/auth/token` (`client_credentials`) first. WebSocket `login` uses the returned `access_token` — the secret is never sent on the socket. A legacy opaque `api_key` (for example a custom host `test-key-*`) is still sent as-is for login. `GodarkRestClient` places / cancels / modifies with bearer + one-shot HPKE. `GodarkClient` uses a sealed HPKE WebSocket session for the same ops.

Public place / modify / mass-quote / batch-modify / TP-SL APIs take human **decimal strings** for prices and sizes (for example `"0.01"`, `std::optional<std::string>{"68000"}`), validated against instrument `price_decimals` / `quantity_decimals` from `GET /api/v1/instruments`. There are no `double` / `float` / integer overloads — pass string literals (or env strings) at the API boundary. The same string form is sealed on the wire (`PlaceOrderInput.price` field 23, `quantity` field 24, and the same for modify / mass-quote / triggers / TP-SL / `quote_notional` / `min_fill_size`). WebSocket Place still accepts `aon`, `min_fill_size`, and `expiry_time`.

`Environment::the configured host` is the hosted default and `Environment::the configured host` selects the configured host. C++ expects a `ws://` or `wss://` edge URL, upgrades a trailing `/ws`, and otherwise appends `/ws/v1`. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

`subscribe` and `unsubscribe` wait for each channel ack and throw `ConnectionError` immediately when the edge rejects an unknown channel. `get_order` and `get_order_by_client_id` fill `status` from the decrypted open-order book, a terminal ack, or order history when the edge returns an encrypted pointer or `403`/`404`. After a successful WebSocket place, a non-empty `client_order_id` is registered with `POST /api/v1/orders/_register_coid` using that place's header correlation id as a decimal u128. The call is not retried and a 400 is returned to the caller. The local id map is written only after HTTP 200. REST place does not register a client order id: the edge arms place correlations only on the WebSocket path. `get_order_by_client_id` reads the edge index. The REST client refreshes an access token that is near expiry or rejected as invalid, then retries the request once.

## `GodarkClient` methods

| Method | Docs reference |
| --- | --- |
| `connect()` / `disconnect()` | [Authentication](https://docs.godarkdex.com/docs/authentication), [Encryption](https://docs.godarkdex.com/docs/encryption) |
| `subscribe(...)` | [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `place_order(...)` | [Place Order](https://docs.godarkdex.com/docs/place-order), [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `cancel_order(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `modify_order(...)` | [Modify Order](https://docs.godarkdex.com/docs/modify-order) |
| `mass_quote(...)` | [Mass Quote](https://docs.godarkdex.com/docs/mass-quote) |
| `batch_cancel(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `on_order_update` | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) |
| `on_position_update` | [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) |

## Types and errors

Headers under `godark/`: `Environment`, `Side`, `OrderType`, `TimeInForce`, `OrderStatus`, `OrderAck`, `OrderUpdate`, `PositionUpdate`. Errors: `AuthenticationError`, `SessionError`, `OrderError`, `EncryptionError`, `TimeoutError`, `ConnectionError`.

The HPKE login `conn_id` is an unsigned 64-bit integer (`std::uint64_t`).

Environment variables: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env`. Quickstart snippets use the canonical `GODARK_*` names.

## Bundled examples

Runnable samples in the examples repo: `quickstart` (connect → subscribe → place → cancel) and `full_trader_example` (modify, mass quote, batch cancel) — `./build/examples/quickstart`, `./build/examples/full_trader_example`.

## See also

- [SDKs overview](https://docs.godarkdex.com/docs/sdks)
- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access)
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli)

---

## Shared trading fields

Prices, sizes, quote notional, trigger, take-profit, and stop-loss are decimal strings.

`Place` options (names follow each language): `reduce_only`, `post_only`, `stp_mode` (`UNSPECIFIED`, `CANCEL_RESTING`, `CANCEL_AGGRESSOR`, `CANCEL_BOTH`), `quote_notional`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `client_order_id`.

`confirmation`: `ack` returns on the sequencer acknowledgement. `book` waits for a terminal private order update until the place timeout.

Time in force: `GTC`, `IOC`, `FOK`, `GTD`. Order types: `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT`. Side: `BUY`, `SELL`.

Mass quote: 1 to 20 legs. Each leg has `side`, `price`, `quantity`, optional `cancel_order_id`, `time_in_force`, `expiry_time`. `post_only` omitted uses the venue default.

Batch modify legs: `order_id` plus at least one of `new_price`, `new_quantity`.

WebSocket implements cancel-all, close-all, reverse, and TP/SL amend or cancel. REST implements one-shot encrypted place, cancel, modify, mass quote, batch cancel, batch modify, plus snapshots. REST does not implement cancel-all, close-all, reverse, or TP/SL amend.

A WebSocket place that sets `client_order_id` registers it after the ack. REST leaves that id unregistered.

Errors: authentication, session, connection, encryption, timeout, and order rejection with a numeric code and symbolic name. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## C++ reference

`GodarkClient(ClientConfig)` and `GodarkRestClient(Config)`. Config fields: `api_key_id`, `api_secret`, `passphrase`, `api_key`, `environment`, `base_url` or `rest_base_url`, `account`, `hpke_static_public_key_hex`, `auto_reconnect`, `stream_buffer_size`, `transport`, `symbol_map`.

`TransportConfig`: `tls_skip_verify`, `extra_headers`, timeouts, `heartbeat_interval_sec`, `stale_timeout_sec`, `missed_heartbeat_limit`, `use_docs_wire`.

`PlaceOrderOptions`: `reduce_only`, `post_only`, `stp_mode`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `quote_notional`.

Socket: `connect`, `disconnect`, `logout`, `place_order`, `cancel_order`, `modify_order`, `mass_quote`, `update_leverage`, `cancel_all_orders`, `close_all`, `reverse_position`, `amend_tpsl`, `cancel_tpsl`, `batch_cancel`, `batch_modify`, `subscribe`, `unsubscribe`, plus `try_recv_*` and `on_*` callbacks for the same streams as the other SDKs except account margin.

REST: snapshots, leverage get and set, order lookup, cancel by client id, `get_me`, `get_balance`, funding, open interest, volume, mass quote, and batch commands. There is no socket cancel-by-client-id.

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/go/

# Go SDK

Encrypted Go client for the GoDark API. Module: **`github.com/gq-godark/gdx-go-sdk`** (import as `godark`).

**Requirements:** Go 1.22+  
**Status:** Beta — clone the public examples repo to get started.

## Get the SDK

Clone [gdx-go-sdk-examples](https://github.com/gq-godark/gdx-go-sdk-examples). The repo vendors the SDK under `sdk/` (`replace` in `go.mod`) so no private module proxy is required:

```bash
git clone https://github.com/gq-godark/gdx-go-sdk-examples.git
cd gdx-go-sdk-examples
cp .env.example .env
# set GODARK_API_KEY_ID, GODARK_API_SECRET, GODARK_PASSPHRASE

go build ./examples/...
go run ./examples/quickstart
go run ./examples/full_trader_example
```

You can also point an LLM / coding agent at the cloned repo and ask it to build a strategy using your credentials in `.env`. See the repo README for full setup, examples, and packaging details.

Public module proxy release is not yet available; until then this repo is the supported distribution.

## Quickstart

Set credentials, then place a limit order over encrypted WebSocket (`godark.NewClient`). Subscribe to `orders` before placing so book confirmation can wait on private updates. Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```go
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/gq-godark/gdx-go-sdk"
)

func main() {
	client, err := godark.NewClient(godark.ClientConfig{
		APIKeyID:    os.Getenv("GODARK_API_KEY_ID"),
		APISecret:   os.Getenv("GODARK_API_SECRET"),
		Passphrase:  os.Getenv("GODARK_PASSPHRASE"),
		Environment: godark.the default environment preset,
		BaseURL:     os.Getenv("GODARK_EDGE_URL"), // empty => the configured host preset
	})
	if err != nil {
		log.Fatal(err)
	}

	ctx := context.Background()
	if err := client.Connect(ctx); err != nil {
		log.Fatal(err)
	}
	defer func() { _ = client.Disconnect() }()

	if err := client.Subscribe(ctx, "orders"); err != nil {
		log.Fatal(err)
	}

	ack, err := client.PlaceOrder(ctx, godark.PlaceOrderRequest{
		Symbol:    "BTC-USDC-PERP",
		Side:      godark.SideSell,
		OrderType: godark.OrderTypeLimit,
		Price:     "68000", // decimal string; within ~10% of oracle
		Quantity:  "0.01",
	})
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("placed %s\n", ack.OrderID)

	time.Sleep(500 * time.Millisecond)

	cancel, err := client.CancelOrder(ctx, ack.OrderID, "BTC-USDC-PERP")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("cancelled %s\n", cancel.OrderID)
}
```

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) and [Place Order](https://docs.godarkdex.com/docs/place-order) for request fields.

## Clients

| Type | Description |
| --- | --- |
| `GodarkClient` (`NewClient`) | WebSocket trading + order/position streams on `/ws/v1` |
| `GodarkRestClient` (`NewRestClient`) | Bearer-authenticated REST trading, order lookup, leverage, account/position snapshots, and public-market queries; trading bodies use one-shot HPKE |
| `MarketDataClient` (`NewMarketDataClient`) | Public market snapshots on `/ws/v1` by default; set `GODARK_MARKET_DATA_USE_GOMARKET=1` or `GODARK_MARKET_DATA_WS_URL` to opt in to `/ws/gomarket` order-book feeds |

Construct with `godark.NewClient(cfg)`. With `APIKeyID` + `APISecret` +
`Passphrase`, `Connect` mints `POST /api/v1/auth/token` (`client_credentials`)
and logs in with the returned `access_token` (the raw key triple is never sent
on the socket). Legacy `APIKey` is still sent as-is for local `test-key-*`.
`NewRestClient` / `GodarkRestClient` place / cancel / modify with bearer +
one-shot HPKE. `GodarkClient` uses a sealed HPKE WebSocket session for the same
ops. WebSocket `PlaceOrder` with `ClientOrderID` registers that id immediately
after a successful place, sending that place's header `correlation_id` as a
non-zero decimal string. The edge stores the mapping only when
`POST /api/v1/orders/_register_coid` returns HTTP 200. A 400 (including
`unknown place correlation`) is returned with the order ack and is not cached.
REST `PlaceOrder` does not register client order ids: this edge arms place
correlation only for WebSocket place, so a REST forward cannot complete
`_register_coid`. Passing `ClientOrderID` to REST `PlaceOrder` returns an error
and does not place.

Public place/modify/mass-quote/batch-modify/TP-SL prices and sizes are
**decimal strings only** (for example `"68000"`, `"0.01"`), including
`QuoteNotional`, min fill, and trigger — typed as `string` / `*string`.
`float64` / int inputs are not accepted on the trading API; format locally
with `strconv` / `math/big` / shopspring/decimal if needed. The SDK
normalizes each string against the instrument's `price_decimals` /
`quantity_decimals` from `GET /api/v1/instruments` and does not convert from
`float64` on the trading path (`PlaceOrderInput.price` field 23, `quantity`
field 24; modify and related commands likewise).

`the default environment preset` is the hosted default and `an alternate environment preset` selects the configured host. The trading client's `EdgeURL` normalization upgrades a trailing `/ws` and otherwise appends `/ws/v1`; pass a WebSocket URL. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

## `GodarkClient` methods

| Method | Docs reference |
| --- | --- |
| `Connect(ctx)` / `Disconnect()` | [Authentication](https://docs.godarkdex.com/docs/authentication), [Encryption](https://docs.godarkdex.com/docs/encryption) |
| `Subscribe(ctx, ...)` | [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `PlaceOrder(ctx, req)` | [Place Order](https://docs.godarkdex.com/docs/place-order), [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `CancelOrder(ctx, orderID, symbol)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `ModifyOrder(ctx, ...)` | [Modify Order](https://docs.godarkdex.com/docs/modify-order) |
| `MassQuote(ctx, ...)` | [Mass Quote](https://docs.godarkdex.com/docs/mass-quote) |
| `BatchCancel(ctx, ...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `OrderUpdates()` | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) |
| `PositionUpdates()` | [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) |

Callbacks (`OnOrderUpdate`, etc.) run on the WebSocket receive goroutine — keep them fast or hand off to your own queue. Automatic reconnect and resubscribe are enabled by default; set `ClientConfig.DisableAutoReconnect` (or `MarketDataConfig.DisableAutoReconnect`) to disable them.

## Types and errors

Exported enums: `Environment`, `Side`, `OrderType`, `TimeInForce`, `OrderStatus`, and related request/ack types.

Error types (use `errors.As`): `AuthenticationError`, `SessionError`, `OrderError`, `EncryptionError`, `ConnectionError`, `TimeoutError`. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

The HPKE login `conn_id` is `uint64`.

Environment variables: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env`. Quickstart snippets use the canonical `GODARK_*` names.

## Bundled examples

Runnable under `examples/` in the examples repo: `quickstart` (connect → subscribe → place → cancel) and `full_trader_example` (modify, mass quote, batch cancel).

```bash
go run ./examples/quickstart
```

## See also

- [SDKs overview](https://docs.godarkdex.com/docs/sdks)
- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access)
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli)

---

## Shared trading fields

Prices, sizes, quote notional, trigger, take-profit, and stop-loss are decimal strings.

`Place` options (names follow each language): `reduce_only`, `post_only`, `stp_mode` (`UNSPECIFIED`, `CANCEL_RESTING`, `CANCEL_AGGRESSOR`, `CANCEL_BOTH`), `quote_notional`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `client_order_id`.

`confirmation`: `ack` returns on the sequencer acknowledgement. `book` waits for a terminal private order update until the place timeout.

Time in force: `GTC`, `IOC`, `FOK`, `GTD`. Order types: `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT`. Side: `BUY`, `SELL`.

Mass quote: 1 to 20 legs. Each leg has `side`, `price`, `quantity`, optional `cancel_order_id`, `time_in_force`, `expiry_time`. `post_only` omitted uses the venue default.

Batch modify legs: `order_id` plus at least one of `new_price`, `new_quantity`.

WebSocket implements cancel-all, close-all, reverse, and TP/SL amend or cancel. REST implements one-shot encrypted place, cancel, modify, mass quote, batch cancel, batch modify, plus snapshots. REST does not implement cancel-all, close-all, reverse, or TP/SL amend.

A WebSocket place that sets `client_order_id` registers it after the ack. REST leaves that id unregistered.

Errors: authentication, session, connection, encryption, timeout, and order rejection with a numeric code and symbolic name. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Go reference

`NewClient`, `NewRestClient`, and `NewMarketDataClient` return `(*Client, error)`. Methods take `context.Context`.

`ClientConfig`: `APIKey`, `APIKeyID`, `APISecret`, `Passphrase`, `Environment`, `BaseURL`, `Account`, `HpkeStaticPublicKeyHex`, `SymbolMap`, `Transport`, `DisableAutoReconnect`, `HTTPClient`, `StreamBufferSize`, `PlaceOrderTerminalTimeout`.

`PlaceOrderRequest`: `Symbol`, `Side`, `OrderType`, `Quantity`, `Price`, `TimeInForce`, `AON`, `MinFillSize`, `ExpiryTime`, `Options`, `Confirmation`, `ClientOrderID`.

`PlaceOrderOptions`: `ReduceOnly`, `PostOnly`, `StpMode`, `PegOffsetBps`, `TriggerPrice`, `TakeProfitPrice`, `StopLossPrice`, `SlippageBps`, `QuoteNotional`.

Socket: `Connect`, `Disconnect`, `PlaceOrder`, `CancelOrder`, `ModifyOrder`, `CancelAllOrders`, `CloseAll`, `ReversePosition`, `AmendTpsl`, `CancelTpsl`, `Subscribe`, `Unsubscribe`, `MassQuote`, `UpdateLeverage`, `BatchCancel`, `BatchModify`. Channels: orders, positions, snapshots, health, balance, margin alerts, funding, settlement, leverage, open orders. Setters cover those events plus error, disconnect, and reconnect.

REST `PlaceOrder` returns an error if a client order id is set. REST adds `GetOrder`, `GetOrderByClientID`, `GetMe`, `GetBalance`, `GetLeverage`, `GetFundingRates`, `GetOpenInterest`, `GetVolume`, `GetTime`, `GetInstruments`, snapshots, mass quote, batch commands, `UpdateLeverage`, and `AwaitTerminalStatus`.

Error values: `AuthenticationError`, `SessionError`, `OrderError`, `ConnectionError`, `EncryptionError`, `TimeoutError`. Catalogs: `OrderErrorCodes`, `WsAdmitErrorCodes`.

================================================================================
Source: https://docs.godarkdex.com/docs/sdks/java/

# Java SDK

Encrypted Java client for the GoDark API. Distributed as a shaded **`godark-*-all.jar`** (not published to Maven Central yet).

**Requirements:** JDK 17+  
**Status:** Beta — clone the public examples repo to get started.

## Get the SDK

Clone [gdx-java-sdk-examples](https://github.com/gq-godark/gdx-java-sdk-examples). The repo vendors a shaded `godark-*-all.jar` under `sdk/lib/` so no private Maven registry is required:

```bash
git clone https://github.com/gq-godark/gdx-java-sdk-examples.git
cd gdx-java-sdk-examples
cp examples/.env.example examples/.env
# set GODARK_API_KEY_ID, GODARK_API_SECRET, GODARK_PASSPHRASE

cd examples
./gradlew --no-daemon runQuickstart
./gradlew --no-daemon runFullTraderExample
```

You can also point an LLM / coding agent at the cloned repo and ask it to build a strategy using your credentials in `examples/.env`. See the repo README for full setup, examples, and packaging details.

Public Maven Central release is not yet available; until then this repo is the supported distribution.

## Quickstart

Set credentials, then place a limit order over encrypted WebSocket (`GodarkClient`). Subscribe to `orders` before placing so book confirmation can wait on private updates. Limit prices must stay near the oracle or the venue rejects — see [Error Codes](https://docs.godarkdex.com/docs/error-codes).

```java
import godark.Environment;
import godark.GodarkClient;
import godark.Types;

public class Quickstart {
  public static void main(String[] args) throws Exception {
    GodarkClient.Builder b =
        GodarkClient.builder()
            .baseUrl(yourOrigin)
            .apiKeyId(System.getenv("GODARK_API_KEY_ID"))
            .apiSecret(System.getenv("GODARK_API_SECRET"))
            .passphrase(System.getenv("GODARK_PASSPHRASE"));
    String edge = System.getenv("GODARK_EDGE_URL");
    if (edge != null && !edge.isBlank()) {
      b.baseUrl(edge);
    }

    GodarkClient client = b.build();
    try {
      client.connect();
      client.subscribe("orders");
      Types.OrderAck ack =
          client.placeOrder(
              "BTC-USDC-PERP",
              "SELL",
              "LIMIT",
              "0.01",
              "68000", // within ~10% of oracle
              "GTC",
              false,
              null,
              null);
      System.out.println("placed " + ack.orderId());
      Thread.sleep(500);
      Types.OrderAck cancel = client.cancelOrder(ack.orderId(), "BTC-USDC-PERP");
      System.out.println("cancelled " + cancel.orderId());
    } finally {
      client.disconnect();
    }
  }
}
```

See [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) and [Place Order](https://docs.godarkdex.com/docs/place-order) for request fields.

## Clients

| Class | Description |
| --- | --- |
| `GodarkClient` | WebSocket trading + order/position streams on `/ws/v1` |
| `GodarkRestClient` | Bearer-authenticated REST trading, order lookup, leverage, account/position snapshots, and public-market queries; trading bodies use one-shot HPKE |
| `MarketDataClient` | Public market snapshots on `/ws/v1` by default; set `GODARK_MARKET_DATA_USE_GOMARKET=1` or `GODARK_MARKET_DATA_WS_URL` to opt in to `/ws/gomarket` order-book feeds |

Build `GodarkClient` with `GodarkClient.builder()`: `.apiKeyId()`, `.apiSecret()`, `.passphrase()`, `.environment()`. With a key id + secret + passphrase, `connect()` mints `POST /api/v1/auth/token` (`client_credentials`) and logs in with the returned `access_token` — the raw key triple is never sent on the socket. Legacy opaque `apiKey` is still sent as-is for local `test-key-*`. `GodarkRestClient` places / cancels / modifies with bearer + one-shot HPKE. `GodarkClient` uses a sealed HPKE WebSocket session for the same ops.

Public place/modify/mass-quote/batch-modify/TP-SL prices and sizes are **decimal strings only** — numbers (`double` / `Double` / `long` sizing) are **not** accepted. The SDK normalizes validated strings to each instrument’s `price_decimals` / `quantity_decimals` (from `GET /api/v1/instruments`) on the sealed protobuf wire (`PlaceOrderInput.price` field 23, `quantity` field 24) via `Decimals.normalizeDecimal`.

`the default environment preset` is the hosted default and `an alternate environment preset` selects the configured host. Java accepts `ws(s)` or `http(s)` edge URLs, rewrites HTTP schemes for WebSocket use, upgrades a trailing `/ws`, and otherwise appends `/ws/v1`. See [Base URLs](https://docs.godarkdex.com/docs/base-urls).

## `GodarkClient` methods

| Method | Docs reference |
| --- | --- |
| `connect()` / `disconnect()` | [Authentication](https://docs.godarkdex.com/docs/authentication), [Encryption](https://docs.godarkdex.com/docs/encryption) |
| `subscribe(...)` | [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `placeOrder(...)` | [Place Order](https://docs.godarkdex.com/docs/place-order), [WebSocket Trading](https://docs.godarkdex.com/docs/ws-trading) |
| `cancelOrder(orderId, symbol)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| `modifyOrder(...)` | [Modify Order](https://docs.godarkdex.com/docs/modify-order) |
| `massQuote(...)` | [Mass Quote](https://docs.godarkdex.com/docs/mass-quote) |
| `batchCancel(...)` | [Cancel Order](https://docs.godarkdex.com/docs/cancel-order) |
| Order update callbacks | [Orders Channel](https://docs.godarkdex.com/docs/order-updates) |
| Position update callbacks | [Positions Channel](https://docs.godarkdex.com/docs/ws-user-events) |

## Types and errors

Public API lives in the `godark` package: `Environment`, `Enums`, `Types`, `Proto`, and exception types (`GodarkException`, `SessionException`, `OrderRejectedException`, `EncryptionException`, etc.). See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

The protobuf `conn_id` is an unsigned 64-bit wire value represented by Java `long`.

Environment variables: OS `GODARK_*`, then OS `GDX_*`, then `.env` `GODARK_*`, then `.env` `GDX_*`. The process environment always wins over `.env`. Gradle samples load `examples/.env` only for keys not already exported. The snippet uses `System.getenv` with canonical `GODARK_*` names; `runQuickstart` also reads `examples/.env`.

## Bundled examples

Gradle tasks under the `examples` group in the examples repo:

| Task | Description |
| --- | --- |
| `runQuickstart` | Connect, subscribe, place, cancel |
| `runFullTraderExample` | Place / modify / cancel, mass-quote / batch-cancel |

```bash
./gradlew tasks --group=examples
./gradlew --no-daemon runQuickstart
```

## See also

- [SDKs overview](https://docs.godarkdex.com/docs/sdks)
- [Programmatic Access](https://docs.godarkdex.com/docs/programmatic-access)
- [Agent Access](https://docs.godarkdex.com/docs/agentic-cli)

---

## Shared trading fields

Prices, sizes, quote notional, trigger, take-profit, and stop-loss are decimal strings.

`Place` options (names follow each language): `reduce_only`, `post_only`, `stp_mode` (`UNSPECIFIED`, `CANCEL_RESTING`, `CANCEL_AGGRESSOR`, `CANCEL_BOTH`), `quote_notional`, `peg_offset_bps`, `trigger_price`, `take_profit_price`, `stop_loss_price`, `slippage_bps`, `client_order_id`.

`confirmation`: `ack` returns on the sequencer acknowledgement. `book` waits for a terminal private order update until the place timeout.

Time in force: `GTC`, `IOC`, `FOK`, `GTD`. Order types: `MARKET`, `LIMIT`, `PEG`, `STOP_MARKET`, `STOP_LIMIT`. Side: `BUY`, `SELL`.

Mass quote: 1 to 20 legs. Each leg has `side`, `price`, `quantity`, optional `cancel_order_id`, `time_in_force`, `expiry_time`. `post_only` omitted uses the venue default.

Batch modify legs: `order_id` plus at least one of `new_price`, `new_quantity`.

WebSocket implements cancel-all, close-all, reverse, and TP/SL amend or cancel. REST implements one-shot encrypted place, cancel, modify, mass quote, batch cancel, batch modify, plus snapshots. REST does not implement cancel-all, close-all, reverse, or TP/SL amend.

A WebSocket place that sets `client_order_id` registers it after the ack. REST leaves that id unregistered.

Errors: authentication, session, connection, encryption, timeout, and order rejection with a numeric code and symbolic name. See [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Java reference

`GodarkClient.Builder` and `GodarkRestClient.Builder`. Builder methods: `apiKey`, `apiKeyId`, `apiSecret`, `passphrase`, `baseUrl` or `restBaseUrl`, `environment`, `account`, `hpkeStaticPublicKeyHex`, `symbolMap`, `transport`, `autoReconnect`, `streamBufferSize`, `placeOrderTerminalTimeout`.

Checked `GodarkException` hierarchy: `AuthenticationException`, `SessionException`, `ConnectionException`, `EncryptionException`, `CommandTimeoutException`, `RestEnvelopeException`, `OrderRejectedException`.

Socket: `connect`, `logout`, `disconnect`, `placeOrder`, `getOrderByClientOrderId`, `cancelOrderByClientId`, `cancelOrder`, `modifyOrder`, `massQuote`, `updateLeverage`, `cancelAllOrders`, `closeAll`, `reversePosition`, `amendTpsl`, `cancelTpsl`, `batchCancel`, `batchModify`, `subscribe`, `unsubscribe`, `poll*Update`, and listener setters.

REST `placeOrder` rejects a non-blank client order id. REST provides snapshots, leverage, order lookup, funding, open interest, volume, mass quote, batch commands, and `awaitTerminalStatus`. It does not provide profile or balance reads.

`PlaceOrderOptions.defaults()` matches the shared field list. Side and order type on most calls are strings. STP uses the protobuf enum.

================================================================================
Source: https://docs.godarkdex.com/docs/agentic-cli/

# Agent Access

Give your coding agent the GoDark skill file as task guidance. The API and SDK documentation remain the source of truth; the skill directs the agent to the supported workflows and language-accurate official SDK APIs.

[skills.md](https://docs.godarkdex.com/skills.md)

![skills.md](https://docs.godarkdex.com/embeds/skills-md-viewer)

Create scoped the configured host API credentials first, then provide them through environment variables. The skill tells the agent to use an official SDK rather than inventing a raw protocol client; you remain responsible for credential handling, account permissions, and reviewing orders before execution.

================================================================================
Source: https://docs.godarkdex.com/docs/trade-flow/

# Trade Flow

What happens after you send an order — from accept to fill to settlement.

## Order lifecycle

| Step | What you see |
| --- | --- |
| **1. Submit** | Place, cancel, or modify through the app or an official SDK. Orders are encrypted in transit. |
| **2. Admit** | The venue authenticates you, applies rate limits, and accepts or rejects the order. A reject comes back with a reason. |
| **3. Match** | Accepted orders go to the off-chain matching engine. The book is a private CLOB with price–time priority. |
| **4. Ack** | You get an encrypted acknowledgment. Order lifecycle status uses `NEW`, `PARTIALLY_FILLED`, `FILLED`, `CANCELLED`, or `REJECTED`; an ACK update only means the sequencer recorded the request and validation is pending. |
| **5. Fills** | Partial or full fills arrive as encrypted order updates (`PARTIALLY_FILLED` or `FILLED`). Public market data stays aggregates — not the book. |
| **6. Balances** | Positions and buying power update on the GoDark ledger. **Fills do not move SPL.** |
| **7. Checkpoint** | The settlement service seals ledger heights and anchors compact checkpoints to the program-controlled vault on Solana. Checkpoint state is `pending`, `anchored`, or `confirmed`; this is not a public per-user fill tape. |

Margin checks run before an order can rest or trade. See [Margin & Liquidation](https://docs.godarkdex.com/docs/margin-and-liquidation).

================================================================================
Source: https://docs.godarkdex.com/docs/margin-and-liquidation/

# Margin & Liquidation

GoDark supports **isolated and cross margin**, selected per symbol on one collateral wallet. The sequencer evaluates four risk bands and, at the liquidation boundary, performs one full-leg vault takeover. There is no 10% / 30% / 60% partial-liquidation ladder.

This page describes how margin requirements, health tiers, and liquidation work. For fee tiers (Core → Apex), see [VIP Tiers](https://docs.godarkdex.com/docs/vip-tiers) — those are unrelated to margin health.

## Margin Modes

| Concept | Description |
| --- | --- |
| **Initial margin (IM)** | Collateral locked when a position opens: `⌈size × price / leverage⌉` |
| **Extra margin** | Optional additional collateral added to a position |
| **Equity** | IM + extra margin + unrealized PnL |
| **Maintenance margin** | Minimum equity required to keep the position open: `size × mark × maintenance_rate` |
| **Margin ratio** | `equity / maintenance_margin` — values at or below 100% trigger liquidation |

In **isolated** mode, loss is contained to the symbol's margin silo. In **cross** mode, positions share cross equity while isolated locks remain protected. Mode is per symbol and defaults to isolated. Switching requires that symbol to be flat with no resting orders; adjusting margin is isolated-only.

Default platform rates (overridable per instrument via [`GET /instruments`](https://docs.godarkdex.com/docs/get-instruments)):

| Rate | Default | Meaning |
| --- | --- | --- |
| Maintenance margin | 500 bps (5%) | Minimum equity as a fraction of notional at mark |
| Warning margin | 1,000 bps (10%) | Early warning band (internal classification) |

Per-instrument fields `initial_margin_ratio` and `maintenance_margin_ratio` on [`GET /instruments`](https://docs.godarkdex.com/docs/get-instruments) are authoritative for each market.

## Pre-Trade Risk Checks

Every order is risk-checked **before** it enters the book. A successful `POST /orders` response means all checks passed — not that the order has filled.

Checks include margin, position limits, liquidation lockout, and max leverage. Resting orders also reserve margin so `free_collateral` reflects working liquidity. Rejects use the trade ACK catalog — see [Error Codes](https://docs.godarkdex.com/docs/error-codes) and [Place Order — Pre-Trade Risk Validation](https://docs.godarkdex.com/docs/place-order#pre-trade-risk-validation).

Pre-trade checks **fail closed** on stale or missing oracle prices — orders are rejected rather than accepted without a valid mark.

## Margin Health Bands

The monitor classifies risk using margin ratio (equity ÷ maintenance requirement, where 10,000 bps = 100%).

| Tier | Margin ratio | User-visible action |
| --- | --- | --- |
| **Healthy** | > 150% | No action |
| **Warning** | > 120% to 150% | Margin warning |
| **Critical** | > 100% to 120% | Critical alert; same-side orders may be cancelled |
| **Liquidation** | ≤ 100% | Cancel resting orders, then full remaining leg takeover |

The web trading UI mirrors these bands in the margin health bar and tier banners. Tier names here are **margin health tiers**, not [VIP fee tiers](https://docs.godarkdex.com/docs/vip-tiers).

The takeover transfers the full remaining leg to the liquidation vault at bankruptcy pricing. It is deferred while resting-order cancellation is incomplete. Unrecoverable takeover failures can escalate to ADL.

## Liquidation Process

End-to-end flow:

1. **Monitor tick** — sequencer evaluates margin ratios for all open positions
2. **Band classification** — healthy, warning, critical, or liquidation
3. **Alerts** — margin alerts pushed to connected clients (web UI and programmatic subscribers)
4. **Order cancellation** — resting orders are cancelled before takeover
5. **Full takeover** — the remaining position leg transfers to the GoDark Liquidation Vault (GLV)
6. **Unwind** — GLV inventory is unwound through internal market-making strategies
7. **On-chain settlement** — collateral split settled on Solana (see [Settlement](https://docs.godarkdex.com/docs/settlement) and [Collateral Vault](https://docs.godarkdex.com/docs/collateral-vault))

On-chain liquidation settles **collateral** (ZK split from user remainder to GLV credit). Position sizing, tier logic, and tranche scheduling run off-chain in the sequencer.

Oracle mark prices (Pyth primary, Switchboard failover) drive PnL and liquidation math. Stale oracle data can delay or block pre-trade checks; the monitor uses the same mark feed for ongoing evaluation.

## Liquidation Price

Each open position may expose `liquidation_price`: the mark where equity equals maintenance margin **plus the taker fee charged to close**.

Returned by encrypted [`POST /api/v1/positions`](https://docs.godarkdex.com/docs/positions) snapshots and position subscriptions.

Approximate isolated formulas use maintenance rate `MMR`, liquidation taker fee `F`, and `BPS = 10_000`:

```
Long:  liq = (size × entry − collateral) × BPS / (size × (BPS − MMR − F))
Short: liq = (collateral + size × entry) × BPS / (size × (BPS + MMR + F))
```

Higher leverage means less initial collateral for the same size, so liquidation price sits closer to entry.

Cross liquidation is account-level: `cross_equity = collateral − isolated locks − isolated order holds + cross uPnL`, compared with total cross maintenance requirement. The engine selects cross positions worst-margin-ratio first. Cross liquidation cannot consume isolated silos, and isolated liquidation cannot consume the cross pool.

ADL is an escalation path. No live insurance-fund or socialized-loss claim is made here because those product surfaces are not currently verified.

## Programmatic Integration

Use an official SDK. Subscribe to position updates on `GodarkClient` and read the position object — do not scrape REST or raw WebSocket frames for this.

- [Python](https://docs.godarkdex.com/docs/sdks/python)
- [Rust](https://docs.godarkdex.com/docs/sdks/rust)
- [JavaScript / TypeScript](https://docs.godarkdex.com/docs/sdks/javascript)
- [C++](https://docs.godarkdex.com/docs/sdks/cpp)
- [Go](https://docs.godarkdex.com/docs/sdks/go)
- [Java](https://docs.godarkdex.com/docs/sdks/java)

`PositionUpdate` (name varies slightly by language) is the shape you watch:

| Field | Why it matters |
| --- | --- |
| `symbol`, `side`, `size` | What is open |
| `margin`, `leverage`, `mgn_mode` | Allocated margin, leverage, and isolated/cross mode |
| `unrealized_pnl` | Mark-to-market |
| `liquidation_price` | Where this position would liquidate |
| `update_reason` | Why the row changed (`fill`, `mark_price`, `liquidation`) |

Instrument limits you need for pre-trade checks live on the instrument object: `initial_margin_ratio`, `maintenance_margin_ratio`, `max_leverage`.

Order rejects: [Error Codes](https://docs.godarkdex.com/docs/error-codes).

## Related

- [Trade Flow](https://docs.godarkdex.com/docs/trade-flow) — order lifecycle
- [Positions](https://docs.godarkdex.com/docs/positions) — position snapshot API
- [Settlement](https://docs.godarkdex.com/docs/settlement) — batch settlement and oracle role
- [VIP Tiers](https://docs.godarkdex.com/docs/vip-tiers) — fee tiers (distinct from margin health tiers)

================================================================================
Source: https://docs.godarkdex.com/docs/settlement/

# Settlement

A fill is not a payout. Matching, the venue ledger, on-chain settlement, and withdrawal are four different events. Same idea as trade date vs clearing vs settlement vs cash out.

Matching (layer 1) does not wait on Solana. Withdrawal (layer 4) is authorized against checkpointed internal custody state and released by the program-controlled **collateral vault**.

## Four layers of finality

| Layer | What it means | What you may believe | What is not true yet |
| --- | --- | --- | --- |
| **1. Execution** | The fill is real. Positions and buying power update. | “I traded.” | SPL has not moved. You cannot take that PnL off-venue yet. |
| **2. Internal custody ledger** | The fill and resulting position, PnL, and collateral state are committed in GoDark's internal custody ledger. | “The venue has the trade.” | Solana has not necessarily received a checkpoint for the new ledger height. |
| **3. Checkpoint settlement** | A sealed ledger height is anchored to the checkpoint program and verified on Solana. | “This ledger period is checkpointed on-chain.” | The checkpoint is compact; it is not a public per-user trade or balance record. A withdrawal may still be awaiting release. |
| **4. Withdrawal** | An authorized withdrawal is checked against accepted checkpoint and custody state; the vault releases USDC. | “I can take funds.” | A request that has not passed those checks is not an available balance or a silent credit. |

Fills do not move SPL. Tokens move at deposit and withdraw. See [Collateral Vault](https://docs.godarkdex.com/docs/collateral-vault) and [Deposit Funds](https://docs.godarkdex.com/docs/deposit-funds).

## After a fill

You see the trade immediately (layers 1–2). The public chain sees compact checkpoint commitments and vault transactions (layer 3–4), not a per-user fill tape or a readable copy of the internal custody ledger.

================================================================================
Source: https://docs.godarkdex.com/docs/fee-structure/

# Fee Structure

GoDark uses a maker-taker model. Fees are tier-driven; read your assignment from [`GET /api/v1/tiers/status`](https://docs.godarkdex.com/docs/vip-tiers) and the published configuration from `GET /api/v1/tiers/config`.

## Tier Summary

| Attribute | Core | Select | Advanced | Prime | Apex |
| --- | --- | --- | --- | --- | --- |
| 30D Notional Volume | $0 | $1M | $10M | $50M | $250M |
| Maker Fee | 0.015% | 0.010% | 0.005% | 0.000% | -0.005% |
| Taker Fee | 0.055% | 0.050% | 0.040% | 0.030% | 0.025% |
| Min Notional | $25 | $50 | $75 | $90 | $100 |

Negative maker fees are rebates credited to the maker.

## Where to read fee values

| Data | Where to read it |
| --- | --- |
| Published schedule (this page) | The Core → Apex table above |
| **Your** current fees | [`GET /api/v1/tiers/status`](https://docs.godarkdex.com/docs/vip-tiers) |
| Instrument-default fees | [`GET /instruments`](https://docs.godarkdex.com/docs/get-instruments) (tier-0 defaults only) |

Tier configuration is stored in basis points where 1 bp = 0.01%. The schedule above is sourced from migration `040_tier_fee_schedule_v2`; the live tier routes are authoritative if operations has changed configuration.

## Fee Collection

- Maker and taker fees are computed at match time and included in the net position delta.
- Fees are deducted at settlement.
- Fees are transferred in USDC to the GoDark fee wallet as part of the settlement transaction.

See [VIP Tiers](https://docs.godarkdex.com/docs/vip-tiers) for how tier progression and rolling 30d volume are computed.

---

================================================================================
Source: https://docs.godarkdex.com/docs/privacy-encryption/

# Privacy & Encryption

GoDark is a dark pool. The book is not a public tape. The public market feed is aggregates — volume, open interest, funding — not bids, offers, or a trade tape.

## What is private vs public

| Surface | What others see |
| --- | --- |
| Public market feed | Aggregates only |
| Solana | Collateral vault activity and checkpoint commitments — not a per-user fill ledger |
| Your account | Nothing — others do not see your orders, fills, or positions |
| Orders on the wire | **HPKE** then **AES-GCM** sealed to the venue. Clear headers carry routing metadata (`account`, `request_type`, …); the edge authenticates and forwards ciphertext for trading payloads |

Fills do not move SPL. Trading balances live on the GoDark ledger. Withdrawals leave the **collateral vault**.

## Encryption in transit

Use an official SDK. The SDKs handle login (API key id + secret + passphrase), HPKE setup against a pinned sequencer key, and order encryption.

- [Python](https://docs.godarkdex.com/docs/sdks/python)
- [Rust](https://docs.godarkdex.com/docs/sdks/rust)
- [JavaScript / TypeScript](https://docs.godarkdex.com/docs/sdks/javascript)
- [C++](https://docs.godarkdex.com/docs/sdks/cpp)
- [Go](https://docs.godarkdex.com/docs/sdks/go)
- [Java](https://docs.godarkdex.com/docs/sdks/java)

Wire details: [Encryption & Transport](https://docs.godarkdex.com/docs/encryption). On production sequencer builds, HPKE keys can be sealed in a TEE (AMD SEV-SNP). That protects key material at rest.

## Settlement privacy

Solana records checkpoints against the collateral vault. It does not publish a readable per-user fill tape. See [Settlement](https://docs.godarkdex.com/docs/settlement).

================================================================================
Source: https://docs.godarkdex.com/docs/collateral-vault/

# Collateral Vault

Product-facing **USDC** deposited for trading sits in a program-controlled collateral vault on Solana. Some internal protocol/configuration identifiers still say `USDC`; treat those as legacy implementation names and verify the configured mint. Matching does not take custody and fills do not move SPL per trade.

## How funds move

| Step | Where USDC is | What happens |
| --- | --- | --- |
| Arrive | **Funding wallet** | The wallet you connected at signup (Dynamic embedded or external). Incoming USDC shows here first. |
| Deposit | **Trading wallet** → vault | Depositing into the trading wallet moves USDC into shared custody in the vault. It is then available to trade. |
| Trade | Vault + GoDark ledger | Positions and buying power update on the ledger. No SPL transfer per fill. |
| Withdraw | Vault → recipient | The vault releases collateral to the selected recipient. |

Full deposit steps: [Deposit Funds](https://docs.godarkdex.com/docs/deposit-funds).

## What is on Solana

| On-chain | Not on-chain as a public tape |
| --- | --- |
| Aggregate vault balances (program-controlled SPL accounts) | Your order book, fills, or per-user trading ledger |
| Checkpoints for settlement | A readable balance for every trader after each match |

The public chain can see vault inflows and outflows. It cannot see the dark-pool book. See [Privacy & Encryption](https://docs.godarkdex.com/docs/privacy-encryption) and [Settlement](https://docs.godarkdex.com/docs/settlement).


