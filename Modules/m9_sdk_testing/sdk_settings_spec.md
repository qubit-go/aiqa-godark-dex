
# Module 9 Worksheet — SDK Testing

Track: QA (technical / programmatic) · Environment: testnet · Est. time: 90–120 min
Goal: verify that a GoDark SDK installs, authenticates, establishes an encrypted session, and correctly wraps the platform's trading and streaming operations — and that its behaviour matches its own documentation.

## Pick your language

The SDK ships in six languages, all self-serve. Each has a public released examples repo or bundle that vendors the SDK, so you can clone and build without asking anyone. Every repo has the same shape: README.md, SDK_REFERENCE.md, examples/ (quickstart, full trader, rest client, dotenv helper), a vendored sdk/, and scripts/.
| **Language** | **Repo** | **Toolchain** | **Run the quickstart** |
**Language**
**Repo**
**Toolchain**
**Run the quickstart**
| **Python** | gdx-python-sdk-examples | Python ≥ 3.10, venv | bash scripts/setup\_venv.sh then cd examples && python quickstart.py |
**Python**
gdx-python-sdk-examples
Python ≥ 3.10, venv
bash scripts/setup\_venv.sh then cd examples && python quickstart.py
| **Rust** | gdx-rust-sdk-examples | Rust ≥ 1.79 | cargo run --release --example quickstart |
**Rust**
gdx-rust-sdk-examples
Rust ≥ 1.79
cargo run --release --example quickstart
| **JS / TS** | gdx-js-sdk-examples | Node ≥ 18, npm ≥ 9 | npm run build then npm run quickstart |
**JS / TS**
gdx-js-sdk-examples
Node ≥ 18, npm ≥ 9
npm run build then npm run quickstart
| **C++** | gdx-cpp-sdk-examples | C++20 (GCC ≥ 13), CMake ≥ 3.25, Boost / OpenSSL / Protobuf / nlohmann-json | cmake --build build -j then ./build/examples/quickstart |
**C++**
gdx-cpp-sdk-examples
C++20 (GCC ≥ 13), CMake ≥ 3.25, Boost / OpenSSL / Protobuf / nlohmann-json
cmake --build build -j then ./build/examples/quickstart
| **Go** | gdx-go-sdk-examples | Go (module vendors the SDK via replace) | go run ./examples/quickstart |
**Go**
gdx-go-sdk-examples
Go (module vendors the SDK via replace)
go run ./examples/quickstart
| **Java** | gdx-java-sdk-examples | JDK 17+ | ./gradlew runQuickstart |
**Java**
gdx-java-sdk-examples
JDK 17+
./gradlew runQuickstart
Record your language in every results line and every bug report. A bug in one language and not another is a wrapper problem; one in all of them is a gateway problem. We can only tell which if you say.
Optional and valuable: run Flow B in a second language and compare. Any behavioural difference for the same call is worth reporting even if neither looks obviously wrong.

## Read this before you start — the shape has changed

All trading is WebSocket-only. Every one of the six references now states that encrypted REST trading is not supported: place, modify, cancel and mass-quote all run over the HPKE WebSocket client. If you've used an older version of this module or an older SDK, the REST trading methods you remember are gone from the supported surface.
The REST client still exists, for reads only — auth, account profile, leverage settings, balance, and public funding / open-interest / volume GETs.
Order placement is limited to MARKET and LIMIT**.** The enums list peg types for compatibility; they aren't placeable in this distribution.
Test the bundle docs, not the maintainer docs. Each repo has both a root SDK_REFERENCE.md (maintainer view) and a bundle/SDK_REFERENCE.md (what recipients actually get in the released zip). Flow F checks the bundle copy, since that's what a real integrator reads.

## Auth model

All endpoints require a bearer token except the public ones (token exchange, instruments, tiers, transparency).
Long-lived credentials: api_key_id + api_secret + passphrase, created in the app under Settings → API Keys — the same flow as M8-A2. The passphrase is shown once and is not recoverable. The passphrase is required for API key-pair auth in all six languages.
Short-lived token: exchange those at POST https://api.godark-dex.com/api/v1/auth/token (OAuth 2.0 client_credentials) for a JWT valid 15 minutes.
WebSocket: one endpoint, wss://api.godark-dex.com/ws/v1. The SDK appends /ws/v1 itself, so base_url is host-only. Authenticate with a login frame first — everything else fails as unauthenticated until it succeeds.
The transport is HPKE. connect() does the token exchange and encrypted session setup for you. You'll test the raw token call once so you've seen what it's doing.

