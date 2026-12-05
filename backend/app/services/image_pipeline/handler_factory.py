from typing import Dict, Type, Any
import numpy as np
from backend.app.services.image_pipeline.base_processor import BaseImageProcessor
from backend.app.services.image_pipeline.prescription_handler import PrescriptionHandler
from backend.app.services.image_pipeline.lab_report_handler import LabReportHandler
from backend.app.services.radiology.router import RadiologyModalityRouter
from backend.app.services.radiology.orchestrator import radiology_orchestrator


class UnavailableScanHandler(BaseImageProcessor):
    """
    Safe Default Handler for Skin Lesions and non-Chest modalities.
    Zero automated diagnostic claims: always returns 'not_available'
    and directs the patient to consult a qualified physician or radiologist.
    """

    def __init__(self, modality_name: str = "Skin_Lesion"):
        self.modality_name = modality_name

    def preprocess(self, image_input: Any) -> np.ndarray:
        return np.array([])

    def extract_features(self, image: np.ndarray) -> Dict[str, Any]:
        return {}

    def process(self, image_input: Any) -> Dict[str, Any]:
        specialty = "Dermatology" if "skin" in self.modality_name.lower() or "lesion" in self.modality_name.lower() else "Pulmonology"
        return {
            "modality_type": self.modality_name,
            "handler_strategy": "UnavailableScanHandler",
            "status": "not_available",
            "message": "تحليل صور الأشعة والمسح الجلدي غير متاح آليًا لضمان سلامة المرضى. يجب فحص هذه الصور حصريًا بواسطة الطبيب الأخصائي أو استشاري الأشعة.",
            "message_en": "Automated image analysis is not supported for medical scans or skin lesions for patient safety. Please consult a qualified physician or radiologist directly.",
            "suggested_specialty": specialty,
            "features": {},
            "extracted_text": "",
            "clinical_notes": "لا يقدم النظام أي تشخيص أو تقييم لصور الأشعة أو الفحوصات الجلدية منعًا لأي استنتاجات خاطئة.",
            "safety_alerts": ["يُرجى عرض الفحص على طبيب مختص أو مركز أشعة معتمد للحصول على تقييم طبي دقيق."]
        }


class TwoStageRadiologyHandler(BaseImageProcessor):
    """
    Hierarchical Multi-Modality Radiology Adapter (OOP Facade):
    Delegates to RadiologyOrchestrator:
      - Stage 1: RadiologyModalityRouter classifies 'chest_xray', 'brain_mri',
        'bone_xray', or 'unsupported' strictly in memory.
      - Stage 2: RadiologySpecialistFactory instantiates the matching
        BaseRadiologySpecialist subclass + PyTorch Grad-CAM overlay.
      - Unsupported scans stop cleanly at Stage 1 with status='not_available'.
    """

    def preprocess(self, image_input: Any) -> np.ndarray:
        return np.array([])

    def extract_features(self, image: np.ndarray) -> Dict[str, Any]:
        route_info = RadiologyModalityRouter.route(image_input=image) if isinstance(image, (bytes, bytearray)) else {}
        return route_info.get("features", {})

    def process(self, image_input: Any) -> Dict[str, Any]:
        radiology_res = radiology_orchestrator.analyze(image_input)
        return radiology_res.to_stage2_dict()


class ImageHandlerFactory:
    """
    Factory & Strategy Registry for dynamic modality-specific handler selection
    (OOP Strategy & Factory Patterns).
    """

    _registry: Dict[str, Type[BaseImageProcessor]] = {}

    @classmethod
    def register(cls, modality: str, handler_class: Type[BaseImageProcessor]) -> None:
        """Registers a concrete processor class for a specific image modality."""
        cls._registry[modality.lower().strip()] = handler_class

    @classmethod
    def create(cls, modality: str) -> BaseImageProcessor:
        """
        Instantiates and returns the appropriate BaseImageProcessor strategy
        for the given modality name.
        """
        key = modality.lower().strip()
        handler_class = cls._registry.get(key)
        if not handler_class:
            if "scan" in key or "xray" in key or "mri" in key or "ct" in key:
                return TwoStageRadiologyHandler()
            elif "skin" in key or "lesion" in key or "derm" in key:
                return UnavailableScanHandler("Skin_Lesion")
            elif "prescription" in key or "rx" in key:
                return PrescriptionHandler()
            elif "lab" in key or "report" in key:
                return LabReportHandler()
            else:
                raise ValueError(f"No processor registered for modality '{modality}'. Registered: {list(cls._registry.keys())}")

        if handler_class is UnavailableScanHandler:
            mod_name = "Skin_Lesion" if "skin" in key or "lesion" in key else "Medical_Scan"
            return UnavailableScanHandler(mod_name)

        return handler_class()


# Auto-register standard strategies upon module import
ImageHandlerFactory.register("prescription", PrescriptionHandler)
ImageHandlerFactory.register("lab_report", LabReportHandler)
ImageHandlerFactory.register("medical_scan", TwoStageRadiologyHandler)
ImageHandlerFactory.register("skin_lesion", UnavailableScanHandler)
