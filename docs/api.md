# API Reference

Base URL: `http://127.0.0.1:8000/api`
Interactive documentation: <http://127.0.0.1:8000/docs>

All responses are JSON. The browser frontend uses the same base URL through the
Vite `/api` proxy (`VITE_API_BASE_URL` defaults to `/api`).

## Error formats

Two JSON shapes are in use. Application-level failures use the envelope:

```json
{"error": "<code>", "message": "<description>"}
```

| HTTP | `error` | Public `message` |
|---|---|---|
| 400 | `invalid_request` | `The request could not be processed.` |
| 404 | `not_found` | `The requested resource was not found.` |
| 422 | `validation_error` | Sanitized field locations, error types and generic Pydantic messages |
| 429 | `detail` only | Per-client rate limit exceeded; includes `Retry-After` |
| 503 | `artifact_or_data_unavailable` | `A required artifact or dataset is unavailable.` |
| 500 | `internal_error` | `An internal error occurred.` |

Exception text, filesystem paths and submitted input values are never echoed in
public responses. They are recorded privately through Python logging.
Validation errors retain field locations and safe messages, but omit Pydantic's
`input` and `ctx` fields, which can contain submitted values.

Some endpoint-level failures raise FastAPI `HTTPException` instead:

```json
{"detail": "<description>"}
```

This applies to an unknown document id on `GET /api/docs/{document_id}` (404)
and to preprocessing failures on `POST /api/preview/profile` and
`POST /api/preview/transaction` (422); those details are generic and equally
sanitized. A malformed JSON body or unknown field on those same preview endpoints
still uses the `validation_error` envelope above.

## Access and rate limits

Read-only educational endpoints (`health`, `config`, `metrics`, `catalog`,
`docs`, `scenarios`) are public. Expensive endpoints are also public but are
throttled per directly connected TCP client in one process: evaluation `30/min`,
synthetic generation `60/min`, previews `60/min`, explanations `15/min`, and
diagnostics `10/min`. Overrides are read from `RATE_LIMIT_*_PER_MINUTE`. Buckets
are bounded and expired entries are swept under a lock; the most recently active
clients are retained when the bound is reached.

**Reverse proxy:** the limiter ignores `X-Forwarded-For`, `X-Real-IP` and similar
headers because callers can spoof them. All clients behind a single proxy may
therefore share one bucket unless the trusted proxy is configured to identify the
real peer. In production, strip or overwrite forwarding headers only at the
trusted hop, enforce the same limits at the proxy/edge, and do not rely on
in-process counters across multiple workers or hosts.

`GET /api/diagnostics` returns a redacted summary to public callers. Full
operational details, error strings, provider/model/base URL, available-model
lists, `refresh=true`, and `probe_llm=true` require
`Authorization: Bearer <OPERATOR_TOKEN>`. If `OPERATOR_TOKEN` is unset, operator
mode is disabled. Public requests that pass `refresh` or `probe_llm` still
receive a safe summary and do not trigger live probes.

## Endpoints

| Method | Path | Purpose | Loads models? |
|---|---|---|---|
| `GET` | `/api/health` | API status, artifact presence and explanation provider | No |
| `GET` | `/api/config` | Non-secret policy, explanation and API configuration for the UI | No |
| `GET` | `/api/metrics` | Saved evaluation metrics for all three agents | No |
| `GET` | `/api/catalog` | Real schemas, saved metrics and saved evaluation evidence | No |
| `GET` | `/api/docs` | Allowlisted in-app document list | No |
| `GET` | `/api/docs/{document_id}` | One allowlisted document as plain text | No |
| `GET` | `/api/scenarios` | Real-applicant scenario metadata | No |
| `GET` | `/api/scenarios/{scenario_id}` | One real application and optional monthly history | No |
| `POST` | `/api/scenarios/{scenario_id}/evaluate` | Run the full pipeline on a stored scenario | Yes |
| `POST` | `/api/evaluate` | Run the pipeline on a supplied payload | Yes |
| `POST` | `/api/synthetic/profile` | Generate a deterministic label-free application | No |
| `POST` | `/api/synthetic/history` | Generate a deterministic label-free monthly history | No |
| `POST` | `/api/preview/profile` | Run fitted profile preprocessing without scoring | No |
| `POST` | `/api/preview/transaction` | Run fitted GRU preprocessing without scoring | TensorFlow preprocessing |
| `GET` | `/api/diagnostics` | Public readiness summary; operator-only live probes | No publicly; operators only with `refresh=true`/`probe_llm=true` |
| `POST` | `/api/assistant/explain` | Explain a restricted frozen-output snapshot | No |

## `GET /api/health`

Presence check only: it reports artifact presence flags, not live model inference.
The `explanation_provider` object keeps `configured`, `provider` and `model`
for shape compatibility, but `provider` and `model` are always `null` for public
callers. Provider identity is operator-only via authenticated diagnostics.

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

## `GET /api/config`

Returns `policy` (rule name and margins), `explanation` (configured flag plus
`provider`, `model` and `base_url` keys) and `api` (version and `project_root`).
No credentials, provider names, model names, base URLs or local paths are
included in public responses: `project_root`, `provider`, `model` and `base_url`
are always `null`, while `configured` remains a boolean for the frontend. Full
provider details stay in authenticated operator diagnostics.

## `GET /api/metrics`

