from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from backend.app.schemas.provider import HealthcareProviderOut

class AssessmentCreate(BaseModel):
    text: str = Field(..., min_length=2, description="Symptoms in Arabic or English")
    confirmed_symptoms: Optional[List[str]] = None
    denied_symptoms: Optional[List[str]] = None
    patient_lat: Optional[float] = None
    patient_lng: Optional[float] = None
    patient_context: Optional[Dict[str, Any]] = None

class AssessmentFollowUp(BaseModel):
    confirmed_symptoms: Optional[List[str]] = None
    denied_symptoms: Optional[List[str]] = None
    patient_lat: Optional[float] = None
    patient_lng: Optional[float] = None
    patient_context: Optional[Dict[str, Any]] = None

class DiseaseCandidate(BaseModel):
    disease: str
    disease_en: Optional[str] = None
    disease_ar: Optional[str] = None
    canonical_name: Optional[str] = None
    name_ar: Optional[str] = None
    specialty: Optional[str] = None
    specialty_ar: Optional[str] = None
    urgency: Optional[str] = None
    urgency_ar: Optional[str] = None
    confidence_level: Optional[str] = None
    confidence_level_ar: Optional[str] = None

class AssessmentOut(BaseModel):
    id: int
    patient_id: Optional[int] = None
    raw_text: str
    extracted_symptoms: List[str] = []
    extracted_symptoms_ar: Optional[List[str]] = []
    confirmed_symptoms: List[str] = []
    confirmed_symptoms_ar: Optional[List[str]] = []
    denied_symptoms: List[str] = []
    denied_symptoms_ar: Optional[List[str]] = []
    concept_count: int = 0
    is_pediatric: bool = False
    patient_context: Optional[Dict[str, Any]] = {}
    
    status: str
    model_name: Optional[str] = "MultinomialNB"
    top1_disease: Optional[str] = None
    top1_disease_en: Optional[str] = None
    top1_disease_ar: Optional[str] = None
    top1_canonical: Optional[str] = None
    top1_name_ar: Optional[str] = None
    top3_diseases: List[Dict[str, Any]] = []
    confidence_level: Optional[str] = None
    confidence_level_ar: Optional[str] = None
    specialty: Optional[str] = None
    specialty_en: Optional[str] = None
    specialty_ar: Optional[str] = None
    specialty_display: Optional[str] = None
    specialty_display_ar: Optional[str] = None
    urgency: Optional[str] = None
    urgency_en: Optional[str] = None
    urgency_ar: Optional[str] = None
    is_emergency: bool = False
    emergency_instructions: Optional[str] = None
    description: Optional[str] = None
    description_en: Optional[str] = None
    description_ar: Optional[str] = None
    precautions: List[str] = []
    precautions_en: Optional[List[str]] = []
    precautions_ar: Optional[List[str]] = []
    home_care_tips: List[str] = []
    home_care_tips_en: Optional[List[str]] = []
    home_care_tips_ar: Optional[List[str]] = []
    watch_out_signs: List[str] = []
    watch_out_signs_en: Optional[List[str]] = []
    watch_out_signs_ar: Optional[List[str]] = []
    follow_up_questions: List[Dict[str, Any]] = []
    
    patient_lat: Optional[float] = None
    patient_lng: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    
    recommended_providers: List[HealthcareProviderOut] = []

    class Config:
        from_attributes = True
