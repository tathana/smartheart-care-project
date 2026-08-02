import logging
import uuid
from sqlalchemy.orm import Session
from fastapi import BackgroundTasks
from schemas.upload_schema import SessionUploadRequest, SessionUploadResponse
from schemas.common_schema import SessionStatus
from database.models import EcgSession, EcgRawReference, HealthNote
from services.storage_service import StorageService
from services.inference_service import InferenceService

logger = logging.getLogger(__name__)

class UploadService:
    """
    Application Orchestrator for the /sessions endpoint.
    Handles Pydantic -> Storage -> Database flow with Transaction Safety.
    Does NOT handle AI Processing or Windowing.
    """

    @staticmethod
    def process_upload(db: Session, request: SessionUploadRequest, background_tasks: BackgroundTasks) -> SessionUploadResponse:
        
        # STEP 0: Check if session already exists in DB (Idempotency)
        existing_session = db.query(EcgSession).filter(EcgSession.session_id == request.session_id).first()
        if existing_session:
            logger.info(f"Session {request.session_id} already exists in DB. Returning success to client.")
            return SessionUploadResponse(
                status="success",
                message="Session already exists. Synced.",
                session_id=request.session_id
            )
        
        # STEP 1: Storage Layer (Save File & Metadata)
        try:
            storage_uri, checksum = StorageService.save_ecg_signal(
                session_id=request.session_id,
                ecg_data=request.ecg_data,
                source_sampling_rate=request.source_sampling_rate
            )
        except Exception as e:
            logger.error(f"Storage failed for session {request.session_id}: {str(e)}")
            raise ValueError(f"Failed to save ECG data: {str(e)}")

        # STEP 2: Database Layer (ORM Transaction)
        try:
            # 2.1 Create ECG_SESSION
            new_session = EcgSession(
                session_id=request.session_id,
                user_id=request.user_id,
                device_id=request.device_id,
                start_time=request.start_time,
                end_time=request.end_time,
                signal_quality="Unknown", # Will be updated by AI later
                reliability_score=request.mobile_sqi_score,
                status=SessionStatus.UPLOADED.value,
                status_message="ECG uploaded; analysis is queued."
            )
            db.add(new_session)

            # 2.2 Create ECG_RAW_REFERENCE
            raw_reference_id = f"raw_{request.session_id}_{uuid.uuid4().hex[:8]}"
            raw_reference = EcgRawReference(
                raw_reference_id=raw_reference_id,
                session_id=request.session_id,
                file_path=storage_uri,
                checksum=checksum,
                source_sampling_rate=request.source_sampling_rate
            )
            db.add(raw_reference)

            # 2.3 Create HEALTH_NOTE (If provided)
            if request.health_note and (request.health_note.symptom or request.health_note.description):
                note_id = f"note_{request.session_id}_{uuid.uuid4().hex[:8]}"
                health_note = HealthNote(
                    note_id=note_id,
                    session_id=request.session_id,
                    user_id=request.user_id,
                    symptom=request.health_note.symptom,
                    severity=request.health_note.severity,
                    description=request.health_note.description
                )
                db.add(health_note)

            # 2.4 Commit Transaction
            db.commit()
            logger.info(f"Session {request.session_id} committed to database successfully.")

        except Exception as e:
            # STEP 3: Transaction Rollback (DB & File)
            db.rollback()
            logger.error(f"Database commit failed for session {request.session_id}. Rolling back storage. Error: {str(e)}")
            
            # Delete the file we just created so we don't have orphaned files
            StorageService.delete_ecg_signal(storage_uri)
            
            raise ValueError(f"Database transaction failed. File rolled back. Detail: {str(e)}")

        # STEP 3.5: Run AI Pipeline in Background
        try:
            def run_background_inference(session_id: str):
                from database.session import SessionLocal
                bg_db = SessionLocal()
                try:
                    InferenceService.process_session(bg_db, session_id)
                except Exception as e:
                    logger.error(f"Background AI inference failed for session {session_id}: {e}")
                finally:
                    bg_db.close()

            background_tasks.add_task(run_background_inference, request.session_id)
            logger.info(f"AI Inference queued in background for session {request.session_id}")
        except Exception as e:
            logger.error(f"Failed to queue background inference: {e}")

        # STEP 4: Return Standardized Response
        return SessionUploadResponse(
            status="success",
            message="Session uploaded successfully. Processing queued.",
            session_id=request.session_id
        )
