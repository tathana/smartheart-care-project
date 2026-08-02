from sqlalchemy import Column, String, Integer, Float, DateTime, Date, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base

class Role(Base):
    __tablename__ = 'roles'
    role_id = Column(String(50), primary_key=True)
    role_name = Column(String(100), nullable=False)
    
    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = 'users'
    user_id = Column(String(50), primary_key=True)
    role_id = Column(String(50), ForeignKey('roles.role_id', ondelete='SET NULL'))
    full_name = Column(String(255))
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(50), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    gender = Column(String(20))
    date_of_birth = Column(Date)

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        from datetime import date
        today = date.today()
        calculated_age = today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return str(calculated_age)

    role = relationship("Role", back_populates="users")
    devices = relationship("Device", back_populates="user")
    sessions = relationship("EcgSession", back_populates="user")
    health_notes = relationship("HealthNote", back_populates="user")
    alerts = relationship("Alert", foreign_keys='Alert.user_id', back_populates="user")
    permissions_owned = relationship("AccessPermission", foreign_keys='AccessPermission.owner_user_id', back_populates="owner")
    permissions_viewed = relationship("AccessPermission", foreign_keys='AccessPermission.viewer_user_id', back_populates="viewer")

class AccessPermission(Base):
    __tablename__ = 'access_permissions'
    permission_id = Column(String(50), primary_key=True)
    owner_user_id = Column(String(50), ForeignKey('users.user_id', ondelete='CASCADE'))
    viewer_user_id = Column(String(50), ForeignKey('users.user_id', ondelete='CASCADE'))
    permission_type = Column(String(50))
    granted_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", foreign_keys=[owner_user_id], back_populates="permissions_owned")
    viewer = relationship("User", foreign_keys=[viewer_user_id], back_populates="permissions_viewed")

class Device(Base):
    __tablename__ = 'devices'
    device_id = Column(String(50), primary_key=True)
    user_id = Column(String(50), ForeignKey('users.user_id', ondelete='SET NULL'))
    device_serial = Column(String(100), unique=True)
    model = Column(String(100))

    user = relationship("User", back_populates="devices")
    sessions = relationship("EcgSession", back_populates="device")

class EcgSession(Base):
    __tablename__ = 'ecg_sessions'
    session_id = Column(String(50), primary_key=True)
    user_id = Column(String(50), ForeignKey('users.user_id', ondelete='CASCADE'))
    device_id = Column(String(50), ForeignKey('devices.device_id', ondelete='SET NULL'))
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    avg_heart_rate = Column(Float)
    signal_quality = Column(String(50))
    reliability_score = Column(Float)
    status = Column(String(50), default='uploaded')
    status_message = Column(Text)
    status_updated_at = Column(DateTime(timezone=True), server_default=func.now())
    processing_started_at = Column(DateTime(timezone=True))
    processing_finished_at = Column(DateTime(timezone=True))

    user = relationship("User", back_populates="sessions")
    device = relationship("Device", back_populates="sessions")
    raw_reference = relationship("EcgRawReference", back_populates="session", uselist=False, cascade="all, delete-orphan")
    session_result = relationship("SessionResult", back_populates="session", uselist=False, cascade="all, delete-orphan")
    windows = relationship("EcgWindow", back_populates="session", cascade="all, delete-orphan")
    health_notes = relationship("HealthNote", back_populates="session", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="session", cascade="all, delete-orphan")

class HealthNote(Base):
    __tablename__ = 'health_notes'
    note_id = Column(String(50), primary_key=True)
    session_id = Column(String(50), ForeignKey('ecg_sessions.session_id', ondelete='CASCADE'))
    user_id = Column(String(50), ForeignKey('users.user_id', ondelete='CASCADE'))
    date = Column(Date)
    symptom = Column(String(255))
    description = Column(Text)
    severity = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    session = relationship("EcgSession", back_populates="health_notes")
    user = relationship("User", back_populates="health_notes")

class Alert(Base):
    __tablename__ = 'alerts'
    __table_args__ = (UniqueConstraint('alert_key', name='uq_alerts_alert_key'),)
    alert_id = Column(String(50), primary_key=True)
    user_id = Column(String(50), ForeignKey('users.user_id', ondelete='CASCADE'))
    session_id = Column(String(50), ForeignKey('ecg_sessions.session_id', ondelete='CASCADE'))
    alert_type = Column(String(100))
    alert_key = Column(String(255), nullable=False)
    severity = Column(String(50), nullable=False, default='attention')
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default='open')
    source = Column(String(100), nullable=False, default='clinical_safety_gate')
    contract_version = Column(String(100), nullable=False)
    contract_artifact_sha256 = Column(String(64), nullable=False)
    alert_time = Column(DateTime(timezone=True), server_default=func.now())
    acknowledged_at = Column(DateTime(timezone=True))
    acknowledged_by_user_id = Column(String(50), ForeignKey('users.user_id', ondelete='SET NULL'))

    session = relationship("EcgSession", back_populates="alerts")
    user = relationship("User", foreign_keys=[user_id], back_populates="alerts")

class EcgRawReference(Base):
    __tablename__ = 'ecg_raw_references'
    raw_reference_id = Column(String(50), primary_key=True)
    session_id = Column(String(50), ForeignKey('ecg_sessions.session_id', ondelete='CASCADE'), unique=True)
    file_path = Column(String(500), nullable=False)
    checksum = Column(String(255))
    source_sampling_rate = Column(Integer, nullable=False)

    session = relationship("EcgSession", back_populates="raw_reference")

