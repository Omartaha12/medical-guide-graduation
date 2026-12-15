"""
Stage 2 Chest X-Ray Specialist Engine (Refactored OOP Subclass).
Uses pretrained `torchxrayvision` (`densenet121-res224-all`) in CPU eval mode
with shared BaseRadiologySpecialist Grad-CAM & in-memory io.BytesIO pipeline.
"""

import io
import logging
import threading
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image

from backend.app.services.radiology.base_specialist import BaseRadiologySpecialist
from backend.app.services.radiology.schemas import RadiologyFinding, RadiologyResult

logger = logging.getLogger(__name__)

CHEST_PATHOLOGY_LABELS = {
    "Lung Opacity": ("عتامة رئوية استرشادية", "Pulmonary Opacity Indicator"),
    "Pneumonia": ("مؤشرات التهاب رئوي", "Pneumonia Pattern Indicator"),
    "Consolidation": ("مؤشرات تكثف رئوي", "Pulmonary Consolidation Indicator"),
    "Effusion": ("مؤشرات انصباب بلوري", "Pleural Effusion Indicator"),
    "Cardiomegaly": ("تضخم بظل القلب", "Cardiomegaly Indicator"),
    "Pneumothorax": ("مؤشرات استرواح صدري", "Pneumothorax Indicator"),
    "Edema": ("مؤشرات ارتشاح / وذمة رئوية", "Pulmonary Edema Indicator"),
    "Atelectasis": ("مؤشرات انخماص رئوي", "Atelectasis Indicator"),
    "Infiltration": ("مؤشرات ارتشاح بالرئة", "Pulmonary Infiltration Indicator"),
    "Nodule": ("عقيدة رئوية محتملة", "Pulmonary Nodule Indicator"),
    "Mass": ("كتلة رئوية محتملة", "Pulmonary Mass Indicator"),
    "Pleural_Thickening": ("سماكة بالغشاء البلوري", "Pleural Thickening Indicator"),
    "Emphysema": ("مؤشرات انتفاخ رئوي", "Emphysema Pattern Indicator"),
    "Fibrosis": ("مؤشرات تليف رئوي", "Pulmonary Fibrosis Indicator"),
    "Enlarged Cardiomediastinum": ("اتساع المنصف القلبي", "Enlarged Cardiomediastinum Indicator"),
    "Fracture": ("احتمال كسر بالضلوع", "Rib / Thoracic Fracture Indicator"),
    "Lung Lesion": ("آفة رئوية محتملة", "Pulmonary Lesion Indicator"),
    "Hernia": ("مؤشرات فتق بالحجاب الحاجز", "Hiatal / Diaphragmatic Hernia Indicator"),
}


