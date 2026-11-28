# Credit Risk Multi-Agent System — Complete Project Handoff

**Project title:** Octroi Décentralisé de Crédit & Analyse de Solvabilité
**English title:** Decentralized Credit Allocation & Creditworthiness Analysis
**Repository:** https://github.com/selyan-redjala/projet-DM
**Last updated:** 28 November 2026
**Project status:** The four agents, deterministic coordinator, educational business policy, FastAPI backend, React frontend, security controls, and optional Ollama explanation adapter are implemented and integrated. The private GitHub `main` branch includes platform PR #3 (merge commit `fb8ae3f`). The frontend is published on Cloudflare Pages; the backend remains local. Full hosting is optional and unfinished. Sections 1–9 preserve the detailed predictive-agent history; later status sections supersede earlier roadmap statements.

---

# 1. Project Overview

## 1.1. What is this project?

This project aims to build a multi-agent machine learning system for evaluating the creditworthiness of loan applicants.

Instead of using one model to analyze every available piece of information, the system separates the analysis into specialized agents.

Each agent analyzes a different aspect of an applicant's financial situation. Their outputs are intended to be combined by a final decision-making agent.

The project uses the Home Credit Default Risk dataset.

The main prediction target is:

- `TARGET = 0`: The applicant did not experience the defined payment difficulties.
- `TARGET = 1`: The applicant experienced payment difficulties.

This is a binary classification problem with an imbalanced target: approximately 91.93% of applicants have `TARGET = 0`, while 8.07% have `TARGET = 1` in the main training population.

## 1.2. Planned architecture

| Agent | Responsibility | Technology |
|---|---|---|
| Application Agent | Handle and validate applicant information | Application logic |
| Transaction Agent | Analyze monthly credit-card behavior | GRU / RNN |
| Profile Agent | Analyze applicant-level financial and demographic information | Random Forest |
| Decision Agent | Combine specialized agents' predictions | Logistic Regression |
| Coordinator | Coordinate the agents and overall workflow | Implemented deterministic Python (LangGraph evaluated and declined) |

The predictive agents are responsible for numerical predictions.

An optional LLM explanation layer is planned to explain the results in understandable language. It must not replace the predictive models or generate the creditworthiness score itself.

**Original implementation status at the time of writing:** Transaction Agent and Profile Agent were implemented first. The Decision Agent, Application Agent and Coordinator were completed later; see Section 19 for the final integrated state.

---

# 2. Contributors and Responsibilities

The following attribution reflects the work completed so far.

| Contributor | Responsibilities |
|---|---|
| **Yasmine Boudjellil** | Transaction Agent: monthly transaction data preparation, RNN/GRU notebook work, sequence construction, preprocessing, model training, evaluation, saved artifacts, and Transaction Agent implementation |
| **Selyan Redjala** | Profile Agent: applicant-level data preparation, feature engineering, preprocessing pipeline, Random Forest experiments, model selection, evaluation, saved artifacts, Profile Agent implementation, documentation, and tests |
| **Mohamed Amine** | Decision Agent / Logistic Regression: OOF meta-data pipeline, model selection, threshold selection, evaluation, implementation, tests, and associated artifacts |

---

# 3. Repository and Development Environment

## 3.1. Repository

GitHub:

https://github.com/selyan-redjala/projet-DM

Local Windows project directory:

`C:\Users\lenovo\Documents\credit_risk_multi_agent`

Google Drive project directory used by Colab:

`/content/drive/MyDrive/credit_risk_project/`

The project is developed mainly in Visual Studio Code, with Google Colab used for computationally expensive notebook work.

## 3.2. Main project structure

The repository now contains the predictive agents and the integrated application platform. This is a representative structure; data files and trained model binaries may be absent from a fresh clone because they are not committed to Git.

```text
credit_risk_multi_agent/
├── agents/
│   ├── application_agent/       # Intake validation and feature preparation
│   ├── coordinator/             # Deterministic orchestration and business policy
│   ├── transaction_agent/       # GRU inference, preprocessing, tests, prompts/LLM
│   ├── profile_agent/           # Random Forest inference and preprocessing
│   └── decision_agent/          # Logistic Regression meta-model and OOF pipeline
├── backend/                     # FastAPI app, schemas, catalog, demo, diagnostics, security
│   └── tests/
├── frontend/                    # React + TypeScript application and frontend tests
│   └── src/
│       ├── components/
│       └── pages/                # Assess, Assistant, Discover, Explore, Experiment, System
├── data/
│   ├── raw/
│   └── processed/
├── models/                      # Local model artifacts; generally gitignored
├── notebooks/                   # Shared data preparation notebook
├── src/common/                  # Explanation contract and Ollama adapter
├── docs/                         # Architecture, API, policy, setup, scenarios
├── tests/                        # Platform, security, explanation, and integration tests
├── .github/workflows/            # GitHub Pages workflow (not the active public hosting path)
├── README.md
├── HANDOFF.md
└── DEPLOYMENT_READINESS_REPORT.md
```

**Pre-submission cleanup.** The empty legacy `website/` Flask scaffold, the zero-cell notebooks `06_fraud_detection.ipynb`, `07_model_evaluation.ipynb`, and `08_multi_agent_testing.ipynb`, the zero-byte `tests/test_agents.py` and `tests/test_preprocessing.py` placeholders, and the stale untracked `frontend.zip` archive were removed. Their removal does not delete an experiment result: those notebooks had no cells or saved outputs. `data/raw/creditcard.csv` remains as auxiliary fraud data, but no fraud experiment was completed in this workspace. `notebooks/02_data_cleaning.ipynb` remains intentionally because it contains 60 cells, even though no saved execution output is present. Zero-byte `.gitkeep` and `__init__.py` files are preserved as directory/package markers. See `docs/repository_cleanup.md` for the exact deletion list, preserved files, and fresh verification results.

## 3.3. Development environment

- Windows.
- Visual Studio Code.
- Python 3.13.12 in `.venv313` for local testing.
- Google Colab for notebook execution.
- TensorFlow 2.21.0.
- scikit-learn 1.6.1 for the Profile Agent.
- Git and GitHub.

Local Python executable used for tests:

```powershell
.\.venv313\Scripts\python.exe
```

Combined agent tests:

```powershell
.\.venv313\Scripts\python.exe -m pytest agents\profile_agent\tests agents\transaction_agent\tests -v
```

The last recorded combined test result was **17 passed**.

---

# 4. Datasets

## 4.1. Home Credit datasets

The project uses the Home Credit Default Risk dataset.

Downloaded files include:

| File | Purpose |
|---|---|
| `application_train.csv` | Applicant-level information and target labels |
| `credit_card_balance.csv` | Monthly credit-card balance and behavior |
| `installments_payments.csv` | Installment payment history |
| `HomeCredit_columns_description.csv` | Descriptions of dataset columns |
| `creditcard.csv` | Separate auxiliary fraud-detection dataset |

The fraud dataset is separate from the main credit-risk pipeline.

## 4.2. Main applicant dataset

File:

`data/raw/application_train.csv`

Verified dimensions:

- 307,511 rows.
- 122 columns.
- One row per applicant.
- Identifier: `SK_ID_CURR`.
- Target: `TARGET`.
- No missing applicant IDs in the verified dataset.

Target distribution:

| Class | Meaning | Number | Percentage |
|---|---|---:|---:|
| 0 | No recorded payment difficulties | 282,686 | 91.93% |
| 1 | Payment difficulties | 24,825 | 8.07% |

## 4.3. Credit-card transaction dataset

File:

`data/raw/credit_card_balance.csv`

Contains monthly credit-card records rather than one row per applicant.

The Transaction Agent uses this dataset to analyze behavior over time.

Verified population used by the Transaction Agent:

- 86,905 applicants with eligible credit-card history and labels.
- 220,606 applicants without eligible transaction history.

The absence of transaction history does not mean that the applicant has zero risk.

## 4.4. Processed monthly dataset

File:

`data/processed/credit_card_monthly.parquet`

This is the processed monthly dataset used by the Transaction Agent.

It avoids repeatedly processing the original large CSV.

The precise monthly feature-generation process is documented in:

`notebooks/02_data_cleaning.ipynb`

---

# 5. Data Preparation and Cleaning

Main notebook:

`notebooks/02_data_cleaning.ipynb`

This notebook is the main reference for preparing monthly transaction data and constructing the Transaction Agent splits.

## 5.1. Loading and filtering

The notebook loads the application dataset and processed monthly dataset.

It identifies applicants with eligible transaction history and known target labels.

Monthly records are then filtered to those eligible applicant IDs.

## 5.2. Transaction features

The final Transaction Agent input contains 26 features:

- 9 binary features.
- 17 numerical features.

Binary features:

```text
AMT_INST_MIN_REGULARITY_MISSING
CNT_INSTALMENT_MATURE_CUM_MISSING
STATUS_Active
STATUS_Approved
STATUS_Completed
STATUS_Demand
STATUS_Refused
STATUS_Sent proposal
STATUS_Signed
```

The remaining 17 features are numerical transaction features.

Applicant ID and monthly ordering information are used for grouping and sorting, not as predictive inputs.

## 5.3. Missing-value treatment

Two numerical features require median imputation:

```text
AMT_INST_MIN_REGULARITY
CNT_INSTALMENT_MATURE_CUM
```

Medians are calculated from training data only and applied to all splits.

## 5.4. Signed logarithmic transformation

Twelve numerical features receive the signed transformation:

```python
np.sign(x) * np.log1p(np.abs(x))
```

Features:

```text
AMT_DRAWINGS_CURRENT
AMT_DRAWINGS_ATM_CURRENT
AMT_DRAWINGS_OTHER_CURRENT
AMT_DRAWINGS_POS_CURRENT
CNT_DRAWINGS_CURRENT
CNT_DRAWINGS_ATM_CURRENT
CNT_DRAWINGS_OTHER_CURRENT
CNT_DRAWINGS_POS_CURRENT
AMT_PAYMENT_CURRENT
AMT_PAYMENT_TOTAL_CURRENT
SK_DPD
SK_DPD_DEF
```