## Before you start

Complete M8 Flow A first — you need an API key, secret and passphrase.
A working toolchain for your language (table above).
Gateway URL: https://api.godark-dex.com — note the hyphen in godark-dex.com. Set GODARK_EDGE_URL in .env if you need to override the default.
Git, to clone your language's repo.
Copy .env.example to .env and fill in credentials. Do not use export — every repo ships a .env loader (dotenv.py, dotenv.rs, dotenv.ts, dotenv.hpp, envloader.go, Dotenv in Java).

## How to use this sheet

Tick a box only if actual behaviour matches "Expected".
File a bug for any unticked step. Pick Module = M9 — SDK Testing and Step = the exact step (e.g. M9-B4). Both fields are required.
Name your language in the bug summary, e.g. "Go SDK: modify order returns success but price unchanged."
Where a step names an error code, record the actual code you saw, including when it differs.

## Scope notes (do NOT report these as bugs)

You work from released public examples or bundles and your own testnet credentials. Nothing here needs private SDK source, internal protocol repositories, preconfigured secrets, server logs, or killing a process. Do not decode raw protobuf, decrypt frames, or inspect ciphertext structure — confirming that trading values are not visible as cleartext is sufficient and is the whole check.
The protocol is HPKE. Any documentation directing you to Noise XK, a JSON session.setup exchange, or a user_uuid field is out of date — that's a docs finding, not something to follow.
The SDKs are Beta. Missing public package registries (PyPI, npm, crates.io, Maven Central, Conan) are expected — the vendored examples repos are the supported distribution.
REST trading is unsupported by design. Don't report the absence of REST place / cancel / modify.
mass_quote is Prime/Apex tier only. You're on the basic tier for this programme, so a tier or authorisation error is expected — and don't spend time trying to reach a higher tier.
MarketDataClient is out of scope, except where a step says otherwise. It's excluded from the Python, Rust, C++ and Java distributions and present in the JS and Go ones — that asymmetry is known.
Funding is a one-time action per account. The faucet step in each repo's onboarding section is correct — fund at https://faucet.godark-dex.com/ if you haven't already. A second request being refused is expected, not a bug.
Method naming and idiom differences between languages are expected. Report behaviour that differs, not style.
Testnet only; never use real credentials or funds.
If your chosen SDK is missing, won't install, or won't build following only the documented steps, that IS a bug. Report it, then switch languages and continue.
Step numbering has gaps where steps were retired. Use the ID as printed.

## Flow A — Credentials, install and connect

M9-A1 Create an API key in the app, then exchange those credentials directly at POST /api/v1/auth/token with grant_type: client_credentials (cURL is fine) → Expected: api_key_id, api_secret and passphrase are issued with the passphrase shown once and a clear non-recoverable warning; the exchange returns 200 with access_token, token_type: "Bearer", expires_in: 900, and a scope string. Record the actual expires_in**.**
M9-A2 Clone your language's repo and build it, following only the documented steps → Expected: clone, .env setup and build all succeed with no undocumented dependencies and no manual fixes. Report any step you had to work out yourself. Note the Go README doesn't state a minimum Go version — if your toolchain is rejected, that's a documentation bug.
M9-A3 Run the bundled quickstart unmodified against testnet, with your own credentials and safe order values → Expected: it authenticates, connects to the documented encrypted trading socket, subscribes to your private order updates, places a non-crossing far-from-market LIMIT order, waits for the acknowledgement, and cancels it. Two things the examples handle deliberately: the quickstart subscribes to the private orders channel before placing (without it, book confirmation never arrives), and it waits before cancelling. If a premature cancel is attempted and a public code comes back, expect 2016 CANCEL_TOO_SOON; a separately configured crossing post-only order returns 2018 POST_ONLY_WOULD_CROSS. Don't require either rejection if the example prevents the invalid action. Report the example failing on either behaviour.
M9-A4 Call connect, then disconnect → Expected: the token exchange and WebSocket login succeed — visible in the example output or in Network activity — and disconnect closes cleanly with no hang. Then read the session properties the client exposes, and validate only the properties documented for your language. Note which documented ones are empty. Trading values must not appear as cleartext on the wire. Don't require user_uuid, conn_id, a 32-byte account field, or a JSON session.setup exchange unless your SDK explicitly exposes them, and don't decode frames to look for them. Construction differs: async with GodarkClient(...) in Python; GodarkClient::builder()…build() then new(config) and connect().await in Rust; new GodarkClient({…}) in JS; a ClientConfig struct passed to the constructor in C++; a ClientConfig in Go; and GodarkClient.builder()…build() inside try-with-resources in Java.

