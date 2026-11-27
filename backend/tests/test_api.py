"""API tests using a stub coordinator and no model loading."""

from __future__ import annotations

from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient

from backend.app import app


class StubCoordinator:
    def __init__(self) -> None:
        self.requests: list[Dict[str, Any]] = []

    def evaluate(self, request: Dict[str, Any]) -> Dict[str, Any]:
        self.requests.append(request)
        return {
            "applicant_id": request.get("applicant_id"),
            "evaluation_status": "completed",
            "application_validation": {"status": "valid"},
            "transaction_assessment": {"status": "no_history"},
            "profile_assessment": {"status": "predicted"},
            "final_decision": {"status": "predicted"},
            "business_recommendation": {"recommendation": "manual_review"},
            "explanation": {"status": "not_configured"},
            "statuses": {
                "application_validation": "valid",
                "profile_agent": "predicted",
                "transaction_agent": "no_history",
                "decision_agent": "predicted",
            },
            "warnings": [],
        }


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    stub = StubCoordinator()
    monkeypatch.setattr(app.state, "coordinator", stub, raising=False)
    monkeypatch.setattr(app.state, "llm_service", type(
        "StubLLM",
        (),
        {"is_configured": False, "model": "", "base_url": ""},
    )(), raising=False)
    return TestClient(app)


def test_health_reports_artifact_availability(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert set(body["models"]) == {"transaction_agent", "profile_agent", "decision_agent"}


def test_scenario_list_uses_real_ids_and_no_target(client: TestClient) -> None:
    response = client.get("/api/scenarios")

    assert response.status_code == 200
    scenarios = response.json()
    assert {item["applicant_id"] for item in scenarios} == {100021, 100100, 100007}
    assert all("TARGET" not in item for item in scenarios)


def test_evaluate_calls_coordinator(client: TestClient) -> None:
    response = client.post(
        "/api/evaluate",
        json={
            "applicant_id": 123,
            "applicant_data": {"AMT_CREDIT": 1000},
            "transaction_history": [],
        },
    )

    assert response.status_code == 200
    assert response.json()["applicant_id"] == 123
    assert app.state.coordinator.requests[0]["applicant_id"] == 123


def test_evaluate_rejects_target_field(client: TestClient) -> None:
    response = client.post(
        "/api/evaluate",
        json={"applicant_data": {"TARGET": 1, "AMT_CREDIT": 1000}},
    )

    assert response.status_code == 422
    assert "TARGET" in response.json()["message"]


def test_metrics_endpoint_reads_saved_artifacts(client: TestClient) -> None:
    response = client.get("/api/metrics")

    assert response.status_code == 200
    body = response.json()
    assert body["decision"]["available"] is True
    assert body["decision"]["threshold"] > 0
    assert body["profile"]["test"]["roc_auc"] > 0
    assert body["transaction"]["test"]["roc_auc"] > 0


def test_config_endpoint_hides_secrets(client: TestClient) -> None:
    response = client.get("/api/config")

    assert response.status_code == 200
    body = response.json()
    assert body["policy"]["educational_only"] is True
    assert body["explanation"]["configured"] is False
    assert "api_key" not in str(body).lower()


def test_scenario_evaluate_uses_server_side_scenario(monkeypatch: pytest.MonkeyPatch) -> None:
    stub = StubCoordinator()
    monkeypatch.setattr(app.state, "coordinator", stub, raising=False)

    class StubDemoService:
        def get_scenario(self, scenario_id: str) -> Dict[str, Any]:
            return {
                "id": scenario_id,
                "applicant_id": 100007,
                "application": {"AMT_CREDIT": 1000},
                "transaction_history": None,
            }

    monkeypatch.setattr(app.state, "demo_service", StubDemoService(), raising=False)
    response = TestClient(app).post("/api/scenarios/no-history-100007/evaluate")

    assert response.status_code == 200
    assert stub.requests[0]["applicant_id"] == 100007
    assert stub.requests[0]["transaction_history"] is None
