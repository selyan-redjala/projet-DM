"""Regression tests for deterministic synthetic applicant sampling."""

from __future__ import annotations

import pytest

from backend.synthetic import SyntheticService, _QUANTILES, _interpolate

NUMERIC_FEATURES = (
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "DAYS_BIRTH",
)


@pytest.fixture(scope="module")
def synthetic_service() -> SyntheticService:
    return SyntheticService()


def test_same_seed_reproduces_exact_application_and_excludes_target(
    synthetic_service: SyntheticService,
) -> None:
    first = synthetic_service.generate_profile(seed=314159)
    second = synthetic_service.generate_profile(seed=314159)

    assert first["application"] == second["application"]
    assert first["metadata"]["seed"] == second["metadata"]["seed"] == 314159
    assert "TARGET" not in first["application"]
    assert first["metadata"]["target_included"] is False


def test_different_seeds_vary_representative_numeric_features(
    synthetic_service: SyntheticService,
) -> None:
    generated = [synthetic_service.generate_profile(seed=seed) for seed in (42, 43, 44, 45, 46)]

    for feature in NUMERIC_FEATURES:
        values = [result["application"][feature] for result in generated]
        assert len(set(values)) > 1, feature

    for result in generated:
        assert "TARGET" not in result["application"]
        assert result["metadata"]["target_included"] is False


def test_interpolate_bounds_quantiles_to_training_range() -> None:
    record = {f"p{int(q * 100):02d}": float(index) for index, q in enumerate(_QUANTILES)}

    assert _interpolate(record, -1.0) == 0.0
    assert _interpolate(record, 1.5) == 4.0
    assert _interpolate(record, 0.5) == 2.0
