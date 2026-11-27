"""Reusable Out-of-Fold (OOF) pipeline utilities for the Decision Agent.

Provides leakage-free fold assignment, deterministic config/data fingerprinting,
SHA-256 atomic persistence, checkpoint/resume verification, coherent upstream
artifact resolution, monthly sequence validation, memory preflight estimates,
and meta-dataset schema construction/validation aligned by ``SK_ID_CURR``.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

META_DATASET_COLUMNS: List[str] = [
    "SK_ID_CURR",
    "profile_default_probability",
    "transaction_default_probability",
    "has_transaction_history",
    "transaction_status",
    "TARGET",
]

DEFAULT_TX_IMPUTATION_FEATURES: Tuple[str, ...] = (
    "AMT_INST_MIN_REGULARITY",
    "CNT_INSTALMENT_MATURE_CUM",
)

DEFAULT_TX_BINARY_FEATURES: Tuple[str, ...] = (
    "AMT_INST_MIN_REGULARITY_MISSING",
    "CNT_INSTALMENT_MATURE_CUM_MISSING",
    "STATUS_Active",
    "STATUS_Approved",
    "STATUS_Completed",
    "STATUS_Demand",
    "STATUS_Refused",
    "STATUS_Sent proposal",
    "STATUS_Signed",
)


def compute_sha256(file_path: Path | str, chunk_size: int = 1024 * 1024) -> str:
    """Compute the hex SHA-256 checksum of a file."""
    hasher = hashlib.sha256()
    with Path(file_path).open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_config_fingerprint(payload: Any) -> str:
    """Compute a deterministic SHA-256 fingerprint for JSON-serializable configs/IDs."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_pipeline_fingerprints(
    source_sha256: Dict[str, str],
    rf_hyperparameters: Dict[str, Any],
    random_state: int = 42,
    n_splits: int = 5,
    tx_max_seq_len: int = 96,
    tx_padding_value: float = -999.0,
) -> Dict[str, str]:
    """Compute deterministic stage fingerprints from source-data and artifact SHA-256 checksums."""
    required_keys = {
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
    }
    missing = sorted(required_keys - set(source_sha256.keys()))
    if missing:
        raise ValueError(f"Missing required source SHA-256 entries: {missing}")
    empty = sorted(
        k
        for k in required_keys
        if not isinstance(source_sha256[k], str) or not source_sha256[k].strip()
    )
    if empty:
        raise ValueError(f"Empty or non-string source SHA-256 entries: {empty}")

    split_fp = compute_config_fingerprint(
        {
            "random_state": int(random_state),
            "n_splits": int(n_splits),
            "application_train_sha256": source_sha256["application_train_csv"],
            "profile_split_sha256": source_sha256["profile_split_ids_npz"],
            "tx_split_sha256": source_sha256["tx_split_ids_npz"],
        }
    )
    profile_oof_fp = compute_config_fingerprint(
        {
            "split_fingerprint": split_fp,
            "profile_model_config_sha256": source_sha256["profile_model_config_json"],
            "profile_preproc_summary_sha256": source_sha256["profile_preprocessing_summary_json"],
            "rf_hyperparameters": rf_hyperparameters,
        }
    )
    tx_oof_fp = compute_config_fingerprint(
        {
            "split_fingerprint": split_fp,
            "monthly_parquet_sha256": source_sha256["credit_card_monthly_parquet"],
            "tx_preprocessing_config_sha256": source_sha256["tx_preprocessing_config_json"],
            "max_seq_len": int(tx_max_seq_len),
            "padding_value": float(tx_padding_value),
            "gru_units": 64,
            "learning_rate": 0.001,
            "lr_recording_mode": "on_epoch_begin",
        }
    )
    final_upstream_fp = compute_config_fingerprint(
        {
            "split_fingerprint": split_fp,
            "monthly_parquet_sha256": source_sha256["credit_card_monthly_parquet"],
            "profile_model_config_sha256": source_sha256["profile_model_config_json"],
            "profile_preproc_summary_sha256": source_sha256["profile_preprocessing_summary_json"],
            "profile_model_sha256": source_sha256["profile_random_forest_joblib"],
            "profile_preproc_sha256": source_sha256["profile_preprocessor_joblib"],
            "tx_config_sha256": source_sha256["tx_preprocessing_config_json"],
            "tx_model_sha256": source_sha256["tx_gru_best_keras"],
            "tx_scaler_sha256": source_sha256["tx_robust_scaler_joblib"],
            "tx_max_seq_len": int(tx_max_seq_len),
            "tx_padding_value": float(tx_padding_value),
        }
    )
    meta_fp = compute_config_fingerprint(
        {
            "split": split_fp,
            "profile_oof": profile_oof_fp,
            "tx_oof": tx_oof_fp,
            "final_upstream": final_upstream_fp,
        }
    )
    return {
        "split": split_fp,
        "profile_oof": profile_oof_fp,
        "tx_oof": tx_oof_fp,
        "final_upstream": final_upstream_fp,
        "meta_datasets": meta_fp,
    }


def record_optimizer_lr(optimizer: Any, epoch: int) -> float:
    """Read the scalar learning rate from a Keras/mock optimizer and validate positivity."""
    lr_attr = getattr(optimizer, "learning_rate", None)
    if lr_attr is None:
        lr_attr = getattr(optimizer, "lr", None)
    if lr_attr is None:
        raise ValueError("Optimizer exposes neither 'learning_rate' nor 'lr'.")

    if hasattr(lr_attr, "numpy"):
        lr_val = float(lr_attr.numpy())
    elif callable(lr_attr):
        raise ValueError("Dynamic/callable learning-rate schedule cannot be read as scalar epoch LR.")
    else:
        lr_val = float(lr_attr)

    if not np.isfinite(lr_val) or lr_val <= 0.0:
        raise ValueError(f"Invalid recorded learning rate at epoch {epoch}: {lr_val}")
    return lr_val


