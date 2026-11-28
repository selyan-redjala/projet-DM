# Octroi Décentralisé de Crédit & Analyse de Solvabilité

**English:** Decentralized Credit Allocation & Creditworthiness Analysis

A university research platform that evaluates loan applications through four independent, already-trained models and a deterministic coordinator. The web interface exposes every intermediate probability, a transparent educational policy recommendation, and an optional grounded explanation layer.

> **Important:** This is an educational research system, not a validated lending product. Model outputs and `approve` / `reject` / `manual_review` recommendations are not lending decisions. The training `TARGET` column is never used as an input or exposed by the API.

## What is implemented

| Component | Status | Core artifact |
|---|---|---|
| Application Agent | Implemented | `agents/application_agent/agent.py` |
| Transaction Agent | Preserved, live inference | `models/transaction_agent/transaction_gru_best.keras` |
| Profile Agent | Preserved, live inference | `models/profile_agent/profile_random_forest.joblib` |
| Decision Agent | Preserved, live inference | `models/decision_agent/decision_agent_pipeline.joblib` |
| Coordinator | Implemented, deterministic | `agents/coordinator/coordinator.py` |
| Educational policy | Implemented, configurable | `agents/coordinator/policy.py` |
| Ollama explanation layer | Optional | `src/common/ollama.py`, `src/common/explanation.py` |
| FastAPI backend | Implemented | `backend/app.py` |
| React/TypeScript frontend | Implemented | `frontend/` |

No notebook was executed, no model was retrained, and no saved artifact was regenerated to build the platform.

## Architecture

```text
Website / API client
        │
        ▼
FastAPI backend ── real applicant scenarios ── saved metrics
        │
        ▼
Coordinator (deterministic Python)
        │
        ├─ Application Agent ─ validate and normalize
        ├─ Profile Agent ───── Random Forest probability
        ├─ Transaction Agent ─ GRU probability or explicit no_history
        ├─ Decision Agent ──── Logistic Regression fusion
        ├─ Educational policy ─ approve / manual_review / reject
        └─ Explanation layer ─ optional Ollama, deterministic fallback
```

The workflow is deliberately **not** LangGraph: it is a fixed sequence with one `no_history` branch, so plain Python is easier to audit and test. See [docs/orchestration_decision.md](docs/orchestration_decision.md).

## Repository layout

```text
agents/
  application_agent/   Intake validation
  transaction_agent/   GRU agent and notebooks
  profile_agent/       Random Forest agent and notebooks
  decision_agent/      Logistic Regression agent, OOF pipeline, tests
  coordinator/         Deterministic orchestration and policy
backend/               FastAPI app, schemas, demo loader, metrics
frontend/              React + TypeScript + Tailwind + Recharts UI
src/common/            Paths, LLM contract, Ollama adapter, explanations
docs/                  Architecture, API, policy, data rules, Ollama setup
models/                Trained artifacts (large binaries are gitignored)
data/                  Home Credit CSV/parquet files (gitignored)
notebooks/             Original notebooks, unmodified by the platform
tests/                 Cross-component tests
```

The repository intentionally excludes the empty legacy `website/` Flask scaffold, the three zero-cell notebooks `06`/`07`/`08`, the zero-byte `tests/test_agents.py` / `tests/test_preprocessing.py` placeholders, and the stale `frontend.zip` archive. See [docs/repository_cleanup.md](docs/repository_cleanup.md) for the exact deletion list and verification results. `data/raw/creditcard.csv` is still present as auxiliary fraud data, but no executed fraud experiment is claimed. `notebooks/02_data_cleaning.ipynb` is preserved: it contains 60 cells even though it has no saved outputs. Zero-byte `.gitkeep` and `__init__.py` files remain because they preserve directories and Python packages.

## Prerequisites

- Python 3.13 with TensorFlow support for full end-to-end GRU inference. Use `.venv313`; other environments may lack TensorFlow.
- Node.js 20+ and npm for the frontend.
- Local datasets in `data/raw/` and `data/processed/credit_card_monthly.parquet`.
- Local trained artifacts in `models/transaction_agent/`, `models/profile_agent/` and `models/decision_agent/`.

Large data and model binaries are gitignored. A fresh clone must restore them from the project drive before live inference.

## Quickstart

### 1. Python environment

```powershell
python -m venv .venv313
.venv313\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Copy `.env.example` to `.env` if you want to configure Ollama or policy margins. The platform runs fully offline without it.

### 2. Start the API

```powershell
.venv313\Scripts\python.exe -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

Interactive API docs: <http://127.0.0.1:8000/docs>

### 3. Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The Vite dev server proxies `/api` to the FastAPI backend.

## Test commands

```powershell
# Python suite
.venv313\Scripts\python.exe -m pytest -q

# Frontend unit tests and production build
cd frontend
npm run test
npm run build
```

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Business policy](docs/business_policy.md)
- [Ollama setup](docs/ollama_setup.md)
- [Demo scenarios](docs/demo_scenarios.md)
- [Orchestration decision](docs/orchestration_decision.md)
- [Data and leakage rules](docs/data_and_leakage_rules.md)
- [Complete handoff](HANDOFF.md)

## Key invariants

1. The three trained models keep their original preprocessing, feature order and thresholds.
2. `TARGET`, `SK_ID_CURR` and transaction status are never Decision Agent features.
3. `no_history` is never converted into a zero-risk score.
4. LLM output cannot change a probability, threshold, class or recommendation.
5. If a provider or model is unavailable, the system reports that state explicitly and routes to manual review rather than inventing a result.
