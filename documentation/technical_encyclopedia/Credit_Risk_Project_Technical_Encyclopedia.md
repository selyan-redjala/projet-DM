# Credit Risk Multi-Agent Project Technical Encyclopedia

**Subtitle:** Datasets · Agents · Platform · Evidence · Defense  
**Project:** Octroi Décentralisé de Crédit & Analyse de Solvabilité / Decentralized Credit Allocation & Creditworthiness Analysis  
**Repository:** `https://github.com/selyan-redjala/projet-DM`  
**Local workspace inspected:** `C:\Users\lenovo\Documents\credit_risk_multi_agent`  
**Documentation date:** 28 November 2026  
**Documentation mode:** read-only audit; no retraining, no execution of training notebooks, no artifact changes, no deployment, no commit/push/merge.

---

## How to read this encyclopedia

This document is a technical encyclopedia, not a promotional report. Every important claim is tied to a file, saved notebook output, configuration value, or recorded execution. The companion files are:

| Companion | Purpose |
|---|---|
| `project_file_inventory.md` | Exhaustive inventory of 330 retained project-owned files with byte sizes and Git state |
| `notebook_cell_index.md` | Cell-by-cell mechanical index of all eight `.ipynb` files, including saved-output evidence |
| `documentation_audit.md` | Inspected files, inaccessible files, verified/unverified results, contradictions, gaps, and assumptions |

### Status vocabulary

| Status | Meaning in this document |
|---|---|
| `IMPLEMENTED` | The source, configuration, or artifact exists and its role was read directly. |
| `EXECUTED` | Saved notebook outputs or a recorded command output show that work ran earlier. |
| `TESTED` | A recorded automated or browser verification exists; this documentation pass did not re-run it. |
| `PLANNED` | A document describes intended work not present as an implemented component. |
| `INCOMPLETE` | A file/component exists but is empty, a placeholder, or lacks promised content. |
| `NOT VERIFIED` | The claim cannot be checked locally without execution, network access, or external deployment access. |

### Evidence rule

> A documented metric is reported as a **recorded historical result** when its source is `HANDOFF.md`, a saved evaluation JSON, or a saved notebook output. It is not represented as a new measurement produced while writing this encyclopedia.

### Frozen-model rule

The Transaction GRU, Profile Random Forest, Decision Logistic Regression, and their selected thresholds are treated as frozen. The integration work deliberately did not retrain models, clear notebook outputs, change thresholds, or regenerate artifacts.

---

## Chapter 1 — Project charter, scope, and evidence discipline

### 1.1 What the project is

The project is an educational multi-agent machine-learning application for estimating default risk for Home Credit loan applicants. It separates the assessment into specialized components rather than relying on a single monolithic classifier.

The target is binary:

- `TARGET = 0`: no recorded payment difficulties.
- `TARGET = 1`: recorded payment difficulties.

The main applicant population contains 307,511 applicants and 122 columns. The class distribution is 282,686 negatives (91.93%) and 24,825 positives (8.07%), according to `HANDOFF.md` §4.2 and saved outputs in `notebooks/01_home_credit_exploration.ipynb`.

### 1.2 What the project is not

It is **not** a validated production lending system. It does **not**:

- make legally or operationally validated credit decisions;
- use the LLM to calculate or change a probability, threshold, class, or policy recommendation;
- expose provider/model/internal details to public API callers;
- require Ollama or any API key for deterministic operation;
- provide a publicly hosted backend in the current workspace.

The educational policy is a demonstration layer above frozen model outputs, documented in `docs/business_policy.md` and implemented in `agents/coordinator/policy.py`.

### 1.3 Contributor attribution

`HANDOFF.md` §2 records:

| Contributor | Recorded responsibility |
|---|---|
| Yasmine Boudjellil | Transaction Agent: monthly transaction preparation, GRU notebook, sequence construction, preprocessing, training, evaluation, artifacts, implementation |
| Selyan Redjala | Profile Agent: applicant-level preparation, feature engineering, preprocessing, Random Forest work, artifacts, implementation, documentation, tests |
| Mohamed Amine | Decision Agent: OOF meta-data pipeline, Logistic Regression selection, threshold selection, evaluation, implementation, tests, artifacts |

This encyclopedia preserves that attribution and gives each agent a dedicated chapter.

### 1.4 Source hierarchy used

1. Current source and configuration files for implementation state.
2. Saved JSON/manifest artifacts for exact metrics and thresholds.
3. Saved notebook cells/outputs for training/evaluation provenance.
4. `HANDOFF.md` and reports for history and recorded QA.
5. External URLs and Drive paths only as documented claims, not verified facts.

### 1.5 High-level status matrix

| Component | Status | Note |
|---|---|---|
| Application Agent | IMPLEMENTED / TESTED | Intake validation; no predictive model |
| Transaction Agent | IMPLEMENTED / EXECUTED | GRU artifacts and saved metrics present |
| Profile Agent | IMPLEMENTED / EXECUTED | RF artifacts and saved metrics present |
| Decision Agent | IMPLEMENTED / EXECUTED | LR pipeline, OOF cache, and metrics present |
| Coordinator | IMPLEMENTED / TESTED | Deterministic Python; LangGraph not used |
| Educational policy | IMPLEMENTED / TESTED | Separate from model classification threshold |
| Explanation layer | IMPLEMENTED | Optional provider; deterministic fallback |
| FastAPI backend | IMPLEMENTED / TESTED | 16 routes; security hardening present |
| React frontend | IMPLEMENTED / TESTED | Six workspaces; production build recorded |
| Full hosting | PLANNED / NOT VERIFIED | Static frontend preview only; backend local |
| Production readiness | NOT READY | Deployment gates remain open |

---

## Chapter 2 — System topology and component boundaries

```mermaid
flowchart LR
  U["Applicant / operator"]
  FE["React frontend<br/>six workspaces"]
  API["FastAPI backend<br/>schemas + security"]
  AA["Application Agent<br/>validate + prepare"]
  PA["Profile Agent<br/>Random Forest"]
  TA["Transaction Agent<br/>GRU or no_history"]
  DA["Decision Agent<br/>Logistic Regression"]
  POL["BusinessPolicy<br/>educational action"]
  EXP["ExplanationService<br/>frozen context"]
  ART["Frozen artifacts<br/>models + data"]

  U --> FE
  FE --> API
  API --> AA
  AA --> PA
  AA --> TA
  PA --> DA
  TA --> DA
  DA --> POL
  POL --> EXP
  EXP --> API
  API --> FE
  ART --> PA
  ART --> TA
  ART --> DA
```

### 2.1 Component responsibilities

| Component | Input | Output | May not do |
|---|---|---|---|
| Application Agent | Raw applicant-shaped mapping | Validated profile features, errors, warnings | Train a model; read `TARGET`; calculate default probability |
| Profile Agent | Applicant profile fields | Random Forest probability, class, anomaly metadata | Use `SK_ID_CURR` or `TARGET`; refit final preprocessor at inference |
| Transaction Agent | Monthly or raw credit-card records | GRU probability or explicit `no_history`/`model_unavailable` | Treat no history as zero risk; fabricate probability |
| Decision Agent | Profile probability, transaction probability, history flag | Meta-model probability and class | Implement business approval policy; use ID/target as features |
| Coordinator | Structured request | Stage statuses, final decision, policy, explanation | Alter frozen probabilities or thresholds |
| BusinessPolicy | Final probability/threshold and stage health | Educational recommendation | Change model probability or threshold |
| ExplanationService | Frozen snapshot | Grounded explanation | Predict, tune, or override policy |
| FastAPI | HTTP request | Validated JSON response | Accept `TARGET` as an input feature |
| React frontend | User interaction | API calls and rendered state | Invent initial prediction scores |

### 2.2 Deterministic orchestration decision

`docs/orchestration_decision.md` and `agents/coordinator/coordinator.py` explicitly state that LangGraph was evaluated and not adopted. The implemented coordinator is a fixed Python sequence with one conditional branch for transaction history. Revisit conditions include asynchronous/resumable execution, cyclic or dynamic graphs, human-in-the-loop workflows, and multiple branching strategies.

### 2.3 Request lifecycle

1. FastAPI validates the request schema and rejects prediction payloads containing `TARGET`.
2. The coordinator lazily initializes agents, avoiding eager TensorFlow import at API module import.
3. Application validation produces `valid`, `valid_with_warnings`, or `invalid`.
4. Profile and Transaction agents run; absent history is preserved as `no_history`.
5. Decision Agent runs only when its three-feature contract can be satisfied.
6. BusinessPolicy applies fixed educational margins to the frozen decision probability.
7. ExplanationService builds a frozen context and calls either the configured provider or deterministic fallback.
8. Backend redaction removes provider/model/internal details from public responses.

---

## Chapter 3 — Repository inventory and environment

### 3.1 Repository state at audit time

| Item | Observed value | Evidence |
|---|---|---|
| Branch | `main` | `git branch --show-current` |
| Latest commit | `b47766a docs: update project handoff and deployment readiness` | `git log --oneline -12` |
| PR #3 merge | `fb8ae3f Merge pull request #3 from selyan-redjala/feature/platform-completion` | local history |
| Platform commit | `dc39872 feat(platform): harden API and configure GitHub Pages preview` | local history |
| Working tree | after cleanup: modified tracked documentation/config/requirements, deleted tracked placeholders/scaffold files, and untracked `documentation/`; no `frontend.zip` remains | `git status --short` |
| Project-owned files | 330 retained files after cleanup and after excluding environments/caches | `project_file_inventory.md` |
| Tracked files | 164 in the Git index before the uncommitted cleanup deletions | `git ls-files` |

### 3.2 Directory map

```text
agents/
  application_agent/   intake validation, tests, README
  coordinator/         deterministic orchestration, policy, tests
  transaction_agent/   GRU inference, preprocessing, tests, prompt, notebook
  profile_agent/       Random Forest inference, preprocessing, tests, notebook
  decision_agent/      Logistic Regression inference, OOF pipeline, tests, notebook
backend/               FastAPI app, schemas, security, diagnostics, catalog, demo, synthetic, metrics
frontend/              React + TypeScript application and tests
src/common/            path config, LLM contract, Ollama adapter, explanation service
data/raw/              large raw Home Credit and auxiliary CSVs
data/processed/        monthly Parquet datasets and backups
models/                frozen model/preprocessing/split/evaluation artifacts
notebooks/             shared exploration and cleaning notebooks
docs/                  architecture, API, policy, data rules, scenarios, LLM notes
tests/                 platform, security, explanation, provenance tests
```

The obsolete `website/` scaffold, three zero-cell notebooks, two zero-byte test modules, and stale untracked `frontend.zip` were removed before submission. No active source, test, or documentation reference depends on them.

### 3.3 Python environment

`requirements.txt` now declares 16 package names with no version pins: `pandas`, `numpy`, `matplotlib`, `seaborn`, `scikit-learn`, `pyarrow`, `joblib`, `tensorflow`, `jupyter`, `ipykernel`, `fastapi`, `uvicorn[standard]`, `pydantic`, `python-dotenv`, `httpx`, `pytest`.

The local `.venv313` metadata showed these key resolved versions:

| Package | Version |
|---|---|
| Python | 3.13.12 |
| TensorFlow | 2.21.0 |
| Keras | 3.15.1 |
| FastAPI | 0.165.0 |
| Starlette | 1.10.0 |
| Pydantic | 2.14.4 |
| pandas | 3.1.1 |
| NumPy | 2.5.5 |
| scikit-learn | 1.6.1 |
| uvicorn | 0.54.0 |
| httpx | 0.28.1 |
| pyarrow | 26.0.1 |
| joblib | 1.6.0 |
| pytest | 9.2.0 |

The Decision Agent configuration records a different Colab/training environment: Python 3.13.16, scikit-learn 1.6.1, NumPy 2.4.6, pandas 2.2.3. This is a separate recorded environment, not a contradiction.

`flask` and the unused `WEBSITE_DIR` constant were removed with the legacy scaffold. The implemented interface remains FastAPI plus React.

### 3.4 Frontend environment

`frontend/package.json` declares scripts `dev`, `build`, `preview`, `test`, and `typecheck`. `package-lock.json` v3 resolves the installed versions:

| Package | Declared | Locked |
|---|---|---|
| react | `^19.1.0` | 19.3.1 |
| react-dom | `^19.1.0` | 19.3.1 |
| recharts | `^3.1.0` | 3.11.2 |
| framer-motion | `^12.23.0` | 12.43.0 |
| lucide-react | `^0.468.0` | 0.468.0 |
| @tailwindcss/vite | `^4.1.0` | 4.3.5 |
| tailwindcss | `^4.1.0` | 4.3.5 |
| @vitejs/plugin-react | `^4.7.0` | 4.7.0 |
| typescript | `^5.9.0` | 5.9.3 |
| vite | `^7.1.0` | 7.3.8 |
| vitest | `^3.2.0` | 3.2.7 |

