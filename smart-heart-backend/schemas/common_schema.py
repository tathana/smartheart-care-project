from pydantic import BaseModel
from enum import Enum

class SessionStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUSED = "refused"

class RiskLevel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    UNKNOWN = "Unknown"

class PredictionLabel(str, Enum):
    NORMAL = "Normal"
    AF = "AF"
    PAC = "PAC"
    PVC = "PVC"
    UNKNOWN = "Unknown"

class BaseResponse(BaseModel):
    status: str
    message: str
