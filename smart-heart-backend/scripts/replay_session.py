import sys
import os
import argparse
import numpy as np

# Add parent directory to path so we can import services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.session import SessionLocal
from database.models import EcgSession, EcgRawReference
from services.preprocess_service import PreprocessService
from services.beat_detection_service import BeatDetectionService
from services.morphology_service import MorphologyService
from services.model_loader_service import ModelLoaderService

def replay_session(session_id: str):
    print("=" * 60)
    print(f"SMARTHEART SESSION REPLAY TOOL: {session_id}")
    print("=" * 60)

    db = SessionLocal()
    try:
        # 1. Fetch from DB
        session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if not session:
            print(f"[-] Error: Session {session_id} not found in database.")
            return

        raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == session_id).first()
        if not raw_ref:
            print(f"[-] Error: Raw ECG file reference not found for session {session_id}.")
            return

        print(f"Session File Path: {raw_ref.file_path}")
        print(f"Session Start Time: {session.start_time}")
        print(f"Signal Source FS: {raw_ref.source_sampling_rate} Hz")
        print("-" * 60)

        # 2. Load Raw Signal
        from services.storage_service import StorageService
        raw_signal = StorageService.load_ecg_signal(raw_ref.file_path)
        print(f"Loaded Raw Signal: {len(raw_signal)} samples")

        # 3. Preprocess
        print("STEP 1: Running Preprocess (Resample -> Filter -> Normalize)...")
        preprocessed = PreprocessService.process(raw_signal, raw_ref.source_sampling_rate, session_id)
        print(f"[+] Preprocess Complete: {len(preprocessed)} samples")

        # 4. Beat Detection
        print("STEP 2: Running Physiological Beat Detection (R-peak)...")
        beats = BeatDetectionService.detect_beats(preprocessed, session_id)
        print(f"[+] Detected {len(beats)} beats at indices: {beats}")

        # 5. Morphology Inference
        print("STEP 3: Running Morphology Abnormality Model (ResNet1D)...")
        morph_srv = MorphologyService.get_instance()
        if not morph_srv.is_loaded:
            morph_srv.load_model()
        
        morph_features = morph_srv.extract_and_analyze_beats(preprocessed, beats, session_id)
        print("[+] Morphology Analysis Completed:")
        print(f"   - QRS Abnormal Beat Ratio: {morph_features['qrs_abn_ratio']*100:.2f}%")
        print(f"   - P-wave Abnormality Max:  {morph_features['p_abn_max']*100:.2f}%")
        print(f"   - T-wave Abnormality Max:  {morph_features['t_abn_max']*100:.2f}%")
        print(f"   - Morphology Stability:    {morph_features['morphology_stability']*100:.2f}%")

        # 6. Rhythm Classification
        print("STEP 4: Running Rhythm Temporal Model (CNN-LSTM)...")
        loader = ModelLoaderService.get_instance()
        if not loader.is_loaded:
            weights_path = "smartheart_hybrid_engine_v1/cnn_lstm/weights.pt"
            config_path = "smartheart_hybrid_engine_v1/cnn_lstm/config.yaml"
            loader.load_model(config_path, weights_path)
        
        rhythm_probs = loader.predict(preprocessed)
        print("[+] Rhythm Classification Completed:")
        print(f"   - Normal: {rhythm_probs['normal']*100:.2f}%")
        print(f"   - Atrial Fibrillation (AF): {rhythm_probs['af']*100:.2f}%")
        print(f"   - Premature Ventricular Contractions (PVC): {rhythm_probs['pvc']*100:.2f}%")
        print(f"   - Premature Atrial Contractions (PAC): {rhythm_probs['pac']*100:.2f}%")

        # 7. Final Hybrid Gating
        print("-" * 60)
        print("FINAL AGGREGATION & SAFETY RULES:")
        
        # Clinical Refusal Safety Rules
        # Calculate uncertainty (entropy of normalized probs)
        from smartheart_hybrid_engine_v1.class_contract import ordered_probability_vector
        probs_array = ordered_probability_vector(rhythm_probs)
        entropy = -np.sum(probs_array * np.log(probs_array + 1e-9))
        uncertainty = entropy / np.log(4) # Normalized entropy [0, 1]

        # Basic signal check: variance
        variance = np.var(preprocessed)
        
        print(f"   - Signal Variance: {variance:.4f}")
        print(f"   - Model Uncertainty Score: {uncertainty:.4f}")
        
        # Safety rules execution
        refuse_reason = None
        if variance < 0.01:
            refuse_reason = "Flatline/extremely low signal amplitude detected."
        elif len(beats) < 3:
            refuse_reason = "Too few heartbeats detected for reliable calculation."
        elif uncertainty > 0.6:
            refuse_reason = "AI model output exhibits high uncertainty."

        if refuse_reason:
            print(f"   [!] SAFETY REFUSAL ACTIVE: {refuse_reason}")
            print("   Final Diagnosis: Low Quality / Uncertain")
            print("   Recommendation: Signal quality too poor for reliable analysis. Please clean the contacts and re-record.")
        else:
            sorted_classes = sorted(rhythm_probs.items(), key=lambda x: x[1], reverse=True)
            top_class, top_prob = sorted_classes[0]
            print(f"   - Final Label: {top_class.upper()} ({top_prob*100:.1f}% confidence)")
            print(f"   - Risk Level: {'LOW' if top_class == 'normal' else 'HIGH' if top_class == 'af' else 'MODERATE'}")

        print("=" * 60)
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay and audit a SmartHeart ECG Session")
    parser.add_argument("session_id", type=str, help="UUID of the ECG session to replay")
    args = parser.parse_args()
    
    replay_session(args.session_id)
