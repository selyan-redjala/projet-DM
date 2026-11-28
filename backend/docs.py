"""Allowlisted project documentation for the in-app documentation reader."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from src.common.config import PROJECT_ROOT

DOCUMENTS: Dict[str, tuple[str, Path]] = {
    "readme": ("Project README", PROJECT_ROOT / "README.md"),
    "handoff": ("Technical handoff", PROJECT_ROOT / "HANDOFF.md"),
    "architecture": ("Platform architecture", PROJECT_ROOT / "docs" / "architecture.md"),
    "api": ("API contract", PROJECT_ROOT / "docs" / "api.md"),
    "business-policy": ("Business policy boundary", PROJECT_ROOT / "docs" / "business_policy.md"),
    "ollama": ("Optional Ollama setup", PROJECT_ROOT / "docs" / "ollama_setup.md"),
    "demo-scenarios": ("Demonstration scenarios", PROJECT_ROOT / "docs" / "demo_scenarios.md"),
    "orchestration": ("Orchestration decision", PROJECT_ROOT / "docs" / "orchestration_decision.md"),
}


class DocumentationService:
    """Return only explicitly allowlisted repository documents."""

    @staticmethod
    def list_documents() -> List[Dict[str, str]]:
        return [
            {"id": key, "title": title, "available": path.exists()}
            for key, (title, path) in DOCUMENTS.items()
        ]

    @staticmethod
    def get_document(document_id: str) -> Dict[str, str]:
        if document_id not in DOCUMENTS:
            raise KeyError(f"Unknown document: {document_id}")
        title, path = DOCUMENTS[document_id]
        if not path.exists():
            raise FileNotFoundError(f"Document is not available: {document_id}")
        return {
            "id": document_id,
            "title": title,
            "content": path.read_text(encoding="utf-8"),
        }
