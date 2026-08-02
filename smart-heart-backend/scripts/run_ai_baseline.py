"""Freeze SmartHeart Backend AI behavior before integration fixes.

This runner is for deterministic integration regression. It does not measure
clinical/model performance, access the production database, or call GCP.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import torch
import wfdb
from scipy.io import loadmat


BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = BACKEND_ROOT / "tests" / "fixtures" / "ai" / "fixture_manifest.json"
DEFAULT_OUTPUT = BACKEND_ROOT / "tests" / "baselines" / "ai_baseline_81018e9.json"
CLASS_ORDER = ("Normal", "AF", "PVC", "PAC")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_research_signal(root: Path, fixture: dict) -> np.ndarray:
    source = fixture["source"]
    record_id = fixture["record_id"]
    fs = int(fixture["original_fs"])
    start_100 = int(fixture["start_sample_100hz"])
    start_original = int(start_100 * fs / 100)
    count = int(fixture["duration_seconds"] * fs)

    if source in {"mitdb", "svdb"}:
        folder = "mit-bih-arr" if source == "mitdb" else "mit-bih-svdb"
        record = wfdb.rdrecord(str(root / "data" / "raw" / folder / record_id))
        lead = 0
        if "MLII" in record.sig_name:
            lead = record.sig_name.index("MLII")
        elif "II" in record.sig_name:
            lead = record.sig_name.index("II")
        return np.asarray(record.p_signal[start_original : start_original + count, lead], dtype=np.float64)

    if source == "af2017":
        path = root / "data" / "raw" / "physionet-af2017" / "training2017" / f"{record_id}.mat"
        signal = np.asarray(loadmat(path)["val"][0], dtype=np.float64)
        return signal[start_original : start_original + count]

    raise ValueError(f"Unsupported research source: {source}")


def synthetic_signal(kind: str, seed: int, fs: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = fs * 10
    t = np.arange(n, dtype=np.float64) / fs
    if kind == "flatline":
        return np.full(n, 0.01, dtype=np.float64) + rng.normal(0, 0.001, n)
    if kind == "severe_noise":
        return rng.normal(0, 1.2, n) + 0.8 * np.sin(2 * np.pi * 35 * t)

    signal = 0.02 * np.sin(2 * np.pi * 0.25 * t)
    beat_times = [2.0] if kind == "insufficient_beats" else np.arange(0.6, 9.8, 60 / 72)
    for beat_time in beat_times:
        signal += 0.16 * np.exp(-0.5 * ((t - (beat_time - 0.16)) / 0.045) ** 2)
        signal += 1.10 * np.exp(-0.5 * ((t - beat_time) / 0.018) ** 2)
        signal -= 0.20 * np.exp(-0.5 * ((t - (beat_time + 0.03)) / 0.014) ** 2)
        signal += 0.28 * np.exp(-0.5 * ((t - (beat_time + 0.24)) / 0.085) ** 2)
    if kind == "insufficient_beats":
        # Keep the background exactly quiet so per-window normalization cannot
        # amplify random noise into false R-peak candidates.
        return signal
    return signal + rng.normal(0, 0.02, n)


def as_list(value) -> list[float]:
    return np.asarray(value, dtype=np.float64).reshape(-1).tolist()


def current_safety(raw: np.ndarray, quality: float, beat_count: int, stability: float, uncertainty: float) -> dict:
    from services.safety_gate_service import SafetyGateService

    return SafetyGateService.evaluate(
        raw_signal=raw,
        mobile_sqi=quality,
        beats_count=beat_count,
        stability=stability,
        uncertainty=uncertainty,
    )


def infer_one(raw: np.ndarray, source_fs: int, quality: float, services: dict) -> dict:
    preprocess = services["preprocess"]
    beat_detector = services["beat_detector"]
    morphology = services["morphology"]
    loader = services["loader"]
    aggregator = services["aggregator"]
    inference = services["inference"]

    processed = preprocess.process(raw.copy(), source_fs, "round0")
    if processed.size < 1000:
        processed = np.pad(processed, (0, 1000 - processed.size))
    window = np.asarray(processed[:1000], dtype=np.float64)
    beats = beat_detector.detect_beats(window, "round0")
    morph = morphology.extract_and_analyze_beats(window, beats, "round0")
    rhythm = inference._rhythm_analysis(window, morph)
    rhythm_cal = inference._calibration(rhythm)

    beat_frame = pd.DataFrame(morph.get("per_beat_probs", []), columns=["p_prob", "qrs_prob", "t_prob"])
    aggregate = aggregator.aggregate_window(beat_frame)
    morph_vector = aggregator.get_ordered_feature_vector(aggregate)

    # Preserve the exact pre-fix Backend mapping for the Round 0 snapshot.
    calibrated = rhythm_cal["probs_cal"]
    rhythm_vector = np.asarray(
        [calibrated["normal_cal"], calibrated["af_cal"], calibrated["pvc_cal"], calibrated["pac_cal"]],
        dtype=np.float32,
    )
    fusion_input = np.concatenate([rhythm_vector, morph_vector])
    tensor = torch.tensor(fusion_input, dtype=torch.float32, device=loader.device)
    with torch.no_grad():
        fusion_logits = loader.fusion_model(tensor)
        fusion_logits_array = fusion_logits.cpu().numpy().reshape(-1)

    from smartheart_hybrid_engine_v1.calibration_contract import (
        calibrate_fusion_logits,
        load_fusion_temperatures,
    )
    fusion_calibration_path = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_calibration.json"
    fusion_checkpoint_path = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_weights.pt"
    fusion_temperatures, fusion_calibration_artifact = load_fusion_temperatures(
        fusion_calibration_path, fusion_checkpoint_path
    )
    fusion_logits_cal, fusion_probs = calibrate_fusion_logits(
        fusion_logits_array, fusion_temperatures
    )
    fusion_probs_raw = 1.0 / (1.0 + np.exp(-fusion_logits_array))

    final_probs = np.asarray([fusion_probs[0], fusion_probs[1], fusion_probs[2], fusion_probs[3]], dtype=np.float64)
    normalized = final_probs / final_probs.sum() if final_probs.sum() else np.full(4, 0.25)
    uncertainty = float(-np.sum(normalized * np.log(normalized + 1e-9)) / np.log(4))
    stability = float(morph.get("morphology_stability", 1.0))

    return {
        "raw": {"samples": int(raw.size), "mean": float(raw.mean()), "std": float(raw.std())},
        "preprocessed": {"samples": int(window.size), "mean": float(window.mean()), "std": float(window.std())},
        "r_peaks": [int(item) for item in beats],
        "beat_count": len(beats),
        "morphology_summary": {
            "p_abn_max": float(morph.get("p_abn_max", 0.0)),
            "qrs_abn_ratio": float(morph.get("qrs_abn_ratio", 0.0)),
            "t_abn_max": float(morph.get("t_abn_max", 0.0)),
            "stability": stability,
        },
        "morphology_vector_16d": as_list(morph_vector),
        "rhythm_logits": as_list(rhythm["logits"]),
        "rhythm_probabilities_by_current_backend_keys": rhythm["probs"],
        "rhythm_calibrated_by_current_backend_keys": calibrated,
        "fusion_input_20d": as_list(fusion_input),
        "fusion_logits": as_list(fusion_logits_array),
        "fusion_probabilities_uncalibrated_model_order": dict(zip(CLASS_ORDER, as_list(fusion_probs_raw))),
        "fusion_logits_post_calibration": as_list(fusion_logits_cal),
        "fusion_calibration": {
            "method": fusion_calibration_artifact["method"],
            "fit_split": fusion_calibration_artifact["fit_split"],
            "artifact_sha256": fusion_calibration_artifact["_artifact_sha256"],
        },
        "fusion_probabilities_model_order": dict(zip(CLASS_ORDER, as_list(final_probs))),
        "primary_label_model_order": CLASS_ORDER[int(np.argmax(final_probs))],
        "uncertainty": uncertainty,
        "safety": current_safety(raw, quality, len(beats), stability, uncertainty),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    sys.path.insert(0, str(BACKEND_ROOT))
    from services.beat_detection_service import BeatDetectionService
    from services.inference_service import InferenceService
    from services.model_loader_service import ModelLoaderService
    from services.morphology_service import MorphologyService
    from services.preprocess_service import PreprocessService
    from smartheart_hybrid_engine_v1.fusion.morphology_aggregator import MorphologyAggregator

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    rhythm_path = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "cnn_lstm" / "weights.pt"
    rhythm_config = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "cnn_lstm" / "config.yaml"
    fusion_path = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_weights.pt"
    morphology_path = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "morphology" / "weights.pt"
    rhythm_calibration = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "cnn_lstm" / "calibration.json"
    thresholds = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "thresholds" / "thresholds_v1.json"
    feature_schema = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "feature_schema.json"
    fusion_calibration = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "fusion" / "fusion_calibration.json"
    safety_gate = BACKEND_ROOT / "smartheart_hybrid_engine_v1" / "safety" / "safety_gate.json"

    loader = ModelLoaderService.get_instance()
    loader.load_model(str(rhythm_config), str(rhythm_path), str(fusion_path))
    morphology = MorphologyService.get_instance()
    morphology.load_model(str(morphology_path.parent))
    aggregator = MorphologyAggregator(str(thresholds))
    services = {
        "preprocess": PreprocessService,
        "beat_detector": BeatDetectionService,
        "morphology": morphology,
        "loader": loader,
        "aggregator": aggregator,
        "inference": InferenceService,
    }

    result = {
        "baseline_version": manifest["version"],
        "purpose": manifest["purpose"],
        "git_baseline": "81018e9a46d093d976b212e9c6e133ff7a335f21",
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "torch": torch.__version__,
            "wfdb": wfdb.__version__,
            "device": str(loader.device),
        },
        "checksums_sha256": {
            "rhythm_checkpoint": sha256(rhythm_path),
            "fusion_checkpoint": sha256(fusion_path),
            "morphology_checkpoint": sha256(morphology_path),
            "rhythm_calibration": sha256(rhythm_calibration),
            "morphology_thresholds": sha256(thresholds),
            "fusion_feature_schema": sha256(feature_schema),
            "fusion_calibration": sha256(fusion_calibration),
            "safety_gate": sha256(safety_gate),
            "fixture_manifest": sha256(args.manifest),
        },
        "fixtures": {},
    }

    # Debug artifacts produced by existing services remain inside a temporary directory.
    with tempfile.TemporaryDirectory(prefix="smartheart-round0-") as temp_dir:
        previous = Path.cwd()
        os.chdir(temp_dir)
        try:
            for fixture in manifest["research_fixtures"]:
                raw = load_research_signal(args.research_root, fixture)
                result["fixtures"][fixture["fixture_id"]] = {
                    "metadata": fixture,
                    "outputs": infer_one(raw, int(fixture["original_fs"]), float(fixture["quality_score"]), services),
                }
            for fixture in manifest["synthetic_fixtures"]:
                raw = synthetic_signal(fixture["kind"], int(fixture["seed"]), int(fixture["source_fs"]))
                result["fixtures"][fixture["fixture_id"]] = {
                    "metadata": fixture,
                    "outputs": infer_one(raw, int(fixture["source_fs"]), float(fixture["quality_score"]), services),
                }
        finally:
            os.chdir(previous)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
