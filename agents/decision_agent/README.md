# Decision Agent (Logistic Regression)

**Status:** OOF meta-dataset generation, Logistic Regression training/evaluation, artifact persistence, and inference are implemented. The three-way business decision policy (`approve` / `reject` / `manual_review`) is **not yet implemented** and remains pending.

## 1. Responsibility

The **Decision Agent** is the final layer of the multi-agent credit-risk pipeline. It combines:

- `profile_default_probability` from the **Profile Agent** (Random Forest)
- `transaction_default_probability` from the **Transaction Agent** (GRU)
- `has_transaction_history`, which identifies applicants without credit-card history

through a trained Logistic Regression pipeline to produce:

- a final **default probability** in `[0, 1]`
- a binary **predicted class** (`0` = non-default, `1` = default)

It does **not** yet produce a business decision. No `approve` / `reject` / `manual_review` policy, cost matrix, or arbitrary business thresholds are implemented or assumed.

## 2. Components

```text
agents/decision_agent/
├── __init__.py                             # Public OOF pipeline utilities
├── agent.py                                # DecisionAgent inference API and input validation
├── model.py                                # DecisionLogisticModel loader / feature contract
├── config.py                               # Feature order, thresholds, artifact-root resolution
├── preprocessing.py                        # Feature extraction and sklearn preprocessing helpers
├── oof_pipeline.py                         # Source hashing, manifests, split/schema checks
├── notebooks/
│   └── 05_logistic_regression.ipynb        # OOF generation, LR training, evaluation, artifact saving
├── tests/
│   ├── __init__.py
│   ├── test_oof_pipeline.py                # OOF fold integrity, manifests, schema checks
│   ├── test_lr_and_fingerprints.py         # LR helpers and fingerprint utilities
│   ├── test_decision_artifact_paths.py     # Artifact-root resolution and path consistency
│   └── test_decision_agent_inference.py    # Input validation, batching, feature contract, thresholds
└── README.md
```

## 3. Leakage-Free OOF Methodology (`05_logistic_regression.ipynb`)

1. **Repository & Artifact Verification**
   - Separates `REPO_ROOT` (Python source modules) from `PROJECT_ROOT` (`/content/drive/MyDrive/credit_risk_project/` in Colab).
   - Verifies Parquet readability, resolves the Transaction Agent artifacts from a single coherent directory, and hashes source datasets plus configs once.

2. **Joint 5-Fold Stratification (`215,257` Profile training applicants)**
   - `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)` stratified on `TARGET + "_" + has_transaction_history`.
   - `has_transaction_history` comes from `transaction_split_ids.npz["train_ids"]` (`60,833` with history; `154,424` without).
   - Both upstream agents share identical fold assignments keyed by `SK_ID_CURR`.

3. **Profile Agent 5-Fold OOF**
   - Fits a fresh `ColumnTransformer` and `RandomForestClassifier` per fold on fold-training rows only.

4. **Transaction Agent 5-Fold OOF**
   - **Stage A:** Inner `90% / 10%` stratified split to select `selected_epochs` and capture the exact per-epoch learning-rate schedule.
   - **Stage B:** Refits medians, `RobustScaler`, `class_weight="balanced"`, and a fresh GRU on 100% of the outer fold's Transaction training applicants, reproducing the captured schedule.
   - Applicants without credit-card history receive `has_transaction_history = 0`, `transaction_default_probability = NaN`, `transaction_status = "no_history"`.

5. **Strict Checkpoint Verification & Resume**
   - Every stage writes files atomically and records manifests with source/config fingerprints, fold/split metadata, byte sizes, and SHA-256 checksums.
   - Resumed sessions verify all checks plus exact `SK_ID_CURR` sets before reusing cached outputs.

6. **Validation (`46,127`) & Test (`46,127`) Scoring**
   - Scored once using the untouched final Profile and Transaction artifacts.

## 4. Meta-Dataset Schema

Generated under `models/decision_agent/oof_cache/`:

- `meta_train_oof.parquet` (`215,257` rows: `60,833` with history, `154,424` without)
- `meta_val.parquet` (`46,127` rows: `13,036` with history, `33,091` without)
- `meta_test.parquet` (`46,127` rows: `13,036` with history, `33,091` without)

Columns:

- `SK_ID_CURR` — alignment key only; **never** a Logistic Regression feature
- `profile_default_probability` — `float64` in `[0.0, 1.0]`
- `transaction_default_probability` — `float64` in `[0.0, 1.0]`, or `NaN` when `has_transaction_history == 0`
- `has_transaction_history` — `int8`: `1` or `0`
- `transaction_status` — `"predicted"` or `"no_history"`
- `TARGET` — `int64`: `0` or `1`

Upstream `predicted_class` values and thresholds are intentionally excluded.

## 5. Logistic Regression Training & Evaluation

The final model uses exactly these three features, in this order:

1. `profile_default_probability`
2. `transaction_default_probability`
3. `has_transaction_history`

`SK_ID_CURR`, `TARGET`, and `transaction_status` are excluded.

Training compares a small grid of sklearn `Pipeline` candidates (`SimpleImputer` → `StandardScaler` → `LogisticRegression`):

