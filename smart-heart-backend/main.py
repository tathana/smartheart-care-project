import logging
import os
import uuid
from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from database.session import get_db
from schemas.upload_schema import SessionUploadRequest, SessionUploadResponse
from schemas.analysis_schema import AIAnalysisResponse
from services.upload_service import UploadService
from services.analysis_service import AnalysisService

# Import auth schemas and services
from schemas.auth_schema import RegisterRequest, LoginRequest, TokenResponse, UserMeResponse, PatientListItem
from schemas.common_schema import BaseResponse
from services.auth_service import AuthService
from services.security import get_current_user, RoleChecker
from services.permission_service import PermissionService
from database.models import User, AccessPermission, Alert, EcgSession
from schemas.alert_schema import AlertListSchema, ProcessingStatusSchema

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Deployment environment: "production" enables fail-closed security behaviour
# (no seed data, JWT_SECRET required). Defaults to development.
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="SmartHeart Backend API",
    description="Core backend orchestrator for SmartHeart Clinical ECG Reasoning Framework",
    version="1.0.0"
)

# Enable CORS for the dashboard.
# Origins are restricted to an explicit allow-list. Set ALLOWED_ORIGINS in production
# (comma-separated). The mobile app is a native client and does not send an Origin
# header, so tightening this does not affect app uploads.
_allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "").strip()
if _allowed_origins_env:
    ALLOWED_ORIGINS = [o.strip() for o in _allowed_origins_env.split(",") if o.strip()]
else:
    # Development default: local dashboard dev servers only.
    ALLOWED_ORIGINS = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def auto_seed_database():
    """
    Auto-inserts development seed data on startup.

    Disabled in production: seeding well-known accounts (with a fixed password) and
    pre-granted permissions must never run against a real deployment. Enable only in
    development (default) or explicitly via SEED_DEV_DATA=true.
    """
    seed_enabled = (
        os.getenv("SEED_DEV_DATA", "").strip().lower() == "true"
        or ENVIRONMENT != "production"
    )
    if not seed_enabled:
        logger.info("[Startup] Seeding disabled (ENVIRONMENT=production and SEED_DEV_DATA not set).")
        return

    from database.session import SessionLocal
    from database.models import Role, User, Device, AccessPermission
    from services.security import get_password_hash
    db = SessionLocal()
    try:
        # Seed Roles
        roles = [
            ("role_patient", "Patient"),
            ("role_doctor", "Doctor"),
            ("role_caregiver", "Caregiver")
        ]
        for role_id, role_name in roles:
            if not db.query(Role).filter_by(role_id=role_id).first():
                db.add(Role(role_id=role_id, role_name=role_name))
        db.commit()

        hashed_pwd = get_password_hash("password123")
        
        # 1. Seed Patient
        patient_id = "11111111-1111-1111-1111-111111111111"
        if not db.query(User).filter_by(user_id=patient_id).first():
            db.add(User(
                user_id=patient_id,
                role_id="role_patient",
                full_name="SmartHeart Test Patient",
                email="patient@smartheart.local",
                phone="0812345678",
                password_hash=hashed_pwd,
                gender="Unknown"
            ))
            
        # 2. Seed Doctor
        doctor_id = "33333333-3333-3333-3333-333333333333"
        if not db.query(User).filter_by(user_id=doctor_id).first():
            db.add(User(
                user_id=doctor_id,
                role_id="role_doctor",
                full_name="Dr. Clinical Expert",
                email="doctor@smartheart.local",
                phone="0811111111",
                password_hash=hashed_pwd,
                gender="Male"
            ))
            
        # 3. Seed Caregiver
        caregiver_id = "44444444-4444-4444-4444-444444444444"
        if not db.query(User).filter_by(user_id=caregiver_id).first():
            db.add(User(
                user_id=caregiver_id,
                role_id="role_caregiver",
                full_name="Family Caregiver",
                email="caregiver@smartheart.local",
                phone="0822222222",
                password_hash=hashed_pwd,
                gender="Female"
            ))

        if not db.query(Device).filter_by(device_id="22222222-2222-2222-2222-222222222222").first():
            db.add(Device(
                device_id="22222222-2222-2222-2222-222222222222",
                user_id=patient_id,
                device_serial="MOVESENSE-MEDICAL-001",
                model="Movesense Medical"
            ))
            
        db.commit()
        
        # 4. Seed Permissions
        if not db.query(AccessPermission).filter_by(owner_user_id=patient_id, viewer_user_id=doctor_id).first():
            db.add(AccessPermission(
                permission_id="perm_patient_to_doctor",
                owner_user_id=patient_id,
                viewer_user_id=doctor_id,
                permission_type="clinical_monitoring"
            ))
            
        if not db.query(AccessPermission).filter_by(owner_user_id=patient_id, viewer_user_id=caregiver_id).first():
            db.add(AccessPermission(
                permission_id="perm_patient_to_caregiver",
                owner_user_id=patient_id,
                viewer_user_id=caregiver_id,
                permission_type="personal_care"
            ))
            
        db.commit()
        logger.info("[Startup] Seed data verified OK.")
    except Exception as e:
        db.rollback()
        logger.warning(f"[Startup] Seed check failed (non-fatal): {e}")
    finally:
        db.close()


