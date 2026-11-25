# Decentralized Credit Allocation & Creditworthiness Analysis

Collaborative university Data Mining project evaluating borrower creditworthiness through a modular multi-agent architecture.

## Project Status

- **Completed:** Exploratory data analysis (`01`), transaction cleaning & split creation (`02`), standalone **GRU Transaction Agent** training/evaluation (`03`), and Python packaging of the **Transaction Agent** (`agents/transaction_agent/`).
- **Prepared (Not Yet Implemented):** Folder structure and input/output specifications for **Application Agent**, **Profile Agent**, **Decision Agent**, and **Coordinator** (`agents/`).
- **LLM Integration (Prepared, Provider Deferred):** Provider-agnostic interface (`src/common/llm_base.py`), Transaction Agent prompt scaffolding (`agents/transaction_agent/llm/` & `prompts/`), and architectural proposal (`docs/llm_architecture.md`).

## Project Structure

```text
credit_risk_multi_agent/
├── agents/
│   ├── application_agent/      # Planned intake & validation agent (README only)
│   ├── transaction_agent/      # Implemented GRU Transaction Agent + notebooks/03_rnn_transactions.ipynb
│   ├── profile_agent/          # Planned Random Forest agent (README + notebooks/04_random_forest_profile.ipynb)
│   ├── decision_agent/         # Planned Logistic Regression meta-agent (README + notebooks/05_logistic_regression.ipynb)
│   └── coordinator/            # Planned LangGraph orchestration & website/LLM routing (README only)
├── data/
│   ├── raw/                    # Home Credit CSVs (gitignored)
│   └── processed/              # credit_card_monthly.parquet (gitignored)
├── models/
│   ├── transaction_agent/      # Saved .keras, scaler, config, split IDs, evaluation JSON
│   ├── profile_agent/          # Planned Random Forest artifacts
│   └── decision_agent/         # Planned Logistic Regression artifacts
├── notebooks/
│   ├── 01_home_credit_exploration.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── evaluation/             # 07_model_evaluation.ipynb
│   ├── experiments/            # 06_fraud_detection.ipynb
│   └── integration/            # 08_multi_agent_testing.ipynb
├── scripts/                    # Utility scripts (e.g., rebuild_monthly_dataset.py)
├── website/                    # Planned Flask UI placeholders
├── src/
│   └── common/                 # Shared paths and provider-agnostic LLM interface
├── tests/                      # Top-level test placeholders
├── docs/                       # LLM architecture, data/leakage rules & project structure docs
├── reports/                    # Figures and metrics placeholders
├── HANDOFF.md                  # Team handoff notes
├── requirements.txt
└── .gitignore
```

## Setup

1. Create and activate a Python virtual environment (Python 3.11–3.13 recommended for TensorFlow compatibility):
   ```powershell
   python -m venv .venv313
   .venv313\Scripts\activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
2. Place raw datasets from shared Google Drive into `data/raw/` and processed `credit_card_monthly.parquet` into `data/processed/`.
3. Copy the trained Transaction Agent binaries from Google Drive (`/content/drive/MyDrive/credit_risk_project/models/final/transaction_agent/`) into `models/transaction_agent/`:
   - `transaction_gru_best.keras` (missing locally — required for live GRU inference)
   - `transaction_agent_final_evaluation.json` (missing locally — optional; metrics also documented in `agents/transaction_agent/config.py`)

## Running Tests

Run the Transaction Agent test suite from the project root:

```powershell
python -m pytest agents/transaction_agent/tests -v
```

See [agents/transaction_agent/README.md](agents/transaction_agent/README.md) for usage details and [docs/llm_architecture.md](docs/llm_architecture.md) for the proposed LLM integration options.
