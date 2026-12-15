"""
Radiology Orchestrator Facade (`orchestrator.py`).
Single OOP entry point coordinating:
  Stage 1: RadiologyModalityRouter (in-memory classification)
  Stage 2: RadiologySpecialistFactory -> BaseRadiologySpecialist.analyze()
  Safety Gate: Unsupported images stop cleanly with status='not_available'.
"""

import io
from typing import Any, Dict, Optional, Union

from PIL import Image

from backend.app.services.radiology.chest_xray_specialist import ChestXRaySpecialist
from backend.app.services.radiology.factory import RadiologySpecialistFactory
from backend.app.services.radiology.router import RadiologyModalityRouter
from backend.app.services.radiology.schemas import RadiologyResult


class RadiologyOrchestrator:
    """Single clean entry point for FastAPI & ImagePipelineService radiology execution."""

    def __init__(self, router_cls=RadiologyModalityRouter, factory_cls=RadiologySpecialistFactory) -> None:
        self.router_cls = router_cls
        self.factory_cls = factory_cls

    @staticmethod
    def warm_up() -> bool:
        """Pre-warms the primary TorchXRayVision ChestXRaySpecialist in memory."""
        return ChestXRaySpecialist.warm_up()

    @staticmethod
    def _to_memory_bytes(image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Union[bytes, Image.Image]:
        """Normalizes incoming image inputs without writing any temporary file to disk."""
        if isinstance(image_input, (bytes, bytearray)):
            return bytes(image_input)
        if hasattr(image_input, "read"):
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            data = image_input.read()
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            return data
        return image_input

    def analyze(
        self,
        image_input: Union[str, bytes, io.BytesIO, Image.Image],
        allow_gemini_assist: bool = True,
    ) -> RadiologyResult:
        """Executes end-to-end Stage 1 routing + Stage 2 specialist analysis in memory."""
        normalized_input = self._to_memory_bytes(image_input)
        router_res = self.router_cls.route(normalized_input, allow_gemini_assist=allow_gemini_assist)
        decision = str(router_res.get("decision") or "unsupported").strip().lower()

        if decision not in self.factory_cls.supported_modalities():
            sub_cat = router_res.get("sub_category", "Unsupported Scan")
            sub_cat_ar = router_res.get("sub_category_ar", "فحص غير مدعوم حاليًا")
            sub_lower = sub_cat.lower()

            if "mri" in sub_lower or "cross-sectional" in sub_lower:
                specialty = "Neurology"
            elif "musculoskeletal" in sub_lower or "bone" in sub_lower:
                specialty = "Orthopedics"
            else:
                specialty = "Internal Medicine"

            return RadiologyResult(
                modality="unsupported",
                status="not_available",
                confidence=float(router_res.get("confidence") or 0.90),
                findings=[],
                gradcam_base64=None,
                recommended_specialty=specialty,
                home_care_tips=[],
                home_care_tips_ar=[],
                disclaimer=(
                    f"Automated screening not available — detected as '{sub_cat}'. "
                    "Supported automated screening covers Chest X-Ray, Brain MRI, and Bone X-Ray only. Please consult a qualified physician or radiologist."
                ),
                disclaimer_ar=(
                    f"تحليل هذه الصورة غير متاح آليًا — تم التعرف عليها كـ ({sub_cat_ar}). "
                    "يرجى عرض الفحص مباشرة على الطبيب المختص أو استشاري الأشعة."
                ),
                summary_ar=(
                    f"تحليل هذه الصورة غير متاح آليًا — تم التعرف عليها كـ ({sub_cat_ar}). "
                    "يرجى عرض الفحص مباشرة على استشاري الأشعة المختص."
                ),
                summary_en=(
                    f"Automated screening not available — detected as '{sub_cat}'. "
                    "Please consult a qualified radiologist directly."
                ),
                detected_scan_category=sub_cat,
                detected_scan_category_ar=sub_cat_ar,
                stage1_router=router_res,
                safety_alerts=[
                    "لا يقدم النظام تشخيصًا لهذه الصورة منعًا لأي استنتاج خاطئ — استشر طبيبك المعالج."
                ],
            )

        specialist = self.factory_cls.create(decision)
        return specialist.analyze(normalized_input, router_info=router_res)


radiology_orchestrator = RadiologyOrchestrator()
