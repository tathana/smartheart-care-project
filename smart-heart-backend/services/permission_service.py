import logging
from sqlalchemy.orm import Session
from database.models import User, AccessPermission, EcgSession

logger = logging.getLogger(__name__)

class PermissionService:
    @staticmethod
    def can_view_patient_data(db: Session, requester: User, patient_id: str) -> bool:
        """
        Returns True if requester is authorized to view patient_id's data.
        - Patient themselves: YES
        - Doctors/Caregivers with active access permission: YES
        """
        # 1. Requester is the patient themselves
        if requester.user_id == patient_id:
            return True
            
        # 2. Check access_permissions table
        permission = db.query(AccessPermission).filter(
            AccessPermission.owner_user_id == patient_id,
            AccessPermission.viewer_user_id == requester.user_id
        ).first()
        
        if permission:
            logger.info(f"Access granted: User '{requester.user_id}' can view Patient '{patient_id}' data (Permission Type: {permission.permission_type})")
            return True
            
        logger.warning(f"Access denied: User '{requester.user_id}' tried to view Patient '{patient_id}' data without active permissions.")
        return False

    @staticmethod
    def can_view_session(db: Session, requester: User, session_id: str) -> bool:
        """
        Returns True if requester is authorized to view a specific session.
        """
        session = db.query(EcgSession).filter(EcgSession.session_id == session_id).first()
        if not session:
            return False
            
        return PermissionService.can_view_patient_data(db, requester, session.user_id)
