import re
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import List, Optional
from .common_schema import BaseResponse

# session_id is used to build the on-disk storage path. Restrict it to a safe slug
# (letters, digits, dash, underscore) so path-traversal payloads such as
# "../../etc/passwd" are rejected. Real UUIDs from the app satisfy this.
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

class HealthNoteSchema(BaseModel):
    symptom: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None

class SessionUploadRequest(BaseModel):
    session_id: str = Field(..., description="Unique UUID for the session")
    device_id: str = Field(..., description="Unique UUID for the device")
    user_id: str = Field(..., description="Unique UUID for the user")

    @field_validator("session_id")
    @classmethod
    def _validate_session_id(cls, v: str) -> str:
        if not isinstance(v, str) or not _SAFE_ID_RE.match(v):
            raise ValueError(
                "session_id must contain only letters, digits, '-' or '_' (max 128 chars)"
            )
        return v
    start_time: datetime
    end_time: datetime
    source_sampling_rate: int = Field(default=125, description="Original hardware sampling rate")
    mobile_sqi_score: float = Field(..., ge=0.0, le=1.0, description="Signal Quality Index from mobile")
    health_note: Optional[HealthNoteSchema] = None
    ecg_data: List[float] = Field(
        ...,
        description=(
            "Raw device samples. Current Movesense Android path forwards native integer "
            "samples without amplitude conversion; values are not guaranteed to be mV."
        ),
    )

class SessionUploadResponse(BaseResponse):
    session_id: str