def extract_stage_a_lr_schedule(
    recorded_lrs: Sequence[float],
    val_pr_auc_history: Sequence[float],
) -> Tuple[int, List[float]]:
    """Select best Stage A epoch by validation PR-AUC and return exact per-epoch LRs.

    Never falls back to a constant schedule if epochs are missing or mismatched.
    """
    val_scores = [float(x) for x in val_pr_auc_history]
    if not val_scores:
        raise ValueError("Stage A validation PR-AUC history is empty.")
    if any(not np.isfinite(x) for x in val_scores):
        raise ValueError("Stage A validation PR-AUC history contains non-finite values.")

    lr_list = [float(x) for x in recorded_lrs]
    if len(lr_list) != len(val_scores):
        raise ValueError(
            f"Stage A learning-rate recording mismatch: {len(val_scores)} completed epochs "
            f"but {len(lr_list)} recorded learning rates."
        )

    selected_epochs = int(np.argmax(val_scores)) + 1
    schedule = lr_list[:selected_epochs]
    if len(schedule) != selected_epochs:
        raise ValueError(
            f"Expected {selected_epochs} Stage A learning-rate entries, got {len(schedule)}."
        )
    if any((not np.isfinite(lr)) or lr <= 0.0 for lr in schedule):
        raise ValueError(f"Invalid learning rate values in Stage A schedule: {schedule}")
    return selected_epochs, schedule


def make_stage_b_lr_scheduler_fn(
    stage_a_lr_schedule: Sequence[float],
) -> Callable[[int, float], float]:
    """Build a strict epoch->LR callback function reproducing Stage A's exact LR schedule."""
    schedule = [float(x) for x in stage_a_lr_schedule]
    if not schedule or any((not np.isfinite(lr)) or lr <= 0.0 for lr in schedule):
        raise ValueError("stage_a_lr_schedule must be non-empty with positive finite floats.")

    def _replay_lr(epoch_idx: int, _current_lr: float = 0.0) -> float:
        if epoch_idx < 0 or epoch_idx >= len(schedule):
            raise ValueError(
                f"Stage B epoch index {epoch_idx} out of bounds for recorded schedule length {len(schedule)}."
            )
        return float(schedule[epoch_idx])

    return _replay_lr


def verify_stage_b_lr_schedule(
    applied_lrs: Sequence[float],
    expected_lrs: Sequence[float],
    rtol: float = 1e-5,
) -> None:
    """Verify Stage B executed for exact expected epochs and reproduced every expected LR."""
    applied = [float(x) for x in applied_lrs]
    expected = [float(x) for x in expected_lrs]
    if not expected:
        raise ValueError("Expected Stage A learning-rate schedule cannot be empty.")
    if any((not np.isfinite(lr)) or lr <= 0.0 for lr in expected):
        raise ValueError(f"Expected learning-rate schedule contains invalid values: {expected}.")
    if any((not np.isfinite(lr)) or lr <= 0.0 for lr in applied):
        raise ValueError(f"Applied Stage B learning-rate schedule contains invalid values: {applied}.")
    if len(applied) != len(expected):
        raise ValueError(
            f"Stage B epoch count mismatch: applied {len(applied)} epochs vs expected {len(expected)}."
        )
    if not np.allclose(applied, expected, rtol=rtol, atol=0.0):
        raise ValueError(
            f"Stage B learning-rate schedule mismatch: expected={expected}, applied={applied}."
        )


def atomic_write_bytes(target_path: Path | str, data: bytes) -> Path:
    """Write bytes atomically using a temporary file in the same directory."""
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target


def atomic_write_json(target_path: Path | str, payload: Dict[str, Any]) -> Path:
    """Serialize a dictionary as UTF-8 JSON atomically."""
    encoded = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
    return atomic_write_bytes(target_path, encoded)


def atomic_write_parquet(df: pd.DataFrame, target_path: Path | str) -> Path:
    """Write a DataFrame to Parquet atomically via a temporary file."""
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        df.to_parquet(tmp_path, index=False)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target


def atomic_write_dataframe_csv(df: pd.DataFrame, target_path: Path | str) -> Path:
    """Write a DataFrame to CSV atomically via a temporary file."""
    encoded = df.to_csv(index=False).encode("utf-8")
    return atomic_write_bytes(target_path, encoded)


