"""Unit tests for LR-schedule helpers and compute_pipeline_fingerprints."""

from __future__ import annotations

import hashlib
from types import SimpleNamespace

import numpy as np
import pytest

from agents.decision_agent import (
    compute_pipeline_fingerprints,
    extract_stage_a_lr_schedule,
    make_stage_b_lr_scheduler_fn,
    record_optimizer_lr,
    verify_stage_b_lr_schedule,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_RF_HYPERPARAMS = {"n_estimators": 500, "max_depth": 15, "min_samples_leaf": 20}


def _make_source_sha256(override: dict | None = None) -> dict:
    """Return a minimal valid SOURCE_SHA256 dict with 11 required keys."""
    keys = [
        "application_train_csv",
        "credit_card_monthly_parquet",
        "profile_split_ids_npz",
        "tx_split_ids_npz",
        "profile_model_config_json",
        "profile_preprocessing_summary_json",
        "profile_preprocessor_joblib",
        "profile_random_forest_joblib",
        "tx_preprocessing_config_json",
        "tx_robust_scaler_joblib",
        "tx_gru_best_keras",
    ]
    base = {k: hashlib.sha256(k.encode()).hexdigest() for k in keys}
    if override:
        base.update(override)
    return base


# ---------------------------------------------------------------------------
# record_optimizer_lr
# ---------------------------------------------------------------------------

class _MockOptimizerWithLrAttr:
    """Keras-like optimizer with a .lr attribute that has a .numpy() method."""

    def __init__(self, lr_value: float):
        self.lr = SimpleNamespace(numpy=lambda: lr_value)


class _MockOptimizerWithLearningRate:
    """Keras-like optimizer with a .learning_rate attribute."""

    def __init__(self, lr_value: float):
        self.learning_rate = SimpleNamespace(numpy=lambda: lr_value)


def test_record_optimizer_lr_valid_via_lr_attr() -> None:
    opt = _MockOptimizerWithLrAttr(0.001)
    result = record_optimizer_lr(opt, epoch=0)
    assert result == pytest.approx(0.001)


def test_record_optimizer_lr_valid_via_learning_rate_attr() -> None:
    opt = _MockOptimizerWithLearningRate(1e-4)
    result = record_optimizer_lr(opt, epoch=3)
    assert result == pytest.approx(1e-4)


def test_record_optimizer_lr_negative_raises() -> None:
    opt = _MockOptimizerWithLrAttr(-0.001)
    with pytest.raises(ValueError, match="[Ii]nvalid"):
        record_optimizer_lr(opt, epoch=0)


def test_record_optimizer_lr_zero_raises() -> None:
    opt = _MockOptimizerWithLrAttr(0.0)
    with pytest.raises(ValueError, match="[Ii]nvalid"):
        record_optimizer_lr(opt, epoch=0)


def test_record_optimizer_lr_nan_raises() -> None:
    opt = _MockOptimizerWithLrAttr(float("nan"))
    with pytest.raises(ValueError, match="[Ii]nvalid"):
        record_optimizer_lr(opt, epoch=0)


def test_record_optimizer_lr_inf_raises() -> None:
    opt = _MockOptimizerWithLrAttr(float("inf"))
    with pytest.raises(ValueError, match="[Ii]nvalid"):
        record_optimizer_lr(opt, epoch=0)


def test_record_optimizer_lr_missing_attribute_raises() -> None:
    # An object with no lr or learning_rate attribute
    with pytest.raises((ValueError, AttributeError)):
        record_optimizer_lr(SimpleNamespace(), epoch=0)


# ---------------------------------------------------------------------------
# extract_stage_a_lr_schedule
# ---------------------------------------------------------------------------

def test_extract_stage_a_lr_schedule_normal() -> None:
    recorded_lrs = [0.001, 0.0005, 0.0005, 0.0001, 0.0001]
    # Best val PR-AUC at epoch index 2 (value 0.75)
    val_pr_auc = [0.60, 0.70, 0.75, 0.73, 0.72]
    selected_epochs, schedule = extract_stage_a_lr_schedule(recorded_lrs, val_pr_auc)
    # np.argmax picks index 2 → selected_epochs = 3
    assert selected_epochs == 3
    assert len(schedule) == 3
    assert schedule == pytest.approx([0.001, 0.0005, 0.0005])


def test_extract_stage_a_lr_schedule_selects_first_on_tie() -> None:
    # np.argmax returns the FIRST occurrence of the max
    recorded_lrs = [0.001, 0.0005, 0.0005, 0.0001]
    val_pr_auc = [0.80, 0.70, 0.80, 0.80]  # Tie at 0.80 — first occurrence is idx 0
    selected_epochs, schedule = extract_stage_a_lr_schedule(recorded_lrs, val_pr_auc)
    assert selected_epochs == 1
    assert schedule == pytest.approx([0.001])


def test_extract_stage_a_lr_schedule_single_epoch() -> None:
    selected_epochs, schedule = extract_stage_a_lr_schedule([0.001], [0.72])
    assert selected_epochs == 1
    assert schedule == pytest.approx([0.001])


def test_extract_stage_a_lr_schedule_empty_val_history_raises() -> None:
    with pytest.raises(ValueError, match="[Ee]mpty"):
        extract_stage_a_lr_schedule([], [])


def test_extract_stage_a_lr_schedule_mismatched_count_raises() -> None:
    with pytest.raises(ValueError, match="[Mm]ismatch|[Cc]ount|[Ll]ength|mismatch"):
        extract_stage_a_lr_schedule([0.001, 0.0005], [0.60, 0.70, 0.75])


def test_extract_stage_a_lr_schedule_non_finite_score_raises() -> None:
    with pytest.raises(ValueError, match="[Ff]inite|[Nn]aN|[Ii]nf|non-finite"):
        extract_stage_a_lr_schedule([0.001, 0.0005], [0.60, float("nan")])


# ---------------------------------------------------------------------------
# make_stage_b_lr_scheduler_fn
# ---------------------------------------------------------------------------

def test_make_stage_b_lr_scheduler_fn_correct_lookup() -> None:
    schedule = [0.001, 0.0005, 0.0003]
    scheduler_fn = make_stage_b_lr_scheduler_fn(schedule)
    for i, expected_lr in enumerate(schedule):
        assert scheduler_fn(i, 0.0) == pytest.approx(expected_lr)


def test_make_stage_b_lr_scheduler_fn_ignores_current_lr_arg() -> None:
    schedule = [0.001, 0.0005]
    fn = make_stage_b_lr_scheduler_fn(schedule)
    # The second arg (current_lr) is irrelevant — the schedule takes precedence
    assert fn(0, 999.0) == pytest.approx(0.001)
    assert fn(1, 0.0) == pytest.approx(0.0005)


def test_make_stage_b_lr_scheduler_fn_out_of_bounds_raises() -> None:
    fn = make_stage_b_lr_scheduler_fn([0.001, 0.0005])
    with pytest.raises(ValueError, match="[Oo]ut.of.bounds|[Ee]poch|[Ii]ndex"):
        fn(2, 0.0)


def test_make_stage_b_lr_scheduler_fn_negative_epoch_raises() -> None:
    fn = make_stage_b_lr_scheduler_fn([0.001, 0.0005])
    with pytest.raises(ValueError, match="[Oo]ut.of.bounds|[Ee]poch|[Ii]ndex|[Nn]egative"):
        fn(-1, 0.0)


def test_make_stage_b_lr_scheduler_fn_empty_schedule_raises() -> None:
    with pytest.raises(ValueError, match="[Ee]mpty|non-empty"):
        make_stage_b_lr_scheduler_fn([])


# ---------------------------------------------------------------------------
# verify_stage_b_lr_schedule
# ---------------------------------------------------------------------------

def test_verify_stage_b_lr_schedule_matching_passes() -> None:
    schedule = [0.001, 0.0005, 0.0003]
    # Must not raise
    verify_stage_b_lr_schedule(list(schedule), list(schedule))


def test_verify_stage_b_lr_schedule_within_rtol_passes() -> None:
    expected = [0.001, 0.0005]
    applied = [0.001 * (1 + 1e-6), 0.0005 * (1 - 1e-6)]
    verify_stage_b_lr_schedule(applied, expected, rtol=1e-5)


def test_verify_stage_b_lr_schedule_count_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="[Cc]ount|[Ll]ength|[Mm]ismatch"):
        verify_stage_b_lr_schedule([0.001, 0.0005], [0.001])


