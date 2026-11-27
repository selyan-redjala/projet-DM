"""Focused tests for Decision Agent artifact-root resolution."""

from __future__ import annotations

import json

import pytest

from agents.decision_agent import config as decision_config
from agents.decision_agent.agent import DecisionAgent
from src.common.config import DECISION_MODEL_DIR

EXPECTED_FILENAMES = {
    "pipeline": "decision_agent_pipeline.joblib",
    "config": "decision_agent_config.json",
    "preprocessing_summary": "decision_preprocessing_summary.json",
    "validation_metrics": "decision_validation_metrics.json",
    "test_metrics": "decision_test_metrics.json",
    "model_selection": "decision_model_selection_results.json",
    "split_summary": "decision_split_summary.json",
    "report": "decision_evaluation_report.json",
}


def test_default_paths_are_repository_relative(monkeypatch: pytest.MonkeyPatch) -> None:
    """With no override, every path stays under the repository default."""
    monkeypatch.delenv(decision_config.ARTIFACT_ROOT_ENV_VAR, raising=False)

    assert decision_config.DEFAULT_MODEL_DIR == DECISION_MODEL_DIR
    assert decision_config.resolve_model_dir() == DECISION_MODEL_DIR

    paths = decision_config.decision_artifact_paths()
    assert paths["model_dir"] == DECISION_MODEL_DIR
    for key, filename in EXPECTED_FILENAMES.items():
        assert paths[key] == DECISION_MODEL_DIR / filename

    agent = DecisionAgent()
    assert agent.model.pipeline_path == (
        DECISION_MODEL_DIR / EXPECTED_FILENAMES["pipeline"]
    )
    assert agent.config_path == DECISION_MODEL_DIR / EXPECTED_FILENAMES["config"]
    assert agent.validation_metrics_path == (
        DECISION_MODEL_DIR / EXPECTED_FILENAMES["validation_metrics"]
    )
    assert agent.test_metrics_path == (
        DECISION_MODEL_DIR / EXPECTED_FILENAMES["test_metrics"]
    )


