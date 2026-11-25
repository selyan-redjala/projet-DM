"""Canonical filesystem paths for the reorganized credit-risk project."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

AGENTS_DIR = PROJECT_ROOT / "agents"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

MODELS_DIR = PROJECT_ROOT / "models"
TRANSACTION_MODEL_DIR = MODELS_DIR / "transaction_agent"
PROFILE_MODEL_DIR = MODELS_DIR / "profile_agent"
DECISION_MODEL_DIR = MODELS_DIR / "decision_agent"

NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
METRICS_DIR = REPORTS_DIR / "metrics"
DOCS_DIR = PROJECT_ROOT / "docs"
WEBSITE_DIR = PROJECT_ROOT / "website"
