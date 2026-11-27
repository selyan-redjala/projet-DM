# Credit Risk Multi-Agent System — Complete Project Handoff

**Project title:** Octroi Décentralisé de Crédit & Analyse de Solvabilité  
**English title:** Decentralized Credit Allocation & Creditworthiness Analysis  
**Repository:** https://github.com/selyan-redjala/projet-DM  
**Last updated:** 27 November 2026  
**Project status:** Transaction Agent and Profile Agent implemented; Decision Agent not yet implemented.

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
| Coordinator | Coordinate the agents and overall workflow | Planned LangGraph integration |

The predictive agents are responsible for numerical predictions.

An optional LLM explanation layer is planned to explain the results in understandable language. It must not replace the predictive models or generate the creditworthiness score itself.

**Current implementation status:** Transaction Agent and Profile Agent are implemented. Decision Agent, Application Agent, and Coordinator are not yet complete.

---

# 2. Contributors and Responsibilities

The following attribution reflects the work completed so far.

| Contributor | Responsibilities |
|---|---|
| **Yasmine Boudjellil** | Transaction Agent: monthly transaction data preparation, RNN/GRU notebook work, sequence construction, preprocessing, model training, evaluation, saved artifacts, and Transaction Agent implementation |
| **Selyan Redjala** | Profile Agent: applicant-level data preparation, feature engineering, preprocessing pipeline, Random Forest experiments, model selection, evaluation, saved artifacts, Profile Agent implementation, documentation, and tests |
| **Third team member** | Decision Agent / Logistic Regression contribution is planned; contributor identity and implementation are not yet recorded |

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

```text
credit_risk_multi_agent/
│
├── agents/
│   ├── application_agent/
│   │
│   ├── coordinator/
│   │
│   ├── decision_agent/
│   │   ├── README.md
│   │   └── notebooks/
│   │       └── 05_logistic_regression.ipynb
│   │
│   ├── profile_agent/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   ├── config.py
│   │   ├── model.py
│   │   ├── preprocessing.py
│   │   ├── README.md
│   │   ├── notebooks/
│   │   │   └── 04_random_forest_profile.ipynb
│   │   └── tests/
│   │
│   └── transaction_agent/
│       ├── __init__.py
│       ├── agent.py
│       ├── config.py
│       ├── model.py
│       ├── preprocessing.py
│       ├── README.md
│       ├── notebooks/
│       │   └── 03_rnn_transactions.ipynb
│       ├── llm/
│       ├── prompts/
│       └── tests/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── models/
│   ├── profile_agent/
│   └── transaction_agent/
│
├── notebooks/
│   └── 02_data_cleaning.ipynb
│
├── src/
│   └── common/
│       ├── config.py
│       └── llm_base.py
│
├── docs/
│   └── llm_architecture.md
│
├── tests/
│
├── .gitignore
└── HANDOFF.md
```

This is a conceptual overview of the current organization, not a guarantee that every listed directory contains completed implementation files.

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

# 9. Decision Agent — Planned Work

**Status: Not implemented.**

Directory:

`agents/decision_agent/`

Notebook placeholder:

`agents/decision_agent/notebooks/05_logistic_regression.ipynb`

The Decision Agent will combine predictions from the Transaction Agent and Profile Agent.

Its selected algorithm is Logistic Regression.

## 9.1. Planned inputs

The planned meta-features are:

| Feature | Meaning |
|---|---|
| `profile_default_probability` | Profile Agent's estimated default probability |
| `transaction_default_probability` | Transaction Agent's estimated default probability |
| `has_transaction_history` | Whether usable transaction history exists |

The target remains:

```text
TARGET
```

The applicant ID is used for alignment and auditing, not as a Logistic Regression feature.

## 9.2. Missing transaction history

Approximately 71.74% of applicants have no eligible transaction history.

For these applicants, the Transaction Agent returns:

```text
status = "no_history"
default_probability = None
```

This must not be silently converted to zero.

One possible strategy is to impute the missing transaction probability using a statistic learned from the Decision Agent's training data and include `has_transaction_history` as a separate feature.

A `model_unavailable` response is an operational failure, not a normal no-history case.

## 9.3. What is OOF?

OOF means **Out-of-Fold predictions**.