def write_completion_manifest(
    manifest_path: Path | str,
    required_files: Sequence[Path | str],
    fingerprint: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Path:
    """Write a completion manifest with sizes and SHA-256 checksums after verifying files."""
    verified_files: List[Dict[str, Any]] = []
    seen_names: Set[str] = set()
    for file_path in required_files:
        p = Path(file_path)
        if p.name in seen_names:
            raise ValueError(f"Duplicate filename in required_files: '{p.name}'")
        seen_names.add(p.name)
        if not p.exists() or p.stat().st_size == 0:
            raise FileNotFoundError(
                f"Cannot write completion manifest; missing or empty required artifact: {p}"
            )
        verified_files.append(
            {
                "name": p.name,
                "size_bytes": int(p.stat().st_size),
                "sha256": compute_sha256(p),
            }
        )

    payload: Dict[str, Any] = {
        "completed": True,
        "fingerprint": fingerprint,
        "verified_files": verified_files,
        "metadata": metadata or {},
    }
    return atomic_write_json(manifest_path, payload)


def is_step_complete(
    manifest_path: Path | str,
    required_files: Sequence[Path | str],
    expected_fingerprint: Optional[str] = None,
    expected_metadata: Optional[Dict[str, Any]] = None,
    verify_checksums: bool = True,
) -> bool:
    """Verify manifest completeness, fingerprint, metadata identity, exact filenames, sizes, and SHA-256."""
    manifest = Path(manifest_path)
    if not manifest.exists():
        return False
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False

    if not isinstance(data, dict) or not data.get("completed", False):
        return False

    if expected_fingerprint is not None and data.get("fingerprint") != expected_fingerprint:
        return False

    if expected_metadata is not None:
        recorded_meta = data.get("metadata")
        if not isinstance(recorded_meta, dict):
            return False
        for key, val in expected_metadata.items():
            if recorded_meta.get(key) != val:
                return False

    recorded_list = data.get("verified_files")
    if not isinstance(recorded_list, list):
        return False

    recorded_by_name: Dict[str, Dict[str, Any]] = {}
    for entry in recorded_list:
        if not isinstance(entry, dict) or "name" not in entry or "size_bytes" not in entry:
            return False
        recorded_by_name[str(entry["name"])] = entry

    expected_paths = [Path(p) for p in required_files]
    expected_names = {p.name for p in expected_paths}
    if len(expected_names) != len(expected_paths):
        return False
    if set(recorded_by_name.keys()) != expected_names:
        return False

    for p in expected_paths:
        if not p.exists():
            return False
        actual_size = int(p.stat().st_size)
        rec = recorded_by_name[p.name]
        if actual_size <= 0 or actual_size != int(rec["size_bytes"]):
            return False
        if verify_checksums:
            recorded_sha = rec.get("sha256")
            if not recorded_sha or compute_sha256(p) != recorded_sha:
                return False

    return True


def resolve_coherent_transaction_artifacts(
    candidate_dirs: Sequence[Path | str],
    split_candidate_dirs: Optional[Sequence[Path | str]] = None,
) -> Dict[str, Path]:
    """Resolve coherent Transaction model/config/scaler from one directory and verify split NPZs."""
    dirs = [Path(d) for d in candidate_dirs]
    required_names = (
        "transaction_gru_best.keras",
        "transaction_preprocessing_config.json",
        "transaction_robust_scaler.joblib",
    )

    coherent_dir: Optional[Path] = None
    for d in dirs:
        if all((d / name).exists() for name in required_names):
            coherent_dir = d
            break

    if coherent_dir is None:
        checked = "\n".join(f"  - {d}" for d in dirs)
        raise FileNotFoundError(
            "Could not find a coherent directory containing all three Transaction Agent "
            f"artifacts ({', '.join(required_names)}). Checked:\n{checked}"
        )

    split_dirs = [Path(d) for d in split_candidate_dirs] if split_candidate_dirs else dirs
    found_splits = [
        d / "transaction_split_ids.npz"
        for d in split_dirs
        if (d / "transaction_split_ids.npz").exists()
    ]
    if not found_splits:
        checked = "\n".join(f"  - {d / 'transaction_split_ids.npz'}" for d in split_dirs)
        raise FileNotFoundError(
            f"Could not locate transaction_split_ids.npz. Checked:\n{checked}"
        )

    ref_path = found_splits[0]
    ref_npz = np.load(ref_path, allow_pickle=False)
    for dup_path in found_splits[1:]:
        dup_npz = np.load(dup_path, allow_pickle=False)
        for key in ("train_ids", "val_ids", "test_ids"):
            if key not in ref_npz or key not in dup_npz or not np.array_equal(ref_npz[key], dup_npz[key]):
                raise ValueError(
                    f"Inconsistent duplicate split archives detected for key '{key}': "
                    f"'{ref_path}' vs '{dup_path}'."
                )

    return {
        "coherent_dir": coherent_dir,
        "model_path": coherent_dir / "transaction_gru_best.keras",
        "preprocessing_config_path": coherent_dir / "transaction_preprocessing_config.json",
        "scaler_path": coherent_dir / "transaction_robust_scaler.joblib",
        "split_ids_path": ref_path,
    }


def verify_transaction_artifacts_compatibility(
    preproc_cfg: Dict[str, Any],
    scaler: Any,
    gru_model: Any,
) -> None:
    """Verify feature counts match across preprocessing config, RobustScaler, and GRU model."""
    n_features = len(preproc_cfg["feature_columns"])
    n_num = len(preproc_cfg["numerical_features"])
    n_bin = len(preproc_cfg["binary_features"])
    if n_num + n_bin != n_features:
        raise ValueError(
            f"Transaction config mismatch: numerical ({n_num}) + binary ({n_bin}) != feature_columns ({n_features})."
        )
    if hasattr(scaler, "n_features_in_") and int(scaler.n_features_in_) != n_num:
        raise ValueError(
            f"RobustScaler expects {scaler.n_features_in_} numerical features, config has {n_num}."
        )
    if hasattr(gru_model, "input_shape") and gru_model.input_shape is not None:
        model_features = gru_model.input_shape[-1]
        if model_features is not None and int(model_features) != n_features:
            raise ValueError(
                f"GRU model expects {model_features} input features, config has {n_features}."
            )


def _extract_integer_key_array(series: pd.Series, label: str) -> np.ndarray:
    """Extract finite integer values, rejecting nulls, booleans, strings, or fractions."""
    if pd.api.types.is_bool_dtype(series):
        raise ValueError(f"{label} must contain integer IDs, not booleans.")
    if series.isna().any():
        raise ValueError(f"{label} contains null values.")
    if not pd.api.types.is_numeric_dtype(series):
        raise ValueError(f"{label} must have a numeric integer dtype.")

    arr = series.to_numpy(dtype=np.float64, na_value=np.nan)
    if not np.isfinite(arr).all():
        raise ValueError(f"{label} contains non-finite values.")
    if not np.array_equal(arr, np.floor(arr)):
        raise ValueError(f"{label} contains non-integer values.")
    return arr.astype(np.int64)


def validate_monthly_transactions_df(
    monthly_df: pd.DataFrame,
    required_feature_columns: Sequence[str],
    expected_tx_ids: Sequence[int] | np.ndarray,
    imputation_features: Optional[Sequence[str]] = None,
    binary_features: Optional[Sequence[str]] = None,
) -> None:
    """Validate monthly transaction DataFrame schema, keys, duplicates, ID coverage, and feature validity.

    Legitimate missing values (``NaN``) are permitted in ``imputation_features`` (defaulting to
    ``AMT_INST_MIN_REGULARITY`` and ``CNT_INSTALMENT_MATURE_CUM``) because the preprocessing
    pipeline imputes them with training medians, while ``+/-inf``, non-numeric values, disallowed
    nulls, invalid binary flags, duplicate ``(SK_ID_CURR, MONTHS_BALANCE)`` pairs, missing
    expected IDs, and unexpected IDs are rejected with ``ValueError``.
    """
    if monthly_df.empty:
        raise ValueError("monthly_df is empty; expected monthly credit-card records.")

    req_feat_list = list(required_feature_columns)
    required_cols = {"SK_ID_CURR", "MONTHS_BALANCE"} | set(req_feat_list)
    missing_cols = sorted(required_cols - set(monthly_df.columns))
    if missing_cols:
        raise ValueError(f"monthly_df missing required columns: {missing_cols}")

    sk_ids = _extract_integer_key_array(monthly_df["SK_ID_CURR"], "monthly_df['SK_ID_CURR']")
    months = _extract_integer_key_array(monthly_df["MONTHS_BALANCE"], "monthly_df['MONTHS_BALANCE']")

    expected_raw = pd.Series(list(expected_tx_ids))
    if len(expected_raw) == 0:
        raise ValueError("expected_tx_ids cannot be empty.")
    expected_arr = _extract_integer_key_array(expected_raw, "expected_tx_ids")

    present_ids = set(np.unique(sk_ids).tolist())
    expected_set = set(np.unique(expected_arr).tolist())

    missing_applicants = expected_set - present_ids
    if missing_applicants:
        sample = sorted(missing_applicants)[:5]
        raise ValueError(
            f"{len(missing_applicants)} expected Transaction applicants have no rows in monthly_df "
            f"(sample IDs: {sample})."
        )

    unexpected_applicants = present_ids - expected_set
    if unexpected_applicants:
        sample = sorted(unexpected_applicants)[:5]
        raise ValueError(
            f"{len(unexpected_applicants)} unexpected applicants found in monthly_df outside expected_tx_ids "
            f"(sample IDs: {sample})."
        )

    dup_keys = pd.DataFrame({"SK_ID_CURR": sk_ids, "MONTHS_BALANCE": months}).duplicated()
    if dup_keys.any():
        n_dups = int(dup_keys.sum())
        raise ValueError(
            f"monthly_df contains {n_dups} duplicate (SK_ID_CURR, MONTHS_BALANCE) records."
        )

    allowed_null_cols = (
        set(DEFAULT_TX_IMPUTATION_FEATURES)
        if imputation_features is None
        else set(imputation_features)
    )
    binary_col_set = (
        set(DEFAULT_TX_BINARY_FEATURES) if binary_features is None else set(binary_features)
    ) & set(req_feat_list)

    for col in req_feat_list:
        series = monthly_df[col]
        if pd.api.types.is_bool_dtype(series):
            if col not in binary_col_set:
                raise ValueError(
                    f"monthly_df required numerical feature '{col}' has boolean dtype."
                )
            vals = series.to_numpy(dtype=np.float64)
        elif pd.api.types.is_numeric_dtype(series):
            vals = series.to_numpy(dtype=np.float64, na_value=np.nan)
        else:
            # Object/string column: reject any non-null string values even like "nan", allow Python None only if column allows nulls
            has_str = any(isinstance(v, str) for v in series.dropna().tolist())
            if has_str:
                raise ValueError(
                    f"monthly_df required feature '{col}' contains non-numeric string values."
                )
            try:
                vals = pd.to_numeric(series, errors="raise").to_numpy(dtype=np.float64, na_value=np.nan)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"monthly_df required feature '{col}' contains non-numeric values."
                ) from exc

        if np.isinf(vals).any():
            raise ValueError(
                f"monthly_df required feature '{col}' contains infinite (+/-inf) values."
            )

        na_mask = np.isnan(vals)
        if col not in allowed_null_cols and na_mask.any():
            raise ValueError(
                f"monthly_df required feature '{col}' contains {int(na_mask.sum())} "
                "disallowed missing values."
            )

        if col in binary_col_set:
            non_null_vals = vals[~na_mask]
            if not np.isin(non_null_vals, (0.0, 1.0)).all():
                raise ValueError(
                    f"monthly_df binary feature '{col}' contains values outside {{0, 1}}."
                )


