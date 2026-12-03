from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.entities import Assessment
from backend.app.repositories.base import BaseRepository

class AssessmentRepository(BaseRepository[Assessment]):
    """Repository handling assessment persistence and querying (Repository Pattern)."""

    def __init__(self, db: Session):
        super().__init__(Assessment, db)

    def get_by_patient(self, patient_id: int, skip: int = 0, limit: int = 100) -> List[Assessment]:
        return (
            self.db.query(Assessment)
            .filter(Assessment.patient_id == patient_id)
            .order_by(Assessment.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_all_ordered(self, skip: int = 0, limit: int = 100) -> List[Assessment]:
        return (
            self.db.query(Assessment)
            .order_by(Assessment.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
