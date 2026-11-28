# Deployment-readiness report

Date: 2026-11-28  
Scope: readiness review only. **No deployment, staging, commit, push, merge, retraining, artifact regeneration, notebook execution, threshold change, or provider configuration change was performed.**

## Verdict

- **Local educational demo:** ready when the gitignored datasets and model artifacts are present and the documented Python/Node prerequisites are installed.
- **External or production deployment:** **not ready**. The application is an educational research platform. Application-level path/raw-report disclosure and unauthenticated diagnostics have been remediated, but unpinned Python dependencies, deployment-specific CORS/API-base assumptions, process-local rate limits, and the absence of an authenticated edge/TLS boundary remain blockers.

The 11 QA defects addressed in `QA_REMEDIATION_REPORT.md` are fixed and verified. The public API security items below were remediated separately on 2026-11-28; they are not regressions of those fixes.

## Evidence base

- Backend: `196 passed`, 1 Starlette/httpx deprecation warning. Regression cases are in `tests/test_api_security.py` (9), `tests/test_security_hardening.py` (14), and `tests/test_assistant_redaction.py` (6).
- Frontend: `39 passed` in 9 files; typecheck clean; production build clean (`2612` modules). One type-only update reflects the nullable `api.project_root` contract.
- Browser: six workspaces loaded; final console errors `[]`; final failed requests `[]`.
- `git diff --check`: exit `0`; nothing staged.
- `frontend.zip`: unchanged at the time of the deployment review (`46,478,013` bytes, SHA-256 `A527172F1C63906E598EA92AFEB709B316DED61867D315957C79A3CF803712CD`); subsequently removed during pre-submission cleanup.

## Readiness matrix

