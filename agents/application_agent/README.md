# Application Agent

**Status: implemented.** Deterministic intake validation for the integrated platform.

## Responsibility

The Application Agent is the entry point of the coordinator pipeline. It validates
raw loan application records before they reach any predictive model. It does not
train or load a model.

- Accepts an applicant record as a dictionary with optional `SK_ID_CURR`.
- Rejects the training label `TARGET` explicitly; it is never a valid input.
- Reports missing required fields, type problems, and out-of-range values.
- Converts missing values into a structured warning list rather than silently
  filling them with fabricated numbers.
- Returns a normalized record plus `status` (`valid`, `valid_with_warnings`, or
  `invalid`) and an audit trail in `warnings`.

## Public interface

```python
from agents.application_agent.agent import ApplicationAgent

agent = ApplicationAgent()
result = agent.validate({"SK_ID_CURR": 100007, "AMT_CREDIT": 100000})
print(result["status"], result["warnings"])
```

`ApplicationAgent` has no dependency on TensorFlow, LLM providers, or network
access. The authoritative server-side `TARGET` check is also implemented in
`backend/schemas.py`; the frontend performs a usability-only duplicate check.

## Tests

`agents/application_agent/tests` covers valid records, missing fields,
`TARGET` rejection, normalization and audit-trail behavior. Run with:

```powershell
.venv313\Scripts\python.exe -m pytest agents/application_agent/tests -q
```

See [platform architecture](../../docs/architecture.md) for the full flow.
