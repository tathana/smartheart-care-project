import sys
import os
import argparse
import numpy as np
import matplotlib
matplotlib.use('Agg') # Non-interactive backend to save files without UI
import matplotlib.pyplot as plt

# Add parent directory to path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.session import SessionLocal
from database.models import EcgSession, EcgRawReference
from services.preprocess_service import PreprocessService
from services.beat_detection_service import BeatDetectionService
from services.morphology_service import MorphologyService
from services.model_loader_service import ModelLoaderService

def visualize_session(session_id: str):
    print("=" * 60)
    print(f"SMARTHEART VISUALIZATION GENERATOR: {session_id}")
    print("=" * 60)

    db = SessionLocal()
    try:
        # 1. Fetch session from DB
        session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if not session:
            print(f"[-] Error: Session {session_id} not found in database.")
            return

        raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == session_id).first()
        if not raw_ref:
            print(f"[-] Error: Raw ECG file reference not found for session {session_id}.")
            return

        # 2. Load Raw Signal
        from services.storage_service import StorageService
        raw_signal = StorageService.load_ecg_signal(raw_ref.file_path)
        print(f"[+] Loaded raw signal: {len(raw_signal)} samples")

        # 3. Preprocess
        preprocessed = PreprocessService.process(raw_signal, raw_ref.source_sampling_rate, session_id)
        print(f"[+] Filtered & Normalized signal: {len(preprocessed)} samples")

        # 4. R-Peak Detection
        beats = BeatDetectionService.detect_beats(preprocessed, session_id)
        print(f"[+] Detected {len(beats)} R-peaks")

        # 5. Morphology Features
        morph_srv = MorphologyService.get_instance()
        if not morph_srv.is_loaded:
            morph_srv.load_model()
        morph_features = morph_srv.extract_and_analyze_beats(preprocessed, beats, session_id)

        # 6. Rhythm Probs
        loader = ModelLoaderService.get_instance()
        if not loader.is_loaded:
            weights_path = "smartheart_hybrid_engine_v1/cnn_lstm/weights.pt"
            config_path = "smartheart_hybrid_engine_v1/cnn_lstm/config.yaml"
            loader.load_model(config_path, weights_path)
        rhythm_probs = loader.predict(preprocessed)

        # Calculate uncertainty
        from smartheart_hybrid_engine_v1.class_contract import ordered_probability_vector
        probs_array = ordered_probability_vector(rhythm_probs)
        entropy = -np.sum(probs_array * np.log(probs_array + 1e-9))
        uncertainty = entropy / np.log(4)

        # Calculate HR
        fs = raw_ref.source_sampling_rate
        avg_hr = 0.0
        if len(beats) >= 2:
            rr_intervals = np.diff(beats) / (fs * (len(preprocessed) / len(raw_signal)))
            avg_hr = 60.0 / np.mean(rr_intervals)

        # Create visuals directory
        os.makedirs("storage/visuals", exist_ok=True)
        output_image_path = f"storage/visuals/{session_id}.png"

        # Create matplotlib figure with 3 panels
        fig = plt.figure(figsize=(14, 10), facecolor='#F8F9FA')
        gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1.2])

        # --- Panel 1: Raw Signal ---
        ax_raw = fig.add_subplot(gs[0, :])
        time_raw = np.arange(len(raw_signal)) / fs
        ax_raw.plot(time_raw, raw_signal, color='#718096', linewidth=1.2, label='Raw Sensor Signal')
        ax_raw.set_title("1. Raw ECG Signal Ingestion (Movesense ADC Units)", fontsize=12, fontweight='bold', color='#2D3748')
        ax_raw.set_xlabel("Time (seconds)", fontsize=9, color='#4A5568')
        ax_raw.set_ylabel("Amplitude", fontsize=9, color='#4A5568')
        ax_raw.grid(True, linestyle='--', alpha=0.5)
        ax_raw.legend(loc='upper right')

        # --- Panel 2: Preprocessed Signal + R-Peaks ---
        ax_filt = fig.add_subplot(gs[1, :])
        # Resampled signal fs
        fs_resampled = 100 # PreprocessService downsamples to 100Hz
        time_filt = np.arange(len(preprocessed)) / fs_resampled
        ax_filt.plot(time_filt, preprocessed, color='#3182CE', linewidth=1.5, label='Filtered & Normalized (Bandpass)')
        
        # Plot R-peaks
        r_peaks_time = np.array(beats) / fs_resampled
        r_peaks_val = np.array(preprocessed)[beats]
        ax_filt.scatter(r_peaks_time, r_peaks_val, color='#E53E3E', s=45, zorder=5, marker='v', label=f'R-Peaks (N={len(beats)})')
        
        ax_filt.set_title("2. Preprocessed ECG Signal & Detected R-Peaks", fontsize=12, fontweight='bold', color='#2D3748')
        ax_filt.set_xlabel("Time (seconds)", fontsize=9, color='#4A5568')
        ax_filt.set_ylabel("Normalized Voltage", fontsize=9, color='#4A5568')
        ax_filt.grid(True, linestyle='--', alpha=0.5)
        ax_filt.legend(loc='upper right')

        # --- Panel 3: ECG Beat Overlay ---
        ax_overlay = fig.add_subplot(gs[2, 0])
        # Extract and plot individual beat segments (window = 80 samples around R-peak)
        window_size = 80
        half_win = window_size // 2
        beat_count_plotted = 0
        for r_peak in beats:
            start = r_peak - half_win
            end = r_peak + half_win
            if start >= 0 and end < len(preprocessed):
                beat_segment = preprocessed[start:end]
                ax_overlay.plot(np.arange(-half_win, half_win), beat_segment, color='#319795', alpha=0.35, linewidth=1.0)
                beat_count_plotted += 1
        
        # Plot mean beat
        if beat_count_plotted > 0:
            all_beats = []
            for r_peak in beats:
                start = r_peak - half_win
                end = r_peak + half_win
                if start >= 0 and end < len(preprocessed):
                    all_beats.append(preprocessed[start:end])
            mean_beat = np.mean(all_beats, axis=0)
            ax_overlay.plot(np.arange(-half_win, half_win), mean_beat, color='#2C7A7B', linewidth=2.5, label='Mean Beat Profile')
            
        ax_overlay.set_title(f"3. Morphological Beat Overlay (N={beat_count_plotted} beats)", fontsize=11, fontweight='bold', color='#2D3748')
        ax_overlay.set_xlabel("Samples relative to R-peak", fontsize=9, color='#4A5568')
        ax_overlay.set_ylabel("Amplitude", fontsize=9, color='#4A5568')
        ax_overlay.grid(True, linestyle='--', alpha=0.5)
        ax_overlay.legend(loc='upper right')

        # --- Panel 4: Metrics Summary Card ---
        ax_metrics = fig.add_subplot(gs[2, 1])
        ax_metrics.axis('off')
        
        # Design a beautiful card background
        rect = plt.Rectangle((0.05, 0.05), 0.9, 0.9, fill=True, facecolor='#EDF2F7', edgecolor='#CBD5E0', linewidth=1.5, transform=ax_metrics.transAxes)
        ax_metrics.add_patch(rect)

        # Write text values
        risk_label_str = session.session_result.risk_level.upper() if session.session_result else "UNKNOWN"
        summary_text = (
            f"🏥 CLINICAL PLATFORM OBSERVED REPORT\n"
            f"--------------------------------------------\n"
            f"Session ID: {session_id[:18]}...\n"
            f"Initial Mobile SQI Quality: {session.signal_quality}\n"
            f"Heart Rate Average: {avg_hr:.1f} bpm\n"
            f"Detected Heartbeats: {len(beats)}\n"
            f"Morphology Stability: {morph_features['morphology_stability']*100:.1f}%\n"
            f"QRS Abnormality Beat Ratio: {morph_features['qrs_abn_ratio']*100:.2f}%\n"
            f"--------------------------------------------\n"
            f"Model Prediction Uncertainty: {uncertainty:.4f}\n"
            f"CNN-LSTM Rhythm Prediction:\n"
            f"  - Normal:  {rhythm_probs['normal']*100:.1f}%\n"
            f"  - Arrhythmia: {(1.0 - rhythm_probs['normal'])*100:.1f}%\n"
            f"--------------------------------------------\n"
            f"Final Risk Classification: {risk_label_str}\n"
            f"Refusal Status: {'PASSED (SAFE)' if len(beats) >= 3 and uncertainty <= 0.65 else 'REFUSED (UNSAFE)'}\n"
        )
        
        ax_metrics.text(0.1, 0.12, summary_text, transform=ax_metrics.transAxes, fontsize=10, fontfamily='monospace', verticalalignment='bottom', color='#2D3748', fontweight='medium')

        plt.tight_layout()
        plt.savefig(output_image_path, dpi=150, facecolor='#F8F9FA')
        plt.close()
        print(f"[+] Beautiful visual diagnostic plot saved to: {output_image_path}")
        print("=" * 60)

    except Exception as e:
        print(f"[-] Error generating visualization: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate clinical debug plot for a given SmartHeart session.")
    parser.add_argument("session_id", type=str, help="UUID of the ECG session to plot.")
    args = parser.parse_args()
    visualize_session(args.session_id)
