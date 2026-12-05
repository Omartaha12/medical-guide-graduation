"""
Strongly-typed Pydantic v2 Schemas for Multi-Modality Radiology Pipeline
and Flutter Mobile Client Integration.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class RadiologyFinding(BaseModel):
    """Single structured radiological screening indicator."""
    model_config = ConfigDict(from_attributes=True)

    pathology: str
    label_en: str
    label_ar: str
    score: float = Field(..., ge=0.0, le=1.0)
    confidence_level: str  # "High" | "Moderate" | "Low"
    confidence_level_ar: str
    positive_indicator: bool = False


class RadiologyResult(BaseModel):
    """
    Unified OOP output schema for all radiology specialists
    (ChestXRaySpecialist, BrainMRISpecialist, BoneXRaySpecialist, Unsupported).
    Directly serialized as JSON for Flutter `dio` / `http` mobile clients and adapted
    cleanly for the React web interface.
    """
    model_config = ConfigDict(from_attributes=True)

    modality: str  # "chest_xray" | "brain_mri" | "bone_xray" | "unsupported"
    status: str    # "screened_chest_xray" | "screened_brain_mri" | "screened_bone_xray" | "not_available"
    confidence: float = Field(..., ge=0.0, le=1.0)
    findings: List[RadiologyFinding] = []
    gradcam_base64: Optional[str] = None
    gradcam_target: Optional[str] = None
    recommended_specialty: str
    home_care_tips: List[str] = []
    home_care_tips_ar: List[str] = []
    disclaimer: str
    disclaimer_ar: str

    # Extended clinical / telemetry metadata
    specialist_model: Optional[str] = None
    inference_time_ms: Optional[float] = None
    summary_ar: str = ""
    summary_en: str = ""
    overall_tier: str = ""
    overall_tier_ar: str = ""
    urgency_hint: str = "Normal"
    detected_scan_category: Optional[str] = None
    detected_scan_category_ar: Optional[str] = None
    stage1_router: Dict[str, Any] = {}
    safety_alerts: List[str] = []

    def to_stage2_dict(self) -> Dict[str, Any]:
        """Adapts RadiologyResult cleanly to existing web `stage2_result` envelope."""
        finding_dicts = [f.model_dump() for f in self.findings]
        elevated = [f for f in finding_dicts if f.get("positive_indicator")]

        out: Dict[str, Any] = {
            "modality_type": "Medical_Scan",
            "handler_strategy": "TwoStageRadiologyHandler",
            "radiology_modality": self.modality,
            "status": self.status,
            "confidence": self.confidence,
            "findings": finding_dicts,
            "gradcam_base64": self.gradcam_base64,
            "recommended_specialty": self.recommended_specialty,
            "suggested_specialty": self.recommended_specialty,
            "home_care_tips": list(self.home_care_tips),
            "home_care_tips_ar": list(self.home_care_tips_ar),
            "disclaimer": self.disclaimer,
            "disclaimer_en": self.disclaimer,
            "disclaimer_ar": self.disclaimer_ar,
            "stage1_router": self.stage1_router,
            "features": self.stage1_router.get("features", {}),
            "extracted_text": "",
            "clinical_notes": self.summary_ar or self.disclaimer_ar,
            "safety_alerts": list(self.safety_alerts),
            "urgency_hint": self.urgency_hint,
        }

        if self.status == "not_available":
            out.update(
                {
                    "detected_scan_category": self.detected_scan_category or "Unsupported Scan",
                    "detected_scan_category_ar": self.detected_scan_category_ar or "فحص غير مدعوم آلياً",
                    "message": self.summary_ar,
                    "message_en": self.summary_en,
                }
            )
        else:
            out.update(
                {
                    "specialist_model": self.specialist_model,
                    "inference_time_ms": self.inference_time_ms,
                    "gradcam_target": self.gradcam_target,
                    "gradcam_overlay_base64": self.gradcam_base64,
                    "screening_summary_ar": self.summary_ar,
                    "screening_summary_en": self.summary_en,
                    "overall_tier": self.overall_tier,
                    "overall_tier_ar": self.overall_tier_ar,
                    "detected_indicators": elevated[:5],
                    "top_indicators": finding_dicts[:5],
                }
            )
        return out
