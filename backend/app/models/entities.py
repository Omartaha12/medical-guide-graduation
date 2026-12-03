from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, JSON, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class User(Base):
    """User account entity. Supports 'patient' and 'admin' roles strictly."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="patient")  # "patient", "admin"
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    assessments = relationship("Assessment", back_populates="patient", cascade="all, delete-orphan")
    image_analyses = relationship("ImageAnalysis", back_populates="patient", cascade="all, delete-orphan")


class Assessment(Base):
    """Clinical Decision Support assessment record."""
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    # Clinical input
    raw_text = Column(Text, nullable=False)
    extracted_symptoms = Column(JSON, default=list)
    confirmed_symptoms = Column(JSON, default=list)
    denied_symptoms = Column(JSON, default=list)
    concept_count = Column(Integer, default=0)
    is_pediatric = Column(Boolean, default=False)
    
    # AI Diagnosis & Pipeline Result
    status = Column(String(50), nullable=False)  # success, more_symptoms_needed, emergency_alert, etc.
    top1_disease = Column(String(150), nullable=True)
    top1_canonical = Column(String(150), nullable=True)
    top1_name_ar = Column(String(150), nullable=True)
    top3_diseases = Column(JSON, default=list)
    confidence_level = Column(String(50), nullable=True)  # High, Medium, Low
    specialty = Column(String(100), nullable=True)
    specialty_display = Column(String(150), nullable=True)
    urgency = Column(String(50), nullable=True)  # Normal, Important, Emergency
    is_emergency = Column(Boolean, default=False)
    emergency_instructions = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    precautions = Column(JSON, default=list)
    follow_up_questions = Column(JSON, default=list)
    full_result_payload = Column(JSON, default=dict)
    
    # Geolocation coordinates of patient at assessment time
    patient_lat = Column(Float, nullable=True)
    patient_lng = Column(Float, nullable=True)
    
    # Structured patient intake context (age, sex, duration, severity, chronic conditions)
    patient_context = Column(JSON, default=dict, nullable=True)
    
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    patient = relationship("User", back_populates="assessments")


class HealthcareProvider(Base):
    """Admin-managed directory record for private clinics, specialized doctors, and hospitals."""
    __tablename__ = "healthcare_providers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    doctor_name = Column(String(200), nullable=False)
    doctor_title = Column(String(100), nullable=True, default="استشاري")  # أ.د، استشاري، أخصائي
    specialty = Column(String(100), nullable=False, index=True)
    facility_name = Column(String(200), nullable=False)
    facility_type = Column(String(100), nullable=False, default="Hospital")
    provider_type = Column(String(50), nullable=False, default="hospital", index=True)  # "private_clinic" | "hospital"
    city = Column(String(100), nullable=False, default="Tanta", index=True)  # Tanta, Shebin El-Kom, Cairo
    governorate = Column(String(100), nullable=False, default="Gharbia", index=True)
    address = Column(String(300), nullable=False)
    phone = Column(String(50), nullable=False)
    rating = Column(Float, default=4.8)
    source_url = Column(String(300), nullable=True)
    verified_by = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    
    # Working hours and days availability
    availability_timeframe = Column(String(200), nullable=True)
    
    # Geospatial Coordinates & Links
    latitude = Column(Float, nullable=False, index=True)
    longitude = Column(Float, nullable=False, index=True)
    google_maps_url = Column(String(500), nullable=True)

    # Rich clinical directory attributes (e.g. Tabibak Delta dataset)
    fees = Column(Integer, nullable=True)
    sub_specialty_tags = Column(Text, nullable=True)
    reviews_highlights = Column(Text, nullable=True)
    source = Column(String(100), nullable=True, default="local_verified_tanta")
    
    is_emergency = Column(Boolean, default=False, index=True)
    is_sample = Column(Boolean, default=False, index=True)
    
    created_at = Column(DateTime, default=utc_now)


class Specialty(Base):
    """Admin-managed medical specialties catalog."""
    __tablename__ = "specialties"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name_en = Column(String(100), unique=True, index=True, nullable=False)
    name_ar = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class SymptomCondition(Base):
    """Admin-managed symptom and condition reference dataset."""
    __tablename__ = "symptom_conditions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name_en = Column(String(100), unique=True, index=True, nullable=False)
    name_ar = Column(String(100), nullable=True)
    category = Column(String(50), nullable=False, default="symptom")  # "symptom", "condition"
    related_specialty = Column(String(100), nullable=True)
    severity_weight = Column(Float, default=1.0)
    created_at = Column(DateTime, default=utc_now)


class ImageAnalysis(Base):
    """Image analysis results from the two-stage classification and clustering pipeline."""
    __tablename__ = "image_analyses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    original_filename = Column(String(300), nullable=False)
    stored_path = Column(String(500), nullable=False)
    
    # Stage 1: Modality classification
    modality = Column(String(50), nullable=True)  # Prescription, Lab_Report, Medical_Scan, Skin_Lesion
    stage1_confidence = Column(Float, nullable=True)
    
    # Stage 2: Modality-specific processing result
    stage2_result = Column(JSON, default=dict)
    extracted_text = Column(Text, nullable=True)
    features = Column(JSON, default=dict)
    
    created_at = Column(DateTime, default=utc_now)

    # Relationships
    patient = relationship("User", back_populates="image_analyses")


class SiteSetting(Base):
    """Admin-configurable platform settings and content (Hero text, Disclaimer, Hotlines)."""
    __tablename__ = "site_settings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=False)
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
