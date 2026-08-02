from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

class RegisterRequest(BaseModel):
    email: str
    phone: Optional[str] = Field(default=None, description="Mobile number for patient app integration")
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")
    full_name: Optional[str] = None
    role_id: Optional[str] = Field(default="role_patient", description="Default role is role_patient")
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None

class LoginRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    role_id: str
    full_name: str

class UserMeResponse(BaseModel):
    user_id: str
    email: str
    phone: Optional[str] = None
    full_name: Optional[str] = None
    role_id: str
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    age: Optional[str] = None

class GrantPermissionRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    permission_type: str = Field(default="clinical_monitoring", description="e.g. clinical_monitoring, personal_care")

class RevokePermissionRequest(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None

class PermissionResponse(BaseModel):
    permission_id: str
    viewer_user_id: str
    viewer_email: str
    viewer_phone: Optional[str] = None
    viewer_name: Optional[str] = None
    viewer_role: str
    permission_type: str

from datetime import datetime

class PatientListItem(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    email: str
    phone: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = None
    total_sessions: int
    last_session_time: Optional[datetime] = None
    last_session_status: Optional[str] = None
    last_session_ai_label: Optional[str] = None
    last_session_requires_attention: bool = False
    last_session_hr: Optional[float] = None