def build_padded_transaction_sequences(
    work_df: pd.DataFrame,
    ordered_ids: Sequence[int] | np.ndarray,
    feature_columns: Sequence[str],
    max_seq_len: int = 96,
    padding_value: float = -999.0,
) -> np.ndarray:
    """Sort chronologically, truncate to the last ``max_seq_len`` months, and pad sequences."""
    if work_df.empty:
        raise ValueError("work_df is empty; cannot build transaction sequences.")
    ordered_arr = np.asarray(ordered_ids, dtype=np.int64)
    if len(ordered_arr) == 0:
        raise ValueError("ordered_ids cannot be empty.")
    if len(np.unique(ordered_arr)) != len(ordered_arr):
        raise ValueError("ordered_ids contains duplicate SK_ID_CURR values.")

    sorted_df = work_df.sort_values(["SK_ID_CURR", "MONTHS_BALANCE"], ascending=[True, True])
    feat_list = list(feature_columns)
    batch = np.full(
        shape=(len(ordered_arr), max_seq_len, len(feat_list)),
        fill_value=np.float32(padding_value),
        dtype=np.float32,
    )

    id_to_pos = {int(aid): idx for idx, aid in enumerate(ordered_arr.tolist())}
    filled_positions: Set[int] = set()

    for aid, grp in sorted_df.groupby("SK_ID_CURR", sort=False):
        aid_int = int(aid)
        pos = id_to_pos.get(aid_int)
        if pos is None:
            continue
        if not (grp["SK_ID_CURR"].astype(np.int64) == aid_int).all():
            raise ValueError(f"Mismatched SK_ID_CURR inside sequence group for {aid_int}.")
        if len(grp) < 1:
            raise ValueError(f"Applicant {aid_int} produced an empty sequence.")
        arr = grp[feat_list].to_numpy(dtype=np.float32)[-max_seq_len:]
        if arr.shape[0] < 1:
            raise ValueError(f"Applicant {aid_int} has zero timesteps after truncation.")
        batch[pos, : arr.shape[0], :] = arr
        filled_positions.add(pos)

    if len(filled_positions) != len(ordered_arr):
        missing_ids = [
            int(ordered_arr[i]) for i in range(len(ordered_arr)) if i not in filled_positions
        ]
        raise ValueError(
            f"{len(missing_ids)} requested applicants had no monthly records when building sequences "
            f"(sample IDs: {missing_ids[:5]})."
        )

    return batch


