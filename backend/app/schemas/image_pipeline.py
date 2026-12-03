from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel

class ImageUploadResponse(BaseModel):
    id: int
    original_filename: str
    modality: str
    stage1_confidence: float
    stage1_features: Dict[str, Any] = {}
    stage2_result: Dict[str, Any] = {}
    extracted_text: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ImageAnalysisOut(BaseModel):
    id: int
    patient_id: Optional[int] = None
    original_filename: str
    modality: Optional[str] = None
    stage1_confidence: Optional[float] = None
    stage2_result: Dict[str, Any] = {}
    extracted_text: Optional[str] = None
    features: Dict[str, Any] = {}
    created_at: datetime

    class Config:
        from_attributes = True
