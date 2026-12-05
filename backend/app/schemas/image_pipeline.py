from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict

from backend.app.services.radiology.schemas import RadiologyFinding, RadiologyResult


class ImageUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    modality: str
    stage1_confidence: float
    stage1_features: Dict[str, Any] = {}
    stage2_result: Dict[str, Any] = {}
    radiology_result: Optional[RadiologyResult] = None
    extracted_text: Optional[str] = None
    created_at: datetime


class ImageAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: Optional[int] = None
    original_filename: str
    modality: Optional[str] = None
    stage1_confidence: Optional[float] = None
    stage2_result: Dict[str, Any] = {}
    extracted_text: Optional[str] = None
    features: Dict[str, Any] = {}
    created_at: datetime


__all__ = ["ImageUploadResponse", "ImageAnalysisOut", "RadiologyFinding", "RadiologyResult"]
