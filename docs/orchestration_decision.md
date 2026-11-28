# Orchestration Decision: Deterministic Python over LangGraph

LangGraph was evaluated and intentionally **not adopted**. This document records
the reasoning so the choice is auditable.

## 1. The actual workflow

The implemented workflow is:

```text
validate → profile predict → (history? transaction predict : no_history)
         → decision predict (only if both probabilities exist)
         → educational policy → optional explanation
```

It is a fixed linear sequence with exactly one conditional branch. There are no
cycles, no parallel join beyond two independent predictions, no durable
execution state, and no need to resume a interrupted graph run.

## 2. Evaluation criteria

| Criterion | Deterministic coordinator | LangGraph |
|---|---|---|
| Expressiveness for this flow | Complete | More than needed |
| Testability without graph runtime | Plain pytest on one class | Requires graph construction/fixtures |
| Dependency footprint | None beyond existing stack | Additional package and version surface |
| Readability for a university deliverable | Explicit method calls | StateGraph nodes and edges |
| Failure/degradation handling | Ordinary `if` statements and typed results | Edge routing plus state updates |
| Determinism | Trivial | Must be enforced in node design anyway |

LangGraph would not change the outputs, the fallbacks or the test coverage. It
would add a state-machine abstraction whose benefits appear in long-running,
cyclic or heavily branching agents — none of which this project has.

## 3. Implemented alternative

`agents/coordinator/coordinator.py` is a single `Coordinator` class with a public
`evaluate(request: dict) -> dict` method. It delegates validation to
`ApplicationAgent`, inference to the three preserved agent APIs, policy to
`BusinessPolicy`, and explanation to `ExplanationService`. Every step writes an
explicit status into the result. The `no_history` branch passes `None` rather
than `0.0` and skips the Decision Agent when a probability is unavailable.

`backend/app.py` creates the coordinator lazily under a lock so importing the
API does not load TensorFlow. Tests can replace it with a stub without touching
model artifacts.

## 4. Revisit condition

If the project later needs asynchronous resumable runs, dynamic agent
selection, human-in-the-loop checkpoints, or multiple branching paths, revisit
this decision and document the concrete benefit before adding LangGraph. Until
then, `docs/llm_architecture.md` remains a historical design note; the
implemented provider is Ollama, described in [ollama_setup.md](ollama_setup.md).
