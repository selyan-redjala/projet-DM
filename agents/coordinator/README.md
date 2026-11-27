# Coordinator

**Status: implemented as a deterministic Python orchestrator.** LangGraph was
evaluated and intentionally not adopted; see
[the orchestration decision](../../docs/orchestration_decision.md).

## Responsibility

The Coordinator runs the fixed multi-agent workflow and returns one structured
result that the API and frontend can render directly.

```text
ApplicationAgent.validate
        → ProfileAgent.predict
        → TransactionAgent.predict  (or explicit no_history)
        → DecisionAgent.predict     (only when both probabilities exist)
        → BusinessPolicy.decide
        → ExplanationService.explain (optional provider, deterministic fallback)
```

## Public interface

```python
from agents.coordinator.coordinator import Coordinator

coordinator = Coordinator()
result = coordinator.evaluate({
    "applicant_id": 100007,
    "applicant_data": {"AMT_CREDIT": 100000},
    "transaction_history": None,
})
print(result["statuses"], result["business_recommendation"])
```

`Coordinator.evaluate()` never mutates its request. It maps upstream
`default_probability` fields to the Decision Agent's exact three-feature
contract (`profile_default_probability`, `transaction_default_probability`,
`has_transaction_history`). Missing history passes `None`, never `0.0`.

## Policy

`agents/coordinator/policy.py` implements `configurable_educational_policy_v1`:
approve at or below `threshold - 0.02`, reject at or above `threshold + 0.05`,
manual review in between or when any agent is degraded. The rule is explicitly
educational and configurable; it does not change model probabilities. See
[business policy](../../docs/business_policy.md).

## Degradation behavior

- No history → `no_history` status, Decision Agent still uses the history flag.
- History without usable probability → Decision Agent skipped, manual review.
- Artifact or model errors → recorded in the agent block, manual review, explicit warning.
- Explanation provider unavailable → deterministic grounded explanation; policy recommendation preserved.

## Tests

`agents/coordinator/tests` covers the full chain, no-history routing, degraded
states, policy boundaries and explanation isolation:

```powershell
.venv313\Scripts\python.exe -m pytest agents/coordinator/tests -q
```
