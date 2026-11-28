# QA remediation report

Date: 2026-11-28
Scope: the 11 confirmed defects from the 117-check audit (104 PASS, 11 FAIL, 2 NOT TESTED).
Outcome: all 11 defects have a code, documentation, or evidence correction; automated suites and a real-browser pass are green. No deployment was performed.

## Summary

| Area | Before | After |
|---|---:|---:|
| Backend pytest | 160 passed | **167 passed**, 1 dependency deprecation warning |
| Frontend Vitest | 29 passed / 6 files | **39 passed / 9 files** |
| TypeScript typecheck | clean | clean |
| Production build | clean | clean (`2612` modules) |
| `git diff --check` | clean apart from CRLF notices | exit `0`, no whitespace errors |
| Git index | empty | empty; nothing staged, committed, pushed, or merged |
| `frontend.zip` | `46,478,013` bytes | unchanged at QA time (SHA-256 `A527172F1C63906E598EA92AFEB709B316DED61867D315957C79A3CF803712CD`); removed during pre-submission cleanup |

## Defect-by-defect correction

| ID | Reproduced failure | Smallest correction | Regression evidence |
|---|---|---|---|
| `AST-BTN-06` | Switching snapshots while an explanation was in flight left the button in `Explainingâ€¦` and allowed a stale result to overwrite the new selection. | Added a generation-guarded reducer in `frontend/src/explanationState.ts`; `AssistantPage.tsx` now uses it and clears loading/error/explanation on snapshot change. | `frontend/src/explanationState.test.ts`; real browser: with a deliberately delayed response, switching snapshots immediately cleared `Explainingâ€¦`, disabled state, error, and fallback; the stale response did not appear. |
| `AST-PRIV-01` | The captured request body contained `snapshot.application_validation.features.AMT_INCOME_TOTAL: 121500`. | `frontend/src/explanationContract.ts` allowlists only frozen stage fields; `backend/schemas.py` adds `ExplanationStage`, `ExplanationPolicy`, `ExplanationSnapshot`, and `AssistantRequest` with `extra="forbid"`. | `frontend/src/explanationContract.test.ts`, `frontend/src/api.test.ts`, `tests/test_platform_api.py`; real browser network body contained only the six permitted snapshot blocks and no feature names, `121500`, `CODE_GENDER`, `TARGET`, or validation payload. HTTP 200 with deterministic fallback. |
| `XPR-SEL-08` | `Detail` scale still showed `0.000, 0.250, 0.500, 0.750, 1.000`. | `frontend/src/pages/ExperimentPage.tsx` sets the numeric `XAxis` domain from the saved probability; `thresholdChartDomain` clamps to `[p - 0.1, p + 0.1]` and `allowDataOverflow` prevents Recharts from widening it. | `frontend/src/experimentHelpers.test.ts`; real browser: for saved probability `5.828418%`, `Detail` ticks were `0.000â€“0.158` while `Full` remained `0.0â€“1.0`. |
| `ASS-DETAIL-01` | A preprocessing preview survived an edit to the applicant record. | `frontend/src/previewState.ts` adds pure invalidation/generation guards; `AssessPage.tsx` invalidates on `application`/`history` changes and ignores stale responses. | `frontend/src/previewState.test.ts`; real browser: `1 in â†’ 311 out` was present after preview and disappeared after changing `CODE_GENDER` to `M`. |
| `GLB-LAY-17` | Compact mode left `.panel` padding at `28px`. | `preferences.ts` exposes `densityClass`; `Layout.tsx` applies `compact-density`; `index.css` scopes compact panel/main/grid spacing overrides. | `frontend/src/preferences.test.ts`; real browser: compact `panel 18px`, `main 20px 24px`; off: `panel 28px`, `main 36px 32px`. |
| `GLB-LAY-01` | The skip link changed the route hash to `#main-content` and did not focus `<main>`. | `frontend/src/a11y.ts` calls `preventDefault()`, focuses `<main>`, and scrolls to it; `Layout.tsx` supplies a ref, `tabIndex={-1}`, and the click handler. | `frontend/src/a11y.test.ts`; real browser: route stayed `#/system`, active element became `main-content`, `main.tabIndex === -1`. |
| `DOC-CATALOG-02` | The catalog claimed a universal `8.07%` positive class. | `backend/catalog.py` now reports Profile/Decision `8.07%` and Transaction `8.67%` separately, with `positive_count` and `positive_rate` on the transaction test block. | `tests/test_platform_api.py` asserts both rates, `positive_count == 1130`, and `positive_rate == 1130 / 13036`. |
| `COORD-STATUS-01` | A degraded Transaction Agent with a predicted final probability was reported as `completed`. | `agents/coordinator/coordinator.py` now requires a predicted final result **and** all stage statuses in `{valid, valid_with_warnings, predicted, no_history}` for `completed`; otherwise `degraded`. | `agents/coordinator/tests/test_coordinator.py` covers the degraded-transaction case and the normal `no_history` completion case. |
| `POLICY-FLAG-01` | `POLICY_MANUAL_REVIEW_ON_UNAVAILABLE` was reserved but ignored. | `agents/coordinator/policy.py` implements the documented default: a degraded upstream stage forces `manual_review`; opting out records the stage in the reason but keeps the frozen probability rule; a missing final probability can never be overridden. `docs/business_policy.md` and `.env.example` were updated. | `agents/coordinator/tests/test_policy.py` covers default, opt-out, missing-probability, and environment parsing. |
| `DOC-API-01` | `docs/api.md` listed 7 of 16 registered routes and did not explain both error shapes. | Rewrote the reference with all 16 routes, both `{"error","message"}` and `{"detail"}` contracts, status semantics, request/response examples, CORS, and diagnostics behavior. | `tests/test_platform_api.py` compares the document against `app.routes`, asserts 16 paths, both error shapes, and `evaluation_status`/`degraded` wording. |
| `DEPLOY-RISK-01` | No separate readiness assessment existed for deployment-sensitive behavior. | Added `DEPLOYMENT_READINESS_REPORT.md`; no deploy, configuration change, or artifact generation was performed. | Report cross-references live code and observed local behavior and gives explicit production gates. |

