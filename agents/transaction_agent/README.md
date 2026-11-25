# Transaction Agent (GRU)

**Status:** Implemented (ML pipeline + inference wrapper + LLM prompt scaffolding).

**Model Type:** Gated Recurrent Unit (GRU) neural network in TensorFlow / Keras.

## 1. Responsibility

The Transaction Agent evaluates an applicant's historical monthly credit-card activity (from Home Credit's `credit_card_balance.csv` / `data/processed/credit_card_monthly.parquet`) and estimates the probability of repayment difficulties (`TARGET = 1`).

For applicants with no recorded credit-card history (220,606 out of 307,511 applicants in `application_train.csv`), the agent returns `status = "no_history"` rather than inventing a prediction.

## 2. How Transaction History Flows Through the Agent

1. **Input acceptance (`agent.py` / `preprocessing.py`):**
   - Accepts either raw `credit_card_balance.csv` rows (containing `SK_ID_PREV` / `NAME_CONTRACT_STATUS`) or pre-aggregated monthly records matching `data/processed/credit_card_monthly.parquet`.
   - Raw inputs are aggregated per `(SK_ID_CURR, MONTHS_BALANCE)` using the exact rules from `notebooks/01_home_credit_exploration.ipynb`:
     - Financial amounts & counts: `sum` (`sum(min_count=1)` for `AMT_INST_MIN_REGULARITY` and `CNT_INSTALMENT_MATURE_CUM`).
     - Delinquency (`SK_DPD`, `SK_DPD_DEF`), missingness indicators, and 7 one-hot `STATUS_*` indicators: `max`.
2. **Chronological sorting & sequence length:**
   - Records are sorted ascending by `MONTHS_BALANCE` (oldest to most recent, up to `96` months).
3. **Training-consistent preprocessing (`preprocessing.py`):**
   - Impute `AMT_INST_MIN_REGULARITY` (`0.0`) and `CNT_INSTALMENT_MATURE_CUM` (`16.0`) using the saved training-set medians in `models/transaction_agent/transaction_preprocessing_config.json`.
   - Apply `sign(x) * log1p(|x|)` to the 12 `log_features`.
   - Transform the 17 `numerical_features` using the saved `models/transaction_agent/transaction_robust_scaler.joblib` (never refitted).
   - Keep the 9 `binary_features` untouched (`0` / `1`).
   - Output `float32` sequence of shape `(seq_len, 26)` (padded with `-999.0` when batching).
4. **GRU inference (`model.py`):**
   - Loads the pre-trained checkpoint `models/transaction_agent/transaction_gru_best.keras` (`Input(None, 26)` -> `Masking(-999.0)` -> `GRU(64)` -> `Dropout(0.3)` -> `Dense(32, relu)` -> `Dense(1, sigmoid)`, 19,777 parameters).
   - Classifies default risk using the validation-selected threshold `0.6220235228538513`.
5. **Optional LLM explanation (`llm/` & `prompts/`):**
   - Builds a grounded prompt from the read-only GRU prediction and factual transaction summary statistics using `prompts/transaction_analysis.txt` and delegates to `src.common.llm_base.BaseLLMService` (currently `UnconfiguredLLMService`).

## 3. Artifacts & Missing Local Files

Expected in `models/transaction_agent/`:

| File | Local Status | Source / Notes |
|---|---|---|
| `transaction_preprocessing_config.json` | **Present** | Relocated from `models/preprocessing/` |
| `transaction_robust_scaler.joblib` | **Present** | Relocated from `models/preprocessing/` (saved with `scikit-learn 1.6.1`) |
| `transaction_split_ids.npz` | **Present** | Relocated from `models/preprocessing/` (60,833 train / 13,036 val / 13,036 test IDs) |
| `transaction_gru_best.keras` | **Missing locally** | Stored in Google Drive: `/content/drive/MyDrive/credit_risk_project/models/final/transaction_agent/transaction_gru_best.keras` |
| `transaction_agent_final_evaluation.json` | **Missing locally** | Stored in Google Drive: `/content/drive/MyDrive/credit_risk_project/models/final/transaction_agent/transaction_agent_final_evaluation.json` |

Also note: `tensorflow` is not installed in the local `.venv` / `.venv313` environments (Colab used `tensorflow==2.21.0`).

## 4. Preserved Evaluation Results (Test Set: 13,036 Applicants)

Recorded in `agents/transaction_agent/notebooks/03_rnn_transactions.ipynb` (Cells 78–84) and `HANDOFF.md`:

- **Selected Checkpoint:** `transaction_gru_best.keras` (original model, best epoch 17, validation PR-AUC `0.170447`)
- **Validation-Selected Threshold:** `0.6220235`
- **PR-AUC:** `0.1768` (primary metric for 8.67% positive class prevalence)
- **ROC-AUC:** `0.6619`
- **Accuracy (at selected threshold):** `81.23%`
- **Default-Class Precision:** `19.67%`
- **Default-Class Recall:** `37.79%`
- **Default-Class F1:** `0.2587`
- **Confusion Matrix:** `[[10162, 1744], [703, 427]]`

Because standalone precision is modest, the Transaction Agent is designed to supply one risk signal to the Decision Agent and Coordinator rather than making final credit decisions alone.