class SessionResult(Base):
    __tablename__ = 'session_results'
    result_id = Column(String(50), primary_key=True)
    session_id = Column(String(50), ForeignKey('ecg_sessions.session_id', ondelete='CASCADE'), unique=True)
    final_label = Column(String(50))
    final_confidence = Column(Float)
    consistency_score = Column(Float)
    uncertainty_score = Column(Float)
    recommendation = Column(Text)
    risk_level = Column(String(50))
    report_summary = Column(Text)
    safety_gate_version = Column(String(100))
    safety_decision = Column(String(20))
    safety_failed_gates_json = Column(Text)
    safety_warnings_json = Column(Text)
    safety_audit_json = Column(Text)
    decision_contract_version = Column(String(100))
    decision_mode = Column(String(100))
    decision_artifact_sha256 = Column(String(64))
    secondary_alerts_json = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("EcgSession", back_populates="session_result")

class EcgWindow(Base):
    __tablename__ = 'ecg_windows'
    window_id = Column(String(50), primary_key=True)
    session_id = Column(String(50), ForeignKey('ecg_sessions.session_id', ondelete='CASCADE'))
    window_start = Column(DateTime(timezone=True), nullable=False)
    window_end = Column(DateTime(timezone=True), nullable=False)

    session = relationship("EcgSession", back_populates="windows")
    rr_feature = relationship("RrFeature", back_populates="window", uselist=False, cascade="all, delete-orphan")
    morphology_feature = relationship("WindowMorphologyFeature", back_populates="window", uselist=False, cascade="all, delete-orphan")
    ai_analysis = relationship("AiAnalysis", back_populates="window", uselist=False, cascade="all, delete-orphan")
    beats = relationship("EcgBeat", back_populates="window", cascade="all, delete-orphan")

class RrFeature(Base):
    __tablename__ = 'rr_features'
    feature_id = Column(String(50), primary_key=True)
    window_id = Column(String(50), ForeignKey('ecg_windows.window_id', ondelete='CASCADE'), unique=True)
    hr_avg = Column(Float)
    rr_mean = Column(Float)
    rr_std = Column(Float)
    rmssd = Column(Float)
    cv_rr = Column(Float)

    window = relationship("EcgWindow", back_populates="rr_feature")

class WindowMorphologyFeature(Base):
    __tablename__ = 'window_morphology_features'
    feature_id = Column(String(50), primary_key=True)
    window_id = Column(String(50), ForeignKey('ecg_windows.window_id', ondelete='CASCADE'), unique=True)
    p_abn_max = Column(Float)
    p_abn_mean = Column(Float)
    morphology_stability = Column(Float)
    beat_count = Column(Integer)
    abnormal_ratio = Column(Float)
    qrs_ratio = Column(Float)

    window = relationship("EcgWindow", back_populates="morphology_feature")

class AiAnalysis(Base):
    __tablename__ = 'ai_analysis'
    analysis_id = Column(String(50), primary_key=True)
    window_id = Column(String(50), ForeignKey('ecg_windows.window_id', ondelete='CASCADE'), unique=True)
    window_start = Column(DateTime(timezone=True), nullable=False)
    window_end = Column(DateTime(timezone=True), nullable=False)
    normal_prob = Column(Float)
    af_prob = Column(Float)
    pac_prob = Column(Float)
    pvc_prob = Column(Float)
    normal_prob_cal = Column(Float)
    af_prob_cal = Column(Float)
    pac_prob_cal = Column(Float)
    pvc_prob_cal = Column(Float)
    fusion_logits_json = Column(Text)
    fusion_probs_raw_json = Column(Text)
    fusion_calibration_method = Column(String(100))
    fusion_calibration_artifact_sha256 = Column(String(64))
    consistency_score = Column(Float)
    entropy_score = Column(Float)
    confidence_score = Column(Float)
    uncertainty_score = Column(Float)
    model_version = Column(String(50))
    risk_level = Column(String(50))
    prediction_label = Column(String(50))
    reasoning_message = Column(Text)

    window = relationship("EcgWindow", back_populates="ai_analysis")

class EcgBeat(Base):
    __tablename__ = 'ecg_beats'
    beat_id = Column(String(50), primary_key=True)
    window_id = Column(String(50), ForeignKey('ecg_windows.window_id', ondelete='CASCADE'))
    r_peak_index = Column(Integer, nullable=False)
    beat_start = Column(DateTime(timezone=True), nullable=False)
    beat_end = Column(DateTime(timezone=True), nullable=False)
    beat_quality = Column(Float)

    window = relationship("EcgWindow", back_populates="beats")
    analysis = relationship("BeatAnalysis", back_populates="beat", uselist=False, cascade="all, delete-orphan")

class BeatAnalysis(Base):
    __tablename__ = 'beat_analysis'
    beat_analysis_id = Column(String(50), primary_key=True)
    beat_id = Column(String(50), ForeignKey('ecg_beats.beat_id', ondelete='CASCADE'), unique=True)
    p_abnormality = Column(Float)
    t_abnormality = Column(Float)
    qrs_abnormality = Column(Float)
    beat_label = Column(String(50))
    beat_confidence = Column(Float)

    beat = relationship("EcgBeat", back_populates="analysis")