| Area | Status | Finding | Required action before external deployment |
|---|---|---|---|
| Model artifacts and datasets | **Conditional** | Live inference needs gitignored binaries/data: transaction GRU `.keras` plus preprocessing config/scaler/evaluation report, profile Random Forest `.joblib` plus preprocessor/config/metrics, decision pipeline `.joblib` plus config/metrics/threshold curve, and Home Credit CSV/parquet inputs. A fresh clone alone is insufficient (`README.md`, `.gitignore`). | Provision artifacts and data through a controlled, versioned mechanism; verify each stage with `GET /api/diagnostics?refresh=true`. Do not treat `GET /api/health` as sufficient. |
| Dependency pinning | **Not ready** | `requirements.txt` uses unpinned names such as `tensorflow`, `fastapi`, `pydantic`, `pandas`, `numpy`, and `scikit-learn`. Local observed versions: TensorFlow `2.21.0`, FastAPI `0.165.0`, Pydantic `2.14.4`, pandas `3.1.1`, NumPy `2.5.5`, scikit-learn `1.6.1`, uvicorn `0.54.0`. Frontend `package.json` uses caret ranges, but `frontend/package-lock.json` is present and resolves React `19.3.1`, Vite `7.3.8`, TypeScript `5.9.3`, Recharts `3.11.2`, Vitest `3.2.7`. | Pin Python versions/constraints (ideally hashes) and install frontend with `npm ci`. Re-run the full suites in the exact deployment image. |
| TensorFlow / saved-model compatibility | **Conditional** | The transaction artifact is a Keras `.keras` model; local runtime is Python 3.13 with TensorFlow `2.21.0`. No model was retrained or converted. Frozen transaction τ metrics and Keras `@0.5` metrics remain deliberately separate. | Freeze a TensorFlow/Keras/Python combination proven to load the `.keras` artifact and run the live transaction probe. Avoid silent upgrades that could change deserialization or numeric behavior. |
| CORS and frontend-backend communication | **Partial** | `backend/config.py` defaults to `http://localhost:5173,http://127.0.0.1:5173`; `backend/app.py` allows credentials and methods `GET/POST/OPTIONS`. `frontend/vite.config.ts` proxies `/api` to `http://127.0.0.1:8000`; `VITE_API_BASE_URL` defaults to `/api`. Browser verification used `http://localhost:5173`; `127.0.0.1:5173` was refused in this environment. | Set `CORS_ORIGINS` to the exact deployed origin(s); do not use `*` with credentials. For a static production build, ensure the reverse proxy routes `/api` or set `VITE_API_BASE_URL` to the correct HTTPS API origin. |
| Authentication and diagnostics exposure | **Partial** | All 16 routes were reviewed. Eight expensive routes have in-process per-client rate limits with bounded, swept buckets; public diagnostics are redacted and cannot trigger live model/provider probes, while `refresh`/`probe_llm` require `OPERATOR_TOKEN`. Forwarding headers are ignored, and the token is a shared bearer secret. | Place the API behind an authenticated gateway/private network with TLS, configure `OPERATOR_TOKEN`, strip/overwrite forwarding headers only at the trusted proxy, and enforce the same limits at the edge for multi-worker deployments. |
| Absolute paths and raw reports | **Remediated at app level** | `GET /api/config` now returns `api.project_root: null`. `GET /api/metrics` returns `raw: null` and fixed artifact labels/None for `source`; aggregate metrics and thresholds are unchanged. `GET /api/catalog` still uses repository-relative source names and excludes curve points/raw datasets. No raw dataset rows or training labels are served. | Keep these fields redacted in any fork or reverse-proxy rewrite; expose only documented summary fields. Retain `TARGET` rejection and allowlisted docs. |
| LLM defaults and timeouts | **Acceptable only with explicit configuration control** | Explanation is optional. `OllamaLLMService` is configured only when `LLM_PROVIDER=ollama` and a model is set; default base URL `http://127.0.0.1:11434`, generation timeout `20s`, `temperature=0`, `num_predict=500`, JSON response format. Diagnostics reachability probing clamps timeout to `5s`. Failures fall back deterministically; the LLM cannot change probabilities, thresholds, classes, or recommendations. Local runtime reported `configured: false`, and the browser received `deterministic_fallback`. `.env.example` currently sets `LLM_PROVIDER=ollama`, so copying it literally would enable Ollama. | Decide explicitly between unset (fallback-only) and a configured provider with a reachable model. If enabled, verify the live path separately (it was intentionally not tested here) and expose no credentials. Align `.env.example` guidance with the chosen deployment mode. |
| Health versus readiness | **Partial** | `GET /api/health` always reports `status: ok` and checks only whether artifact files exist; it does not load models or run inference. `GET /api/diagnostics` reports artifact presence, preprocessing, model loading, inference readiness, and optional LLM reachability, but caches results unless `refresh=true`. | Use diagnostics with `refresh=true` as the deployment readiness probe; keep health as a shallow liveness signal. Restrict the refresh/LLM-probe parameters as above. |
| `frontend.zip` | **Removed in cleanup** | The archive was untracked and predated the remediation; it would have shipped stale behavior. Source, `package.json`, and `frontend/package-lock.json` are sufficient to reproduce the verified build. | Do not restore this archive. Build from source with `npm ci && npm run build`; regenerate an archive only if an offline transfer format is genuinely required, then re-verify it. |
| Deployment action | **Not performed** | No service was deployed, no provider was configured, and no production host or TLS termination was set up. | Use a reverse proxy with TLS, exact CORS origins, restricted diagnostics, and an authenticated boundary. Treat outputs as educational only. |

## Public API security remediation (2026-11-28)

### Scope and route review

All 16 registered routes were classified; the educational demo remains usable without credentials.

- **Public read-only:** `GET /api/health`, `/api/config`, `/api/metrics`, `/api/catalog`, `/api/docs`, `/api/docs/{document_id}`, `/api/scenarios`, `/api/scenarios/{scenario_id}`.
- **Public but throttled:** the two evaluation POSTs, both synthetic generators, both preview endpoints, and `POST /api/assistant/explain`.
- **Operator-only details:** `GET /api/diagnostics`. Public callers receive the same response shape with readiness booleans, `method: "public_summary"`, nulled provider fields, and `reachability: "operator_only"`. `refresh=true` and `probe_llm=true` are ignored unless a valid `Authorization: Bearer <OPERATOR_TOKEN>` header is present. Operator mode fails closed when the token is unset.