In simple terms, we divide the training applicants into groups.

A model learns from some groups and makes predictions for the group it did not learn from.

We repeat this until every training applicant has a prediction made by a model that did not train on that applicant.

This is needed because using the final upstream model to predict its own training applicants could produce unrealistically optimistic probabilities.

The Decision Agent should learn from predictions that resemble the predictions it will receive for new applicants.

The fold count and computational strategy still need to be finalized. Three folds are the initial proposal because repeatedly training GRU models can be expensive.

## 9.4. Planned training workflow

**Training data:**

- Generate Profile OOF probabilities.
- Generate Transaction OOF probabilities for applicants with transaction history.
- Align predictions by applicant ID.
- Add the transaction-history indicator.
- Fit the Decision Agent preprocessing and Logistic Regression.

**Validation data:**

- Obtain predictions from the final upstream models.
- Construct the same meta-features.
- Evaluate Logistic Regression.
- Select its threshold using validation data only.

**Test data:**

- Obtain predictions from the final upstream models.
- Construct the same meta-features.
- Evaluate the complete Decision Agent once on the untouched test partition.

## 9.5. Planned artifacts

```text
models/decision_agent/
```

Expected artifacts:

- Trained Logistic Regression model or pipeline.
- Meta-feature preprocessing configuration.
- Imputation and scaling artifacts.
- Selected decision threshold.
- Validation metrics.
- Final test metrics.
- Training configuration.
- Metadata describing upstream model versions and split IDs.

## 9.6. Planned output

```text
agent = "decision_agent"
status = "decided"
final_default_probability = ...
decision_threshold = ...
decision = ...
used_agents = [...]
```

Possible decisions:

```text
approve
reject
manual_review
```

The actual decision policy must still be defined and justified.

---

# 10. LLM and Coordinator Architecture

The predictive models remain responsible for numerical predictions:

- Transaction Agent: GRU probability.
- Profile Agent: Random Forest probability.
- Decision Agent: Logistic Regression probability.

The LLM is intended to explain the result, not replace the predictive models.

Shared documentation:

`docs/llm_architecture.md`

Shared infrastructure:

```text
src/common/config.py
src/common/llm_base.py
```

LangGraph is planned for Coordinator orchestration but has not yet been fully implemented.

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

The Decision notebook remains a placeholder.

## 11.8. Git synchronization

A push was initially rejected because the remote branch contained changes not present locally.

The remote changes were fetched and integrated rather than overwriting remote history.

---

# 12. Git History and Current Development State

Recorded important commits:

| Commit | Description |
|---|---|
| `861c189` | Transaction Agent implementation work |
| `cdeedad` | Project reorganization |
| `d59297e` | Reorganization and synchronization work |
| `d430fee` | Transaction Agent refactoring and removal of legacy LLM dependency |
| `ae33ebb` | Profile Agent implementation by Selyan |
| `10b7b6f` | Main branch state after Profile Agent integration |

The current working branch recorded during Decision Agent preparation:

```text
feature/decision-agent
```

It was created from the latest main branch.

At the time of the last recorded check:

- The branch was clean.
- No Decision Agent implementation files had been changed.
- The Decision Agent README and notebook were still placeholders.

Check the current state before continuing:

```powershell
git status
git branch
git log --oneline -10
```

## Contributor attribution

Selyan's Profile Agent contribution was committed as:

```text
ae33ebb Implement profile agent with random forest
```

Future commits should use the actual contributor's verified Git name and email.

Git commit authorship and the account that pushes the commit are separate concepts.

---

# 13. Testing Status

Combined Transaction and Profile tests:

```powershell
.\.venv313\Scripts\python.exe -m pytest agents\profile_agent\tests agents\transaction_agent\tests -v
```

Recorded result:

```text
17 passed
```

The Decision Agent still needs its own test suite.

Planned cases include:

- Both upstream agents return valid probabilities.
- Transaction Agent returns `no_history`.
- Transaction Agent returns `model_unavailable`.
- Profile Agent returns `model_unavailable`.
- Applicant IDs are correctly aligned.
- Missing transaction probabilities are handled correctly.
- Probabilities remain between 0 and 1.
- Threshold application is correct.
- Saved artifacts load successfully.
- Batch predictions preserve applicant IDs and ordering.

