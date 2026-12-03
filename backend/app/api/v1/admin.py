from typing import List
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import User
from backend.app.services.auth_service import admin_guard
from backend.app.services.admin_management_service import AdminManagementService
from backend.app.schemas.provider import HealthcareProviderCreate, HealthcareProviderUpdate, HealthcareProviderOut
from backend.app.schemas.admin import (
    SpecialtyCreate, SpecialtyUpdate, SpecialtyOut,
    SymptomConditionCreate, SymptomConditionUpdate, SymptomConditionOut,
    AdminDashboardStats, SiteSettingOut, SiteSettingUpdate
)
from backend.app.schemas.auth import UserOut
from backend.app.schemas.assessment import AssessmentOut

router = APIRouter(prefix="/admin", tags=["Admin System Management & Full CRUD"])

# ----------------- Dashboard Statistics -----------------
@router.get("/stats", response_model=AdminDashboardStats)
def get_dashboard_stats(admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Returns system-wide aggregated metrics and specialty distribution."""
    service = AdminManagementService(db)
    return service.get_dashboard_stats()

# ----------------- Healthcare Providers CRUD -----------------
@router.get("/providers", response_model=List[HealthcareProviderOut])
def list_providers(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                   admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Admin view of all healthcare providers with administrative details."""
    service = AdminManagementService(db)
    return service.list_providers(skip=skip, limit=limit)

@router.post("/providers", response_model=HealthcareProviderOut, status_code=status.HTTP_201_CREATED)
def create_provider(req: HealthcareProviderCreate,
                    admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Creates a new healthcare provider directory record."""
    service = AdminManagementService(db)
    return service.create_provider(req)

@router.put("/providers/{id}", response_model=HealthcareProviderOut)
def update_provider(id: int, req: HealthcareProviderUpdate,
                    admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Updates an existing healthcare provider record."""
    service = AdminManagementService(db)
    return service.update_provider(id, req)

@router.delete("/providers/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_provider(id: int, admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Deletes a healthcare provider record."""
    service = AdminManagementService(db)
    service.delete_provider(id)
    return None

# ----------------- Medical Specialties CRUD -----------------
@router.get("/specialties", response_model=List[SpecialtyOut])
def list_specialties(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200),
                     admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Lists all medical specialties in the catalog."""
    service = AdminManagementService(db)
    return service.list_specialties(skip=skip, limit=limit)

@router.post("/specialties", response_model=SpecialtyOut, status_code=status.HTTP_201_CREATED)
def create_specialty(req: SpecialtyCreate,
                     admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Creates a new medical specialty entry."""
    service = AdminManagementService(db)
    return service.create_specialty(req)

@router.put("/specialties/{id}", response_model=SpecialtyOut)
def update_specialty(id: int, req: SpecialtyUpdate,
                     admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Updates a medical specialty."""
    service = AdminManagementService(db)
    return service.update_specialty(id, req)

@router.delete("/specialties/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_specialty(id: int, admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Deletes a medical specialty."""
    service = AdminManagementService(db)
    service.delete_specialty(id)
    return None

# ----------------- Symptom & Condition Datasets CRUD -----------------
@router.get("/symptoms", response_model=List[SymptomConditionOut])
def list_symptoms(skip: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500),
                  admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Lists all symptom and condition dataset items."""
    service = AdminManagementService(db)
    return service.list_symptoms(skip=skip, limit=limit)

@router.post("/symptoms", response_model=SymptomConditionOut, status_code=status.HTTP_201_CREATED)
def create_symptom(req: SymptomConditionCreate,
                   admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Creates a new symptom or condition record."""
    service = AdminManagementService(db)
    return service.create_symptom(req)

@router.put("/symptoms/{id}", response_model=SymptomConditionOut)
def update_symptom(id: int, req: SymptomConditionUpdate,
                   admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Updates an existing symptom or condition record."""
    service = AdminManagementService(db)
    return service.update_symptom(id, req)

@router.delete("/symptoms/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_symptom(id: int, admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Deletes a symptom or condition record."""
    service = AdminManagementService(db)
    service.delete_symptom(id)
    return None

# ----------------- System Assessments Management -----------------
@router.get("/assessments", response_model=List[AssessmentOut])
def list_all_assessments(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200),
                         admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Lists all clinical assessments across the entire system."""
    service = AdminManagementService(db)
    return service.list_assessments(skip=skip, limit=limit)

@router.delete("/assessments/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assessment(id: int, admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Deletes an assessment record."""
    service = AdminManagementService(db)
    service.delete_assessment(id)
    return None

# ----------------- System Users Management -----------------
@router.get("/users", response_model=List[UserOut])
def list_users(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200),
               admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Lists registered system users."""
    service = AdminManagementService(db)
    return service.list_users(skip=skip, limit=limit)

@router.delete("/users/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(id: int, admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Deletes a user account."""
    service = AdminManagementService(db)
    service.delete_user(id)
    return None

# ----------------- Site Settings Management -----------------
@router.get("/settings", response_model=List[SiteSettingOut])
def list_settings(db: Session = Depends(get_db)):
    """Lists all site settings (accessible for dynamic UI configuration)."""
    service = AdminManagementService(db)
    return service.list_settings()

@router.put("/settings/{key}", response_model=SiteSettingOut)
def update_setting(key: str, req: SiteSettingUpdate,
                   admin: User = Depends(admin_guard), db: Session = Depends(get_db)):
    """Updates a site setting value and description (Admin only)."""
    service = AdminManagementService(db)
    return service.update_setting(key, req)