### 3.5 Environment variables

| Variable | Example/default | Role | Caution |
|---|---|---|---|
| `LLM_PROVIDER` | `.env.example` sets `ollama` | Enables Ollama adapter only when `ollama` and model set | Docs recommend leaving unset for offline operation |
| `OLLAMA_MODEL` | `llama3.2` | Provider model name | Empty disables provider |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Provider endpoint | Live path not verified in final QA |
| `OLLAMA_TIMEOUT_SECONDS` | `20` | Request timeout | Diagnostics reachability uses a 5 s clamp |
| `POLICY_APPROVE_MARGIN` | `0.02` | Approve at or below `threshold - margin` | Valid range `[0, 0.5)` |
| `POLICY_REJECT_MARGIN` | `0.05` | Reject at or above `threshold + margin` | Valid range `[0, 0.5)` |
| `POLICY_MANUAL_REVIEW_ON_UNAVAILABLE` | `true` | Route degraded stages to manual review | Cannot override a missing final probability |
| `OPERATOR_TOKEN` | unset in example | Bearer token for diagnostics | Shared secret; fails closed when unset |
| `RATE_LIMIT_*_PER_MINUTE` | 30/60/60/15/10 | In-process throttles | Process-local; not shared across workers |
| `CORS_ORIGINS` | two localhost:5173 origins | Browser origins allowed by backend | Must be configured for real deployment |
| `VITE_API_BASE_URL` | `/api` comment | Build-time frontend API base | Must match deployed backend |
| `DECISION_AGENT_PROJECT_ROOT` | not in example | Decision artifact root override | Explicit constructor argument has priority |

### 3.6 External location

