import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.base import Base
from database.models import AccessPermission, Alert, EcgSession, Role, SessionResult, User
from schemas.common_schema import SessionStatus
from services.alert_service import AlertService
from services.processing_status_service import ProcessingStatusService
import main


class AiRound9AlertProcessingTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.db = self.Session()
        for role_id in ("role_patient", "role_doctor", "role_caregiver"):
            self.db.add(Role(role_id=role_id, role_name=role_id))
        self.patient = User(
            user_id="p1", role_id="role_patient", email="p1@test.local", password_hash="x"
        )
        self.doctor = User(
            user_id="d1", role_id="role_doctor", email="d1@test.local", password_hash="x"
        )
        self.other_doctor = User(
            user_id="d2", role_id="role_doctor", email="d2@test.local", password_hash="x"
        )
        self.db.add_all([self.patient, self.doctor, self.other_doctor])
        self.db.add(AccessPermission(
            permission_id="perm1", owner_user_id="p1", viewer_user_id="d1", permission_type="view"
        ))
        now = datetime.now(timezone.utc)
        self.session = EcgSession(
            session_id="s1", user_id="p1", start_time=now, end_time=now + timedelta(seconds=10),
            status="completed", status_message="Analysis completed."
        )
        self.result = SessionResult(
            result_id="r1", session_id="s1", final_label="AF", final_confidence=0.8,
            consistency_score=0.9, uncertainty_score=0.2, risk_level="High",
            safety_decision="PASSED"
        )
        self.db.add_all([self.session, self.result])
        self.db.commit()
        self.db.refresh(self.session)

        def override_get_db():
            db = self.Session()
            try:
                yield db
            finally:
                db.close()

        self.current_user = {"value": SimpleNamespace(user_id="p1", role_id="role_patient")}
        main.app.dependency_overrides[main.get_db] = override_get_db
        main.app.dependency_overrides[main.get_current_user] = lambda: self.current_user["value"]
        self.client = TestClient(main.app)

    def tearDown(self):
        self.client.close()
        main.app.dependency_overrides.clear()
        self.db.close()
        self.engine.dispose()

    def test_high_risk_valid_result_creates_one_idempotent_alert(self):
        first = AlertService.reconcile_for_session(self.db, self.session)
        second = AlertService.reconcile_for_session(self.db, self.session)
        self.db.commit()
        self.assertEqual(first.alert_id, second.alert_id)
        self.assertEqual(self.db.query(Alert).count(), 1)
        self.assertEqual(first.alert_key, "s1:high_risk_attention:v1")
        self.assertEqual(first.contract_version, "smartheart-alert-processing-v1.0.0")
        self.assertEqual(len(first.contract_artifact_sha256), 64)

    def test_refused_result_never_creates_high_risk_alert(self):
        self.session.status = "refused"
        self.result.safety_decision = "REFUSED"
        self.assertIsNone(AlertService.reconcile_for_session(self.db, self.session))

    def test_moderate_result_never_creates_high_risk_alert(self):
        self.result.risk_level = "Moderate"
        self.assertIsNone(AlertService.reconcile_for_session(self.db, self.session))

    def test_alert_visibility_requires_owner_or_permission(self):
        AlertService.reconcile_for_session(self.db, self.session)
        self.db.commit()
        self.assertEqual(len(AlertService.list_visible(self.db, self.patient)), 1)
        self.assertEqual(len(AlertService.list_visible(self.db, self.doctor)), 1)
        self.assertEqual(len(AlertService.list_visible(self.db, self.other_doctor)), 0)

    def test_processing_lifecycle_has_terminal_and_retry_contract(self):
        ProcessingStatusService.transition(self.session, SessionStatus.PROCESSING)
        processing = ProcessingStatusService.serialize(self.session)
        self.assertFalse(processing.terminal)
        self.assertFalse(processing.retryable)
        self.assertFalse(processing.stalled)
        self.assertIsNotNone(processing.processing_started_at)

        ProcessingStatusService.transition(self.session, SessionStatus.FAILED)
        failed = ProcessingStatusService.serialize(self.session)
        self.assertTrue(failed.terminal)
        self.assertTrue(failed.retryable)
        self.assertIsNotNone(failed.processing_finished_at)
        self.assertNotIn("Traceback", failed.message)

    def test_processing_status_reports_stalled_job(self):
        ProcessingStatusService.transition(self.session, SessionStatus.PROCESSING)
        self.session.status_updated_at = datetime.now(timezone.utc) - timedelta(minutes=16)
        self.assertTrue(ProcessingStatusService.serialize(self.session).stalled)

    def test_contract_rejects_threshold_and_diagnostic_semantics(self):
        contract, artifact_sha = AlertService.load_contract()
        self.assertNotIn("threshold", contract["trigger"])
        self.assertEqual(contract["delivery"], "in_app_polling")
        self.assertIn("diagnosis", contract["prohibited_claims"])
        self.assertEqual(len(artifact_sha), 64)

    def test_status_endpoint_is_pollable_before_analysis_response(self):
        self.session.status = "processing"
        self.session.status_message = "AI analysis is in progress."
        self.db.commit()
        response = self.client.get("/v1/sessions/s1/status")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "processing")
        self.assertFalse(body["terminal"])
        self.assertEqual(body["message"], "AI analysis is in progress.")

    def test_alert_endpoint_enforces_sharing_permission(self):
        AlertService.reconcile_for_session(self.db, self.session)
        self.db.commit()
        self.current_user["value"] = SimpleNamespace(user_id="d1", role_id="role_doctor")
        allowed = self.client.get("/v1/alerts")
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(len(allowed.json()["alerts"]), 1)

        self.current_user["value"] = SimpleNamespace(user_id="d2", role_id="role_doctor")
        hidden = self.client.get("/v1/alerts")
        self.assertEqual(hidden.status_code, 200)
        self.assertEqual(hidden.json()["alerts"], [])
        denied_status = self.client.get("/v1/sessions/s1/status")
        self.assertEqual(denied_status.status_code, 403)


if __name__ == "__main__":
    unittest.main()