This reduces the effect of extreme values while preserving negative values.

## 5.5. Robust scaling

A `RobustScaler` is fitted using training data only.

The final order is:

1. Calculate training medians.
2. Impute missing values in all splits.
3. Apply signed logarithmic transformation.
4. Fit the scaler on training data.
5. Transform validation and test data using that scaler.

The final preprocessing configuration and scaler are saved for inference.

---

# 6. Transaction Agent — GRU / RNN

**Contributor: Yasmine Boudjellil**

Notebook:

`agents/transaction_agent/notebooks/03_rnn_transactions.ipynb`

Source code:

`agents/transaction_agent/`

## 6.1. Purpose

The Transaction Agent analyzes monthly financial behavior.

Unlike a tabular classifier, it receives an ordered sequence of monthly observations for each applicant.

A GRU is a recurrent neural network that can learn patterns across these time steps.

## 6.2. Sequence construction

The notebook:

1. Groups monthly records by `SK_ID_CURR`.
2. Sorts records chronologically using `MONTHS_BALANCE`.
3. Extracts the 26 monthly features.
4. Associates each sequence with the applicant's target.
5. Creates padded batches for TensorFlow.

Maximum sequence length: 96 months.

Padding value:

```text
-999.0
```

The Masking layer prevents padding from being treated as real financial information.

## 6.3. Applicant split

| Split | Applicants |
|---|---:|
| Train | 60,833 |
| Validation | 13,036 |
| Test | 13,036 |
| Total | 86,905 |

All monthly records belonging to one applicant stay in the same split.

Split file:

`models/transaction_agent/transaction_split_ids.npz`

## 6.4. Model architecture

```text
Input: (None, 26)
       |
Masking(mask_value=-999.0)
       |
GRU(64)
       |
Dropout(0.3)
       |
Dense(32, activation="relu")
       |
Dense(1, activation="sigmoid")
```

Trainable parameters: **19,777**

Training:

- Adam optimizer.
- Learning rate 0.001.
- Binary cross-entropy.
- ROC-AUC, PR-AUC, Precision, Recall.
- Class weights.
- Early stopping based on validation PR-AUC.
- Learning-rate reduction based on validation PR-AUC.

The notebook contains original training work and later corrected training cells. The later corrected training path should be used when reproducing the final model.

## 6.5. Final results

Selected threshold: **0.6220235**

| Metric | Test result |
|---|---:|
| PR-AUC | 0.1767555 |
| ROC-AUC | 0.661926 |
| F1-score | 0.258709 |

Confusion matrix:

```text
                 Predicted 0   Predicted 1

Actual 0             10,162         1,744
Actual 1                703           427
```

## 6.6. Saved artifacts

Directory:

`models/transaction_agent/`

Important files:

```text
transaction_gru_best.keras
transaction_preprocessing_config.json
transaction_robust_scaler.joblib
transaction_split_ids.npz
```

Additional final training artifacts were stored in Google Drive under:

```text
models/final/transaction_agent/
```

## 6.7. Inference behavior

With transaction history:

```text
status = "predicted"
has_history = True
sequence_length = ...
default_probability = ...
predicted_class = ...
```

Without transaction history:

```text
status = "no_history"
has_history = False
sequence_length = 0
default_probability = None
predicted_class = None
```

If the model cannot be loaded:

```text
status = "model_unavailable"
```

No history and model failure are different situations.

---

# 7. Profile Agent — Random Forest

**Contributor: Selyan Redjala**

Notebook:

`agents/profile_agent/notebooks/04_random_forest_profile.ipynb`

Implementation directory:

`agents/profile_agent/`

Saved artifacts:

`models/profile_agent/`

The Profile Agent is the first applicant-level predictive agent in the system. It analyzes the applicant's information independently of monthly transaction sequences.

Its purpose is to estimate default probability from the applicant's profile, including financial, demographic, employment, and other application information available in `application_train.csv`.

This makes it complementary to the Transaction Agent:

- Transaction Agent: What does the applicant's monthly financial behavior look like?
- Profile Agent: What do the applicant's application and profile characteristics indicate?

## 7.1. Input dataset and initial exploration

Selyan used:

`data/raw/application_train.csv`

Original dataset dimensions:

- 307,511 applicants.
- 122 columns.
- 1 applicant per row.

The target distribution is:

| Target | Number | Percentage |
|---|---:|---:|
| 0 | 282,686 | 91.93% |
| 1 | 24,825 | 8.07% |

This imbalance is important because a classifier could achieve high accuracy by mostly predicting class 0 while missing many applicants in class 1.

For this reason, the notebook compares models using metrics such as PR-AUC, ROC-AUC, precision, recall, and F1-score rather than relying on accuracy alone.

## 7.2. Excluding identifiers and the target

The Profile Agent uses applicant-level features but excludes:

```text
SK_ID_CURR
TARGET
```

Reasons:

- `SK_ID_CURR` is an identifier, not a meaningful financial characteristic.
- `TARGET` is the answer the model is supposed to predict. Including it would cause target leakage.

The notebook starts with 120 candidate features after excluding these two columns.

The raw feature set includes numerical and categorical information.

The notebook also performs applicant-level feature preparation before applying the scikit-learn preprocessing pipeline.

## 7.3. Special treatment of DAYS_EMPLOYED

The Home Credit data contains a special value:

```text
DAYS_EMPLOYED = 365243
```

This value is not treated as a normal employment duration.

Selyan's Profile Agent preprocessing handles it as an anomaly:

1. Detect rows where `DAYS_EMPLOYED` equals `365243`.
2. Replace that value with missing information.
3. Add an anomaly indicator feature so the model can still learn that the original value was unusual.

This is important because treating the value as a genuine number of employment days would distort the interpretation of the feature.

The stateless feature-preparation function is implemented in:

`agents/profile_agent/preprocessing.py`

Function:

```python
prepare_profile_features()
```

It performs feature preparation without fitting a model-dependent preprocessor.

This separation allows the same feature-preparation logic to be used during training and inference.

## 7.4. Numerical and categorical feature preprocessing

The notebook separates the applicant features into numerical and categorical columns.

The preprocessing is implemented using scikit-learn's:

- `Pipeline`
- `ColumnTransformer`
- `SimpleImputer`
- `OneHotEncoder`

### Numerical features

The numerical preprocessing pipeline uses median imputation:

```python
SimpleImputer(
    strategy="median",
    add_indicator=True
)
```

This has two effects:

1. Missing numerical values are replaced by the median calculated from training data.
2. Additional indicators are generated for features that contain missing values.

The missingness indicators can be useful because the fact that a financial or demographic value is missing may itself carry information.

### Categorical features

The categorical preprocessing pipeline uses:

```python
SimpleImputer(
    strategy="constant",
    fill_value="MISSING"
)
```

Missing categorical values are therefore represented explicitly.

The categories are then transformed using:

```python
OneHotEncoder(
    handle_unknown="ignore",
    sparse_output=True
)
```

One-hot encoding converts categorical values into numerical indicator columns that Random Forest can process.

`handle_unknown="ignore"` ensures that categories not encountered during training do not cause inference to fail.

### Combined preprocessing

The numerical and categorical transformations are combined using:

```python
ColumnTransformer(
    transformers=[
        ("num", numerical_transformer, num_feature_cols),
        ("cat", categorical_transformer, cat_feature_cols),
    ],
    remainder="drop",
    sparse_threshold=1.0,
    verbose_feature_names_out=True,
)
```

This creates one combined feature matrix.

The resulting transformed feature count is:

**311 features.**

The transformed matrices are sparse where appropriate. Sparse matrices avoid storing large numbers of zero values unnecessarily and reduce memory usage for one-hot encoded categorical variables.

## 7.5. Preventing preprocessing leakage

A critical part of Selyan's implementation is that the preprocessor is fitted only on training data.

The notebook follows this pattern:

```python
X_train_transformed = profile_preprocessor.fit_transform(X_train_prep)

X_val_transformed = profile_preprocessor.transform(X_val_prep)
X_test_transformed = profile_preprocessor.transform(X_test_prep)
```

This means:

- The training data determines numerical medians.
- The training data determines missingness-indicator structure.
- The training data determines categorical encoding.
- Validation and test data are transformed using the already fitted preprocessor.

The notebook also verifies:

- No applicant identifier is present in the feature columns.
- The target is not present in the feature columns.
- The transformed row counts match the original split sizes.
- All three transformed matrices have the same number of columns.
- No NaN values remain after imputation.
- The matrices contain finite values.
- Sparse matrices are checked without unnecessarily converting them into dense matrices.

This makes the preprocessing process reproducible and avoids using validation or test information to fit preprocessing parameters.

## 7.6. Shared train/validation/test split

Selyan did not independently split the complete application dataset without considering the Transaction Agent.

Instead, the Profile split was designed to preserve the Transaction Agent's existing applicant assignments.

The Transaction Agent already had fixed train, validation, and test applicant IDs.

Those IDs were locked into the corresponding Profile splits.

The remaining applicants were then divided using stratified splitting.

Final Profile split:

| Split | Applicants |
|---|---:|
| Train | 215,257 |
| Validation | 46,127 |
| Test | 46,127 |
| Total | 307,511 |

The detailed composition is:

| Split | Transaction-history applicants | Other applicants |
|---|---:|---:|
| Train | 60,833 | 154,424 |
| Validation | 13,036 | 33,091 |
| Test | 13,036 | 33,091 |

The split process preserves the original Transaction Agent groups.

The remaining applicants are distributed across the splits using stratification, with `random_state=42`.

This is important for the future Decision Agent: predictions from both specialized agents must correspond to the same applicant and evaluation partition.

Saved split files:

```text
models/profile_agent/profile_split_ids.npz
models/profile_agent/profile_split_summary.json
```

## 7.7. Random Forest experiments

After preprocessing, Selyan trained and compared two controlled Random Forest configurations.

The goal was to compare the effect of class weighting while keeping the other hyperparameters unchanged.

