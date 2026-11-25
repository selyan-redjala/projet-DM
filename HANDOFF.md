# Project Handoff — Decentralized Credit Granting & Creditworthiness Analysis

## 1. Project overview

This project aims to evaluate loan applicants' credit risk using several specialized agents and machine-learning models.

Planned architecture:

1. **Application Agent:** receives, validates and prepares application information.
2. **Transaction Agent:** analyzes monthly credit-card transaction history using a GRU (RNN).
3. **Profile Agent:** analyzes socio-professional and financial applicant information using Random Forest.
4. **Decision Agent:** combines the outputs using Logistic Regression.
5. **Coordinator Agent:** coordinates the agents and produces the final system response.

## 2. Work completed — First contributor

### Notebooks

- `notebooks/01_home_credit_exploration.ipynb` — dataset exploration.
- `notebooks/02_data_cleaning.ipynb` — cleaning and preprocessing.
- `agents/transaction_agent/notebooks/03_rnn_transactions.ipynb` — GRU Transaction Agent.

Notebook 1 was worked on locally. Notebooks 2 and 3 were executed using Google Colab through VS Code.

### Transaction Agent results

The GRU was trained using monthly credit-card transaction sequences, with 26 features and a maximum sequence length of 96 months.

The final selected model is the original GRU checkpoint.

Test results:

| Metric | Result |
|---|---:|
| PR-AUC | 0.1768 |
| ROC-AUC | 0.6619 |
| Accuracy | 81.23% |
| Default-class precision | 19.67% |
| Default-class recall | 37.79% |
| Default-class F1 | 0.2587 |

Selected classification threshold: `0.6220235`.

The test set contains 13,036 applicants.

**Important:** Accuracy is not sufficient to judge this model because the dataset is imbalanced. Use PR-AUC, precision, recall and F1 when discussing its performance. The results are modest and should be presented honestly.

### Final model files

The final model and supporting artifacts are stored in Google Drive:

`credit_risk_project/models/final/transaction_agent/`

Contents:

- `transaction_gru_best.keras`
- `transaction_agent_final_evaluation.json`
- `transaction_robust_scaler.joblib`
- `transaction_preprocessing_config.json`
- `transaction_split_ids.npz`

The model has already been trained and evaluated. **Do not retrain it unnecessarily.**

## 3. Next contributor — Random Forest and Application Agent

Responsibilities:

### A. Random Forest Profile Agent

1. Inspect `agents/profile_agent/notebooks/04_random_forest_profile.ipynb`.
2. Use applicant information from `application_train.csv`.
3. Perform feature selection and preprocessing.
4. Handle missing values and categorical variables.
5. Train and evaluate a Random Forest classifier.
6. Use PR-AUC, ROC-AUC, precision, recall and F1.
7. Save the trained model and preprocessing artifacts.
8. Implement or complete the `agents/profile_agent/` module.

Use the same applicant-level train/validation/test split IDs as the Transaction Agent wherever the datasets overlap. Avoid data leakage.

### B. Application Agent

Inspect and complete the `agents/application_agent/` module.

Responsibilities:

- Receive application information.
- Validate required fields and input types.
- Handle missing or invalid values.
- Prepare the application data in the format expected by the Profile Agent.
- Test the agent using representative application records.

Do not assume that an existing Python file is already fully implemented or tested.

## 4. Final contributor — Decision Agent and integration

Responsibilities:

1. Inspect `agents/decision_agent/notebooks/05_logistic_regression.ipynb`.
2. Implement the Logistic Regression Decision Agent.
3. Combine the outputs of the Transaction and Profile Agents.
4. Define how missing agent outputs are handled.
5. Implement the `agents/decision_agent/` module.
6. Implement and test the `agents/coordinator/` module.
7. Integrate the Application Agent, Transaction Agent, Profile Agent and Decision Agent.
8. Test the complete workflow using new applicant examples.
9. Prepare the final demonstration and evaluation.

Also inspect notebooks 6–8 and determine their intended role before relying on them (now located at `notebooks/experiments/06_fraud_detection.ipynb`, `notebooks/evaluation/07_model_evaluation.ipynb`, and `notebooks/integration/08_multi_agent_testing.ipynb`).

## 5. Google Drive — Data and model access

Google Drive project root:

`/content/drive/MyDrive/credit_risk_project/`

