import uuid
import logging
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from database.models import User, Role
from schemas.auth_schema import RegisterRequest, LoginRequest, TokenResponse
from services.security import get_password_hash, verify_password, create_access_token

logger = logging.getLogger(__name__)

# Pre-computed bcrypt hash used to keep login timing constant when the user is not
# found, removing a timing oracle that would otherwise enable account enumeration.
_DUMMY_PASSWORD_HASH = get_password_hash("dummy-password-for-constant-time-login")

class AuthService:
    @staticmethod
    def register_user(db: Session, request: RegisterRequest) -> User:
        logger.info(f"Registering user with email: {request.email}, role: {request.role_id}")
        
        # 1 & 2. Check if email or phone already exists. Use a single generic message
        # for both so registration does not reveal which identifier is already in use.
        email_taken = db.query(User).filter(User.email == request.email).first() is not None
        phone_taken = bool(request.phone) and db.query(User).filter(User.phone == request.phone).first() is not None
        if email_taken or phone_taken:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="These account details are already registered"
            )
            
        # 3. Check if role exists
        role = db.query(Role).filter(Role.role_id == request.role_id).first()
        if not role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role '{request.role_id}' does not exist"
            )
            
        hashed_password = get_password_hash(request.password)
        new_user = User(
            user_id=str(uuid.uuid4()),
            role_id=request.role_id,
            full_name=request.full_name,
            email=request.email,
            phone=request.phone,
            password_hash=hashed_password,
            gender=request.gender,
            date_of_birth=request.date_of_birth
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user

    @staticmethod
    def login_user(db: Session, request: LoginRequest) -> TokenResponse:
        user = None
        # Support email login
        if request.email:
            user = db.query(User).filter(User.email == request.email).first()
        # Support phone login (used by mobile app)
        elif request.phone:
            user = db.query(User).filter(User.phone == request.phone).first()
            
        if not user:
            # Perform a dummy hash comparison so response time does not reveal
            # whether the account exists (prevents user enumeration via timing).
            verify_password(request.password, _DUMMY_PASSWORD_HASH)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not verify_password(request.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        access_token = create_access_token(data={"sub": user.user_id, "role": user.role_id})
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            user_id=user.user_id,
            role_id=user.role_id,
            full_name=user.full_name or ""
        )
