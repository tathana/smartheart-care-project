import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
from database.base import Base
from database.models import (
    AccessPermission,
    AiAnalysis,
    Device,
    EcgRawReference,
    EcgSession,
    EcgWindow,
    Role,
    SessionResult,
    User,
)
from services.decision_service import DecisionService
from services.storage_service import StorageService


PATIENT_ID = "round8-patient"
DOCTOR_ID = "round8-doctor"
CAREGIVER_ID = "round8-caregiver"
DEVICE_ID = "round8-device"
SESSION_ID = "round8-refused-session"


class AiRound8ApiVisibilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.Session = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="smartheart-round8-")
        cls.storage_patch = patch(
            "services.storage_service.STORAGE_ROOT", cls.temp_dir.name
        )
        cls.storage_patch.start()
        cls._seed()

        def override_get_db():
            db = cls.Session()
            try:
                yield db
            finally:
                db.close()

        cls.current_user = {"value": SimpleNamespace(user_id=PATIENT_ID, role_id="role_patient")}
        main.app.dependency_overrides[main.get_db] = override_get_db
        main.app.dependency_overrides[main.get_current_user] = lambda: cls.current_user["value"]
        cls.client = TestClient(main.app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        main.app.dependency_overrides.clear()
        cls.storage_patch.stop()
        cls.temp_dir.cleanup()
        cls.engine.dispose()

    @classmethod
    def _seed(cls):
        db = cls.Session()
        try:
            for role_id, role_name in (
                ("role_patient", "Patient"),
                ("role_doctor", "Doctor"),
                ("role_caregiver", "Caregiver"),
            ):
                db.add(Role(role_id=role_id, role_name=role_name))
            for user_id, role_id in (
                (PATIENT_ID, "role_patient"),
                (DOCTOR_ID, "role_doctor"),
                (CAREGIVER_ID, "role_caregiver"),
            ):
                db.add(
                    User(
                        user_id=user_id,
                        role_id=role_id,
                        full_name=user_id,
                        email=f"{user_id}@smartheart.local",
                        phone=user_id,
                        password_hash="unused",
                        gender="Unknown",
                    )
                )
            db.flush()
            db.add(Device(device_id=DEVICE_ID, user_id=PATIENT_ID, device_serial=DEVICE_ID))
            for viewer, permission_type in (
                (DOCTOR_ID, "clinical_monitoring"),
                (CAREGIVER_ID, "personal_care"),
            ):
                db.add(
                    AccessPermission(
                        permission_id=f"permission-{viewer}",
                        owner_user_id=PATIENT_ID,
                        viewer_user_id=viewer,
                        permission_type=permission_type,
                    )
                )

            start = datetime(2026, 8, 2, tzinfo=timezone.utc)
            db.add(
                EcgSession(
                    session_id=SESSION_ID,
                    user_id=PATIENT_ID,
                    device_id=DEVICE_ID,
                    start_time=start,
                    end_time=start + timedelta(seconds=20),
                    avg_heart_rate=72.0,
                    signal_quality="Poor",
                    reliability_score=0.2,
                    status="refused",
                )
            )
            signal = np.sin(np.linspace(0, 30 * np.pi, 2500)).astype(np.float32)
            storage_uri, checksum = StorageService.save_ecg_signal(
                SESSION_ID, signal.tolist(), 125
            )
            db.add(
                EcgRawReference(
                    raw_reference_id="round8-raw",
                    session_id=SESSION_ID,
                    file_path=storage_uri,
                    checksum=checksum,
                    source_sampling_rate=125,
                )
            )

            calibrated = [
                {"normal": 0.90, "af": 0.20, "pvc": 0.10, "pac": 0.05},
                {"normal": 0.10, "af": 0.70, "pvc": 0.20, "pac": 0.15},
            ]
            for index, probabilities in enumerate(calibrated):
                window_id = f"round8-window-{index}"
                window_start = start + timedelta(seconds=index * 10)
                db.add(
                    EcgWindow(
                        window_id=window_id,
                        session_id=SESSION_ID,
                        window_start=window_start,
                        window_end=window_start + timedelta(seconds=10),
                    )
                )
                db.add(
                    AiAnalysis(
                        analysis_id=f"round8-analysis-{index}",
                        window_id=window_id,
                        window_start=window_start,
                        window_end=window_start + timedelta(seconds=10),
                        normal_prob=probabilities["normal"],
                        af_prob=probabilities["af"],
                        pvc_prob=probabilities["pvc"],
                        pac_prob=probabilities["pac"],
                        normal_prob_cal=probabilities["normal"],
                        af_prob_cal=probabilities["af"],
                        pvc_prob_cal=probabilities["pvc"],
                        pac_prob_cal=probabilities["pac"],
                        consistency_score=0.5,
                        entropy_score=0.5,
                        confidence_score=max(probabilities.values()),
                        uncertainty_score=0.5,
                        model_version="hybrid_v1",
                        risk_level="Unknown",
                        prediction_label="Normal" if index == 0 else "AF",
                        reasoning_message="Technical window output",
                    )
                )

            _, artifact_hash = DecisionService.load_contract()
            db.add(
                SessionResult(
                    result_id="round8-result",
                    session_id=SESSION_ID,
                    final_label="Unknown",
                    final_confidence=0.0,
                    consistency_score=0.5,
                    uncertainty_score=0.5,
                    recommendation="Please re-record the ECG.",
                    risk_level="Unknown",
                    report_summary="Analysis refused because signal quality did not pass.",
                    safety_gate_version="phase2g-notebook17-v1.0.0",
                    safety_decision="REFUSED",
                    safety_failed_gates_json=json.dumps(["mobile_sqi"]),
                    safety_warnings_json="[]",
                    safety_audit_json="{}",
                    decision_contract_version="smartheart-decision-v1.0.0",
                    decision_mode="single_primary_argmax_with_probability_indicators",
                    decision_artifact_sha256=artifact_hash,
                    secondary_alerts_json="[]",
                )
            )
            db.commit()
        finally:
            db.close()

    def _as(self, user_id, role_id):
        self.current_user["value"] = SimpleNamespace(user_id=user_id, role_id=role_id)

    def test_patient_refused_response_hides_invalid_ai_result(self):
        self._as(PATIENT_ID, "role_patient")
        response = self.client.get(f"/v1/analysis/{SESSION_ID}")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "refused")
        self.assertEqual(body["summary"]["prediction_label"], "Unknown")
        self.assertEqual(body["summary"]["risk_level"], "Unknown")
        self.assertFalse(body["summary"]["result_valid"])
        self.assertIsNone(body["summary"]["display_primary_label"])
        self.assertIsNone(body["probabilities"])
        self.assertEqual(body["window_details"], [])
        self.assertIsNone(body["late_fusion"])
        self.assertEqual(body["decision"]["secondary_alerts"], [])
        self.assertFalse(body["decision"]["secondary_probability_thresholds_enabled"])

    def test_caregiver_has_same_refused_visibility_as_patient(self):
        self._as(CAREGIVER_ID, "role_caregiver")
        body = self.client.get(f"/v1/analysis/{SESSION_ID}").json()
        self.assertIsNone(body["probabilities"])
        self.assertEqual(body["window_details"], [])
        self.assertFalse(body["decision"]["result_valid"])

    def test_doctor_can_audit_probabilities_but_gets_no_display_primary(self):
        self._as(DOCTOR_ID, "role_doctor")
        response = self.client.get(f"/v1/analysis/{SESSION_ID}")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIsNotNone(body["probabilities"])
        calibrated = body["probabilities"]["calibrated"]
        self.assertAlmostEqual(calibrated["normal_prob_cal"], 0.50)
        self.assertAlmostEqual(calibrated["af_prob_cal"], 0.45)
        self.assertEqual(len(body["window_details"]), 2)
        self.assertFalse(body["decision"]["result_valid"])
        self.assertIsNone(body["decision"]["display_primary_label"])
        self.assertEqual(body["decision"]["probabilities_visibility"], "doctor_audit_only")

    def test_raw_ecg_graph_remains_available_to_all_authorized_viewers(self):
        for user_id, role_id in (
            (PATIENT_ID, "role_patient"),
            (CAREGIVER_ID, "role_caregiver"),
            (DOCTOR_ID, "role_doctor"),
        ):
            with self.subTest(role=role_id):
                self._as(user_id, role_id)
                response = self.client.get(f"/v1/sessions/{SESSION_ID}/signal")
                self.assertEqual(response.status_code, 200)
                body = response.json()
                self.assertEqual(body["sample_count"], 2500)
                self.assertEqual(body["source_fs"], 125)
                self.assertTrue(body["signal"])


if __name__ == "__main__":
    unittest.main()
