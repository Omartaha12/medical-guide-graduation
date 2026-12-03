from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from backend.app.schemas.provider import HealthcareProviderCreate, HealthcareProviderUpdate, HealthcareProviderOut
from backend.app.schemas.auth import UserOut
from backend.app.schemas.assessment import AssessmentOut

# Specialty Schemas
class SpecialtyBase(BaseModel):
    name_en: str = Field(..., min_length=2, max_length=100)
    name_ar: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None

class SpecialtyCreate(SpecialtyBase):
    pass

class SpecialtyUpdate(BaseModel):
    name_en: Optional[str] = None
    name_ar: Optional[str] = None
    description: Optional[str] = None

class SpecialtyOut(SpecialtyBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Symptom/Condition Schemas
class SymptomConditionBase(BaseModel):
    name_en: str = Field(..., min_length=2, max_length=100)
    name_ar: Optional[str] = None
    category: str = Field("symptom", pattern="^(symptom|condition)$")
    related_specialty: Optional[str] = None
    severity_weight: float = 1.0

class SymptomConditionCreate(SymptomConditionBase):
    pass

class SymptomConditionUpdate(BaseModel):
    name_en: Optional[str] = None
    name_ar: Optional[str] = None
    category: Optional[str] = None
    related_specialty: Optional[str] = None
    severity_weight: Optional[float] = None

class SymptomConditionOut(SymptomConditionBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Site Settings Schemas
class SiteSettingOut(BaseModel):
    id: int
    key: str
    value: str
    description: Optional[str] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class SiteSettingUpdate(BaseModel):
    value: str
    description: Optional[str] = None

# Admin Dashboard Stats
class AdminDashboardStats(BaseModel):
    total_providers: int
    total_private_clinics: int = 0
    total_specialties: int
    total_symptoms: int
    total_assessments: int
    total_users: int
    total_image_analyses: int
    emergency_facilities_count: int
    specialties_breakdown: Dict[str, int] = {}
    cities_breakdown: Dict[str, int] = {}