Main folders:

- `data/raw/` — original datasets.
- `data/processed/` — cleaned and prepared datasets.
- `data/external/` — additional datasets (note: the local `data/external/` folder has been removed as it was empty; this Drive folder is separate).
- `models/trained/` — training checkpoints and previous experiments.
- `models/final/transaction_agent/` — selected final GRU and its artifacts.

The project uses Home Credit Default Risk data, including `application_train.csv` and `credit_card_balance.csv`.

**Access requirement:** The project owner must share the Google Drive project folder with every teammate using their Google accounts. GitHub access alone does not grant access to these Drive files.

Do not upload raw datasets or large model checkpoints to GitHub.

## 6. Notebook execution and environment setup

### Notebook locations after project reorganization

Notebooks were reorganized during the project restructuring phase:

| Notebook | Location |
|---|---|
| `01_home_credit_exploration.ipynb` | `notebooks/01_home_credit_exploration.ipynb` |
| `02_data_cleaning.ipynb` | `notebooks/02_data_cleaning.ipynb` |
| `03_rnn_transactions.ipynb` | `agents/transaction_agent/notebooks/03_rnn_transactions.ipynb` |
| `04_random_forest_profile.ipynb` | `agents/profile_agent/notebooks/04_random_forest_profile.ipynb` |
| `05_logistic_regression.ipynb` | `agents/decision_agent/notebooks/05_logistic_regression.ipynb` |
| `06_fraud_detection.ipynb` | `notebooks/experiments/06_fraud_detection.ipynb` |
| `07_model_evaluation.ipynb` | `notebooks/evaluation/07_model_evaluation.ipynb` |
| `08_multi_agent_testing.ipynb` | `notebooks/integration/08_multi_agent_testing.ipynb` |

Notebooks 4–8 are currently empty placeholders.

### Notebook 1 — Local execution

Open the project in VS Code.

Create a Python environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Select the `.venv` Python interpreter in VS Code and open:

`notebooks/01_home_credit_exploration.ipynb`

Install the notebook kernel if needed:

```powershell
python -m ipykernel install --user --name credit-risk
```

### Notebooks 2 and 3 — Google Colab

These notebooks were executed using Google Colab.

1. Open the notebook in VS Code (at the new paths listed above).
2. Connect to the Google Colab runtime using the Colab extension, or open the notebook in Google Colab directly.
3. Mount Google Drive:

```python
from google.colab import drive
drive.mount('/content/drive')
```

4. Verify access to:

`/content/drive/MyDrive/credit_risk_project/`

5. Execute the notebook cells in order.

Colab already provides many ML libraries, including TensorFlow. If a required package is missing, install it in the Colab runtime.

**Important:** Restarting a Colab runtime clears variables from memory. It does not delete files saved in mounted Google Drive. Re-run the imports, data-loading, preprocessing and dataset-creation cells before continuing. Do not rerun training unless intentionally required.

### Other notebooks

Inspect their dependencies and data paths before execution. Notebooks 4–8 have not been confirmed as completed in this handoff.

## 7. GitHub workflow

Repository:

https://github.com/selyan-redjala/projet-DM

Local project folder:

`C:\Users\lenovo\Documents\credit_risk_multi_agent`

Current branch: `main`.

Before committing:

```powershell
git status
```

After making changes:

```powershell
git add .
git commit -m "Describe your changes"
git push origin main
```

Coordinate with teammates before pushing simultaneous changes to `main`. Pull the latest changes first and resolve conflicts carefully.

Never commit `.env`, virtual environments, raw datasets or large model checkpoints.

## 8. Important final notes

- Keep the same train/validation/test split wherever possible.
- Fit preprocessing transformations on training data only.
- Do not use test data to tune thresholds or model parameters.
- Save model artifacts and evaluation reports in Google Drive.
- Document the decisions, metrics and limitations of every agent.
- Test individual agents before attempting full integration.

**Current handoff point:** Exploration, cleaning and standalone GRU Transaction Agent work have been completed. The next contributor should start with the Random Forest Profile Agent and Application Agent. The final contributor should then complete the Decision Agent, Coordinator and full system integration.

NOOOOOOOOOOOOOOOOOOOOOTE
Before starting new work you need to pull the latest main branch so everyone starts from the same version.

You can do that with:
git pull origin main
