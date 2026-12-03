from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.app.models.entities import HealthcareProvider, Specialty, SymptomCondition, Assessment, User, SiteSetting
from backend.app.repositories.admin_repository import AdminRepository
from backend.app.schemas.provider import HealthcareProviderCreate, HealthcareProviderUpdate, HealthcareProviderOut
from backend.app.schemas.admin import (
    SpecialtyCreate, SpecialtyUpdate, SpecialtyOut,
    SymptomConditionCreate, SymptomConditionUpdate, SymptomConditionOut,
    AdminDashboardStats, SiteSettingOut, SiteSettingUpdate
)
from backend.app.schemas.auth import UserOut
from backend.app.schemas.assessment import AssessmentOut
from backend.app.services.assessment_service import AssessmentService

class AdminManagementService:
    """Service encapsulating administrative business logic and full CRUD control."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = AdminRepository(db)
        self.assessment_service = AssessmentService(db)

    # ---------------- Provider CRUD ----------------
    def create_provider(self, req: HealthcareProviderCreate) -> HealthcareProviderOut:
        provider = HealthcareProvider(
            doctor_name=req.doctor_name.strip(),
            doctor_title=req.doctor_title.strip() if req.doctor_title else None,
            specialty=req.specialty.strip(),
            facility_name=req.facility_name.strip(),
            facility_type=req.facility_type.strip(),
            provider_type=req.provider_type or "private_clinic",
            city=req.city.strip(),
            governorate=req.governorate.strip(),
            address=req.address.strip(),
            phone=req.phone.strip(),
            rating=req.rating,
            source_url=req.source_url,
            notes=req.notes,
            availability_timeframe=req.availability_timeframe,
            latitude=req.latitude,
            longitude=req.longitude,
            google_maps_url=req.google_maps_url,
            is_emergency=req.is_emergency,
            is_sample=req.is_sample
        )
        created = self.repo.create_provider(provider)
        return HealthcareProviderOut.model_validate(created)

    def update_provider(self, provider_id: int, req: HealthcareProviderUpdate) -> HealthcareProviderOut:
        provider = self.repo.get_provider(provider_id)
        if not provider:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Healthcare provider not found.")

        update_data = req.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(provider, key, value)

        updated = self.repo.update_provider(provider)
        return HealthcareProviderOut.model_validate(updated)

    def delete_provider(self, provider_id: int) -> bool:
        provider = self.repo.get_provider(provider_id)
        if not provider:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Healthcare provider not found.")
        return self.repo.delete_provider(provider_id)

    def list_providers(self, skip: int = 0, limit: int = 100) -> List[HealthcareProviderOut]:
        providers = self.repo.list_all_providers(skip=skip, limit=limit)
        return [HealthcareProviderOut.model_validate(p) for p in providers]

    # ---------------- Specialty CRUD ----------------
    def create_specialty(self, req: SpecialtyCreate) -> SpecialtyOut:
        existing = self.repo.get_specialty_by_name(req.name_en)
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Specialty already exists.")
        specialty = Specialty(
            name_en=req.name_en.strip(),
            name_ar=req.name_ar.strip(),
            description=req.description
        )
        created = self.repo.create_specialty(specialty)
        return SpecialtyOut.model_validate(created)

    def update_specialty(self, specialty_id: int, req: SpecialtyUpdate) -> SpecialtyOut:
        specialty = self.repo.get_specialty(specialty_id)
        if not specialty:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specialty not found.")
        update_data = req.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(specialty, key, value)
        updated = self.repo.update_specialty(specialty)
        return SpecialtyOut.model_validate(updated)

    def delete_specialty(self, specialty_id: int) -> bool:
        specialty = self.repo.get_specialty(specialty_id)
        if not specialty:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specialty not found.")
        return self.repo.delete_specialty(specialty_id)

    def list_specialties(self, skip: int = 0, limit: int = 100) -> List[SpecialtyOut]:
        items = self.repo.list_all_specialties(skip=skip, limit=limit)
        return [SpecialtyOut.model_validate(s) for s in items]

    # ---------------- Symptom/Condition CRUD ----------------
    def create_symptom(self, req: SymptomConditionCreate) -> SymptomConditionOut:
        existing = self.repo.get_symptom_by_name(req.name_en)
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Symptom/Condition already exists.")
        item = SymptomCondition(
            name_en=req.name_en.strip(),
            name_ar=req.name_ar.strip() if req.name_ar else None,
            category=req.category,
            related_specialty=req.related_specialty,
            severity_weight=req.severity_weight
        )
        created = self.repo.create_symptom(item)
        return SymptomConditionOut.model_validate(created)

    def update_symptom(self, item_id: int, req: SymptomConditionUpdate) -> SymptomConditionOut:
        item = self.repo.get_symptom(item_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Symptom/Condition not found.")
        update_data = req.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(item, key, value)
        updated = self.repo.update_symptom(item)
        return SymptomConditionOut.model_validate(updated)

    def delete_symptom(self, item_id: int) -> bool:
        item = self.repo.get_symptom(item_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Symptom/Condition not found.")
        return self.repo.delete_symptom(item_id)

    def list_symptoms(self, skip: int = 0, limit: int = 200) -> List[SymptomConditionOut]:
        items = self.repo.list_all_symptoms(skip=skip, limit=limit)
        return [SymptomConditionOut.model_validate(s) for s in items]

    # ---------------- Assessments & Users Management ----------------
    def list_assessments(self, skip: int = 0, limit: int = 100) -> List[AssessmentOut]:
        items = self.repo.list_all_assessments(skip=skip, limit=limit)
        return [self.assessment_service._format_assessment_out(a) for a in items]

    def delete_assessment(self, assessment_id: int) -> bool:
        assessment = self.assessment_service.assessment_repo.get_by_id(assessment_id)
        if not assessment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
        return self.repo.delete_assessment(assessment_id)

    def list_users(self, skip: int = 0, limit: int = 100) -> List[UserOut]:
        users = self.repo.list_all_users(skip=skip, limit=limit)
        return [UserOut.model_validate(u) for u in users]

    def delete_user(self, user_id: int) -> bool:
        user = self.repo.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        return self.repo.delete_user(user_id)

    # ---------------- Site Settings Management ----------------
    def list_settings(self) -> List[SiteSettingOut]:
        items = self.repo.list_all_settings()
        return [SiteSettingOut.model_validate(s) for s in items]

    def get_setting(self, key: str) -> Optional[SiteSettingOut]:
        item = self.repo.get_setting_by_key(key)
        if not item:
            return None
        return SiteSettingOut.model_validate(item)

    def update_setting(self, key: str, req: SiteSettingUpdate) -> SiteSettingOut:
        item = self.repo.upsert_setting(key=key, value=req.value, description=req.description)
        return SiteSettingOut.model_validate(item)

    # ---------------- Dashboard Stats ----------------
    def get_dashboard_stats(self) -> AdminDashboardStats:
        counts = self.repo.get_system_counts()
        return AdminDashboardStats(
            total_providers=counts["total_providers"],
            total_private_clinics=counts.get("total_private_clinics", 0),
            total_specialties=counts["total_specialties"],
            total_symptoms=counts["total_symptoms"],
            total_assessments=counts["total_assessments"],
            total_users=counts["total_users"],
            total_image_analyses=counts["total_image_analyses"],
            emergency_facilities_count=counts["emergency_facilities_count"],
            specialties_breakdown=counts["specialties_breakdown"],
            cities_breakdown=counts.get("cities_breakdown", {})
        )
