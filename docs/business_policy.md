# Educational Business Policy

**This policy is illustrative and configurable. It is not a validated credit
policy, a regulatory standard, or a lending decision.** It exists to show how a
business rule can sit above a model without modifying the model.

## 1. Layer separation

The Decision Agent produces one number: the Logistic Regression default
probability and its saved threshold. The policy layer receives that number and
returns a recommendation. It never writes back to the model result.

```text
Decision Agent probability ──► BusinessPolicy ──► approve | manual_review | reject
              │                                        │
              └── unchanged in final_decision ◄──────────┘ (copied to explanation only)
```

`business_recommendation.model_probability_unchanged` is always `true` in a
successful response.

## 2. Default rule (`configurable_educational_policy_v1`)

Let `p` be the final Decision Agent probability and `t` its saved threshold
(`0.12614040083091066` in the preserved artifact).

| Condition | Recommendation |
|---|---|
| `p <= t - 0.02` | `approve` |
| `p >= t + 0.05` | `reject` |
| otherwise | `manual_review` |
| final probability unavailable | `manual_review` |
| any agent degraded (default) | `manual_review` |

The margins are deliberately asymmetric for demonstration: a wider band above
the threshold shows how a review zone can be configured on either side. They
live in `agents/coordinator/policy.py` and are exposed by `GET /api/config`.
`POLICY_APPROVE_MARGIN`, `POLICY_REJECT_MARGIN` and
`POLICY_MANUAL_REVIEW_ON_UNAVAILABLE` are active environment overrides in
`.env.example`. Setting the last one to `false` keeps the degraded stage in the
reason text but applies the frozen probability rule anyway; it **cannot**
override a missing final probability.

## 3. Why manual review exists

A probability near the model threshold, a missing history that cannot be
resolved, or an unavailable artifact is not evidence of low risk. Routing these
cases to `manual_review` avoids inventing a confident answer. The no-history
branch is handled honestly:

- `has_transaction_history = False` passes `None` to the Decision Agent's
  transaction feature, with the indicator set to `0`.
- `0.0` is never substituted for a missing probability.
- If history exists but the GRU probability is unusable, the Decision Agent is
  skipped and the result is `manual_review` with a warning.

## 4. Test invariants

`agents/coordinator/tests` verifies:

- approval only at or below `t - approve_margin`;
- rejection only at or above `t + reject_margin`;
- the intervening band produces `manual_review`;
- degraded states produce `manual_review` by default and never a fabricated probability;
- opting out of automatic review still records the degraded stage, but never overrides a missing probability;
- the recommendation in the explanation always equals the policy output.

## 5. Change control

Changing the margins changes the demonstration policy only. It does **not**
require retraining, does not alter saved thresholds, and does not touch the
three predictive agents. Any real credit policy would require separate
validation, fairness review and regulatory approval, none of which is claimed
here.
