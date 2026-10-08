# Defect Report: API-M2_FUNDS-api_v1_faucet_request-A02-MUT-INPU
**Module**: m2_funds
**Severity**: HIGH
**Category**: schema_validation
**Confidence**: 100.0%

## Hypothesis
Request to POST /api/v1/faucet/request omitting mandatory field is rejected with 400/422/7103. [MUTATION: Inverted input values to extreme boundary/negative]

## QA Judge Verdict
Malformed/boundary payload was incorrectly accepted with HTTP 200.

## Reproduction Recipe
```bash
# Reproduction recipe for API-M2_FUNDS-api_v1_faucet_request-A02-MUT-INPU
# Hypothesis: Request to POST /api/v1/faucet/request omitting mandatory field is rejected with 400/422/7103. [MUTATION: Inverted input values to extreme boundary/negative]
curl -X POST 'https://api.godark-dex.com/api/v1/faucet/request' \
  -H 'Authorization: Bearer jwt_valid_user_a_1' \
```

## Execution Logs
```text
Executing API test: API-M2_FUNDS-api_v1_faucet_request-A02-MUT-INPU on POST /api/v1/faucet/request
Received status 200 in 0.01ms
```
