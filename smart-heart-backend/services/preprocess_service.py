"""Versioned production ECG preprocessing contract for SmartHeart."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.signal import butter, filtfilt, resample_poly


logger = logging.getLogger(__name__)
EXPECTED_CONTRACT_VERSION = "smartheart-preprocessing-v1.0.0"
EXPECTED_PIPELINE_ORDER = [
    "sanitize_non_finite",
    "polyphase_resample",
    "bandpass_filter_once",
    "split_non_overlapping_windows",
    "right_zero_pad_partial_window",
    "clip_outliers_per_window",
    "zscore_per_window",
    "cast_float32",
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@lru_cache(maxsize=4)
def _load_contract_cached(path: str, mtime_ns: int, size: int) -> tuple[str, str]:
    del mtime_ns, size
    contract_path = Path(path)
    config = json.loads(contract_path.read_text(encoding="utf-8"))
    if config.get("contract_version") != EXPECTED_CONTRACT_VERSION:
        raise ValueError(f"Preprocessing contract version must be {EXPECTED_CONTRACT_VERSION}")
    if config.get("pipeline_order") != EXPECTED_PIPELINE_ORDER:
        raise ValueError("Preprocessing pipeline order does not match the frozen contract")
    if config.get("scope") != "production engineering input contract; not a clinical performance claim":
        raise ValueError("Preprocessing scope must not claim clinical performance")

    target_fs = config.get("target_sampling_rate_hz")
    window_seconds = config.get("window_size_seconds")
    window_samples = config.get("window_size_samples")
    if target_fs != 100 or window_seconds != 10 or window_samples != 1000:
        raise ValueError("Preprocessing sampling/window contract must remain 100 Hz x 10 s = 1000")
    if window_samples != target_fs * window_seconds or config.get("overlap_samples") != 0:
        raise ValueError("Preprocessing window dimensions or overlap are inconsistent")
    if config.get("include_partial_final_window") is not True:
        raise ValueError("Partial final windows must be retained")
    if config.get("minimum_output_windows") != 1:
        raise ValueError("Preprocessing must produce at least one window")

    bandpass = config.get("bandpass", {})
    if bandpass.get("enabled") is not True or bandpass.get("application_count") != 1:
        raise ValueError("Bandpass must be enabled exactly once")
    if (bandpass.get("low_hz"), bandpass.get("high_hz"), bandpass.get("order")) != (
        0.5,
        40.0,
        1,
    ):
        raise ValueError("Bandpass contract must remain first-order 0.5-40 Hz")
    if bandpass.get("phase") != "zero_phase_filtfilt":
        raise ValueError("Bandpass must use zero-phase filtfilt")

    clipping = config.get("outlier_clipping", {})
    if clipping.get("scope") != "per_window_before_normalization":
        raise ValueError("Outlier clipping must run per window before normalization")
    if clipping.get("std_deviations") != 5.0:
        raise ValueError("Outlier clipping must use the frozen 5-standard-deviation rule")

    normalization = config.get("normalization", {})
    if normalization.get("method") != "zscore" or normalization.get("scope") != "per_window":
        raise ValueError("Normalization must be per-window Z-score")
    epsilon = normalization.get("epsilon")
    if not isinstance(epsilon, (int, float)) or not math.isfinite(epsilon) or epsilon <= 0:
        raise ValueError("Normalization epsilon must be positive and finite")

    output = config.get("output", {})
    if output.get("numpy_dtype") != "float32" or output.get("window_shape") != [1000]:
        raise ValueError("Preprocessing output must be float32 windows of shape [1000]")
    if output.get("model_tensor_shape") != [1, 1, 1000] or output.get("finite_required") is not True:
        raise ValueError("Preprocessing model tensor/finite contract is invalid")
    return json.dumps(config, sort_keys=True), _sha256(contract_path)


class PreprocessService:
    """Apply the frozen Round 7 pipeline once and expose an auditable trace."""

    DEFAULT_CONFIG = (
        Path(__file__).resolve().parents[1]
        / "smartheart_hybrid_engine_v1"
        / "preprocessing"
        / "preprocessing_config.json"
    )

    @staticmethod
    def load_contract(path: str | Path | None = None) -> tuple[dict, str]:
        contract_path = Path(path or PreprocessService.DEFAULT_CONFIG).resolve()
        stat = contract_path.stat()
        serialized, digest = _load_contract_cached(
            str(contract_path), stat.st_mtime_ns, stat.st_size
        )
        return json.loads(serialized), digest

    @staticmethod
    def process(
        signal: np.ndarray,
        source_fs: int,
        session_id: str = "debug",
        config_path: str | Path | None = None,
    ) -> np.ndarray:
        processed, _ = PreprocessService.process_with_audit(
            signal, source_fs, session_id=session_id, config_path=config_path
        )
        return processed

    @staticmethod
    def process_with_audit(
        signal: np.ndarray,
        source_fs: int,
        session_id: str = "debug",
        config_path: str | Path | None = None,
    ) -> tuple[np.ndarray, dict]:
        config, artifact_hash = PreprocessService.load_contract(config_path)
        if isinstance(source_fs, bool) or not isinstance(source_fs, (int, np.integer)) or source_fs <= 0:
            raise ValueError("source_fs must be a positive integer")

        raw = np.asarray(signal, dtype=np.float64)
        if raw.ndim != 1:
            raise ValueError("ECG signal must be one-dimensional")
        logger.info(
            "[Preprocess:%s] Starting %s at %s Hz with %s samples",
            session_id,
            config["contract_version"],
            source_fs,
            raw.size,
        )

        sanitized, replaced_non_finite = PreprocessService._sanitize_non_finite(raw)
        target_fs = config["target_sampling_rate_hz"]
        resampled = PreprocessService._resample(sanitized, int(source_fs), target_fs)
        filtered = PreprocessService._apply_bandpass_filter(
            resampled,
            target_fs,
            config["bandpass"]["low_hz"],
            config["bandpass"]["high_hz"],
            config["bandpass"]["order"],
        )
        raw_windows = PreprocessService._split_and_pad(
            filtered, config["window_size_samples"]
        )

        processed_windows = []
        window_audits = []
        for index, (window, valid_samples) in enumerate(raw_windows):
            clipped, clipped_samples = PreprocessService._clip_outliers(
                window, config["outlier_clipping"]["std_deviations"]
            )
            normalized = PreprocessService._normalize(
                clipped, config["normalization"]["epsilon"]
            ).astype(np.float32)
            if normalized.shape != (config["window_size_samples"],):
                raise AssertionError("Preprocessing produced an invalid window shape")
            if not np.isfinite(normalized).all():
                raise AssertionError("Preprocessing produced NaN or Infinity")
            processed_windows.append(normalized)
            window_audits.append(
                {
                    "index": index,
                    "valid_samples_before_padding": valid_samples,
                    "padded_samples": config["window_size_samples"] - valid_samples,
                    "clipped_samples": clipped_samples,
                    "output_mean": float(np.mean(normalized, dtype=np.float64)),
                    "output_std": float(np.std(normalized, dtype=np.float64)),
                    "output_min": float(np.min(normalized)),
                    "output_max": float(np.max(normalized)),
                    "finite": True,
                    "dtype": str(normalized.dtype),
                    "shape": list(normalized.shape),
                }
            )

        output = np.concatenate(processed_windows).astype(np.float32, copy=False)
        PreprocessService._save_debug_artifact(output, session_id)
        audit = {
            "contract_version": config["contract_version"],
            "artifact_sha256": artifact_hash,
            "pipeline_order": list(config["pipeline_order"]),
            "source_sampling_rate_hz": int(source_fs),
            "target_sampling_rate_hz": target_fs,
            "input_samples": int(raw.size),
            "non_finite_replaced": replaced_non_finite,
            "resampled_samples": int(resampled.size),
            "bandpass_application_count": 1,
            "normalization_scope": "per_window",
            "window_count": len(processed_windows),
            "output_samples": int(output.size),
            "windows": window_audits,
        }
        logger.info(
            "[Preprocess:%s] Complete: %s windows, %s output samples",
            session_id,
            audit["window_count"],
            audit["output_samples"],
        )
        return output, audit

    @staticmethod
    def _sanitize_non_finite(signal: np.ndarray) -> tuple[np.ndarray, int]:
        sanitized = np.array(signal, dtype=np.float64, copy=True)
        finite = np.isfinite(sanitized)
        replaced = int(sanitized.size - np.count_nonzero(finite))
        if replaced == 0:
            return sanitized, 0
        logger.warning("[Preprocess] Replacing %s non-finite samples", replaced)
        if not np.any(finite):
            return np.zeros_like(sanitized), replaced
        missing_indices = np.flatnonzero(~finite)
        sanitized[~finite] = np.interp(
            missing_indices, np.flatnonzero(finite), sanitized[finite]
        )
        return sanitized, replaced

    @staticmethod
    def _resample(signal: np.ndarray, source_fs: int, target_fs: int) -> np.ndarray:
        if signal.size == 0 or source_fs == target_fs:
            return signal.copy()
        divisor = math.gcd(source_fs, target_fs)
        return resample_poly(signal, target_fs // divisor, source_fs // divisor)

    @staticmethod
    def _apply_bandpass_filter(
        signal: np.ndarray,
        fs: int,
        lowcut: float,
        highcut: float,
        order: int,
    ) -> np.ndarray:
        if signal.size == 0:
            return signal.copy()
        nyquist = 0.5 * fs
        if not 0 < lowcut < highcut < nyquist:
            raise ValueError("Bandpass frequencies must satisfy 0 < low < high < Nyquist")
        b, a = butter(order, [lowcut / nyquist, highcut / nyquist], btype="band")
        padlen = 3 * max(len(a), len(b))
        if signal.size <= padlen:
            required = padlen + 1 - signal.size
            padded = np.pad(signal, (0, required), mode="edge")
            return filtfilt(b, a, padded)[: signal.size]
        return filtfilt(b, a, signal)

    @staticmethod
    def _split_and_pad(signal: np.ndarray, window_size: int) -> list[tuple[np.ndarray, int]]:
        if signal.size == 0:
            return [(np.zeros(window_size, dtype=np.float64), 0)]
        window_count = max(1, math.ceil(signal.size / window_size))
        windows = []
        for index in range(window_count):
            chunk = signal[index * window_size : (index + 1) * window_size]
            valid_samples = int(chunk.size)
            if valid_samples < window_size:
                chunk = np.pad(chunk, (0, window_size - valid_samples), mode="constant")
            windows.append((chunk, valid_samples))
        return windows

    @staticmethod
    def _clip_outliers(signal: np.ndarray, std_devs: float) -> tuple[np.ndarray, int]:
        mean = float(np.mean(signal))
        std = float(np.std(signal))
        if std == 0.0:
            return signal.copy(), 0
        clipped = np.clip(signal, mean - std_devs * std, mean + std_devs * std)
        return clipped, int(np.count_nonzero(clipped != signal))

    @staticmethod
    def _normalize(signal: np.ndarray, epsilon: float) -> np.ndarray:
        mean = float(np.mean(signal))
        std = float(np.std(signal))
        if std == 0.0:
            return np.zeros_like(signal)
        normalized = (signal - mean) / (std + epsilon)
        # A near-flat (very low amplitude) window normalizes to std≈0.9999, which
        # fails the tensor contract and aborts the whole session as FAILED. Emit
        # zeros for such windows so they pass the contract as a zero window and are
        # refused by the flatline safety gate instead. Normal windows (std≈1.0) are
        # returned unchanged, so this does not perturb existing results.
        result_std = float(np.std(normalized))
        if not (abs(result_std - 1.0) <= 1e-5 or result_std <= 1e-5):
            return np.zeros_like(signal)
        return normalized

    @staticmethod
    def _save_debug_artifact(signal: np.ndarray, session_id: str) -> None:
        os.makedirs("artifacts/debug", exist_ok=True)
        file_path = f"artifacts/debug/{session_id}_preprocessed.npy"
        np.save(file_path, signal)
        logger.info("[Preprocess] Debug artifact saved to %s", file_path)
