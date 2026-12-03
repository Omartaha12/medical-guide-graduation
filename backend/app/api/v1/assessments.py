from typing import List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import User
from backend.app.schemas.assessment import AssessmentCreate, AssessmentFollowUp, AssessmentOut
from backend.app.services.assessment_service import AssessmentService
from backend.app.services.auth_service import get_current_user_optional, get_current_user

router = APIRouter(prefix="/assessments", tags=["Clinical Decision Support Assessments"])

@router.post("", response_model=AssessmentOut, status_code=status.HTTP_201_CREATED)
def create_assessment(req: AssessmentCreate,
                      patient: Optional[User] = Depends(get_current_user_optional),
                      db: Session = Depends(get_db)):
    """
    Submits a symptom complaint in Arabic or English.
    Executes safety checks, pediatric escalation, directional synonym expansion,
    concept-count gate (<3), and calibrated Naive Bayes prediction.
    If patient coordinates (lat, lng) are provided, computes nearest matching providers by distance.
    """
    service = AssessmentService(db)
    return service.create_assessment(req, patient=patient)

@router.post("/{id}/followup", response_model=AssessmentOut)
def process_followup(id: int,
                     req: AssessmentFollowUp,
                     patient: Optional[User] = Depends(get_current_user_optional),
                     db: Session = Depends(get_db)):
    """
    Answers follow-up questions with confirmed and denied symptoms.
    Explicitly tracks denied symptoms so they never re-appear, re-runs inference,
    and updates candidate differential diagnoses.
    """
    service = AssessmentService(db)
    return service.process_followup(id, req, patient=patient)

@router.get("", response_model=List[AssessmentOut])
def list_assessments(skip: int = 0,
                     limit: int = 50,
                     user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    """
    Lists past assessments for the authenticated patient.
    """
    service = AssessmentService(db)
    return service.list_patient_assessments(patient_id=user.id, skip=skip, limit=limit)

@router.get("/{id}", response_model=AssessmentOut)
def get_assessment(id: int,
                   user: Optional[User] = Depends(get_current_user_optional),
                   db: Session = Depends(get_db)):
    """
    Retrieves full details of a specific clinical assessment.
    """
    service = AssessmentService(db)
    return service.get_assessment(id, user=user)