def test_explicit_project_root_and_model_dir(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An explicit root resolves every artifact under one directory."""
    monkeypatch.delenv(decision_config.ARTIFACT_ROOT_ENV_VAR, raising=False)
    expected = tmp_path / "models" / "decision_agent"

    assert decision_config.resolve_model_dir(tmp_path) == expected

    paths = decision_config.decision_artifact_paths(tmp_path)
    assert paths["model_dir"] == expected
    for key, filename in EXPECTED_FILENAMES.items():
        assert paths[key] == expected / filename

    agent = DecisionAgent(model_dir=tmp_path)
    assert agent.model.pipeline_path == expected / EXPECTED_FILENAMES["pipeline"]
    assert agent.config_path == expected / EXPECTED_FILENAMES["config"]
    assert agent.validation_metrics_path == (
        expected / EXPECTED_FILENAMES["validation_metrics"]
    )
    assert agent.test_metrics_path == expected / EXPECTED_FILENAMES["test_metrics"]


def test_environment_variable_root(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The environment variable selects the persistent project root."""
    monkeypatch.setenv(decision_config.ARTIFACT_ROOT_ENV_VAR, str(tmp_path))
    expected = tmp_path / "models" / "decision_agent"

    assert decision_config.resolve_model_dir() == expected

    agent = DecisionAgent()
    assert agent.model.pipeline_path == expected / EXPECTED_FILENAMES["pipeline"]
    assert agent.config_path == expected / EXPECTED_FILENAMES["config"]
    assert agent.validation_metrics_path == (
        expected / EXPECTED_FILENAMES["validation_metrics"]
    )
    assert agent.test_metrics_path == expected / EXPECTED_FILENAMES["test_metrics"]


def test_env_change_after_import_before_construction(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Changing the env var after import works without reloading modules."""
    monkeypatch.delenv(decision_config.ARTIFACT_ROOT_ENV_VAR, raising=False)

    default_agent = DecisionAgent()
    default_pipeline = DECISION_MODEL_DIR / EXPECTED_FILENAMES["pipeline"]
    assert default_agent.model.pipeline_path == default_pipeline

    # No importlib.reload of decision_config or agent: construction re-resolves.
    monkeypatch.setenv(decision_config.ARTIFACT_ROOT_ENV_VAR, str(tmp_path))
    expected = tmp_path / "models" / "decision_agent"

    configured_agent = DecisionAgent()
    assert configured_agent.model.pipeline_path == (
        expected / EXPECTED_FILENAMES["pipeline"]
    )
    assert configured_agent.config_path == expected / EXPECTED_FILENAMES["config"]
    assert configured_agent.validation_metrics_path == (
        expected / EXPECTED_FILENAMES["validation_metrics"]
    )
    assert configured_agent.test_metrics_path == (
        expected / EXPECTED_FILENAMES["test_metrics"]
    )

    # The earlier instance keeps the paths it was constructed with.
    assert default_agent.model.pipeline_path == default_pipeline


def test_single_artifact_override_does_not_change_others(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each explicit path overrides only its own artifact."""
    env_root = tmp_path / "env_root"
    monkeypatch.setenv(decision_config.ARTIFACT_ROOT_ENV_VAR, str(env_root))
    model_dir = env_root / "models" / "decision_agent"
    custom_dir = tmp_path / "custom"
    custom_dir.mkdir()

    pipeline_agent = DecisionAgent(pipeline_path=custom_dir / "pipeline.joblib")
    assert pipeline_agent.model.pipeline_path == custom_dir / "pipeline.joblib"
    assert pipeline_agent.config_path == model_dir / EXPECTED_FILENAMES["config"]
    assert pipeline_agent.validation_metrics_path == (
        model_dir / EXPECTED_FILENAMES["validation_metrics"]
    )
    assert pipeline_agent.test_metrics_path == (
        model_dir / EXPECTED_FILENAMES["test_metrics"]
    )

    config_agent = DecisionAgent(config_path=custom_dir / "config.json")
    assert config_agent.config_path == custom_dir / "config.json"
    assert config_agent.model.pipeline_path == model_dir / EXPECTED_FILENAMES["pipeline"]
    assert config_agent.validation_metrics_path == (
        model_dir / EXPECTED_FILENAMES["validation_metrics"]
    )
    assert config_agent.test_metrics_path == (
        model_dir / EXPECTED_FILENAMES["test_metrics"]
    )

    validation_agent = DecisionAgent(
        validation_metrics_path=custom_dir / "validation.json"
    )
    assert validation_agent.validation_metrics_path == custom_dir / "validation.json"
    assert validation_agent.model.pipeline_path == (
        model_dir / EXPECTED_FILENAMES["pipeline"]
    )
    assert validation_agent.config_path == model_dir / EXPECTED_FILENAMES["config"]
    assert validation_agent.test_metrics_path == (
        model_dir / EXPECTED_FILENAMES["test_metrics"]
    )

    test_agent = DecisionAgent(test_metrics_path=custom_dir / "test.json")
    assert test_agent.test_metrics_path == custom_dir / "test.json"
    assert test_agent.model.pipeline_path == model_dir / EXPECTED_FILENAMES["pipeline"]
    assert test_agent.config_path == model_dir / EXPECTED_FILENAMES["config"]
    assert test_agent.validation_metrics_path == (
        model_dir / EXPECTED_FILENAMES["validation_metrics"]
    )


def test_all_artifact_paths_share_resolved_root(tmp_path) -> None:
    """Every artifact path has the same parent and the expected filename."""
    paths = decision_config.decision_artifact_paths(tmp_path)
    root = paths.pop("model_dir")

    assert root == tmp_path / "models" / "decision_agent"
    assert set(paths) == set(EXPECTED_FILENAMES)
    assert {path.parent for path in paths.values()} == {root}
    for key, filename in EXPECTED_FILENAMES.items():
        assert paths[key].name == filename


def test_threshold_loaded_from_resolved_root(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The selected threshold is read from the configured artifact root."""
    monkeypatch.setenv(decision_config.ARTIFACT_ROOT_ENV_VAR, str(tmp_path))
    model_dir = tmp_path / "models" / "decision_agent"
    model_dir.mkdir(parents=True)
    (model_dir / EXPECTED_FILENAMES["config"]).write_text(
        json.dumps({"selected_threshold": 0.123}),
        encoding="utf-8",
    )

    agent = DecisionAgent()

    assert agent.threshold == pytest.approx(0.123)