Both models use:

```python
n_estimators=100
max_depth=12
min_samples_leaf=50
max_samples=0.7
random_state=42
n_jobs=-1
```

### Experiment A — Unweighted Random Forest

```python
RandomForestClassifier(
    n_estimators=100,
    max_depth=12,
    min_samples_leaf=50,
    max_samples=0.7,
    class_weight=None,
    random_state=42,
    n_jobs=-1
)
```

This model does not explicitly compensate for the target class imbalance through class weights.

### Experiment B — Balanced subsample Random Forest

```python
RandomForestClassifier(
    n_estimators=100,
    max_depth=12,
    min_samples_leaf=50,
    max_samples=0.7,
    class_weight="balanced_subsample",
    random_state=42,
    n_jobs=-1
)
```

This configuration applies balanced class weights based on each bootstrap sample.

The purpose of comparing these configurations is to determine whether class weighting improves the model's ability to identify the minority default class.

Both configurations are trained using training data only.

## 7.8. Model selection using validation PR-AUC

Selyan evaluated the two trained Random Forest models on the validation dataset.

The comparison includes:

- PR-AUC.
- ROC-AUC.
- Precision at threshold 0.5.
- Recall at threshold 0.5.
- F1-score at threshold 0.5.
- Accuracy at threshold 0.5.

The selected model is chosen strictly by validation PR-AUC.

Selected model:

**`rf_unweighted`**

This means the unweighted Random Forest achieved the better validation PR-AUC among the tested configurations.

This is an important methodological decision: the balanced model was not automatically selected merely because the target was imbalanced. Both configurations were compared empirically.

## 7.9. Classification threshold selection

The default binary classification threshold of 0.5 is not necessarily suitable for an imbalanced credit-risk problem.

Selyan therefore selected a threshold using validation predictions.

The notebook uses:

```python
precision_recall_curve(y_val, best_val_probs)
```

It calculates the F1-score for the available threshold values and chooses the threshold that maximizes the validation default-class F1-score.

Selected threshold:

**0.122966**

This threshold is then used for the final binary predictions.

The threshold is selected using validation data, not the test set.

## 7.10. Validation results

Recorded validation results for the selected Random Forest:

| Metric | Result |
|---|---:|
| PR-AUC | 0.2195 |
| ROC-AUC | 0.7345 |

The selected model and threshold are based on the validation process described above.

## 7.11. Final test evaluation

The selected Random Forest was evaluated on the test dataset.

Recorded test results:

| Metric | Result |
|---|---:|
| PR-AUC | 0.2189 |
| ROC-AUC | 0.7352 |
| Accuracy | 0.8418 |
| Precision for class 1 | 0.2241 |
| Recall for class 1 | 0.3900 |
| F1-score for class 1 | 0.2846 |

Test confusion matrix:

```text
                 Predicted 0   Predicted 1

Actual 0             37,376         5,028
Actual 1              2,271         1,452
```

Interpretation:

- 37,376 applicants in class 0 were correctly classified.
- 5,028 applicants in class 0 were incorrectly classified as class 1.
- 2,271 applicants in class 1 were missed by the model.
- 1,452 applicants in class 1 were correctly identified.

The test PR-AUC of 0.2189 is close to the validation PR-AUC of 0.2195, and the test ROC-AUC is close to the validation ROC-AUC.

This provides evidence that the recorded validation performance was reasonably consistent with the final test evaluation.

The model is not perfect: the minority-class recall is 0.3900, meaning it identifies approximately 39% of the positive cases at the selected threshold.

The metrics should therefore be interpreted as the measured performance of this particular model and threshold, not as proof that the system is ready for real-world lending decisions.

## 7.12. Saved Profile Agent artifacts

Main artifact directory:

`models/profile_agent/`

Recorded files:

```text
models/profile_agent/
│
├── profile_model_config.json
├── profile_preprocessing_summary.json
├── profile_preprocessor.joblib
├── profile_split_ids.npz
├── profile_split_summary.json
├── profile_validation_metrics.json
├── profile_test_metrics.json
├── profile_model_artifacts.zip
└── profile_split_artifacts.zip
```

Purpose of the files:

| Artifact | Purpose |
|---|---|
| `profile_model_config.json` | Stores the selected model configuration and associated settings |
| `profile_preprocessing_summary.json` | Documents the preprocessing configuration and transformed feature information |
| `profile_preprocessor.joblib` | Stores the fitted preprocessing object for inference |
| `profile_split_ids.npz` | Stores applicant IDs assigned to train, validation, and test |
| `profile_split_summary.json` | Describes split sizes and their composition |
| `profile_validation_metrics.json` | Stores validation evaluation results and threshold information |
| `profile_test_metrics.json` | Stores final test evaluation results |
| `profile_model_artifacts.zip` | Bundles Profile model-related artifacts |
| `profile_split_artifacts.zip` | Bundles split-related artifacts |

Model binaries and other large artifacts are excluded from normal Git tracking through `.gitignore` where configured.

The actual files in the local model directory should be checked before attempting to reproduce inference in another environment.

## 7.13. Profile Agent source implementation

Selyan did not stop at training a Random Forest in a notebook.

He also implemented a reusable Python agent under:

`agents/profile_agent/`

Important source files:

### `__init__.py`

Makes the Profile Agent directory importable as a Python package.

### `config.py`

Centralizes Profile Agent configuration and artifact paths/settings used by the implementation.

### `preprocessing.py`

Contains reusable feature-preparation and preprocessing logic.

Important function:

```python
prepare_profile_features()
```

It performs the stateless applicant-level feature preparation, including handling the special `DAYS_EMPLOYED` value and aligning expected features.

The fitted preprocessing object is handled separately.

The `ProfilePreprocessor` loads the saved final preprocessing object and transforms applicant information for inference.

It does not refit the saved final preprocessor during normal inference.

### `model.py`

Contains the inference wrapper:

```python
ProfileRandomForestModel
```

Its responsibilities include loading the saved Random Forest model and providing prediction methods such as:

```python
predict_proba()
predict()
```

This separates model loading and prediction from the agent's input/output responsibilities.

The final fitted Random Forest is intended for inference. It must not be used to generate training predictions for applicants on whom it was trained when constructing the Decision Agent's meta-training dataset.

### `agent.py`

Implements the structured Profile Agent interface.

It accepts applicant information, applies the preparation and prediction process, and returns a structured result.

The output contains information such as:

```text
agent = "profile_agent"
status = "predicted"
applicant_id = ...
default_probability = ...
threshold = ...
predicted_class = ...
risk_label = ...
metadata = ...
```

The metadata includes information such as the number of transformed features and whether the special employment-days anomaly was detected.

The agent also distinguishes a normal prediction from a model-loading problem:

```text
status = "model_unavailable"
```

### `README.md`

Documents the Profile Agent's purpose, usage, and implementation.

### `tests/`

Contains the Profile Agent tests.

The implementation was tested separately and also together with the Transaction Agent tests.

## 7.14. Recorded Profile inference example

One recorded inference example was:

```text
applicant_id = 100007
default_probability = 0.104731
decision_threshold = 0.122966
predicted_class = 0
```

The probability was below the selected threshold, so the Profile Agent classified the applicant as class 0.

This is an example of an individual model prediction, not a final credit decision from the complete multi-agent system.

## 7.15. Profile Agent testing

Selyan's Profile Agent test suite was run together with the Transaction Agent test suite.

Command:

```powershell
.\.venv313\Scripts\python.exe -m pytest agents\profile_agent\tests agents\transaction_agent\tests -v
```

Recorded combined result:

```text
17 passed
```

The Profile Agent implementation therefore had eight passing tests in the recorded combined run, while the Transaction Agent contributed the remaining tests.

The tests are important because the Profile Agent must work outside the original notebook.

It must load its artifacts, prepare new applicant information, make predictions, and return the expected structured output.

## 7.16. Profile Agent summary

Selyan's contribution includes the complete path from applicant-level data to a reusable prediction agent:

1. Started from the 307,511-row application dataset.
2. Excluded applicant IDs and target labels from predictive features.
3. Prepared numerical and categorical features.
4. Handled the special employment-days value.
5. Built a numerical and categorical preprocessing pipeline.
6. Fitted preprocessing using training data only.
7. Produced 311 transformed features.
8. Preserved the Transaction Agent's existing split assignments.
9. Stratified the remaining applicants.
10. Compared unweighted and balanced Random Forest configurations.
11. Selected the unweighted model using validation PR-AUC.
12. Selected a classification threshold using validation F1-score.
13. Evaluated the model on the untouched test partition.
14. Saved preprocessing, model configuration, split, and metric artifacts.
15. Implemented the Profile Agent Python package.
16. Added inference behavior and tests.

This work is a complete upstream predictive component, not merely a notebook experiment.

---

# 8. Shared Data Splits and Cross-Agent Alignment

This is one of the most important parts of the project.

The Transaction Agent and Profile Agent must make predictions for the same applicants in the same evaluation partitions.

## 8.1. Split comparison

| Split | Transaction Agent | Profile Agent |
|---|---:|---:|
| Train | 60,833 | 215,257 |
| Validation | 13,036 | 46,127 |
| Test | 13,036 | 46,127 |

The Transaction Agent only includes applicants with eligible transaction history.

The Profile Agent includes the entire labeled applicant population.

## 8.2. Cross-agent alignment

The recorded cross-agent ID comparison confirmed:

- 60,833 shared training applicants.
- 13,036 shared validation applicants.
- 13,036 shared test applicants.
- No cross-split overlap.

The Profile split construction preserves the Transaction IDs in their original partitions.

The remaining applicants are assigned using stratified splitting.

## 8.3. Why this matters

The Decision Agent must combine the outputs of the two agents for the same applicant.

Predictions must therefore be aligned by `SK_ID_CURR`, not by assuming that the two prediction arrays have identical row ordering.

---
# 9. Decision Agent — Logistic Regression Implementation

**Status: Implemented, trained, evaluated, tested, committed, and pushed to GitHub.**

