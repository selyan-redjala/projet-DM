> **Status note.** The "planned" labels below reflect the original design
> document. The Profile and Decision Agents are now implemented against these
> same split and preprocessing rules; see [architecture.md](architecture.md)
> and [demo_scenarios.md](demo_scenarios.md) for the integrated platform.

# Shared Data Definitions, Preprocessing Ownership & Leakage-Prevention Rules

## 1. Shared Identifiers & Target Definition

- **Applicant Identifier (`SK_ID_CURR`):** Primary key linking `data/raw/application_train.csv` (307,511 applicants) with `data/raw/credit_card_balance.csv` and `data/processed/credit_card_monthly.parquet`.
- **Target Variable (`TARGET`):** Binary repayment-difficulty indicator from `application_train.csv`:
  - `0`: No recorded payment difficulties
  - `1`: Client with payment difficulties
  - **Class Imbalance:**
    - Full `application_train.csv` (307,511 applicants): `8.07%` positive (`24,825` defaults vs. `282,686` non-defaults).
    - Credit-card eligible subset (86,905 applicants present in both datasets): `8.67%` positive (`7,534` defaults vs. `79,371` non-defaults).
  - **Metric Rule:** Accuracy alone is misleading under class imbalance. All predictive agents must be evaluated using **PR-AUC**, **ROC-AUC**, **default-class precision**, **default-class recall**, and **default-class F1-score**.

---

## 2. Shared Train / Validation / Test Split & Leakage Prevention

- **Authoritative Split File:** `models/transaction_agent/transaction_split_ids.npz`
  - `train_ids`: `60,833` applicants (70%)
  - `val_ids`: `13,036` applicants (15%)
  - `test_ids`: `13,036` applicants (15%)
  - Stratified on `TARGET` with `random_state=42` in `notebooks/02_data_cleaning.ipynb`.
- **Leakage-Prevention Rules:**
  1. **Applicant-level separation:** No `SK_ID_CURR` may appear in more than one split.
  2. **Overlap alignment for Profile & Decision Agents:** Wherever applicants overlap with the Transaction Agent's split IDs, the Profile Agent and Decision Agent must keep those applicants in their assigned `train` / `val` / `test` partitions so the Decision Agent never trains on applicants evaluated out-of-sample by another agent.
  3. **Training-only fitting:** All imputers, scalers, encoders, and feature selectors must be fit exclusively on the training split and applied unchanged to validation, test, and inference inputs.
  4. **Validation-only threshold selection:** Classification thresholds (such as the Transaction Agent's `0.6220235`) must be selected on validation data only — never tuned on test data.

---

## 3. Strict Separation of Preprocessing Ownership

Each predictive agent owns its own domain-specific preprocessing pipeline and artifacts:

| Agent | Input Modality | Preprocessing Owner | Saved Artifacts Location |
|---|---|---|---|
| **Transaction Agent (GRU)** | Monthly credit-card sequences (up to 96 months × 26 features) | `agents/transaction_agent/preprocessing.py` & `config.py` | `models/transaction_agent/` (`transaction_preprocessing_config.json`, `transaction_robust_scaler.joblib`, `transaction_split_ids.npz`) |
| **Profile Agent (Random Forest)** *(planned)* | Tabular applicant-level socio-professional features (`application_train.csv`) | `agents/profile_agent/preprocessing.py` *(to be built)* | `models/profile_agent/` *(to be created during Profile Agent implementation)* |
| **Decision Agent (Logistic Regression)** *(planned)* | Combined agent probability outputs + availability flags (`has_history`) | `agents/decision_agent/` *(to be built)* | `models/decision_agent/` *(to be created during Decision Agent implementation)* |

**Rule:** Do not move `transaction_preprocessing_config.json` or `transaction_robust_scaler.joblib` into a shared folder, and do not reuse Transaction Agent scaling/imputation rules for the Profile Agent.

---

## 4. Missing Credit-Card History Rule

Only `86,905` (`28.26%`) of the `307,511` applicants in `application_train.csv` have credit-card records in `credit_card_balance.csv`. For the remaining `220,606` applicants (`71.74%`), the Transaction Agent returns `status = "no_history"` (`default_probability = None`). Downstream agents (Decision Agent & Coordinator) must handle `no_history` explicitly rather than fabricating a transaction score.
