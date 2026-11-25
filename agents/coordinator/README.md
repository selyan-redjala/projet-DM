# Coordinator Agent (LangGraph Orchestrator)

**Status:** Not yet implemented (placeholder documentation only).

## Planned Responsibility

The Coordinator Agent is the fifth agent in the architecture. Rather than training its own predictive ML model, it will use a **LangGraph** workflow to orchestrate the four specialized agents and route optional natural-language explanations through a separate **Gemini** LLM service (see `docs/llm_architecture.md`).

Planned responsibilities:

- Receive an applicant evaluation request (and optional natural-language prompt from `website/`).
- Invoke the **Application Agent** to validate and structure raw applicant data.
- Route validated profile data to the **Profile Agent** and monthly credit-card history (if present) to the **Transaction Agent** (supporting `status = "no_history"` gracefully).
- Pass both agents' outputs to the **Decision Agent** to obtain the final ML-based credit risk decision.
- Optionally invoke the separate Gemini LLM service with read-only ML outputs and the user's prompt to produce an explanation—without allowing the LLM to alter ML predictions or thresholds.

## Expected Inputs

- **Evaluation Request (`dict`):**
  - `applicant_data`: application fields (for Application/Profile agents)
  - `transaction_history`: optional credit-card transaction history (for Transaction Agent)
  - `user_prompt`: optional natural-language question or instruction entered on the website

## Expected Outputs

- **System Response (`dict`):**
  - `applicant_id`: applicant identifier
  - `application_validation`: summary from Application Agent
  - `transaction_assessment`: output from Transaction Agent (`predicted` or `no_history`)
  - `profile_assessment`: output from Profile Agent
  - `final_decision`: output from Decision Agent
  - `explanation`: optional grounded natural-language explanation from the Gemini LLM service (or `not_configured` when no `GOOGLE_API_KEY` is set)

## Notebook Reference

- Integration notebook: `notebooks/integration/08_multi_agent_testing.ipynb` (currently empty placeholder).
