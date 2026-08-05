from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, List
from .common_schema import PredictionLabel

class WindowRrFeatureSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    hr_avg: float
    rr_mean: float
    rr_std: float
    rmssd: float
    cv_rr: float

class WindowAiAnalysisSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    normal_prob: float
    af_prob: float
    pvc_prob: float
    pac_prob: float
    normal_prob_cal: float
    af_prob_cal: float
    pvc_prob_cal: float
    pac_prob_cal: float
    consistency_score: float
    entropy_score: float
    confidence_score: float
    uncertainty_score: float
    risk_level: Optional[str]
    prediction_label: PredictionLabel
    reasoning_message: Optional[str]

class LateFusionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rhythm_features: List[float]
    morphology_features: List[float]
    rhythm_contribution: float
    morphology_contribution: float
    # How the contribution split was derived: "ablation" = measured by neutralizing
    # each block on the fusion model (per-session, real); "prior" = fixed fallback.
    modality_source: str = "ablation"

class WindowAnalysisSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    window_id: str
    window_start: datetime
    window_end: datetime
    prediction_label: PredictionLabel
    confidence_score: float
    abnormal_beat_count: int = 0
    rr_feature: Optional[WindowRrFeatureSchema] = None
    ai_analysis: Optional[WindowAiAnalysisSchema] = None
    late_fusion: Optional[LateFusionSchema] = None