@app.get("/", tags=["Health"])
def read_root():
    return {"status": "SmartHeart Core API is running", "layer": "Contracts & Orchestration"}


# --- Authentication Endpoints ---

@app.post("/v1/auth/register", response_model=UserMeResponse, status_code=status.HTTP_201_CREATED, tags=["Auth"])
def register_user(request: RegisterRequest, db: Session = Depends(get_db)):
    return AuthService.register_user(db=db, request=request)

@app.post("/v1/auth/login", response_model=TokenResponse, tags=["Auth"])
def login_user(request: LoginRequest, db: Session = Depends(get_db)):
    return AuthService.login_user(db=db, request=request)

@app.get("/v1/auth/me", response_model=UserMeResponse, tags=["Auth"])
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user


# --- Access Permission Endpoints ---

from schemas.auth_schema import GrantPermissionRequest, RevokePermissionRequest, PermissionResponse
from typing import List

@app.get("/v1/permissions", response_model=List[PermissionResponse], tags=["Permissions"])
def list_permissions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """List all users who have access to the current user's (patient's) data."""
    perms = db.query(AccessPermission).filter(AccessPermission.owner_user_id == current_user.user_id).all()
    
    response = []
    for p in perms:
        viewer = db.query(User).filter(User.user_id == p.viewer_user_id).first()
        if viewer:
            response.append(PermissionResponse(
                permission_id=p.permission_id,
                viewer_user_id=p.viewer_user_id,
                viewer_email=viewer.email,
                viewer_phone=viewer.phone,
                viewer_name=viewer.full_name,
                viewer_role=viewer.role_id,
                permission_type=p.permission_type
            ))
    return response

@app.post("/v1/permissions/grant", response_model=BaseResponse, tags=["Permissions"])
def grant_permission(request: GrantPermissionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Grant data access to a clinician or caregiver by email or phone."""
    viewer = None
    if request.email:
        viewer = db.query(User).filter(User.email == request.email).first()
    elif request.phone:
        viewer = db.query(User).filter(User.phone == request.phone).first()
        
    if not viewer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found with the provided email or phone"
        )
        
    # Check if already exists
    existing = db.query(AccessPermission).filter(
        AccessPermission.owner_user_id == current_user.user_id,
        AccessPermission.viewer_user_id == viewer.user_id
    ).first()
    
    if existing:
        return BaseResponse(status="success", message="Permission already granted to this user")
        
    perm_type = request.permission_type
    if not perm_type:
        perm_type = "clinical_monitoring" if viewer.role_id == "role_doctor" else "personal_care"
        
    new_perm = AccessPermission(
        permission_id=f"perm_{uuid.uuid4().hex[:8]}",
        owner_user_id=current_user.user_id,
        viewer_user_id=viewer.user_id,
        permission_type=perm_type
    )
    db.add(new_perm)
    db.commit()
    return BaseResponse(status="success", message=f"Successfully granted access to {viewer.full_name or viewer.email}")

@app.post("/v1/permissions/revoke", response_model=BaseResponse, tags=["Permissions"])
def revoke_permission(request: RevokePermissionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Revoke data access from a clinician or caregiver by email or phone."""
    viewer = None
    if request.email:
        viewer = db.query(User).filter(User.email == request.email).first()
    elif request.phone:
        viewer = db.query(User).filter(User.phone == request.phone).first()
        
    if not viewer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found with the provided email or phone"
        )
        
    perm = db.query(AccessPermission).filter(
        AccessPermission.owner_user_id == current_user.user_id,
        AccessPermission.viewer_user_id == viewer.user_id
    ).first()
    
    if not perm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active permission found for this user"
        )
        
    db.delete(perm)
    db.commit()
    return BaseResponse(status="success", message=f"Successfully revoked access from {viewer.full_name or viewer.email}")


from datetime import date
from typing import List, Optional

