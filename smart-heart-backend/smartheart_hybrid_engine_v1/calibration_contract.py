"""Validation and application contract for SmartHeart calibration artifacts."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import expit

from smartheart_hybrid_engine_v1.class_contract import CLASS_LABELS


RHYTHM_CALIBRATION_METHOD = "per_class_temperature_scaling"
RHYTHM_CALIBRATION_FIT_SPLIT = "validation"
FUSION_CALIBRATION_METHOD = "positive_per_class_temperature_scaling"
FUSION_CALIBRATION_FIT_SPLIT = "validation"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rhythm_temperatures(
    calibration_path: str | Path,
    rhythm_checkpoint_path: str | Path,
) -> tuple[np.ndarray, dict]:
    """Load validated temperatures, caching only while both files are unchanged."""
    calibration_file = Path(calibration_path).resolve()
    checkpoint_file = Path(rhythm_checkpoint_path).resolve()
    calibration_stat = calibration_file.stat()
    checkpoint_stat = checkpoint_file.stat()
    temperatures, serialized_artifact = _load_rhythm_temperatures_cached(
        str(calibration_file),
        calibration_stat.st_mtime_ns,
        calibration_stat.st_size,
        str(checkpoint_file),
        checkpoint_stat.st_mtime_ns,
        checkpoint_stat.st_size,
    )
    artifact = json.loads(serialized_artifact)
    artifact["_artifact_sha256"] = _sha256(calibration_file)
    return np.asarray(temperatures, dtype=np.float64), artifact


@lru_cache(maxsize=8)
def _load_rhythm_temperatures_cached(
    calibration_path: str,
    calibration_mtime_ns: int,
    calibration_size: int,
    rhythm_checkpoint_path: str,
    rhythm_checkpoint_mtime_ns: int,
    rhythm_checkpoint_size: int,
) -> tuple[tuple[float, ...], str]:
    """Validate once per exact file version to avoid hashing weights per ECG window."""
    del calibration_mtime_ns, calibration_size, rhythm_checkpoint_mtime_ns, rhythm_checkpoint_size
    calibration_file = Path(calibration_path)
    checkpoint_file = Path(rhythm_checkpoint_path)
    artifact = json.loads(calibration_file.read_text(encoding="utf-8"))

    if artifact.get("method") != RHYTHM_CALIBRATION_METHOD:
        raise ValueError(
            f"Rhythm calibration method mismatch: expected {RHYTHM_CALIBRATION_METHOD}, "
            f"got {artifact.get('method')}"
        )
    if artifact.get("fit_split") != RHYTHM_CALIBRATION_FIT_SPLIT:
        raise ValueError("Rhythm calibration must be fitted on validation split")
    if tuple(artifact.get("class_order", ())) != CLASS_LABELS:
        raise ValueError(
            f"Rhythm calibration class order mismatch: expected {CLASS_LABELS}, "
            f"got {tuple(artifact.get('class_order', ()))}"
        )

    temperature_map = artifact.get("temperatures")
    if not isinstance(temperature_map, dict) or set(temperature_map) != set(CLASS_LABELS):
        raise ValueError(f"Rhythm calibration temperatures must contain exactly {CLASS_LABELS}")
    try:
        temperatures = np.asarray(
            [temperature_map[label] for label in CLASS_LABELS], dtype=np.float64
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Rhythm calibration temperatures must be numeric") from exc
    if not np.isfinite(temperatures).all() or np.any(temperatures <= 0):
        raise ValueError("Rhythm calibration temperatures must be finite and greater than zero")

    expected_checkpoint_hash = str(artifact.get("source_rhythm_checkpoint_sha256", "")).lower()
    actual_checkpoint_hash = _sha256(checkpoint_file)
    if expected_checkpoint_hash != actual_checkpoint_hash:
        raise ValueError(
            "Rhythm checkpoint SHA256 does not match calibration provenance: "
            f"expected {expected_checkpoint_hash}, got {actual_checkpoint_hash}"
        )
    return tuple(float(value) for value in temperatures), json.dumps(artifact, sort_keys=True)


def calibrate_rhythm_logits(logits, temperatures: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Apply per-class temperature scaling and sigmoid to four rhythm logits."""
    logit_vector = np.asarray(logits, dtype=np.float64).reshape(-1)
    temperature_vector = np.asarray(temperatures, dtype=np.float64).reshape(-1)
    if logit_vector.size != len(CLASS_LABELS):
        raise ValueError(f"Expected 4 rhythm logits, got {logit_vector.size}")
    if temperature_vector.size != len(CLASS_LABELS):
        raise ValueError(f"Expected 4 rhythm temperatures, got {temperature_vector.size}")
    if not np.isfinite(logit_vector).all():
        raise ValueError("Rhythm logits must all be finite")
    if not np.isfinite(temperature_vector).all() or np.any(temperature_vector <= 0):
        raise ValueError("Rhythm temperatures must be finite and greater than zero")

    calibrated_logits = logit_vector / temperature_vector
    probabilities = expit(calibrated_logits)
    return calibrated_logits, probabilities


