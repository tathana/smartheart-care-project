from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
from .common_schema import BaseResponse

class HealthNoteSchema(BaseModel):
    symptom: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None

class SessionUploadRequest(BaseModel):
    session_id: str = Field(..., description="Unique UUID for the session")
    device_id: str = Field(..., description="Unique UUID for the device")
    user_id: str = Field(..., description="Unique UUID for the user")
    start_time: datetime
    end_time: datetime
    source_sampling_rate: int = Field(default=125, description="Original hardware sampling rate")
    mobile_sqi_score: float = Field(..., ge=0.0, le=1.0, description="Signal Quality Index from mobile")
    health_note: Optional[HealthNoteSchema] = None
    ecg_data: List[float] = Field(..., description="Raw ECG float array in mV")

class SessionUploadResponse(BaseResponse):
    session_id: str