### Controls implemented

- `backend/security.py`: dependency-free shared-token check and thread-safe in-memory fixed-window limiter. Defaults: evaluation `30/min`, synthetic `60/min`, preview `60/min`, assistant `15/min`, diagnostics `10/min`; each is overridable with `RATE_LIMIT_*_PER_MINUTE`. Rate-limit errors use `429` with `Retry-After` and the existing `{"detail": ...}` shape.
- `backend/config.py` / `.env.example`: optional `OPERATOR_TOKEN` and rate-limit settings added; token is unset by default.
- `backend/app.py`: rate-limit dependencies attached to the eight expensive routes; `api.project_root` always `null`; diagnostic parameters downgraded for public callers.
- `backend/metrics.py`: `raw` reports removed; `source` values replaced with fixed artifact labels or `None`. No aggregation, threshold, or calculation changed.
- `backend/diagnostics.py`: `public_summary()` strips error strings, provider/model/base URL, available models, and live-probe results.
- `docs/api.md`: access, rate-limit, and response-contract documentation updated.

### Task 2 hardening (same-day follow-up)

- `backend/app.py`: public 400/404/500/503 responses now use fixed generic messages; full exceptions are written through `backend.app` Python logging. Pydantic validation responses retain `loc`, `type` and generic `msg`, but omit `input`/`ctx` values. Preview `422` details are likewise generic.
- `backend/app.py`: `GET /api/health` and `GET /api/config` keep their response shapes and the `configured` boolean, but `provider`, `model` and `base_url` are always `null` for anonymous callers. Authenticated operator diagnostics still returns full provider details.
- `backend/security.py`: `InMemoryRateLimiter` now uses an `OrderedDict` with a hard key bound, a bounded per-request stale-bucket sweep, an explicit full `prune_expired()`, and a `bucket_count()` observability helper. Existing per-bucket windows and `429` responses are unchanged. `_client_key()` documentation explicitly rejects forwarding-header trust.
- `docs/api.md`: reverse-proxy behavior, generic error messages, and public provider redaction documented.

### Task 3 assistant redaction

- `backend/app.py`: `_public_explanation()` enforces a fixed allowlist at the API boundary. `provider` and `model` are always `null`; provider-derived messages, URLs, hostnames, exception text, status strings and prompt metadata cannot reach the public response.
- `backend/app.py`: successful generation keeps its validated explanation text and frozen recommendation, but drops provider metadata. Provider failures return the deterministic summary with a fixed generic message.
- `src/common/explanation.py` and `src/common/ollama.py` were not changed; provider metadata remains available internally for diagnostics and future provider work, but is never serialized by the public endpoint.
- `docs/api.md`: documents the public assistant redaction contract.

### Frontend-impacting API contract changes

- `api.project_root` is now `null` instead of an absolute path. `frontend/src/types.ts` was updated to `string | null`; `SystemPage` already renders `—` for a missing value.
- Public `config.explanation.provider/model/base_url` and `health.explanation_provider.provider/model` are now always `null`; the `configured` boolean and all keys remain, so no frontend change was required. Operator diagnostics remains the only public route that can expose provider details with a valid token.
- `POST /api/assistant/explain` keeps the same response keys, but `provider` and `model` are now always `null`. Provider failures use a fixed generic `message`; successful generation keeps the validated explanation text. The existing UI renders `—` for the redacted provider/model line, so no redesign or type change was needed.
- `/api/metrics` `raw` is `null`, and `source` is a fixed label or `None`. All aggregate metric fields used by the dashboard are unchanged.
- Public `/api/diagnostics` now reports `method: "public_summary"` and `llm.reachability: "operator_only"` with null provider fields. The existing UI reads `llm.reachability` as a string, so layout and controls are unchanged, but the Refresh/Probe buttons no longer trigger live probes unless the operator token is supplied by the deployment.
- No threshold, model artifact, dataset, notebook, or provider configuration was changed. The stale `frontend.zip` was later removed during pre-submission cleanup; see `docs/repository_cleanup.md`.