`HANDOFF.md` refers to `/content/drive/MyDrive/credit_risk_project/` for Colab and some trained artifacts. No Drive mount was available (`C:\content\drive` absent, `G:\` absent, only `C:` exposed). Drive-only files are `NOT VERIFIED` in this encyclopedia.

---

## Chapter 4 — Datasets and data governance

### 4.1 Dataset roles

| Path | Bytes | Role | Status |
|---|---:|---|---|
| `data/raw/application_train.csv` | 166,133,370 | Applicant-level rows, identifier, target, profile features | Present locally |
| `data/raw/credit_card_balance.csv` | 424,582,605 | Monthly credit-card behavior for Transaction Agent | Present locally |
| `data/raw/installments_payments.csv` | 723,118,349 | Installment history; downloaded but not central to final agents | Present locally |
| `data/raw/HomeCredit_columns_description.csv` | 37,383 | Column dictionary | Present locally |
| `data/raw/creditcard.csv` | 150,828,752 | Separate auxiliary fraud dataset | Present locally; not in final pipeline |
| `data/processed/credit_card_monthly.parquet` | 48,166,981 | Canonical processed monthly dataset used by Transaction work | VERIFIED readable by metadata; 3,833,171 × 28 |
| `data/processed/credit_card_monthly_rebuilt.parquet` | 48,166,981 | Rebuilt copy from `scripts/rebuild_monthly_dataset.py` | VERIFIED byte-identical to canonical file |
| `data/processed/credit_card_monthly_corrupted_backup.parquet` | 75,080,260 | Backup preserved during Parquet issue | VERIFIED unusable; metadata read fails |

### 4.2 Population facts

| Fact | Value | Source |
|---|---:|---|
| Applicants | 307,511 | `HANDOFF.md` §4.2; notebook 01 saved outputs |
| Columns in application data | 122 | same |
| `TARGET = 0` | 282,686 / 91.93% | same |
| `TARGET = 1` | 24,825 / 8.07% | same |
| Applicants with eligible credit-card history | 86,905 | `HANDOFF.md` §4.3; notebook 01 saved output |
| Applicants without eligible history | 220,606 | same |
| Monthly credit-card rows loaded in exploration | 3,840,312 | notebook 01 saved output |

### 4.3 Governance rules

1. `SK_ID_CURR` is an alignment key, never a predictive feature.
2. `TARGET` is never accepted as an inference feature; the Application Agent and backend schema reject it.
3. Preprocessing parameters are fitted on training data only.
4. No applicant may appear in more than one split.
5. Predictions are aligned by applicant ID.
6. `no_history` is a data-availability state, not zero risk.
7. `model_unavailable` is an operational state, not normal missing history.
8. Test data is reserved for final evaluation; thresholds are selected on validation data.

### 4.4 Auxiliary fraud data

`creditcard.csv` is a separate fraud-detection dataset. The former `06_fraud_detection.ipynb` notebook was a zero-cell placeholder and was removed; no executed fraud experiment can be attributed to this workspace.

### 4.5 Read-only dataset metadata verification

| Dataset | Verified observation | Role interpretation |
|---|---|---|
| `data/raw/application_train.csv` | 307,511 rows and 122 columns; `TARGET=0` 282,686 (91.93%), `TARGET=1` 24,825 (8.07%); SHA-256 `52E96B89...784F5F` | Canonical source for Profile, Decision, demo, and catalog |
| `data/raw/credit_card_balance.csv` | Header read; eligible applicant population recorded as 86,905 | Source for monthly credit-card sequences |
| `data/raw/creditcard.csv` | Header `Time,V1..V28,Amount,Class` | Auxiliary fraud experiment only; not used by runtime agents |
| `data/raw/installments_payments.csv` | Header read only; no implemented runtime loader reference found | Downloaded source, not part of the final agent pipeline |
| `data/raw/HomeCredit_columns_description.csv` | Field dictionary; `TARGET` is skipped by the catalog | Catalog description source |

These observations came from safe header reads, metadata inspection, and selected hashes. No large dataset was loaded in full or regenerated.

---

## Chapter 5 — Notebook landscape and data preparation

### 5.1 Notebook inventory

| Notebook | Cells | Code | Executed code | Saved outputs | State |
|---|---:|---:|---:|---:|---|
| `notebooks/01_home_credit_exploration.ipynb` | 75 | 41 | 19 | 41 | EXECUTED / OUTPUTS PRESERVED |
| `notebooks/02_data_cleaning.ipynb` | 60 | 37 | 0 | 0 | NOT EXECUTED / NO OUTPUTS |
| `agents/transaction_agent/notebooks/03_rnn_transactions.ipynb` | 87 | 66 | 62 | 63 | EXECUTED / OUTPUTS PRESERVED |
| `agents/profile_agent/notebooks/04_random_forest_profile.ipynb` | 58 | 25 | 25 | 25 | EXECUTED / OUTPUTS PRESERVED |
| `agents/decision_agent/notebooks/05_logistic_regression.ipynb` | 59 | 31 | 31 | 30 | EXECUTED / OUTPUTS PRESERVED |

Three zero-cell notebooks (`06_fraud_detection`, `07_model_evaluation`, `08_multi_agent_testing`) were removed during cleanup. No cells, outputs, metrics, or code were lost.

### 5.2 Exploration notebook

`notebooks/01_home_credit_exploration.ipynb` contains saved evidence for:

- locating `data/raw/`;
- loading `application_train.csv` and `credit_card_balance.csv`;
- confirming shapes `(307511, 122)` and `(3840312, 23)`;
- target distribution 282,686 / 24,825 and percentages 91.93 / 8.07;
- missing-value profiling in application and credit-card tables;
- identifying 86,905 applicants with credit-card history and 220,606 without.

Some cells have saved outputs without an execution count. This is reported literally in the companion cell index.

### 5.3 Cleaning notebook

`notebooks/02_data_cleaning.ipynb` is the documented source for monthly transaction preparation, but its saved file has no execution counts or outputs. Its code and markdown describe:

- filtering monthly records to eligible applicant IDs;
- 26 final monthly features: 9 binary and 17 numerical;
- median imputation for `AMT_INST_MIN_REGULARITY` and `CNT_INSTALMENT_MATURE_CUM`;
- signed logarithmic transform `sign(x) * log1p(abs(x))` on 12 numerical features;
- training-only `RobustScaler` fitting.

The lack of saved outputs is a `NOT VERIFIED` execution state for that notebook; it does not erase the implemented preprocessing logic in `agents/transaction_agent/preprocessing.py` or the saved preprocessing config.

```mermaid
flowchart TB
  A["application_train.csv"]
  B["credit_card_balance.csv"]
  C["01 exploration<br/>saved outputs"]
  D["02 cleaning source<br/>no saved outputs"]
  E["credit_card_monthly.parquet"]
  F["transaction split IDs<br/>60833 / 13036 / 13036"]
  G["profile split IDs<br/>215257 / 46127 / 46127"]
  H["OOF folds<br/>5 stratified folds"]
  I["meta_train_oof / meta_val / meta_test"]

  A --> C
  B --> C
  B --> D
  D --> E
  E --> F
  F --> G
  G --> H
  H --> I
```

### 5.4 Parquet incident — resolved by metadata inspection

`HANDOFF.md` §11.2 reports that an earlier processed Parquet file had reading errors despite correct `PAR1` markers, and that backup files were preserved. `scripts/rebuild_monthly_dataset.py` implements a rebuild path. Read-only metadata inspection now confirms:

| File | Status | Evidence |
|---|---|---|
| `data/processed/credit_card_monthly.parquet` | Readable canonical dataset | 3,833,171 rows; 28 columns; 4 row groups; SHA-256 `9F68DA79AB71F4FD2689CAACD1637CD651BD9E4DF793F8D286C91454A573B9B7` |
| `data/processed/credit_card_monthly_rebuilt.parquet` | Byte-identical duplicate | Same SHA-256 as the canonical file |
| `data/processed/credit_card_monthly_corrupted_backup.parquet` | Unusable backup | Metadata read fails with `OSError: Couldn't deserialize thrift: TProtocolException: Invalid data` |

The full dataset was not loaded into memory and no rebuild was executed. The saved notebook's `45.94 MB` is consistent with the current 48,166,981-byte file when reported as MiB.

---

## Chapter 6 — Notebook cell-by-cell atlas

### 6.1 Deliverable relationship

The exhaustive mechanical cell-by-cell table is in `notebook_cell_index.md`. It records every cell position, type, section heading, status, source preview, saved output summary, literal artifact paths, and literal parameter mentions. This chapter explains how to use that index and identifies the meaningful workflow blocks.

### 6.2 Reading rule

- Cell numbers are zero-based positions in the saved JSON `cells` array.
- `EXECUTED + SAVED OUTPUT` means both `execution_count` and outputs exist.
- `OUTPUT WITHOUT EXECUTION COUNT` means outputs exist but the count is null.
- `NOT EXECUTED` means neither execution count nor outputs are saved.
- Markdown cells are retained to preserve the narrative structure.

### 6.3 Meaningful blocks by notebook

| Notebook | Meaningful blocks in the saved source |
|---|---|
| 01 exploration | path discovery; dataset loading; shape checks; head previews; target distribution; missing-value profiling; applicant-history overlap; imbalance commentary |
| 02 cleaning | dataset loading; eligible-ID filtering; monthly feature selection; binary/numerical handling; median imputation; signed log transform; scaler fitting; split construction; config/artifact saving |
| 03 transaction GRU | imports/config; data loading; sequence construction; padding; masking/GRU architecture; initial training experiments; corrected training cells; threshold selection; validation/test evaluation; artifact saving |
| 04 profile RF | imports; dataset load; ID/target exclusion; `DAYS_EMPLOYED` sentinel handling; numeric/categorical split; `ColumnTransformer`; leakage checks; split preservation; RF experiments; threshold selection; test evaluation; artifact saving |
| 05 decision LR | imports/config; OOF fold setup; upstream prediction generation; meta-dataset build; integrity checks; 18-configuration search; threshold curve; validation/test evaluation; baseline comparison; artifact saving |

### 6.4 Notebook-state caution

The Decision notebook was intentionally executed and retains outputs. `HANDOFF.md` warns not to clear those outputs merely to satisfy a test expectation. The aligned notebook-source test checks source/import/hash properties rather than requiring every code cell to be unexecuted.

### 6.5 Count discrepancy

`HANDOFF.md` §9.8 says the Decision notebook has 57 cells. The saved JSON has 59 cells. The encyclopedia uses the saved file count and flags the discrepancy in `documentation_audit.md`.

### 6.6 Semantic findings from saved outputs

The mechanical index records every cell; the table below records only decisions and anomalies visible in saved notebook text. Each item is `EXECUTED`-as-saved evidence, not a fresh execution in this documentation pass.

| Notebook | Traceable saved finding | Interpretation |
|---|---|---|
| 01 exploration | Cells 3–5 report shapes `(307511, 122)` and `(3840312, 23)`. Cell 73 reports `credit_card_monthly.parquet` shape `(3833171, 28)` and `45.94 MB`; cell 72 includes a PyArrow install log with a Windows `arrow.dll` permission error. | The Parquet shape is the saved notebook claim used by downstream notebooks. The install-log error is historical; the later save output reports success and the file is present. No Parquet content was re-read here. |
| 02 cleaning | No execution counts or outputs are saved. The saved model config records 26 features, 17 numerical, 9 binary, 12 signed-log features, medians `0.0` / `16.0`, and `max_sequence_length=96`. | Source contract is implemented; local saved execution of this notebook is `NOT VERIFIED`. |
| 03 transaction GRU | Cell 56 contains the only saved `error` output, a `KeyboardInterrupt`. Cell 80 recomputes validation predictions with `val_dataset.take(val_steps)`. Cell 78 records original validation PR-AUC `0.17044687271118164` versus corrected `0.17004117369651794`; the original checkpoint was retained. | The interrupted threshold sequence is superseded. Model choice follows validation PR-AUC even though the corrected run had slightly better loss and ROC-AUC. |
| 04 profile RF | All 25 code cells retain outputs. The selected model is `rf_unweighted`; threshold `0.1229657772056629` was selected on validation and applied once to test. | Confirms the frozen Profile results in Chapter 9. |
| 05 decision LR | All 31 code cells retain outputs and no saved error output. Cell 49 records the 18-candidate grid; cell 57 reports maximum absolute probability delta `0.000e+00` after reloading the fitted pipeline. | Confirms the artifact-reload check and the selection procedure in Chapter 10. |

---

## Chapter 7 — Shared splits, alignment, and leakage controls

### 7.1 Split table

| Split | Transaction applicants | Profile applicants | Decision meta rows |
|---|---:|---:|---:|
| Train | 60,833 | 215,257 | 215,257 |
| Validation | 13,036 | 46,127 | 46,127 |
| Test | 13,036 | 46,127 | 46,127 |
| Total | 86,905 | 307,511 | 307,511 |

### 7.2 Cross-agent alignment

The recorded cross-agent comparison found 60,833 shared training IDs, 13,036 shared validation IDs, and 13,036 shared test IDs, with no cross-split overlap. The Profile split locks the Transaction IDs into their original partitions and stratifies the remaining applicants with `random_state=42`.

### 7.3 Composition of Profile splits

| Split | Transaction-history applicants | Other applicants |
|---|---:|---:|
| Train | 60,833 | 154,424 |
| Validation | 13,036 | 33,091 |
| Test | 13,036 | 33,091 |

### 7.4 OOF principle

For each training applicant, an upstream prediction must come from a model that did not train on that applicant. The Decision pipeline uses `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)` with joint strata of `TARGET` and transaction-history membership.

### 7.5 Integrity evidence

`models/decision_agent/oof_cache/oof_integrity_report.json` records fingerprints for split, Profile OOF, Transaction OOF, final upstream models, and meta-datasets. Recorded values in `HANDOFF.md` §9.4 match the report text:

| Component | SHA-256 |
|---|---|
| Split | `f7358bbccf97142dcb29465fcf85f855562e2ccf0547d78db1bcfb6bec66d83d` |
| Profile OOF | `dd82d54216a6da391fcf885df95f8afb4a3620e635fcec35a941941df64277a9` |
| Transaction OOF | `76dd3ac92ecd25d30c4df3d1e0bfe1b686768d4122cdef04866f69c893b9947b` |
| Final upstream models | `ba366c74d63cf6a1e97f7c3b49f83f089336b42d729d6be21d4eb6fabc6f5337` |
| Meta-datasets | `2b4327a08987dff5c4b13aa5b32b66f57148f654866987e6e6165d40a001e305` |

The report records `leakage_checks_passed: true`. Binary artifacts were not rehashed during this documentation pass.

### 7.6 No-history representation

In OOF meta-data:

- `transaction_default_probability = NaN`;
- `has_transaction_history = 0`;
- `transaction_status = "no_history"`.

The Decision pipeline imputes the NaN to `0.0` for model input, but the separate history flag preserves the semantic distinction. An imputed zero is not evidence of zero risk.

---

## Chapter 8 — Transaction Agent — GRU / RNN

**Contributor:** Yasmine Boudjellil  
**Status:** IMPLEMENTED / EXECUTED / integrated; frozen at recorded threshold.

### 8.1 Purpose

The Transaction Agent analyzes chronological monthly credit-card behavior. It receives a padded sequence of monthly observations for an applicant and emits a default probability from a GRU recurrent network.

### 8.2 Feature set

The final input contains 26 monthly features:

- 9 binary features, including 7 `STATUS_*` one-hot fields and 2 missing indicators;
- 17 numerical features;
- 12 of the numerical features receive the signed logarithmic transform.

Applicant ID and month ordering are used for grouping/sorting, not as predictive inputs.

### 8.3 Preprocessing chain

```mermaid
flowchart LR
  A["Raw / monthly records"]
  B["Filter by SK_ID_CURR<br/>sort by MONTHS_BALANCE"]
  C["Aggregate raw rows if needed"]
  D["Median imputation<br/>0.0 and 16.0"]
  E["signed_log1p<br/>12 features"]
  F["RobustScaler<br/>17 numerical features"]
  G["Pad to 96 months<br/>value -999.0"]
  H["Masking(-999.0)"]
  I["GRU(64) → Dropout(0.3)"]
  J["Dense(32, relu) → Dense(1, sigmoid)"]
  K["Probability vs 0.6220235228538513"]

  A --> B
  B --> C
  C --> D
  D --> E
  E --> F
  F --> G
  G --> H
  H --> I
  I --> J
  J --> K
```

### 8.4 Architecture

```text
Input: (None, 26)
Masking(mask_value=-999.0)
GRU(64)
Dropout(0.3)
Dense(32, activation="relu")
Dense(1, activation="sigmoid")
```

Trainable parameters: **19,777**. The reference builder is `build_transaction_gru_architecture()` in `agents/transaction_agent/model.py`.

### 8.5 Training evidence

`HANDOFF.md` records Adam optimizer, learning rate 0.001, binary cross-entropy, class weights, early stopping on validation PR-AUC, and learning-rate reduction on validation PR-AUC. Saved cell 37 computes class weights `{0: 0.547463057290448, 1: 5.767254455821009}`. The notebook contains original training experiments and later corrected training cells. Cell 78 records validation PR-AUC `0.17044687271118164` for the original checkpoint versus `0.17004117369651794` for the corrected checkpoint; the original checkpoint was retained under the validation-PR-AUC selection rule. Cell 56's saved `KeyboardInterrupt` belongs to an earlier probability-generation attempt and is superseded by cell 80's `val_dataset.take(val_steps)` pass.

### 8.6 Frozen results

| Metric | Test result |
|---|---:|
| PR-AUC | 0.17675551772117615 |
| ROC-AUC | 0.6619261503219604 |
| Accuracy | 0.8122890457195459 |
| F1 | 0.25870948197515903 |
| Loss | 0.6375716328620911 |
| Selected threshold | 0.6220235228538513 |

Confusion matrix at the selected threshold:

```text
                  Predicted 0   Predicted 1
Actual 0             10,162         1,744
Actual 1                703           427
```

At the frozen threshold, precision is 0.1966835559649931 and recall is 0.37787610619469025 for the default class. The same test report also stores default-0.5 operating-point precision `0.16449840366840363` and recall `0.5035398006439209`; those values are not the frozen-threshold operating point.

### 8.7 Artifacts

| Artifact | Role | Verification |
|---|---|---|
| `models/transaction_agent/transaction_gru_best.keras` | Canonical saved GRU model | SHA-256 `126FECA9...823A6`; Keras archive contains `metadata.json`, `config.json`, and `model.weights.h5` |
| `models/transaction_agent/transaction_robust_scaler.joblib` | Canonical fitted scaler | SHA-256 `41AE14C7...CC89F` |
| `models/transaction_agent/transaction_preprocessing_config.json` | Feature lists, medians, max sequence length, transform rules | SHA-256 `56D66A5B...35828`; 26 features, `max_sequence_length=96`, median imputation `0.0` and `16.0` |
| `models/transaction_agent/transaction_split_ids.npz` | Applicant split IDs | SHA-256 `CD52FBFB...39349A`; train/validation/test shapes `(60833,) / (13036,) / (13036,)` |
| `models/transaction_agent/transaction_agent_final_evaluation.json` | Saved evaluation and threshold | SHA-256 `BA00E883...4DE059` |
| `models/transaction_agent/final/transaction_agent/*` | Duplicate final-layout artifact set | Byte-identical final copies |
| `models/transaction_agent/trained/transaction_gru_checkpoints/*` | Epoch/retrained checkpoints and histories | Training provenance only; not loaded by runtime inference |

The canonical GRU configuration records `Masking(-999.0)`, `GRU(64)`, `Dropout(0.3)`, `Dense(32, relu)`, and `Dense(1, sigmoid)` with 19,777 parameters.

### 8.8 Inference contract

With history:

- `status = "predicted"`;
- `has_history = True`;
- `sequence_length`, `default_probability`, `threshold`, `predicted_class`, `risk_label`, `history_summary`, `model_info` populated.

Without history:

- `status = "no_history"`;
- `has_history = False`;
- probability and class are `None`.

If artifact loading fails:

- `status = "model_unavailable"` when the agent is configured not to raise.

### 8.9 Tests

`agents/transaction_agent/tests/test_transaction_agent.py` covers artifact config values, no-history behavior, raw aggregation rules, chronological sorting, signed log transform, median imputation, padding value, missing-model handling, threshold classification, and applicant filtering.

---

## Chapter 9 — Profile Agent — Random Forest

**Contributor:** Selyan Redjala  
**Status:** IMPLEMENTED / EXECUTED / integrated; frozen at recorded threshold.

### 9.1 Purpose

The Profile Agent estimates default probability from applicant-level financial, demographic, and employment information in `application_train.csv`. It covers all 307,511 applicants and complements the Transaction Agent.

### 9.2 Feature preparation

- Exclude `SK_ID_CURR` and `TARGET`.
- Start from 120 candidate raw features after exclusions.
- The saved preprocessing summary records 121 prepared input features: 105 numerical and 16 categorical.
- Handle the Home Credit sentinel `DAYS_EMPLOYED = 365243` by replacing it with missing and adding `DAYS_EMPLOYED_ANOMALY`.
- The transformed matrix contains 311 sparse features.

```mermaid
flowchart LR
  A["Application row"]
  B["Drop SK_ID_CURR and TARGET"]
  C{"DAYS_EMPLOYED == 365243?"}
  D["Replace with NaN<br/>set anomaly = 1"]
  E["Keep value<br/>anomaly = 0"]
  F["ColumnTransformer"]
  G["num: median imputer<br/>+ missing indicators"]
  H["cat: constant MISSING<br/>+ OneHotEncoder ignore"]
  I["311 sparse features"]
  J["Random Forest"]
  K["Probability vs 0.1229657772056629"]

  A --> B
  B --> C
  C -- yes --> D
  C -- no --> E
  D --> F
  E --> F
  F --> G
  F --> H
  G --> I
  H --> I
  I --> J
  J --> K
```

### 9.3 Leakage control

The preprocessor is fitted on training data only, then used to transform validation and test data. The saved pipeline is not refitted during inference.

### 9.4 Split preservation

The Profile split preserves all Transaction Agent IDs in their original partitions and stratifies the remaining applicants with `random_state=42`. This makes cross-agent prediction alignment possible.

### 9.5 Model selection

Two controlled configurations were compared with identical base hyperparameters:

```text
n_estimators=100
max_depth=12
min_samples_leaf=50
max_samples=0.7
random_state=42
n_jobs=-1
```

| Configuration | `class_weight` | Validation PR-AUC |
|---|---|---:|
| `rf_unweighted` | `None` | 0.21948824061620564 |
| `rf_balanced` | `balanced_subsample` | 0.20344521761058373 |

The unweighted model was selected strictly by validation PR-AUC.

### 9.6 Threshold selection

The threshold was selected by maximizing default-class F1 on validation predictions using `precision_recall_curve`. Selected value: **0.1229657772056629**.

### 9.7 Frozen results

| Metric | Validation | Test |
|---|---:|---:|
| PR-AUC | 0.21948824061620564 | 0.2189003699336755 |
| ROC-AUC | 0.7345481161743187 | 0.7351785732790984 |
| Accuracy | — | 0.8417629587876948 |
| Precision (class 1) | 0.22609472743521 | 0.22407407407407406 |
| Recall (class 1) | 0.40762620837808805 | 0.39000805801772764 |
| F1 (class 1) | 0.2908603180685955 | 0.2846221699500147 |

Test confusion matrix:

```text
                  Predicted 0   Predicted 1
Actual 0             37,376         5,028
Actual 1              2,271         1,452
```

### 9.8 Artifacts

`models/profile_agent/` contains the RF model, preprocessor, preprocessing summary, split IDs/summary, validation/test metrics, feature importance CSV, plots, and bundled ZIP artifacts.

Verified canonical hashes include RF `E0E534FB...971DC`, preprocessor `D302D1C4...63389`, split IDs `F3D1D99A...C3FFC8E4`, model config `7F320EF2...30E8`, and preprocessing summary `FD906C06...7CA2`. The saved split summary records `random_state=42`, stratified `TARGET`, and train/validation/test sizes of 215,257 / 46,127 / 46,127 applicants. The model config records 311 transformed features and scikit-learn 1.6.1.

### 9.9 Inference contract

Successful results include `agent`, `status`, `applicant_id`, `default_probability`, `threshold`, `predicted_class`, `risk_label`, and metadata containing transformed feature count, anomaly flag, and local model availability. Missing artifact can yield `model_unavailable` instead of a fabricated probability.

### 9.10 Tests

`agents/profile_agent/tests/test_profile_agent.py` covers configuration paths, saved preprocessor loading, sentinel handling, ID/target exclusion, single/batch inference with a mocked model, metadata, invalid inputs, missing artifacts, and an end-to-end real-model test that skips if the artifact is absent.

---

## Chapter 10 — Decision Agent — Logistic Regression and OOF

**Contributor:** Mohamed Amine  
**Status:** IMPLEMENTED / EXECUTED / integrated; frozen at recorded threshold.

### 10.1 Purpose

The Decision Agent is a supervised meta-model. It does not process raw application or transaction data directly. It learns how to combine upstream probabilities into a final default probability.

### 10.2 Canonical features

1. `profile_default_probability`
2. `transaction_default_probability`
3. `has_transaction_history`

Excluded: `SK_ID_CURR`, `TARGET`, `transaction_status`.

### 10.3 Pipeline

```text
SimpleImputer(strategy="constant", fill_value=0.0)
→ StandardScaler()
→ LogisticRegression
```

Selected hyperparameters: `C=0.1`, `class_weight=None`, `penalty=l2`, `solver=lbfgs`, `max_iter=2000`, `random_state=42`. The saved preprocessing summary records imputation fitted on `meta_train_oof` only, `StandardScaler` mean `[0.08074546033779711, 0.1276162667070735, 0.28260637284734064]`, and scale `[0.03958796428417842, 0.21709513683437673, 0.4502665997755224]`. Model selection used validation PR-AUC with ROC-AUC, Brier score, lower `C`, then `class_weight=None` as tie-breakers.

### 10.4 OOF workflow

```mermaid
flowchart TB
  A["Full labeled population"]
  B["Profile train IDs"]
  C["Joint strata<br/>TARGET + has_history"]
  D["5 stratified folds"]
  E["Profile OOF<br/>fresh preprocessor + RF per fold"]
  F["Transaction OOF<br/>inner early-stop split + fresh GRU per fold"]
  G["Align by SK_ID_CURR"]
  H["meta_train_oof<br/>215257 rows"]
  I["Validation/Test<br/>final upstream models"]
  J["meta_val / meta_test<br/>46127 rows each"]
  K["18 LR configurations"]
  L["Validation PR-AUC selection"]
  M["Validation F1 threshold<br/>0.12614040083091066"]
  N["Frozen test evaluation"]

  A --> B
  B --> C
  C --> D
  D --> E
  D --> F
  E --> G
  F --> G
  G --> H
  A --> I
  I --> J
  H --> K
  J --> K
  K --> L
  L --> M
  M --> N
```

For applicants without history, the raw transaction probability is NaN and the history flag is 0. The pipeline imputes 0.0 while preserving the flag.

### 10.5 Configuration search

3 imputation strategies × 3 `C` values × 2 class-weight choices = 18 configurations. Selection was by validation PR-AUC.

| Parameter | Values | Selected |
|---|---|---|
| Imputation | `constant_zero`, `train_mean`, `train_median` | `constant_zero` |
| `C` | 0.01, 0.1, 1.0 | 0.1 |
| `class_weight` | `None`, `balanced` | `None` |

Saved fold evidence from the OOF artifacts:

| Fold | Profile OOF PR-AUC | Transaction OOF PR-AUC | Transaction epochs selected |
|---:|---:|---:|---:|
| 0 | 0.21485937776418068 | 0.1859434290036357 | 3 |
| 1 | 0.22027140972255568 | 0.17356742431856262 | 20 |
| 2 | 0.2107507165371775 | 0.18164634891963014 | 7 |
| 3 | 0.21727402851777444 | 0.17520515473377402 | 10 |
| 4 | 0.21551412965660702 | 0.18425600532332426 | 18 |

### 10.6 Threshold and frozen results

Threshold selection maximized validation default-class F1, with ties resolved by higher precision then higher threshold. Selected: **0.12614040083091066**.

| Metric | Validation | Test |
|---|---:|---:|
| PR-AUC | 0.226457477548343 | 0.22515114052780544 |
| ROC-AUC | 0.7419866199706752 | 0.7419546445820783 |
| Brier score | 0.06883837810934204 | 0.06888363209547989 |
| Accuracy | 0.8356277234591454 | 0.8367116872981117 |
| Precision | 0.22876827896512936 | 0.22386544874583153 |
| Recall | 0.4368958109559613 | 0.4147193123824872 |
| Specificity | 0.8706459448623918 | 0.873761909253844 |
| F1 | 0.3002953119232189 | 0.29077212806026365 |

Test confusion matrix:

```text
[[37051, 5353],
 [ 2179, 1544]]
```

At the default threshold `0.5`, the saved test metrics are accuracy `0.9186159949704078`, precision `0.4396887159533074`, recall `0.030351866774106902`, and F1 `0.05678391959798995`. They are baseline context only; the reported operating point is the validation-selected threshold above.

### 10.7 Baselines

| Baseline | Test PR-AUC | Test ROC-AUC | Recall | F1 |
|---|---:|---:|---:|---:|
| Profile-only | 0.218900 | 0.735179 | 0.390008 | 0.284622 |
| `simple_average_available` | 0.146392 | 0.658372 | 0.690572 | 0.209041 |
| `simple_average_fill0` | 0.143356 | 0.650964 | 0.690572 | 0.208965 |
| Decision LR | 0.225151 | 0.741955 | 0.414719 | 0.290772 |

### 10.8 Input validation

- Probabilities must be finite and in `[0, 1]`.
- History must be boolean or integer 0/1.
- With history true, transaction probability must be a valid number.
- With history false, transaction probability may be `None` or numeric NaN; strings such as `"nan"` are rejected.
- Batch results preserve input order; invalid records become `invalid_input` without aborting valid records.

### 10.9 Artifacts

The directory `models/decision_agent/` contains the fitted pipeline, config, preprocessing summary, validation/test metrics, model-selection results, split summary, evaluation report, threshold curve CSV, manifest, and `oof_cache/` with folds, meta Parquet files, and integrity reports. The final manifest records `completed: true`; its 9 listed files were verified against recorded sizes and SHA-256 hashes. The OOF integrity report records `random_state=42`, `n_folds=5`, `leakage_checks_passed: true`, and split/OOF fingerprints.

### 10.10 Tests

Decision tests cover inference validation and batching, artifact-path resolution, fingerprint/LR-schedule behavior, OOF fold creation/validation, manifest/checksum logic, meta-dataset integrity, monthly validation, and notebook AST/source checks.

---

## Chapter 11 — Application Agent

**Status:** IMPLEMENTED / TESTED; non-predictive intake component.

### 11.1 Responsibility

The Application Agent validates a raw applicant-shaped mapping and prepares the feature dictionary expected by the Profile Agent. It does not train a model, compute a risk probability, or replace the fitted preprocessing pipeline.

### 11.2 Constants and rules

Core required fields:

```text
AMT_INCOME_TOTAL
AMT_CREDIT
AMT_ANNUITY
CODE_GENDER
NAME_CONTRACT_TYPE
DAYS_BIRTH
DAYS_EMPLOYED
```

Rules implemented in `agents/application_agent/agent.py`:

- `TARGET` is rejected and never copied into validated features.
- `SK_ID_CURR` is coerced to an integer and may be overridden by an explicit argument.
- Missing core fields produce `invalid`.
- Numeric values must be finite; booleans are rejected as numeric.
- Categorical values are converted to trimmed strings.
- `AMT_INCOME_TOTAL > 0`, `AMT_CREDIT > 0`, `AMT_ANNUITY >= 0`.
- `DAYS_BIRTH < 0` and implied age `-DAYS_BIRTH / 365.25` must be in `[18, 100]`.
- `DAYS_EMPLOYED` must be non-positive unless it equals the sentinel `365243`, which produces a warning.
- Optional numeric profile features absent from the payload produce warnings because the Profile imputer handles them.

### 11.3 Outputs

| Field | Meaning |
|---|---|
| `agent` | Always `application_agent` |
| `status` | `valid`, `valid_with_warnings`, or `invalid` |
| `applicant_id` | Resolved ID |
| `validated_profile_features` | Feature mapping for the Profile Agent |
| `missing_fields` | Missing required fields |
| `validation_errors` | Specific errors |
| `warnings` | Sentinel/imputation warnings |
| `n_required_fields_present` | Count of present core fields |

### 11.4 Tests

`agents/application_agent/tests/test_application_agent.py` verifies normalization, `TARGET` rejection, missing-field auditing, sentinel warning, implausible-age rejection, and non-mapping input handling.

---

## Chapter 12 — Coordinator and educational business policy

**Status:** IMPLEMENTED / TESTED; deterministic Python.

### 12.1 Coordinator sequence

```mermaid
flowchart TB
  A["Structured evaluation request"]
  B["1. Application Agent validate"]
  C{"Valid?"}
  D["2. Profile Agent"]
  E["3. Transaction Agent<br/>history or no_history"]
  F{"Profile probability<br/>available?"}
  G["4. Decision Agent<br/>3-feature contract"]
  H["not_run decision"]
  I["5. BusinessPolicy"]
  J["6. ExplanationService"]
  K["completed"]
  L["degraded"]

  A --> B
  B --> C
  C -- no --> H
  C -- yes --> D
  D --> E
  E --> F
  F -- yes --> G
  F -- no --> H
  G --> I
  H --> I
  I --> J
  J --> K
  J --> L
```

The coordinator is implemented in `agents/coordinator/coordinator.py`. It records per-stage statuses and collects warnings. Invalid intake short-circuits downstream agents. A transaction-history record without a usable transaction probability prevents the Decision Agent from running. Stage exceptions become degraded `agent_error` states.

### 12.2 Evaluation status

`evaluation_status = completed` only when the final decision is predicted and all stage statuses are healthy (`valid`, `valid_with_warnings`, `predicted`, `no_history`). Otherwise it is `degraded`.

### 12.3 Policy formula

Let `p` be the frozen Decision Agent default probability and `t` its frozen threshold. Default margins are `a = 0.02` and `r = 0.05`.

```text
approve        if p <= t - a       => p <= 0.10614040083091066
reject         if p >= t + r       => p >= 0.17614040083091066
manual_review  otherwise
```

The rule ID is `configurable_educational_policy_v1`. It sets `educational_only = True` and `model_probability_unchanged = True`.

### 12.4 Degradation handling

Blocking manual-review causes:

- invalid application;
- final decision not predicted;
- missing final probability;
- upstream status outside `{predicted, no_history}` when `POLICY_MANUAL_REVIEW_ON_UNAVAILABLE` is true.

If the opt-out is false, degraded upstream stages are recorded as notes, but a missing final probability still forces manual review.

### 12.5 Tests

`agents/coordinator/tests/test_coordinator.py` verifies full mapping, no-history propagation, invalid-input short-circuit, degraded transaction handling, unavailable transaction probability, and explanation recommendation alignment. `test_policy.py` verifies boundary rules, missing-probability handling, degradation behavior, env parsing, and probability immutability.

---

## Chapter 13 — Explanation layer and LLM boundary

**Status:** IMPLEMENTED with deterministic fallback; live provider path `NOT VERIFIED`.

```mermaid
flowchart LR
  A["Coordinator outputs"]
  B["build_frozen_context<br/>allowlisted fields"]
  C["build_llm_request<br/>system + user + frozen JSON"]
  D{"Provider configured<br/>and enabled?"}
  E["Ollama /api/generate"]
  F["deterministic_fallback"]
  G["Validate JSON contract<br/>summary, observations, caveats"]
  H{"Valid?"}
  I["generated explanation"]
  J["malformed → fallback"]
  K["Copy policy recommendation<br/>from frozen snapshot"]
  L["Public API redaction<br/>provider/model = null"]

  A --> B
  B --> C
  C --> D
  D -- yes --> E
  D -- no --> F
  E --> G
  F --> K
  G --> H
  H -- yes --> I
  H -- no --> J
  I --> K
  J --> K
  K --> L
```

### 13.1 Isolation guarantee

`src/common/explanation.py` builds a frozen context from allowlisted fields:

- `applicant_id`;
- application validation status;
- profile/transaction/final status, probability, threshold, risk label;
- transaction history flag;
- final predicted class;
- policy recommendation, reason, and `educational_only`.

The LLM response is validated and limited: at most 4 observations, 3 caveats, and 1200 characters per text field. The policy recommendation is copied from the snapshot, never taken from the model.

### 13.2 Fallback statuses

| Condition | Explanation status | Source |
|---|---|---|
| Explanation disabled | `disabled` | deterministic fallback |
| Provider unconfigured | `not_configured` | deterministic fallback |
| Timeout / HTTP / OS error | `timeout` or `unavailable` | deterministic fallback |
| Malformed JSON or missing keys | `malformed_response` | deterministic fallback |
| Valid provider JSON | `generated` | language model, recommendation still copied |

### 13.3 Ollama adapter

`src/common/ollama.py` posts to `{base_url}/api/generate` with `stream=false`, `format="json"`, and fixed generation options. It maps HTTP errors, URL errors, timeouts, decode errors, and malformed responses to explicit statuses. It does not perform prediction.

### 13.4 Provider redaction

The assistant API passes results through `_public_explanation()` before returning them. The fixed allowlist removes provider-derived URLs, hosts, exception text, and internal details. Public `provider` and `model` fields are always `null`.

### 13.5 Documentation caveat

`docs/llm_architecture.md` is a historical plan mentioning LangGraph and Gemini. Current source implements deterministic orchestration and an Ollama adapter. `.env.example` currently sets `LLM_PROVIDER=ollama`; copying it verbatim enables the adapter even though recorded QA used the unconfigured fallback path.

---

## Chapter 14 — Backend API and security surface

**Status:** IMPLEMENTED / TESTED; 16 routes confirmed in `backend/app.py`.

### 14.1 Route inventory

| Method | Path | Purpose | Models loaded? | Throttle |
|---|---|---|---|---|
| GET | `/api/health` | API status and artifact presence flags | No | Public read-only |
| GET | `/api/config` | Non-secret policy/explanation/API config for UI | No | Public read-only |
| GET | `/api/metrics` | Saved evaluation metrics for all agents | No | Public read-only |
| GET | `/api/catalog` | Real schemas, saved metrics, evidence | No | Public read-only |
| GET | `/api/docs` | Allowlisted in-app document list | No | Public read-only |
| GET | `/api/docs/{document_id}` | One allowlisted document as text | No | Public read-only |
| GET | `/api/scenarios` | Real-applicant scenario metadata | No | Public read-only |
| GET | `/api/scenarios/{scenario_id}` | One application and optional monthly history | No | Public read-only |
| POST | `/api/scenarios/{scenario_id}/evaluate` | Full workflow on stored scenario | Yes | evaluate 30/min |
| POST | `/api/evaluate` | Full workflow on supplied payload | Yes | evaluate 30/min |
| POST | `/api/synthetic/profile` | Deterministic label-free application | No | synthetic 60/min |
| POST | `/api/synthetic/history` | Deterministic label-free monthly history | No | synthetic 60/min |
| POST | `/api/preview/profile` | Fitted profile preprocessing, no scoring | No | preview 60/min |
| POST | `/api/preview/transaction` | Fitted GRU preprocessing, no scoring | TensorFlow preprocessing | preview 60/min |
| GET | `/api/diagnostics` | Public readiness summary; operator live probes | Cold cache may probe | diagnostics 10/min |
| POST | `/api/assistant/explain` | Explain restricted frozen snapshot | No | assistant 15/min |

The endpoint count and paths are directly traceable to decorators at `backend/app.py` lines 230–439. The access/rate-limit summary is documented in `docs/api.md` §43–86.

```mermaid
flowchart TB
  A["Browser / client"]
  B["CORS layer<br/>CORS_ORIGINS"]
  C["Rate limiter<br/>per TCP client"]
  D["Pydantic schema<br/>TARGET rejected"]
  E["Route handler"]
  F["Coordinator / services"]
  G["Artifacts and datasets"]
  H["Error handlers<br/>generic public messages"]
  I["Redaction<br/>provider/model null"]
  J["JSON response"]

  A --> B
  B --> C
  C --> D
  D --> E
  E --> F
  F --> G
  G --> J
  E --> H
  H --> J
  J --> I
```

### 14.2 Error model

`docs/api.md` documents two main public error shapes:

- `validation_error` with HTTP 422, sanitized to remove input/context details;
- normalized `{error, message}` envelopes for 400/404/500/503, with a separate 429 `detail` plus `Retry-After`.

Server-side logging retains details; public messages are generic.

### 14.3 Request schemas

`backend/schemas.py` defines the evaluation request and explanation snapshot contracts. The frontend sends applicant data and optional transaction history. `TARGET` is rejected before the coordinator sees the payload. The assistant endpoint accepts a restricted snapshot, not arbitrary model state.

### 14.4 Services

| Module | Role |
|---|---|
| `backend/catalog.py` | Builds schemas/catalog from real project metadata and saved metrics |
| `backend/demo.py` | Exposes real-applicant scenario records for demonstration |
| `backend/synthetic.py` | Generates label-free synthetic profiles/histories and preprocessing previews |
| `backend/metrics.py` | Reads saved per-agent metric artifacts |
| `backend/diagnostics.py` | Probes artifact/schema/readiness state; redacts public summary |
| `backend/docs.py` | Allowlist for in-app document reader |
| `backend/security.py` | Operator auth and in-process rate limiting |
| `backend/config.py` | Settings loaded from environment and optional `.env` |

### 14.5 Health versus readiness

`/api/health` is a shallow check: it reports whether artifact paths exist and whether the provider boolean is configured. It does not load models or run inference. Readiness requires authenticated `/api/diagnostics?refresh=true`.

A documented caveat remains: public diagnostics can trigger the initial cached model probe on a cold cache even though `refresh` and `probe_llm` are operator-gated. The returned response is redacted, but the expensive probe may execute.

### 14.6 CORS and API base

- Backend CORS defaults to `http://localhost:5173` and `http://127.0.0.1:5173`, with credentials allowed and methods GET/POST/OPTIONS.
- Frontend uses `VITE_API_BASE_URL || "/api"`, stripping trailing slashes.
- Vite dev proxy maps `/api` to `http://127.0.0.1:8000`.
- `HANDOFF.md` records a local workaround using port 8001 because port 8000 had a Windows bind permission issue. Operators must align `VITE_API_BASE_URL` with the chosen backend port.

### 14.7 Public redaction

Assistant explanations pass through `_public_explanation()` with a fixed allowlist. Provider and model are always `null`, failure messages are generic, and provider-derived URLs, hostnames, exception text, and internal paths are removed. Regression tests in `tests/test_assistant_redaction.py` cover success, secret-bearing failure, exception details, malformed response, unconfigured fallback, and disabled explanation.

### 14.8 Audit caveats

- `docs/api.md` describes an unknown document ID as a `{"detail": ...}` response, while the current global `KeyError` handler returns the `{error, message}` envelope.
- `POST /api/preview/profile` returns a `source` field derived from `str(PROFILE_PREPROCESSOR_PATH)`, which can expose a local absolute path. The frontend does not display this field.
- `GET /api/config` always returns `provider`, `model`, and `base_url` as `null`, while `configured` can be `true`; the UI can therefore show a null provider identity in configured mode.
- The frontend diagnostics client never attaches `Authorization: Bearer ...`, so UI-initiated diagnostics remain public-shaped even when `OPERATOR_TOKEN` is configured.

---

## Chapter 15 — Frontend website and workspaces

**Status:** IMPLEMENTED / TESTED; six page workspaces and a connected API client.

### 15.1 Technology

React 19, TypeScript, Vite, Tailwind CSS 4, Recharts, Framer Motion, and Lucide icons. The production build recorded 2,612 modules. The frontend obtains data from the API and does not invent initial prediction scores.

### 15.2 Workspace map

```mermaid
flowchart TB
  A["App shell / Layout"]
  B["Assess"]
  C["Assistant"]
  D["Discover"]
  E["Explore"]
  F["Experiment"]
  G["System"]
  H["API client"]
  I["Backend endpoints"]

  A --> B
  A --> C
  A --> D
  A --> E
  A --> F
  A --> G
  B --> H
  C --> H
  D --> H
  E --> H
  F --> H
  G --> H
  H --> I
```

| Workspace | Source | Role |
|---|---|---|
| Assess | `frontend/src/pages/AssessPage.tsx` | Applicant assessment and connected evaluation workflow |
| Assistant | `frontend/src/pages/AssistantPage.tsx` | Explanation interface with explanation-contract handling |
| Discover | `frontend/src/pages/DiscoverPage.tsx` | Guided discovery of platform capabilities |
| Explore | `frontend/src/pages/ExplorePage.tsx` | Model/project information exploration |
| Experiment | `frontend/src/pages/ExperimentPage.tsx` | Scientific/experimental workspace |
| System | `frontend/src/pages/SystemPage.tsx` | System status, diagnostics, and technical information |

### 15.3 Shared components

`frontend/src/components/` contains `Layout`, `ExplanationCard`, `MetricsPanel`, `PipelineTimeline`, `ProbabilityMeter`, `StatusBadge`, and `ui`. Supporting modules handle accessibility, labels, preferences, preview state, explanation state/contract, experiment helpers, and formatting utilities.

### 15.4 State and API behavior

- `frontend/src/api.ts` centralizes all API calls and base-URL handling; failure messages prefer `body.message`, then `body.detail`.
- `assertNoTarget()` recursively rejects any `TARGET` key in user-controlled objects and arrays before a request is sent.
- `frontend/src/types.ts` mirrors backend response contracts.
- Boot uses `Promise.allSettled` for `health`, `config`, `scenarios`, and `catalog`; API failure and catalog-only failure produce distinct visible notices.
- Hash routes are `#/discover`, `#/assess`, `#/explore`, `#/experiment`, `#/assistant`, and `#/system`; unknown hashes default to `discover`.
- Preferences persist in `localStorage` under `credit-intel-preferences`; assessments are session-only and capped at 24 entries.
- Previews are invalidated by generation guards when the underlying application or history changes.
- The Explore workspace uses the saved validation threshold curve only; it does not reconstruct ROC or PR point sets. Its feature-importance chart honors the selected count, while the table renders the first 10 rows.
- The Experiment threshold playground is explicitly hypothetical; saved probability, model class, policy, and artifacts are not modified.
- If `VITE_API_BASE_URL` is unset on a static deployment, calls fall back to `/api` and fail visibly rather than returning mock scores.
- The Pages workflow supplies `--base=/projet-DM/` at build time rather than changing `vite.config.ts`.

### 15.5 Build and preview caveat

The earlier recorded GitHub Pages base-path build succeeded. However, the current `frontend/dist/index.html` references `/assets/...`, not `/projet-DM/assets/...`, so the current local `dist/` is not the Pages-base build. Cloudflare Pages serves only a static frontend preview; the backend is not hosted there.

---

## Chapter 16 — Artifacts, reproducibility, and storage

### 16.1 Artifact classes

| Class | Examples | Consumed by | Status |
|---|---|---|---|
| Transaction model | `transaction_gru_best.keras`, scaler, preprocessing config, split IDs | `TransactionAgent`, Decision OOF | Present locally |
| Profile model | `profile_random_forest.joblib`, preprocessor, summary, split IDs, metrics | `ProfileAgent`, Decision OOF | Present locally |
| Decision model | `decision_agent_pipeline.joblib`, config, metrics, manifest | `DecisionAgent` | Present locally |
| OOF cache | fold manifests, fold models, meta Parquet, integrity report | Decision training provenance | Present locally |
| Evaluation evidence | metrics JSON, threshold curve CSV, plots | API catalog/metrics, documentation | Present locally |
| Bundles | `profile_model_artifacts.zip`, `profile_split_artifacts.zip` | Portability bundles | Present locally |
| Raw/processed data | CSV and Parquet files | Notebook workflows, demo scenarios | Present locally; metadata and selected hashes verified, full contents not loaded here |
| Corrupted backup | `credit_card_monthly_corrupted_backup.parquet` | Historical recovery evidence | Present; Parquet metadata read fails |

Canonical runtime artifacts are distinguished from duplicates and training provenance. The Transaction final files are byte-identical in the canonical root, `final/transaction_agent/`, and `trained/transaction_gru_checkpoints/`; epoch and retrained checkpoints under `trained/` are experimental and are not loaded by runtime inference. Decision fold models, OOF Parquet files, and training histories are provenance for meta-model training, not final inference inputs. `frontend/dist/` is generated output; `frontend/src/` is the source of truth. The stale `frontend.zip` was removed during cleanup.

### 16.2 Frozen thresholds

| Agent | Threshold | Source |
|---|---:|---|
| Transaction GRU | 0.6220235228538513 | `agents/transaction_agent/config.py`; final evaluation JSON |
| Profile RF | 0.1229657772056629 | `models/profile_agent/profile_model_config.json`; validation/test metrics |
| Decision LR | 0.12614040083091066 | `models/decision_agent/decision_agent_config.json`; validation/test metrics; manifest |

Derived policy boundaries: approve ≤ `0.10614040083091066`; reject ≥ `0.17614040083091066`.

### 16.3 Reproducibility mechanisms

- canonical `PROJECT_ROOT` in `src/common/config.py`;
- per-agent config loaders with explicit paths;
- `DECISION_AGENT_PROJECT_ROOT` override for Decision artifacts;
- SHA-256 and config fingerprints in OOF pipeline;
- a Decision manifest whose 9 final files match recorded sizes and SHA-256 hashes;
- verified hashes for canonical transaction and profile model/config/scaler artifacts;
- a canonical and rebuilt monthly Parquet pair that is byte-identical;
- atomic writes and completion manifests;
- fold/OOF validators checking IDs, leakage, schemas, ranges, and history consistency;
- saved preprocessing summaries and feature counts.

### 16.4 Missing-artifact behavior

Agents can raise or return structured `model_unavailable` depending on `raise_on_missing_model`. The coordinator catches stage exceptions into degraded `agent_error` states. No agent fabricates a probability when a model or artifact is absent. Config-only fallbacks are `0.6220235228538513` for Transaction and `0.5` for Profile and Decision; missing model binaries still raise or return `model_unavailable`.

### 16.5 Fresh-clone caveat

`.gitignore` excludes raw CSVs, processed Parquet, model binaries, NPZ split files, most evaluation JSON, `frontend/dist`, and `frontend/node_modules`. The tracked exception is `models/transaction_agent/transaction_preprocessing_config.json`. A fresh clone therefore contains source but not the data/models needed for real inference or the full catalog. Local or Drive provisioning is required; missing artifacts degrade predictably instead of producing invented predictions.

---

## Chapter 17 — Evaluation, metrics, and statistical interpretation

### 17.1 Formulas

**Signed logarithmic transform** used for 12 transaction features:

```text
z = sign(x) * log1p(abs(x))
```

**Binary classification at a frozen threshold τ:**

```text
class = 1 if probability >= τ else 0
```

**Precision, recall, F1** for the default class:

```text
precision = TP / (TP + FP)
recall    = TP / (TP + FN)
F1        = 2 * precision * recall / (precision + recall)
```

**ROC-AUC** is the area under the true-positive-rate versus false-positive-rate curve. **PR-AUC** is the area under the precision–recall curve and is emphasized because the target is imbalanced.

**Brier score** measures probability calibration:

```text
Brier = mean((predicted_probability - actual_label)^2)
```

**Policy boundaries** with margins `a` and `r`:

```text
approve if p <= τ - a
reject  if p >= τ + r
manual_review otherwise
```

### 17.2 Frozen test metrics

| Agent | PR-AUC | ROC-AUC | F1 | Threshold | Test rows |
|---|---:|---:|---:|---:|---:|
| Transaction GRU | 0.17675551772117615 | 0.6619261503219604 | 0.25870948197515903 | 0.6220235228538513 | 13,036 |
| Profile RF | 0.2189003699336755 | 0.7351785732790984 | 0.2846221699500147 | 0.1229657772056629 | 46,127 |
| Decision LR | 0.22515114052780544 | 0.7419546445820783 | 0.29077212806026365 | 0.12614040083091066 | 46,127 |

### 17.3 Confusion matrices

Transaction:

```text
[[10162, 1744],
 [  703,  427]]
```

Profile:

```text
[[37376, 5028],
 [ 2271, 1452]]
```

Decision:

```text
[[37051, 5353],
 [ 2179, 1544]]
```

### 17.4 Interpretation limits

- The Transaction test set includes only applicants with eligible credit-card history; its positive rate (~8.67%) differs from the Profile/Decision test rate (~8.07%).
- Validation predictions used by the meta-model are not fully independent of upstream model-selection decisions.
- The test partition remained untouched for final Decision Agent evaluation and is the main reported result.
- Metrics describe this dataset and split; they do not validate real lending use.
- The educational policy is not validated for real credit decisions.
- No-history applicants are represented in Decision meta-data via a history flag and imputed transaction probability; this is an input representation, not a zero-risk finding.
- Saved metric files can contain both frozen-threshold and default-`0.5` operating points. The reported precision/recall/F1 values use the validation-selected threshold; default-`0.5` values are baseline context and can differ sharply, especially for imbalanced data.

---

## Chapter 18 — Testing, QA, and quality gates

### 18.1 Recorded integrated results

| Check | Recorded result | Source |
|---|---|---|
| Backend/Python tests | 196 passed, 1 Starlette/httpx deprecation warning | `HANDOFF.md`; earlier recorded run |
| Static expanded-case inventory | 21 test files, 165 test functions, 196 expanded pytest cases | read-only AST inventory |
| Frontend tests | 39 passed in 9 files | earlier recorded run |
| TypeScript typecheck | clean | earlier recorded run |
| Production frontend build | successful, 2,612 modules | earlier recorded run |
| Browser QA | six workspaces loaded; final console errors and failed requests empty | `QA_REMEDIATION_REPORT.md` |
| Security review | 16 API routes reviewed | `QA_REMEDIATION_REPORT.md` |
| Assistant redaction regression | 6 tests added and passing in recorded run | `tests/test_assistant_redaction.py`; earlier recorded run |

The static inventory counts 45 root test functions / 48 cases, 107 agent test functions / 135 cases, and 13 backend test functions / 13 cases. `QA_REMEDIATION_REPORT.md` records earlier backend totals of 160 and 167 passed; `HANDOFF.md` records 196. The static inventory supports 196 expanded cases, but no run log reconciles the different report scopes. All entries above are `TESTED` historical records or read-only inventories; this documentation pass did not re-run the suites.

### 18.2 Test layers

| Layer | Representative files | Verifies |
|---|---|---|
| Application Agent | `agents/application_agent/tests/test_application_agent.py` | normalization, TARGET rejection, ranges, sentinel, invalid input |
| Transaction Agent | `agents/transaction_agent/tests/test_transaction_agent.py` | preprocessing, padding, no-history, missing model, threshold |
| Profile Agent | `agents/profile_agent/tests/test_profile_agent.py` | sentinel, preprocessing, batch inference, missing artifacts |
| Decision Agent | four test modules under `agents/decision_agent/tests/` | inference validation, artifact paths, fingerprints, OOF integrity |
| Coordinator | `agents/coordinator/tests/` | stage mapping, degradation, policy boundaries, env parsing |
| Backend | `backend/tests/` | API routes, demo scenarios, synthetic generation |
| Platform/security | `tests/test_platform_api.py`, `test_api_security.py`, `test_security_hardening.py`, `test_assistant_redaction.py` | API behavior, rate limits, operator token, redaction |
| Explanation/provenance | `tests/test_explanation.py`, `test_ollama.py`, `test_metric_provenance.py` | contract, adapter mocks, metric source integrity |
| Frontend | `frontend/src/*.test.ts` | API, a11y, labels, preferences, preview/explanation state, helpers |

The frontend static inventory is 9 files / 39 cases: `a11y` 2, `api` 9, `experimentHelpers` 8, `explanationContract` 4, `explanationState` 3, `labels` 3, `preferences` 4, `previewState` 2, and `utils` 4.

Fresh verification after cleanup reported `196 passed` Python cases, `39 passed` frontend cases, a clean TypeScript typecheck, and a successful production build with 2,612 modules. The Python run emitted one Starlette/httpx deprecation warning. These are fresh results for the retained tree; historical 160/167 totals in `QA_REMEDIATION_REPORT.md` remain earlier scoped records.

### 18.3 Empty test placeholders removed

The former zero-byte `tests/test_agents.py` and `tests/test_preprocessing.py` files were removed during pre-submission cleanup. They contained no tests. The retained Python suite has 19 non-empty test modules, 165 test definitions, and 196 expanded cases; the retained frontend suite has 9 files and 39 cases.

### 18.4 Frozen-model QA rule

Integration QA must use inference and contract tests unless model changes are explicitly authorized. Training notebooks should not be executed, and saved outputs should not be cleared for routine QA.

### 18.5 Static test-name inventory (corrected)

The following names come from read-only source inspection, not from a fresh test run. They are the authoritative static inventory: 21 Python test files / 165 test definitions / 196 expanded pytest cases, and 9 frontend test files / 39 cases. An earlier malformed PowerShell listing was discarded because it attempted to execute literal interpolation text; it produced file headers but no test names.

#### Python — agent tests

- `agents/transaction_agent/tests/test_transaction_agent.py` — 9: `test_saved_preprocessing_artifacts_present`; `test_no_history_returns_no_history`; `test_raw_contract_aggregation_matches_notebook_01`; `test_preprocessing_math_and_chronological_sort`; `test_pad_sequences_uses_minus_999`; `test_parquet_applicant_preprocessing_if_available`; `test_missing_keras_model_handling`; `test_predict_threshold_classification_with_mocked_model`; `test_multi_applicant_dataframe_filtering`.
- `agents/decision_agent/tests/test_decision_agent_inference.py` — 20 definitions / 48 cases: `test_valid_applicant_with_transaction_history`; `test_valid_applicant_without_transaction_history`; `test_invalid_history_indicators`; `test_invalid_profile_probabilities`; `test_invalid_transaction_probability_with_history`; `test_invalid_transaction_probability_without_history`; `test_batch_mixed_valid_and_invalid_preserves_order`; `test_batch_all_invalid_returns_invalid_results_without_error`; `test_empty_batch_returns_empty_list`; `test_invalid_threshold_rejected`; `test_invalid_constructor_threshold_rejected`; `test_model_predict_rejects_invalid_threshold`; `test_model_rejects_incorrect_feature_count`; `test_model_rejects_non_2d_features`; `test_model_accepts_correct_feature_count_and_order`; `test_model_rejects_dataframe_with_wrong_feature_order`; `test_model_predict_uses_validated_threshold`; `test_model_unavailable_raises_by_default`; `test_model_unavailable_returns_results_when_not_raising`; `test_model_unavailable_takes_precedence_over_invalid_input`.
- `agents/decision_agent/tests/test_decision_artifact_paths.py` — 7: `test_default_paths_are_repository_relative`; `test_explicit_project_root_and_model_dir`; `test_environment_variable_root`; `test_env_change_after_import_before_construction`; `test_single_artifact_override_does_not_change_others`; `test_all_artifact_paths_share_resolved_root`; `test_threshold_loaded_from_resolved_root`.
- `agents/coordinator/tests/test_coordinator.py` — 7: `test_full_pipeline_maps_transaction_probability_to_decision_agent`; `test_application_alias_is_used_when_applicant_data_is_none`; `test_no_history_passes_none_to_decision_agent`; `test_degraded_transaction_agent_is_not_reported_as_completed`; `test_invalid_application_short_circuits_prediction`; `test_unavailable_transaction_probability_never_reaches_decision_agent`; `test_explanation_recommendation_matches_policy`.
- `agents/application_agent/tests/test_application_agent.py` — 6: `test_valid_record_is_normalised`; `test_target_is_rejected_as_input`; `test_missing_required_fields_are_audited`; `test_days_employed_sentinel_produces_warning`; `test_implausible_age_is_rejected`; `test_non_mapping_input_is_invalid`.
- `agents/coordinator/tests/test_policy.py` — 9: `test_probability_below_approval_boundary_approves`; `test_probability_above_rejection_boundary_rejects`; `test_middle_band_goes_to_manual_review`; `test_unavailable_probability_goes_to_manual_review`; `test_policy_does_not_modify_model_probability`; `test_degraded_upstream_stage_forces_manual_review_by_default`; `test_opt_out_records_degraded_stage_but_keeps_frozen_probability_rule`; `test_opt_out_cannot_override_a_missing_final_probability`; `test_unavailable_override_is_parsed_from_environment`.
- `agents/profile_agent/tests/test_profile_agent.py` — 8: `test_config_paths_resolve_relative_to_project_root`; `test_saved_preprocessor_loads_and_outputs_311_sparse_features`; `test_feature_preparation_handles_days_employed_sentinel_and_excludes_id_target`; `test_single_and_batch_inference_with_mocked_model`; `test_invalid_inputs_raise_clear_errors`; `test_missing_artifacts_handled_gracefully`; `test_model_wrapper_saves_and_loads_real_sklearn_pickle`; `test_trained_random_forest_end_to_end_inference`.
- `agents/decision_agent/tests/test_lr_and_fingerprints.py` — 29: `test_record_optimizer_lr_valid_via_lr_attr`; `test_record_optimizer_lr_valid_via_learning_rate_attr`; `test_record_optimizer_lr_negative_raises`; `test_record_optimizer_lr_zero_raises`; `test_record_optimizer_lr_nan_raises`; `test_record_optimizer_lr_inf_raises`; `test_record_optimizer_lr_missing_attribute_raises`; `test_extract_stage_a_lr_schedule_normal`; `test_extract_stage_a_lr_schedule_selects_first_on_tie`; `test_extract_stage_a_lr_schedule_single_epoch`; `test_extract_stage_a_lr_schedule_empty_val_history_raises`; `test_extract_stage_a_lr_schedule_mismatched_count_raises`; `test_extract_stage_a_lr_schedule_non_finite_score_raises`; `test_make_stage_b_lr_scheduler_fn_correct_lookup`; `test_make_stage_b_lr_scheduler_fn_ignores_current_lr_arg`; `test_make_stage_b_lr_scheduler_fn_out_of_bounds_raises`; `test_make_stage_b_lr_scheduler_fn_negative_epoch_raises`; `test_make_stage_b_lr_scheduler_fn_empty_schedule_raises`; `test_verify_stage_b_lr_schedule_matching_passes`; `test_verify_stage_b_lr_schedule_within_rtol_passes`; `test_verify_stage_b_lr_schedule_count_mismatch_raises`; `test_verify_stage_b_lr_schedule_value_mismatch_raises`; `test_compute_pipeline_fingerprints_produces_five_keys`; `test_compute_pipeline_fingerprints_deterministic`; `test_compute_pipeline_fingerprints_all_non_empty_strings`; `test_compute_pipeline_fingerprints_changing_one_source_propagates`; `test_compute_pipeline_fingerprints_split_depends_on_split_files`; `test_compute_pipeline_fingerprints_missing_key_raises`; `test_compute_pipeline_fingerprints_missing_multiple_keys_raises`.
- `agents/decision_agent/tests/test_oof_pipeline.py` — 12: `test_fold_assignment_reproducibility_and_joint_stratification`; `test_fold_construction_rejects_duplicate_ids_and_invalid_binary_labels`; `test_train_val_test_separation_rejects_leakage`; `test_manifest_size_checksum_fingerprint_metadata_and_missing_artifacts`; `test_cached_fold_duplicates_ids_and_status_validation`; `test_meta_dataset_integrity_errors`; `test_monthly_validation_empty_df_and_sequence_builder_checks`; `test_coherent_transaction_artifact_resolution_and_inconsistent_splits`; `test_monthly_validation_integrity_and_permitted_imputation_nans`; `test_learning_rate_recorder_epoch_begin_and_stage_b_replay`; `test_fingerprint_invalidation_completeness`; `test_notebook_imports_ast_and_single_pass_hashing`.

#### Python — backend tests

- `backend/tests/test_synthetic.py` — 3: `test_same_seed_reproduces_exact_application_and_excludes_target`; `test_different_seeds_vary_representative_numeric_features`; `test_interpolate_bounds_quantiles_to_training_range`.
- `backend/tests/test_demo.py` — 3: `test_history_scenario_contains_real_rows_without_target`; `test_no_history_scenario_has_none_history`; `test_unknown_scenario_raises_key_error`.
- `backend/tests/test_api.py` — 7: `test_health_reports_artifact_availability`; `test_scenario_list_uses_real_ids_and_no_target`; `test_evaluate_calls_coordinator`; `test_evaluate_rejects_target_field`; `test_metrics_endpoint_reads_saved_artifacts`; `test_config_endpoint_hides_secrets`; `test_scenario_evaluate_uses_server_side_scenario`.

#### Python — root platform/security tests

- `tests/test_explanation.py` — 6: `test_unconfigured_uses_deterministic_fallback`; `test_disabled_explanation_does_not_call_provider`; `test_valid_llm_json_is_accepted_but_recommendation_is_frozen`; `test_malformed_llm_json_falls_back_without_changing_recommendation`; `test_llm_request_context_contains_no_target`; `test_custom_question_cannot_add_raw_application_data`.
- `tests/test_assistant_redaction.py` — 6: `test_successful_configured_provider_keeps_explanation_but_drops_provider_identity`; `test_provider_failure_message_with_secret_url_and_token_is_redacted`; `test_provider_exception_details_are_not_returned`; `test_invalid_provider_response_does_not_expose_internal_details`; `test_unconfigured_provider_uses_deterministic_fallback_without_provider_details`; `test_disabled_explanation_keeps_fixed_safe_message`.
- `tests/test_api_security.py` — 9: `test_config_omits_absolute_project_root`; `test_metrics_omit_raw_reports_and_absolute_paths`; `test_public_diagnostics_are_redacted_and_do_not_run_live_probes`; `test_operator_token_unlocks_full_diagnostics`; `test_operator_mode_fails_closed_when_token_is_unset`; `test_evaluate_endpoint_is_rate_limited`; `test_rate_limit_buckets_are_independent`; `test_diagnostics_endpoint_is_rate_limited`; `test_every_expensive_route_has_a_rate_limit_dependency`.
- `tests/test_ollama.py` — 4: `test_not_configured_never_calls_network`; `test_success_response`; `test_http_error_is_normalized`; `test_malformed_json_response`.
- `tests/test_metric_provenance.py` — 1: `test_transaction_metrics_keep_operating_points_separate`.
- `tests/test_security_hardening.py` — 11 definitions / 14 cases: `test_public_errors_are_generic_and_details_are_logged`; `test_validation_errors_omit_submitted_values_but_keep_field_paths`; `test_target_validation_message_remains_actionable`; `test_preview_failure_details_are_logged_not_returned`; `test_public_health_and_config_never_expose_provider_details`; `test_operator_diagnostics_still_receives_provider_details`; `test_rate_limiter_prunes_expired_buckets`; `test_rate_limiter_sweeps_stale_buckets_during_checks`; `test_rate_limiter_bounds_key_count`; `test_rate_limiter_is_thread_safe`; `test_forwarded_headers_do_not_change_rate_limit_identity`.
- `tests/test_platform_api.py` — 8: `test_catalog_reads_saved_evidence_without_inventing_curves`; `test_api_reference_covers_every_registered_route`; `test_documentation_is_allowlisted`; `test_synthetic_generation_and_previews_are_deterministic_and_label_free`; `test_training_label_is_rejected_by_every_write_endpoint`; `test_diagnostics_separate_artifacts_from_live_inference`; `test_assistant_preserves_frozen_policy_recommendation`; `test_assistant_rejects_raw_applicant_features_and_training_labels`.

#### Frontend static tests

- `frontend/src/api.test.ts` — 9: `lists demo scenarios through /api/scenarios`; `evaluates a scenario with POST and no request body`; `surfaces backend error messages`; `reads catalog, diagnostics and documentation through the additive endpoints`; `posts synthetic and preview requests as JSON without a training label`; `sends only restricted frozen outputs in an explanation request`; `rejects a malformed explanation response`; `rejects TARGET at the top level and in nested history`; `accepts ordinary application data`.
- `frontend/src/a11y.test.ts` — 2: `prevents the hash navigation and focuses main content`; `does nothing when the target is missing`.
- `frontend/src/explanationState.test.ts` — 3: `clears loading, error and explanation state when the snapshot changes mid-flight`; `ignores a stale response so it cannot overwrite the new snapshot`; `applies only the current generation and clears the previous error`.
- `frontend/src/explanationContract.test.ts` — 4: `accepts a complete grounded explanation`; `rejects sparse HTTP 200 payloads that would render a mismatch tag`; `rejects an unknown source`; `keeps only frozen output fields and drops applicant feature values`.
- `frontend/src/experimentHelpers.test.ts` — 8: `loads and clamps the saved operating point`; `maps a saved probability to a class and applies the educational margins`; `builds a deterministic step curve and a meaningful chart domain`; `clamps the detail domain at both edges and keeps full range restore`; `normalizes empty arrays so both contrast branches differ`; `applies each history operation without mutating the source`; `deletes one record or the whole session history`; `reports probability differences in percentage points`.
- `frontend/src/labels.test.ts` — 3: `collapses repeated provenance segments`; `keeps distinct provenance segments`; `derives a new label without duplicating the prefix`.
- `frontend/src/preferences.test.ts` — 4: `falls back to defaults for corrupt stored values`; `preserves valid stored values and ignores unknown keys`; `cycles themes in the documented order`; `maps compact preference to a density class`.
- `frontend/src/utils.test.ts` — 4: `formats probabilities and handles missing values`; `maps recommendations to labels and tones`; `advances the seed on each ordinary generation`; `reuses a locked seed for reproducibility`.
- `frontend/src/previewState.test.ts` — 2: `clears the old preview and bumps the generation when inputs change`; `keeps the same generation when nothing changed`.

---

## Chapter 19 — Security, deployment, and operations

### 19.1 Security controls

| Control | Implementation | Status |
|---|---|---|
| Operator diagnostics | `Authorization: Bearer <OPERATOR_TOKEN>`; fail closed when unset | IMPLEMENTED |
| Public diagnostics redaction | `DiagnosticsService.public_summary()` | IMPLEMENTED |
| Assistant redaction | `_public_explanation()` fixed allowlist | IMPLEMENTED + TESTED |
| Generic errors | 400/404/500/503 public messages; server-side logging | IMPLEMENTED |
| Sanitized validation errors | 422 drops `input`/`ctx` | IMPLEMENTED |
| Rate limiting | in-process, per directly connected TCP client | IMPLEMENTED |
| Forwarding headers | ignored by limiter | IMPLEMENTED |
| CORS | env-configured origins | IMPLEMENTED |
| TARGET rejection | agent and schema layers | IMPLEMENTED |

### 19.2 Security limitations

- Rate limits are process-local and are not shared across workers, containers, or hosts.
- The operator token is a shared bearer secret, not a per-user identity system.
- The web UI never attaches the operator bearer token; UI-initiated diagnostics remain public-shaped.
- `POST /api/preview/profile` can return a local absolute path in its `source` field even though the frontend does not display it.
- No production TLS/authenticated edge boundary is configured in the local demo.
- Bounded limiter eviction can reset the window of rarely seen clients.
- Generated prose still comes from the provider when the LLM is explicitly enabled.

### 19.3 Measured backend memory

Earlier read-only measurements recorded:

| Scenario | Memory |
|---|---:|
| Import backend | 162.7 MiB |
| Health response | 170.3 MiB |
| Import TensorFlow | 355.1 MiB |
| TensorFlow + GRU | 374.2 MiB |
| All models | 413.8 MiB |
| All models + health | 417.1 MiB |
| Catalog | 249.3 MiB |
| Synthetic payload evaluation | 435.5 MiB |
| Real demo evaluation | 797.0 MiB |
| Catalog + real demo evaluation | 825.3 MiB |

Conclusion: Render Free's 512 MB tier is not viable for the complete backend. A split deployment needs at least about 1 GiB for the backend, or a smaller precomputed demo/catalog data path.

### 19.4 Hosting paths

```mermaid
flowchart TB
  A["Deployment target"]
  B["Full educational app?"]
  C["Backend >= 1 GiB<br/>artifacts + data provisioned"]
  D["Static frontend preview?"]
  E["Cloudflare Pages<br/>or GitHub Pages attempt"]
  F["Explicit VITE_API_BASE_URL"]
  G["CORS + TLS + edge auth"]
  H["Provider configured?"]
  I["LLM explanations"]
  J["Deterministic fallback"]

  A --> B
  B -- yes --> C
  C --> F
  F --> G
  G --> H
  H -- yes --> I
  H -- no --> J
  B -- no --> D
  D --> E
```

- Cloudflare Pages URL: static frontend only; backend remains local.
- GitHub Pages workflow exists but the recorded deployment attempt failed with HTTP 404 because Pages was unavailable for the private repository under the current settings. The repository was not made public to work around it.
- The stale `frontend.zip` archive was removed; build and deploy from `frontend/src/`, `package.json`, and `package-lock.json`.

### 19.5 Production gates

1. Pin and verify the complete Python dependency set.
2. Provision datasets and model artifacts securely.
3. Configure exact frontend API base, CORS origins, and backend routing.
4. Provide TLS and an authenticated edge/security boundary.
5. Replace process-local rate limits with shared edge controls.
6. Replace or strengthen the shared operator token.
7. Explicitly configure and test the LLM provider, or leave it disabled.
8. Build from source and verify the complete browser-to-backend workflow.
9. Re-run backend tests, frontend tests, typecheck, and production build in the exact deployment image. All four checks passed in the local cleanup pass, but deployment-image verification remains open.

---

## Chapter 20 — Professor defense preparation

### 20.1 One-minute project narrative

> The project separates credit-risk assessment into specialized agents. The Application Agent validates input, the Profile Agent estimates risk from applicant features using a frozen Random Forest, the Transaction Agent models monthly credit-card sequences with a frozen GRU, and the Decision Agent combines their probabilities with a history indicator using a Logistic Regression meta-model trained on out-of-fold predictions. A deterministic coordinator applies an educational business policy and optionally requests a grounded explanation. The LLM never changes model outputs. We evaluated each model on held-out test partitions, preserved saved metrics and thresholds, and built a FastAPI backend plus React frontend. The system is an educational demo, not a validated lending platform.

### 20.2 Defense Q&A

| Question | Recommended answer |
|---|---|
| Why multiple agents instead of one model? | Different data views: applicant profile versus monthly behavior. The meta-model learns a combination rather than hard-coding averaging. |
| What does the Application Agent predict? | Nothing. It validates and prepares input; the Profile Agent produces the applicant-level probability. |
| Why use a GRU for transactions? | Monthly records are ordered sequences; masking prevents padded months from being treated as data. |
| What does `no_history` mean? | No eligible monthly credit-card history. It is not zero risk and not a model failure. |
| How is `model_unavailable` different? | It is an operational artifact-loading problem, not a normal data state. |
| Why is the Profile threshold 0.1229 instead of 0.5? | It was selected on validation data to maximize default-class F1 under an 8% positive rate. |
| Why was the unweighted Random Forest selected? | It had the better validation PR-AUC among the two controlled configurations. |
| What are OOF predictions and why are they needed? | Meta-training predictions must come from upstream models that did not train on the same applicant, avoiding optimistic leakage. |
| Why align by `SK_ID_CURR`? | Applicant IDs are the only reliable cross-agent key; row order is not guaranteed. |
| Does the Decision Agent approve or reject? | No. It emits probability/class. The separate educational BusinessPolicy emits approve/reject/manual_review. |
| Can the LLM change the outcome? | No. It receives a frozen snapshot, is contract-validated, and its recommendation is copied from policy. |
| What happens if the provider fails? | Deterministic grounded fallback with explicit status; prediction and policy remain unchanged. |
| What is PR-AUC and why emphasize it? | Area under precision–recall curve; more informative than accuracy for an imbalanced target. |
| What are the final test PR-AUC values? | Transaction 0.1768, Profile 0.2189, Decision 0.2252. These are recorded historical results. |
| Why can saved accuracy at threshold 0.5 look higher? | With an 8% positive rate, predicting almost everything as class 0 gives high accuracy but little recall. Reported operating points use validation-selected thresholds, not 0.5. |
| How do you prove the frozen artifacts are intact? | Canonical hashes were checked for key transaction/profile files, and the Decision manifest's 9 files match recorded sizes and SHA-256 hashes. Epoch checkpoints and retrained files are provenance, not the active model. |
| Does a fresh clone run real inference? | No. Large datasets and model binaries are gitignored and must be provisioned or regenerated; the system degrades explicitly rather than inventing predictions. |
| Was test data used for threshold selection? | No. Thresholds were selected on validation data; test was reserved for final evaluation. |
| Why deterministic coordinator instead of LangGraph? | Fixed linear workflow with one branch; plain Python is simpler, testable, and sufficient for the educational demo. |
| Is the system production-ready? | No. Hosting, edge security, dependency pinning, artifact provisioning, and provider verification remain open. |
| What does the public frontend URL prove? | Only that a static frontend preview is available; API-backed assessment needs a reachable backend. |
| How are secrets protected? | Public responses redact provider/model/internal details; operator diagnostics require a bearer token. Rate limits are process-local only. |
| What should not be claimed? | Real lending validation, hosted backend, production readiness, live LLM verification, or invented metrics. |

### 20.3 Demonstration script

1. Start backend with the Python 3.13 environment on an explicitly configured port.
2. Set `VITE_API_BASE_URL` to that port and start the frontend.
3. Show the Assess workspace and select a real scenario or submit a valid synthetic payload.
4. Point out stage statuses: application validation, profile, transaction or no-history, decision.
5. Show the frozen probability and threshold.
6. Show the educational recommendation and state the margins.
7. Open the Assistant workspace and show that provider/model are redacted.
8. Open System/Diagnostics and explain public versus operator views.
9. Show the metrics/catalog workspace and cite saved JSON sources.
10. State limitations before questions.

### 20.4 Caveats to volunteer

- Metrics are historical, dataset-specific, and not validated for real lending.
- The Decision test positive rate differs from the Transaction test positive rate.
- The current static frontend preview does not include a backend.
- The live LLM provider path was not verified in final QA.
- Three auxiliary notebooks, two zero-byte test placeholders, the legacy website scaffold, and the stale `frontend.zip` were intentionally removed because they contained no work or were obsolete.
- `notebooks/02_data_cleaning.ipynb` remains with 60 cells but no saved outputs; it is development evidence, not fresh execution proof.
- A fresh Git clone lacks the gitignored datasets and model binaries required for live inference.
- `frontend/src/` is the authoritative frontend source; build output should be regenerated from it.
- Public diagnostics may trigger a cold-cache model probe even though returned details are redacted.
- Rate limiting is per process, not a production edge control.

---

## Appendix A — Glossary

| Term | Meaning |
|---|---|
| Application Agent | Deterministic intake validation and feature preparation component |
| Application Train | Main Home Credit applicant dataset with `TARGET` |
| Brier score | Mean squared error between predicted probability and binary outcome |
| BusinessPolicy | Educational rule layer mapping probability to approve/reject/manual_review |
| ColumnTransformer | scikit-learn utility applying different transforms to column subsets |
| Decision Agent | Logistic Regression meta-model combining upstream probabilities |
| Degraded | Evaluation state where a stage failed or produced unusable output |
| F1 | Harmonic mean of precision and recall |
| Fingerprint | Hash used to detect changes to data/config/artifacts |
| GRU | Gated Recurrent Unit recurrent neural network |
| `has_transaction_history` | Indicator telling the meta-model whether a GRU probability exists |
| Home Credit | Source of the credit-risk datasets used in the project |
| IMPLEMENTED | Source/config/artifact exists and was inspected |
| `INCOMPLETE` | Empty or partial file/component |
| LLM | Large language model; used only for explanation in this project |
| Masking | Keras layer that ignores padded sequence positions |
| Meta-model | Model trained on predictions of other models |
| `model_unavailable` | Structured status for missing/failed model artifact |
| No-history | Normal state where an applicant has no eligible monthly credit-card data |
| OOF | Out-of-fold; prediction from a model not trained on that row |
| OneHotEncoder | Encoder converting categorical values into indicator columns |
| PR-AUC | Area under the precision–recall curve |
| Preprocessing leakage | Using validation/test information to fit preprocessing |
| Profile Agent | Random Forest applicant-level predictive agent |
| PROJECT_ROOT | Canonical repository root derived in `src/common/config.py` |
| Provider redaction | Removal of provider/model/internal details from public API output |
| PR-AUC | Area under precision–recall curve |
| Random Forest | Ensemble of decision trees used for applicant-level prediction |
| RobustScaler | Scaler using quantiles, fitted on training data only |
| ROC-AUC | Area under receiver operating characteristic curve |
| Sentinel | Special value `365243` in `DAYS_EMPLOYED` requiring anomaly handling |
| Signed log transform | `sign(x) * log1p(abs(x))` |
| `SK_ID_CURR` | Applicant identifier used for alignment, never as a feature |
| Specificity | True-negative rate |
| Split alignment | Ensuring the same applicant remains in the same partition across agents |
| Target | `TARGET`; never an input feature |
| Threshold | Probability cutoff converting a score to predicted class |
| Transaction Agent | GRU agent for monthly credit-card behavior |
| `valid_with_warnings` | Application validation state with non-blocking warnings |

## Appendix B — Formula reference

| Formula | Expression | Used for |
|---|---|---|
| Signed log | `sign(x) * log1p(abs(x))` | Transaction numerical features |
| Class at threshold | `1[prob >= τ]` | All three predictive agents |
| Precision | `TP / (TP + FP)` | Default-class evaluation |
| Recall | `TP / (TP + FN)` | Default-class evaluation |
| F1 | `2PR / (P + R)` | Threshold selection |
| Brier | `mean((p - y)^2)` | Probability quality |
| Approval bound | `τ - 0.02` | Educational policy |
| Rejection bound | `τ + 0.05` | Educational policy |
| Policy probability | unchanged | `model_probability_unchanged = True` |
| OOF requirement | model trained without held-out applicant | Leakage prevention |
| Fingerprint | SHA-256 of canonical data/config | Reproducibility |

## Appendix C — Source evidence index

| Topic | Primary source |
|---|---|
| Project history and contributor attribution | `HANDOFF.md` |
| Dataset facts | `HANDOFF.md` §4; notebook 01 saved outputs |
| Transaction metrics/threshold | `models/transaction_agent/transaction_agent_final_evaluation.json`; `agents/transaction_agent/config.py` |
| Profile metrics/threshold | `models/profile_agent/profile_*.json`; `agents/profile_agent/config.py` |
| Decision metrics/threshold | `models/decision_agent/decision_*.json`; `agents/decision_agent/config.py` |
| OOF integrity | `models/decision_agent/oof_cache/oof_integrity_report.json` |
| API routes | `backend/app.py` lines 230–439; `docs/api.md` |
| Security controls | `backend/security.py`; `tests/test_api_security.py`; `tests/test_security_hardening.py` |
| Assistant redaction | `backend/app.py`; `tests/test_assistant_redaction.py` |
| Frontend workspaces | `frontend/src/pages/*.tsx` |
| Deployment gates | `DEPLOYMENT_READINESS_REPORT.md` |
| QA results | `QA_REMEDIATION_REPORT.md`; `HANDOFF.md` §§13, 19 |
| Notebook evidence | `notebook_cell_index.md` |
| File evidence | `project_file_inventory.md` |
| Cleanup evidence | `docs/repository_cleanup.md` |
| Contradictions/gaps | `documentation_audit.md` |

## Appendix D — Commands recorded in project documentation

```powershell
# Local Python environment
.\.venv313\Scripts\Activate.ps1

# Backend (documented default port 8000; handoff records local 8001 workaround)
python -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8001

# Frontend
cd frontend
$env:VITE_API_BASE_URL="http://127.0.0.1:8001"
npm run dev -- --port 5173 --strictPort

# Backend/Python tests
.\.venv313\Scripts\python.exe -m pytest -q

# Frontend checks
npm test
npm run typecheck
npm run build

# GitHub Pages base-path build
npm run build -- --base=/projet-DM/

# Historical combined agent test command
.\.venv313\Scripts\python.exe -m pytest agents\profile_agent\tests agents\transaction_agent\tests -v
```

The Python test, frontend test, typecheck, and plain production build commands were re-run during the pre-submission cleanup with the results recorded in Chapter 18 and `docs/repository_cleanup.md`. The optional Pages-base build command remains a deployment-specific invocation; the fresh default build produced `/assets/...`, so a Pages deployment must still use `--base=/projet-DM/`.

## Appendix E — Final status register

| Item | Status |
|---|---|
| Four agents and coordinator | IMPLEMENTED |
| Three frozen predictive models | IMPLEMENTED / EXECUTED |
| Educational policy | IMPLEMENTED / TESTED |
| Explanation fallback | IMPLEMENTED / TESTED with mocks |
| Live LLM provider | NOT VERIFIED |
| FastAPI backend | IMPLEMENTED / TESTED historically |
| React frontend | IMPLEMENTED / TESTED historically |
| GitHub Pages deployment | NOT VERIFIED; recorded HTTP 404 failure |
| Cloudflare static preview | recorded external claim; NOT VERIFIED here |
| Full backend hosting | NOT IMPLEMENTED |
| Production readiness | NOT READY |
| Google Drive artifacts | NOT VERIFIED locally |
| Three auxiliary notebooks | REMOVED (were zero-cell placeholders) |
| Legacy website scaffold | REMOVED (was zero-byte and obsolete) |
| Two root test placeholders | REMOVED (were zero-byte) |
| `frontend.zip` | REMOVED (stale untracked archive) |
| `02_data_cleaning.ipynb` | PRESERVED with 60 cells; no saved outputs |
| Documentation outputs | updated source docs plus files under `documentation/technical_encyclopedia/` |

## Appendix F — Closing statement

The strongest defensible characterization is: **a completed educational multi-agent ML application with frozen predictive artifacts, deterministic orchestration, an isolated optional explanation layer, a FastAPI backend, a connected React frontend, and recorded QA—not a production lending platform and not a fully hosted end-to-end service.** All quantitative claims in this encyclopedia are tied to saved files or recorded outputs, and every unresolved claim is labeled rather than silently treated as fact.

