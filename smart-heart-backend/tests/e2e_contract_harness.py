"""Local-only HTTP/DB/storage harness for the Round 6 AI contract regression."""

from __future__ import annotations

import json
import hashlib
import math
import tempfile
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import database.session as database_session
import main
from database.base import Base
from database.models import (
    AiAnalysis,
    BeatAnalysis,
    Device,
    EcgBeat,
    EcgRawReference,
    EcgSession,
    EcgWindow,
    Role,
    SessionResult,
    User,
    WindowMorphologyFeature,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]
CONSUMER_CONTRACT = json.loads(
    (BACKEND_ROOT / "tests" / "contracts" / "api_consumer_contract.json").read_text(
        encoding="utf-8"
    )
)
PATIENT_ID = "11111111-1111-1111-1111-111111111111"
DEVICE_ID = "22222222-2222-2222-2222-222222222222"
ARTIFACT_PATHS = {
    "rhythm_checkpoint": "smartheart_hybrid_engine_v1/cnn_lstm/weights.pt",
    "rhythm_calibration": "smartheart_hybrid_engine_v1/cnn_lstm/calibration.json",
    "morphology_checkpoint": "smartheart_hybrid_engine_v1/morphology/weights.pt",
    "morphology_thresholds": "smartheart_hybrid_engine_v1/morphology/thresholds_phase1b.json",
    "fusion_checkpoint": "smartheart_hybrid_engine_v1/fusion/fusion_weights.pt",
    "fusion_checkpoint_manifest": "smartheart_hybrid_engine_v1/fusion/fusion_checkpoint_manifest.json",
    "fusion_feature_schema": "smartheart_hybrid_engine_v1/fusion/feature_schema.json",
    "fusion_calibration": "smartheart_hybrid_engine_v1/fusion/fusion_calibration.json",
    "safety_gate": "smartheart_hybrid_engine_v1/safety/safety_gate.json",
    "consumer_contract": "tests/contracts/api_consumer_contract.json",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalize_floats(value):
    """Remove harmless sub-1e-8 CPU inference jitter from the regression document."""
    if isinstance(value, float):
        return round(value, 8)
    if isinstance(value, dict):
        return {key: _normalize_floats(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize_floats(item) for item in value]
    return value


def synthetic_clean_signal(fs: int = 125) -> list[float]:
    rng = np.random.default_rng(20260802)
    n = fs * 10
    t = np.arange(n, dtype=np.float64) / fs
    signal = 0.02 * np.sin(2 * np.pi * 0.25 * t)
    for beat_time in np.arange(0.6, 9.8, 60 / 72):
        signal += 0.16 * np.exp(-0.5 * ((t - (beat_time - 0.16)) / 0.045) ** 2)
        signal += 1.10 * np.exp(-0.5 * ((t - beat_time) / 0.018) ** 2)
        signal -= 0.20 * np.exp(-0.5 * ((t - (beat_time + 0.03)) / 0.014) ** 2)
        signal += 0.28 * np.exp(-0.5 * ((t - (beat_time + 0.24)) / 0.085) ** 2)
    signal += rng.normal(0, 0.02, n)
    return signal.tolist()


def get_path(document: dict, dotted_path: str):
    current = document
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(dotted_path)
        current = current[part]
    return current


def assert_consumer_contract(document: dict, paths: list[str]) -> None:
    for path in paths:
        get_path(document, path)


def _seed_database(session_factory) -> None:
    db = session_factory()
    try:
        db.add(Role(role_id="role_patient", role_name="Patient"))
        db.add(
            User(
                user_id=PATIENT_ID,
                role_id="role_patient",
                full_name="Round 6 Test Patient",
                email="round6@smartheart.local",
                phone="0800000006",
                password_hash="not-used-by-contract-test",
                gender="Unknown",
            )
        )
        db.add(
            Device(
                device_id=DEVICE_ID,
                user_id=PATIENT_ID,
                device_serial="ROUND6-MOVESENSE",
                model="Movesense Medical",
            )
        )
        db.commit()
    finally:
        db.close()


def _canonical_session(db, session_id: str, upload: dict, analysis: dict, signal: dict, beats: dict) -> dict:
    session = db.query(EcgSession).filter_by(session_id=session_id).one()
    result = db.query(SessionResult).filter_by(session_id=session_id).one()
    raw_ref = db.query(EcgRawReference).filter_by(session_id=session_id).one()
    windows = db.query(EcgWindow).filter_by(session_id=session_id).all()
    window_ids = [window.window_id for window in windows]
    ai_rows = db.query(AiAnalysis).filter(AiAnalysis.window_id.in_(window_ids)).all()
    beat_rows = db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).all()
    beat_ids = [beat.beat_id for beat in beat_rows]
    beat_analysis_count = (
        db.query(BeatAnalysis).filter(BeatAnalysis.beat_id.in_(beat_ids)).count() if beat_ids else 0
    )
    morphology_count = (
        db.query(WindowMorphologyFeature)
        .filter(WindowMorphologyFeature.window_id.in_(window_ids))
        .count()
    )
    safety_audit = json.loads(result.safety_audit_json)

    probabilities = analysis["probabilities"]
    numeric_probabilities = list(probabilities["raw"].values()) + list(
        probabilities["calibrated"].values()
    )
    if not all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in numeric_probabilities):
        raise AssertionError("API probabilities must be finite and within [0,1]")

    return {
        "upload": {"http_status": 201, "status": upload["status"], "message": upload["message"]},
        "database": {
            "session_status": str(session.status),
            "raw_reference_count": 1,
            "raw_checksum": raw_ref.checksum,
            "window_count": len(windows),
            "ai_analysis_count": len(ai_rows),
            "morphology_feature_count": morphology_count,
            "beat_count": len(beat_rows),
            "beat_analysis_count": beat_analysis_count,
            "session_result_count": 1,
            "fusion_audit_complete": all(
                row.fusion_logits_json
                and row.fusion_probs_raw_json
                and row.fusion_calibration_method
                and row.fusion_calibration_artifact_sha256
                for row in ai_rows
            ),
            "safety_audit_complete": all(
                (
                    result.safety_gate_version,
                    result.safety_decision,
                    result.safety_failed_gates_json,
                    result.safety_warnings_json,
                    result.safety_audit_json,
                )
            ),
            "decision_audit_complete": all(
                (
                    result.decision_contract_version,
                    result.decision_mode,
                    result.decision_artifact_sha256,
                    result.secondary_alerts_json,
                )
            ),
        },
        "analysis_api": {
            "http_status": 200,
            "status": analysis["status"],
            "model_version": analysis["model_version"],
            "summary": analysis["summary"],
            "probabilities": probabilities,
            "pipeline_status": analysis["pipeline_status"],
            "window_count": len(analysis["window_details"]),
            "late_fusion_dimensions": {
                "rhythm": len(analysis["late_fusion"]["rhythm_features"]),
                "morphology": len(analysis["late_fusion"]["morphology_features"]),
            },
            "decision": analysis["decision"],
        },
        "signal_api": {
            "http_status": 200,
            "sample_count": signal["sample_count"],
            "original_sample_count": signal["original_sample_count"],
            "source_fs": signal["source_fs"],
            "r_peak_count": len(signal["r_peaks"]),
            "window_boundary_count": len(signal["window_boundaries"]),
            "signal_finite": all(math.isfinite(value) for value in signal["signal"]),
        },
        "beats_api": {
            "http_status": 200,
            "beat_count": len(beats["beats"]),
            "all_have_morphology": all(
                beat["p_abnormality"] is not None
                and beat["qrs_abnormality"] is not None
                and beat["t_abnormality"] is not None
                for beat in beats["beats"]
            ),
        },
        "safety": {
            "gate_version": safety_audit["gate_version"],
            "decision": safety_audit["decision"],
            "failed_gates": safety_audit["failed_gates"],
            "warnings": safety_audit["warnings"],
            "uncertainty_is_refusal_gate": safety_audit["indicators"]["uncertainty"][
                "used_as_refusal_gate"
            ],
        },
        "consumer_contract": {
            "version": CONSUMER_CONTRACT["version"],
            "app_dashboard_required_paths": "PASS",
        },
    }