### Verification

- `.venv313\\Scripts\\python.exe -m pytest -q`: `196 passed`, 1 dependency deprecation warning.
- `git diff --check`: exit `0` (line-ending warnings only).
- New regression cases cover generic/logged errors, sanitized validation input, generic preview failures, public provider redaction, preserved operator diagnostics, expired-bucket pruning, bounded key count, thread safety, forwarding-header independence, successful generated explanations, secret-bearing provider failures, invalid provider responses, deterministic fallback, and disabled explanations, in addition to Task 1 path/raw-report/diagnostics/rate-limit checks.

## Frozen behavior that must remain unchanged

- Profile threshold `0.1229657772056629`
- Transaction threshold `0.6220235228538513`
- Decision threshold `0.12614040083091066`
- Transaction frozen-τ precision `0.1966835559649931`, recall `0.37787610619469025`, F1 `0.25870948197515903`
- Keras `@0.5` precision `0.16449840366840363`, recall `0.5035398006439209`
- Deterministic Python `Coordinator`; educational policy layered above frozen Decision output
- `no_history` is never turned into a zero-risk score
- `TARGET`, raw datasets, feature values, and raw artifacts are never sent to the explanation service

## Minimum production gate checklist

1. Pin Python dependencies; use `npm ci` for the frontend.
2. Provision artifacts/data and prove `inference_ready` for all three agents with a live diagnostics refresh.
3. Keep the implemented operator-only diagnostics and in-process rate limits; add the authenticated edge/TLS boundary and proxy-level limits for multi-worker deployments.
4. Keep `project_root` and raw metric reports redacted in public responses.
5. Set exact CORS origins and the production `/api` routing/base URL.
6. Explicitly choose fallback-only or configured Ollama; if configured, test the live provider path.
7. Build from source; the stale `frontend.zip` was removed and must not be restored.
8. Retain the educational-use warning; this is not a validated lending product.

## Known untested limitations

- Rate limiting is in-process only; it does not coordinate across workers or hosts, and client forwarding headers are intentionally ignored. A trusted proxy must overwrite those headers and enforce the same limits at the edge.
- Bounded key eviction can reset the window of a rarely seen client under high cardinality; use edge limiting when fair per-client accounting is required.
- `OPERATOR_TOKEN` is a shared bearer secret with no per-user identity or audit log. Rotate it through deployment secrets and keep it out of source control.
- If a provider is configured, generated explanation prose still comes from that provider. It is validated and rendered as text, and cannot change frozen probabilities, thresholds, classes or recommendations; if that text is unacceptable for a deployment, keep the provider unset.
- `GLB-RESP-10`: true mobile device emulation was not performed.
- `AST-PROV-13`: the configured live LLM path was not exercised because the provider remains intentionally unconfigured.

## Static frontend preview status (GitHub Pages)

- `.github/workflows/deploy-pages.yml` builds only `frontend/` with `npm ci` and `npm run build -- --base=/projet-DM/`, then publishes `frontend/dist` with the official GitHub Pages Actions. Manual `workflow_dispatch` and pushes to `main` are supported.
- The recorded deployment verification used the exact deployment base path `/projet-DM/` and succeeded with `dist/index.html` referencing `/projet-DM/assets/...`. The fresh cleanup verification ran `npm run build` without that optional base argument; current `dist/index.html` again references `/assets/...`.
- This is a static frontend preview only. No backend, model artifact, dataset, or `.env` is bundled; the stale `frontend.zip` was removed. Backend-dependent actions fail visibly unless `VITE_API_BASE_URL` is set to a real API origin (as a non-secret repository variable) or `/api` is routed to a real backend by a reverse proxy.