Returns `transaction`, `profile` and `decision` blocks read from saved JSON
artifacts; nothing is recomputed. Transaction precision/recall/F1 at the frozen
threshold are kept separate from Keras `@0.5` metrics. The `raw` field remains
present but is always `null`; `source` is a fixed artifact label rather than an
absolute path. Aggregate values and thresholds are unchanged.

```json
{
  "decision": {
    "available": true,
    "threshold": 0.12614040083091066,
    "test": {"pr_auc": 0.22515114052780544, "roc_auc": 0.7419546445820783}
  }
}
```

## `GET /api/catalog`

Returns `profile`, `transaction`, `decision`, `metrics`, `feature_importance`,
`threshold_curve` and `sources`. Source paths are repository-relative. Training
labels, ROC/PR curve points and raw artifacts are never returned. The class
imbalance note reports the Profile/Decision rate and the different Transaction
rate separately.

## `GET /api/docs` and `GET /api/docs/{document_id}`

Only allowlisted project documents are readable. Unknown ids return
`{"detail": "..."}` with HTTP 404; traversal attempts are rejected.

## Scenarios and evaluation

Scenario ids: `history-100021`, `history-100100`, `no-history-100007`.
`GET /api/scenarios/{scenario_id}` returns `application` (all real columns
except `TARGET`) and `transaction_history` (real monthly records, or `null`).

`POST /api/scenarios/{scenario_id}/evaluate` takes no request body. The server
loads the stored record, so a client cannot inject a label or change the data.

`POST /api/evaluate` accepts:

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
The response is abridged below:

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
  "statuses": {
    "application_validation": "valid_with_warnings",
    "profile_agent": "predicted",
    "transaction_agent": "no_history",
    "decision_agent": "predicted"
  },
  "warnings": []
}
```

`evaluation_status` is `completed` only when every stage reached a usable state
(`valid`, `valid_with_warnings`, `predicted` or `no_history`). A degraded or
failed stage, even if the Decision Agent still produced a probability, yields
`degraded`. The probability above is a real observed output for applicant
`100007`; other numbers in the example request are illustrative inputs only.

## Synthetic generation and previews

`POST /api/synthetic/profile` accepts `seed`, `risk_bias` and optional
`applicant_id`. `POST /api/synthetic/history` accepts `seed`, `months`,
`risk_bias` and optional `applicant_id`. Both are deterministic and label-free.

`POST /api/preview/profile` accepts `{"application": {...}}`; it returns the
preprocessed feature count and preprocessing summary without a score.
`POST /api/preview/transaction` accepts `{"history": [...]}`; it returns the
sequence shape, padding summary and preprocessing metadata, or
`{"status": "no_history", ...}` for an empty history. Both reject `TARGET` with
the `validation_error` envelope; preprocessing failures use `{"detail": ...}`
with HTTP 422.

## `GET /api/diagnostics`

Public callers receive the same response shape with `method: "public_summary"`,
readiness booleans, and safe observed statuses. No error strings, provider/model/
base URL, available models, or live probes are returned. Operators sending a
valid bearer token receive the full cached probe, and then `refresh=true` forces
a live probe or `probe_llm=true` contacts the configured provider. Artifact
readiness and live inference readiness are reported separately.

## `POST /api/assistant/explain`

Accepts only a restricted snapshot of frozen stage outputs. Applicant feature
values, validation payloads, training labels, raw artifacts and other unknown
fields are rejected by `extra="forbid"` (HTTP 422).

```json
{
  "snapshot": {
    "applicant_id": 100021,
    "application_validation": {"status": "valid"},
    "profile_assessment": {"status": "predicted", "default_probability": 0.18, "threshold": 0.12},
    "transaction_assessment": {"status": "no_history", "has_history": false},
    "final_decision": {"status": "predicted", "default_probability": 0.19, "threshold": 0.126},
    "business_recommendation": {"recommendation": "approve", "reason": "..."}
  },
  "user_prompt": "Explain this evaluation",
  "explanation_enabled": true
}
```

Permitted stage fields are `status`, `default_probability`, `threshold`,
`risk_label`, `predicted_class` and `has_history`. Permitted policy fields are
`recommendation`, `reason` and `educational_only`. The response is:

```json
{
  "status": "not_configured",
  "source": "deterministic_fallback",
  "summary": "A grounded summary of the frozen outputs.",
  "observations": ["Profile Agent produced a probability."],
  "caveats": ["Educational use only."],
  "recommendation": "approve",
  "provider": null,
  "model": null,
  "message": "No explanation provider is configured; using deterministic summary."
}
```

At the public API boundary, `provider` and `model` are always `null`, even when
generation succeeds. Provider-derived messages, URLs, hostnames, exception text
and prompt metadata are never returned. A successful generated explanation keeps
only its validated `summary`, `observations`, `caveats` and the frozen
`recommendation`; on provider failure the endpoint returns the deterministic
summary with the fixed message `Explanation provider is unavailable; showing a
deterministic summary.` Provider details may remain inside the explanation
service for internal diagnostics, but they are not public.

The recommendation is always copied from the frozen policy output; an LLM never
changes a probability, threshold, class or recommendation.

## CORS and frontend configuration

`CORS_ORIGINS` defaults to `http://localhost:5173,http://127.0.0.1:5173`.
The frontend reads `VITE_API_BASE_URL` (default `/api`) and the Vite dev server
proxies `/api` to port 8000. Use `http://localhost:5173` in a browser;
`127.0.0.1:5173` may be refused by the desktop browser environment.
