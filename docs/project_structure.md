> **Status note.** Updated after the pre-submission cleanup. The five retained notebooks are listed below. Three zero-cell notebooks, the empty legacy Flask scaffold, and two zero-byte test placeholders were removed because they contained no work. The older “planned” labels that once appeared here were historical; the agents, coordinator, backend, and frontend are implemented. See [architecture.md](architecture.md) and the root [README.md](../README.md).

# Project Structure & Artifact Reference

## 1. Notebook Organization

| Notebook | Current location | Role | Saved state |
|---|---|---|---|
| `01_home_credit_exploration.ipynb` | `notebooks/01_home_credit_exploration.ipynb` | Shared EDA and raw-to-monthly credit-card aggregation | EXECUTED with saved outputs |
| `02_data_cleaning.ipynb` | `notebooks/02_data_cleaning.ipynb` | Cleaning, leakage-free split, and preprocessing design | 60 cells; no saved outputs; intentionally preserved |
| `03_rnn_transactions.ipynb` | `agents/transaction_agent/notebooks/03_rnn_transactions.ipynb` | Transaction GRU training, threshold tuning, and test evaluation | EXECUTED with saved outputs |
| `04_random_forest_profile.ipynb` | `agents/profile_agent/notebooks/04_random_forest_profile.ipynb` | Profile Random Forest development | EXECUTED with saved outputs |
| `05_logistic_regression.ipynb` | `agents/decision_agent/notebooks/05_logistic_regression.ipynb` | Decision Logistic Regression meta-model and OOF workflow | EXECUTED with saved outputs |

Removed before submission:

| Former notebook | Former location | Reason |
|---|---|---|
| `06_fraud_detection.ipynb` | `notebooks/experiments/06_fraud_detection.ipynb` | Zero cells; no experiment was executed or saved |
| `07_model_evaluation.ipynb` | `notebooks/evaluation/07_model_evaluation.ipynb` | Zero cells; no evaluation was executed or saved |
| `08_multi_agent_testing.ipynb` | `notebooks/integration/08_multi_agent_testing.ipynb` | Zero cells; no integration test was executed or saved |

`data/raw/creditcard.csv` remains as auxiliary fraud data. Its presence does not imply a completed fraud experiment.

## 2. Agent Structure (`agents/`)

1. `agents/application_agent/` — IMPLEMENTED; records validation and feature preparation.
2. `agents/transaction_agent/` — IMPLEMENTED and EXECUTED; GRU inference, preprocessing, tests, prompts, and saved notebook. The optional LLM adapter lives in `src/common/`, not in a removed `llm/` subpackage.
3. `agents/profile_agent/` — IMPLEMENTED and EXECUTED; Random Forest inference, preprocessing, tests, and saved notebook.
4. `agents/decision_agent/` — IMPLEMENTED and EXECUTED; Logistic Regression meta-model, OOF pipeline, tests, and saved notebook.
5. `agents/coordinator/` — IMPLEMENTED; deterministic orchestration and educational business policy. LangGraph was evaluated and deliberately not used; see [orchestration_decision.md](orchestration_decision.md).

## 3. Data & Model Artifacts

- `data/raw/`: original Home Credit CSVs and auxiliary `creditcard.csv`.
- `data/processed/`: canonical and rebuilt `credit_card_monthly.parquet` (byte-identical) plus the corrupted backup retained as recovery evidence.
- `models/transaction_agent/`: canonical GRU, scaler, preprocessing config, split IDs, final evaluation, plus duplicate `final/` and training-history directories. Training checkpoints remain as provenance and are not used by runtime inference.
- `models/profile_agent/`: Random Forest model, preprocessor, config, metrics, importance CSV, plots, split IDs, and archival bundles.
- `models/decision_agent/`: Logistic Regression pipeline, config, metrics, manifest, threshold curve, and `oof_cache/` provenance. OOF files are not runtime inference inputs.
- `frontend/src/`: authoritative React/TypeScript source. `frontend/dist/` is regenerated build output. The stale `frontend.zip` archive was removed; see [repository_cleanup.md](repository_cleanup.md).
- Zero-byte `.gitkeep` files are retained where Git needs to preserve otherwise empty or gitignored directories. Zero-byte `__init__.py` files are package markers.

## 4. Intentionally excluded

- Empty legacy `website/` Flask scaffold and its unused `flask` dependency.
- `WEBSITE_DIR` path constant referencing the removed scaffold.
- Empty experiment/evaluation/integration notebooks `06`, `07`, and `08`.
- Zero-byte root test placeholders `tests/test_agents.py` and `tests/test_preprocessing.py`.

These removals do not hide missing results: no deleted notebook had cells or saved outputs, and neither deleted test module contained a test. The stale `frontend.zip` was also removed because source files and the lockfile are sufficient to reproduce the frontend. Genuine limitations remain documented in [README.md](../README.md), [HANDOFF.md](../HANDOFF.md), [repository_cleanup.md](repository_cleanup.md), and `documentation/technical_encyclopedia/`.

## 5. Status vocabulary

| Label | Meaning |
|---|---|
| IMPLEMENTED | Source or artifact exists in the repository |
| EXECUTED | Saved evidence shows the workflow ran at an earlier time |
| TESTED | A recorded test run exists; a fresh rerun is reported separately |
| PLANNED | Proposed work, not claimed as completed |
| INCOMPLETE | File or component exists but lacks promised content |
| NOT VERIFIED | Cannot be checked locally without execution, network, or external access |
