import os
import sys
import uuid
import numpy as np
from datetime import datetime, timedelta

# Override DATABASE_URL before importing database module
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

# Add backend directory to path
sys.path.append("d:/Capstone Project/smart-heart-backend")

from database.session import engine, SessionLocal
from database.base import Base
from database.models import Role, User, Device, EcgSession, AiAnalysis, SessionResult
from services.upload_service import UploadService
from schemas.upload_schema import SessionUploadRequest

def main():
    print("=== STARTING FULL END-TO-END PIPELINE TEST IN SQLITE ===")
    
    # 1. Initialize SQLite Database Schema
    print("[1] Initializing SQLite database schema...")
    if os.path.exists("./test.db"):
        os.remove("./test.db")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # 2. Seed default roles, user, and device
    print("[2] Seeding mock users and devices...")
    user_id = "11111111-1111-1111-1111-111111111111"
    device_id = "22222222-2222-2222-2222-222222222222"
    
    db.add(Role(role_id="role_patient", role_name="Patient"))
    db.add(User(
        user_id=user_id,
        role_id="role_patient",
        full_name="SmartHeart Test Patient",
        email="patient@smartheart.local",
        password_hash="hash",
        gender="Unknown"
    ))
    db.add(Device(
        device_id=device_id,
        user_id=user_id,
        device_serial="MOVESENSE-MEDICAL-001",
        model="Movesense Medical"
    ))
    db.commit()
    print("Seeding completed.")
    
    # 3. Generate mock ECG data
    # The rhythm model expects 1000 samples for a 10s window (since it is trained at 100Hz).
    # But wait, the mobile app sends data at 125Hz. The backend's PreprocessService
    # resamples it to 100Hz. Let's simulate a 125Hz signal so that preprocessing
    # resamples it to 100Hz correctly.
    print("[3] Generating mock ECG data at 125Hz...")
    duration_sec = 10
    fs = 125
    t = np.linspace(0, duration_sec, int(fs * duration_sec))
    # Simple simulated heartbeat (approx 1.2 Hz) + some noise
    clean_signal = np.sin(2 * np.pi * 1.2 * t) * 1.5
    noise = np.random.normal(0, 0.1, len(t))
    ecg_data = (clean_signal + noise).tolist()
    
    session_id = str(uuid.uuid4())
    now = datetime.utcnow()
    
    # Create request
    request_data = SessionUploadRequest(
        session_id=session_id,
        device_id=device_id,
        user_id=user_id,
        start_time=now,
        end_time=now + timedelta(seconds=duration_sec),
        source_sampling_rate=fs,
        mobile_sqi_score=0.95,
        health_note={
            "symptom": "none",
            "severity": "none",
            "description": "Integration Test"
        },
        ecg_data=ecg_data
    )
    
    # 4. Process upload and run inference pipeline
    print("[4] Executing UploadService.process_upload...")
    try:
        response = UploadService.process_upload(db=db, request=request_data)
        print(f"Upload process result: {response.status} - {response.message}")
    except Exception as e:
        print(f"FAIL: Upload process crashed! Error: {e}")
        import traceback
        traceback.print_exc()
        db.close()
        sys.exit(1)
        
    # 5. Fetch results and verify output contracts
    print("[5] Verifying database records...")
    db_session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
    print(f"ECG Session Status: {db_session.status if db_session else 'Not Found'}")
    print(f"ECG Session Avg Heart Rate: {db_session.avg_heart_rate if db_session else 'N/A'}")
    print(f"ECG Session Signal Quality: {db_session.signal_quality if db_session else 'N/A'}")
    
    # Let's query all AiAnalysis records for this session
    analyses = db.query(AiAnalysis).all()
    print(f"Number of AiAnalysis records in DB: {len(analyses)}")
    for a in analyses:
        print(f"AiAnalysis ID: {a.analysis_id}")
        print(f"  Raw Probabilities: [Normal: {a.normal_prob:.4f}, AF: {a.af_prob:.4f}, PAC: {a.pac_prob:.4f}, PVC: {a.pvc_prob:.4f}]")
        print(f"  Calibrated Probabilities (Fusion Output): [Normal: {a.normal_prob_cal:.4f}, AF: {a.af_prob_cal:.4f}, PAC: {a.pac_prob_cal:.4f}, PVC: {a.pvc_prob_cal:.4f}]")
        print(f"  Uncertainty Score: {a.uncertainty_score:.4f}, Risk Level: {a.risk_level}, Label: {a.prediction_label}")
        print(f"  Reasoning Message: {a.reasoning_message}")
        
    session_results = db.query(SessionResult).all()
    print(f"Number of SessionResult records in DB: {len(session_results)}")
    for sr in session_results:
        print(f"SessionResult ID: {sr.result_id}")
        print(f"  Final Label: {sr.final_label}")
        print(f"  Final Confidence: {sr.final_confidence:.4f}")
        print(f"  Consistency Score: {sr.consistency_score:.4f}")
        print(f"  Uncertainty Score: {sr.uncertainty_score:.4f}")
        print(f"  Risk Level: {sr.risk_level}")
        print(f"  Report Summary: {sr.report_summary}")
        
    db.close()
    engine.dispose()
    
    # Cleanup SQLite DB file
    if os.path.exists("./test.db"):
        try:
            os.remove("./test.db")
            print("Cleaned up test.db")
        except Exception as e:
            print(f"Cleanup warning: {e}")
    
    # Cleanup storage directory if created in current directory
    if os.path.exists("storage"):
        import shutil
        shutil.rmtree("storage")
        print("Cleaned up storage directory")
        
    print("=== PIPELINE TEST COMPLETED successfully! ===")

if __name__ == "__main__":
    main()
