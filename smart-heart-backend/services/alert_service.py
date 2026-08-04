import hashlib
import json
import uuid
from pathlib import Path
from typing import Iterable, Optional

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.models import AccessPermission, Alert, EcgSession, SessionResult, User


class AlertService:
    """Creates non-diagnostic, in-app attention records from validated risk output."""

    ALERT_TYPE = "high_risk_attention"
    SOURCE = "clinical_safety_gate"
    CONTRACT_PATH = Path(__file__).resolve().parents[1] / "smartheart_hybrid_engine_v1" / "operational" / "alert_processing_contract.json"

    @classmethod
    def load_contract(cls):
        raw = cls.CONTRACT_PATH.read_bytes()
        contract = json.loads(raw.decode("utf-8"))
        required = {
            "contract_version": "smartheart-alert-processing-v1.0.0",
            "alert_type": cls.ALERT_TYPE,
            "trigger": {
                "session_status": "completed",
                "safety_decision": "PASSED",
                "risk_level": "High",
            },
            "delivery": "in_app_polling",
        }
        for field, expected in required.items():
            if contract.get(field) != expected:
                raise ValueError(f"Invalid alert processing contract field: {field}")
        if contract.get("processing_states") != ["uploaded", "processing", "completed", "refused", "failed"]:
            raise ValueError("Invalid processing state order in alert processing contract")
        if not isinstance(contract.get("processing_stale_after_seconds"), int) or contract["processing_stale_after_seconds"] <= 0:
            raise ValueError("processing_stale_after_seconds must be a positive integer")
        return contract, hashlib.sha256(raw).hexdigest()

    @classmethod
    def alert_key(cls, session_id: str) -> str:
        return f"{session_id}:{cls.ALERT_TYPE}:v1"

    @classmethod
    def reconcile_for_session(cls, db: Session, session: EcgSession) -> Optional[Alert]:
        result = session.session_result
        raw_status = getattr(session.status, "value", session.status)
        eligible = (
            str(raw_status).lower() == "completed"
            and result is not None
            and result.safety_decision == "PASSED"
            and result.risk_level == "High"
        )
        if not eligible:
            return None

        contract, artifact_sha256 = cls.load_contract()

        key = cls.alert_key(session.session_id)
        existing = db.query(Alert).filter(Alert.alert_key == key).first()
        if existing:
            return existing

        alert = Alert(
            alert_id=f"alert_{uuid.uuid4().hex}",
            alert_key=key,
            user_id=session.user_id,
            session_id=session.session_id,
            alert_type=cls.ALERT_TYPE,
            severity="attention",
            title="ECG session requires attention",
            message="A valid ECG assessment was categorized as high risk. Please have an authorized clinician review the ECG and assessment.",
            status="open",
            source=cls.SOURCE,
            contract_version=contract["contract_version"],
            contract_artifact_sha256=artifact_sha256,
        )
        # Insert inside a savepoint so a concurrent writer racing on the unique
        # alert_key rolls back only this insert, not the surrounding inference
        # transaction. On conflict, return the alert the other writer created.
        try:
            with db.begin_nested():
                db.add(alert)
                db.flush()
        except IntegrityError:
            return db.query(Alert).filter(Alert.alert_key == key).first()
        return alert

    @staticmethod
    def visible_patient_ids(db: Session, viewer: User) -> Iterable[str]:
        if viewer.role_id == "role_patient":
            return [viewer.user_id]
        permissions = db.query(AccessPermission).filter(
            AccessPermission.viewer_user_id == viewer.user_id
        ).all()
        return [permission.owner_user_id for permission in permissions]

    @classmethod
    def list_visible(cls, db: Session, viewer: User, open_only: bool = False):
        query = db.query(Alert).filter(Alert.user_id.in_(cls.visible_patient_ids(db, viewer)))
        if open_only:
            query = query.filter(Alert.status == "open")
        return query.order_by(Alert.alert_time.desc()).all()
