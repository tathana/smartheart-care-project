import logging
import uuid
import os
import shutil
import json
from datetime import timedelta
import numpy as np
import pandas as pd
from scipy.special import expit
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from database.models import EcgSession, EcgWindow, AiAnalysis, SessionResult, EcgRawReference
from schemas.common_schema import SessionStatus, PredictionLabel, RiskLevel
from services.storage_service import StorageService

logger = logging.getLogger(__name__)

class InferenceService:
    """
    AI Pipeline Orchestrator.
    Runs the real Hybrid AI Engine (CNN-LSTM rhythm model + ResNet1D morphology
    model + Late Fusion) end to end; see smartheart_hybrid_engine_v1/.
    """

    @staticmethod
    def process_session(db: Session, session_id: str) -> None:
        """
        Main entry point for the background AI pipeline.
        Executes the hierarchical clinical reasoning flow.
        """
        logger.info(f"[Inference] Starting AI pipeline for session: {session_id}")
        
        # 1. Update Status to PROCESSING
        session_record = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if not session_record:
            logger.error(f"[Inference] Session {session_id} not found in DB.")
            return
            
        from services.processing_status_service import ProcessingStatusService
        ProcessingStatusService.transition(session_record, SessionStatus.PROCESSING)
        db.commit()

        try:
            # 1.5 Load AI Brain (STEP D3.1: Dry Load Test & Beat-Level Morphology Analyzer Loading)
            from services.model_loader_service import ModelLoaderService
            from services.morphology_service import MorphologyService
            
            loader = ModelLoaderService.get_instance()
            if not loader.is_loaded:
                weights_path = "smartheart_hybrid_engine_v1/cnn_lstm/weights.pt"
                config_path = "smartheart_hybrid_engine_v1/cnn_lstm/config.yaml"
                loader.load_model(config_path, weights_path)
                
            morph_srv = MorphologyService.get_instance()
            if not morph_srv.is_loaded:
                morph_srv.load_model()

            # 2. load_ecg()
            raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == session_id).first()
            if not raw_ref:
                raise ValueError(f"Raw reference not found for session {session_id}")
                
            logger.info(f"[Inference] Loading ECG from {raw_ref.file_path}")
            ecg_signal = StorageService.load_ecg_signal(raw_ref.file_path)
            
            # 3. preprocess()
            logger.info("[Inference] Applying versioned per-window preprocessing contract...")
            preprocessed_signal = InferenceService._preprocess(ecg_signal, raw_ref.source_sampling_rate, session_id)
            
            # 4. create_windows()
            logger.info("[Inference] Segmenting into 10s windows...")
            windows = InferenceService._create_windows(preprocessed_signal, session_record)
            
            window_analyses = []
            
            # Process each window hierarchically
            for i, window in enumerate(windows):
                logger.info(f"[Inference] Processing Window {i+1}/{len(windows)}")
                
                # 5. beat_detection()
                beats = InferenceService._beat_detection(window["signal"], session_id)
                
                # 6. morphology_analysis()
                morphology_features = InferenceService._morphology_analysis(window["signal"], beats, session_id)
                
                # 7. rhythm_analysis()
                rhythm_analysis_dict = InferenceService._rhythm_analysis(window["signal"], morphology_features)
                
                # 8. calibration()
                calibration_dict = InferenceService._calibration(rhythm_analysis_dict)
                
                # 8.5 Late Fusion
                logger.info("[Inference] Executing Late Fusion MLP...")
                per_beat_probs = morphology_features.get("per_beat_probs", [])
                window_beats_df = pd.DataFrame(per_beat_probs, columns=["p_prob", "qrs_prob", "t_prob"])
                
                from smartheart_hybrid_engine_v1.fusion.morphology_aggregator import MorphologyAggregator
                from smartheart_hybrid_engine_v1.class_contract import (
                    ordered_probability_vector,
                    probability_dict,
                    validate_fusion_feature_schema,
                )
                threshold_path = "smartheart_hybrid_engine_v1/thresholds/thresholds_v1.json"
                feature_schema_path = "smartheart_hybrid_engine_v1/fusion/feature_schema.json"
                validate_fusion_feature_schema(feature_schema_path)
                aggregator = MorphologyAggregator(threshold_path)
                aggregated_dict = aggregator.aggregate_window(window_beats_df)
                morph_feature_vector = aggregator.get_ordered_feature_vector(aggregated_dict)
                
                # Reorder rhythm probabilities matching feature schema: normal, af, pvc, pac
                rhythm_probs_cal = calibration_dict["probs_cal"]
                rhythm_features = ordered_probability_vector(rhythm_probs_cal, suffix="_cal")
                
                fusion_input = np.concatenate([rhythm_features, morph_feature_vector]) # shape (20,)
                
                import torch
                if loader.fusion_model is None:
                    raise RuntimeError("Fusion model is not loaded in ModelLoaderService!")
                    
                input_tensor = torch.tensor(fusion_input, dtype=torch.float32).to(loader.device)
                with torch.no_grad():
                    fusion_logits = loader.fusion_model(input_tensor)
                    fusion_logits_array = fusion_logits.cpu().numpy().reshape(-1)

                from smartheart_hybrid_engine_v1.calibration_contract import (
                    calibrate_fusion_logits,
                    load_fusion_temperatures,
                )
                fusion_calibration_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "smartheart_hybrid_engine_v1",
                    "fusion",
                    "fusion_calibration.json",
                )
                fusion_checkpoint_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "smartheart_hybrid_engine_v1",
                    "fusion",
                    "fusion_weights.pt",
                )
                fusion_temperatures, fusion_calibration_artifact = load_fusion_temperatures(
                    fusion_calibration_path, fusion_checkpoint_path
                )
                fusion_logits_cal, fusion_probs = calibrate_fusion_logits(
                    fusion_logits_array, fusion_temperatures
                )
                fusion_probs_raw = expit(fusion_logits_array)

                final_calibrated_probs = probability_dict(fusion_probs, suffix="_cal")
                
                # 9. consistency_analysis()
                consistency_score = InferenceService._consistency_analysis(final_calibrated_probs)
                
                window_analyses.append({
                    "window_start": window["start_time"],
                    "window_end": window["end_time"],
                    "raw_probs": rhythm_analysis_dict["probs"],
                    "calibrated_probs": final_calibrated_probs,
                    "fusion_logits": fusion_logits_array.tolist(),
                    "fusion_probs_raw": probability_dict(fusion_probs_raw),
                    "fusion_logits_cal": fusion_logits_cal.tolist(),
                    "fusion_calibration_method": fusion_calibration_artifact["method"],
                    "fusion_calibration_artifact_sha256": fusion_calibration_artifact["_artifact_sha256"],
                    "consistency_score": consistency_score,
                    "morphology_features": morphology_features
                })
                
            # 10. save_analysis()
            logger.info("[Inference] Saving AI analysis results to DB...")
            is_refused = InferenceService._save_analysis(
                db, 
                session_id, 
                window_analyses, 
                raw_signal=ecg_signal, 
                reliability_score=session_record.reliability_score
            )
            
            # Update Session Status
            target_status = SessionStatus.REFUSED if is_refused else SessionStatus.COMPLETED
            ProcessingStatusService.transition(session_record, target_status)
            if not is_refused:
                from services.alert_service import AlertService
                AlertService.reconcile_for_session(db, session_record)
            db.commit()
            logger.info(f"[Inference] Pipeline COMPLETED for session: {session_id} (Refused: {is_refused})")
            
        except Exception as e:
            db.rollback()
            logger.error(f"[Inference] Pipeline FAILED for session {session_id}: {e}")
            ProcessingStatusService.transition(session_record, SessionStatus.FAILED)
            db.commit()

    @staticmethod
    def _preprocess(signal: np.ndarray, source_fs: int, session_id: str) -> np.ndarray:
        from services.preprocess_service import PreprocessService
        processed, audit = PreprocessService.process_with_audit(signal, source_fs, session_id)
        logger.info(
            "[Inference] Preprocessing contract PASS: version=%s hash=%s windows=%s",
            audit["contract_version"],
            audit["artifact_sha256"],
            audit["window_count"],
        )
        return processed

    @staticmethod
    def _create_windows(signal: np.ndarray, session: EcgSession) -> List[Dict[str, Any]]:
        from services.preprocess_service import PreprocessService

        contract, _ = PreprocessService.load_contract()
        window_size = contract["window_size_samples"]
        window_seconds = contract["window_size_seconds"]
        if not isinstance(signal, np.ndarray) or signal.dtype != np.float32:
            raise ValueError("Window creation requires preprocessed float32 numpy data")
        if signal.size == 0 or signal.size % window_size != 0:
            raise ValueError("Preprocessing output must contain complete 1000-sample windows")
        if not np.isfinite(signal).all():
            raise ValueError("Preprocessing output must be finite")
        num_windows = signal.size // window_size
            
        windows = []
        for i in range(num_windows):
            start_idx = i * window_size
            end_idx = start_idx + window_size
            chunk = signal[start_idx:end_idx]
            
            if chunk.shape != (window_size,):
                raise AssertionError("Window slicing violated preprocessing contract")
            windows.append({
                "signal": chunk,
                "start_time": session.start_time + timedelta(seconds=i * window_seconds),
                "end_time": session.start_time + timedelta(seconds=(i + 1) * window_seconds)
            })
        return windows

    @staticmethod
    def _beat_detection(window_signal: np.ndarray, session_id: str) -> List[int]:
        from services.beat_detection_service import BeatDetectionService
        return BeatDetectionService.detect_beats(window_signal, session_id)

    @staticmethod
    def _morphology_analysis(window_signal: np.ndarray, beats: List[int], session_id: str) -> Dict[str, float]:
        from services.morphology_service import MorphologyService
        return MorphologyService.get_instance().extract_and_analyze_beats(window_signal, beats, session_id)

    @staticmethod
    def _rhythm_analysis(window_signal: np.ndarray, features: Dict[str, float]) -> Dict[str, Any]:
        from services.model_loader_service import ModelLoaderService
        from smartheart_hybrid_engine_v1.class_contract import probability_dict
        loader = ModelLoaderService.get_instance()
        logits = loader.predict_logits(window_signal)
        probs = 1.0 / (1.0 + np.exp(-logits))
        return {
            "logits": logits,
            "probs": probability_dict(probs)
        }

    @staticmethod
    def _calibration(rhythm_analysis_dict: Dict[str, Any]) -> Dict[str, Any]:
        from smartheart_hybrid_engine_v1.class_contract import probability_dict
        from smartheart_hybrid_engine_v1.calibration_contract import (
            calibrate_rhythm_logits,
            load_rhythm_temperatures,
        )

        backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        calibration_path = os.path.join(
            backend_root, "smartheart_hybrid_engine_v1", "cnn_lstm", "calibration.json"
        )
        rhythm_checkpoint_path = os.path.join(
            backend_root, "smartheart_hybrid_engine_v1", "cnn_lstm", "weights.pt"
        )
        temperatures, artifact = load_rhythm_temperatures(
            calibration_path, rhythm_checkpoint_path
        )
        scaled_logits, probs_cal = calibrate_rhythm_logits(
            rhythm_analysis_dict["logits"], temperatures
        )
        
        return {
            "probs_cal": probability_dict(probs_cal, suffix="_cal"),
            "logits_cal": scaled_logits,
            "calibration_method": artifact["method"],
            "calibration_fit_split": artifact["fit_split"],
        }

    @staticmethod
    def _consistency_analysis(calibrated_probs: Dict[str, float]) -> float:
        # Placeholder for logical safety check
        return 0.95

    @staticmethod
    def _save_analysis(db: Session, session_id: str, window_analyses: List[Dict[str, Any]], raw_signal: np.ndarray, reliability_score: float) -> None:
        """
        Persists the inference results across Windows and generates a dynamic Session summary.
        """
        computed_hr = None
        for wa in window_analyses:
            window_id = f"win_{uuid.uuid4().hex[:8]}"
            
            # Determine window label
            w_probs = wa["calibrated_probs"]
            top_w = max(w_probs, key=w_probs.get)
            w_label = PredictionLabel.NORMAL
            w_risk = RiskLevel.LOW
            if top_w == "af_cal": w_label = PredictionLabel.AF; w_risk = RiskLevel.HIGH
            elif top_w == "pac_cal": w_label = PredictionLabel.PAC; w_risk = RiskLevel.MODERATE
            elif top_w == "pvc_cal": w_label = PredictionLabel.PVC; w_risk = RiskLevel.MODERATE
            
            # Calculate window-level uncertainty
            w_probs_array = np.array([
                wa["calibrated_probs"]["normal_cal"],
                wa["calibrated_probs"]["af_cal"],
                wa["calibrated_probs"]["pvc_cal"],
                wa["calibrated_probs"]["pac_cal"]
            ])
            w_sum = np.sum(w_probs_array)
            w_norm = w_probs_array / w_sum if w_sum > 0 else np.array([0.25, 0.25, 0.25, 0.25])
            win_entropy = float(-np.sum(w_norm * np.log(w_norm + 1e-9)))
            win_uncertainty = float(win_entropy / np.log(4)) # Normalized entropy [0, 1]

            # 1. Save EcgWindow
            ecg_window = EcgWindow(
                window_id=window_id,
                session_id=session_id,
                window_start=wa["window_start"],
                window_end=wa["window_end"]
            )
            db.add(ecg_window)

            # 2. Save AiAnalysis
            morph = wa["morphology_features"]
            ai_analysis = AiAnalysis(
                analysis_id=f"ai_{uuid.uuid4().hex[:8]}",
                window_id=window_id,
                window_start=wa["window_start"],
                window_end=wa["window_end"],
                normal_prob=wa["raw_probs"]["normal"],
                af_prob=wa["raw_probs"]["af"],
                pac_prob=wa["raw_probs"]["pac"],
                pvc_prob=wa["raw_probs"]["pvc"],
                normal_prob_cal=wa["calibrated_probs"]["normal_cal"],
                af_prob_cal=wa["calibrated_probs"]["af_cal"],
                pac_prob_cal=wa["calibrated_probs"]["pac_cal"],
                pvc_prob_cal=wa["calibrated_probs"]["pvc_cal"],
                fusion_logits_json=json.dumps(wa["fusion_logits"]),
                fusion_probs_raw_json=json.dumps(wa["fusion_probs_raw"], sort_keys=True),
                fusion_calibration_method=wa["fusion_calibration_method"],
                fusion_calibration_artifact_sha256=wa["fusion_calibration_artifact_sha256"],
                consistency_score=wa["consistency_score"],
                entropy_score=win_entropy,
                confidence_score=w_probs[top_w],
                uncertainty_score=win_uncertainty,
                model_version="hybrid_v1",
                risk_level=w_risk,
                prediction_label=w_label,
                reasoning_message=(
                    f"Hybrid AI window analysis complete. Confidence: {w_probs[top_w]*100:.1f}%. "
                    f"Morphology -> P_abn: {morph['p_abn_max']*100:.1f}%, "
                    f"QRS_abn_ratio: {morph['qrs_abn_ratio']*100:.1f}%, "
                    f"T_abn: {morph['t_abn_max']*100:.1f}%, "
                    f"Stability: {morph['morphology_stability']*100:.1f}%"
                )
            )
            db.add(ai_analysis)

            # 3. Save WindowMorphologyFeature
            from database.models import WindowMorphologyFeature
            morph_feature = WindowMorphologyFeature(
                feature_id=f"mf_{uuid.uuid4().hex[:8]}",
                window_id=window_id,
                p_abn_max=morph["p_abn_max"],
                p_abn_mean=morph["p_abn_max"],  # Use max as proxy if mean not tracked separately
                morphology_stability=morph["morphology_stability"],
                beat_count=len(morph.get("beats_indices", [])),
                abnormal_ratio=morph["qrs_abn_ratio"],
                qrs_ratio=morph["qrs_abn_ratio"]
            )
            db.add(morph_feature)

            # 4. Compute and save RrFeature
            beats = morph.get("beats_indices", [])
            if len(beats) >= 2:
                rr_intervals = np.diff(beats) / 100.0  # Convert samples to seconds @ 100Hz
                rr_mean = float(np.mean(rr_intervals))
                rr_std = float(np.std(rr_intervals))
                hr_avg = 60.0 / rr_mean if rr_mean > 0 else 0.0
                rmssd = float(np.sqrt(np.mean(np.diff(rr_intervals) ** 2))) if len(rr_intervals) >= 2 else 0.0
                cv_rr = rr_std / rr_mean if rr_mean > 0 else 0.0
            else:
                rr_mean = rr_std = rmssd = cv_rr = 0.0
                hr_avg = 0.0

            from database.models import RrFeature
            rr_feature = RrFeature(
                feature_id=f"rr_{uuid.uuid4().hex[:8]}",
                window_id=window_id,
                hr_avg=hr_avg,
                rr_mean=rr_mean,
                rr_std=rr_std,
                rmssd=rmssd,
                cv_rr=cv_rr
            )
            db.add(rr_feature)

            # 5. Save EcgBeat and BeatAnalysis records for each detected R-peak
            from database.models import EcgBeat, BeatAnalysis
            from datetime import timedelta
            fs = 100
            per_beat_probs = morph.get("per_beat_probs", [])
            for idx, r_idx in enumerate(beats):
                beat_time_offset = timedelta(seconds=r_idx / fs)
                beat_start_time = wa["window_start"] + beat_time_offset - timedelta(seconds=0.1)
                beat_end_time = wa["window_start"] + beat_time_offset + timedelta(seconds=0.2)
                
                beat_id = f"beat_{uuid.uuid4().hex[:8]}"
                ecg_beat = EcgBeat(
                    beat_id=beat_id,
                    window_id=window_id,
                    r_peak_index=r_idx,
                    beat_start=beat_start_time,
                    beat_end=beat_end_time,
                    beat_quality=morph["morphology_stability"]
                )
                db.add(ecg_beat)
                
                if idx < len(per_beat_probs):
                    probs = per_beat_probs[idx]
                    p_abn = float(probs[0])
                    qrs_abn = float(probs[1])
                    t_abn = float(probs[2])
                    
                    # Determine basic beat label from abnormal morphology (v1-optimal thresholds)
                    is_abnormal = (p_abn > 0.80) or (qrs_abn > 0.95) or (t_abn > 0.95)
                    beat_label = "Abnormal" if is_abnormal else "Normal"
                    beat_conf = float(max(p_abn, qrs_abn, t_abn)) if is_abnormal else float(1.0 - max(p_abn, qrs_abn, t_abn))
                    
                    beat_analysis = BeatAnalysis(
                        beat_analysis_id=f"ba_{uuid.uuid4().hex[:8]}",
                        beat_id=beat_id,
                        p_abnormality=p_abn,
                        t_abnormality=t_abn,
                        qrs_abnormality=qrs_abn,
                        beat_label=beat_label,
                        beat_confidence=beat_conf
                    )
                    db.add(beat_analysis)


        # Calculate aggregate variables for safety rules
        all_beats_count = sum(len(wa["morphology_features"].get("beats_indices", [])) for wa in window_analyses)
        
        # Calculate uncertainty (entropy of normalized probs)
        avg_probs = {
            "normal": np.mean([wa["calibrated_probs"]["normal_cal"] for wa in window_analyses]),
            "af": np.mean([wa["calibrated_probs"]["af_cal"] for wa in window_analyses]),
            "pvc": np.mean([wa["calibrated_probs"]["pvc_cal"] for wa in window_analyses]),
            "pac": np.mean([wa["calibrated_probs"]["pac_cal"] for wa in window_analyses])
        }
        
        from smartheart_hybrid_engine_v1.class_contract import ordered_probability_vector
        probs_array = ordered_probability_vector(avg_probs)
        sum_probs = np.sum(probs_array)
        norm_probs = probs_array / sum_probs if sum_probs > 0 else np.array([0.25, 0.25, 0.25, 0.25])
        entropy = -np.sum(norm_probs * np.log(norm_probs + 1e-9))
        uncertainty = float(entropy / np.log(4)) # Normalized entropy [0, 1]

        avg_stability = np.mean([wa["morphology_features"]["morphology_stability"] for wa in window_analyses])
        
        # Notebook 17 contract: exactly four deterministic refusal gates.
        # AI uncertainty is retained as an indicator/warning only.
        from services.safety_gate_service import SafetyGateService, refusal_messages
        safety_audit = SafetyGateService.evaluate(
            raw_signal=raw_signal,
            mobile_sqi=reliability_score,
            beats_count=all_beats_count,
            stability=avg_stability,
            uncertainty=uncertainty,
        )
        safety_audit["session_id"] = session_id
        failed_reasons = refusal_messages(safety_audit)
        refuse_reason = " | ".join(failed_reasons) if failed_reasons else None

        from services.decision_service import DecisionService
        decision_audit = DecisionService.decide(avg_probs, safety_audit["decision"])
        logger.info("[DecisionContractAudit] %s", json.dumps(decision_audit))

        # Log safety audit in structured JSON format
        logger.info(f"[SafetyGateAudit] {json.dumps(safety_audit)}")

        if refuse_reason:
            logger.warning(f"[SafetyGating] AI Refusal triggered: {refuse_reason}")
            
            # Save raw file to failure_cases for future training dataset (PRIORITY 4)
            try:
                failure_dir = os.path.join("storage", "failure_cases")
                os.makedirs(failure_dir, exist_ok=True)
                raw_ref = db.query(EcgRawReference).filter(EcgRawReference.session_id == session_id).first()
                if raw_ref and os.path.exists(raw_ref.file_path):
                    shutil.copy(raw_ref.file_path, os.path.join(failure_dir, f"{session_id}.bin"))
                    with open(os.path.join(failure_dir, f"{session_id}.reason.txt"), "w") as f:
                        f.write(f"Reason: {refuse_reason}\nUncertainty: {uncertainty:.4f}\nBeats Count: {all_beats_count}\nStability: {avg_stability:.4f}\n")
                    logger.info(f"[SafetyGating] Saved failure case artifact to {failure_dir}")
            except Exception as fe:
                logger.error(f"[SafetyGating] Failed to save failure case artifact: {fe}")

            final_label = PredictionLabel(decision_audit["stored_primary_label"])
            risk_level = RiskLevel.UNKNOWN
            recommendation = "Signal quality too poor for reliable analysis. Please check sensor placement, dampen the strap with water, and re-record."
            summary = f"Analysis Refused: {refuse_reason}"
            confidence_val = 0.0
        else:
            # DecisionService is the sole owner of session-level argmax and
            # deterministic class-order tie breaking.
            top_class = decision_audit["display_primary_label"].lower()
            top_prob = avg_probs[top_class]
            confidence_val = float(top_prob)
            
            # Determine Confidence Category (PRIORITY 3)
            if confidence_val >= 0.90:
                conf_category = "Very High"
            elif confidence_val >= 0.75:
                conf_category = "High"
            elif confidence_val >= 0.60:
                conf_category = "Moderate"
            elif confidence_val >= 0.50:
                conf_category = "Low"
            else:
                conf_category = "Uncertain"
            
            # Map label to PredictionLabel enum and set clinical risk
            if top_class == "normal":
                final_label = PredictionLabel.NORMAL
                risk_level = RiskLevel.LOW
                recommendation = "Heart rhythm appears normal. Continue regular wellness checkups."
                summary = f"Hybrid AI analyzed {len(window_analyses)} windows. Normal sinus rhythm detected with {top_prob*100:.1f}% confidence ({conf_category})."
            elif top_class == "af":
                final_label = PredictionLabel.AF
                risk_level = RiskLevel.HIGH
                recommendation = "Urgent: Irregular rhythm consistent with Atrial Fibrillation detected. Please consult a cardiologist immediately."
                summary = f"Hybrid AI detected Atrial Fibrillation with {top_prob*100:.1f}% confidence ({conf_category}). Prompt clinical evaluation recommended."
            elif top_class == "pac":
                final_label = PredictionLabel.PAC
                risk_level = RiskLevel.MODERATE
                recommendation = "Premature Atrial Contractions (PAC) detected. Avoid caffeine and monitor for recurrent symptoms."
                summary = f"Hybrid AI detected PAC arrhythmia ({top_prob*100:.1f}% confidence, {conf_category}). Often benign but warrants observation."
            else: # pvc
                final_label = PredictionLabel.PVC
                risk_level = RiskLevel.MODERATE
                recommendation = "Premature Ventricular Contractions (PVC) detected. Consult a physician if experiencing palpitations."
                summary = f"Hybrid AI detected PVC arrhythmia ({top_prob*100:.1f}% confidence, {conf_category}). Recommended follow-up ECG assessment."

            # Compute avg_heart_rate from all rr_features for this session early
            all_hr_values = [
                wa["morphology_features"].get("beats_indices", [])
                for wa in window_analyses
            ]
            all_rr_secs = []
            for beats_in_win in all_hr_values:
                if len(beats_in_win) >= 2:
                    rrs = np.diff(beats_in_win) / 100.0  # samples → seconds @ 100Hz
                    all_rr_secs.extend(rrs.tolist())

            if all_rr_secs:
                avg_rr = float(np.mean(all_rr_secs))
                computed_hr = round(60.0 / avg_rr, 1) if avg_rr > 0 else None
            else:
                computed_hr = None

            # --- Clinical Gemini LLM Integration ---
            from services.gemini_service import GeminiService
            from datetime import date
            
            try:
                session_row = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
                from database.models import User
                user_record = db.query(User).filter(User.user_id == session_row.user_id).first() if session_row else None
                user_age = None
                user_gender = "Unknown"
                if user_record:
                    user_gender = user_record.gender or "Unknown"
                    if user_record.date_of_birth:
                        today = date.today()
                        user_age = today.year - user_record.date_of_birth.year - ((today.month, today.day) < (user_record.date_of_birth.month, user_record.date_of_birth.day))
                
                # Fetch maximum values across windows
                p_abn_max = float(max(wa["morphology_features"]["p_abn_max"] for wa in window_analyses)) if window_analyses else 0.0
                qrs_abn_ratio = float(max(wa["morphology_features"]["qrs_abn_ratio"] for wa in window_analyses)) if window_analyses else 0.0
                t_abn_max = float(max(wa["morphology_features"]["t_abn_max"] for wa in window_analyses)) if window_analyses else 0.0
                
                # Call LLM Service
                llm_explanation = GeminiService.generate_clinical_explanation(
                    age=user_age,
                    gender=user_gender,
                    predicted_label=final_label,
                    confidence=confidence_val,
                    p_abn_max=p_abn_max,
                    qrs_abn_ratio=qrs_abn_ratio,
                    t_abn_max=t_abn_max,
                    avg_hr=computed_hr or 70.0
                )
                
                if llm_explanation:
                    recommendation = llm_explanation
                    logger.info("[InferenceService] Overwrote recommendation with Gemini LLM explanation.")
            except Exception as le:
                logger.error(f"[InferenceService] Failed to obtain LLM explanation (falling back to static template): {le}")

        if safety_audit["warnings"]:
            warning_text = " | ".join(safety_audit["warnings"])
            summary = f"{summary} Warning: {warning_text}."
            
        session_result = SessionResult(
            result_id=f"res_{uuid.uuid4().hex[:8]}",
            session_id=session_id,
            final_label=final_label,
            final_confidence=confidence_val,
            consistency_score=1.0 - uncertainty,
            uncertainty_score=uncertainty,
            recommendation=recommendation,
            risk_level=risk_level,
            report_summary=summary,
            safety_gate_version=safety_audit["gate_version"],
            safety_decision=safety_audit["decision"],
            safety_failed_gates_json=json.dumps(safety_audit["failed_gates"]),
            safety_warnings_json=json.dumps(safety_audit["warnings"], ensure_ascii=False),
            safety_audit_json=json.dumps(safety_audit, ensure_ascii=False, sort_keys=True),
            decision_contract_version=decision_audit["contract_version"],
            decision_mode=decision_audit["decision_mode"],
            decision_artifact_sha256=decision_audit["artifact_sha256"],
            secondary_alerts_json=json.dumps(decision_audit["secondary_alerts"]),
        )
        db.add(session_result)

        # ─────────────────────────────────────────────────────
        # Update ecg_sessions with computed avg_heart_rate and signal_quality
        # ─────────────────────────────────────────────────────

        # Determine signal_quality label from confidence + stability
        if confidence_val >= 0.90 and avg_stability >= 0.80:
            computed_quality = "Excellent"
        elif confidence_val >= 0.75 and avg_stability >= 0.60:
            computed_quality = "Good"
        elif confidence_val >= 0.60:
            computed_quality = "Fair"
        else:
            computed_quality = "Poor"

        # Apply update to the ecg_sessions row
        session_row = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if session_row:
            session_row.avg_heart_rate = computed_hr
            session_row.signal_quality = computed_quality
            logger.info(
                f"[InferenceService] Updated ecg_sessions: "
                f"avg_hr={computed_hr} bpm, signal_quality={computed_quality}"
            )
        return bool(refuse_reason)
