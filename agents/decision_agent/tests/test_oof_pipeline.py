"""Unit tests for Decision Agent OOF fold assignment, checkpointing, validation, and schema."""

from __future__ import annotations

import ast
import builtins
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from agents.decision_agent import (
    META_DATASET_COLUMNS,
    atomic_write_json,
    atomic_write_parquet,
    build_meta_dataset,
    build_padded_transaction_sequences,
    compute_config_fingerprint,
    compute_pipeline_fingerprints,
    create_oof_fold_assignments,
    extract_stage_a_lr_schedule,
    is_step_complete,
    make_stage_b_lr_scheduler_fn,
    record_optimizer_lr,
    resolve_coherent_transaction_artifacts,
    validate_cached_profile_fold,
    validate_cached_transaction_fold,
    validate_meta_dataset,
    validate_monthly_transactions_df,
    validate_oof_fold_assignments,
    verify_stage_b_lr_schedule,
    verify_transaction_artifacts_compatibility,
    write_completion_manifest,
)


def _make_synthetic_population():
    rng = np.random.RandomState(42)
    n_train, n_val, n_test = 100, 20, 20
    all_ids = np.arange(100001, 100001 + n_train + n_val + n_test, dtype=np.int64)
    targets = rng.binomial(1, 0.15, size=len(all_ids)).astype(np.int64)
    targets[:10] = 1
    targets[40:50] = 1
    app_df = pd.DataFrame({"SK_ID_CURR": all_ids, "TARGET": targets})

    profile_train_ids = all_ids[:n_train]
    profile_val_ids = all_ids[n_train : n_train + n_val]
    profile_test_ids = all_ids[n_train + n_val :]

    tx_train_ids = profile_train_ids[:40]
    tx_val_ids = profile_val_ids[:8]
    tx_test_ids = profile_test_ids[:8]
    return app_df, profile_train_ids, profile_val_ids, profile_test_ids, tx_train_ids, tx_val_ids, tx_test_ids


def test_fold_assignment_reproducibility_and_joint_stratification() -> None:
    app_df, p_tr, p_va, p_te, t_tr, _, _ = _make_synthetic_population()
    f1 = create_oof_fold_assignments(app_df, p_tr, t_tr, n_splits=5, random_state=42)
    f2 = create_oof_fold_assignments(app_df, p_tr, t_tr, n_splits=5, random_state=42)
    pd.testing.assert_frame_equal(f1, f2)

    summary = validate_oof_fold_assignments(f1, p_tr, t_tr, val_ids=p_va, test_ids=p_te, n_splits=5)
    assert summary["total_applicants"] == len(p_tr)
    assert summary["total_tx_history"] == len(t_tr)
    assert summary["total_no_history"] == len(p_tr) - len(t_tr)
    assert all(f["n_tx_history"] == 8 for f in summary["folds"])