def run_e2e_contract() -> dict:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    _seed_database(testing_session)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    current_user = SimpleNamespace(user_id=PATIENT_ID, role_id="role_patient")
    main.app.dependency_overrides[main.get_db] = override_get_db
    main.app.dependency_overrides[main.get_current_user] = lambda: current_user

    try:
        with tempfile.TemporaryDirectory(prefix="smartheart-round6-e2e-") as temp_dir:
            storage_root = Path(temp_dir) / "storage"
            with ExitStack() as stack:
                stack.enter_context(patch.object(database_session, "SessionLocal", testing_session))
                stack.enter_context(patch("services.storage_service.STORAGE_ROOT", str(storage_root)))
                stack.enter_context(patch("numpy.save", return_value=None))
                stack.enter_context(
                    patch(
                        "services.gemini_service.GeminiService.generate_clinical_explanation",
                        return_value="",
                    )
                )
                client = TestClient(main.app)
                try:
                    canonical_runs = []
                    for index in (1, 2):
                        session_id = f"round6-e2e-{index}"
                        payload = {
                            "session_id": session_id,
                            "device_id": DEVICE_ID,
                            "user_id": PATIENT_ID,
                            "start_time": "2026-08-02T00:00:00Z",
                            "end_time": "2026-08-02T00:00:10Z",
                            "source_sampling_rate": 125,
                            "mobile_sqi_score": 0.95,
                            "ecg_data": synthetic_clean_signal(),
                        }
                        upload_response = client.post("/v1/sessions", json=payload)
                        if upload_response.status_code != 201:
                            raise AssertionError(upload_response.text)
                        upload = upload_response.json()
                        assert_consumer_contract(upload, CONSUMER_CONTRACT["upload_required_paths"])

                        analysis_response = client.get(f"/v1/analysis/{session_id}")
                        signal_response = client.get(f"/v1/sessions/{session_id}/signal")
                        beats_response = client.get(f"/v1/sessions/{session_id}/beats")
                        for response in (analysis_response, signal_response, beats_response):
                            if response.status_code != 200:
                                raise AssertionError(response.text)
                        analysis = analysis_response.json()
                        signal = signal_response.json()
                        beats = beats_response.json()
                        assert_consumer_contract(
                            analysis, CONSUMER_CONTRACT["analysis_required_paths"]
                        )
                        assert_consumer_contract(signal, CONSUMER_CONTRACT["signal_required_paths"])
                        assert_consumer_contract(beats, CONSUMER_CONTRACT["beats_required_paths"])

                        db = testing_session()
                        try:
                            canonical_runs.append(
                                _canonical_session(db, session_id, upload, analysis, signal, beats)
                            )
                        finally:
                            db.close()
                finally:
                    client.close()
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()

    normalized_runs = [_normalize_floats(run) for run in canonical_runs]
    return {
        "contract_version": "round6-e2e-v1",
        "execution_scope": "local SQLite + temporary storage + actual FastAPI routes/services/models",
        "external_services": "disabled",
        "gcp_touched": False,
        "reproducibility": {
            "runs": 2,
            "float_decimal_places": 8,
            "identical_within_contract_precision": normalized_runs[0] == normalized_runs[1],
        },
        "artifact_sha256": {
            name: _sha256(BACKEND_ROOT / relative_path)
            for name, relative_path in ARTIFACT_PATHS.items()
        },
        "result": normalized_runs[0],
    }
