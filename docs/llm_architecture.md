> **Historical design note.** This file records the original plan. The
> implemented platform uses a deterministic Python coordinator (no LangGraph)
> and an optional Ollama explanation adapter (no Gemini). See
> [architecture.md](architecture.md), [orchestration_decision.md](orchestration_decision.md)
> and [ollama_setup.md](ollama_setup.md) for the current implementation.

# Future LangGraph & Gemini Architecture

**Project:** Decentralized Credit Allocation & Creditworthiness Analysis

**Orchestration Framework (Planned):** LangGraph (`agents/coordinator/`)

**LLM Provider (Planned):** Google Gemini via a separate LLM service (`src/common/llm_base.py`)

**Current Status:** Architecture documented and environment placeholders prepared (`.env.example`). Neither LangGraph nor Gemini SDK integration is implemented yet.

---

## 1. Core Architectural Rules

1. **LangGraph is for workflow orchestration, not prediction:**
   LangGraph will manage state transitions, conditional routing (for example, handling `status = "no_history"` from the Transaction Agent), and coordinator execution across the specialized agents. It does not replace any machine-learning classifier.
2. **Predictive models remain 100% independent of the LLM:**
   - **Application Agent:** validates and structures application data.
   - **Transaction Agent (GRU):** predicts credit-card sequence default probability independently.
   - **Profile Agent (Random Forest, planned):** predicts tabular applicant profile default probability independently.
   - **Decision Agent (Logistic Regression, planned):** combines predictive outputs into the final ML-backed risk decision independently.
   Every ML agent must run and pass unit/integration tests with no Gemini API key or network access.
3. **Separation of LLM configuration from agent prediction logic:**
   Gemini credentials and model configuration belong exclusively in environment variables (loaded from `.env` locally, templated in `.env.example`) and a dedicated LLM service layer—never inside ML inference code or notebooks.
4. **No hardcoded secrets:**
   Never commit `.env`, and never store `GOOGLE_API_KEY` or any token in Python source files or `.ipynb` notebooks.

---

## 2. Intended End-to-End Execution Flow

```text
[React frontend or Batch Client]
   │  Input: applicant_data + optional transaction_history + optional user_prompt
   ▼
[Coordinator Agent — LangGraph StateGraph (agents/coordinator/)]
   ├─► Node 1: Application Agent
   │      Validates fields & prepares profile payload
   ├─► Node 2: Parallel / Sequential Predictive ML Agents
   │      ├─► Profile Agent (Random Forest)  ──► profile_probability, class
   │      └─► Transaction Agent (GRU)        ──► status ("predicted" | "no_history"),
   │                                             default_probability, threshold, history_summary
   ├─► Node 3: Decision Agent (Logistic Regression)
   │      Combines ML outputs + availability flags ──► final_probability, decision
   └─► Node 4 (Optional): Separate Gemini LLM Service
          Input: frozen ML outputs (read-only JSON) + agent prompt templates + user_prompt
          Output: grounded natural-language explanation (cannot alter ML scores or decision)
```

---

## 3. Existing Preparation vs. Future Implementation

### Already Prepared
- **Environment variable template:** `.env.example` defines `LLM_PROVIDER=gemini`, `GOOGLE_API_KEY`, and `GEMINI_MODEL` placeholders.
- **Provider-agnostic contract:** `src/common/llm_base.py` provides `LLMRequest`, `LLMResponse`, `BaseLLMService`, and `UnconfiguredLLMService` (`status="not_configured"` when no provider is bound).
- **Transaction Agent prompt formatting:** `agents/transaction_agent/prompts/transaction_analysis.txt` and `agents/transaction_agent/llm/` prepare grounded prompts from read-only GRU outputs without coupling ML inference to any LLM SDK.

### Deferred Until Coordinator & LLM Milestone
- Installing `langgraph` and the Gemini client package in `requirements.txt`.
- Implementing a `GeminiLLMService(BaseLLMService)` adapter reading `GOOGLE_API_KEY` and `GEMINI_MODEL` from environment variables.
- Implementing the LangGraph `StateGraph` inside `agents/coordinator/`.
- Originally planned: wiring a Flask `website/` scaffold to the Coordinator; that empty scaffold was removed before submission. The implemented interface is FastAPI plus React.