def estimate_gru_memory_report(
    monthly_df: pd.DataFrame,
    n_outer_train_tx: int,
    n_outer_oof_tx: int,
    max_seq_len: int = 96,
    n_features: int = 26,
) -> Dict[str, Any]:
    """Estimate memory footprint of monthly_df and Stage A/Stage B padded float32 tensors."""
    monthly_mb = float(monthly_df.memory_usage(deep=True).sum() / (1024 ** 2))
    bytes_per_seq = max_seq_len * n_features * 4  # float32

    n_a_tr = int(0.9 * n_outer_train_tx)
    n_a_es = max(1, n_outer_train_tx - n_a_tr)
    stage_a_train_mb = (n_a_tr * bytes_per_seq) / (1024 ** 2)
    stage_a_es_mb = (n_a_es * bytes_per_seq) / (1024 ** 2)
    stage_b_train_mb = (n_outer_train_tx * bytes_per_seq) / (1024 ** 2)
    stage_b_oof_mb = (n_outer_oof_tx * bytes_per_seq) / (1024 ** 2)
    peak_tensors_mb = max(stage_a_train_mb + stage_a_es_mb, stage_b_train_mb + stage_b_oof_mb)

    available_ram_mb: Optional[float] = None
    meminfo_path = Path("/proc/meminfo")
    if meminfo_path.exists():
        for line in meminfo_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                kb = int(line.split()[1])
                available_ram_mb = kb / 1024.0
                break

    low_memory_warning = (
        available_ram_mb is not None and available_ram_mb < (monthly_mb + peak_tensors_mb * 2.5)
    )
    return {
        "monthly_df_mb": round(monthly_mb, 2),
        "stage_a_train_shape": [n_a_tr, max_seq_len, n_features],
        "stage_a_train_mb": round(stage_a_train_mb, 2),
        "stage_a_val_shape": [n_a_es, max_seq_len, n_features],
        "stage_a_val_mb": round(stage_a_es_mb, 2),
        "stage_b_train_shape": [n_outer_train_tx, max_seq_len, n_features],
        "stage_b_train_mb": round(stage_b_train_mb, 2),
        "stage_b_oof_shape": [n_outer_oof_tx, max_seq_len, n_features],
        "stage_b_oof_mb": round(stage_b_oof_mb, 2),
        "peak_tensors_mb": round(peak_tensors_mb, 2),
        "available_ram_mb": round(available_ram_mb, 2) if available_ram_mb is not None else None,
        "low_memory_warning": low_memory_warning,
        "note": "Tensor sizes are estimates of array buffers; TensorFlow/Python runtime overhead requires extra RAM.",
    }


def build_joint_strata(
    targets: Sequence[int] | np.ndarray | pd.Series,
    has_history: Sequence[int] | np.ndarray | pd.Series,
) -> np.ndarray:
    """Construct combined ``TARGET_has_history`` stratification labels after binary validation."""
    t_arr = np.asarray(targets)
    h_arr = np.asarray(has_history)
    if t_arr.shape != h_arr.shape:
        raise ValueError(f"Shape mismatch between targets {t_arr.shape} and has_history {h_arr.shape}.")
    if pd.isna(t_arr).any() or not set(np.asarray(t_arr, dtype=np.int64).tolist()).issubset({0, 1}):
        raise ValueError("targets must contain only binary values {0, 1} without nulls.")
    if pd.isna(h_arr).any() or not set(np.asarray(h_arr, dtype=np.int64).tolist()).issubset({0, 1}):
        raise ValueError("has_history must contain only binary values {0, 1} without nulls.")
    return np.array([f"{int(t)}_{int(h)}" for t, h in zip(t_arr, h_arr)], dtype=object)


