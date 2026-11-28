"""Tests for the additive, read-only platform endpoints."""

from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app import app

client = TestClient(app)


def test_catalog_reads_saved_evidence_without_inventing_curves() -> None:
    response = client.get("/api/catalog")
    assert response.status_code == 200

    catalog = response.json()
    assert catalog["profile"]["input_count"] == 121
    assert len(catalog["profile"]["features"]) == 121
    assert catalog["transaction"]["feature_count"] == 26
    assert len(catalog["transaction"]["features"]) == 26
    assert "roc_curve" not in catalog and "pr_curve" not in catalog
    assert "not reconstructed" in catalog["metrics"]["notes"]["curves"]
    assert catalog["feature_importance"]
    assert catalog["threshold_curve"]

    names = {feature["name"] for feature in catalog["profile"]["features"]}
    names.update(feature["name"] for feature in catalog["transaction"]["features"])
    assert "TARGET" not in names

    # Public responses must not reveal private absolute artifact locations.
    for source in catalog["sources"].values():
        assert not source.startswith("/")
        assert ":\\" not in source


def test_documentation_is_allowlisted() -> None:
    response = client.get("/api/docs")
    assert response.status_code == 200
    documents = response.json()["documents"]
    assert any(item["id"] == "architecture" and item["available"] for item in documents)

    detail = client.get("/api/docs/architecture")
    assert detail.status_code == 200
    assert detail.json()["content"].strip()

    unknown = client.get("/api/docs/..%2F..%2FREADME.md")
    assert unknown.status_code == 404


def test_synthetic_generation_and_previews_are_deterministic_and_label_free() -> None:
    first = client.post("/api/synthetic/profile", json={"seed": 42, "risk_bias": 0})
    second = client.post("/api/synthetic/profile", json={"seed": 42, "risk_bias": 0})
    assert first.status_code == 200 and second.status_code == 200
    payload = first.json()
    assert payload["application"] == second.json()["application"]
    assert "TARGET" not in payload["application"]
    assert payload["metadata"]["target_included"] is False

    history_response = client.post(
        "/api/synthetic/history", json={"seed": 42, "months": 3, "risk_bias": 0}
    )
    assert history_response.status_code == 200
    history = history_response.json()
    assert len(history["history"]) == 3
    assert all("TARGET" not in row for row in history["history"])

    profile_preview = client.post("/api/preview/profile", json={"application": payload["application"]})
    assert profile_preview.status_code == 200
    preview = profile_preview.json()
    assert preview["status"] == "ok"
    assert preview["input_count"] == 1
    assert preview["transformed_count"] == 311

    transaction_preview = client.post("/api/preview/transaction", json={"history": history["history"]})
    assert transaction_preview.status_code == 200
    sequence = transaction_preview.json()
    assert sequence["status"] == "ok"
    assert sequence["sequence_shape"] == [3, 26]
    assert sequence["padding"]["pad_rows"] == 93

    no_history = client.post("/api/preview/transaction", json={"history": []})
    assert no_history.status_code == 200
    assert no_history.json()["status"] == "no_history"


def test_training_label_is_rejected_by_every_write_endpoint() -> None:
    target_payload = {"seed": 1, "risk_bias": 0, "applicant_id": None, "TARGET": 1}
    assert client.post("/api/synthetic/profile", json=target_payload).status_code == 422

    assert (
        client.post("/api/preview/profile", json={"application": {"TARGET": 1}}).status_code == 422
    )
    assert (
        client.post("/api/preview/transaction", json={"history": [{"TARGET": 1}]}).status_code == 422
    )
    assert (
        client.post(
            "/api/evaluate",
            json={"applicant_data": {}, "transaction_history": [{"TARGET": 1}]},
        ).status_code
        == 422
    )


def test_diagnostics_separate_artifacts_from_live_inference(monkeypatch) -> None:
    report = {
        "checked_at": "2026-01-01T00:00:00+00:00",
        "method": "live_probe",
        "agents": {
            "profile_agent": {
                "artifacts_present": {"model": True, "preprocessor": True},
                "artifact_ready": True,
                "preprocessing_ready": True,
                "model_loaded": False,
                "inference_ready": False,
                "observed_status": "model_unavailable",
            },
            "transaction_agent": {
                "artifacts_present": {"model": False},
                "artifact_ready": False,
                "preprocessing_ready": False,
                "model_loaded": False,
                "inference_ready": False,
            },
            "decision_agent": {
                "artifacts_present": {"pipeline": True},
                "artifact_ready": True,
                "preprocessing_ready": True,
                "model_loaded": True,
                "inference_ready": True,
                "observed_status": "predicted",
            },
        },
    }
    monkeypatch.setattr(app.state.diagnostics_service, "probe", lambda refresh=False: report)
    monkeypatch.setattr(
        app.state,
        "llm_service",
        SimpleNamespace(is_configured=False, model=None, base_url=None),
        raising=False,
    )

    response = client.get("/api/diagnostics?probe_llm=true")
    assert response.status_code == 200
    data = response.json()
    profile = data["agents"]["profile_agent"]
    assert profile["artifact_ready"] is True
    assert profile["inference_ready"] is False
    assert data["agents"]["decision_agent"]["inference_ready"] is True
    assert data["llm"]["reachability"] == "not_configured"


def test_assistant_preserves_frozen_policy_recommendation(monkeypatch) -> None:
    monkeypatch.setattr(
        app.state,
        "llm_service",
        SimpleNamespace(is_configured=False, model=None, base_url=None),
        raising=False,
    )
    snapshot = {
        "applicant_id": 100021,
        "evaluation_status": "completed",
        "application_validation": {"status": "valid"},
        "transaction_assessment": {"status": "no_history"},
        "profile_assessment": {"status": "predicted", "default_probability": 0.05},
        "final_decision": {
            "status": "predicted",
            "default_probability": 0.05,
            "threshold": 0.126,
            "predicted_class": 0,
            "risk_label": "Low risk",
        },
        "business_recommendation": {
            "recommendation": "approve",
            "reason": "test policy",
            "educational_only": True,
        },
        "explanation": {"status": "not_configured"},
        "statuses": {"final_decision": "predicted"},
        "warnings": [],
    }

    response = client.post("/api/assistant/explain", json={"snapshot": snapshot})
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "not_configured"
    assert result["source"] == "deterministic_fallback"
    assert result["recommendation"] == "approve"
