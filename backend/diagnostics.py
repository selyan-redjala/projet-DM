"""Live readiness probes for the system workspace.

Artifact presence is reported separately from successful loading and inference.
A file existing on disk is never treated as proof that a model can run.
"""

from __future__ import annotations

import datetime as dt
import json
import threading
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

from agents.decision_agent.agent import DecisionAgent
from agents.decision_agent.config import decision_artifact_paths
from agents.profile_agent.agent import ProfileAgent
from agents.profile_agent.config import MODEL_PATH as PROFILE_MODEL_PATH, PREPROCESSOR_PATH as PROFILE_PREPROCESSOR_PATH
from agents.transaction_agent.agent import TransactionAgent
from agents.transaction_agent.config import (
    EVALUATION_REPORT_PATH as TRANSACTION_EVAL_PATH,
    MODEL_PATH as TRANSACTION_MODEL_PATH,
    PREPROCESSING_CONFIG_PATH as TRANSACTION_CONFIG_PATH,
    SCALER_PATH as TRANSACTION_SCALER_PATH,
)
from backend.synthetic import SyntheticService


class DiagnosticsService:
    """Run cached live probes and report what actually succeeded."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cache: Optional[Dict[str, Any]] = None

    def probe(self, refresh: bool = False) -> Dict[str, Any]:
        if not refresh and self._cache is not None:
            return self._cache
        with self._lock:
            if not refresh and self._cache is not None:
                return self._cache
            result = self._run_probes()
            self._cache = result
            return result

    def _run_probes(self) -> Dict[str, Any]:
        return {
            "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "method": "live_probe",
            "agents": {
                "profile_agent": self._profile(),
                "transaction_agent": self._transaction(),
                "decision_agent": self._decision(),
            },
        }

    @staticmethod
    def _artifacts(paths: Dict[str, Any]) -> Dict[str, bool]:
        return {name: path.exists() for name, path in paths.items()}

    @staticmethod
    def _error(exc: BaseException) -> str:
        return f"{type(exc).__name__}: {exc}"

    def _profile(self) -> Dict[str, Any]:
        paths = {
            "model": PROFILE_MODEL_PATH,
            "preprocessor": PROFILE_PREPROCESSOR_PATH,
        }
        report: Dict[str, Any] = {
            "artifacts_present": self._artifacts(paths),
            "artifact_ready": all(path.exists() for path in paths.values()),
            "preprocessing_ready": False,
            "model_loaded": False,
            "inference_ready": False,
        }
        try:
            agent = ProfileAgent()
            agent.prepare_input({"AMT_CREDIT": 100000, "AMT_INCOME_TOTAL": 150000, "CODE_GENDER": "F"})
            report["preprocessing_ready"] = True
            prediction = agent.predict(
                {"AMT_CREDIT": 100000, "AMT_INCOME_TOTAL": 150000, "CODE_GENDER": "F"},
                raise_on_missing_model=False,
            )
            report["model_loaded"] = prediction.get("status") == "predicted"
            report["inference_ready"] = prediction.get("status") == "predicted"
            report["observed_status"] = prediction.get("status")
            if prediction.get("error"):
                report["error"] = str(prediction["error"])
        except Exception as exc:
            report["error"] = self._error(exc)
        return report

    def _transaction(self) -> Dict[str, Any]:
        paths = {
            "model": TRANSACTION_MODEL_PATH,
            "scaler": TRANSACTION_SCALER_PATH,
            "config": TRANSACTION_CONFIG_PATH,
            "evaluation": TRANSACTION_EVAL_PATH,
        }
        report: Dict[str, Any] = {
            "artifacts_present": self._artifacts(paths),
            "artifact_ready": all(path.exists() for path in paths.values()),
            "preprocessing_ready": False,
            "model_loaded": False,
            "inference_ready": False,
        }
        try:
            records = SyntheticService().generate_history(seed=17, months=2)["history"]
            agent = TransactionAgent()
            sequence, metadata = agent.prepare_input(records)
            report["preprocessing_ready"] = sequence is not None and metadata.get("sequence_length") == 2
            prediction = agent.predict(records, raise_on_missing_model=False)
            observed = prediction.get("status")
            report["observed_status"] = observed
            if observed == "predicted":
                report["model_loaded"] = True
                report["inference_ready"] = True
            elif observed == "model_unavailable":
                report["error"] = str(prediction.get("model_info", {}).get("error", "Model unavailable"))
        except Exception as exc:
            report["error"] = self._error(exc)
        return report

    def _decision(self) -> Dict[str, Any]:
        paths = decision_artifact_paths()
        report: Dict[str, Any] = {
            "artifacts_present": self._artifacts(paths),
            "artifact_ready": bool(paths["pipeline"].exists()),
            "preprocessing_ready": False,
            "model_loaded": False,
            "inference_ready": False,
        }
        try:
            prediction = DecisionAgent().predict(
                profile_default_probability=0.1,
                transaction_default_probability=None,
                has_transaction_history=False,
                raise_on_missing_model=False,
            )
            report["preprocessing_ready"] = prediction.get("status") != "invalid_input"
            observed = prediction.get("status")
            report["observed_status"] = observed
            if observed == "predicted":
                report["model_loaded"] = True
                report["inference_ready"] = True
            elif observed == "model_unavailable":
                report["error"] = str(prediction.get("error", "Model unavailable"))
        except Exception as exc:
            report["error"] = self._error(exc)
        return report

    @staticmethod
    def llm_status(llm_service: Any, probe: bool = False) -> Dict[str, Any]:
        """Report configuration and, on request, an actual provider reachability probe."""
        configured = bool(getattr(llm_service, "is_configured", False))
        status: Dict[str, Any] = {
            "configured": configured,
            "provider": "ollama" if configured else None,
            "model": getattr(llm_service, "model", None) if configured else None,
            "base_url": getattr(llm_service, "base_url", None) if configured else None,
            "reachability": "not_configured" if not configured else "not_probed",
            "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        if not configured:
            status["message"] = "No explanation provider is configured; deterministic fallback is active."
            return status
        if not probe:
            status["message"] = "Provider is configured; reachability was not probed."
            return status

        base_url = str(getattr(llm_service, "base_url", "")).rstrip("/")
        model = str(getattr(llm_service, "model", ""))
        timeout = min(float(getattr(llm_service, "timeout_seconds", 5.0) or 5.0), 5.0)
        request = urllib.request.Request(f"{base_url}/api/tags", method="GET")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            names = {
                str(item.get("name") or item.get("model") or "")
                for item in body.get("models", [])
                if isinstance(item, dict)
            }
            status["reachability"] = "reachable" if any(model in name for name in names) else "model_missing"
            status["available_models"] = sorted(name for name in names if name)[:20]
            status["message"] = (
                "Provider responded and the configured model is listed."
                if status["reachability"] == "reachable"
                else "Provider responded, but the configured model was not listed."
            )
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, ValueError) as exc:
            status["reachability"] = "unreachable"
            status["message"] = f"Reachability probe failed: {type(exc).__name__}."
        status["checked_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        return status

    @staticmethod
    def public_summary(result: Dict[str, Any], llm_service: Any) -> Dict[str, Any]:
        """Return the frontend's response shape without operational details.

        Public callers see readiness booleans and safe statuses, but never error
        strings, provider/model/base URL, available models, or a live probe.
        """
        public_agents: Dict[str, Any] = {}
        for name, agent in (result.get("agents") or {}).items():
            if not isinstance(agent, dict):
                continue
            public_agent: Dict[str, Any] = {
                "artifacts_present": {
                    str(key): bool(value)
                    for key, value in (agent.get("artifacts_present") or {}).items()
                },
                "artifact_ready": bool(agent.get("artifact_ready")),
                "preprocessing_ready": bool(agent.get("preprocessing_ready")),
                "model_loaded": bool(agent.get("model_loaded")),
                "inference_ready": bool(agent.get("inference_ready")),
            }
            observed = agent.get("observed_status")
            if isinstance(observed, str):
                public_agent["observed_status"] = observed
            public_agents[name] = public_agent

        checked_at = result.get("checked_at")
        return {
            "checked_at": checked_at,
            "method": "public_summary",
            "agents": public_agents,
            "llm": {
                "configured": bool(getattr(llm_service, "is_configured", False)),
                "provider": None,
                "model": None,
                "base_url": None,
                "reachability": "operator_only",
                "message": "Provider details and live probes are available to trusted operators only.",
                "checked_at": checked_at,
            },
        }