def create_oof_fold_assignments(
    app_df: pd.DataFrame,
    profile_train_ids: Sequence[int] | np.ndarray,
    tx_train_ids: Sequence[int] | np.ndarray,
    n_splits: int = 5,
    random_state: int = 42,
) -> pd.DataFrame:
    """Assign reproducible StratifiedKFold folds over ``profile_train_ids``."""
    if "SK_ID_CURR" not in app_df.columns or "TARGET" not in app_df.columns:
        raise ValueError("app_df must contain 'SK_ID_CURR' and 'TARGET' columns.")
    if app_df["SK_ID_CURR"].isna().any():
        raise ValueError("app_df contains null SK_ID_CURR values.")
    if not app_df["SK_ID_CURR"].is_unique:
        raise ValueError("app_df contains duplicate SK_ID_CURR values.")
    if app_df["TARGET"].isna().any() or not set(app_df["TARGET"].astype(np.int64).unique().tolist()).issubset({0, 1}):
        raise ValueError("app_df['TARGET'] must contain only binary values {0, 1} without nulls.")

    p_train = np.asarray(profile_train_ids, dtype=np.int64)
    t_train = np.asarray(tx_train_ids, dtype=np.int64)
    if len(np.unique(p_train)) != len(p_train):
        raise ValueError("profile_train_ids contains duplicate SK_ID_CURR values.")
    if len(np.unique(t_train)) != len(t_train):
        raise ValueError("tx_train_ids contains duplicate SK_ID_CURR values.")

    p_train_set = set(p_train.tolist())
    t_train_set = set(t_train.tolist())
    if not t_train_set.issubset(p_train_set):
        raise ValueError("tx_train_ids must be a subset of profile_train_ids.")

    indexed = app_df.set_index("SK_ID_CURR", drop=False)
    missing_from_app = p_train_set - set(indexed.index.tolist())
    if missing_from_app:
        raise ValueError(f"{len(missing_from_app)} profile_train_ids missing from app_df.")

    fold_df = pd.DataFrame({"SK_ID_CURR": p_train})
    fold_df["TARGET"] = indexed.loc[p_train, "TARGET"].to_numpy(dtype=np.int64)
    fold_df["has_transaction_history"] = np.isin(p_train, t_train).astype(np.int8)
    fold_df["stratum"] = build_joint_strata(
        fold_df["TARGET"].to_numpy(), fold_df["has_transaction_history"].to_numpy()
    )
    fold_df["fold"] = -1

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    for fold_idx, (_, val_idx) in enumerate(skf.split(fold_df["SK_ID_CURR"], fold_df["stratum"])):
        fold_df.iloc[val_idx, fold_df.columns.get_loc("fold")] = int(fold_idx)

    return fold_df


def validate_oof_fold_assignments(
    fold_df: pd.DataFrame,
    profile_train_ids: Sequence[int] | np.ndarray,
    tx_train_ids: Sequence[int] | np.ndarray,
    val_ids: Sequence[int] | np.ndarray = (),
    test_ids: Sequence[int] | np.ndarray = (),
    n_splits: int = 5,
) -> Dict[str, Any]:
    """Run strict integrity and leakage checks on ``fold_df``."""
    p_train_arr = np.asarray(profile_train_ids, dtype=np.int64)
    t_train_arr = np.asarray(tx_train_ids, dtype=np.int64)
    if len(np.unique(p_train_arr)) != len(p_train_arr):
        raise ValueError("profile_train_ids contains duplicate SK_ID_CURR values.")
    if len(np.unique(t_train_arr)) != len(t_train_arr):
        raise ValueError("tx_train_ids contains duplicate SK_ID_CURR values.")

    p_train_set = set(p_train_arr.tolist())
    t_train_set = set(t_train_arr.tolist())
    val_set = set(np.asarray(val_ids, dtype=np.int64).tolist())
    test_set = set(np.asarray(test_ids, dtype=np.int64).tolist())

    if fold_df["SK_ID_CURR"].isna().any():
        raise ValueError("fold_df contains null SK_ID_CURR values.")
    ids = fold_df["SK_ID_CURR"].to_numpy(dtype=np.int64)
    if len(set(ids.tolist())) != len(ids):
        raise ValueError("Duplicate SK_ID_CURR in fold_df.")
    if set(ids.tolist()) != p_train_set:
        raise ValueError("fold_df IDs do not match profile_train_ids.")
    if set(ids.tolist()) & val_set:
        raise ValueError("Validation ID leaked into OOF folds.")
    if set(ids.tolist()) & test_set:
        raise ValueError("Test ID leaked into OOF folds.")
    if set(fold_df["fold"].unique().tolist()) != set(range(n_splits)):
        raise ValueError(
            f"Expected folds 0..{n_splits - 1}, got {sorted(fold_df['fold'].unique().tolist())}."
        )
    if fold_df["has_transaction_history"].isna().any() or not set(fold_df["has_transaction_history"].unique().tolist()).issubset({0, 1}):
        raise ValueError("fold_df['has_transaction_history'] must contain only {0, 1}.")
    if fold_df["TARGET"].isna().any() or not set(fold_df["TARGET"].unique().tolist()).issubset({0, 1}):
        raise ValueError("fold_df['TARGET'] must contain only {0, 1}.")

    tx_rows = fold_df[fold_df["has_transaction_history"] == 1]
    if set(tx_rows["SK_ID_CURR"].astype(np.int64).tolist()) != t_train_set:
        raise ValueError("has_transaction_history == 1 does not exactly match tx_train_ids.")

    fold_stats: List[Dict[str, Any]] = []
    for k in range(n_splits):
        held_out = fold_df[fold_df["fold"] == k]
        train_part = fold_df[fold_df["fold"] != k]
        if set(held_out["SK_ID_CURR"]) & set(train_part["SK_ID_CURR"]):
            raise ValueError(f"Fold {k} held-out IDs overlap with fold training IDs.")
        fold_stats.append(
            {
                "fold": k,
                "n_applicants": int(len(held_out)),
                "n_tx_history": int((held_out["has_transaction_history"] == 1).sum()),
                "n_no_history": int((held_out["has_transaction_history"] == 0).sum()),
                "default_rate": float(held_out["TARGET"].mean()),
            }
        )

    return {
        "n_splits": n_splits,
        "total_applicants": int(len(fold_df)),
        "total_tx_history": int(len(t_train_set)),
        "total_no_history": int(len(fold_df) - len(t_train_set)),
        "folds": fold_stats,
    }


