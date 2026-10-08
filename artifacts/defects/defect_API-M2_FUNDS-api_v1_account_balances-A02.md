# Defect Report: API-M2_FUNDS-api_v1_account_balances-A02
**Module**: m2_funds
**Severity**: HIGH
**Category**: schema_validation
**Confidence**: 100.0%

## Hypothesis
Request to GET /api/v1/account/balances omitting mandatory field is rejected with 400/422/7103.

## QA Judge Verdict
Malformed/boundary payload was incorrectly accepted with HTTP 200.

## Reproduction Recipe
```bash
# Reproduction recipe for API-M2_FUNDS-api_v1_account_balances-A02
# Hypothesis: Request to GET /api/v1/account/balances omitting mandatory field is rejected with 400/422/7103.
curl -X GET 'https://api.godark-dex.com/api/v1/account/balances' \
  -H 'Authorization: Bearer jwt_valid_user_a_1' \
```

## Execution Logs
```text
Executing API test: API-M2_FUNDS-api_v1_account_balances-A02 on GET /api/v1/account/balances
Received status 200 in 0.01ms
```
