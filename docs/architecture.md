# Platform Architecture

This document describes the implemented credit-risk platform. It supersedes the
"planned" architecture sections in `docs/llm_architecture.md` and `docs/project_structure.md`.

## 1. Design goal

Make a previously-trained, three-model research pipeline usable through a web
interface **without changing any model, preprocessing step, threshold, or saved
artifact**. The platform is an inference and inspection wrapper, not a training
framework.

The four rules that drive every design decision are:

1. **Preservation** — the Transaction GRU, Profile Random Forest and Decision
   Logistic Regression artifacts are loaded exactly as saved in the notebooks.
2. **Observability** — every intermediate result is returned by the API and
   shown in the UI.
3. **Separation** — the business policy and the optional LLM explanation layer
   are separate from model outputs.
4. **Honest degradation** — missing history, missing artifacts, and unavailable
   providers are reported explicitly, never replaced by invented values.

## 2. Component map

```text
frontend/ (React 19 + TypeScript + Vite + Tailwind 4)
  src/api.ts          typed fetch client; strips TARGET client-side
  src/pages/          Overview, Assessment, Model intelligence, Architecture
  src/components/     pipeline timeline, probability meter, explanation card, metrics

backend/ (FastAPI)
  app.py              routes, normalized error handlers, lazy coordinator
  schemas.py          request/response contracts; TARGET rejection
  demo.py             real applicant scenarios from local datasets
  metrics.py          reads saved evaluation JSON files
  config.py           CORS and environment configuration

agents/
  application_agent/  deterministic intake validation
  transaction_agent/  preserved GRU inference API
  profile_agent/      preserved Random Forest inference API
  decision_agent/     preserved Logistic Regression inference API
  coordinator/        deterministic orchestration + educational policy

src/common/
  config.py           canonical artifact and data paths
  llm_base.py         provider-agnostic LLM contract
  ollama.py           optional Ollama HTTP adapter
  explanation.py      frozen-context explanation + deterministic fallback
```

## 3. Request flow

1. The UI calls `GET /api/health`, `/api/config`, `/api/metrics` and
   `/api/scenarios` on load. These endpoints require no model loading.
2. The user selects a real-applicant scenario or supplies a JSON payload.
3. `POST /api/scenarios/{id}/evaluate` asks `DemoScenarioService` for the
   stored application row and optional monthly history. `TARGET` is excluded
   at read time by selecting all columns except `TARGET`.
4. `Coordinator.evaluate()` runs the fixed pipeline:
   - `ApplicationAgent.validate()` → status `valid` / `valid_with_warnings` / `invalid`.
   - `ProfileAgent.predict()` → `default_probability` and threshold.
   - If history exists: `TransactionAgent.predict()` → `default_probability`;
     if no usable history: status `no_history` and probability `None`.
   - If a probability is available from both upstream agents,
     `DecisionAgent.predict()` fuses the two through the saved Logistic
     Regression pipeline using exactly three features in the canonical order.
   - `BusinessPolicy.decide()` maps the unchanged final probability to
     `approve`, `manual_review`, or `reject`.
   - `ExplanationService.explain()` receives a frozen copy of the results,
     calls Ollama only when configured, validates the reply, and always
     copies the policy recommendation back into the explanation.
5. The response is serialized through `EvaluationResponse`, so every agent's
   status, probability, threshold and warning is visible.

## 4. Degradation matrix

| Condition | Behavior |
|---|---|
| No transaction history | `transaction_agent.status = no_history`, probability `None`; Decision Agent receives `None` for the transaction feature via the history indicator |
| History present but GRU probability unusable | Decision Agent is skipped, `manual_review`, explicit warning |
| Profile artifact missing | `degraded`, `manual_review`, error recorded in the agent block |
| Decision artifact missing | `degraded`, `manual_review`, no final probability invented |
| Ollama not configured / timeout / malformed | `explanation.status` reflects the reason; deterministic grounded summary used; recommendation unchanged |
| `TARGET` in request | HTTP 422 with a validation error |

## 5. Why the coordinator is not a graph library

See [orchestration_decision.md](orchestration_decision.md). The workflow has a
single conditional branch and no cyclic state; a deterministic Python class is
easier to audit and test than a state machine. The decision is documented rather
than deferred.

## 6. Security and data boundaries

- No secret is read or stored by the predictive code. `OLLAMA_BASE_URL` may
  point to a remote host, but no API key is required by the adapter.
- The API never returns `TARGET` and rejects it in submitted payloads.
- The UI performs the same `TARGET` check client-side as a usability guard; the
  server-side check is authoritative.
- Large model binaries and datasets are gitignored. A fresh clone must restore
  them before live inference; `GET /api/health` reports availability.

## 7. Related documents

- [API reference](api.md)
- [Business policy](business_policy.md)
- [Ollama setup](ollama_setup.md)
- [Demo scenarios](demo_scenarios.md)
- [Data and leakage rules](data_and_leakage_rules.md)
- [Complete handoff](../HANDOFF.md)
