import io
import os
from typing import Dict, Any, Optional, Union
from sqlalchemy.orm import Session
from PIL import Image

from backend.app.models.entities import ImageAnalysis, User
from backend.app.services.image_pipeline.modality_classifier import ImageModalityClassifier
from backend.app.services.image_pipeline.handler_factory import ImageHandlerFactory


class ImagePipelineService:
    """
    Two-Stage Multi-Type Image Analysis Orchestration Service (OOP Facade).
    Processes images strictly in-memory (BytesIO, bytes, PIL.Image) to guarantee patient privacy.
    - Stage 1: Modality Classification (Prescription, Lab Report, Medical Scan, Skin Lesion)
    - Stage 2: Modality-Specific Feature Extraction, OCR & Structured Clinical Verification
    """

    def __init__(self, db: Session):
        self.db = db
        self.classifier = ImageModalityClassifier()
        self.factory = ImageHandlerFactory

    def process_uploaded_image(self,
                               image_input: Union[str, bytes, io.BytesIO, Image.Image],
                               original_filename: str,
                               patient: Optional[User] = None) -> Dict[str, Any]:
        """
        Executes the end-to-end two-stage medical image pipeline in memory.
        Persists diagnostic extraction metadata without writing raw image bytes to disk.
        """
        # Stage 1: Modality Classification
        modality, confidence = self.classifier.classify(image_input)
        stage1_features = self.classifier.get_last_features()

        # Stage 2: Modality-Specific Strategy Processing
        handler = self.factory.create(modality)
        stage2_result = handler.process(image_input)

        if "handler_strategy" not in stage2_result:
            stage2_result["handler_strategy"] = handler.__class__.__name__

        # Ensure default specialty if none was assigned by handler
        if not stage2_result.get("suggested_specialty"):
            if modality.lower() == "skin_lesion":
                stage2_result["suggested_specialty"] = "Dermatology"
            elif modality.lower() == "medical_scan":
                stage2_result["suggested_specialty"] = "Pulmonology"
            elif modality.lower() == "prescription":
                stage2_result["suggested_specialty"] = "Internal Medicine"
            elif modality.lower() == "lab_report":
                stage2_result["suggested_specialty"] = "Internal Medicine"

        # Save to SQLite image_analyses table (in-memory path marker for zero disk retention)
        record = ImageAnalysis(
            patient_id=patient.id if patient else None,
            original_filename=original_filename,
            stored_path="memory://in-memory",
            modality=modality,
            stage1_confidence=confidence,
            stage2_result=stage2_result,
            extracted_text=stage2_result.get("extracted_text"),
            features=stage1_features
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)

        return {
            "id": record.id,
            "original_filename": original_filename,
            "modality": modality,
            "stage1_confidence": confidence,
            "stage1_features": stage1_features,
            "stage2_result": stage2_result,
            "extracted_text": record.extracted_text,
            "created_at": record.created_at
        }

    def get_analysis_by_id(self, analysis_id: int) -> Optional[ImageAnalysis]:
        """Retrieves stored analysis by primary key."""
        return self.db.query(ImageAnalysis).filter(ImageAnalysis.id == analysis_id).first()
