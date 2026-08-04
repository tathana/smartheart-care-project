"""Deterministic SmartHeart safety gate aligned with Notebook 17."""

from __future__ import annotations

import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np


EXPECTED_GATE_VERSION = "phase2g-notebook17-v1.0.0"
REQUIRED_COMPARATOR = "pass_if_greater_than_or_equal"
GATE_NAMES = ("flatline", "mobile_sqi", "beats_count", "stability")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@lru_cache(maxsize=4)
def _load_config_cached(path: str, mtime_ns: int, size: int) -> tuple[str, str]:
    del mtime_ns, size
    config_path = Path(path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("gate_version") != EXPECTED_GATE_VERSION:
        raise ValueError(f"Safety gate version mismatch: expected {EXPECTED_GATE_VERSION}")
    if config.get("not_clinical_validation") is not True:
        raise ValueError("Safety artifact must state not_clinical_validation=true")
    if config.get("ai_uncertainty", {}).get("used_as_refusal_gate") is not False:
        raise ValueError("AI uncertainty must not be configured as a refusal gate")
    comparators = config.get("comparators", {})
    if any(comparators.get(name) != REQUIRED_COMPARATOR for name in GATE_NAMES):
        raise ValueError("All four safety gates must use pass-if-greater-than-or-equal semantics")

    thresholds = config.get("thresholds", {})
    expected_keys = {"flatline_std_min", "mobile_sqi_min", "beats_count_min", "stability_min"}
    if set(thresholds) != expected_keys:
        raise ValueError(f"Safety thresholds must contain exactly {sorted(expected_keys)}")
    numeric = np.asarray(list(thresholds.values()), dtype=np.float64)
    if not np.isfinite(numeric).all() or np.any(numeric < 0):
        raise ValueError("Safety thresholds must be finite and non-negative")
    if int(thresholds["beats_count_min"]) != thresholds["beats_count_min"]:
        raise ValueError("beats_count_min must be an integer")

    amplitude = config.get("raw_amplitude_contract", {})
    if amplitude.get("threshold_transfer_to_movesense_scale_validated") is not False:
        raise ValueError("Movesense scale limitation must remain explicit until separately validated")
    return json.dumps(config, sort_keys=True), _sha256(config_path)


class SafetyGateService:
    DEFAULT_CONFIG = (
        Path(__file__).resolve().parents[1]
        / "smartheart_hybrid_engine_v1"
        / "safety"
        / "safety_gate.json"
    )

    @staticmethod
    def load_config(path: str | Path | None = None) -> tuple[dict, str]:
        config_path = Path(path or SafetyGateService.DEFAULT_CONFIG).resolve()
        stat = config_path.stat()
        serialized, digest = _load_config_cached(str(config_path), stat.st_mtime_ns, stat.st_size)
        return json.loads(serialized), digest

    @staticmethod
    def evaluate(
        raw_signal,
        mobile_sqi: float,
        beats_count: int,
        stability: float,
        uncertainty: float,
        config_path: str | Path | None = None,
    ) -> dict:
        config, artifact_hash = SafetyGateService.load_config(config_path)
        raw = np.asarray(raw_signal, dtype=np.float64).reshape(-1)
        if raw.size == 0 or not np.isfinite(raw).all():
            raise ValueError("Safety gate raw signal must be non-empty and finite")
        observations = {
            "raw_std": float(np.std(raw)),
            # A missing SQI cannot be verified, so treat it as 0.0 — this fails the
            # mobile_sqi gate (clean REFUSED) instead of raising a TypeError.
            "mobile_sqi": float(mobile_sqi) if mobile_sqi is not None else 0.0,
            "beats_count": int(beats_count),
            "stability": float(stability),
            "uncertainty": float(uncertainty),
        }
        if not all(math.isfinite(observations[key]) for key in ("mobile_sqi", "stability", "uncertainty")):
            raise ValueError("Safety gate observations must be finite")
        if observations["beats_count"] < 0:
            raise ValueError("Safety gate beats_count must be non-negative")

        thresholds = config["thresholds"]
        specifications = {
            "flatline": ("raw_std", float(thresholds["flatline_std_min"])),
            "mobile_sqi": ("mobile_sqi", float(thresholds["mobile_sqi_min"])),
            "beats_count": ("beats_count", int(thresholds["beats_count_min"])),
            "stability": ("stability", float(thresholds["stability_min"])),
        }
        gates = {}
        failed_gates = []
        for name, (metric, threshold) in specifications.items():
            passed = observations[metric] >= threshold
            gates[name] = {
                "metric": metric,
                "comparator": ">=",
                "threshold": threshold,
                "observed": observations[metric],
                "status": "PASSED" if passed else "FAILED",
            }
            if not passed:
                failed_gates.append(name)

        warnings = []
        warning_threshold = float(config["ai_uncertainty"]["warning_if_greater_than"])
        if observations["uncertainty"] > warning_threshold:
            warnings.append("High model uncertainty — interpret with caution")

        return {
            "gate_version": config["gate_version"],
            "artifact_sha256": artifact_hash,
            "decision": "REFUSED" if failed_gates else "PASSED",
            "failed_gates": failed_gates,
            "warnings": warnings,
            "gates": gates,
            "indicators": {
                "uncertainty": {
                    "observed": observations["uncertainty"],
                    "used_as_refusal_gate": False,
                    "warning_comparator": ">",
                    "warning_threshold": warning_threshold,
                    "status": "WARNING" if warnings else "OBSERVED",
                }
            },
            "scope": config["scope"],
            "not_clinical_validation": True,
            "raw_amplitude_contract": config["raw_amplitude_contract"],
        }


FAILURE_MESSAGES = {
    "flatline": "Flatline detected. ECG sensor appears to be disconnected.",
    "mobile_sqi": "Mobile SQI is below the required minimum.",
    "beats_count": "Insufficient heartbeats detected across the recording.",
    "stability": "Extremely low signal stability or excessive motion artifacts detected.",
}


def refusal_messages(audit: dict) -> list[str]:
    return [FAILURE_MESSAGES[name] for name in audit["failed_gates"]]
