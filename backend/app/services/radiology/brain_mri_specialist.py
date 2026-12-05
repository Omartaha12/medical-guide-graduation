"""
Stage 2 Brain MRI Specialist (`brain_mri`).
Inherits from BaseRadiologySpecialist and combines lightweight pretrained
PyTorch MobileNetV3-Small Grad-CAM attention with bilateral midline structural analysis.
"""

import io
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image

from backend.app.services.radiology.base_specialist import BaseRadiologySpecialist
from backend.app.services.radiology.schemas import RadiologyFinding, RadiologyResult


class BrainMRISpecialist(BaseRadiologySpecialist):
    """
    Brain MRI Screening Specialist (`brain_mri`):
    Uses pretrained PyTorch MobileNetV3-Small (`features[-1]` Grad-CAM) paired with
    axial brain asymmetry/intensity contrast analysis.
    Strictly decision-support only — formal neuroradiologist review is mandatory.
    """

    def __init__(self) -> None:
        self._last_display_rgb: Optional[np.ndarray] = None
        self._last_gray_224: Optional[np.ndarray] = None
        self._last_target_idx: int = 0

    @property
    def modality_name(self) -> str:
        return "brain_mri"

    def preprocess(self, image_bytes: Union[bytes, io.BytesIO, Image.Image]) -> Tuple[Any, np.ndarray]:
        tensor, gray_norm, display_rgb = self.preprocess_imagenet_gray(image_bytes)
        self._last_gray_224 = gray_norm
        self._last_display_rgb = display_rgb
        return tensor, display_rgb

    def predict(self, tensor: Any) -> Dict[str, Any]:
        import torch

        model = self.get_shared_mobilenet_v3()
        if model is None:
            return {"available": False, "error": self._shared_mobilenet_err}

        with torch.no_grad():
            logits = model(tensor)[0]
            probs = torch.softmax(logits, dim=0)
            target_idx = int(torch.argmax(probs).item())
            deep_entropy = float(-torch.sum(probs * torch.log(probs + 1e-8)).item())
            # Bounded feature complexity signal [0, 1]
            deep_signal = float(np.clip(1.0 - (deep_entropy / 7.5), 0.15, 0.85))

        gray = self._last_gray_224 if self._last_gray_224 is not None else np.zeros((224, 224), dtype=np.float32)
        roi = gray[28:196, 28:196]
        left_hemi = roi[:, :84]
        right_hemi = np.fliplr(roi[:, 84:])
        asym_score = float(np.clip(np.mean(np.abs(left_hemi - right_hemi)) * 2.4, 0.05, 0.92))

        brain_mask = roi > 0.12
        if np.any(brain_mask):
            p95 = float(np.percentile(roi[brain_mask], 95))
            med = float(np.median(roi[brain_mask]))
            focal_contrast = float(np.clip((p95 - med) * 1.45, 0.08, 0.90))
        else:
            focal_contrast = 0.15

        midline_zone = float(np.std(roi[:, 72:96]))
        ventricular_signal = float(np.clip((midline_zone * 1.6 + deep_signal * 0.35), 0.10, 0.86))

        raw_items = [
            (
                "Hemispheric Asymmetry Signal",
                "Left-Right Hemispheric Asymmetry Signal",
                "مؤشر تباين التماثل بين نصفي المخ",
                float(np.clip(0.70 * asym_score + 0.30 * deep_signal, 0.08, 0.89)),
            ),
            (
                "Focal Parenchymal Contrast",
                "Focal Hyper/Hypo-Intensity Variance Indicator",
                "مؤشر تباين بؤري في كثافة الأنسجة",
                float(np.clip(0.75 * focal_contrast + 0.25 * deep_signal, 0.08, 0.88)),
            ),
            (
                "Midline & Ventricular Profile",
                "Midline & Ventricular Contrast Signal",
                "نمط التباين بالخط الناصف والبطينات",
                ventricular_signal,
            ),
        ]

        findings: List[RadiologyFinding] = []
        for pathology, label_en, label_ar, score in raw_items:
            tier_en, tier_ar = self.confidence_tier(score)
            findings.append(
                RadiologyFinding(
                    pathology=pathology,
                    label_en=label_en,
                    label_ar=label_ar,
                    score=round(score, 4),
                    confidence_level=tier_en,
                    confidence_level_ar=tier_ar,
                    positive_indicator=score >= 0.55,
                )
            )

        findings.sort(key=lambda x: x.score, reverse=True)
        self._last_target_idx = target_idx
        return {
            "available": True,
            "findings": findings,
            "elevated": [f for f in findings if f.positive_indicator],
            "gradcam_target": findings[0].pathology if findings else "Brain Structural ROI",
            "target_idx": target_idx,
        }

    def generate_gradcam(
        self,
        tensor: Any,
        display_rgb: Optional[np.ndarray] = None,
        target_idx: Optional[int] = None,
    ) -> Optional[str]:
        model = self.get_shared_mobilenet_v3()
        if model is None:
            return None
        canvas = display_rgb if display_rgb is not None else self._last_display_rgb
        if canvas is None:
            return None
        t_idx = target_idx if target_idx is not None else self._last_target_idx
        target_layer = model.features[-1]
        return self.compute_pytorch_gradcam(model, target_layer, tensor, canvas, t_idx)

    def analyze(
        self,
        image_bytes: Union[bytes, io.BytesIO, Image.Image],
        router_info: Optional[Dict[str, Any]] = None,
    ) -> RadiologyResult:
        t0 = time.time()
        router_meta = router_info or {}
        tensor, display_rgb = self.preprocess(image_bytes)
        pred = self.predict(tensor)
        if not pred.get("available"):
            return RadiologyResult(
                modality="brain_mri",
                status="not_available",
                confidence=0.0,
                findings=[],
                gradcam_base64=None,
                recommended_specialty="Neurology",
                disclaimer="Brain MRI vision engine unavailable. Formal neuroradiologist consultation is required.",
                disclaimer_ar="محرك فحص الرنين المغناطيسي غير متاح حالياً. يُرجى مراجعة استشاري المخ والأعصاب والأشعة مباشرة.",
                stage1_router=router_meta,
            )

        findings: List[RadiologyFinding] = pred["findings"]
        elevated: List[RadiologyFinding] = pred["elevated"]
        gradcam_b64 = self.generate_gradcam(tensor, display_rgb, pred["target_idx"])
        elapsed_ms = round((time.time() - t0) * 1000.0, 1)

        if elevated:
            top_names_ar = "، ".join(f.label_ar for f in elevated[:2])
            top_names_en = ", ".join(f.label_en for f in elevated[:2])
            summary_ar = f"تم رصد مؤشرات تباين أو عدم تماثل هيكلي في الرنين تستدعي تقييم استشاري المخ والأعصاب والأشعة: {top_names_ar}."
            summary_en = f"Structural Contrast/Asymmetry Signals Flagged for Neuroradiologist Review: {top_names_en}."
            overall_tier = f"{elevated[0].confidence_level} Screening Signal"
            overall_tier_ar = f"مؤشر تباين ({elevated[0].confidence_level_ar})"
            urgency_hint = "Important"
            top_score = elevated[0].score
        else:
            summary_ar = "لم يتم رصد عدم تماثل بؤري حاد عبر الفحص الهيكلي المبدئي للرنين (لا يُغني إطلاقاً عن التقرير الرسمي لاستشاري الأشعة)."
            summary_en = "No Marked Focal Asymmetry Flagged on Automated MRI Structural Screening (Official Neuroradiology Report Mandatory)."
            overall_tier = "Low Signal Variance"
            overall_tier_ar = "تباين هيكلي منخفض"
            urgency_hint = "Normal"
            top_score = findings[0].score if findings else 0.30

        return RadiologyResult(
            modality="brain_mri",
            status="screened_brain_mri",
            confidence=round(float(top_score), 4),
            findings=findings,
            gradcam_base64=gradcam_b64,
            gradcam_target=pred["gradcam_target"],
            recommended_specialty="Neurology",
            home_care_tips=[
                "Avoid driving or operating machinery if experiencing dizziness, blurred vision, or severe headaches",
                "Bring the original DICOM/MRI films and any prior scans to your neurologist appointment",
                "Seek immediate emergency ER care if sudden limb weakness, speech difficulty, facial droop, or seizures occur",
            ],
            home_care_tips_ar=[
                "تجنب القيادة أو المجهود البدني الشديد في حال وجود دوار أو صداع شديد أو زغللة بالعين",
                "إحضار أفلام وأسطوانة الرنين المغناطيسي الأصلية وأي فحوصات سابقة عند زيارة استشاري المخ والأعصاب",
                "التوجه فوراً لقسم الطوارئ عند ظهور ضعف مفاجئ بالذراع أو الساق أو صعوبة الكلام أو تشنجات",
            ],
            disclaimer=(
                "Clinical Notice: Automated Brain MRI feature-attention & Grad-CAM output uses general vision backbones "
                "for structural screening only — NOT a validated brain tumor/stroke classifier. Official neuroradiologist evaluation is mandatory."
            ),
            disclaimer_ar=(
                "تنبيه طبي إلزامي: تحليل الرنين المغناطيسي وخريطة التركيز البصري أداة فحص هيكلي مبدئي فقط وليست تشخيصاً لأورام أو جلطات المخ؛ التقييم الرسمي لدى استشاري الأشعة والمخ والأعصاب ضروري."
            ),
            specialist_model="PyTorch MobileNetV3-Small + Structural Symmetry Screening",
            inference_time_ms=elapsed_ms,
            summary_ar=summary_ar,
            summary_en=summary_en,
            overall_tier=overall_tier,
            overall_tier_ar=overall_tier_ar,
            urgency_hint=urgency_hint,
            stage1_router=router_meta,
            safety_alerts=[
                "يجب عرض صور وأقراص الرنين المغناطيسي كاملة على استشاري الأشعة العصبية وطبيب المخ والأعصاب المختص."
            ],
        )