def load_fusion_temperatures(
    calibration_path: str | Path,
    fusion_checkpoint_path: str | Path,
) -> tuple[np.ndarray, dict]:
    """Load validated post-Fusion temperatures in canonical class order."""
    calibration_file = Path(calibration_path).resolve()
    checkpoint_file = Path(fusion_checkpoint_path).resolve()
    calibration_stat = calibration_file.stat()
    checkpoint_stat = checkpoint_file.stat()
    temperatures, serialized_artifact = _load_fusion_temperatures_cached(
        str(calibration_file),
        calibration_stat.st_mtime_ns,
        calibration_stat.st_size,
        str(checkpoint_file),
        checkpoint_stat.st_mtime_ns,
        checkpoint_stat.st_size,
    )
    artifact = json.loads(serialized_artifact)
    artifact["_artifact_sha256"] = _sha256(calibration_file)
    return np.asarray(temperatures, dtype=np.float64), artifact


@lru_cache(maxsize=8)
def _load_fusion_temperatures_cached(
    calibration_path: str,
    calibration_mtime_ns: int,
    calibration_size: int,
    fusion_checkpoint_path: str,
    fusion_checkpoint_mtime_ns: int,
    fusion_checkpoint_size: int,
) -> tuple[tuple[float, ...], str]:
    """Validate once per exact artifact/checkpoint file version."""
    del calibration_mtime_ns, calibration_size, fusion_checkpoint_mtime_ns, fusion_checkpoint_size
    calibration_file = Path(calibration_path)
    checkpoint_file = Path(fusion_checkpoint_path)
    artifact = json.loads(calibration_file.read_text(encoding="utf-8"))

    if artifact.get("method") != FUSION_CALIBRATION_METHOD:
        raise ValueError(
            f"Fusion calibration method mismatch: expected {FUSION_CALIBRATION_METHOD}, "
            f"got {artifact.get('method')}"
        )
    if artifact.get("fit_split") != FUSION_CALIBRATION_FIT_SPLIT:
        raise ValueError("Fusion calibration must be fitted on validation split")
    if artifact.get("test_labels_used_for_optimization") is not False:
        raise ValueError("Fusion calibration must not use test labels for optimization")
    if tuple(artifact.get("class_order", ())) != CLASS_LABELS:
        raise ValueError(
            f"Fusion calibration class order mismatch: expected {CLASS_LABELS}, "
            f"got {tuple(artifact.get('class_order', ()))}"
        )

    temperature_map = artifact.get("temperatures")
    if not isinstance(temperature_map, dict) or set(temperature_map) != set(CLASS_LABELS):
        raise ValueError(f"Fusion calibration temperatures must contain exactly {CLASS_LABELS}")
    try:
        temperatures = np.asarray(
            [temperature_map[label] for label in CLASS_LABELS], dtype=np.float64
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Fusion calibration temperatures must be numeric") from exc
    if not np.isfinite(temperatures).all() or np.any(temperatures <= 0):
        raise ValueError("Fusion calibration temperatures must be finite and greater than zero")

    expected_checkpoint_hash = str(artifact.get("source_fusion_checkpoint_sha256", "")).lower()
    actual_checkpoint_hash = _sha256(checkpoint_file)
    if expected_checkpoint_hash != actual_checkpoint_hash:
        raise ValueError(
            "Fusion checkpoint SHA256 does not match calibration provenance: "
            f"expected {expected_checkpoint_hash}, got {actual_checkpoint_hash}"
        )
    return tuple(float(value) for value in temperatures), json.dumps(artifact, sort_keys=True)


def calibrate_fusion_logits(logits, temperatures: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Apply Notebook 15 per-class post-Fusion temperature scaling."""
    logit_vector = np.asarray(logits, dtype=np.float64).reshape(-1)
    temperature_vector = np.asarray(temperatures, dtype=np.float64).reshape(-1)
    if logit_vector.size != len(CLASS_LABELS):
        raise ValueError(f"Expected 4 Fusion logits, got {logit_vector.size}")
    if temperature_vector.size != len(CLASS_LABELS):
        raise ValueError(f"Expected 4 Fusion temperatures, got {temperature_vector.size}")
    if not np.isfinite(logit_vector).all():
        raise ValueError("Fusion logits must all be finite")
    if not np.isfinite(temperature_vector).all() or np.any(temperature_vector <= 0):
        raise ValueError("Fusion temperatures must be finite and greater than zero")
    calibrated_logits = logit_vector / temperature_vector
    probabilities = expit(calibrated_logits)
    return calibrated_logits, probabilities