@app.get("/v1/patients", response_model=List[PatientListItem], tags=["Patients"])
def list_patients(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    List all patients who have shared access with the current clinician/caregiver.
    For patients themselves, return only their own profile.
    """
    if current_user.role_id == "role_patient":
        patients = [current_user]
    else:
        permissions = db.query(AccessPermission).filter(AccessPermission.viewer_user_id == current_user.user_id).all()
        owner_ids = [p.owner_user_id for p in permissions]
        patients = db.query(User).filter(User.user_id.in_(owner_ids)).all()
        
    result = []
    for p in patients:
        age = None
        if p.date_of_birth:
            today = date.today()
            age = today.year - p.date_of_birth.year - ((today.month, today.day) < (p.date_of_birth.month, p.date_of_birth.day))
            
        sessions = db.query(EcgSession).filter(EcgSession.user_id == p.user_id).order_by(EcgSession.start_time.desc()).all()
        total_sessions = len(sessions)
        
        last_session_time = None
        last_session_status = None
        last_session_ai_label = None
        last_session_requires_attention = False
        last_session_hr = None
        
        if total_sessions > 0:
            last_s = sessions[0]
            last_session_time = last_s.start_time
            last_session_status = last_s.status
            if last_s.status == "completed" and last_s.session_result:
                last_session_ai_label = last_s.session_result.final_label
            last_session_requires_attention = db.query(Alert).filter(
                Alert.session_id == last_s.session_id,
                Alert.alert_type == "high_risk_attention",
                Alert.status == "open",
            ).first() is not None
            last_session_hr = last_s.avg_heart_rate
            
        result.append(PatientListItem(
            user_id=p.user_id,
            full_name=p.full_name,
            email=p.email,
            phone=p.phone,
            gender=p.gender,
            age=age,
            total_sessions=total_sessions,
            last_session_time=last_session_time,
            last_session_status=last_session_status,
            last_session_ai_label=last_session_ai_label,
            last_session_requires_attention=last_session_requires_attention,
            last_session_hr=last_session_hr
        ))
    return result


# --- ECG Session Endpoints ---

@app.post("/v1/sessions", response_model=SessionUploadResponse, status_code=status.HTTP_201_CREATED, tags=["Sessions"])
def upload_session(request: SessionUploadRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Uploads a new ECG session from the mobile app. Requires authentication; the
    session is always attributed to the authenticated user, so a client cannot
    inject sessions on behalf of another user_id.
    """
    if request.user_id != current_user.user_id:
        logger.warning(
            f"Upload user_id mismatch (token={current_user.user_id}, body={request.user_id}); "
            "attributing session to the authenticated user."
        )
        request.user_id = current_user.user_id
    logger.info(f"Received upload request for session: {request.session_id}")
    try:
        response = UploadService.process_upload(db=db, request=request, background_tasks=background_tasks)
        return response
    except ValueError as ve:
        logger.error(f"Validation or Processing Error for {request.session_id}: {ve}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except IOError as ie:
        logger.error(f"Storage Error for {request.session_id}: {ie}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Storage mechanism failed.")
    except Exception as e:
        logger.error(f"Internal Server Error for {request.session_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An internal error occurred during upload.")


@app.get("/v1/sessions/stats", tags=["Sessions"])
def get_session_stats(user_id: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Aggregate statistics for the clinical dashboard overview."""
    from services.stats_service import StatsService
    
    # Check permissions
    if current_user.role_id == "role_patient":
        allowed_ids = [current_user.user_id]
        if user_id and user_id != current_user.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this user's stats")
    else:
        permissions = db.query(AccessPermission).filter(AccessPermission.viewer_user_id == current_user.user_id).all()
        allowed_ids = [p.owner_user_id for p in permissions]
        if user_id:
            if user_id not in allowed_ids:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this user's stats")
            allowed_ids = [user_id]
        
    return StatsService.get_dashboard_stats(db, allowed_user_ids=allowed_ids)


@app.get("/v1/sessions", tags=["Sessions"])
def list_sessions(user_id: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Retrieves all recorded ECG sessions with basic summary info based on user permissions."""
    if current_user.role_id == "role_patient":
        if user_id and user_id != current_user.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this user's sessions")
        sessions = db.query(EcgSession).filter(EcgSession.user_id == current_user.user_id).order_by(EcgSession.start_time.desc()).all()
    else:
        permissions = db.query(AccessPermission).filter(AccessPermission.viewer_user_id == current_user.user_id).all()
        allowed_ids = [p.owner_user_id for p in permissions]
        if user_id:
            if user_id not in allowed_ids:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this user's sessions")
            sessions = db.query(EcgSession).filter(EcgSession.user_id == user_id).order_by(EcgSession.start_time.desc()).all()
        else:
            sessions = db.query(EcgSession).filter(EcgSession.user_id.in_(allowed_ids)).order_by(EcgSession.start_time.desc()).all()
        
    from schemas.common_schema import SessionStatus, PredictionLabel, coerce_enum
    res = []
    for s in sessions:
        # Normalize status so legacy enum-repr rows don't leak "SessionStatus.X".
        s_status = coerce_enum(SessionStatus, s.status)
        status_value = s_status.value if s_status else s.status
        is_completed = s_status == SessionStatus.COMPLETED
        ai_confidence = None
        if is_completed and s.session_result:
            ai_confidence = s.session_result.final_confidence
        attention_alert = db.query(Alert).filter(
            Alert.session_id == s.session_id,
            Alert.alert_type == "high_risk_attention",
            Alert.status == "open",
        ).first()
        
        res.append({
            "session_id": s.session_id,
            "user_id": s.user_id,
            "device_id": s.device_id,
            "start_time": s.start_time.isoformat() if s.start_time else None,
            "end_time": s.end_time.isoformat() if s.end_time else None,
            "avg_heart_rate": s.avg_heart_rate,
            "signal_quality": s.signal_quality,
            "reliability_score": s.reliability_score,
            "status": status_value,
            "status_message": s.status_message,
            "status_updated_at": s.status_updated_at.isoformat() if s.status_updated_at else None,
            "ai_label": (
                coerce_enum(PredictionLabel, s.session_result.final_label, PredictionLabel.UNKNOWN).value
                if is_completed and s.session_result else None
            ),
            "ai_confidence": ai_confidence,
            "requires_attention": attention_alert is not None,
        })
    return {"sessions": res}


@app.get("/v1/sessions/{session_id}/status", response_model=ProcessingStatusSchema, tags=["Sessions"])
def get_processing_status(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Poll-safe lifecycle endpoint; available before an analysis result exists."""
    if not PermissionService.can_view_session(db, current_user, session_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this session")
    session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
    from services.processing_status_service import ProcessingStatusService
    return ProcessingStatusService.serialize(session)


@app.get("/v1/alerts", response_model=AlertListSchema, tags=["Alerts"])
def list_attention_alerts(open_only: bool = True, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Returns only alerts belonging to the patient or explicitly shared patients."""
    from services.alert_service import AlertService
    return AlertListSchema(alerts=AlertService.list_visible(db, current_user, open_only=open_only))


@app.get("/v1/sessions/{session_id}/signal", tags=["Sessions"])
def get_session_signal(
    session_id: str,
    start_sample: Optional[int] = None,
    end_sample: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns downsampled or high-resolution sliced ECG signal with R-peak markers."""
    if not PermissionService.can_view_session(db, current_user, session_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this session data")
        
    from services.signal_service import SignalService
    return SignalService.get_signal_for_session(
        db=db,
        session_id=session_id,
        start_sample=start_sample,
        end_sample=end_sample
    )



@app.get("/v1/sessions/{session_id}/beats", tags=["Sessions"])
def get_session_beats(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Returns beat-level morphology analysis for a session."""
    if not PermissionService.can_view_session(db, current_user, session_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this session data")
        
    from database.models import EcgBeat, BeatAnalysis, EcgWindow
    windows = db.query(EcgWindow).filter(EcgWindow.session_id == session_id).all()
    window_ids = [w.window_id for w in windows]
    
    beats_data = []
    for beat in db.query(EcgBeat).filter(EcgBeat.window_id.in_(window_ids)).order_by(EcgBeat.beat_start).all():
        ba = db.query(BeatAnalysis).filter(BeatAnalysis.beat_id == beat.beat_id).first()
        beats_data.append({
            "beat_id": beat.beat_id,
            "window_id": beat.window_id,
            "r_peak_index": beat.r_peak_index,
            "beat_start": beat.beat_start,
            "beat_end": beat.beat_end,
            "beat_quality": beat.beat_quality,
            "p_abnormality": ba.p_abnormality if ba else None,
            "qrs_abnormality": ba.qrs_abnormality if ba else None,
            "t_abnormality": ba.t_abnormality if ba else None,
            "beat_label": ba.beat_label if ba else None,
            "beat_confidence": ba.beat_confidence if ba else None,
        })
    return {"session_id": session_id, "beats": beats_data}


@app.get("/v1/analysis/{session_id}", response_model=AIAnalysisResponse, tags=["Analysis"])
def get_session_analysis(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Retrieves the clinical AI reasoning results for a specific session.
    Provides hierarchical probability outputs and reasoning explanation.
    """
    if not PermissionService.can_view_session(db, current_user, session_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this analysis data")
        
    return AnalysisService.get_analysis_by_session_id(
        db=db, session_id=session_id, viewer_role=current_user.role_id
    )
