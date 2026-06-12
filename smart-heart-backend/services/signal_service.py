import logging
import numpy as np
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

class SignalService:
    """Loads, downsamples, and serves raw ECG signal data for visualization."""

    @staticmethod
    def get_signal_for_session(db: Session, session_id: str) -> dict:
        from database.models import EcgRawReference, EcgSession, EcgBeat, EcgWindow
        from services.storage_service import StorageService

        # Get file reference
        raw_ref = db.query(EcgRawReference).filter(
            EcgRawReference.session_id == session_id
        ).first()

        if not raw_ref:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No raw ECG signal found for this session"
            )

        # Load binary ECG signal
        try:
            signal = StorageService.load_ecg_signal(raw_ref.file_path)
        except Exception as e:
            logger.error(f"[SignalService] Failed to load signal: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to read ECG signal file"
            )

        source_fs = raw_ref.source_sampling_rate or 125
        target_points = 3000  # Downsample to max 3000 points for frontend

        # Downsample using linspace to span the entire duration and match scale factor
        total_samples = len(signal)
        if total_samples > target_points:
            indices = np.linspace(0, total_samples - 1, target_points, dtype=int)
            signal_ds = signal[indices]
        else:
            signal_ds = signal

        # Normalize to -1..1 range for stable visualization
        sig_min, sig_max = float(np.min(signal_ds)), float(np.max(signal_ds))
        sig_range = sig_max - sig_min
        if sig_range > 0:
            signal_norm = ((signal_ds - sig_min) / sig_range * 2 - 1).tolist()
        else:
            signal_norm = signal_ds.tolist()

        # ── R-peak coordinate mapping ────────────────────────────────────────
        # Each beat's r_peak_index is LOCAL within its 10-second window at
        # PIPELINE_FS (100 Hz).
        #
        # Correct global position in the raw signal:
        #   1. Compute window start offset from session start (seconds)
        #   2. Convert to samples at source_fs → raw_window_start_sample
        #   3. Beat's raw sample = raw_window_start + r_peak_index * (source_fs / PIPELINE_FS)
        #   4. Scale to downsampled display index = raw_sample * (ds_len / total_samples)
        # ────────────────────────────────────────────────────────────────────
        PIPELINE_FS = 100  # Hz used by inference pipeline

        # Get session start time for offset calculation
        session_obj = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        session_start = session_obj.start_time if session_obj else None

        windows = (
            db.query(EcgWindow)
            .filter(EcgWindow.session_id == session_id)
            .order_by(EcgWindow.window_start)
            .all()
        )
        window_ids = [w.window_id for w in windows]

        r_peaks_raw = []
        if window_ids:
            beats = db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).all()
            beat_map = {}
            for b in beats:
                beat_map.setdefault(b.window_id, []).append(b)

            ds_scale = len(signal_norm) / total_samples if total_samples > 0 else 1

            for w in windows:
                # Offset in seconds from session start
                if session_start and w.window_start:
                    offset_sec = (w.window_start - session_start).total_seconds()
                else:
                    # Fallback: use window index order
                    offset_sec = windows.index(w) * 10.0

                # Start sample in raw signal
                raw_window_start = offset_sec * source_fs

                for beat in beat_map.get(w.window_id, []):
                    # r_peak_index is in 100Hz units → convert to raw Hz
                    raw_beat_pos = raw_window_start + beat.r_peak_index * (source_fs / PIPELINE_FS)

                    # Scale to downsampled coordinates
                    ds_idx = int(raw_beat_pos * ds_scale)

                    if 0 <= ds_idx < len(signal_norm):
                        r_peaks_raw.append(ds_idx)

        # Get window boundaries in downsampled coords
        scale_factor = len(signal_norm) / total_samples if total_samples > 0 else 1
        window_boundaries = []
        samples_per_window = int(source_fs * 10)  # 10s windows
        for i, w in enumerate(windows):
            start_ds = int(i * samples_per_window * scale_factor)
            end_ds = int((i + 1) * samples_per_window * scale_factor)
            window_boundaries.append({
                "window_id": w.window_id,
                "start_idx": start_ds,
                "end_idx": min(end_ds, len(signal_norm) - 1),
                "window_num": i + 1
            })

        return {
            "session_id": session_id,
            "signal": signal_norm,
            "sample_count": len(signal_norm),
            "original_sample_count": total_samples,
            "source_fs": source_fs,
            "r_peaks": sorted(set(r_peaks_raw)),
            "window_boundaries": window_boundaries
        }
