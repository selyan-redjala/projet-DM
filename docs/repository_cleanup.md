# Repository cleanup before academic submission

Date: 2026-11-28

Scope: remove only files conclusively identified as empty, unused placeholders, obsolete scaffolding, or stale generated duplicates. No model, dataset, threshold, metric, notebook with cells, working implementation, or training workflow was changed. Nothing was committed, pushed, merged, or deployed.

## 1. Deleted files

| Deleted path | Bytes before deletion | Reason |
|---|---:|---|
| `tests/test_agents.py` | 0 | Zero-byte test placeholder; contained no test. |
| `tests/test_preprocessing.py` | 0 | Zero-byte test placeholder; contained no test. |
| `notebooks/experiments/06_fraud_detection.ipynb` | 223 | Valid notebook JSON with zero cells; no experiment, code, output, or metric. |
| `notebooks/evaluation/07_model_evaluation.ipynb` | 223 | Valid notebook JSON with zero cells; no evaluation code or result. |
| `notebooks/integration/08_multi_agent_testing.ipynb` | 223 | Valid notebook JSON with zero cells; no integration test code or result. |
| `website/app.py` | 0 | Empty file in the abandoned Flask scaffold. |
| `website/static/css/style.css` | 0 | Empty file in the abandoned Flask scaffold. |
| `website/static/js/script.js` | 0 | Empty file in the abandoned Flask scaffold. |
| `website/templates/assessment.html` | 0 | Empty file in the abandoned Flask scaffold. |
| `website/templates/index.html` | 0 | Empty file in the abandoned Flask scaffold. |
| `website/templates/results.html` | 0 | Empty file in the abandoned Flask scaffold. |
| `frontend.zip` | 46,478,013 | Untracked, stale distribution archive documented as not required or deployable; source and lockfile are authoritative. |

The now-empty `website/` and notebook subdirectories were also removed. Repository-wide searches found no import, test, workflow, configuration, or active documentation dependency on these files.

## 2. Files deliberately preserved

| Preserved item | Why |
|---|---|
| `data/raw/.gitkeep`, `data/processed/.gitkeep` | Preserve directories whose large data files are Git-ignored. |
| `docs/diagrams/.gitkeep`, `reports/figures/.gitkeep`, `reports/metrics/.gitkeep` | Preserve conventional output directories; they are incomplete but harmless. |
| `models/transaction_agent/.gitkeep`, `models/profile_agent/.gitkeep`, `models/decision_agent/.gitkeep` | Preserve model directories whose binaries are Git-ignored in a fresh clone. |
| `src/__init__.py`, `tests/__init__.py` | Zero-byte Python package markers required for stable imports. |
| `notebooks/02_data_cleaning.ipynb` | Contains 60 cells of real development work. It has no saved execution outputs, which is a provenance limitation, not grounds for deletion. |
| `data/processed/credit_card_monthly_rebuilt.parquet` | Byte-identical rebuild evidence for the canonical dataset. |
| `data/processed/credit_card_monthly_corrupted_backup.parquet` | Recovery/incident evidence; retained despite being unreadable. |
| OOF caches, duplicate split IDs, final/training artifact copies, and epoch checkpoints | Frozen model provenance or alternate runtime layouts; not runtime waste merely because the current inference path uses one canonical copy. |
| Vite-generated small JS chunks in `frontend/dist/` | Legitimate generated chunks, not placeholder source files. |
| `src/common/llm_base.py` safe placeholder strings and test fixture placeholder bytes | Intentional safety/test constructs inside working modules, not empty files. |

## 3. Verification performed

| Check | Command | Result |
|---|---|---|
| Python tests | `.venv313\Scripts\python.exe -m pytest -q` | `196 passed`, 1 Starlette/httpx deprecation warning, 32.55 s |
| Frontend tests | `npm test` in `frontend/` | `39 passed` in 9 test files, 2.30 s |
| TypeScript typecheck | `npm run typecheck` in `frontend/` | clean; no output errors |
| Frontend production build | `npm run build` in `frontend/` | succeeded; 2,612 modules transformed |
| Deleted-file references | repository-wide text search | no active imports, scripts, workflows, tests, or config references; remaining notes explicitly describe removal |
| Notebook JSON parse | read-only parse of all retained notebooks | 5 retained notebooks; 339 cells; no zero-cell notebook remains |
| Project file inventory | read-only filesystem walk | 329 retained project-owned files after cleanup |

No training notebook was executed, no model was retrained, and no dataset, model weight, threshold, metric, or original implementation logic was modified.

## 4. Status of removed versus incomplete work

The deleted notebooks contained no cells; the deleted test modules contained no tests; and the deleted Flask scaffold files were empty. Their removal removes no experimental result. Genuine incomplete or unverified components remain documented rather than hidden: see `docs/project_structure.md`, `HANDOFF.md`, `QA_REMEDIATION_REPORT.md`, `DEPLOYMENT_READINESS_REPORT.md`, and `documentation/technical_encyclopedia/documentation_audit.md`.

## 5. Supporting changes

- `src/common/config.py`: removed the unused `WEBSITE_DIR` constant.
- `requirements.txt`: removed the unused `flask` dependency.
- `README.md`, `HANDOFF.md`, `docs/project_structure.md`, `docs/llm_architecture.md`, and `docs/data_and_leakage_rules.md`: updated status and structure notes.
- `documentation/technical_encyclopedia/`: regenerated inventories, notebook index, encyclopedia Markdown, audit, and PDF.
