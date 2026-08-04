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
    PVC = "PVC"
    PAC = "PAC"
    UNKNOWN = "Unknown"


def coerce_enum(enum_cls, raw, default=None):
    """Best-effort conversion of a stored value into an enum member.

    Tolerates legacy rows where an enum was persisted as its repr (e.g.
    "SessionStatus.COMPLETED" or "PredictionLabel.AF") instead of its value,
    so read paths do not raise ValueError / return the raw repr string.
    """
    if raw is None:
        return default
    if isinstance(raw, enum_cls):
        return raw
    text = str(raw)
    if "." in text:
        text = text.rsplit(".", 1)[-1]  # strip a "ClassName." repr prefix
    try:
        return enum_cls(text)
    except ValueError:
        for member in enum_cls:
            if member.value.lower() == text.lower() or member.name.lower() == text.lower():
                return member
    return default


class BaseResponse(BaseModel):
    status: str
    message: str