**Implementation branch:** `feature/decision-agent`
**Commit:** `a0a784b`
**Commit author:** `siahmohamedamine222-bit <siahmohamedamine222@gmail.com>`
**Main directory:** `agents/decision_agent/`
**Notebook:** `agents/decision_agent/notebooks/05_logistic_regression.ipynb`

## 9.1. Purpose and place in the architecture

The Decision Agent is the third predictive component developed in the Credit Risk Multi-Agent System. Its purpose is to combine the numerical predictions produced by the Profile Agent and Transaction Agent into a final default-risk probability.

The five planned system components are:

1. **Application Agent:** receives, validates, and structures applicant information.
2. **Transaction Agent:** analyzes monthly credit-card history using a GRU neural network.
3. **Profile Agent:** analyzes applicant profile information using a Random Forest classifier.
4. **Decision Agent:** combines upstream model probabilities using Logistic Regression.
5. **Coordinator:** orchestrates the agents and their interactions, with LangGraph planned for implementation.

The Decision Agent is a supervised machine-learning meta-model. It does not independently process the original application or transaction datasets. Instead, it learns from predictions made by the two upstream predictive agents.

Its three input features are:

| Feature | Description |
|---|---|
| `profile_default_probability` | Probability of payment difficulties estimated by the Profile Agent |
| `transaction_default_probability` | Probability of payment difficulties estimated by the Transaction Agent |
| `has_transaction_history` | Indicator showing whether usable transaction history is available |

The target is `TARGET`:

- `0`: no recorded payment difficulties.
- `1`: recorded payment difficulties.

The applicant identifier `SK_ID_CURR` is retained for alignment and auditing but is not used as a Logistic Regression feature.

**Important distinction:** the current Decision Agent produces a numerical default probability and a predicted class. It is not yet a complete business approval engine. It does not currently implement an authoritative `approve`, `reject`, or `manual_review` policy. That policy must be defined and justified separately.

The optional LLM layer is intended to explain results in natural language. It must not replace the predictive models, change their numerical outputs, or independently modify the selected threshold.

## 9.2. Dataset and applicant split

The implementation uses the Home Credit Default Risk dataset.

The main applicant dataset, `application_train.csv`, contains:

- 307,511 applicants.
- 122 columns.
- 120 candidate input features after excluding `SK_ID_CURR` and `TARGET`.
- 282,686 applicants with `TARGET = 0` (91.93%).
- 24,825 applicants with `TARGET = 1` (8.07%).

The target is imbalanced: applicants with recorded payment difficulties represent approximately 8.07% of the dataset. Therefore, accuracy alone is not sufficient to evaluate the models. PR-AUC, recall, precision, F1, ROC-AUC, and Brier score are also considered.

The Decision Agent reuses the applicant split established by the Transaction Agent rather than independently creating incompatible upstream partitions.

The existing Transaction Agent split contains 86,905 applicants with transaction history:

| Partition | Applicants |
|---|---:|
| Train | 60,833 |
| Validation | 13,036 |
| Test | 13,036 |
| Total | 86,905 |

The Decision Agent's meta-datasets contain all 307,511 applicants, including applicants without usable transaction history.

Final meta-dataset sizes:

| Dataset | Total rows | With transaction history | Without transaction history |
|---|---:|---:|---:|
| `meta_train_oof` | 215,257 | 60,833 | 154,424 |
| `meta_val` | 46,127 | 13,036 | 33,091 |
| `meta_test` | 46,127 | 13,036 | 33,091 |

Observed default rates:

| Dataset | Default rate |
|---|---:|
| Training | 0.08073140478590708 |
| Validation | 0.08073362672621241 |
| Test | 0.08071194744943308 |

All upstream predictions and labels are aligned using `SK_ID_CURR`. This prevents predictions from one applicant from being accidentally associated with another applicant's target.

The training, validation, and test partitions remain separate. The test partition is reserved for final evaluation and must not be used to select model configurations or tune the classification threshold.

## 9.3. Out-of-fold prediction methodology

### Why OOF predictions are necessary

The Decision Agent learns from predictions made by the Profile and Transaction models. A problem would occur if the upstream models generated predictions for applicants on which they had already been trained.

Training predictions can be overly optimistic because the upstream models have already seen those applicants and their labels.

To reduce this problem, the Decision Agent uses **Out-of-Fold (OOF) predictions**.

For each training applicant, the corresponding upstream prediction must come from a model that did not use that applicant to fit its parameters.

### Shared five-fold strategy

The OOF implementation uses:

`StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`

The shared folds are stratified using both:

- `TARGET`
- Transaction-history membership

This helps preserve the target distribution and the distinction between applicants with and without transaction history across the folds.

### Profile Agent OOF predictions

For every outer fold:

1. Create a fresh Profile preprocessing pipeline.
2. Fit the preprocessing pipeline using only the outer training folds.
3. Transform the outer training data and held-out data.
4. Train a fresh Random Forest using the outer training applicants.
5. Generate default probabilities for the held-out applicants.
6. Store predictions associated with the correct `SK_ID_CURR`.

The held-out applicants are not used to fit that fold's preprocessing or Random Forest model.

### Transaction Agent OOF predictions

Transaction OOF generation is more computationally expensive because the upstream model is a GRU neural network.

For every outer fold:

1. Separate the outer training applicants from the held-out applicants.
2. Create an inner stratified 90/10 split of the outer training applicants for early stopping.
3. Train the GRU using the inner training partition and use the inner validation partition to determine the selected training duration.
4. Refit transaction preprocessing using the complete outer training partition.
5. Train a fresh GRU on the complete outer training partition using the selected number of epochs.
6. Predict probabilities for the outer held-out applicants.
7. Associate the predictions with their correct applicant IDs.

This ensures that each outer held-out applicant receives a transaction probability from a GRU that was not trained on that applicant.

### Applicants without transaction history

Not every applicant has usable credit-card history.

For these applicants, the OOF meta-data uses:

- `transaction_default_probability = NaN`
- `has_transaction_history = 0`
- `transaction_status = "no_history"`

For applicants with history:

- `has_transaction_history = 1`
- `transaction_default_probability` contains the GRU probability.

A missing history case is not the same as an unavailable or failed Transaction model. A `model_unavailable` response represents an operational problem and must not be silently interpreted as normal missing history.

### Validation and test predictions

The validation and test meta-datasets use predictions from the existing final upstream models:

- The final Profile Random Forest and fitted preprocessor.
- The final Transaction GRU and its fitted preprocessing artifacts.

Their outputs are aligned with the validation and test applicant IDs.

The meta-model does not use upstream predicted classes or upstream classification thresholds as features. It uses the probability values and the transaction-history indicator.

## 9.4. OOF integrity and leakage checks

The OOF pipeline creates an integrity report to record the provenance of the data and model predictions.

The report includes SHA-256 hashes and fingerprints associated with:

- The original applicant dataset.
- The processed monthly transaction dataset.
- Profile split IDs.
- Transaction split IDs.
- Profile model configuration.
- Profile preprocessing summary and fitted preprocessor.
- Profile Random Forest model.
- Transaction preprocessing configuration.
- Transaction robust scaler.
- Transaction GRU model.
- Generated splits, upstream predictions, and meta-datasets.

Recorded fingerprints:

| Integrity component | SHA-256 fingerprint |
|---|---|
| Split | `f7358bbccf97142dcb29465fcf85f855562e2ccf0547d78db1bcfb6bec66d83d` |
| Profile OOF | `dd82d54216a6da391fcf885df95f8afb4a3620e635fcec35a941941df64277a9` |
| Transaction OOF | `76dd3ac92ecd25d30c4df3d1e0bfe1b686768d4122cdef04866f69c893b9947b` |
| Final upstream models | `ba366c74d63cf6a1e97f7c3b49f83f089336b42d729d6be21d4eb6fabc6f5337` |
| Meta-datasets | `2b4327a08987dff5c4b13aa5b32b66f57148f654866987e6e6165d40a001e305` |

The generated integrity report recorded:

`leakage_checks_passed: true`

The checks and fingerprints provide reproducibility and help detect changes to source data, split assignments, upstream model artifacts, and generated meta-data.

The OOF datasets were generated and saved. They must not be regenerated unnecessarily: doing so would repeat expensive upstream training and could produce different predictions if source data, configurations, or random states change.

## 9.5. Logistic Regression model and configuration selection

The meta-model uses exactly three features, in this canonical order:

1. `profile_default_probability`
2. `transaction_default_probability`
3. `has_transaction_history`

The model learns how to combine the upstream probabilities rather than simply averaging them.

### Configurations compared

A total of 18 configurations were compared.

The experiment varied:

| Parameter | Values |
|---|---|
| Missing-value imputation | `constant_zero`, `train_mean`, `train_median` |
| Logistic Regression regularization parameter `C` | `0.01`, `0.1`, `1` |
| Class weight | `None`, `balanced` |

This gives:

3 imputation strategies × 3 regularization values × 2 class-weight choices = 18 configurations.

The selected configuration was:

| Parameter | Selected value |
|---|---|
| Imputation | `constant_zero` |
| `C` | `0.1` |
| `class_weight` | `None` |

The selected model is a scikit-learn Logistic Regression pipeline.

Preprocessing and model fitting are learned from training data rather than from the validation or test partitions.

For applicants without transaction history, the transaction probability is missing in the raw meta-data. The selected constant-zero imputation strategy handles that missing value, while `has_transaction_history` separately tells the model that no transaction history was available.

This distinction is important: an imputed zero is a model input representation, not evidence that the applicant has zero default risk.

## 9.6. Threshold selection

The Logistic Regression pipeline produces a probability. A classification threshold is then used to convert that probability into a predicted class.

The threshold was selected using the validation partition only.

The selection objective was to maximize the F1-score for class 1. Ties were resolved using:

1. Higher precision.
2. Then the higher threshold.

The selected threshold was:

`0.12614040083091066`

This threshold was then used for the final test evaluation. It was not tuned on the test partition.