def test_verify_stage_b_lr_schedule_value_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="[Mm]ismatch|[Cc]lose|[Dd]iffer"):
        verify_stage_b_lr_schedule([0.001, 0.0010], [0.001, 0.0005])


# ---------------------------------------------------------------------------
# compute_pipeline_fingerprints
# ---------------------------------------------------------------------------

def test_compute_pipeline_fingerprints_produces_five_keys() -> None:
    fps = compute_pipeline_fingerprints(_make_source_sha256(), _RF_HYPERPARAMS)
    assert set(fps.keys()) == {"split", "profile_oof", "tx_oof", "final_upstream", "meta_datasets"}


def test_compute_pipeline_fingerprints_deterministic() -> None:
    source_sha = _make_source_sha256()
    fps1 = compute_pipeline_fingerprints(source_sha, _RF_HYPERPARAMS)
    fps2 = compute_pipeline_fingerprints(source_sha, _RF_HYPERPARAMS)
    assert fps1 == fps2


def test_compute_pipeline_fingerprints_all_non_empty_strings() -> None:
    fps = compute_pipeline_fingerprints(_make_source_sha256(), _RF_HYPERPARAMS)
    for key, value in fps.items():
        assert isinstance(value, str) and len(value) > 0, f"{key} fingerprint is empty"