class ChestXRaySpecialist(BaseRadiologySpecialist):
    """
    Chest X-Ray Radiograph Specialist (`chest_xray`) powered by pretrained
    `torchxrayvision` DenseNet121 + PyTorch autograd Grad-CAM.
    """

    _model: Any = None
    _init_error: Optional[str] = None
    _model_lock = threading.Lock()
    MODEL_WEIGHTS_NAME = "densenet121-res224-all"

    def __init__(self) -> None:
        self._last_display_rgb: Optional[np.ndarray] = None
        self._last_target_idx: int = 0

    @property
    def modality_name(self) -> str:
        return "chest_xray"

    @classmethod
    def get_model(cls):
        """Lazily loads and caches `densenet121-res224-all` on CPU with Grad-CAM-safe ReLUs."""
        if cls._model is not None:
            return cls._model

        with cls._model_lock:
            if cls._model is not None:
                return cls._model

            try:
                import torch
                import torchxrayvision as xrv

                model = xrv.models.DenseNet(weights=cls.MODEL_WEIGHTS_NAME)
                model.eval()
                for mod in model.modules():
                    if isinstance(mod, torch.nn.ReLU):
                        mod.inplace = False
                cls._model = model
                cls._init_error = None
            except Exception as exc:
                cls._init_error = str(exc)
                logger.error("Failed to load torchxrayvision model: %s", exc)
                cls._model = None

        return cls._model

    @classmethod
    def warm_up(cls) -> bool:
        """
        Pre-loads DenseNet121 weights and runs a zero-disk dummy forward pass in memory
        so the first patient Chest X-Ray completes without cold-start latency.
        """
        model = cls.get_model()
        if model is None:
            return False
        try:
            import torch

            dummy = torch.zeros((1, 1, 224, 224), dtype=torch.float32)
            with torch.no_grad():
                _ = model(dummy)
            return True
        except Exception as exc:
            logger.warning("Radiology warm-up forward pass skipped: %s", exc)
            return False

    def preprocess(self, image_bytes: Union[bytes, io.BytesIO, Image.Image]) -> Tuple[Any, np.ndarray]:
        import torch

        pil_img = self.load_pil_in_memory(image_bytes)
        cropped, display_rgb = self.make_square_display_rgb(pil_img, size=384)
        self._last_display_rgb = display_rgb

        resample_mode = getattr(Image, "Resampling", Image).BILINEAR
        img_224 = cropped.resize((224, 224), resample_mode)
        arr = np.array(img_224, dtype=np.float32)
        arr_norm = (2.0 * (arr / 255.0) - 1.0) * 1024.0
        tensor = torch.from_numpy(arr_norm).unsqueeze(0).unsqueeze(0).float()
        return tensor, display_rgb

    def predict(self, tensor: Any) -> Dict[str, Any]:
        model = self.get_model()
        if model is None:
            return {"available": False, "error": self._init_error}

        import torch

        with torch.no_grad():
            probs = model(tensor)[0].detach().cpu().numpy()

        pathologies = list(model.pathologies)
        scored_findings: List[RadiologyFinding] = []
        for idx, name in enumerate(pathologies):
            if not name or str(name).strip() == "":
                continue
            prob = float(np.clip(probs[idx], 0.0, 1.0))
            name_ar, name_en = CHEST_PATHOLOGY_LABELS.get(name, (name, name))
            tier_en, tier_ar = self.confidence_tier(prob)
            scored_findings.append(
                RadiologyFinding(
                    pathology=name,
                    label_en=name_en,
                    label_ar=name_ar,
                    score=round(prob, 4),
                    confidence_level=tier_en,
                    confidence_level_ar=tier_ar,
                    positive_indicator=prob >= 0.55,
                )
            )

        scored_findings.sort(key=lambda x: x.score, reverse=True)
        elevated = [f for f in scored_findings if f.positive_indicator]
        top_pathology_name = (
            elevated[0].pathology
            if elevated
            else ("Lung Opacity" if "Lung Opacity" in pathologies else scored_findings[0].pathology)
        )
        target_idx = pathologies.index(top_pathology_name)
        self._last_target_idx = target_idx

        return {
            "available": True,
            "scored_findings": scored_findings,
            "elevated": elevated,
            "gradcam_target": top_pathology_name,
            "target_idx": target_idx,
        }

    def generate_gradcam(
        self,
        tensor: Any,
        display_rgb: Optional[np.ndarray] = None,
        target_idx: Optional[int] = None,
    ) -> Optional[str]:
        model = self.get_model()
        if model is None:
            return None
        canvas = display_rgb if display_rgb is not None else self._last_display_rgb
        if canvas is None:
            return None
        t_idx = target_idx if target_idx is not None else self._last_target_idx
        target_layer = getattr(model.features, "denseblock4", model.features)
        return self.compute_pytorch_gradcam(model, target_layer, tensor, canvas, t_idx)

    def analyze(
        self,
        image_bytes: Union[bytes, io.BytesIO, Image.Image],
        router_info: Optional[Dict[str, Any]] = None,
    ) -> RadiologyResult:
        t0 = time.time()
        router_meta = router_info or {}
        model = self.get_model()
        if model is None:
            return RadiologyResult(
                modality="chest_xray",
                status="not_available",
                confidence=0.0,
                findings=[],
                gradcam_base64=None,
                recommended_specialty="Pulmonology",
                home_care_tips=[],
                home_care_tips_ar=[],
                disclaimer=f"Chest X-Ray specialist engine unavailable ({self._init_error}). Please consult a radiologist.",
                disclaimer_ar="محرك تحليل أشعة الصدر غير متاح مؤقتًا على الخادم. يُرجى استشارة استشاري الأشعة مباشرة.",
                summary_ar="تعذر تحميل نموذج أشعة الصدر التخصصي؛ يُرجى عرض الأشعة على الطبيب المختص.",
                summary_en=f"Chest X-Ray specialist engine unavailable ({self._init_error}).",
                detected_scan_category="Chest X-Ray Unavailable",
                detected_scan_category_ar="أشعة صدر (تعذر التحميل)",
                stage1_router=router_meta,
                safety_alerts=["الفحص الإكلينيكي ومراجعة استشاري الأشعة ضروريان دائمًا."],
            )

        tensor, display_rgb = self.preprocess(image_bytes)
        pred = self.predict(tensor)
        scored_findings: List[RadiologyFinding] = pred["scored_findings"]
        elevated: List[RadiologyFinding] = pred["elevated"]
        top_pathology_name = pred["gradcam_target"]
        target_idx = pred["target_idx"]

        gradcam_b64 = self.generate_gradcam(tensor, display_rgb, target_idx)
        elapsed_ms = round((time.time() - t0) * 1000.0, 1)

        if len(elevated) == 0:
            summary_ar = "لم يتم رصد مؤشرات عتامة رئوية حادة ضمن فحص الأشعة الاسترشادي (لا يُغني عن التقرير الطبي الرسمي)."
            summary_en = "No Acute Pulmonary Opacity Indicators Detected on Automated Screening (Not a Definitive Diagnosis)."
            overall_tier = "Low Risk Indicator"
            overall_tier_ar = "مؤشرات استرشادية منخفضة الخطورة"
            urgency_hint = "Normal"
            top_score = scored_findings[0].score if scored_findings else 0.35
        else:
            top_names_ar = "، ".join(f.label_ar for f in elevated[:3])
            top_names_en = ", ".join(f.label_en for f in elevated[:3])
            max_tier_en, _ = self.confidence_tier(elevated[0].score)
            summary_ar = f"رُصدت مؤشرات إشعاعية تستدعي تقييم الطبيب واستشاري الأشعة: {top_names_ar}."
            summary_en = f"Screening Indicators Detected for Specialist Review: {top_names_en}."
            overall_tier = f"{max_tier_en} Screening Signal"
            overall_tier_ar = f"إشارة فحص بمستوى ثقة {elevated[0].confidence_level_ar}"
            urgency_hint = "Important"
            top_score = elevated[0].score

        home_care_en = [
            "Avoid smoking, second-hand smoke, and dusty environments until reviewed by a pulmonologist",
            "Keep hydrated with warm fluids and rest adequately if experiencing cough or fever",
            "Seek immediate ER care if breathing becomes difficult, chest pain worsens, or lips appear bluish",
        ]
        home_care_ar = [
            "تجنب التدخين والأتربة والأدخنة لحين عرض الأشعة على استشاري الأمراض الصدرية",
            "الحفاظ على الراحة وشرب السوائل الدافئة عند وجود كحة أو ارتفاع حرارة",
            "التوجه الفوري للطوارئ في حال حدوث ضيق تنفس شديد أو ألم بالصدر أو ازرقاق الشفتين",
        ]

        return RadiologyResult(
            modality="chest_xray",
            status="screened_chest_xray",
            confidence=round(float(top_score), 4),
            findings=scored_findings[:5],
            gradcam_base64=gradcam_b64,
            gradcam_target=top_pathology_name,
            recommended_specialty="Pulmonology",
            home_care_tips=home_care_en,
            home_care_tips_ar=home_care_ar,
            disclaimer=(
                "Clinical Disclaimer: Automated Chest X-Ray screening indicators and Grad-CAM overlays are "
                "decision-support aids only, NOT a diagnosis. Official radiologist and physician interpretation is mandatory."
            ),
            disclaimer_ar=(
                "تنبيه طبي: نتائج تحليل الأشعة بالذكاء الاصطناعي استرشادية مساعدة فقط ولا تُعد تشخيصًا نهائيًا أو بديلاً عن تقرير استشاري الأشعة والطبيب المعالج."
            ),
            specialist_model=f"torchxrayvision ({self.MODEL_WEIGHTS_NAME})",
            inference_time_ms=elapsed_ms,
            summary_ar=summary_ar,
            summary_en=summary_en,
            overall_tier=overall_tier,
            overall_tier_ar=overall_tier_ar,
            urgency_hint=urgency_hint,
            stage1_router=router_meta,
            safety_alerts=[
                "لا تعتمد على هذا الفحص الاسترشادي وحده — اعرض الأشعة على استشاري أمراض الصدر أو استشاري الأشعة المعتمد."
            ],
        )
