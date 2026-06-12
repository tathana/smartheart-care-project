from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from .common_schema import SessionStatus

class SessionMetadataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: str
    start_time: datetime
    end_time: datetime
    signal_quality: Optional[str] = None
    avg_heart_rate: Optional[float] = None
    storage_uri: Optional[str] = None
    status: SessionStatus
    has_ai_analysis: bool = False
