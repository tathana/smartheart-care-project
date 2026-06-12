import numpy as np
import logging
import os
from scipy.signal import resample_poly, butter, filtfilt

logger = logging.getLogger(__name__)

class PreprocessService:
    """
    Handles Real ECG Preprocessing for the CNN-LSTM Hybrid Engine.
    Includes NaN safety, resampling, filtering, and normalization.
    """
    TARGET_FS = 100

    @staticmethod
    def process(signal: np.ndarray, source_fs: int, session_id: str = "debug") -> np.ndarray:
        """
        Executes the full preprocessing pipeline.
        """
        logger.info(f"[Preprocess] Starting pipeline for session {session_id}. Source FS: {source_fs}Hz, Length: {len(signal)}")

        # 1. NaN Safety
        signal = PreprocessService._handle_nans(signal)

        # 2. Resampling
        if source_fs != PreprocessService.TARGET_FS:
            signal = PreprocessService._resample(signal, source_fs, PreprocessService.TARGET_FS)
        
        # 3. Filtering (Bandpass 0.5 - 40Hz to remove baseline wander and HF noise)
        signal = PreprocessService._apply_bandpass_filter(signal, PreprocessService.TARGET_FS)

        # 4. Clipping & Outlier Removal (Important for real clinical data)
        signal = PreprocessService._clip_outliers(signal)

        # 5. Normalization (Z-score)
        signal = PreprocessService._normalize(signal)

        # Save debug artifact
        PreprocessService._save_debug_artifact(signal, session_id)

        logger.info(f"[Preprocess] Pipeline complete. Final Length: {len(signal)}")
        return signal

    @staticmethod
    def _handle_nans(signal: np.ndarray) -> np.ndarray:
        nans = np.isnan(signal)
        if np.any(nans):
            logger.warning(f"[Preprocess] Found {np.sum(nans)} NaN values. Interpolating...")
            signal[nans] = np.interp(nans.nonzero()[0], (~nans).nonzero()[0], signal[~nans])
        return signal

    @staticmethod
    def _resample(signal: np.ndarray, source_fs: int, target_fs: int) -> np.ndarray:
        logger.info(f"[Preprocess] Resampling from {source_fs}Hz to {target_fs}Hz")
        from math import gcd
        g = gcd(source_fs, target_fs)
        up = target_fs // g
        down = source_fs // g
        return resample_poly(signal, up, down)

    @staticmethod
    def _apply_bandpass_filter(signal: np.ndarray, fs: int, lowcut: float = 0.5, highcut: float = 40.0) -> np.ndarray:
        logger.info(f"[Preprocess] Applying Bandpass Filter ({lowcut}-{highcut}Hz)")
        nyq = 0.5 * fs
        low = lowcut / nyq
        high = highcut / nyq
        # 1st order butterworth for baseline stability without introducing heavy phase shift
        b, a = butter(1, [low, high], btype='band') 
        return filtfilt(b, a, signal)

    @staticmethod
    def _clip_outliers(signal: np.ndarray, std_devs: float = 5.0) -> np.ndarray:
        mean = np.mean(signal)
        std = np.std(signal)
        lower_bound = mean - (std_devs * std)
        upper_bound = mean + (std_devs * std)
        clipped = np.clip(signal, lower_bound, upper_bound)
        if not np.array_equal(signal, clipped):
            logger.info("[Preprocess] Outliers clipped.")
        return clipped

    @staticmethod
    def _normalize(signal: np.ndarray) -> np.ndarray:
        logger.info("[Preprocess] Applying Z-score normalization")
        std = np.std(signal)
        if std == 0:
            logger.warning("[Preprocess] Standard deviation is 0! Returning zeros.")
            return np.zeros_like(signal)
        return (signal - np.mean(signal)) / std

    @staticmethod
    def _save_debug_artifact(signal: np.ndarray, session_id: str):
        # Create artifacts directory structre
        os.makedirs("artifacts/debug", exist_ok=True)
        file_path = f"artifacts/debug/{session_id}_preprocessed.npy"
        np.save(file_path, signal)
        logger.info(f"[Preprocess] Debug artifact saved to {file_path}")