The selected threshold is a classification threshold, not a business approval threshold. A predicted class of 1 indicates a prediction of `TARGET = 1`; it does not automatically mean that a loan must be rejected.

## 9.7. Validation and test results

### Validation results

| Metric | Result |
|---|---:|
| PR-AUC | 0.226457477548343 |
| ROC-AUC | 0.7419866199706752 |
| Brier score | 0.06883837810934204 |
| F1-score | 0.3002953 |
| Precision | 0.2287683 |
| Recall | 0.4368958 |

Validation confusion matrix:

```text
[[36918, 5485],
 [ 2097, 1627]]
```

### Final test results

| Metric | Result |
|---|---:|
| PR-AUC | 0.22515114052780544 |
| ROC-AUC | 0.7419546445820783 |
| Brier score | 0.06888363209547989 |
| Accuracy | 0.8367116873 |
| Precision | 0.22386545 |
| Recall | 0.41471931 |
| Specificity | 0.87376191 |
| F1-score | 0.29077213 |

Test confusion matrix:

```text
[[37051, 5353],
 [ 2179, 1544]]
```

Rows represent actual classes and columns represent predicted classes.

### Comparison with the Profile-only baseline

| Metric | Profile-only baseline | Decision Agent |
|---|---:|---:|
| Validation PR-AUC | 0.219488 | 0.226457 |
| Test PR-AUC | 0.218900 | 0.225151 |
| Test ROC-AUC | 0.735179 | 0.741955 |
| Test F1-score | 0.284622 | 0.290772 |

The Logistic Regression meta-model improved the measured PR-AUC, ROC-AUC, Brier score, recall, and F1-score compared with the Profile-only baseline. Precision remained approximately similar.

### Comparison with simple averaging

Two simple averaging baselines were also evaluated.

| Baseline | Test PR-AUC | Test ROC-AUC | Recall | F1 |
|---|---:|---:|---:|---:|
| `simple_average_available` | 0.146392 | 0.658372 | 0.690572 | 0.209041 |
| `simple_average_fill0` | 0.143356 | 0.650964 | 0.690572 | 0.208965 |

These results show that the learned Logistic Regression combination performed better than the tested simple averaging approaches.

### Evaluation limitations

The upstream model and hyperparameter selection process used validation data. Consequently, the validation predictions used by the meta-model are not completely independent of all upstream model-selection decisions.

The test partition remained untouched for the final evaluation of the Decision Agent. The reported test metrics are therefore the main final evaluation results.

The metrics describe model performance on this dataset and split. They do not establish that the system is ready to make real lending decisions without a separate business policy, appropriate validation, and operational safeguards.

## 9.8. Decision Agent source files

All implementation source code is located in:

`agents/decision_agent/`

The following files form the Decision Agent implementation.

### `agents/decision_agent/__init__.py`

Package initialization file.

It exposes the package's public interface and supports importing the Decision Agent components from the package.

### `agents/decision_agent/agent.py`

Main high-level inference interface.

Contains the `DecisionAgent` implementation.

Responsibilities include:

- Loading and initializing the Decision Agent.
- Resolving the artifact paths used by the agent.
- Loading configuration and the selected threshold.
- Validating applicant input.
- Handling applicants with and without transaction history.
- Performing single-applicant or batch inference through the agent interface.
- Preserving applicant order in batch results.
- Returning structured prediction results.
- Handling missing or unavailable model artifacts according to the configured behavior.

The agent uses the lower-level model implementation in `model.py` and the configuration/path utilities in `config.py`.

### `agents/decision_agent/config.py`

Central configuration and artifact-path management.

Responsibilities include:

- Defining the canonical meta-feature order.
- Defining the target and excluded columns.
- Defining default configuration values.
- Defining the Decision Agent artifact filenames.
- Resolving the model artifact directory.
- Loading JSON configuration and evaluation information.
- Retrieving the selected classification threshold.

Artifact resolution supports:

- An explicitly supplied project root.
- The environment variable `DECISION_AGENT_PROJECT_ROOT`.
- The repository's default artifact location.

The environment-variable approach allows the Decision Agent to use artifacts stored outside the source-code repository, including the Google Drive project directory.

### `agents/decision_agent/model.py`

Lower-level scikit-learn model wrapper.

Contains the `DecisionLogisticModel` implementation.

Responsibilities include:

- Loading the saved Logistic Regression pipeline from its joblib artifact.
- Managing lazy model loading.
- Checking model availability.
- Validating input dimensions.
- Enforcing the canonical three-feature input order.
- Generating probabilities.
- Applying a validated classification threshold when predictions are converted into classes.

The model wrapper is used by `agent.py`, which provides the higher-level applicant-oriented interface.

### `agents/decision_agent/oof_pipeline.py`

OOF generation, meta-data preparation, and integrity-related pipeline implementation.

This file contains the code supporting the generation and preparation of upstream predictions for the Decision Agent.

Its responsibilities include the shared fold strategy, fold-specific upstream prediction workflow, alignment of predictions with applicant IDs, creation of meta-data, and integrity-related checks and reporting.

The pipeline is separate from normal applicant inference: it is used to construct the training data for the Logistic Regression meta-model.

### `agents/decision_agent/preprocessing.py`

Decision Agent input preprocessing.

Contains the preprocessing and input-preparation utilities used to prepare the three meta-features for the Logistic Regression pipeline.

Its role is to keep the input representation consistent with the representation used during model training.

It must not be confused with the upstream Profile or Transaction preprocessing pipelines. Those agents have their own fitted preprocessing artifacts.

### `agents/decision_agent/README.md`

Agent-specific documentation.

Describes the Decision Agent's responsibility, implementation, model configuration, artifacts, and usage.

The root `HANDOFF.md` provides the larger project history and architecture, while this README focuses on the individual agent.

### `agents/decision_agent/notebooks/05_logistic_regression.ipynb`

Main development and training notebook.

The original notebook contained 39 cells. Eighteen additional cells were added, bringing it to 57 cells.

The notebook documents and executes the Decision Agent training workflow, including:

- OOF prediction preparation.
- Meta-dataset construction.
- Data alignment and integrity checks.
- Logistic Regression configuration experiments.
- Model selection.
- Validation-based threshold selection.
- Validation and test evaluation.
- Comparison with baseline approaches.
- Artifact saving and verification.

The original notebook cells and their saved outputs were preserved. The notebook should not have its saved outputs cleared simply to satisfy a test that expects every code cell to be unexecuted.

### `agents/decision_agent/tests/__init__.py`

Test package initialization file.

### `agents/decision_agent/tests/test_decision_agent_inference.py`

Inference tests.

Covers the Decision Agent's input validation, prediction behavior, batch handling, no-history behavior, and error-handling cases.

### `agents/decision_agent/tests/test_decision_artifact_paths.py`

Artifact-path tests.

Covers artifact-directory resolution, including explicit project-root configuration and environment-variable-based configuration.

### `agents/decision_agent/tests/test_lr_and_fingerprints.py`

Model and integrity-related tests.

Covers Logistic Regression and associated data/fingerprint behavior.

### `agents/decision_agent/tests/test_oof_pipeline.py`

OOF pipeline tests.

Covers the OOF pipeline behavior and related data-preparation and integrity requirements.

## 9.9. Saved model artifacts and storage

The trained Decision Agent artifacts were saved to Google Drive:

`/content/drive/MyDrive/credit_risk_project/models/decision_agent/`

The saved files are:

| Artifact | Purpose |
|---|---|
| `decision_agent_pipeline.joblib` | Fitted scikit-learn preprocessing and Logistic Regression pipeline |
| `decision_agent_config.json` | Model configuration and selected settings |
| `decision_preprocessing_summary.json` | Preprocessing information |
| `decision_validation_metrics.json` | Validation evaluation results |
| `decision_test_metrics.json` | Final test evaluation results |
| `decision_model_selection_results.json` | Results of the model configuration experiments |
| `decision_split_summary.json` | Split information and summary |
| `decision_evaluation_report.json` | Detailed evaluation report |
| `decision_validation_threshold_curve.csv` | Validation threshold evaluation curve |
| `decision_agent_manifest.json` | Artifact manifest and associated metadata |

The OOF datasets and integrity report were also generated during the notebook workflow. Their exact filenames and locations should be read from the notebook and Drive output rather than inferred from the final model-artifact filenames.

**Source code versus trained artifacts:**

- The Python implementation, tests, README, and notebook belong to the Git repository.
- The trained pipeline and associated model artifacts were saved to Google Drive.
- The availability of a source-code commit does not by itself guarantee that the trained model binaries are present in a new local clone.
- A developer setting up the agent must ensure that the required model artifacts are available at the configured artifact location.

## 9.10. Inference API and expected behavior

The public high-level interface is `DecisionAgent` in:

`agents/decision_agent/agent.py`

The agent supports batch prediction through `predict_batch()`.

A basic local inference example is:

```python
from agents.decision_agent.agent import DecisionAgent

agent = DecisionAgent()

results = agent.predict_batch([
    {
        "profile_default_probability": 0.20,
        "transaction_default_probability": 0.15,
        "has_transaction_history": True
    },
    {
        "profile_default_probability": 0.30,
        "transaction_default_probability": None,
        "has_transaction_history": False
    }
])

for result in results:
    print(result)
```

The example illustrates the input format for an applicant with transaction history and another applicant without transaction history. The probabilities are illustrative test inputs, not actual applicant assessments.

### Canonical feature order

The lower-level model expects exactly three features in this order:

1. `profile_default_probability`
2. `transaction_default_probability`
3. `has_transaction_history`

Incorrect dimensions or an unexpected feature order are rejected rather than silently interpreted as a different model input.

### Input validation

The implementation validates probabilities as finite numerical values between 0 and 1.

For an applicant with transaction history:

- The transaction probability must be a valid probability.
- Missing or invalid transaction probabilities are rejected.

For an applicant without transaction history:

- The transaction probability may be `None` or a genuine numerical `NaN`.
- Arbitrary strings such as `"nan"` are not accepted as numerical missing values.
- Infinite values are rejected.

