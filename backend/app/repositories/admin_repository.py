from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.models.entities import (
    HealthcareProvider, Specialty, SymptomCondition, Assessment, User, ImageAnalysis, SiteSetting
)
from backend.app.repositories.base import BaseRepository
from backend.app.repositories.provider_repository import ProviderRepository
from backend.app.repositories.assessment_repository import AssessmentRepository
from backend.app.repositories.user_repository import UserRepository

class AdminRepository:
    """Encapsulates admin-level data access operations across all system entities (Repository Pattern)."""

    def __init__(self, db: Session):
        self.db = db
        self.provider_repo = ProviderRepository(db)
        self.specialty_repo = BaseRepository[Specialty](Specialty, db)
        self.symptom_repo = BaseRepository[SymptomCondition](SymptomCondition, db)
        self.assessment_repo = AssessmentRepository(db)
        self.user_repo = UserRepository(db)
        self.image_repo = BaseRepository[ImageAnalysis](ImageAnalysis, db)
        self.setting_repo = BaseRepository[SiteSetting](SiteSetting, db)

    # Provider operations
    def create_provider(self, provider: HealthcareProvider) -> HealthcareProvider:
        return self.provider_repo.create(provider)

    def get_provider(self, id: int) -> Optional[HealthcareProvider]:
        return self.provider_repo.get_by_id(id)

    def update_provider(self, provider: HealthcareProvider) -> HealthcareProvider:
        return self.provider_repo.update(provider)

    def delete_provider(self, id: int) -> bool:
        return self.provider_repo.delete(id)

    def list_all_providers(self, skip: int = 0, limit: int = 200) -> List[HealthcareProvider]:
        return self.provider_repo.get_all(skip=skip, limit=limit)

    # Specialty operations
    def create_specialty(self, specialty: Specialty) -> Specialty:
        return self.specialty_repo.create(specialty)

    def get_specialty(self, id: int) -> Optional[Specialty]:
        return self.specialty_repo.get_by_id(id)

    def get_specialty_by_name(self, name_en: str) -> Optional[Specialty]:
        return self.db.query(Specialty).filter(Specialty.name_en.ilike(name_en)).first()

    def update_specialty(self, specialty: Specialty) -> Specialty:
        return self.specialty_repo.update(specialty)

    def delete_specialty(self, id: int) -> bool:
        return self.specialty_repo.delete(id)

    def list_all_specialties(self, skip: int = 0, limit: int = 100) -> List[Specialty]:
        return self.specialty_repo.get_all(skip=skip, limit=limit)

    # Symptom/Condition operations
    def create_symptom(self, item: SymptomCondition) -> SymptomCondition:
        return self.symptom_repo.create(item)

    def get_symptom(self, id: int) -> Optional[SymptomCondition]:
        return self.symptom_repo.get_by_id(id)

    def get_symptom_by_name(self, name_en: str) -> Optional[SymptomCondition]:
        return self.db.query(SymptomCondition).filter(SymptomCondition.name_en.ilike(name_en)).first()

    def update_symptom(self, item: SymptomCondition) -> SymptomCondition:
        return self.symptom_repo.update(item)

    def delete_symptom(self, id: int) -> bool:
        return self.symptom_repo.delete(id)

    def list_all_symptoms(self, skip: int = 0, limit: int = 200) -> List[SymptomCondition]:
        return self.symptom_repo.get_all(skip=skip, limit=limit)

    # Assessment operations
    def list_all_assessments(self, skip: int = 0, limit: int = 100) -> List[Assessment]:
        return self.assessment_repo.get_all_ordered(skip=skip, limit=limit)

    def delete_assessment(self, id: int) -> bool:
        return self.assessment_repo.delete(id)

    # User operations
    def list_all_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        return self.user_repo.get_all(skip=skip, limit=limit)

    def delete_user(self, id: int) -> bool:
        return self.user_repo.delete(id)

    # Image analyses
    def list_all_image_analyses(self, skip: int = 0, limit: int = 100) -> List[ImageAnalysis]:
        return self.image_repo.get_all(skip=skip, limit=limit)

    # Site Settings
    def list_all_settings(self) -> List[SiteSetting]:
        return self.setting_repo.get_all(skip=0, limit=100)

    def get_setting_by_key(self, key: str) -> Optional[SiteSetting]:
        return self.db.query(SiteSetting).filter(SiteSetting.key == key).first()

    def upsert_setting(self, key: str, value: str, description: Optional[str] = None) -> SiteSetting:
        setting = self.get_setting_by_key(key)
        if setting:
            setting.value = value
            if description:
                setting.description = description
            self.db.commit()
            self.db.refresh(setting)
            return setting
        new_setting = SiteSetting(key=key, value=value, description=description)
        return self.setting_repo.create(new_setting)

    # Statistics aggregation
    def get_system_counts(self) -> Dict[str, Any]:
        total_providers = self.db.query(func.count(HealthcareProvider.id)).scalar() or 0
        total_private_clinics = self.db.query(func.count(HealthcareProvider.id)).filter(HealthcareProvider.provider_type == "private_clinic").scalar() or 0
        emergency_count = self.db.query(func.count(HealthcareProvider.id)).filter(HealthcareProvider.is_emergency == True).scalar() or 0
        total_specialties = self.db.query(func.count(Specialty.id)).scalar() or 0
        total_symptoms = self.db.query(func.count(SymptomCondition.id)).scalar() or 0
        total_assessments = self.db.query(func.count(Assessment.id)).scalar() or 0
        total_users = self.db.query(func.count(User.id)).scalar() or 0
        total_images = self.db.query(func.count(ImageAnalysis.id)).scalar() or 0

        # Specialty breakdown
        breakdown = {}
        spec_rows = (
            self.db.query(HealthcareProvider.specialty, func.count(HealthcareProvider.id))
            .group_by(HealthcareProvider.specialty)
            .all()
        )
        for spec, cnt in spec_rows:
            breakdown[spec] = cnt

        # Cities breakdown
        cities_breakdown = {}
        city_rows = (
            self.db.query(HealthcareProvider.city, func.count(HealthcareProvider.id))
            .group_by(HealthcareProvider.city)
            .all()
        )
        for city_name, cnt in city_rows:
            if city_name:
                cities_breakdown[city_name] = cnt

        return {
            "total_providers": total_providers,
            "total_private_clinics": total_private_clinics,
            "emergency_facilities_count": emergency_count,
            "total_specialties": total_specialties,
            "total_symptoms": total_symptoms,
            "total_assessments": total_assessments,
            "total_users": total_users,
            "total_image_analyses": total_images,
            "specialties_breakdown": breakdown,
            "cities_breakdown": cities_breakdown
        }
