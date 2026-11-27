# API Reference

Base URL: `http://127.0.0.1:8000/api`
Interactive documentation: <http://127.0.0.1:8000/docs>

All responses are JSON. Errors use the shape
`{"error": "<code>", "message": "<description>"}`.

## Endpoints

| Method | Path | Purpose | Loads models? |
|---|---|---|---|
| `GET` | `/health` | API status, artifact availability, explanation provider | No |
| `GET` | `/config` | Non-secret policy and explanation configuration for the UI | No |
| `GET` | `/metrics` | Saved evaluation metrics for all three agents | No |
| `GET` | `/scenarios` | Real-applicant scenario metadata | No |
| `GET` | `/scenarios/{id}` | One real application and optional monthly history | No |
| `POST` | `/scenarios/{id}/evaluate` | Run the full pipeline on a stored scenario | Yes |
| `POST` | `/evaluate` | Run the pipeline on a supplied payload | Yes |

## `GET /health`

```json
{
  "status": "ok",
  "api_title": "Credit Risk Multi-Agent API",
  "models": {
    "transaction_agent": true,
    "profile_agent": true,
    "decision_agent": true
  },
  "explanation_provider": {
    "configured": false,
    "provider": null,
    "model": null
  }
}
```

## `GET /config`

Returns `policy` (rule name, margins, `educational_only`), `explanation`
(provider, model, base URL, configured flag) and `api` (version, project root).
No credentials are included.

## `GET /metrics`

Returns `transaction`, `profile` and `decision` blocks. Each block contains
`available`, `source`, `threshold`, `validation`, `test` and `raw` fields.
Values are read from saved JSON artifacts; nothing is recomputed.

```json
{
  "decision": {
    "available": true,
    "threshold": 0.12614040083091066,
    "test": {"pr_auc": 0.22515114052780544, "roc_auc": 0.7419546445820783}
  }
}
```

## `GET /scenarios` / `GET /scenarios/{id}`

Scenario IDs: `history-100021`, `history-100100`, `no-history-100007`.
The detail response contains `application` (all real columns except `TARGET`)
and `transaction_history` (real monthly records, or `null`).

## `POST /evaluate`

Request body:

```json
{
  "applicant_id": 100007,
  "applicant_data": {"AMT_CREDIT": 100000, "AMT_INCOME_TOTAL": 180000},
  "transaction_history": null,
  "user_prompt": "Summarize the key drivers",
  "explanation_enabled": true
}
```

`application` is accepted as an alias for `applicant_data`. Unknown top-level
fields are rejected. Any `TARGET` key anywhere in the payload produces HTTP 422.

Response (abridged):

```json
{
  "applicant_id": 100007,
  "evaluation_status": "completed",
  "application_validation": {"status": "valid_with_warnings", "warnings": []},
  "transaction_assessment": {"status": "no_history", "default_probability": null},
  "profile_assessment": {"status": "predicted", "default_probability": 0.34},
  "final_decision": {
    "status": "predicted",
    "default_probability": 0.09316932160358764,
    "threshold": 0.12614040083091066
  },
  "business_recommendation": {
    "recommendation": "approve",
    "reason": "...",
    "rule": "configurable_educational_policy_v1",
    "educational_only": true,
    "model_probability_unchanged": true
  },
  "explanation": {"status": "not_configured", "recommendation": "approve"},
  "statuses": {"application_validation": "valid_with_warnings", "profile_agent": "predicted", "transaction_agent": "no_history", "decision_agent": "predicted"},
  "warnings": []
}
```

The probability value above is a real observed output for applicant `100007`;
other numbers in the example payload are illustrative inputs only.

## `POST /scenarios/{id}/evaluate`

No request body. The server loads the real applicant record, so a client cannot
inject a label or alter the scenario data.

## Error codes

| HTTP | `error` | Cause |
|---|---|---|
| 400 | `invalid_request` | ValueError from coordinator or payload validation |
| 404 | `not_found` | Unknown scenario or applicant |
| 422 | `validation_error` | Pydantic validation failure, including `TARGET` |
| 503 | `artifact_or_data_unavailable` | Missing saved artifact or dataset |
| 500 | `internal_error` | Unexpected exception; message includes exception type |

## CORS and frontend configuration

`CORS_ORIGINS` defaults to `http://localhost:5173,http://127.0.0.1:5173`.
The frontend reads `VITE_API_BASE_URL` (default `/api`) and the Vite dev server
proxies `/api` to port 8000.
