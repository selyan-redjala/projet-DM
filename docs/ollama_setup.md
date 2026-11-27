# Optional Ollama Explanation Layer

Ollama is **optional**. Predictions, scores, thresholds and recommendations are
computed before any LLM call and do not depend on one. The platform runs fully
offline with deterministic explanations when Ollama is not configured.

## 1. Configuration

Copy `.env.example` to `.env` and set:

```dotenv
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.2
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_TIMEOUT_SECONDS=20
```

| Variable | Meaning | Default |
|---|---|---|
| `LLM_PROVIDER` | Must be exactly `ollama` to enable the adapter | unset (disabled) |
| `OLLAMA_MODEL` | Model tag served by Ollama; required | empty (disabled) |
| `OLLAMA_BASE_URL` | HTTP origin of the Ollama server | `http://127.0.0.1:11434` |
| `OLLAMA_TIMEOUT_SECONDS` | Request timeout | `20` |

Install and start Ollama separately, then pull the chosen model, for example
`ollama pull llama3.2`. The backend reads `.env` at import time through
`python-dotenv`; if `python-dotenv` is absent, environment variables still work.

## 2. Isolation guarantees

`src/common/explanation.py` builds a frozen context containing only already
computed outputs: agent statuses, probabilities, thresholds, the policy
recommendation, and warnings. It never passes `TARGET`, raw training labels, or
the applicant's full record to the LLM. The system prompt forbids changing any
value.

The Ollama adapter (`src/common/ollama.py`) requests JSON output with
`temperature=0` and a bounded `num_predict`. On return, the explanation layer:

1. parses and validates the expected JSON shape;
2. replaces any `recommendation` field with the exact policy recommendation;
3. attaches `provider` and `model` metadata for auditability.

## 3. Fallback behavior

| Condition | `explanation.status` | Result |
|---|---|---|
| `LLM_PROVIDER` unset, not `ollama`, or no model | `not_configured` | Deterministic grounded summary |
| Connection refused / DNS failure | `unavailable` | Same deterministic summary |
| Timeout | `timeout` | Same deterministic summary |
| HTTP error | `unavailable` | Same deterministic summary |
| Invalid JSON / wrong shape | `malformed_response` | Same deterministic summary |

Every fallback preserves `explanation.recommendation` from the policy. Tests in
`tests/test_ollama.py` and `tests/test_explanation.py` exercise these paths with
mocked HTTP responses; no live LLM is needed to run the suite.

## 4. Operational notes

- The adapter uses Python's standard `urllib.request`; no additional SDK or API
  key is required.
- A remote `OLLAMA_BASE_URL` means applicant *derived outputs* leave the
  machine. Do not configure a remote endpoint unless that is acceptable for
  your deployment.
- `GET /api/health` and `GET /api/config` report whether the provider is
  configured, along with the model name, but never a credential.