## Flow B — WebSocket trading

All of this runs over the encrypted WebSocket client. Only one command should be in flight at a time — they share a single acknowledgement slot internally, so await each before issuing the next. Ignoring this is the most likely cause of a hang in this flow.
Method naming by language: place_order / cancel_order / modify_order in Python, Rust and C++; placeOrder / cancelOrder / modifyOrder in JS and Java; PlaceOrder / CancelOrder / ModifyOrder in Go.
M9-B1 Place a far-from-market LIMIT order, then cancel it by id → Expected: an ack carrying order_id and success; the cancel succeeds and the order reaches CANCELLED. Argument style differs: keyword args in Python; positional with Option*/*Some(price) in Rust; a single options object in JS; positional in C++ and Java; and a PlaceOrderRequest struct with a leading ctx in Go.
M9-B2 Place a MARKET order → Expected: it executes and the ack reflects it. Then try to place a peg order type → Expected: rejected or unavailable — placement is MARKET and LIMIT only in this distribution. Record what the peg attempt actually did; a peg order that places successfully is a finding.
M9-B3 Place a resting LIMIT order, then modify its price and quantity → Expected: success, and a subsequent order update reflects both changes. Report a success ack where the values didn't actually change.
M9-B4 Place orders across each time-in-force — GTC, IOC, FOK, GTD → Expected: each behaves per its definition. IOC cancels any unfilled remainder immediately; FOK is all-or-nothing with no partial fill ever; GTC persists; GTD respects the expiry time you pass. Report any FOK that partially fills. Note the enum is GTD, not GTT — if your docs say GTT, that's a documentation bug.
M9-B5 Place orders using the execution attributes the client exposes — all-or-none, and a minimum fill size → Expected: each behaves per the attribute. Record which attributes your language actually exposes, since the parameter names differ.
M9-B6 Use the batch operations — batch cancel, and batch modify if your client has it → Expected: both work on multiple working orders in one call. Record which batch methods your client exposes. These are exercised by full_trader_example in every language but are absent from the Python SDK_REFERENCE.md method table — note whether yours documents them.
M9-B8 Submit a reduce-only order that would increase or reverse your exposure, including one from a flat position → Expected: no new exposure is created, and the rejection carries numeric code 2019 with the symbolic name REDUCE_ONLY_REJECTED. The readable reason explains that the order would increase the position. There is no RejectNoPosition — if you see that name, report it. Record the numeric code and the symbolic name.
M9-B9 Trigger a known server order rejection and read the typed error your SDK produces → Expected: it preserves the numeric wire code and the matching catalog symbolic name, and exposes readable text. It need not carry fields literally named reject_reason or reject_text — field naming differs by language. If the web UI receives the same rejection, its message should be semantically consistent but need not match byte for byte. Record the code, the name, and the text.

## Flow C — Pushes and streams

Register callbacks before connect completes if you want to catch the opening burst of pushes.
M9-C1 Subscribe to the orders channel, then place an order → Expected: the subscription is accepted and an order update arrives carrying order id, status, filled and remaining quantity.
M9-C2 Subscribe to positions and open a position → Expected: a positions snapshot followed by incremental updates. The snapshot carries a source marker (initial / periodic / event) and refreshes periodically — roughly every 5 seconds. Record the source values you saw.
M9-C4 For one push type, consume it via both the callback and the stream, then deliberately stall your consumer while pushes keep arriving → Expected: both the callback and the stream fire for the same item, and on overflow the oldest item is dropped with a warning rather than the stream blocking or the connection stalling. Default buffer is 256. Stream style differs by language: async for iterators in Python, buffered channels you range over in Go, try_recv_* polling in C++, and poll* methods in Java.
M9-C5 Register two handlers for the same push type → Expected: in Python, Go, Java and Rust both fire — the on* methods are registrars that append. In C++ they are single assignable slots, so the second assignment replaces the first — that's documented behaviour, so confirm it rather than report it. Report any language where the documented model doesn't match what happens.

## Flow D — REST reads and public endpoints

M9-D1 Run the rest_client_example for your language → Expected: it exchanges credentials for a bearer token and successfully fetches every account read the example claims to support — profile, leverage settings, balance. Any skipped or failed read is a failure, including the C++ example's tolerance of an HPKE REST connect failure — that is not a pass, so report it. The example must not perform REST order placement and must not require Noise XK. Record what each read returned.
M9-D2 Call the public funding, open-interest and volume GETs → Expected: they succeed and their values match what the transparency dashboard shows for the same metrics (M3 Flow G). Record both sets and say whether they agree. The SDK and the web UI disagreeing about platform volume is a high-value report.
M9-D3 Run a documented public-read example with no token and verify it succeeds. Then use only the documented encrypted-WebSocket order example for trading, and verify your order appears in your public account history → Expected: both as described. If the public documentation still advertises a REST or plaintext order example, run it only with a harmless invalid order and verify it fails without creating an order; otherwise mark that legacy branch "not observed." Never send a valid plaintext order, and don't inspect private SDK source. Python's REST client still carries trading methods in code even though every reference says REST trading is unsupported — say which branch you exercised and what happened.

## Flow E — Errors and resilience

M9-E1 In a copy of a public example, use your own API key id with an intentionally wrong passphrase → Expected: HTTP 401, or a typed SDK authentication error, with no token issued. Then authenticate correctly, log out or revoke your own session, and attempt one command from the stale client → Expected: it fails, and where a public protocol code is exposed it reports 3008 SESSION_EXPIRED. Do not corrupt encryption state or try to reach 3009 — that code is decryption failure only. Record both results.
M9-E2 Submit separate invalid-symbol, invalid-size, invalid-price, insufficient-collateral and risk-rejected orders → Expected: each server rejection becomes your language's typed order error and retains both the numeric wire code and its catalog symbolic name. At least one stable accessor among the documented error fields is populated, and stringification does not discard the code. Every language ships a typed error hierarchy (auth, session, order, connection, encryption, timeout) plus a numeric-to-symbolic reject-reason table. Empty code, reason and errorCode is a failure — report it. Record the numeric code and symbolic name for each of the five.
M9-E3 Establish a session, then kill your own connection — drop your network or use local offline mode → Expected: the client attempts to reconnect on its own and your reconnect handler fires. Auto-reconnect is the default — a socket that stays dead is a bug, not by design. Record how long recovery took, and whether your subscriptions survived it. Don't kill any public service.

## Flow F — Docs parity

M9-F1 Read your language's bundle/SDK_REFERENCE.md and bundle/README.md — the copies a real recipient gets — against what you actually did in Flows A–E → Expected: the quickstart, method signatures, response shapes and stated requirements all match. Undocumented required fields, documented methods that don't exist, methods that exist but aren't documented, and wrong version requirements are all findings. Report each separately. One specific thing to check: whether every method you used in Flow B is documented.
M9-F2 For your released example or bundle, configure the documented HPKE key-pin variable — GDX_HPKE_STATIC_PUBLIC_KEY — and run the connection smoke test. If a documented alias exists, repeat with the alias → Expected: equivalent successful behaviour from the public output either way. The documentation must not direct you to Noise XK or a JSON session.setup exchange — if it does, that's a finding. Record exactly which name your repo documents, which one worked, and whether the docs mention the alias. Don't inspect private branches or internal key bytes.
M9-F3 (Optional but valuable) Repeat Flow B in a second language and compare → Expected: identical behaviour for the same call, allowing for idiom. Report any behavioural difference even if neither side looks obviously wrong — say which two languages and which call.