The history indicator accepts boolean values and integer values `0` or `1`. Other integer values are invalid.

### Model loading

The saved model pipeline is loaded lazily.

This means that constructing the agent does not necessarily load the joblib pipeline immediately. The pipeline is loaded when the model is first needed for prediction.

The implementation supports artifact-path resolution using:

- An explicit project root.
- `DECISION_AGENT_PROJECT_ROOT`.
- The repository default.

The constructor also supports an explicit model directory and configurable behavior when model artifacts are missing.

When configured to raise on missing artifacts, the missing-model error is propagated. When configured with `raise_on_missing_model=False`, the agent can return a structured `model_unavailable` result instead.

### Batch prediction

The batch inference implementation preserves input order.

It handles invalid applicants without losing the valid results from other applicants in the same batch. An entirely invalid batch is also handled without the previous empty-batch crash.

The classification threshold is checked to ensure it is finite and between 0 and 1.

### Output structure

A successful prediction uses the following result fields:

```python
{
    "agent": "decision_agent",
    "status": "predicted",
    "applicant_id": None,
    "default_probability": ...,
    "threshold": ...,
    "predicted_class": ...,
    "risk_label": ...,
    "has_transaction_history": ...,
    "metadata": {
        "profile_default_probability": ...,
        "transaction_default_probability": ...,
        "model_available_locally": True
    }
}
```

The actual result contains the applicant ID when one is supplied.

The `metadata` field retains relevant input and model-availability information.

`predicted_class = 1` means the model predicts the class associated with recorded payment difficulties. It does not mean that the application has automatically been rejected.

### Recorded real-model smoke test

The saved pipeline was tested locally using the real `DecisionAgent` implementation.

The verification showed:

- Model artifacts were available locally.
- The threshold loaded as `0.12614040083091066`.
- The model was initially unloaded.
- The model loaded successfully when prediction was requested.
- Batch inference worked for both a synthetic applicant with transaction history and one without history.

Recorded synthetic example probabilities:

| Example | Transaction history | Default probability | Predicted class |
|---|---|---:|---:|
| Applicant 1 | Yes | 0.19979435771728618 | 1 |
| Applicant 2 | No | 0.7574981939787288 | 1 |

These are software smoke-test examples only. They are not evidence of the creditworthiness of real individuals.

## 9.11. Testing and verification status

**Historical note:** The counts below record an earlier standalone Decision Agent test run. The notebook-state test was subsequently aligned with the preserved executed notebook; use the integrated QA summary in Section 13 for the final platform verification record.

The Decision Agent has dedicated tests for inference, artifact paths, Logistic Regression and fingerprints, and OOF behavior.

Recorded test results:

| Test group | Result |
|---|---|
| Dedicated inference tests | 48 passed |
| Artifact-path tests | 7 passed |
| Full Decision Agent test directory | 95 passed, 1 failed |

The one remaining failure is:

`test_notebook_imports_ast_unexecuted_and_single_pass_hashing`

This test expects all notebook code cells to have no saved execution outputs. The Logistic Regression notebook was intentionally executed in Colab and contains saved outputs from the completed training and evaluation workflow.

The failure is related to the notebook execution-state expectation, not a demonstrated failure of the Logistic Regression inference implementation.

The notebook outputs must not be cleared simply to make this test pass, because those outputs are useful evidence of the executed training workflow.

A previous filtered test run excluding this notebook-state test reported:

`47 passed, 1 deselected`

The real saved model pipeline was also loaded and used successfully in the local inference smoke test described above.

## 9.12. Git contribution and implementation history

The Decision Agent implementation was committed separately from the Profile Agent work.

Commit information:

```text
Commit: a0a784b
Author: siahmohamedamine222-bit <siahmohamedamine222@gmail.com>
Message: feat(decision-agent): implement logistic regression agent
```

Branch:

`feature/decision-agent`

The commit contains 13 files under `agents/decision_agent/`:

- The agent implementation.
- Configuration and artifact-path handling.
- Model wrapper.
- OOF pipeline.
- Preprocessing.
- Agent README.
- Logistic Regression notebook.
- Inference tests.
- Artifact-path tests.
- Logistic Regression and fingerprint tests.
- OOF pipeline tests.

The branch was successfully pushed to:

`origin/feature/decision-agent`

The commit author identity is Mohamed Amine's Git name and email. The push itself was performed using the existing authenticated GitHub account on the development computer.

This historical feature branch was subsequently integrated into the project mainline. The current repository/PR status is summarized in Section 20.

## 9.13. Integration status (historical section update)

At the time the Decision Agent was first documented, the Application Agent, Coordinator, business policy, and end-to-end integration were still listed as future work. That roadmap is now historical and has been superseded: those components were subsequently implemented and integrated. See Sections 10, 14, and 19 for their current implementation and verification status.

The Decision Agent remains a predictive meta-model, not the business-policy engine. Its probability and predicted class are consumed by the deterministic Coordinator/BusinessPolicy layer; the optional LLM can explain the result but cannot alter it.


# 10. Application Agent, Coordinator, Business Policy, and LLM Architecture

This section supersedes the earlier planning-only description. The implementation is deterministic Python orchestration; LangGraph was evaluated and not adopted for the current educational demo.

## 10.1. Application Agent

Location: `agents/application_agent/`

The Application Agent is an intake and validation component, not a predictive model. It validates the submitted application payload, reports missing or invalid fields, prepares the structured profile input expected by the Profile Agent, and handles the transaction-history input passed into the workflow. Its implementation and tests are in `agent.py` and `tests/`.

It does not train a model, calculate a credit-risk probability, or replace the Profile Agent's fitted preprocessing pipeline.

## 10.2. Coordinator and deterministic policy

Location: `agents/coordinator/`

`Coordinator.evaluate()` orchestrates a fixed sequence:

1. Validate and prepare the application through the Application Agent.
2. Obtain the Profile Agent's Random Forest result.
3. Route available monthly history to the Transaction Agent; preserve the explicit `no_history` state when history is absent.
4. Pass the required upstream probabilities and history indicator to the Decision Agent when its input contract can be satisfied.
5. Apply the separate `BusinessPolicy` to the model result and operational state.
6. Request an optional explanation from `ExplanationService`.

The Coordinator distinguishes invalid input, missing history, unavailable models, and degraded execution. It does not fabricate missing probabilities. Degraded cases can be routed to `manual_review` with warnings. The policy is an educational demonstration policy, not a validated real-world lending policy.

## 10.3. LLM explanation layer

Shared implementation:

- `src/common/explanation.py`
- `src/common/ollama.py`
- `src/common/llm_base.py`
- `docs/llm_architecture.md`
- `docs/ollama_setup.md`

The LLM is strictly an explanation component. It receives a frozen snapshot of already-computed outputs and is not permitted to calculate or alter probabilities, thresholds, predicted classes, or the deterministic policy recommendation. The explanation contract validates the response and preserves the policy recommendation. If the provider is not configured, times out, returns an HTTP error, or produces malformed output, the service falls back to a deterministic grounded explanation.

