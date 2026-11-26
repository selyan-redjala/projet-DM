# Profile Agent (Random Forest)

**Status:** Production code, unit tests, and training notebook pipeline implemented; awaiting execution of Sections 13–18 in `notebooks/04_random_forest_profile.ipynb` to generate and download the trained Random Forest model artifact (`profile_random_forest.joblib`).

## 1. Purpose

The **Profile Agent** evaluates an applicant's socio-professional, demographic, and financial profile using a **Random Forest** classifier and estimates their probability of default (`TARGET = 1`). Unlike the Transaction Agent (which only covers the 86,905 applicants with credit-card history), the Profile Agent produces a risk estimate for **every** applicant in `application_train.csv` (307,511 applicants).

## 2. Dataset & Target Definition

- **Source Dataset:** `data/raw/application_train.csv` (307,511 applicants × 122 columns).
- **Primary Identifier:** `SK_ID_CURR` (excluded from model features).
- **Target Variable (`TARGET`):**
  - `0`: No recorded payment difficulties (`282,686` applicants, `91.93%`)
  - `1`: Client with payment difficulties (`24,825` applicants, `8.07%`)
- **Split Preservation (`docs/data_and_leakage_rules.md`):**
  - All `86,905` overlapping applicants retain their exact `train`/`val`/`test` assignments from `models/transaction_agent/transaction_split_ids.npz`.
  - The remaining `220,606` applicants are stratified `70% / 15% / 15%` (`random_state=42`) and merged into `models/profile_agent/profile_split_ids.npz`.

## 3. Architecture & Module Layout

```text
agents/profile_agent/
├── __init__.py                             # Public exports (ProfileAgent, ProfilePreprocessor, ...)
├── config.py                               # Relative artifact paths, constants, config/metric loaders
├── preprocessing.py                        # Stateless DAYS_EMPLOYED prep + fitted ColumnTransformer loader
├── model.py                                # Random Forest joblib loader & sparse/dense inference wrapper
├── agent.py                                # End-to-end ProfileAgent API (single & batch prediction)
├── notebooks/
│   └── 04_random_forest_profile.ipynb      # EDA, split creation, preprocessing, RF training & evaluation
├── tests/
│   ├── __init__.py
│   └── test_profile_agent.py               # Unit tests (mocked RF) + skipped integration test until trained
└── README.md
```

## 4. Preprocessing Pipeline

1. **Stateless Preparation (`prepare_profile_features`):**
   - Excludes `SK_ID_CURR` and `TARGET`.
   - Replaces the Home Credit sentinel `DAYS_EMPLOYED == 365243` with `np.nan` and creates a binary indicator `DAYS_EMPLOYED_ANOMALY` (`1` if sentinel, else `0`).
   - Preserves training column order (`121` prepared input features) and normalizes categorical missing values to `np.nan`.
2. **Fitted `ColumnTransformer` (`models/profile_agent/profile_preprocessor.joblib`):**
   - **Numerical branch (`105` inputs):** `SimpleImputer(strategy="median", add_indicator=True)`.
   - **Categorical branch (`16` inputs):** `SimpleImputer(strategy="constant", fill_value="MISSING")` + `OneHotEncoder(handle_unknown="ignore", sparse_output=True)`.
   - Fitted **on training data only**, producing a **311-feature sparse CSR matrix**.

## 5. Class Imbalance & Training / Evaluation Workflow

- Because only `8.07%` of applicants default, accuracy alone is misleading (`~91.93%` majority baseline).
- Section 13–14 of `04_random_forest_profile.ipynb` compares `class_weight=None` against `class_weight="balanced_subsample"` configurations (`random_state=42`) using **validation PR-AUC** as the primary selection metric, then selects the classification threshold on **validation data only** (maximizing default-class F1-score).
- Section 15 evaluates the frozen model and threshold once on the untouched test set, and Section 16 computes MDI and validation permutation feature importance.

## 6. Artifacts (`models/profile_agent/`)

