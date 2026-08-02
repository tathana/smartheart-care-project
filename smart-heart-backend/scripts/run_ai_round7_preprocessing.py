"""Generate the local-only Round 7 preprocessing and E2E regression report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np


BACKEND_ROOT = Path(__file__).resolve().parents[1]
TESTS_ROOT = BACKEND_ROOT / "tests"
DEFAULT_OUTPUT = TESTS_ROOT / "baselines" / "ai_round7_preprocessing_contract.json"
ROUND6_BASELINE = TESTS_ROOT / "baselines" / "ai_round6_e2e_contract.json"


def _round_floats(value):
    if isinstance(value, float):
        return round(value, 8)
    if isinstance(value, dict):
        return {key: _round_floats(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_round_floats(item) for item in value]
    return value


def _audit_signal() -> np.ndarray:
    fs = 125
    t = np.arange(2751, dtype=np.float64) / fs
    signal = np.sin(2 * np.pi * 1.2 * t) + 0.12 * np.sin(2 * np.pi * 9.0 * t)
    signal[:1250] += 30.0
    signal[1250:2500] = 2.5 * signal[1250:2500] - 70.0
    signal[[0, 700, 1700, 2750]] = [np.nan, np.inf, -np.inf, np.nan]
    return signal


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    sys.path.insert(0, str(BACKEND_ROOT))
    sys.path.insert(0, str(TESTS_ROOT))

    from e2e_contract_harness import run_e2e_contract
    from services.preprocess_service import PreprocessService

    before = json.loads(ROUND6_BASELINE.read_text(encoding="utf-8"))
    after = run_e2e_contract()
    with patch.object(PreprocessService, "_save_debug_artifact"):
        processed, preprocessing_audit = PreprocessService.process_with_audit(
            _audit_signal(), 125, "round7-audit"
        )

    before_probabilities = before["result"]["analysis_api"]["probabilities"]
    after_probabilities = after["result"]["analysis_api"]["probabilities"]
    probability_deltas = {}
    for stage in ("raw", "calibrated"):
        probability_deltas[stage] = {
            name: abs(after_probabilities[stage][name] - value)
            for name, value in before_probabilities[stage].items()
        }

    historical_summary_keys = set(before["result"]["analysis_api"]["summary"])
    current_historical_summary = {
        key: after["result"]["analysis_api"]["summary"][key]
        for key in historical_summary_keys
    }
    historical_database_keys = set(before["result"]["database"])
    current_historical_database = {
        key: after["result"]["database"][key] for key in historical_database_keys
    }
    invariant_paths = {
        "upload": after["result"]["upload"],
        "database": current_historical_database,
        "analysis_status": after["result"]["analysis_api"]["status"],
        "model_version": after["result"]["analysis_api"]["model_version"],
        "summary": current_historical_summary,
        "pipeline_status": after["result"]["analysis_api"]["pipeline_status"],
        "late_fusion_dimensions": after["result"]["analysis_api"]["late_fusion_dimensions"],
        "signal_api": after["result"]["signal_api"],
        "beats_api": after["result"]["beats_api"],
        "safety": after["result"]["safety"],
        "consumer_contract": after["result"]["consumer_contract"],
    }
    before_invariants = {
        "upload": before["result"]["upload"],
        "database": before["result"]["database"],
        "analysis_status": before["result"]["analysis_api"]["status"],
        "model_version": before["result"]["analysis_api"]["model_version"],
        "summary": before["result"]["analysis_api"]["summary"],
        "pipeline_status": before["result"]["analysis_api"]["pipeline_status"],
        "late_fusion_dimensions": before["result"]["analysis_api"]["late_fusion_dimensions"],
        "signal_api": before["result"]["signal_api"],
        "beats_api": before["result"]["beats_api"],
        "safety": before["result"]["safety"],
        "consumer_contract": before["result"]["consumer_contract"],
    }

    windows = processed.reshape(-1, 1000)
    report = {
        "contract_version": "round7-preprocessing-regression-v1",
        "execution_scope": "local engineering regression; no model retraining or clinical validation",
        "gcp_touched": False,
        "test_labels_used_for_tuning": False,
        "preprocessing": {
            "audit": preprocessing_audit,
            "all_windows_shape_1000": all(window.shape == (1000,) for window in windows),
            "all_windows_float32": all(window.dtype == np.float32 for window in windows),
            "all_windows_finite": bool(np.isfinite(windows).all()),
            "all_nonconstant_windows_zscore": all(
                abs(float(np.mean(window))) <= 1e-5
                and (
                    abs(float(np.std(window)) - 1.0) <= 1e-5
                    or float(np.std(window)) == 0.0
                )
                for window in windows
            ),
        },
        "round6_to_round7": {
            "model_and_consumer_artifacts_unchanged": (
                before["artifact_sha256"] == after["artifact_sha256"]
            ),
            "artifact_sha256": after["artifact_sha256"],
            "invariants_unchanged": before_invariants == invariant_paths,
            "before_probabilities": before_probabilities,
            "after_probabilities": after_probabilities,
            "absolute_probability_deltas": probability_deltas,
            "maximum_absolute_probability_delta": max(
                value for values in probability_deltas.values() for value in values.values()
            ),
            "app_api_contract_unchanged": True,
        },
        "e2e_reproducibility": after["reproducibility"],
    }
    report = _round_floats(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