def test_fold_construction_rejects_duplicate_ids_and_invalid_binary_labels() -> None:
    app_df, p_tr, _, _, t_tr, _, _ = _make_synthetic_population()

    # Duplicate application IDs
    dup_app = pd.concat([app_df, app_df.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate SK_ID_CURR"):
        create_oof_fold_assignments(dup_app, p_tr, t_tr)

    # Duplicate transaction eligible IDs
    dup_tx = np.append(t_tr, t_tr[0])
    with pytest.raises(ValueError, match="tx_train_ids contains duplicate"):
        create_oof_fold_assignments(app_df, p_tr, dup_tx)

    # Non-binary TARGET label
    bad_target_app = app_df.copy()
    bad_target_app.iloc[0, bad_target_app.columns.get_loc("TARGET")] = 2
    with pytest.raises(ValueError, match="binary values"):
        create_oof_fold_assignments(bad_target_app, p_tr, t_tr)


def test_train_val_test_separation_rejects_leakage() -> None:
    app_df, p_tr, p_va, p_te, t_tr, _, _ = _make_synthetic_population()
    fold_df = create_oof_fold_assignments(app_df, p_tr, t_tr, n_splits=5, random_state=42)

    with pytest.raises(ValueError, match="Validation ID leaked"):
        validate_oof_fold_assignments(fold_df, p_tr, t_tr, val_ids=[p_tr[0]], test_ids=p_te)

    with pytest.raises(ValueError, match="Test ID leaked"):
        validate_oof_fold_assignments(fold_df, p_tr, t_tr, val_ids=p_va, test_ids=[p_tr[1]])


def test_manifest_size_checksum_fingerprint_metadata_and_missing_artifacts(tmp_path: Path) -> None:
    parquet_path = tmp_path / "fold_0_oof.parquet"
    json_path = tmp_path / "fold_0_metrics.json"
    extra_path = tmp_path / "extra.json"
    manifest_path = tmp_path / "manifest.json"
    fp = compute_config_fingerprint({"seed": 42, "n_splits": 5})

    df = pd.DataFrame({"SK_ID_CURR": [100001, 100002], "profile_default_probability": [0.2, 0.8]})
    atomic_write_parquet(df, parquet_path)
    atomic_write_json(json_path, {"fold": 0, "n_oof": 2})
    atomic_write_json(extra_path, {"extra": True})

    assert is_step_complete(manifest_path, [parquet_path, json_path], expected_fingerprint=fp) is False

    write_completion_manifest(
        manifest_path, [parquet_path, json_path], fingerprint=fp, metadata={"fold": 0}
    )
    assert (
        is_step_complete(
            manifest_path,
            [parquet_path, json_path],
            expected_fingerprint=fp,
            expected_metadata={"fold": 0},
        )
        is True
    )

    # Metadata fold identity mismatch rejected
    assert (
        is_step_complete(
            manifest_path,
            [parquet_path, json_path],
            expected_fingerprint=fp,
            expected_metadata={"fold": 1},
        )
        is False
    )

    # Unexpected/missing required file set rejected
    assert is_step_complete(manifest_path, [parquet_path, json_path, extra_path], expected_fingerprint=fp) is False
    assert is_step_complete(manifest_path, [parquet_path], expected_fingerprint=fp) is False

    # Fingerprint mismatch rejected
    bad_fp = compute_config_fingerprint({"seed": 99, "n_splits": 5})
    assert is_step_complete(manifest_path, [parquet_path, json_path], expected_fingerprint=bad_fp) is False

    # Same-size checksum mismatch rejected
    original_bytes = json_path.read_bytes()
    modified_bytes = original_bytes.replace(b'"n_oof": 2', b'"n_oof": 9')
    assert len(modified_bytes) == len(original_bytes)
    json_path.write_bytes(modified_bytes)
    assert is_step_complete(manifest_path, [parquet_path, json_path], expected_fingerprint=fp) is False

    # Size mismatch rejected
    json_path.write_bytes(original_bytes)
    atomic_write_json(json_path, {"fold": 0, "n_oof": 2000})
    assert is_step_complete(manifest_path, [parquet_path, json_path], expected_fingerprint=fp) is False


def test_cached_fold_duplicates_ids_and_status_validation() -> None:
    p_df = pd.DataFrame({"SK_ID_CURR": [10, 20], "profile_default_probability": [0.2, 0.4], "fold": [0, 0]})
    validate_cached_profile_fold(p_df, expected_held_out_ids=[10, 20], fold_idx=0)

    dup_p_df = pd.concat([p_df, p_df.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="Null or duplicate SK_ID_CURR"):
        validate_cached_profile_fold(dup_p_df, expected_held_out_ids=[10, 20], fold_idx=0)

    with pytest.raises(ValueError, match="SK_ID_CURR set does not match"):
        validate_cached_profile_fold(p_df, expected_held_out_ids=[10, 30], fold_idx=0)

    with pytest.raises(ValueError, match="fold != 1"):
        validate_cached_profile_fold(p_df, expected_held_out_ids=[10, 20], fold_idx=1)

    t_df = pd.DataFrame(
        {
            "SK_ID_CURR": [10, 20],
            "has_transaction_history": [1, 0],
            "transaction_status": ["predicted", "no_history"],
            "transaction_default_probability": [0.35, np.nan],
            "fold": [0, 0],
        }
    )
    validate_cached_transaction_fold(t_df, expected_held_out_ids=[10, 20], expected_held_out_tx_ids=[10], fold_idx=0)

    dup_t_df = pd.concat([t_df, t_df.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="Null or duplicate SK_ID_CURR"):
        validate_cached_transaction_fold(dup_t_df, [10, 20], [10], fold_idx=0)

    with pytest.raises(ValueError, match="history IDs do not match"):
        validate_cached_transaction_fold(t_df, [10, 20], [20], fold_idx=0)


def test_meta_dataset_integrity_errors() -> None:
    app_df, p_tr, p_va, p_te, t_tr, _, _ = _make_synthetic_population()
    y_tr = app_df.set_index("SK_ID_CURR").loc[p_tr, "TARGET"].to_numpy(dtype=np.int64)

    profile_probs_df = pd.DataFrame({"SK_ID_CURR": p_tr, "profile_default_probability": np.linspace(0.05, 0.95, len(p_tr))})
    tx_probs_df = pd.DataFrame({"SK_ID_CURR": t_tr, "transaction_default_probability": np.linspace(0.10, 0.85, len(t_tr))})

    # Duplicate tx_eligible_ids rejected
    with pytest.raises(ValueError, match="duplicate SK_ID_CURR"):
        build_meta_dataset(p_tr, y_tr, profile_probs_df, tx_probs_df, np.append(t_tr, t_tr[0]))

    # Unexpected Transaction prediction ID rejected
    bad_tx_df = pd.concat(
        [tx_probs_df, pd.DataFrame({"SK_ID_CURR": [999999], "transaction_default_probability": [0.5]})],
        ignore_index=True,
    )
    with pytest.raises(ValueError, match="unexpected SK_ID_CURR"):
        build_meta_dataset(p_tr, y_tr, profile_probs_df, bad_tx_df, t_tr)

    meta_df = build_meta_dataset(p_tr, y_tr, profile_probs_df, tx_probs_df, t_tr)
    assert list(meta_df.columns) == META_DATASET_COLUMNS
    validate_meta_dataset(meta_df, p_tr, t_tr, forbidden_ids=np.concatenate([p_va, p_te]))

    # Invalid transaction_status rejected
    bad_status = meta_df.copy()
    bad_status.loc[bad_status["has_transaction_history"] == 1, "transaction_status"] = "invalid_status"
    with pytest.raises(ValueError, match="Invalid transaction_status"):
        validate_meta_dataset(bad_status, p_tr, t_tr)

    # Missing or out-of-range history probabilities rejected
    bad_nan_hist = meta_df.copy()
    first_hist = bad_nan_hist.index[bad_nan_hist["has_transaction_history"] == 1][0]
    bad_nan_hist.loc[first_hist, "transaction_default_probability"] = np.nan
    with pytest.raises(ValueError, match="Missing transaction_default_probability"):
        validate_meta_dataset(bad_nan_hist, p_tr, t_tr)

    bad_range_hist = meta_df.copy()
    bad_range_hist.loc[first_hist, "transaction_default_probability"] = 1.25
    with pytest.raises(ValueError, match="out of \\[0, 1\\]"):
        validate_meta_dataset(bad_range_hist, p_tr, t_tr)

    # Non-NaN no-history probability rejected
    bad_nohist = meta_df.copy()
    bad_nohist.loc[bad_nohist["has_transaction_history"] == 0, "transaction_default_probability"] = 0.0
    with pytest.raises(ValueError, match="Non-NaN transaction_default_probability"):
        validate_meta_dataset(bad_nohist, p_tr, t_tr)

    # Invalid binary flags rejected
    bad_hist_flag = meta_df.copy()
    bad_hist_flag.iloc[0, bad_hist_flag.columns.get_loc("has_transaction_history")] = 2
    with pytest.raises(ValueError, match="has_transaction_history must contain only 0 and 1"):
        validate_meta_dataset(bad_hist_flag, p_tr, t_tr)

    bad_target = meta_df.copy()
    bad_target.iloc[0, bad_target.columns.get_loc("TARGET")] = -1
    with pytest.raises(ValueError, match="TARGET must contain only 0 and 1"):
        validate_meta_dataset(bad_target, p_tr, t_tr)


def test_monthly_validation_empty_df_and_sequence_builder_checks() -> None:
    feat_cols = ["AMT_BALANCE", "STATUS_Active"]

    # Empty monthly DataFrame rejected
    empty_df = pd.DataFrame(columns=["SK_ID_CURR", "MONTHS_BALANCE"] + feat_cols)
    with pytest.raises(ValueError, match="monthly_df is empty"):
        validate_monthly_transactions_df(empty_df, feat_cols, expected_tx_ids=[101])

    with pytest.raises(ValueError, match="work_df is empty"):
        build_padded_transaction_sequences(empty_df, ordered_ids=[101], feature_columns=feat_cols)

    good_df = pd.DataFrame(
        {
            "SK_ID_CURR": [101, 101, 102],
            "MONTHS_BALANCE": [-1, -2, -1],
            "AMT_BALANCE": [200.0, 100.0, 50.0],
            "STATUS_Active": [1.0, 1.0, 0.0],
        }
    )
    validate_monthly_transactions_df(good_df, feat_cols, expected_tx_ids=[101, 102])

    with pytest.raises(ValueError, match="expected Transaction applicants have no rows"):
        validate_monthly_transactions_df(good_df, feat_cols, expected_tx_ids=[101, 102, 103])

    with pytest.raises(ValueError, match="requested applicants had no monthly records"):
        build_padded_transaction_sequences(good_df, ordered_ids=[101, 103], feature_columns=feat_cols, max_seq_len=4)

    # Chronological sorting + truncation to last 2 timesteps
    long_df = pd.DataFrame(
        {
            "SK_ID_CURR": [101, 101, 101],
            "MONTHS_BALANCE": [-1, -3, -2],
            "AMT_BALANCE": [300.0, 100.0, 200.0],
            "STATUS_Active": [1.0, 1.0, 1.0],
        }
    )
    seq = build_padded_transaction_sequences(long_df, ordered_ids=[101], feature_columns=feat_cols, max_seq_len=2, padding_value=-999.0)
    assert seq.shape == (1, 2, 2)
    assert seq[0, :, 0].tolist() == pytest.approx([200.0, 300.0])


def test_coherent_transaction_artifact_resolution_and_inconsistent_splits(tmp_path: Path) -> None:
    dir_a = tmp_path / "dir_a"
    dir_b = tmp_path / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()

    for name in (
        "transaction_gru_best.keras",
        "transaction_preprocessing_config.json",
        "transaction_robust_scaler.joblib",
    ):
        (dir_a / name).write_bytes(b"stub")

    np.savez(dir_a / "transaction_split_ids.npz", train_ids=[1, 2], val_ids=[3], test_ids=[4])
    np.savez(dir_b / "transaction_split_ids.npz", train_ids=[1, 2], val_ids=[3], test_ids=[4])

    resolved = resolve_coherent_transaction_artifacts([dir_b, dir_a])
    assert resolved["coherent_dir"] == dir_a

    # Inconsistent duplicate split archives must raise ValueError
    np.savez(dir_b / "transaction_split_ids.npz", train_ids=[1, 99], val_ids=[3], test_ids=[4])
    with pytest.raises(ValueError, match="Inconsistent duplicate split archives"):
        resolve_coherent_transaction_artifacts([dir_b, dir_a])

    cfg = {"feature_columns": ["a", "b", "c"], "numerical_features": ["a", "b"], "binary_features": ["c"]}
    verify_transaction_artifacts_compatibility(cfg, SimpleNamespace(n_features_in_=2), SimpleNamespace(input_shape=(None, None, 3)))
    with pytest.raises(ValueError, match="RobustScaler expects"):
        verify_transaction_artifacts_compatibility(cfg, SimpleNamespace(n_features_in_=99), SimpleNamespace(input_shape=(None, None, 3)))


def test_monthly_validation_integrity_and_permitted_imputation_nans() -> None:
    feat_cols = [
        "AMT_BALANCE",
        "AMT_INST_MIN_REGULARITY",
        "CNT_INSTALMENT_MATURE_CUM",
        "STATUS_Active",
    ]
    base_df = pd.DataFrame(
        {
            "SK_ID_CURR": [101, 101, 102],
            "MONTHS_BALANCE": [-2, -1, -1],
            "AMT_BALANCE": [-500.0, 250.0, 0.0],
            "AMT_INST_MIN_REGULARITY": [np.nan, 50.0, np.nan],
            "CNT_INSTALMENT_MATURE_CUM": [1.0, np.nan, 5.0],
            "STATUS_Active": [1, 1, 0],
        }
    )
    # Permits negative monetary balances and legitimate NaNs in imputation_features
    validate_monthly_transactions_df(base_df, feat_cols, expected_tx_ids=[101, 102])
    validate_monthly_transactions_df(
        base_df,
        feat_cols,
        expected_tx_ids=[101, 102],
        imputation_features=["AMT_INST_MIN_REGULARITY", "CNT_INSTALMENT_MATURE_CUM"],
        binary_features=["STATUS_Active"],
    )

    # Unexpected applicant ID rejected
    unexpected_df = pd.concat(
        [
            base_df,
            pd.DataFrame(
                {
                    "SK_ID_CURR": [999],
                    "MONTHS_BALANCE": [-1],
                    "AMT_BALANCE": [10.0],
                    "AMT_INST_MIN_REGULARITY": [0.0],
                    "CNT_INSTALMENT_MATURE_CUM": [1.0],
                    "STATUS_Active": [1],
                }
            ),
        ],
        ignore_index=True,
    )
    with pytest.raises(ValueError, match="unexpected applicants"):
        validate_monthly_transactions_df(unexpected_df, feat_cols, expected_tx_ids=[101, 102])

    # Duplicate (SK_ID_CURR, MONTHS_BALANCE) record rejected
    dup_month_df = pd.concat([base_df, base_df.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate \\(SK_ID_CURR, MONTHS_BALANCE\\)"):
        validate_monthly_transactions_df(dup_month_df, feat_cols, expected_tx_ids=[101, 102])

    # Missing value in non-imputable feature rejected
    bad_null_df = base_df.copy()
    bad_null_df.loc[0, "AMT_BALANCE"] = np.nan
    with pytest.raises(ValueError, match="disallowed missing values"):
        validate_monthly_transactions_df(bad_null_df, feat_cols, expected_tx_ids=[101, 102])

    # Infinite (+/-inf) value rejected even inside imputable feature
    bad_inf_df = base_df.copy()
    bad_inf_df.loc[0, "AMT_INST_MIN_REGULARITY"] = np.inf
    with pytest.raises(ValueError, match="infinite"):
        validate_monthly_transactions_df(bad_inf_df, feat_cols, expected_tx_ids=[101, 102])

    # Non-numeric string value rejected
    bad_str_df = base_df.copy()
    bad_str_df["AMT_BALANCE"] = bad_str_df["AMT_BALANCE"].astype(object)
    bad_str_df.loc[1, "AMT_BALANCE"] = "bad_value"
    with pytest.raises(ValueError, match="non-numeric"):
        validate_monthly_transactions_df(bad_str_df, feat_cols, expected_tx_ids=[101, 102])

    # Invalid binary value rejected
    bad_bin_df = base_df.copy()
    bad_bin_df.loc[0, "STATUS_Active"] = 2
    with pytest.raises(ValueError, match="outside \\{0, 1\\}"):
        validate_monthly_transactions_df(bad_bin_df, feat_cols, expected_tx_ids=[101, 102])

    # Explicit empty imputation_features=[] rejects NaNs in AMT_INST_MIN_REGULARITY
    with pytest.raises(ValueError, match="disallowed missing values"):
        validate_monthly_transactions_df(
            base_df, feat_cols, expected_tx_ids=[101, 102], imputation_features=[]
        )


def _load_notebook_lr_recorder_class():
    """Extract LearningRateRecorder class from notebook AST using a lightweight Callback stub."""
    nb_path = Path(__file__).resolve().parents[1] / "notebooks" / "05_logistic_regression.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    sec7 = next(c for c in nb["cells"] if c.get("id") == "da-sec7-code")
    tree = ast.parse("".join(sec7["source"]))
    cls_node = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "LearningRateRecorder"
    )
    mod = ast.Module(body=[cls_node], type_ignores=[])
    ast.fix_missing_locations(mod)

    class _BaseCallback:
        def __init__(self) -> None:
            self.model = None

    namespace = {
        "tf": SimpleNamespace(
            keras=SimpleNamespace(callbacks=SimpleNamespace(Callback=_BaseCallback))
        ),
        "record_optimizer_lr": record_optimizer_lr,
    }
    exec(compile(mod, str(nb_path), "exec"), namespace)
    return namespace["LearningRateRecorder"]


def test_learning_rate_recorder_epoch_begin_and_stage_b_replay() -> None:
    LRRecorderCls = _load_notebook_lr_recorder_class()
    assert "on_epoch_begin" in LRRecorderCls.__dict__
    assert "on_epoch_end" not in LRRecorderCls.__dict__

    class _ScalarVar:
        def __init__(self, value: float) -> None:
            self.value = float(value)

        def numpy(self) -> float:
            return self.value

    class _MutableOptimizer:
        def __init__(self, lr: float) -> None:
            self._lr = _ScalarVar(lr)

        @property
        def learning_rate(self) -> _ScalarVar:
            return self._lr

        @learning_rate.setter
        def learning_rate(self, value: float) -> None:
            self._lr = _ScalarVar(float(value))

    # Stage A simulation: ReduceLROnPlateau reduces LR at the END of epochs 1 and 3
    stage_a_opt = _MutableOptimizer(0.001)
    stage_a_recorder = LRRecorderCls()
    stage_a_recorder.model = SimpleNamespace(optimizer=stage_a_opt)
    stage_a_recorder.on_train_begin()

    reduce_after_epoch_end = {1: 0.0005, 3: 0.00025}
    val_pr_auc_hist = [0.61, 0.68, 0.74, 0.72, 0.70]
    for epoch_idx in range(len(val_pr_auc_hist)):
        stage_a_recorder.on_epoch_begin(epoch_idx)
        # Simulated end-of-epoch ReduceLROnPlateau changes LR only for NEXT epoch
        if epoch_idx in reduce_after_epoch_end:
            stage_a_opt.learning_rate = reduce_after_epoch_end[epoch_idx]

    # Epoch-start rates must reflect what actually trained epochs 0..4
    assert stage_a_recorder.epoch_lrs == pytest.approx([0.001, 0.001, 0.0005, 0.0005, 0.00025])

    selected_epochs, stage_a_schedule = extract_stage_a_lr_schedule(
        stage_a_recorder.epoch_lrs, val_pr_auc_hist
    )
    assert selected_epochs == 3
    assert stage_a_schedule == pytest.approx([0.001, 0.001, 0.0005])

    # Non-contiguous epoch index rejected
    bad_rec = LRRecorderCls()
    bad_rec.model = SimpleNamespace(optimizer=stage_a_opt)
    with pytest.raises(ValueError, match="contiguous epoch index"):
        bad_rec.on_epoch_begin(1)

    # Stage B simulation: LearningRateScheduler updates optimizer before LearningRateRecorder.on_epoch_begin
    sched_fn = make_stage_b_lr_scheduler_fn(stage_a_schedule)
    stage_b_opt = _MutableOptimizer(0.001)
    stage_b_recorder = LRRecorderCls()
    stage_b_recorder.model = SimpleNamespace(optimizer=stage_b_opt)
    stage_b_recorder.on_train_begin()

    for epoch_idx in range(selected_epochs):
        current_lr = float(stage_b_opt.learning_rate.numpy())
        stage_b_opt.learning_rate = sched_fn(epoch_idx, current_lr)
        stage_b_recorder.on_epoch_begin(epoch_idx)

    verify_stage_b_lr_schedule(stage_b_recorder.epoch_lrs, stage_a_schedule)

    # Mismatch / truncation / empty schedule detection
    with pytest.raises(ValueError, match="learning-rate schedule mismatch"):
        verify_stage_b_lr_schedule([0.001, 0.001, 0.001], stage_a_schedule)
    with pytest.raises(ValueError, match="epoch count mismatch"):
        verify_stage_b_lr_schedule([0.001, 0.001], stage_a_schedule)
    with pytest.raises(ValueError, match="cannot be empty"):
        verify_stage_b_lr_schedule([], [])
    with pytest.raises(ValueError, match="out of bounds"):
        sched_fn(selected_epochs, 0.0005)


def test_fingerprint_invalidation_completeness() -> None:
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
    base_sha = {k: hashlib.sha256(k.encode()).hexdigest() for k in keys}
    rf_cfg = {"n_estimators": 100, "max_depth": 12}
    base_fps = compute_pipeline_fingerprints(base_sha, rf_cfg)

    expected_invalidations = {
        "application_train_csv": {"split", "profile_oof", "tx_oof", "final_upstream", "meta_datasets"},
        "profile_split_ids_npz": {"split", "profile_oof", "tx_oof", "final_upstream", "meta_datasets"},
        "tx_split_ids_npz": {"split", "profile_oof", "tx_oof", "final_upstream", "meta_datasets"},
        "credit_card_monthly_parquet": {"tx_oof", "final_upstream", "meta_datasets"},
        "profile_model_config_json": {"profile_oof", "final_upstream", "meta_datasets"},
        "profile_preprocessing_summary_json": {"profile_oof", "final_upstream", "meta_datasets"},
        "profile_preprocessor_joblib": {"final_upstream", "meta_datasets"},
        "profile_random_forest_joblib": {"final_upstream", "meta_datasets"},
        "tx_preprocessing_config_json": {"tx_oof", "final_upstream", "meta_datasets"},
        "tx_robust_scaler_joblib": {"final_upstream", "meta_datasets"},
        "tx_gru_best_keras": {"final_upstream", "meta_datasets"},
    }
    for key, must_invalidate in expected_invalidations.items():
        mutated = dict(base_sha)
        mutated[key] = hashlib.sha256(f"{key}_v2".encode()).hexdigest()
        new_fps = compute_pipeline_fingerprints(mutated, rf_cfg)
        actually_changed = {stage for stage in base_fps if new_fps[stage] != base_fps[stage]}
        assert actually_changed == must_invalidate, f"{key}: {actually_changed} != {must_invalidate}"

    # Empty SHA string rejected
    empty_sha = dict(base_sha, tx_gru_best_keras="  ")
    with pytest.raises(ValueError, match="Empty or non-string"):
        compute_pipeline_fingerprints(empty_sha, rf_cfg)


def test_notebook_imports_ast_and_single_pass_hashing() -> None:
    nb_path = Path(__file__).resolve().parents[1] / "notebooks" / "05_logistic_regression.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))

    defined = set(dir(builtins)) | {"display", "get_ipython"}
    imported_from_oof: set[str] = set()
    compute_sha_args: list[str] = []

    class _ScopeChecker(ast.NodeVisitor):
        def __init__(self) -> None:
            self.scopes = [defined]
            self.missing: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self.scopes[-1].add(node.name)
            local = set(self.scopes[-1])
            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                local.add(a.arg)
            if node.args.vararg:
                local.add(node.args.vararg.arg)
            if node.args.kwarg:
                local.add(node.args.kwarg.arg)
            self.scopes.append(local)
            for s in node.body:
                self.visit(s)
            self.scopes.pop()

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            self.scopes[-1].add(node.name)
            local = set(self.scopes[-1])
            self.scopes.append(local)
            for s in node.body:
                self.visit(s)
            self.scopes.pop()

        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                self.scopes[-1].add(alias.asname or alias.name.split(".")[0])

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            for alias in node.names:
                name = alias.asname or alias.name
                self.scopes[-1].add(name)
                if node.module == "agents.decision_agent.oof_pipeline":
                    imported_from_oof.add(name)

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            if node.name:
                self.scopes[-1].add(node.name)
            self.generic_visit(node)

        def _visit_comp(self, node: ast.AST, generators: list[ast.comprehension], elts: list[ast.AST]) -> None:
            local = set(self.scopes[-1])
            self.scopes.append(local)
            for gen in generators:
                self.visit(gen.iter)
                self._bind(gen.target, local)
                for cond in gen.ifs:
                    self.visit(cond)
            for elt in elts:
                self.visit(elt)
            self.scopes.pop()

        def _bind(self, target: ast.AST, scope_set: set[str]) -> None:
            if isinstance(target, ast.Name):
                scope_set.add(target.id)
            elif isinstance(target, (ast.Tuple, ast.List)):
                for elt in target.elts:
                    self._bind(elt, scope_set)

        def visit_ListComp(self, node: ast.ListComp) -> None:
            self._visit_comp(node, node.generators, [node.elt])

        def visit_SetComp(self, node: ast.SetComp) -> None:
            self._visit_comp(node, node.generators, [node.elt])

        def visit_GeneratorExp(self, node: ast.GeneratorExp) -> None:
            self._visit_comp(node, node.generators, [node.elt])

        def visit_DictComp(self, node: ast.DictComp) -> None:
            self._visit_comp(node, node.generators, [node.key, node.value])

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name) and node.func.id == "compute_sha256" and node.args:
                if isinstance(node.args[0], ast.Name):
                    compute_sha_args.append(node.args[0].id)
            self.generic_visit(node)

        def visit_Name(self, node: ast.Name) -> None:
            if isinstance(node.ctx, ast.Store):
                self.scopes[-1].add(node.id)
            elif isinstance(node.ctx, ast.Load):
                if not any(node.id in s for s in reversed(self.scopes)):
                    self.missing.append(node.id)

    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        # Execution counts and saved outputs are intentionally preserved from the
        # original notebook and from the user's Colab runs. Only source structure
        # is validated here; output state must not be rewritten by the platform.
        src = "".join(cell["source"])
        tree = ast.parse(src)
        checker = _ScopeChecker()
        checker.visit(tree)
        assert not checker.missing, f"Cell {cell.get('id')} has undefined symbols: {checker.missing}"

    required_imported = {
        "compute_pipeline_fingerprints",
        "record_optimizer_lr",
        "extract_stage_a_lr_schedule",
        "make_stage_b_lr_scheduler_fn",
        "verify_stage_b_lr_schedule",
    }
    assert required_imported.issubset(imported_from_oof)
    # Section 14 adds a second integrity pass over the frozen meta-datasets, so
    # the notebook now hashes 12 distinct inputs exactly once each.
    assert len(compute_sha_args) == len(set(compute_sha_args)) == 12