## Real-browser verification

Verification used `http://localhost:5173` (`127.0.0.1:5173` is refused in this browser environment) against the restarted local API. In addition to the checks in the table:

- All six workspaces loaded in sequence with six primary navigation buttons present.
- Final console errors: `[]`. Final failed network requests: `[]` (46 requests observed on the clean pass).
- The Assistant response was a grounded deterministic fallback and copied the frozen `approve` recommendation.
- A transient HTTP 422 was seen once against the stale pre-fix uvicorn process. After restarting that local process to load the fixed schema, the same request returned HTTP 200; the final clean pass had no failed requests.

Browser behavior was not inferred from unit tests alone.

## Validation commands

```powershell
.venv313\Scripts\python.exe -m pytest -q
cd frontend
npm run test
npm run typecheck
npm run build
cd ..
git diff --check
```

All passed. `git diff --check` emitted only Git's `LF will be replaced by CRLF` notices and exited `0`.

## Preserved invariants

- Six workspaces and hash navigation remain intact.
- Visual design, palette, panel layout, and preference behavior remain recognizable; compact density is scoped CSS, not a redesign.
- Deterministic Python `Coordinator` remains authoritative; no LangGraph migration.
- Frozen thresholds, saved metrics, model artifacts, notebooks, datasets, and transaction GRU frozen-Ï„ versus Keras `@0.5` metrics were not changed.
- Synthetic generation remains deterministic and label-free.
- Experiment comparisons, Assistant fallback, diagnostics, and preferences continue to work.
- `TARGET` remains rejected client-side and server-side; explanation requests now carry only frozen outputs.

## Remaining limitations

- `GLB-RESP-10`: true mobile device emulation was not performed; only the available desktop browser/viewport was used.
- `AST-PROV-13`: the live configured LLM response path was not exercised because the provider is intentionally unconfigured and must remain so for this task. The deterministic fallback path was verified in the browser.
