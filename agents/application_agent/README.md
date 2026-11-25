# Application Agent

**Status:** Not yet implemented (placeholder documentation only).

## Planned Responsibility

The Application Agent will serve as the entry-level intake and validation agent for borrower applications. Its planned responsibilities (from `HANDOFF.md`) are:

- Receive raw loan application records (matching Home Credit's `application_train.csv` schema or website form submissions).
- Validate required fields, data types, and reasonable value ranges.
- Handle missing, malformed, or invalid application values consistently without silently corrupting records.
- Prepare and normalize the validated applicant record into the structured schema expected by the **Profile Agent** and **Coordinator**.

## Expected Inputs

- **Applicant Application Payload (`dict` / `pd.DataFrame`):**
  - Identifier: `SK_ID_CURR` (optional for new website applicants)
  - Socio-demographic, income, loan, and employment fields from `application_train.csv` (e.g., `AMT_INCOME_TOTAL`, `AMT_CREDIT`, `AMT_ANNUITY`, `NAME_CONTRACT_TYPE`, `CODE_GENDER`, `DAYS_BIRTH`, `DAYS_EMPLOYED`, etc.)
- **Optional Credit-Card History Reference:**
  - `SK_ID_CURR` or attached monthly transaction records to be routed by the Coordinator to the Transaction Agent.

## Expected Outputs

- **Validated Application Package (`dict`):**
  - `status`: validation outcome (e.g., `"valid"`, `"valid_with_warnings"`, `"invalid"`)
  - `applicant_id`: applicant identifier
  - `validated_profile_features`: cleaned dictionary/DataFrame ready for the Profile Agent
  - `missing_fields` / `validation_errors`: explicit audit trail of missing or rejected fields

## Implementation Notes

- Do not assume any completed logic yet.
- Future implementation should align feature validation with the feature set selected in `agents/profile_agent/notebooks/04_random_forest_profile.ipynb`.