- **Imputation:** constant `0.0`, training mean, training median
- **Regularisation:** `C ∈ {0.01, 0.1, 1.0}`
- **Class weight:** `None`, `"balanced"`

All preprocessing is fitted on the training split only. Selection uses **validation PR-AUC**, with deterministic tie-breakers. The classification threshold is selected on validation only by maximising default-class F1, then frozen before a single test-set evaluation.

Evaluation reports PR-AUC, ROC-AUC, accuracy, precision, recall, F1, confusion matrix, and Brier score, alongside Profile-only and simple-average baselines. Selected hyperparameters, feature order, threshold, metrics, and OOF provenance are saved in the configuration and evaluation artifacts.

The selected threshold recorded in the saved configuration is approximately **`0.1261404`**. `DecisionAgent` loads it from `decision_agent_config.json`; it is not hard-coded in the inference API.

## 6. Saved Artifacts

Artifacts are written under `<project_root>/models/decision_agent/` (in Colab, the persistent Drive project root), never inside `oof_cache/`:

- `decision_agent_pipeline.joblib` — complete fitted `SimpleImputer → StandardScaler → LogisticRegression` pipeline
- `decision_agent_config.json` — feature order, selected hyperparameters, threshold, provenance
- `decision_preprocessing_summary.json` — learned imputation and scaling statistics
- `decision_validation_metrics.json`
- `decision_test_metrics.json`
- `decision_model_selection_results.json`
- `decision_split_summary.json`
- `decision_evaluation_report.json`
- `decision_validation_threshold_curve.csv`
- `decision_agent_manifest.json`

The saved pipeline accepts raw three-feature arrays, including `NaN` transaction probabilities, because imputation and scaling are part of the pipeline.

### Artifact-root resolution

`DecisionAgent` resolves artifact paths in this order:

1. Explicit `model_dir=` argument
2. `DECISION_AGENT_PROJECT_ROOT` environment variable
3. Repository-relative default: `<repo>/models/decision_agent`

In Colab:

```python
import os

os.environ["DECISION_AGENT_PROJECT_ROOT"] = "/content/drive/MyDrive/credit_risk_project"

from agents.decision_agent.agent import DecisionAgent

agent = DecisionAgent()
```

Each explicit path argument (`pipeline_path`, `config_path`, `validation_metrics_path`, `test_metrics_path`) overrides only that artifact; the remaining paths still resolve from the selected root. No duplicate artifact directories are created and saved artifacts are never moved or rewritten by inference.

## 7. Inference API

```python
from agents.decision_agent.agent import DecisionAgent

agent = DecisionAgent()

result = agent.predict(
    applicant_id=12345,
    profile_default_probability=0.12,
    transaction_default_probability=0.08,
    has_transaction_history=True,
)
```

Batch inference:

```python
records = [
    {
        "applicant_id": 1,
        "profile_default_probability": 0.30,
        "transaction_default_probability": None,
        "has_transaction_history": False,
    },
    {
        "applicant_id": 2,
        "profile_default_probability": 0.05,
        "transaction_default_probability": 0.02,
        "has_transaction_history": True,
    },
]
results = agent.predict_batch(records)
```

### Input rules

- `profile_default_probability` must be a finite probability in `[0, 1]`.
- `has_transaction_history` must be a boolean or integer `0` / `1`. Other integers such as `2` or `-1` are rejected.
- When history exists, `transaction_default_probability` must be a finite probability in `[0, 1]`.
- When history does not exist, `transaction_default_probability` must be `None` or a numeric NaN (`float("nan")`, `np.nan`, `np.float32("nan")`). Other values are rejected.
- Prediction thresholds must be finite values in `[0, 1]`.

Invalid records produce an `invalid_input` result without aborting the batch. Result order matches input order, and valid records are still predicted when other records are invalid. If the model artifact is unavailable, the existing behavior is preserved: raise `FileNotFoundError` by default, or return `model_unavailable` results when `raise_on_missing_model=False`.

### Output

```text
{
  "agent": "decision_agent",
  "status": "predicted" | "invalid_input" | "model_unavailable",
  "applicant_id": int | None,
  "default_probability": float | None,
  "threshold": float,
  "predicted_class": 0 | 1 | None,
  "risk_label": "Low risk" | "High risk" | str,
  "has_transaction_history": bool | None,
  "metadata": {...}
}
```

## 8. Pending Business Decision Policy

The Decision Agent currently returns a probability and a binary predicted class only. The three-way business policy is still pending:

- `approve`
- `reject`
- `manual_review`

No business decision rules, cost-sensitive cut-offs, or additional arbitrary thresholds should be invented until that policy is explicitly defined and approved. The saved statistical threshold (`≈ 0.1261404`) is a model-evaluation threshold, not a business policy.

## 9. Local Unit Tests

```powershell
.venv313\Scripts\python.exe -m pytest agents/decision_agent/tests -v
```

Inference tests use a lightweight fake pipeline and temporary placeholder artifacts; they do not load or retrain the real model.

## 10. Known Limitations

- The three-way business decision policy is not implemented.
- The saved threshold is selected for validation F1, not for business costs or manual-review capacity.
- `DecisionLogisticModel.predict_proba()` requires exactly the three features in the documented order; DataFrame callers are checked by column name and order.
- Inference does not regenerate OOF predictions or retrain upstream agents.
