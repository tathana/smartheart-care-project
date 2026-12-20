import logging
import json
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from database.models import Alert, EcgSession, SessionResult, EcgWindow, AiAnalysis
from schemas.analysis_schema import (
    AIAnalysisResponse, 
    SummarySchema, 
    ProbabilitySchema, 
    ProbabilityRawSchema, 
    ProbabilityCalibratedSchema,
    LateFusionSchema
)
from schemas.window_schema import WindowAnalysisSchema
from schemas.common_schema import PredictionLabel, RiskLevel, coerce_enum

logger = logging.getLogger(__name__)

class AnalysisService:
    """
    Handles retrieval of AI Analysis results.
    Bridges the gap between Database ORM and Pydantic API Contracts.
    """

    SAFETY_GATE_IDS = ("flatline", "mobile_sqi", "beats_count", "stability")

    @staticmethod
    def _reconstruct_safety_gates(db: Session, session, windows) -> tuple[list, list]:
        """Re-evaluate the safety gates whose inputs are still stored.

        Sessions written before the structured safety audit have an empty
        failed-gates list even though they were refused, and the dashboard used
        to render that as "all four passed" on a refused result. Rather than
        guess, re-run the contract on the inputs the database still holds and
        report exactly which gates that covers.

        `flatline` is never reconstructed: it needs the raw waveform, which this
        read path deliberately does not load.

        Returns (failed_gate_ids, evaluated_gate_ids).
        """
        from sqlalchemy import func
        from database.models import EcgBeat, WindowMorphologyFeature
        from services.safety_gate_service import SafetyGateService

        try:
            config, _ = SafetyGateService.load_config()
            thresholds = config["thresholds"]
        except Exception:
            logger.warning("Safety gate artifact unreadable; skipping gate reconstruction")
            return [], []

        failed, evaluated = [], []

        # mobile_sqi — stored on the session at upload time.
        if session.reliability_score is not None:
            evaluated.append("mobile_sqi")
            if float(session.reliability_score) < float(thresholds["mobile_sqi_min"]):
                failed.append("mobile_sqi")

        window_ids = [w.window_id for w in windows]
        if window_ids:
            beats_count = db.query(func.count(EcgBeat.beat_id)).filter(
                EcgBeat.window_id.in_(window_ids)
            ).scalar() or 0
            evaluated.append("beats_count")
            if int(beats_count) < int(thresholds["beats_count_min"]):
                failed.append("beats_count")

            stability = db.query(func.avg(WindowMorphologyFeature.morphology_stability)).filter(
                WindowMorphologyFeature.window_id.in_(window_ids)
            ).scalar()
            if stability is not None:
                evaluated.append("stability")
                if float(stability) < float(thresholds["stability_min"]):
                    failed.append("stability")

        return failed, evaluated

    @staticmethod
    def get_analysis_by_session_id(
        db: Session, session_id: str, viewer_role: str = "role_patient"
    ) -> AIAnalysisResponse:
        logger.info(f"Retrieving AI analysis for session: {session_id}")
        
        # 1. Fetch Session Metadata
        session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if not session:
            logger.warning(f"Session not found: {session_id}")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
            
        # Fetch Patient Information
        from database.models import User
        patient = db.query(User).filter(User.user_id == session.user_id).first()
        
        patient_name = patient.full_name if patient else "Unknown"
        patient_email = patient.email if patient else "Unknown"
        patient_phone = patient.phone if patient else "Unknown"
        patient_gender = patient.gender if patient else "Unknown"
        
        patient_age = None
        if patient and patient.date_of_birth:
            from datetime import date
            today = date.today()
            patient_age = today.year - patient.date_of_birth.year - ((today.month, today.day) < (patient.date_of_birth.month, patient.date_of_birth.day))

        # 2. Fetch Session Result (Aggregated Summary)
        session_result = db.query(SessionResult).filter(SessionResult.session_id == session_id).first()
        if not session_result:
            logger.warning(f"Analysis result not found for session: {session_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Analysis not yet ready or failed for this session"
            )
            
        # 3. Fetch Windows and their specific AI Analysis (Hierarchical)
        windows = db.query(EcgWindow).filter(EcgWindow.session_id == session_id).order_by(EcgWindow.window_start).all()
        
        window_details = []
        first_ai = None
        ai_rows = []
        
        from database.models import EcgBeat, BeatAnalysis
        for w in windows:
            # Note: In real production, this could be optimized with a JOIN query
            ai = db.query(AiAnalysis).filter(AiAnalysis.window_id == w.window_id).first()
            if ai:
                if first_ai is None:
                    first_ai = ai
                ai_rows.append(ai)
                
                abnormal_beat_count = db.query(EcgBeat).join(
                    BeatAnalysis, EcgBeat.beat_id == BeatAnalysis.beat_id
                ).filter(
                    EcgBeat.window_id == w.window_id,
                    BeatAnalysis.beat_label == "Abnormal"
                ).count()
                
                late_fusion_obj = AnalysisService._calculate_window_late_fusion(db, w, ai)
                
                window_details.append(
                    WindowAnalysisSchema(
                        window_id=w.window_id,
                        window_start=w.window_start,
                        window_end=w.window_end,
                        prediction_label=ai.prediction_label,
                        confidence_score=ai.confidence_score,
                        abnormal_beat_count=abnormal_beat_count,
                        rr_feature=w.rr_feature,
                        ai_analysis=ai,
                        late_fusion=late_fusion_obj
                    )
                )

        if not first_ai:
            logger.warning(f"No window analysis data found for session: {session_id}. Generating fallback default schema.")
            model_version = "hybrid_v1"
            probabilities_obj = ProbabilitySchema(
                raw=ProbabilityRawSchema(normal_prob=0.0, af_prob=0.0, pvc_prob=0.0, pac_prob=0.0),
                calibrated=ProbabilityCalibratedSchema(normal_prob_cal=0.0, af_prob_cal=0.0, pvc_prob_cal=0.0, pac_prob_cal=0.0)
            )
        else:
            model_version = first_ai.model_version
            # SessionResult uses the mean of final calibrated probabilities across
            # windows. The API must expose the same probability source so argmax
            # and the displayed indicators cannot disagree on multi-window sessions.
            count_ai = len(ai_rows)
            probabilities_obj = ProbabilitySchema(
                raw=ProbabilityRawSchema(
                    normal_prob=sum(row.normal_prob for row in ai_rows) / count_ai,
                    af_prob=sum(row.af_prob for row in ai_rows) / count_ai,
                    pvc_prob=sum(row.pvc_prob for row in ai_rows) / count_ai,
                    pac_prob=sum(row.pac_prob for row in ai_rows) / count_ai,
                ),
                calibrated=ProbabilityCalibratedSchema(
                    normal_prob_cal=sum(row.normal_prob_cal for row in ai_rows) / count_ai,
                    af_prob_cal=sum(row.af_prob_cal for row in ai_rows) / count_ai,
                    pvc_prob_cal=sum(row.pvc_prob_cal for row in ai_rows) / count_ai,
                    pac_prob_cal=sum(row.pac_prob_cal for row in ai_rows) / count_ai,
                )
            )

        # 3.5 Calculate Beat Morphology Averages and Pipeline Status
        from database.models import EcgBeat, BeatAnalysis
        from sqlalchemy import func
        
        # Calculate averages directly using SQL functions
        if windows:
            avg_morph = db.query(
                func.avg(BeatAnalysis.p_abnormality).label('p_avg'),
                func.avg(BeatAnalysis.qrs_abnormality).label('qrs_avg'),
                func.avg(BeatAnalysis.t_abnormality).label('t_avg')
            ).join(EcgBeat).filter(EcgBeat.window_id.in_([w.window_id for w in windows])).first()

            p_avg = float(avg_morph.p_avg or 0.0) if avg_morph else 0.0
            qrs_avg = float(avg_morph.qrs_avg or 0.0) if avg_morph else 0.0
            t_avg = float(avg_morph.t_avg or 0.0) if avg_morph else 0.0
        else:
            p_avg, qrs_avg, t_avg = 0.0, 0.0, 0.0

        # Infer pipeline status
        if session_result.safety_decision:
            safety_gate = "Failed" if session_result.safety_decision == "REFUSED" else "Passed"
        else:
            # Backward compatibility for session rows created before Round 5 migration.
            safety_gate = "Passed" if str(session.status).lower() not in ("refused", "sessionstatus.refused") else "Failed"
        try:
            safety_warnings = json.loads(session_result.safety_warnings_json or "[]")
            failed_safety_gates = json.loads(session_result.safety_failed_gates_json or "[]")
        except (TypeError, json.JSONDecodeError):
            logger.warning("Invalid stored safety audit JSON for session %s", session_id)
            safety_warnings = []
            failed_safety_gates = []
        safety_decision = "REFUSED" if safety_gate == "Failed" else "PASSED"

        # A refused session with no recorded audit predates the structured gate
        # contract. Reconstruct what the stored inputs can still prove instead of
        # letting the consumer infer "not listed as failed" == "passed".
        safety_gates_evaluated = list(AnalysisService.SAFETY_GATE_IDS)
        safety_gates_source = "recorded"
        if safety_gate == "Failed" and not failed_safety_gates and not session_result.safety_gate_version:
            failed_safety_gates, safety_gates_evaluated = AnalysisService._reconstruct_safety_gates(
                db, session, windows
            )
            safety_gates_source = "derived" if safety_gates_evaluated else "unavailable"

        from services.decision_service import DecisionService
        session_calibrated_probabilities = {
            "normal": probabilities_obj.calibrated.normal_prob_cal,
            "af": probabilities_obj.calibrated.af_prob_cal,
            "pvc": probabilities_obj.calibrated.pvc_prob_cal,
            "pac": probabilities_obj.calibrated.pac_prob_cal,
        }
        _sorted_probs = sorted(session_calibrated_probabilities.values(), reverse=True)
        decision_margin = float(_sorted_probs[0] - _sorted_probs[1]) if len(_sorted_probs) >= 2 else None
        decision = DecisionService.decide(
            session_calibrated_probabilities, safety_decision
        )
        stored_decision_fields = (
            session_result.decision_contract_version,
            session_result.decision_mode,
            session_result.decision_artifact_sha256,
        )
        if any(stored_decision_fields) and stored_decision_fields != (
            decision["contract_version"],
            decision["decision_mode"],
            decision["artifact_sha256"],
        ):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Stored decision contract audit does not match the active artifact",
            )
        doctor_audit = viewer_role == "role_doctor"
        expose_probabilities = decision["result_valid"] or doctor_audit
        morph_consistency = "High" if session_result.consistency_score >= 0.8 else ("Moderate" if session_result.consistency_score >= 0.5 else "Low")
        
        # Calculate Session-Level Late Fusion as average of all windows
        rhythm_avgs = [0.0] * 4
        morph_avgs = [0.0] * 16
        contrib_rhythm = 0.0
        contrib_morph = 0.0
        count_wins = 0

        for detail in window_details:
            lf = detail.late_fusion
            if lf:
                count_wins += 1
                for idx in range(4):
                    rhythm_avgs[idx] += lf.rhythm_features[idx]
                for idx in range(16):
                    morph_avgs[idx] += lf.morphology_features[idx]
                contrib_rhythm += lf.rhythm_contribution
                contrib_morph += lf.morphology_contribution

        if count_wins > 0:
            rhythm_features = [r / count_wins for r in rhythm_avgs]
            morphology_features = [m / count_wins for m in morph_avgs]
            rhythm_contribution = contrib_rhythm / count_wins
            morphology_contribution = contrib_morph / count_wins
        else:
            # Fallback
            rhythm_features = [0.5, 0.0, 0.0, 0.0]
            morphology_features = [0.0] * 16
            rhythm_contribution = 0.50
            morphology_contribution = 0.50

        from schemas.analysis_schema import PipelineStatusSchema, BeatMorphologySchema, LateFusionSchema

        # 4. Build Dashboard-Ready Pydantic Response
        from schemas.analysis_schema import DecisionSchema
        attention_alert = db.query(Alert).filter(
            Alert.session_id == session_id,
            Alert.alert_type == "high_risk_attention",
            Alert.status == "open",
        ).first()

        return AIAnalysisResponse(
            analysis_id=session_result.result_id,
            session_id=session_id,
            user_id=session.user_id,
            patient_name=patient_name,
            patient_email=patient_email,
            patient_phone=patient_phone,
            patient_gender=patient_gender,
            patient_age=patient_age,
            model_version=model_version,
            status=session.status,
            created_at=session_result.created_at,
            summary=SummarySchema(
                prediction_label=coerce_enum(PredictionLabel, session_result.final_label, PredictionLabel.UNKNOWN),
                risk_level=coerce_enum(RiskLevel, session_result.risk_level, RiskLevel.UNKNOWN),
                recommendation=session_result.recommendation,
                reasoning_message=session_result.report_summary,
                consistency_score=session_result.consistency_score,
                confidence_score=session_result.final_confidence,
                uncertainty_score=session_result.uncertainty_score,
                warnings=safety_warnings,
                result_valid=decision["result_valid"],
                display_primary_label=decision["display_primary_label"],
                margin=decision_margin if decision["result_valid"] else None,
            ),
            probabilities=probabilities_obj if expose_probabilities else None,
            decision=DecisionSchema(
                contract_version=decision["contract_version"],
                artifact_sha256=decision["artifact_sha256"],
                decision_mode=decision["decision_mode"],
                probability_source=decision["probability_source"],
                result_valid=decision["result_valid"],
                display_primary_label=decision["display_primary_label"],
                secondary_alerts=decision["secondary_alerts"],
                secondary_probability_thresholds_enabled=decision[
                    "secondary_probability_thresholds_enabled"
                ],
                multi_label_decision_enabled=decision["multi_label_decision_enabled"],
                probabilities_visibility=decision["probabilities_visibility"],
                raw_ecg_available_to_authorized_viewers=decision[
                    "raw_ecg_available_to_authorized_viewers"
                ],
            ),
            attention_alert=attention_alert,
            pipeline_status=PipelineStatusSchema(
                signal_quality=session.signal_quality or "Unknown",
                beat_detection="Stable",
                morphology_consistency=morph_consistency,
                safety_gate=safety_gate,
                safety_gate_version=session_result.safety_gate_version,
                failed_safety_gates=failed_safety_gates,
                safety_gates_evaluated=safety_gates_evaluated,
                safety_gates_source=safety_gates_source,
                safety_warnings=safety_warnings,
            ),
            # Beat-level AI morphology is an inference output, so it is withheld on
            # refused sessions for non-doctor viewers (same rule as probabilities).
            beat_morphology=BeatMorphologySchema(
                p_abnormality_avg=p_avg,
                qrs_abnormality_avg=qrs_avg,
                t_abnormality_avg=t_avg,
            ) if expose_probabilities else None,
            window_details=window_details if expose_probabilities else [],
            late_fusion=LateFusionSchema(
                rhythm_features=rhythm_features,
                morphology_features=morphology_features,
                rhythm_contribution=rhythm_contribution,
                morphology_contribution=morphology_contribution,
                modality_source=next((d.late_fusion.modality_source for d in window_details if d.late_fusion), "prior"),
            ) if expose_probabilities else None,
        )

    @staticmethod
    def _calculate_window_late_fusion(db: Session, w, ai) -> Optional[LateFusionSchema]:
        if not ai:
            return None
        
        # 1. Rhythm features: 4 values (normal_cal, af_cal, pvc_cal, pac_cal)
        rhythm_features = [
            ai.normal_prob_cal,
            ai.af_prob_cal,
            ai.pvc_prob_cal,
            ai.pac_prob_cal
        ]
        
        prediction = ai.prediction_label
        # Contributions are measured by ablation on the fusion model once the 20-D
        # input is assembled (below). Defaults are only used if ablation cannot run.
        rhythm_contribution, morphology_contribution = 0.5, 0.5
        modality_source = "prior"

        # 2. Morphology features: 16 values
        # Extract beats and compute features dynamically
        from database.models import EcgBeat, BeatAnalysis
        beats = db.query(EcgBeat).join(
            BeatAnalysis, EcgBeat.beat_id == BeatAnalysis.beat_id
        ).filter(EcgBeat.window_id == w.window_id).all()
        
        import pandas as pd
        import numpy as np
        beat_probs = []
        for b in beats:
            ba = b.analysis
            if ba:
                beat_probs.append({
                    "p_prob": ba.p_abnormality,
                    "qrs_prob": ba.qrs_abnormality,
                    "t_prob": ba.t_abnormality
                })
        
        df = pd.DataFrame(beat_probs, columns=["p_prob", "qrs_prob", "t_prob"])
        
        from smartheart_hybrid_engine_v1.fusion.morphology_aggregator import MorphologyAggregator
        import os
        threshold_path = "smartheart_hybrid_engine_v1/thresholds/thresholds_v1.json"
        if os.path.exists(threshold_path):
            aggregator = MorphologyAggregator(threshold_path)
        else:
            class MockAggregator:
                def __init__(self):
                    self.feature_schema = [
                        'num_beats', 
                        'p_max', 'p_mean', 'p_top3_mean', 'p_abnormal_count', 'p_abnormal_ratio',
                        'qrs_max', 'qrs_mean', 'qrs_top3_mean', 'qrs_abnormal_count', 'qrs_abnormal_ratio',
                        't_max', 't_mean', 't_top3_mean', 't_abnormal_count', 't_abnormal_ratio'
                    ]
                def aggregate_window(self, df):
                    features = {'num_beats': len(df)}
                    for c in ['p', 'qrs', 't']:
                        features.update({
                            f'{c}_max': 0.5, f'{c}_mean': 0.5, f'{c}_top3_mean': 0.5,
                            f'{c}_abnormal_count': 0, f'{c}_abnormal_ratio': 0.0
                        })
                    return features
            aggregator = MockAggregator()

        aggregated_dict = aggregator.aggregate_window(df)
        morph_features = [float(aggregated_dict[f]) for f in aggregator.feature_schema]

        # ── Modality attribution via ablation ──────────────────────────────────
        # Run the fusion model three times on the real 20-D input:
        #   full · rhythm block neutralized (0.25 uniform) · morphology block (0.5).
        # The larger the drop in the winning-class probability when a block is
        # removed, the more that block drove this session's decision. This replaces
        # the old fixed-by-label prior and reflects THIS patient. Baselines:
        # 0.25 = "no rhythm opinion" (uniform over 4 classes), 0.5 = the aggregator's
        # missing-value fill for morphology features.
        try:
            from services.model_loader_service import ModelLoaderService
            from scipy.special import expit
            import torch

            # Reuse the fusion model only if some earlier request in this worker
            # already loaded it (e.g. a real inference). Never load it here: this
            # is a read path (viewing a past session), and pulling in the full
            # rhythm+fusion model stack just for this optional attribution is not
            # worth the memory spike on constrained instances. Falls back to the
            # defaults above when nothing is loaded yet.
            loader = ModelLoaderService.get_instance()
            if loader.fusion_model is not None and len(rhythm_features) == 4 and len(morph_features) == 16:
                full_vec = np.asarray(list(rhythm_features) + list(morph_features), dtype=np.float32)

                def _fusion_probs(vec):
                    with torch.no_grad():
                        logits = loader.fusion_model(torch.tensor(vec, dtype=torch.float32).to(loader.device))
                    return expit(np.asarray(logits.cpu().numpy()).reshape(-1))

                class_labels = ["Normal", "AF", "PVC", "PAC"]
                probs_full = _fusion_probs(full_vec)
                ci = class_labels.index(prediction) if prediction in class_labels else int(np.argmax(probs_full))

                rhythm_off = full_vec.copy(); rhythm_off[0:4] = 0.25
                morph_off = full_vec.copy(); morph_off[4:20] = 0.5

                drop_r = max(0.0, float(probs_full[ci] - _fusion_probs(rhythm_off)[ci]))
                drop_m = max(0.0, float(probs_full[ci] - _fusion_probs(morph_off)[ci]))
                total = drop_r + drop_m
                if total > 1e-9:
                    rhythm_contribution = drop_r / total
                    morphology_contribution = drop_m / total
                    modality_source = "ablation"
        except Exception as exc:  # never let attribution break the analysis response
            logger.warning("Modality ablation failed for window %s: %s", getattr(w, "window_id", "?"), exc)

        return LateFusionSchema(
            rhythm_features=rhythm_features,
            morphology_features=morph_features,
            rhythm_contribution=rhythm_contribution,
            morphology_contribution=morphology_contribution,
            modality_source=modality_source,
        )
