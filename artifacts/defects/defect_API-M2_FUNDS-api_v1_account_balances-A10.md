# Defect Report: API-M2_FUNDS-api_v1_account_balances-A10
**Module**: m2_funds
**Severity**: HIGH
**Category**: authentication
**Confidence**: 100.0%

## Hypothesis
Calling protected endpoint GET /api/v1/account/balances without Authorization header returns 401 / 1401 / 7001.

## QA Judge Verdict
Protected resource returned HTTP 200 without valid credentials.

## Reproduction Recipe
```bash
# Reproduction recipe for API-M2_FUNDS-api_v1_account_balances-A10
# Hypothesis: Calling protected endpoint GET /api/v1/account/balances without Authorization header returns 401 / 1401 / 7001.
curl -X GET 'https://api.godark-dex.com/api/v1/account/balances' \
  -H 'Authorization: ' \
```

## Execution Logs
```text
Executing API test: API-M2_FUNDS-api_v1_account_balances-A10 on GET /api/v1/account/balances
Stripped Authorization token for unauthorized test
Received status 200 in 0.00ms
```
