# Decision Agent (Logistic Regression)

**Status:** Not yet implemented (placeholder documentation only).

## Planned Responsibility

The Decision Agent will act as the meta-classifier combining outputs from the specialized risk agents (**Transaction Agent** and **Profile Agent**) using **Logistic Regression**. Its planned responsibilities (from `HANDOFF.md`) are:

- Combine the default probability outputs (and availability flags) from the Transaction Agent and Profile Agent.
- Explicitly handle cases where the Transaction Agent returns `status = "no_history"` (approximately 71.74% of `application_train.csv` applicants have no credit-card history in `credit_card_balance.csv`).
- Train and calibrate a Logistic Regression meta-model without data leakage across the shared train/validation/test splits.
- Save the trained model and calibration/imputation artifacts under `models/decision_agent/`.
- Produce the final ML-backed creditworthiness decision and probability before any optional LLM explanation is generated.

## Expected Inputs

- **Transaction Agent Output (`dict`):**
  - `status` (`"predicted"` or `"no_history"`), `has_history`, `default_probability`, `predicted_class`, `sequence_length`
- **Profile Agent Output (`dict`):**
  - `status`, `default_probability`, `predicted_class`

## Expected Outputs

- **Combined Credit Decision (`dict`):**
  - `agent`: `"decision_agent"`
  - `status`: `"decided"`
  - `final_default_probability`: combined probability in `[0.0, 1.0]`
  - `decision_threshold`: validation-selected threshold
  - `decision`: `"approve"` / `"reject"` / `"manual_review"` (or binary `0` / `1` risk class, to be finalized in `agents/decision_agent/notebooks/05_logistic_regression.ipynb`)
  - `used_agents`: list of agents that contributed scores (e.g., `["profile_agent", "transaction_agent"]` or `["profile_agent"]` when `no_history`)

## Planned Artifacts Location

- `models/decision_agent/` (currently empty placeholder).
- Notebook reference: `agents/decision_agent/notebooks/05_logistic_regression.ipynb` (currently empty placeholder).