def validate_cached_profile_fold(
    fold_pred_df: pd.DataFrame,
    expected_held_out_ids: Sequence[int] | np.ndarray,
    fold_idx: int,
) -> None:
    """Validate cached Profile fold OOF predictions against exact held-out IDs and fold index."""
    req_cols = {"SK_ID_CURR", "profile_default_probability", "fold"}
    if not req_cols.issubset(fold_pred_df.columns):
        raise ValueError(f"Missing columns in Profile fold cache: {sorted(req_cols - set(fold_pred_df.columns))}")
    if fold_pred_df["SK_ID_CURR"].isna().any() or not fold_pred_df["SK_ID_CURR"].is_unique:
        raise ValueError("Null or duplicate SK_ID_CURR in cached Profile fold.")

    expected_arr = np.asarray(expected_held_out_ids, dtype=np.int64)
    expected_set = set(expected_arr.tolist())
    if set(fold_pred_df["SK_ID_CURR"].astype(np.int64).tolist()) != expected_set:
        raise ValueError(
            f"Cached Profile fold {fold_idx} SK_ID_CURR set does not match expected held-out IDs."
        )
    if not (fold_pred_df["fold"].astype(int) == int(fold_idx)).all():
        raise ValueError(f"Cached Profile fold contains fold != {fold_idx}.")
    if fold_pred_df["profile_default_probability"].isna().any():
        raise ValueError("Cached Profile fold contains NaN probabilities.")
    probs = fold_pred_df["profile_default_probability"].to_numpy(dtype=np.float64)
    if not np.all((probs >= 0.0) & (probs <= 1.0)):
        raise ValueError("Cached Profile fold probabilities out of [0, 1].")


def validate_cached_transaction_fold(
    fold_pred_df: pd.DataFrame,
    expected_held_out_ids: Sequence[int] | np.ndarray,
    expected_held_out_tx_ids: Sequence[int] | np.ndarray,
    fold_idx: int,
) -> None:
    """Validate cached Transaction fold OOF predictions against held-out and history IDs."""
    req_cols = {
        "SK_ID_CURR",
        "has_transaction_history",
        "transaction_status",
        "transaction_default_probability",
        "fold",
    }
    if not req_cols.issubset(fold_pred_df.columns):
        raise ValueError(
            f"Missing columns in Transaction fold cache: {sorted(req_cols - set(fold_pred_df.columns))}"
        )
    if fold_pred_df["SK_ID_CURR"].isna().any() or not fold_pred_df["SK_ID_CURR"].is_unique:
        raise ValueError("Null or duplicate SK_ID_CURR in cached Transaction fold.")

    expected_set = set(np.asarray(expected_held_out_ids, dtype=np.int64).tolist())
    expected_tx_set = set(np.asarray(expected_held_out_tx_ids, dtype=np.int64).tolist())
    if set(fold_pred_df["SK_ID_CURR"].astype(np.int64).tolist()) != expected_set:
        raise ValueError(
            f"Cached Transaction fold {fold_idx} SK_ID_CURR set does not match expected held-out IDs."
        )
    if not (fold_pred_df["fold"].astype(int) == int(fold_idx)).all():
        raise ValueError(f"Cached Transaction fold contains fold != {fold_idx}.")
    if fold_pred_df["has_transaction_history"].isna().any() or not set(fold_pred_df["has_transaction_history"].unique().tolist()).issubset({0, 1}):
        raise ValueError("Cached Transaction fold has invalid has_transaction_history values.")

    hist_mask = fold_pred_df["has_transaction_history"] == 1
    nohist_mask = fold_pred_df["has_transaction_history"] == 0
    if set(fold_pred_df.loc[hist_mask, "SK_ID_CURR"].astype(np.int64).tolist()) != expected_tx_set:
        raise ValueError(
            f"Cached Transaction fold {fold_idx} history IDs do not match expected held-out TX IDs."
        )
    if not (fold_pred_df.loc[hist_mask, "transaction_status"] == "predicted").all():
        raise ValueError("History rows must have transaction_status == 'predicted'.")
    if fold_pred_df.loc[hist_mask, "transaction_default_probability"].isna().any():
        raise ValueError("Missing transaction_default_probability for history rows.")
    t_probs = fold_pred_df.loc[hist_mask, "transaction_default_probability"].to_numpy(dtype=np.float64)
    if not np.all((t_probs >= 0.0) & (t_probs <= 1.0)):
        raise ValueError("Cached Transaction fold probabilities out of [0, 1].")

    if not (fold_pred_df.loc[nohist_mask, "transaction_status"] == "no_history").all():
        raise ValueError("No-history rows must have transaction_status == 'no_history'.")
    if not fold_pred_df.loc[nohist_mask, "transaction_default_probability"].isna().all():
        raise ValueError("No-history rows must have NaN transaction_default_probability.")


def build_meta_dataset(
    applicant_ids: Sequence[int] | np.ndarray,
    targets: Sequence[int] | np.ndarray,
    profile_probs_df: pd.DataFrame,
    transaction_probs_df: pd.DataFrame,
    tx_eligible_ids: Iterable[int],
) -> pd.DataFrame:
    """Assemble an aligned meta-dataset preserving NaN for ``no_history`` applicants."""
    base_ids = np.asarray(applicant_ids, dtype=np.int64)
    base_targets = np.asarray(targets, dtype=np.int64)
    if len(base_ids) != len(base_targets):
        raise ValueError("applicant_ids and targets must have identical length.")
    if len(np.unique(base_ids)) != len(base_ids):
        raise ValueError("applicant_ids contains duplicate SK_ID_CURR values.")
    if not set(base_targets.tolist()).issubset({0, 1}):
        raise ValueError("targets must contain only binary values {0, 1}.")

    tx_list = [int(x) for x in tx_eligible_ids]
    if len(set(tx_list)) != len(tx_list):
        raise ValueError("tx_eligible_ids contains duplicate SK_ID_CURR values.")

    base_set = set(base_ids.tolist())
    tx_set: Set[int] = set(tx_list)
    if not tx_set.issubset(base_set):
        raise ValueError("tx_eligible_ids contains IDs not present in applicant_ids.")

    p_df = profile_probs_df[["SK_ID_CURR", "profile_default_probability"]].copy()
    if p_df["SK_ID_CURR"].isna().any() or p_df["SK_ID_CURR"].duplicated().any():
        raise ValueError("profile_probs_df contains null or duplicate SK_ID_CURR entries.")
    p_id_set = set(p_df["SK_ID_CURR"].astype(np.int64).tolist())
    unexpected_p = p_id_set - base_set
    if unexpected_p:
        raise ValueError(f"profile_probs_df contains {len(unexpected_p)} unexpected SK_ID_CURR values.")

    meta = pd.DataFrame({"SK_ID_CURR": base_ids, "TARGET": base_targets})
    meta = meta.merge(p_df, on="SK_ID_CURR", how="left", validate="one_to_one")

    meta["has_transaction_history"] = meta["SK_ID_CURR"].isin(tx_set).astype(np.int8)
    meta["transaction_status"] = np.where(
        meta["has_transaction_history"] == 1, "predicted", "no_history"
    )

    if not transaction_probs_df.empty:
        t_df = transaction_probs_df[["SK_ID_CURR", "transaction_default_probability"]].copy()
        if t_df["SK_ID_CURR"].isna().any() or t_df["SK_ID_CURR"].duplicated().any():
            raise ValueError("transaction_probs_df contains null or duplicate SK_ID_CURR entries.")
        t_id_set = set(t_df["SK_ID_CURR"].astype(np.int64).tolist())
        unexpected_t = t_id_set - tx_set
        if unexpected_t:
            raise ValueError(
                f"transaction_probs_df contains {len(unexpected_t)} unexpected SK_ID_CURR values "
                f"outside tx_eligible_ids (sample: {sorted(unexpected_t)[:5]})."
            )
        meta = meta.merge(t_df, on="SK_ID_CURR", how="left", validate="one_to_one")
    else:
        if tx_set:
            raise ValueError("transaction_probs_df is empty despite non-empty tx_eligible_ids.")
        meta["transaction_default_probability"] = np.nan

    no_hist_mask = meta["has_transaction_history"] == 0
    meta.loc[no_hist_mask, "transaction_default_probability"] = np.nan

    return meta[META_DATASET_COLUMNS].copy()


