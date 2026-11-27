# Demo Scenarios

The interface ships three demonstration scenarios. All values are read from
the project's real local datasets at request time. No score, metric, history
row or applicant attribute is hard-coded in the frontend or backend.

## 1. Scenario catalogue

| ID | Applicant | Split | History | Purpose |
|---|---|---|---|---|
| `history-100021` | `100021` | test | Yes | Full four-agent chain with a real GRU sequence |
| `history-100100` | `100100` | test | Yes | Second full-chain example |
| `no-history-100007` | `100007` | test | No | Exercises the explicit `no_history` route |

These applicants were verified to be in the held-out test partition used by
the original notebooks. Their real training labels exist in the source CSV but
are never loaded into a scenario payload.

## 2. Data sources

- `data/raw/application_train.csv` — applicant attributes. `DemoScenarioService`
  reads the header first and excludes `TARGET` via `usecols`, so the label is
  never materialized in the returned record.
- `data/processed/credit_card_monthly.parquet` — monthly credit-card rows.
  Records are filtered by `SK_ID_CURR` and sorted by `MONTHS_BALANCE`.
  `data/processed/credit_card_monthly_corrupted_backup.parquet` is unreadable
  and is not used.

Pandas/NumPy scalars are converted to JSON-safe Python values; missing values
become `null`.

## 3. Execution

`POST /api/scenarios/{id}/evaluate` loads the scenario server-side and calls the
coordinator. A client cannot change the applicant record or inject `TARGET`
through this route. Results are live inference outputs from the saved GRU,
Random Forest and Logistic Regression artifacts.

Observed no-history output for applicant `100007` during smoke testing:

- Profile Probability: real value from the Random Forest artifact
- Transaction: `status = no_history`, probability `null`
- Decision probability: `0.09316932160358764`
- Threshold: `0.12614040083091066`
- Recommendation: `approve` under the illustrative policy
- Note: the Profile Agent imputes 47 optional absent features; the API reports
  this as a warning rather than fabricating values.

History-bearing scenarios load the TensorFlow GRU through `.venv313` and return
a `sequence_length` so the UI can show how many monthly observations were used.

## 4. Setup requirements

Large datasets are gitignored. A fresh clone must place both files above in
their expected paths. `GET /api/health` reports artifact availability, and the
API returns HTTP 503 with `artifact_or_data_unavailable` if a required file is
missing.
