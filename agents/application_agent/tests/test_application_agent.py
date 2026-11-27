"""Unit tests for deterministic application validation."""

from __future__ import annotations

import pytest

from agents.application_agent import ApplicationAgent


@pytest.fixture
def valid_record() -> dict:
    return {
        "SK_ID_CURR": 100007,
        "AMT_INCOME_TOTAL": 180000.0,
        "AMT_CREDIT": 450000.0,
        "AMT_ANNUITY": 24000.0,
        "CODE_GENDER": "F",
        "NAME_CONTRACT_TYPE": "Cash loans",
        "DAYS_BIRTH": -18000,
        "DAYS_EMPLOYED": -3000,
        "EXT_SOURCE_1": "0.42",
    }


def test_valid_record_is_normalised(valid_record: dict) -> None:
    result = ApplicationAgent().validate(valid_record)

    assert result["status"] in {"valid", "valid_with_warnings"}
    assert result["applicant_id"] == 100007
    assert result["validated_profile_features"]["EXT_SOURCE_1"] == 0.42
    assert result["validated_profile_features"]["CODE_GENDER"] == "F"
    assert result["validation_errors"] == []
    assert "TARGET" not in result["validated_profile_features"]


def test_target_is_rejected_as_input(valid_record: dict) -> None:
    valid_record["TARGET"] = 1

    result = ApplicationAgent().validate(valid_record)

    assert result["status"] == "invalid"
    assert any("TARGET" in error for error in result["validation_errors"])
    assert "TARGET" not in result["validated_profile_features"]


def test_missing_required_fields_are_audited(valid_record: dict) -> None:
    valid_record.pop("AMT_CREDIT")
    valid_record.pop("DAYS_BIRTH")

    result = ApplicationAgent().validate(valid_record)

    assert result["status"] == "invalid"
    assert "AMT_CREDIT" in result["missing_fields"]
    assert "DAYS_BIRTH" in result["missing_fields"]


def test_days_employed_sentinel_produces_warning(valid_record: dict) -> None:
    valid_record["DAYS_EMPLOYED"] = 365243

    result = ApplicationAgent().validate(valid_record)

    assert result["status"] == "valid_with_warnings"
    assert any("sentinel" in warning.lower() for warning in result["warnings"])


def test_implausible_age_is_rejected(valid_record: dict) -> None:
    valid_record["DAYS_BIRTH"] = -100

    result = ApplicationAgent().validate(valid_record)

    assert result["status"] == "invalid"
    assert any("age" in error.lower() for error in result["validation_errors"])


def test_non_mapping_input_is_invalid() -> None:
    result = ApplicationAgent().validate(None)  # type: ignore[arg-type]

    assert result["status"] == "invalid"
    assert result["validation_errors"]
