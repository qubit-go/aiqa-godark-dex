# Defect Report: API-M2_FUNDS-api_v1_account_balances-A11
**Module**: m2_funds
**Severity**: CRITICAL
**Category**: session_integrity
**Confidence**: 100.0%

## Hypothesis
Calling /api/v1/account/balances with an expired JWT token returns 401 with 3008 SESSION_EXPIRED (never 3009).

## QA Judge Verdict
CRITICAL: Protected resource returned HTTP 200 without valid credentials!

## Reproduction Recipe
```bash
# Reproduction recipe for API-M2_FUNDS-api_v1_account_balances-A11
# Hypothesis: Calling /api/v1/account/balances with an expired JWT token returns 401 with 3008 SESSION_EXPIRED (never 3009).
curl -X GET 'https://api.godark-dex.com/api/v1/account/balances' \
  -H 'Authorization: Bearer jwt_expired_user_a_old' \
```

## Execution Logs
```text
Executing API test: API-M2_FUNDS-api_v1_account_balances-A11 on GET /api/v1/account/balances
Supplied expired session token
Received status 200 in 0.01ms
```