| Artifact | Status | Description |
|---|---|---|
| `profile_split_ids.npz` | **Present** | Locked + stratified `train_ids`, `val_ids`, `test_ids` |
| `profile_split_summary.json` | **Present** | Split counts and target rates |
| `profile_preprocessor.joblib` | **Present** | Fitted 311-feature `ColumnTransformer` |
| `profile_preprocessing_summary.json` | **Present** | Input/output schema and preprocessing metadata |
| `profile_random_forest.joblib` | **Pending Colab run** | Trained Random Forest classifier (Sections 13–17) |
| `profile_model_config.json` | **Pending Colab run** | Hyperparameters and validation-selected threshold |
| `profile_validation_metrics.json` | **Pending Colab run** | Candidate comparison and selected validation metrics |
| `profile_test_metrics.json` | **Pending Colab run** | Final untouched test metrics and confusion matrix |
| `profile_feature_importance.csv` | **Pending Colab run** | MDI and validation permutation importance |

## 7. Inference Usage Example

```python
from agents.profile_agent import ProfileAgent

agent = ProfileAgent()
result = agent.predict(
    {
        "SK_ID_CURR": 100006,
        "AMT_INCOME_TOTAL": 135000.0,
        "AMT_CREDIT": 312682.5,
        "DAYS_BIRTH": -19005,
        "DAYS_EMPLOYED": -3039,
        "NAME_CONTRACT_TYPE": "Cash loans",
    }
)
# Returns structured dict with default_probability, predicted_class, threshold, risk_label
```

For multiple applicants, call `agent.predict_batch(records_df_or_list)`. To handle missing model artifacts gracefully without raising `FileNotFoundError`, pass `raise_on_missing_model=False`.

## 8. Decision Agent Integration Contract

`ProfileAgent.predict(...)` returns a deterministic JSON-serializable dictionary (and `predict_batch(...)` returns a list of these dictionaries):

```json
{
  "agent": "profile_agent",
  "status": "predicted",
  "applicant_id": 100006,
  "default_probability": 0.27,
  "threshold": 0.5,
  "predicted_class": 0,
  "risk_label": "Low risk",
  "metadata": {
    "n_features_out": 311,
    "days_employed_anomaly": false,
    "model_available_locally": true
  }
}
```

- **How the future Decision Agent (Logistic Regression) consumes this:**
  - The Decision Agent receives `profile_result["default_probability"]` alongside `transaction_result["default_probability"]` and `transaction_result["has_history"]` (for applicants without credit-card history, `transaction_result["status"] == "no_history"` and `transaction_result["default_probability"] is None`).
  - Because `profile_split_ids.npz` locks all `86,905` overlapping IDs to the exact `train` / `val` / `test` partitions of `transaction_split_ids.npz`, the Decision Agent can combine out-of-sample probabilities across splits without cross-agent leakage.

## 9. Running Tests

Run from the project root using `.venv313`:

```powershell
.venv313\Scripts\python.exe -m pytest agents/profile_agent/tests -v
```

- Unit tests validate config paths, `profile_preprocessor.joblib` loading (311 sparse CSR features), `DAYS_EMPLOYED == 365243` preparation, `SK_ID_CURR`/`TARGET` exclusion, single/batch inference (with a mocked estimator), invalid input handling, and missing artifact handling.
- The end-to-end real-model test is automatically skipped until `models/profile_agent/profile_random_forest.joblib` is generated from Sections 13–17 of the notebook.

## 10. Known Limitations

- The trained Random Forest model (`profile_random_forest.joblib`) and evaluation JSONs do not exist locally yet until Sections 13–18 of `04_random_forest_profile.ipynb` are executed in Google Colab and downloaded to `models/profile_agent/`.
- `ProfileAgent.predict()` requires at least one recognized Profile Agent feature column in the input dictionary/DataFrame; missing optional profile fields are imputed using the training-fitted `SimpleImputer`.
- Impurity-based and permutation feature importances reflect predictive association, not causal risk factors.
