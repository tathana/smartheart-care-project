from datetime import datetime, timedelta, timezone
from typing import Optional

from database.models import EcgSession
from schemas.alert_schema import ProcessingStatusSchema
from schemas.common_schema import SessionStatus, coerce_enum


class ProcessingStatusService:
    """Owns the externally visible lifecycle of an ECG processing job."""

    DEFAULT_MESSAGES = {
        SessionStatus.UPLOADED: "ECG uploaded; analysis is queued.",
        SessionStatus.PROCESSING: "AI analysis is in progress.",
        SessionStatus.COMPLETED: "Analysis completed.",
        SessionStatus.REFUSED: "AI result unavailable because the signal did not pass the safety gate.",
        SessionStatus.FAILED: "Analysis could not be completed. Please retry or contact support.",
    }
    TERMINAL = {SessionStatus.COMPLETED, SessionStatus.REFUSED, SessionStatus.FAILED}

    @classmethod
    def transition(
        cls, session: EcgSession, target: SessionStatus, message: Optional[str] = None
    ) -> None:
        now = datetime.now(timezone.utc)
        session.status = target.value
        session.status_message = message or cls.DEFAULT_MESSAGES[target]
        session.status_updated_at = now
        if target == SessionStatus.PROCESSING:
            session.processing_started_at = now
            session.processing_finished_at = None
        elif target in cls.TERMINAL:
            session.processing_finished_at = now

    @classmethod
    def serialize(cls, session: EcgSession) -> ProcessingStatusSchema:
        # Tolerate legacy rows that stored the status as an enum repr.
        status = coerce_enum(SessionStatus, session.status, SessionStatus.FAILED)
        now = datetime.now(timezone.utc)
        from services.alert_service import AlertService
        contract, _ = AlertService.load_contract()
        stale_after = timedelta(seconds=contract["processing_stale_after_seconds"])
        updated_at = session.status_updated_at
        if updated_at is not None and updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        stalled = (
            status == SessionStatus.PROCESSING
            and updated_at is not None
            and now - updated_at > stale_after
        )
        return ProcessingStatusSchema(
            session_id=session.session_id,
            status=status,
            message=session.status_message or cls.DEFAULT_MESSAGES[status],
            status_updated_at=session.status_updated_at,
            processing_started_at=session.processing_started_at,
            processing_finished_at=session.processing_finished_at,
            terminal=status in cls.TERMINAL,
            retryable=status in {SessionStatus.REFUSED, SessionStatus.FAILED},
            stalled=stalled,
        )
