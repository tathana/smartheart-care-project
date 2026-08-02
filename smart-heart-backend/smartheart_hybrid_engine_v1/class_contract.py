"""Canonical class-order contract shared by SmartHeart AI integration code.

The Rhythm model, Fusion input prefix, and Fusion model output all use the
same positional order. API and database fields are named, but values must be
converted from positional model arrays through this module first.
"""

from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np


CLASS_KEYS = ("normal", "af", "pvc", "pac")
CLASS_LABELS = ("Normal", "AF", "PVC", "PAC")
RHYTHM_FEATURE_NAMES = ("prob_normal", "prob_af", "prob_pvc", "prob_pac")


def probability_dict(values: Sequence[float], suffix: str = "") -> dict[str, float]:
    """Map a four-value model vector to semantic keys in canonical order."""
    vector = np.asarray(values, dtype=np.float64).reshape(-1)
    if vector.size != len(CLASS_KEYS):
        raise ValueError(f"Expected 4 class values in {CLASS_LABELS} order, got {vector.size}")
    if not np.isfinite(vector).all():
        raise ValueError("Class values must all be finite")
    return {f"{key}{suffix}": float(value) for key, value in zip(CLASS_KEYS, vector)}


def ordered_probability_vector(values: Mapping[str, float], suffix: str = "") -> np.ndarray:
    """Convert a semantic mapping back to the canonical positional vector."""
    keys = tuple(f"{key}{suffix}" for key in CLASS_KEYS)
    missing = [key for key in keys if key not in values]
    if missing:
        raise KeyError(f"Missing class probabilities: {', '.join(missing)}")
    vector = np.asarray([values[key] for key in keys], dtype=np.float32)
    if not np.isfinite(vector).all():
        raise ValueError("Class probabilities must all be finite")
    return vector


def validate_fusion_feature_schema(path: str | Path) -> None:
    """Fail fast if the deployed Fusion schema disagrees with model order."""
    schema = json.loads(Path(path).read_text(encoding="utf-8"))
    feature_order = tuple(schema.get("feature_order", ()))
    output_classes = tuple(schema.get("output_classes", ()))
    if feature_order[:4] != RHYTHM_FEATURE_NAMES:
        raise ValueError(
            f"Fusion rhythm feature order mismatch: expected {RHYTHM_FEATURE_NAMES}, "
            f"got {feature_order[:4]}"
        )
    if output_classes != CLASS_LABELS:
        raise ValueError(
            f"Fusion output class order mismatch: expected {CLASS_LABELS}, got {output_classes}"
        )


def validate_fusion_checkpoint_manifest(checkpoint_path: str | Path) -> dict:
    """Verify the active Fusion binary against its committed provenance manifest."""
    checkpoint = Path(checkpoint_path)
    manifest_path = checkpoint.parent / "fusion_checkpoint_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    active = manifest.get("active_checkpoint", {})

    if active.get("file") != checkpoint.name:
        raise ValueError(
            f"Fusion manifest file mismatch: expected {checkpoint.name}, got {active.get('file')}"
        )
    if tuple(active.get("class_order", ())) != CLASS_LABELS:
        raise ValueError(
            f"Fusion manifest class order mismatch: expected {CLASS_LABELS}, "
            f"got {tuple(active.get('class_order', ()))}"
        )

    digest = hashlib.sha256()
    with checkpoint.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    actual_hash = digest.hexdigest()
    expected_hash = str(active.get("sha256", "")).lower()
    if actual_hash != expected_hash:
        raise ValueError(
            f"Fusion checkpoint SHA256 mismatch: expected {expected_hash}, got {actual_hash}"
        )
    return manifest
