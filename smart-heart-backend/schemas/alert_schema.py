from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from .common_schema import SessionStatus


class ProcessingStatusSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: str
    status: SessionStatus
    message: str
    status_updated_at: Optional[datetime] = None
    processing_started_at: Optional[datetime] = None
    processing_finished_at: Optional[datetime] = None
    terminal: bool
    retryable: bool
    stalled: bool


class AttentionAlertSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alert_id: str
    session_id: str
    user_id: str
    alert_type: str
    severity: str
    title: str
    message: str
    status: str
    source: str
    contract_version: str
    contract_artifact_sha256: str
    alert_time: datetime
    acknowledged_at: Optional[datetime] = None


class AlertListSchema(BaseModel):
    alerts: List[AttentionAlertSchema] = Field(default_factory=list)