def validate_meta_dataset(
    meta_df: pd.DataFrame,
    expected_ids: Sequence[int] | np.ndarray,
    expected_tx_ids: Sequence[int] | np.ndarray,
    forbidden_ids: Sequence[int] | np.ndarray = (),
) -> Dict[str, Any]:
    """Validate meta-dataset schema, binary labels, probability bounds, no-history NaN rule, and split isolation."""
    if list(meta_df.columns) != META_DATASET_COLUMNS:
        raise ValueError(f"Unexpected columns: {list(meta_df.columns)} vs {META_DATASET_COLUMNS}.")

    if meta_df["has_transaction_history"].isna().any():
        raise ValueError("Null has_transaction_history values found.")
    if not set(meta_df["has_transaction_history"].unique().tolist()).issubset({0, 1}):
        raise ValueError("has_transaction_history must contain only 0 and 1.")
    if meta_df["TARGET"].isna().any():
        raise ValueError("Null TARGET values found.")
    if not set(meta_df["TARGET"].unique().tolist()).issubset({0, 1}):
        raise ValueError("TARGET must contain only 0 and 1.")

    exp_id_arr = np.asarray(expected_ids, dtype=np.int64)
    exp_tx_arr = np.asarray(expected_tx_ids, dtype=np.int64)
    if len(np.unique(exp_id_arr)) != len(exp_id_arr):
        raise ValueError("expected_ids contains duplicate SK_ID_CURR values.")
    if len(np.unique(exp_tx_arr)) != len(exp_tx_arr):
        raise ValueError("expected_tx_ids contains duplicate SK_ID_CURR values.")

    exp_tx_set = set(exp_tx_arr.tolist())
    forb_set = set(np.asarray(forbidden_ids, dtype=np.int64).tolist())

    if meta_df["SK_ID_CURR"].isna().any():
        raise ValueError("Null SK_ID_CURR values in meta_df.")
    ids = meta_df["SK_ID_CURR"].to_numpy(dtype=np.int64)
    if len(set(ids.tolist())) != len(ids):
        raise ValueError("Duplicate SK_ID_CURR in meta_df.")
    if set(ids.tolist()) != set(exp_id_arr.tolist()):
        raise ValueError("meta_df IDs do not match expected_ids.")
    if set(ids.tolist()) & forb_set:
        raise ValueError("Forbidden split IDs found in meta_df.")

    if meta_df["profile_default_probability"].isna().any():
        raise ValueError("Missing profile_default_probability values found.")
    p_probs = meta_df["profile_default_probability"].to_numpy(dtype=np.float64)
    if not np.all((p_probs >= 0.0) & (p_probs <= 1.0)):
        raise ValueError("Profile probabilities out of [0, 1].")

    has_hist = meta_df["has_transaction_history"] == 1
    no_hist = meta_df["has_transaction_history"] == 0
    if set(meta_df.loc[has_hist, "SK_ID_CURR"].astype(np.int64).tolist()) != exp_tx_set:
        raise ValueError("has_transaction_history == 1 does not match expected_tx_ids.")
    if not (meta_df.loc[has_hist, "transaction_status"] == "predicted").all():
        raise ValueError("Invalid transaction_status for history applicants (expected 'predicted').")
    if not (meta_df.loc[no_hist, "transaction_status"] == "no_history").all():
        raise ValueError("Invalid transaction_status for no-history applicants (expected 'no_history').")

    if meta_df.loc[has_hist, "transaction_default_probability"].isna().any():
        raise ValueError("Missing transaction_default_probability for applicants with history.")
    t_probs = meta_df.loc[has_hist, "transaction_default_probability"].to_numpy(dtype=np.float64)
    if not np.all((t_probs >= 0.0) & (t_probs <= 1.0)):
        raise ValueError("Transaction probabilities out of [0, 1].")
    if not meta_df.loc[no_hist, "transaction_default_probability"].isna().all():
        raise ValueError("Non-NaN transaction_default_probability found for no_history applicants.")

    return {
        "rows": int(len(meta_df)),
        "with_history": int(has_hist.sum()),
        "without_history": int(no_hist.sum()),
        "default_rate": float(meta_df["TARGET"].mean()),
    }