---

# 14. Current Project Status

| Component | Status | Contributor |
|---|---|---|
| Home Credit data acquisition | Completed | Project team |
| Monthly transaction data preparation | Implemented | Yasmine |
| Transaction sequence generation | Implemented | Yasmine |
| Transaction GRU | Trained and evaluated | Yasmine |
| Transaction Agent implementation | Implemented and tested | Yasmine |
| Profile feature preparation | Implemented | Selyan |
| Profile preprocessing pipeline | Implemented | Selyan |
| Profile Random Forest experiments | Completed | Selyan |
| Profile model selection and evaluation | Completed | Selyan |
| Profile Agent implementation | Implemented and tested | Selyan |
| Shared train/validation/test alignment | Verified | Project team |
| Decision Agent | Not implemented | Planned |
| Logistic Regression | Not implemented | Planned |
| OOF prediction generation | Not implemented | Planned |
| Coordinator / LangGraph | Planned | Not implemented |
| Final integrated workflow | Not implemented | Planned |
| LLM explanation integration | Architecture documented; integration pending | Project team |

---

# 15. Next Development Phase

The next major objective is to implement the Decision Agent.

The work should be divided into small, verifiable stages.

## Stage 1 — Generate upstream training predictions

Generate Profile and Transaction predictions for training applicants without allowing each model to predict applicants on which it was trained.

This is called Out-of-Fold prediction generation.

For each fold:

- Fit a fresh Profile preprocessor on the fold-training applicants.
- Train a fresh Random Forest.
- Predict the held-out applicants.
- Fit Transaction medians and scaler using fold-training applicants only.
- Train a fresh GRU.
- Predict the held-out transaction applicants.

## Stage 2 — Build the meta-training dataset

Combine the outputs by `SK_ID_CURR`.

Expected columns:

```text
SK_ID_CURR
profile_default_probability
transaction_default_probability
has_transaction_history
TARGET
```

## Stage 3 — Train Logistic Regression

Build a scikit-learn pipeline for:

- Missing transaction probabilities.
- Appropriate scaling.
- Logistic Regression.
- Class imbalance considerations.

Train using OOF training predictions.

Use validation data for evaluation and threshold selection.

Keep test data untouched until final evaluation.

## Stage 4 — Implement the Decision Agent

Create:

- Source code.
- Configuration.
- Preprocessing and inference logic.
- Saved model loading.
- README.
- Tests.

## Stage 5 — Integrate the system

Connect Transaction, Profile, and Decision Agents.

Then develop the Coordinator and optional explanation layer.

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

## Shared infrastructure

```text
src/common/config.py
src/common/llm_base.py
docs/llm_architecture.md
```

---

# 18. Final Summary

Two specialized predictive agents have been implemented.

**Transaction Agent — Yasmine Boudjellil**

- Prepares monthly credit-card data.
- Builds chronological applicant sequences.
- Applies training-only imputation, signed logarithmic transformation, and robust scaling.
- Trains and evaluates a GRU model.
- Saves model and preprocessing artifacts.
- Implements reusable inference behavior, including explicit handling of missing transaction history.
- Has a tested Python agent implementation.

**Profile Agent — Selyan Redjala**

- Prepares applicant-level application features.
- Handles missing numerical and categorical information.
- Handles the special `DAYS_EMPLOYED` anomaly.
- Builds a reusable ColumnTransformer preprocessing pipeline.
- Preserves the Transaction Agent's applicant splits.
- Compares unweighted and balanced Random Forest configurations.
- Selects the best model using validation PR-AUC.
- Selects the classification threshold using validation F1-score.
- Evaluates the model on the untouched test partition.
- Saves model configuration, preprocessing, split, and evaluation artifacts.
- Implements a reusable Python Profile Agent with model loading, inference, structured output, and tests.

The two agents have aligned applicant splits and recorded passing tests.

**Next objective:** implement the Decision Agent using Logistic Regression.

The most important remaining task is to generate valid training predictions from the two upstream agents without data leakage. After that, the Logistic Regression model can learn how to combine their predictions.

The final objective is to integrate all agents into one coordinated system with an optional LLM explanation layer.

**Current stopping point:** Transaction Agent and Profile Agent are implemented. Decision Agent development has not started.
