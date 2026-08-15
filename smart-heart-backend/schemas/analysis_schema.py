from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import List, Optional
from .common_schema import RiskLevel, PredictionLabel, SessionStatus
from .window_schema import WindowAnalysisSchema, LateFusionSchema
from .alert_schema import AttentionAlertSchema

class SummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    prediction_label: PredictionLabel
    risk_level: RiskLevel
    recommendation: Optional[str] = None
    reasoning_message: Optional[str] = None
    consistency_score: float = Field(..., ge=0.0, le=1.0)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    uncertainty_score: float = Field(..., ge=0.0, le=1.0)
    warnings: List[str] = Field(default_factory=list)
    result_valid: bool = True
    display_primary_label: Optional[PredictionLabel] = None
    # Decision decisiveness: top class probability minus the runner-up (session mean).
    margin: Optional[float] = None

class ProbabilityRawSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    normal_prob: float = Field(..., ge=0.0, le=1.0)
    af_prob: float = Field(..., ge=0.0, le=1.0)
    pvc_prob: float = Field(..., ge=0.0, le=1.0)
    pac_prob: float = Field(..., ge=0.0, le=1.0)

class ProbabilityCalibratedSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    normal_prob_cal: float = Field(..., ge=0.0, le=1.0)
    af_prob_cal: float = Field(..., ge=0.0, le=1.0)
    pvc_prob_cal: float = Field(..., ge=0.0, le=1.0)
    pac_prob_cal: float = Field(..., ge=0.0, le=1.0)

class ProbabilitySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    raw: ProbabilityRawSchema
    calibrated: ProbabilityCalibratedSchema


class DecisionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    contract_version: str
    artifact_sha256: str
    decision_mode: str
    probability_source: str
    result_valid: bool
    display_primary_label: Optional[PredictionLabel] = None
    secondary_alerts: List[str] = Field(default_factory=list)
    secondary_probability_thresholds_enabled: bool = False
    multi_label_decision_enabled: bool = False
    probabilities_visibility: str
    raw_ecg_available_to_authorized_viewers: bool = True

class PipelineStatusSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    signal_quality: str
    beat_detection: str
    morphology_consistency: str
    safety_gate: str
    safety_gate_version: Optional[str] = None
    failed_safety_gates: List[str] = Field(default_factory=list)
    # Which of the four gates this response can actually speak to. Consumers must
    # not read "absent from failed_safety_gates" as "passed": sessions recorded
    # before the structured safety audit have no per-gate row at all, so a gate
    # missing from BOTH lists is unknown, not passed.
    safety_gates_evaluated: List[str] = Field(default_factory=list)
    # "recorded" = the audit stored at inference time; "derived" = re-evaluated at
    # read time from stored inputs; "unavailable" = nothing left to evaluate.
    safety_gates_source: str = "recorded"
    safety_warnings: List[str] = Field(default_factory=list)

class BeatMorphologySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    p_abnormality_avg: float
    qrs_abnormality_avg: float
    t_abnormality_avg: float


class AIAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    analysis_id: str
    session_id: str
    user_id: str
    patient_name: Optional[str] = None
    patient_email: Optional[str] = None
    patient_phone: Optional[str] = None
    patient_gender: Optional[str] = None
    patient_age: Optional[int] = None
    model_version: str
    status: SessionStatus
    created_at: datetime
    
    summary: SummarySchema
    probabilities: Optional[ProbabilitySchema] = None
    decision: DecisionSchema
    attention_alert: Optional[AttentionAlertSchema] = None
    pipeline_status: PipelineStatusSchema
    beat_morphology: Optional[BeatMorphologySchema] = None
    window_details: List[WindowAnalysisSchema]
    late_fusion: Optional[LateFusionSchema] = None
