# Profile Agent (Random Forest)

**Status:** Not yet implemented (placeholder documentation only).

## Planned Responsibility

The Profile Agent will evaluate an applicant's socio-professional, demographic, and financial profile using a **Random Forest** classifier trained on `data/raw/application_train.csv`. Its planned responsibilities (from `HANDOFF.md`) are:

- Perform feature selection, missing-value handling, and categorical encoding for `application_train.csv` (fitting transformations on training data only).
- Reuse the applicant-level train/validation/test split IDs from `models/transaction_agent/transaction_split_ids.npz` wherever applicants overlap with the Transaction Agent, preventing data leakage.
- Train and evaluate a Random Forest classifier using PR-AUC, ROC-AUC, precision, recall, and F1-score.
- Save the trained Random Forest model and preprocessing artifacts under `models/profile_agent/`.
- Expose an inference interface returning default probability and risk classification from applicant profile features.

## Expected Inputs

- **Validated Profile Features (`dict` / `pd.DataFrame`):**
  - Produced by the **Application Agent** from `application_train.csv` fields or website form inputs.

## Expected Outputs

- **Profile Risk Assessment (`dict`):**
  - `agent`: `"profile_agent"`
  - `status`: `"predicted"` (or error state if required profile inputs are unusable)
  - `applicant_id`: applicant identifier
  - `default_probability`: float in `[0.0, 1.0]` estimated by the Random Forest model
  - `threshold`: validation-selected classification threshold
  - `predicted_class`: `0` (no payment difficulties) or `1` (payment difficulties)
  - `top_contributing_features`: optional feature-importance / explanation context for a future LLM explanation layer

## Planned Artifacts & Notebook Location

- Model & preprocessing artifacts: `models/profile_agent/` (currently empty placeholder; Profile Agent will own its own tabular preprocessing pipeline and config, separate from Transaction Agent).
- Notebook reference: `agents/profile_agent/notebooks/04_random_forest_profile.ipynb` (currently empty placeholder).
- Shared split and leakage rules: see `docs/data_and_leakage_rules.md`.
