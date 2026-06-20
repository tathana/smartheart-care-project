from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import List, Optional
from .common_schema import RiskLevel, PredictionLabel, SessionStatus
from .window_schema import WindowAnalysisSchema

class SummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    prediction_label: PredictionLabel
    risk_level: RiskLevel
    recommendation: Optional[str] = None
    reasoning_message: Optional[str] = None
    consistency_score: float = Field(..., ge=0.0, le=1.0)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    uncertainty_score: float = Field(..., ge=0.0, le=1.0)

class ProbabilityRawSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    normal_prob: float = Field(..., ge=0.0, le=1.0)
    af_prob: float = Field(..., ge=0.0, le=1.0)
    pac_prob: float = Field(..., ge=0.0, le=1.0)
    pvc_prob: float = Field(..., ge=0.0, le=1.0)

class ProbabilityCalibratedSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    normal_prob_cal: float = Field(..., ge=0.0, le=1.0)
    af_prob_cal: float = Field(..., ge=0.0, le=1.0)
    pac_prob_cal: float = Field(..., ge=0.0, le=1.0)
    pvc_prob_cal: float = Field(..., ge=0.0, le=1.0)

class ProbabilitySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    raw: ProbabilityRawSchema
    calibrated: ProbabilityCalibratedSchema

class PipelineStatusSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    signal_quality: str
    beat_detection: str
    morphology_consistency: str
    safety_gate: str

class BeatMorphologySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    p_abnormality_avg: float
    qrs_abnormality_avg: float
    t_abnormality_avg: float

class LateFusionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rhythm_features: List[float]
    morphology_features: List[float]
    rhythm_contribution: float
    morphology_contribution: float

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
    probabilities: ProbabilitySchema
    pipeline_status: PipelineStatusSchema
    beat_morphology: BeatMorphologySchema
    window_details: List[WindowAnalysisSchema]
    late_fusion: Optional[LateFusionSchema] = None