def test_compute_pipeline_fingerprints_changing_one_source_propagates() -> None:
    base_sha = _make_source_sha256()
    fps_base = compute_pipeline_fingerprints(base_sha, _RF_HYPERPARAMS)

    # Change application_train_csv — it feeds split, which feeds all downstream fingerprints
    alt_sha = _make_source_sha256({"application_train_csv": "deadbeef" * 8})
    fps_alt = compute_pipeline_fingerprints(alt_sha, _RF_HYPERPARAMS)

    # meta_datasets depends on everything — must change
    assert fps_base["meta_datasets"] != fps_alt["meta_datasets"]


def test_compute_pipeline_fingerprints_split_depends_on_split_files() -> None:
    base = _make_source_sha256()
    alt = _make_source_sha256({"profile_split_ids_npz": "changed" * 8})
    fps_base = compute_pipeline_fingerprints(base, _RF_HYPERPARAMS)
    fps_alt = compute_pipeline_fingerprints(alt, _RF_HYPERPARAMS)
    assert fps_base["split"] != fps_alt["split"]


def test_compute_pipeline_fingerprints_missing_key_raises() -> None:
    source_sha = _make_source_sha256()
    del source_sha["application_train_csv"]
    with pytest.raises(ValueError, match="[Mm]issing|[Rr]equired"):
        compute_pipeline_fingerprints(source_sha, _RF_HYPERPARAMS)


def test_compute_pipeline_fingerprints_missing_multiple_keys_raises() -> None:
    source_sha = _make_source_sha256()
    del source_sha["tx_gru_best_keras"]
    del source_sha["profile_random_forest_joblib"]
    with pytest.raises(ValueError, match="[Mm]issing|[Rr]equired"):
        compute_pipeline_fingerprints(source_sha, _RF_HYPERPARAMS)
