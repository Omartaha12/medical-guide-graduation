import io
import os
from typing import Optional, List
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Response
from PIL import Image
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import User, ImageAnalysis
from backend.app.services.auth_service import get_current_user_optional, get_current_user
from backend.app.schemas.image_pipeline import ImageUploadResponse, ImageAnalysisOut, RadiologyResult
from backend.app.services.image_pipeline.pipeline_service import ImagePipelineService
from backend.app.services.image_pipeline.sample_generator import generate_sample_image
from backend.app.services.radiology.orchestrator import radiology_orchestrator

router = APIRouter(prefix="/images", tags=["Medical Image Analysis Pipeline"])

MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB limit
ALLOWED_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff")


async def _read_and_validate_upload(file: UploadFile) -> bytes:
    """Validates extension, byte size (<10MB), and PIL image integrity strictly in memory."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"صيغة الملف '{ext}' غير مدعومة. الصيغ المدعومة هي: JPG, JPEG, PNG, WEBP, BMP, TIFF / Unsupported image format '{ext}'."
        )

    try:
        contents = await file.read(MAX_IMAGE_SIZE_BYTES + 1024)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"خطأ في قراءة ملف الصورة / Error reading file: {exc}"
        )

    if len(contents) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="حجم الملف يتجاوز الحد الأقصى المسموح به (10 ميجابايت). يرجى اختيار صورة أصغر / File size exceeds maximum limit of 10MB."
        )

    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="الملف فارغ، يرجى رفع صورة صالحة / File is empty, please upload a valid image."
        )

    try:
        with Image.open(io.BytesIO(contents)) as test_img:
            test_img.verify()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ملف الصورة تالف أو غير صالح للقراءة / Invalid or corrupt image file."
        )

    return contents


@router.post("/analyze", response_model=ImageUploadResponse, status_code=status.HTTP_201_CREATED)
async def analyze_medical_image(
    file: UploadFile = File(...),
    patient: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Two-Stage Multi-Type Image Classification & Processing Pipeline:
    - Stage 1: Automatic Modality Classification (Prescription, Lab Report, Medical Scan, Skin Lesion)
    - Stage 2: Modality-Specific Feature Extraction, OCR & Structured Clinical Verification
    Processed strictly in-memory (io.BytesIO) to protect patient privacy and confidential health data.
    Zero disk storage of raw patient images.
    """
    contents = await _read_and_validate_upload(file)

    try:
        service = ImagePipelineService(db)
        return service.process_uploaded_image(
            image_input=io.BytesIO(contents),
            original_filename=file.filename or "medical_image.jpg",
            patient=patient
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Image analysis pipeline error: {str(e)}"
        )


@router.post("/radiology/analyze", response_model=RadiologyResult, status_code=status.HTTP_200_OK)
async def analyze_radiology_scan(
    file: UploadFile = File(...),
    patient: User = Depends(get_current_user),
):
    """
    Direct OOP Multi-Modality Radiology Endpoint (Flutter & Mobile Ready):
    Routes scan strictly in-memory via RadiologyOrchestrator -> (chest_xray, brain_mri, bone_xray, unsupported)
    and returns strongly-typed RadiologyResult JSON with Grad-CAM base64 overlay & interim guidance.
    """
    contents = await _read_and_validate_upload(file)
    try:
        return radiology_orchestrator.analyze(io.BytesIO(contents))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Radiology pipeline error: {exc}",
        )


@router.get("", response_model=List[ImageAnalysisOut])
def list_image_analyses(
    skip: int = 0,
    limit: int = 20,
    patient: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """Lists past medical image analyses for the authenticated patient or recent general checks."""
    query = db.query(ImageAnalysis)
    if patient and patient.role == "patient":
        query = query.filter(ImageAnalysis.patient_id == patient.id)
    analyses = query.order_by(ImageAnalysis.created_at.desc()).offset(skip).limit(limit).all()
    return analyses


@router.get("/{id}", response_model=ImageAnalysisOut)
def get_image_analysis(id: int, db: Session = Depends(get_db)):
    """Retrieves previous image analysis results by ID."""
    service = ImagePipelineService(db)
    record = service.get_analysis_by_id(id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image analysis not found.")
    return record


@router.get("/samples/{sample_type}")
def get_sample_image(sample_type: str):
    """
    Returns a dynamically synthesized medical sample image (PNG)
    for instant testing and demonstration (prescription, lab_report, medical_scan, skin_lesion).
    """
    try:
        data = generate_sample_image(sample_type)
        return Response(content=data, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/analyze-sample/{sample_type}", response_model=ImageUploadResponse, status_code=status.HTTP_201_CREATED)
def analyze_sample_image(
    sample_type: str,
    patient: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    One-click automated analysis of synthesized clinical images strictly in memory.
    Zero disk writing for maximum privacy and performance.
    """
    try:
        data = generate_sample_image(sample_type)
        filename = f"sample_{sample_type}.png"

        service = ImagePipelineService(db)
        return service.process_uploaded_image(
            image_input=io.BytesIO(data),
            original_filename=filename,
            patient=patient
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Pipeline error: {str(e)}")