The Ollama adapter uses the shared provider contract and configuration variables including `LLM_PROVIDER`, `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, and `OLLAMA_TIMEOUT_SECONDS`. Tests mock provider HTTP behavior. The configured live LLM path was not verified end-to-end; the local runtime used for the recorded integration checks had the provider unconfigured. Inspect `.env.example` carefully before copying it: its example `LLM_PROVIDER=ollama` value selects Ollama and should only be used when Ollama is actually configured.

## 10.4. Architecture boundaries

- Application Agent: validation and intake preparation.
- Profile Agent: applicant-level Random Forest probability.
- Transaction Agent: monthly-history GRU probability or explicit `no_history`.
- Decision Agent: Logistic Regression meta-model probability and class.
- Coordinator / BusinessPolicy: deterministic workflow and educational action recommendation.
- LLM: optional explanation only.
- FastAPI: application interface, diagnostics, catalog, and evaluation endpoints.
- React frontend: user-facing workspaces; it does not invent initial prediction scores.

The model classification threshold and the educational business-policy rules are distinct. Neither should be presented as a legally or operationally validated lending rule.

---

# 11. Problems Encountered and Fixes

## 11.1. Large datasets

The original Home Credit CSV files are large.

A processed monthly Parquet dataset was created to avoid repeatedly processing the original credit-card CSV.

## 11.2. Parquet reading issue

The local processed Parquet file encountered reading errors despite having the expected `PAR1` header/footer markers.

Backup files were created:

```text
credit_card_monthly_rebuilt.parquet
credit_card_monthly_corrupted_backup.parquet
```

A Windows replacement attempt also failed because the destination file already existed. The original backup was preserved.

A Parquet file must be validated by actually reading it and checking its schema and row count.

## 11.3. Python and scikit-learn installation

The original local environment used Python 3.14.6.

Installing scikit-learn initially attempted a source build.

A separate Python 3.13 environment was created:

`.venv313`

Python 3.13.12 was used for local tests, with scikit-learn 1.6.1.

## 11.4. TensorFlow

TensorFlow was initially missing locally.

TensorFlow 2.21.0 was subsequently installed and verified locally and in Colab.

## 11.5. Colab network failures

Colab experienced DNS/network errors when connected through a phone hotspot.

The same workflow worked over home Wi-Fi.

## 11.6. Transaction training-loop problems

The earlier Transaction notebook training section contained issues, including alternating zero-loss epochs and a typo involving:

```python
istory = transaction_model.fit
```

Corrected training cells were added while preserving the original notebook cells.

## 11.7. Notebook relocation

Notebooks were reorganized into their corresponding agent folders.

The Transaction notebook was moved to:

`agents/transaction_agent/notebooks/03_rnn_transactions.ipynb`

The Profile notebook was placed at:

`agents/profile_agent/notebooks/04_random_forest_profile.ipynb`

The Decision Agent notebook is implemented at `agents/decision_agent/notebooks/05_logistic_regression.ipynb`; its training outputs are intentionally preserved.

## 11.8. Git synchronization

A push was initially rejected because the remote branch contained changes not present locally.

The remote changes were fetched and integrated rather than overwriting remote history.

---

# 12. Git History and Current Development State

Earlier agent-development commits included:

| Commit | Description |
|---|---|
| `861c189` | Transaction Agent implementation work |
| `cdeedad` | Project reorganization |
| `d59297e` | Reorganization and synchronization work |
| `d430fee` | Transaction Agent refactoring and removal of legacy LLM dependency |
| `ae33ebb` | Profile Agent implementation |
| `a0a784b` | Decision Agent implementation contribution |

The later integrated-platform commits and their merge into private GitHub `main` are recorded in Sections 19–20. The current mainline includes PR #3 with merge commit `fb8ae3f`; `dc39872` is the final platform implementation commit immediately below that merge commit.

Git commit authorship and the account that pushes a commit are separate concepts. Preserve verified contributor attribution when creating future commits.

Check the current repository state before further work:

```powershell
git status
git branch --show-current
git log --oneline --decorate -10
```

# 13. Testing and Quality Assurance Status

The integrated platform has recorded automated and browser QA. These results are historical verification records from the final integration pass; rerun the commands in the current environment before relying on them after future code changes.

## 13.1. Recorded backend and Python tests

- Backend/API and platform test run: **196 passed**.
- The recorded run included one Starlette/httpx deprecation warning; it was not a test failure.
- Earlier dedicated agent test results remain documented in Sections 6–9.

## 13.2. Recorded frontend checks

- Frontend unit/component tests: **39 passed across 9 test files**.
- TypeScript check: clean.
- Production frontend build: successful (2,612 modules reported by the build).

## 13.3. Recorded browser verification

The six frontend workspaces loaded during the final browser QA pass. The final recorded browser console error list and failed-request list were both empty. True mobile-device emulation was not performed.

## 13.4. Security and API QA

The final remediation reviewed 16 API routes. The implementation includes public/read-only and throttled route distinctions, operator-only diagnostics, redaction of public diagnostics, generic error handling, assistant-explanation redaction, and an in-process rate limiter. The operator control uses a shared bearer token. These are application-layer safeguards, not a substitute for a production identity provider, TLS termination, or edge security controls.

Known limitations include process-local rate limits, a shared operator token, and no authenticated edge/TLS boundary in the current local-demo setup. See `QA_REMEDIATION_REPORT.md` and `DEPLOYMENT_READINESS_REPORT.md` for the recorded details.

## 13.5. Frozen-model verification rule

The platform integration did not retrain the Transaction, Profile, or Decision models, change their thresholds, regenerate their artifacts, or execute their training notebooks. Future QA should continue to use inference and contract tests unless model changes are explicitly authorized.

---

# 14. Current Project Status (28 November 2026)

| Component | Current status | Notes |
|---|---|---|
| Home Credit data preparation | Completed for the recorded experiments | Large raw/processed datasets are local/Drive resources and are not guaranteed in a fresh clone |
| Transaction Agent — GRU | Implemented, trained, evaluated, and integrated | Frozen model and threshold; inference supports explicit `no_history` |
| Profile Agent — Random Forest | Implemented, trained, evaluated, and integrated | Frozen model and threshold; fitted preprocessing is reused at inference |
| Decision Agent — Logistic Regression | Implemented, trained, evaluated, and integrated | Frozen meta-model and threshold; uses upstream probabilities and history indicator |
| Application Agent | Implemented and tested | Intake validation and feature preparation; no predictive model |
| Coordinator | Implemented and tested | Deterministic Python orchestration; LangGraph not used |
| Educational business policy | Implemented | Separate from model classification; not validated for real lending |
| LLM explanation layer | Implemented with fallback and mocked-provider tests | Optional; live configured provider path not verified in final QA |
| FastAPI backend | Implemented and tested | Includes evaluation, scenarios/catalog, metrics, diagnostics, and security controls |
| React frontend | Implemented and tested | Six workspaces; builds successfully |
| Local end-to-end workflow | Smoke-tested | Real-model smoke examples recorded in Section 19; artifacts/data must be available locally |
| GitHub integration | Merged into private `main` | PR #3; merge commit `fb8ae3f` |
| Public frontend preview | Available on Cloudflare Pages | Static frontend only; backend is not hosted there |
| Public backend / full deployment | Not completed | Optional; deployment was intentionally paused |
| Production readiness | Not ready | Security, hosting, dependency pinning, artifact provisioning, and operational gates remain |

## 14.1. What is complete

The educational multi-agent application has all five workflow components (four agents plus Coordinator), a deterministic educational policy, an optional explanation adapter, a FastAPI backend, and a connected six-workspace frontend. Automated QA and local real-model smoke checks were recorded. The platform commits are merged into the private GitHub `main` branch.

## 14.2. What is not complete

The backend is not publicly hosted. The Cloudflare Pages URL serves the static frontend only. The configured live LLM provider path has not been verified. The project has not passed production deployment gates and must not be described as a production lending system.

---

# 15. Remaining Work and Optional Next Steps

Core implementation is complete for the educational demo. Remaining work is primarily documentation, reproducibility, and optional deployment—not implementation of missing agents.

## 15.1. Immediate repository housekeeping

- After reviewing the pre-submission cleanup, commit all approved cleanup changes together, including the deleted placeholders, code/configuration cleanup, updated documentation, and new `docs/repository_cleanup.md` and `documentation/technical_encyclopedia/` deliverables. Do not describe this as documentation-only because it also includes file deletions and configuration changes.

## 15.2. Optional local verification

When continuing development, verify that the required local data and model artifacts are present, then run backend tests, frontend tests, TypeScript checks, and a production build. Do not execute training notebooks or regenerate model artifacts for routine platform QA.

## 15.3. Optional LLM verification

If a live natural-language explanation is desired, configure a local Ollama model explicitly and test the provider path. The system must retain deterministic fallback behavior and must never let the LLM change a prediction or policy outcome.

## 15.4. Optional deployment work

Full hosting is not required by the coursework and was intentionally paused. If revisited, first address the deployment gates in `DEPLOYMENT_READINESS_REPORT.md`: pin dependencies, provision model/data artifacts securely, verify readiness with the diagnostics refresh, configure exact API routing and CORS, add TLS and an authenticated edge boundary, replace process-local rate limiting with shared edge controls, and explicitly configure the LLM provider. Do not make the GitHub repository public just to enable GitHub Pages.

## 15.5. Academic delivery

- Prepare the final project report and demonstration around the implemented educational workflow.
- Explain the difference between model probabilities/classes and the separate educational policy recommendation.
- State the evaluation limitations and that the system is not a validated real lending decision system.

---

# 16. Important Development Rules

1. Preserve the existing Transaction and Profile notebooks.
2. Never use applicant IDs as predictive features.
3. Never include `TARGET` in input features.
4. Fit preprocessing on training data only.
5. Never allow the same applicant to appear in different splits.
6. Align all predictions by `SK_ID_CURR`.
7. Use continuous probabilities rather than upstream predicted classes.
8. Do not interpret `no_history` as zero risk.
9. Do not interpret `model_unavailable` as normal missing history.
10. Never use test data for threshold selection or model tuning.
11. Keep LLM explanations separate from predictive inference.
12. Preserve correct Git authorship.
13. Preserve the model artifacts and configurations needed for inference.
14. Prefer small, verifiable implementation steps.
15. Keep the LLM explanation-only: it cannot change model outputs or policy recommendations.
16. Treat the business policy as an educational demonstration, not a validated lending policy.
17. Do not describe the Cloudflare Pages frontend as a fully hosted application; the backend remains local.
18. Build from source; do not restore stale build archives such as `frontend.zip`.

---

# 17. Important File Locations

## Data

```text
data/raw/application_train.csv
data/raw/credit_card_balance.csv
data/raw/installments_payments.csv
data/raw/HomeCredit_columns_description.csv
data/processed/credit_card_monthly.parquet
```

## Notebooks

```text
notebooks/02_data_cleaning.ipynb

agents/transaction_agent/notebooks/03_rnn_transactions.ipynb

agents/profile_agent/notebooks/04_random_forest_profile.ipynb

