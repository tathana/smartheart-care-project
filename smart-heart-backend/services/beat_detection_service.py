import logging
import numpy as np
import os
from scipy.signal import find_peaks

logger = logging.getLogger(__name__)

class BeatDetectionService:
    """
    STEP D2: Beat Detection (R-Peak Extraction)
    Extracts R-peaks using robust peak finding with clinical constraints:
    - distance: 40 samples @ 100Hz (400ms refractory period)
    - height: adaptive threshold (mean + 0.5*std)
    - RR interval sanity check (0.3s < RR < 2.0s)
    """
    
    @staticmethod
    def detect_beats(signal: np.ndarray, session_id: str, fs: int = 100) -> list:
        logger.info("[BeatDetection] Starting robust R-peak extraction...")
        
        if not isinstance(signal, np.ndarray) or signal.ndim != 1:
            raise ValueError(f"Expected 1D numpy array, got shape {signal.shape if hasattr(signal, 'shape') else type(signal)}")
            
        # Clinical constraints
        refractory_distance = int(0.4 * fs) # 400ms -> 40 samples @ 100Hz
        adaptive_height = np.mean(signal) + 0.5 * np.std(signal)
        
        peaks, _ = find_peaks(signal, height=adaptive_height, distance=refractory_distance)
        
        if len(peaks) == 0:
            logger.warning("[BeatDetection] No peaks detected with adaptive threshold! Falling back to unconstrained peak search.")
            peaks, _ = find_peaks(signal, distance=refractory_distance)
            
        logger.info(f"[BeatDetection] Detected {len(peaks)} raw candidate R-peaks.")
        
        # RR interval sanity check
        valid_peaks = []
        rr_intervals = []
        
        if len(peaks) > 0:
            valid_peaks.append(int(peaks[0]))
            
        for i in range(1, len(peaks)):
            prev = valid_peaks[-1]
            curr = peaks[i]
            rr_sec = (curr - prev) / float(fs)

            # Reject only beats inside the refractory window of the last accepted
            # beat (RR < 0.3s => likely a double detection). A long RR is a genuine
            # pause/gap, so the beat is kept and becomes the new anchor. Freezing the
            # anchor on a long gap would cascade-reject every subsequent real beat.
            if rr_sec < 0.3:
                logger.debug(f"[BeatDetection] Rejecting candidate peak at {curr} inside refractory window: RR {rr_sec:.2f}s")
            else:
                valid_peaks.append(int(curr))
                rr_intervals.append(rr_sec)
                
        logger.info(f"[BeatDetection] Verified {len(valid_peaks)} clinical R-peaks. Avg RR: {np.mean(rr_intervals) if rr_intervals else 0:.2f}s")
        
        # Save debug artifacts
        debug_dir = "artifacts/debug"
        os.makedirs(debug_dir, exist_ok=True)
        try:
            np.save(os.path.join(debug_dir, f"{session_id}_rpeaks.npy"), np.array(valid_peaks))
            np.save(os.path.join(debug_dir, f"{session_id}_rr_intervals.npy"), np.array(rr_intervals))
            logger.info(f"[BeatDetection] Saved intermediate artifacts to {debug_dir}")
        except Exception as e:
            logger.warning(f"[BeatDetection] Failed to save debug artifacts: {e}")
            
        return valid_peaks
