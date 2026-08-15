import logging
import numpy as np
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

class SignalService:
    """Loads, downsamples, and serves raw ECG signal data for visualization."""

    # ~16 ms at 125 Hz — far below the 300 ms minimum R-R, so a snap can never
    # cross into a neighbouring beat.
    R_PEAK_SNAP_RADIUS = 2

    @staticmethod
    def _snap_to_peak(signal: np.ndarray, idx: int, radius: int = None) -> int:
        """Nudge a converted R-peak index onto the raw sample that carries the QRS.

        Beats are detected at 100 Hz on the *filtered* signal, while the viewer
        draws the *raw* signal at the device rate, so the converted index can sit
        a sample off the apex. A QRS spans only ~3 samples at 125 Hz, which makes
        that one-sample miss look like a marker floating on the upstroke.

        Uses the largest deviation from a local baseline rather than the maximum,
        so an inverted lead snaps to its trough instead of to nearby noise.
        Display-only: the stored r_peak_index the model consumed is untouched.
        """
        n = len(signal)
        if n == 0:
            return idx
        if radius is None:
            radius = SignalService.R_PEAK_SNAP_RADIUS
        idx = int(min(max(idx, 0), n - 1))
        lo, hi = max(0, idx - radius), min(n, idx + radius + 1)
        b_lo, b_hi = max(0, idx - 25), min(n, idx + 26)
        baseline = float(np.mean(signal[b_lo:b_hi]))
        return lo + int(np.argmax(np.abs(signal[lo:hi] - baseline)))

    @staticmethod
    def get_signal_for_session(
        db: Session,
        session_id: str,
        start_sample: int = None,
        end_sample: int = None
    ) -> dict:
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
        total_samples = len(signal)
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

        # Check if slice parameters are valid and provided
        is_sliced = False
        if start_sample is not None and end_sample is not None:
            if 0 <= start_sample < end_sample <= total_samples:
                is_sliced = True

        if is_sliced:
            # 1. Slice raw signal (No downsampling)
            signal_ds = signal[start_sample:end_sample]
            
            # Normalize slice to -1..1 range
            sig_min, sig_max = float(np.min(signal_ds)), float(np.max(signal_ds))
            sig_range = sig_max - sig_min
            if sig_range > 0:
                signal_norm = ((signal_ds - sig_min) / sig_range * 2 - 1).tolist()
            else:
                signal_norm = signal_ds.tolist()

            # 2. Extract and map R-peaks for this slice (Local coordinates)
            r_peaks_raw = []
            if window_ids:
                beats = db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).all()
                beat_map = {}
                for b in beats:
                    beat_map.setdefault(b.window_id, []).append(b)

                for w in windows:
                    if session_start and w.window_start:
                        offset_sec = (w.window_start - session_start).total_seconds()
                    else:
                        offset_sec = windows.index(w) * 10.0

                    raw_window_start = offset_sec * source_fs

                    for beat in beat_map.get(w.window_id, []):
                        raw_beat_pos = raw_window_start + beat.r_peak_index * (source_fs / PIPELINE_FS)
                        # round, then snap onto the raw apex (see _snap_to_peak);
                        # truncating here biased every marker to the left.
                        raw_idx = SignalService._snap_to_peak(signal, int(round(raw_beat_pos)))

                        # Calculate index relative to the start of this slice
                        ds_idx = raw_idx - start_sample

                        if 0 <= ds_idx < len(signal_norm):
                            r_peaks_raw.append(ds_idx)

            # 3. Map window boundaries for this slice (Local coordinates)
            window_boundaries = []
            samples_per_window = int(source_fs * 10)  # 10s windows
            for i, w in enumerate(windows):
                # Derive boundaries from the same session-relative offset used for
                # r-peaks so markers stay aligned even if windows aren't contiguous.
                if session_start and w.window_start:
                    w_offset_sec = (w.window_start - session_start).total_seconds()
                else:
                    w_offset_sec = i * 10.0
                start_raw = int(w_offset_sec * source_fs)
                end_raw = int(start_raw + samples_per_window)
                
                # Shift by slice start
                start_ds = start_raw - start_sample
                end_ds = end_raw - start_sample

                # Only include boundary if it intersects the slice
                if 0 <= start_ds <= len(signal_norm):
                    window_boundaries.append({
                        "window_id": w.window_id,
                        "start_idx": start_ds,
                        "end_idx": min(end_ds, len(signal_norm) - 1),
                        "window_num": i + 1
                    })
        else:
            # Legacy Downsampling logic (returns exactly 3000 points spanning entire session)
            target_points = 3000
            if total_samples > target_points:
                indices = np.linspace(0, total_samples - 1, target_points, dtype=int)
                signal_ds = signal[indices]
            else:
                signal_ds = signal

            # Normalize to -1..1 range
            sig_min, sig_max = float(np.min(signal_ds)), float(np.max(signal_ds))
            sig_range = sig_max - sig_min
            if sig_range > 0:
                signal_norm = ((signal_ds - sig_min) / sig_range * 2 - 1).tolist()
            else:
                signal_norm = signal_ds.tolist()

            r_peaks_raw = []
            if window_ids:
                beats = db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).all()
                beat_map = {}
                for b in beats:
                    beat_map.setdefault(b.window_id, []).append(b)

                ds_scale = len(signal_norm) / total_samples if total_samples > 0 else 1

                for w in windows:
                    if session_start and w.window_start:
                        offset_sec = (w.window_start - session_start).total_seconds()
                    else:
                        offset_sec = windows.index(w) * 10.0

                    raw_window_start = offset_sec * source_fs

                    for beat in beat_map.get(w.window_id, []):
                        raw_beat_pos = raw_window_start + beat.r_peak_index * (source_fs / PIPELINE_FS)
                        # snap in RAW coordinates before decimating: ±2 samples here
                        # is ±16 ms, whereas ±2 points in the 3000-point view is 120 ms.
                        raw_idx = SignalService._snap_to_peak(signal, int(round(raw_beat_pos)))
                        ds_idx = int(raw_idx * ds_scale)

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
            "window_boundaries": window_boundaries,
            "is_sliced": is_sliced
        }