agents/decision_agent/notebooks/05_logistic_regression.ipynb
```

## Transaction Agent

```text
agents/transaction_agent/agent.py
agents/transaction_agent/config.py
agents/transaction_agent/model.py
agents/transaction_agent/preprocessing.py
agents/transaction_agent/tests/
```

## Profile Agent

```text
agents/profile_agent/agent.py
agents/profile_agent/config.py
agents/profile_agent/model.py
agents/profile_agent/preprocessing.py
agents/profile_agent/tests/
```

## Decision Agent

```text
agents/decision_agent/README.md
agents/decision_agent/notebooks/05_logistic_regression.ipynb
```

## Model artifacts

```text
models/transaction_agent/
models/profile_agent/
models/decision_agent/
```

## Shared infrastructure and platform

```text
backend/app.py
backend/config.py
backend/security.py
backend/diagnostics.py
backend/catalog.py
src/common/explanation.py
src/common/ollama.py
src/common/llm_base.py
frontend/src/pages/
docs/architecture.md
docs/api.md
docs/business_policy.md
docs/ollama_setup.md
QA_REMEDIATION_REPORT.md
DEPLOYMENT_READINESS_REPORT.md
```

---

# 18. Final Summary of Predictive-Agent Work

The original agent-by-agent work established three separately trained predictive components. Their detailed methodology, data splits, metrics, thresholds, artifacts, and inference contracts are preserved in Sections 6–9.

- **Transaction Agent — GRU:** analyzes chronological monthly credit-card behavior and explicitly distinguishes `no_history` from model failure.
- **Profile Agent — Random Forest:** analyzes application-level features using a fitted preprocessing pipeline and a validation-selected threshold.
- **Decision Agent — Logistic Regression:** combines Profile and Transaction probabilities with a transaction-history indicator, using OOF predictions for meta-training.

These predictive components are now integrated through the Application Agent and deterministic Coordinator. The platform and its deployment status are documented in Sections 19–20. All three predictive models, their saved artifacts, and their selected thresholds are frozen for this integration milestone.

---

# 19. Final Platform Integration and Verification (28 November 2026)

## 19.1. Integrated implementation milestones

| Commit | Milestone | Main contents |
|---|---|---|
| `f3e0d34` | Deterministic orchestration and intake | Application Agent, Coordinator, deterministic educational policy, tests |
| `ea7e8b3` | Backend and explanation provider | FastAPI backend, schemas, demo/scenario support, Ollama adapter, API tests |
| `c6c42f6` | Connected frontend | React + TypeScript application and assessment workspace |
| `41e34cf` | Documentation and test alignment | Integrated documentation and notebook-source test alignment |
| `a7a1663` | Scientific workspace integration | Platform workspace refinements |
| `7e4f40e` | Workspace refinement | Scientific instrument workspace refinements |
| `5b7569c` | Integration and QA remediation | Integration fixes and QA remediation |
| `dc39872` | API hardening and Pages preview configuration | API security hardening and GitHub Pages workflow configuration |

The commits above are included in GitHub PR #3. GitHub created merge commit `fb8ae3f` on `main`.

The integration work did not retrain models, change model thresholds, regenerate saved predictive artifacts, or execute the model-training notebooks.

## 19.2. Application and orchestration flow

The backend creates the Coordinator lazily so importing the API does not eagerly load TensorFlow. The deterministic workflow validates intake, invokes the Profile and Transaction agents, handles explicit no-history/degraded states, invokes the Decision Agent when its contract can be satisfied, applies the separate educational BusinessPolicy, and optionally generates an explanation.

No probability is fabricated when an upstream model is unavailable. Operationally degraded cases carry warnings and can be routed to manual review. `no_history` is a normal data-availability state and is not equivalent to zero risk or model failure.

## 19.3. FastAPI backend

The backend lives in `backend/`. It provides health/configuration and metrics information, scenario/catalog discovery, scenario evaluation, generic assessment evaluation, and diagnostics. API schemas and validation prevent `TARGET` from being accepted as an applicant prediction input. Public-facing diagnostics and assistant/explanation outputs are redacted according to the application security layer.

The API uses normalized error responses. Security remediation reviewed 16 routes and introduced route access distinctions, throttling, operator-only diagnostics, redaction, generic error handling, and an in-process rate limiter. The operator path uses a shared bearer token. These controls are suitable as application-level protections for an educational local demo, not a complete production security perimeter.

## 19.4. Frontend workspaces

The frontend is in `frontend/` and uses React 19, TypeScript, Vite, Tailwind CSS 4, Recharts, Framer Motion, and Lucide icons. Its six main workspaces are:

1. **Assess** — applicant assessment and connected evaluation workflow.
2. **Assistant** — explanation/assistant interface with output redaction and explanation-contract handling.
3. **Discover** — guided discovery of the platform and its capabilities.
4. **Explore** — exploration of model and project information.
5. **Experiment** — scientific/experimental workspace and model-related exploration.
6. **System** — system status, diagnostics, and technical information.

The frontend obtains application data from the API rather than inventing initial prediction scores. It does not submit `TARGET` as an inference feature.

## 19.5. Explanation isolation and Ollama

`src/common/ollama.py` implements the provider adapter using the shared LLM contract. `src/common/explanation.py` constructs a frozen context from outputs already computed by the agents and deterministic policy, validates the response, and preserves the recommendation. On provider-not-configured, timeout, HTTP error, or malformed response, the service uses a deterministic fallback explanation.

The live configured LLM path was not exercised in the final recorded QA pass; provider HTTP behavior was tested with mocks. The LLM remains optional and cannot change probabilities, thresholds, predicted classes, or business-policy outputs.

## 19.6. Recorded real-model smoke checks and frozen metrics

- Applicant `100007` (no transaction history): recorded evaluation completed; Profile status `predicted`; Transaction status `no_history`; Decision probability `0.09316932160358764`; Decision threshold `0.12614040083091066`; educational recommendation `approve`; explanation status `not_configured`.
- Applicant `100021` (with transaction history): recorded full agent-chain smoke check completed with a GRU prediction using monthly records.
- Preserved thresholds: Transaction `0.6220235228538513`; Profile `0.1229657772056629`; Decision `0.12614040083091066`.
- Recorded test PR-AUC / ROC-AUC: Transaction `0.17675551772117615` / `0.6619261503219604`; Profile `0.2189003699336755` / `0.7351785732790984`; Decision `0.22515114052780544` / `0.7419546445820783`.

These are historical smoke-test and evaluation records. The educational recommendation is not a validated real-world credit decision.

## 19.7. QA results

The final recorded QA report states:

- Backend/Python tests: **196 passed**, with one Starlette/httpx deprecation warning.
- Frontend tests: **39 passed across 9 files**.
- TypeScript check: clean.
- Production frontend build: successful (2,612 modules reported).
- Browser verification: six workspaces loaded; final console errors and failed requests were both empty.

The recorded browser check did not include true mobile-device emulation. The live Ollama provider path was not verified. See `QA_REMEDIATION_REPORT.md` and `DEPLOYMENT_READINESS_REPORT.md` for scope and limitations.

## 19.8. Documentation and test alignment

The Decision Agent notebook retains its executed cells and saved outputs. The notebook-source test was adjusted to check the intended source/import/hash properties rather than requiring every code cell to be unexecuted. The notebook itself was not rewritten or cleared as part of platform integration.

Platform documentation includes `README.md`, `docs/architecture.md`, `docs/api.md`, `docs/business_policy.md`, `docs/ollama_setup.md`, `docs/demo_scenarios.md`, and `docs/orchestration_decision.md`.

## 19.9. Local run and verification

Use the Python 3.13 environment and the configured local artifact/data paths. The previously verified local backend port was 8001 (port 8000 encountered a Windows bind permission issue in that environment):

```powershell
.\.venv313\Scripts\Activate.ps1
python -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8001
```

In a second terminal, from the repository root:

```powershell
cd frontend
$env:VITE_API_BASE_URL="http://127.0.0.1:8001"
npm run dev -- --port 5173 --strictPort
```

For verification, from the repository root:

```powershell
.\.venv313\Scripts\python.exe -m pytest -q
cd frontend
npm test
npm run build
```

The backend may report models/data as unavailable if the local ignored artifacts or datasets have not been provisioned. A successful frontend build alone does not mean the backend is publicly deployed.

---

# 20. GitHub, Hosting, Deployment Readiness, and Final State (28 November 2026)

## 20.1. GitHub status

The repository remains private:

`https://github.com/selyan-redjala/projet-DM`

Platform branch `feature/platform-completion` was fast-forwarded into local `main`. GitHub then merged PR #3 from that branch. The resulting remote merge commit is:

```text
fb8ae3f Merge pull request #3 from selyan-redjala/feature/platform-completion
```

The platform implementation commit immediately below it is `dc39872` (`feat(platform): harden API and configure GitHub Pages preview`). The local `main` branch was subsequently fast-forwarded to `fb8ae3f`. The platform work is therefore on GitHub `main`; the later handoff/report documentation update is a separate local change until committed and pushed.

## 20.2. Frontend preview and backend hosting

The static frontend is available at:

`https://credit-risk-demo.pages.dev/`

It is hosted through Cloudflare Pages. Only the built static frontend is published there. The FastAPI backend, local datasets, and model artifacts are not hosted by that Cloudflare Pages project. Consequently, the public URL is a frontend preview, not a fully hosted end-to-end credit-risk application; API-backed assessment features require a reachable backend.

## 20.3. GitHub Pages attempt

The GitHub Actions workflow `.github/workflows/deploy-pages.yml` builds the frontend using the repository Pages base path and attempts to publish it through GitHub Pages. The build stage succeeded, but creation of the Pages deployment failed with HTTP 404 because Pages was not enabled/available for this private repository under the current plan/settings. This was not a frontend compilation failure. The repository was not made public to work around the limitation; Cloudflare Pages is the static preview path instead.

## 20.4. Deployment readiness

The separate `DEPLOYMENT_READINESS_REPORT.md` records that the local educational demo is ready when its ignored datasets and model artifacts are present, but an external/production deployment is not ready. Key outstanding gates include:

- Pin and verify the complete Python dependency set for the target host.
- Provision required datasets and model artifacts securely and verify actual inference readiness.
- Configure exact frontend API base URL, CORS origins, and backend routing.
- Provide TLS and an authenticated edge/security boundary.
- Replace process-local rate limiting with shared edge controls suitable for multiple workers/instances.
- Replace or strengthen the shared operator bearer-token arrangement for any public deployment.
- Explicitly configure and test the chosen LLM provider, or leave it disabled with deterministic fallback.
- Build and deploy the frontend from source and verify the complete browser-to-backend workflow.

The health endpoint is a shallow liveness check; diagnostics refresh is needed to assess model/data readiness. The recorded deployment review also notes that the backend's in-process rate limiter is not shared across multiple workers and that no production authentication/TLS boundary was configured in the local demo.

Full hosting is optional for the coursework and was intentionally paused. Do not describe the current setup as production-ready.

## 20.5. Files to keep out of Git

The stale `frontend.zip` frontend archive was removed during pre-submission cleanup and must not be recreated; source-based builds use `frontend/src/`, `package.json`, and `package-lock.json`. Raw datasets and trained model binaries remain excluded from normal Git tracking; ensure they are provisioned through the documented local/Drive workflow when running real-model inference.

`DEPLOYMENT_READINESS_REPORT.md` is useful project documentation and should be committed with the other reviewed cleanup changes. It does not imply that deployment has been completed.

## 20.6. Final project interpretation

The project is a completed educational multi-agent ML application with a local backend, a static public frontend preview, recorded integration QA, and optional explanation generation. It is not a production lending platform, and its educational approval/rejection/manual-review policy has not been validated for real credit decisions. The three predictive agents and their selected thresholds remain frozen for this delivery milestone.
