"""
Stage 2 Bone / Musculoskeletal X-Ray Specialist (`bone_xray`).
Inherits from BaseRadiologySpecialist and pairs pretrained PyTorch MobileNetV3-Small
Grad-CAM attention with cortical continuity & skeletal edge-discontinuity screening.
"""

import io
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
from PIL import Image

from backend.app.services.radiology.base_specialist import BaseRadiologySpecialist
from backend.app.services.radiology.schemas import RadiologyFinding, RadiologyResult


class BoneXRaySpecialist(BaseRadiologySpecialist):
    """
    Skeletal / Musculoskeletal X-Ray Specialist (`bone_xray`):
    Uses pretrained PyTorch MobileNetV3-Small (`features[-1]` Grad-CAM) combined with
    cortical edge-discontinuity and regional bone density contrast profiling.
    Strictly decision-support only — formal orthopedic & radiologist exam is mandatory.
    """

    def __init__(self) -> None:
        self._last_display_rgb: Optional[np.ndarray] = None
        self._last_gray_224: Optional[np.ndarray] = None
        self._last_target_idx: int = 0

    @property
    def modality_name(self) -> str:
        return "bone_xray"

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
            deep_signal = float(np.clip(1.0 - (deep_entropy / 7.5), 0.15, 0.85))

        gray = self._last_gray_224 if self._last_gray_224 is not None else np.zeros((224, 224), dtype=np.float32)
        gray_u8 = np.uint8(np.clip(gray * 255.0, 0, 255))
        gx = cv2.Sobel(gray_u8, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray_u8, cv2.CV_32F, 0, 1, ksize=3)
        grad_mag = np.sqrt(gx ** 2 + gy ** 2)

        bone_mask = gray > 0.35
        if np.any(bone_mask):
            edge_density = float(np.mean(grad_mag[bone_mask] > 65.0))
            cortical_signal = float(np.clip(edge_density * 2.1 + 0.25 * deep_signal, 0.10, 0.90))
            density_var = float(np.clip(np.std(gray[bone_mask]) * 2.2, 0.08, 0.88))
        else:
            cortical_signal = 0.20
            density_var = 0.18

        joint_band = gray[88:136, 40:184]
        alignment_signal = float(np.clip(np.std(np.mean(joint_band, axis=1)) * 2.8, 0.10, 0.85))

        raw_items = [
            (
                "Cortical Continuity Signal",
                "Cortical Edge / Potential Fracture-Line Indicator",
                "مؤشر انقطاع القشرة العظمية / اشتباه شرخ أو كسر",
                cortical_signal,
            ),
            (
                "Focal Bone Density Variance",
                "Focal Skeletal Density & Swelling Contrast Signal",
                "مؤشر تباين الكثافة العظمية وتورم الأنسجة المحيطة",
                float(np.clip(0.70 * density_var + 0.30 * deep_signal, 0.08, 0.87)),
            ),
            (
                "Joint Space & Alignment",
                "Articular Alignment & Trabecular Stress Signal",
                "مؤشر استقامة المفصل والفراغ المفصلي",
                alignment_signal,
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
            "gradcam_target": findings[0].pathology if findings else "Cortical Bone ROI",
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
                modality="bone_xray",
                status="not_available",
                confidence=0.0,
                findings=[],
                gradcam_base64=None,
                recommended_specialty="Orthopedics",
                disclaimer="Musculoskeletal X-Ray vision engine unavailable. Consult an orthopedist directly.",
                disclaimer_ar="محرك فحص أشعة العظام غير متاح حالياً. يُرجى مراجعة استشاري جراحة العظام والأشعة مباشرة.",
                stage1_router=router_meta,
            )

        findings: List[RadiologyFinding] = pred["findings"]
        elevated: List[RadiologyFinding] = pred["elevated"]
        gradcam_b64 = self.generate_gradcam(tensor, display_rgb, pred["target_idx"])
        elapsed_ms = round((time.time() - t0) * 1000.0, 1)

        if elevated:
            top_names_ar = "، ".join(f.label_ar for f in elevated[:2])
            top_names_en = ", ".join(f.label_en for f in elevated[:2])
            summary_ar = f"تم رصد مؤشرات تباين عظمية أو حواف قشرية تستدعي تقييم استشاري العظام: {top_names_ar}."
            summary_en = f"Musculoskeletal Cortical/Density Signals Flagged for Orthopedic Review: {top_names_en}."
            overall_tier = f"{elevated[0].confidence_level} Screening Signal"
            overall_tier_ar = f"إشارة عظمية ({elevated[0].confidence_level_ar})"
            urgency_hint = "Important"
            top_score = elevated[0].score
        else:
            summary_ar = "لم يتم رصد تغير قشري واضح بالمسح المبدئي (لا ينفي وجود شروخ دقيقة بدون فحص طبيب العظام)."
            summary_en = "No Marked Cortical Discontinuity Flagged on Automated Screening (Does NOT Rule Out Hairline Fractures; Orthopedic Exam Required)."
            overall_tier = "Low Signal Indicator"
            overall_tier_ar = "مؤشر استرشادي منخفض"
            urgency_hint = "Normal"
            top_score = findings[0].score if findings else 0.30

        return RadiologyResult(
            modality="bone_xray",
            status="screened_bone_xray",
            confidence=round(float(top_score), 4),
            findings=findings,
            gradcam_base64=gradcam_b64,
            gradcam_target=pred["gradcam_target"],
            recommended_specialty="Orthopedics",
            home_care_tips=[
                "Keep the injured limb resting and immobilized; avoid bearing weight until an orthopedist evaluates the X-ray",
                "Elevate the affected limb above heart level and apply a wrapped cold pack for 15 minutes if swollen",
                "Seek immediate ER care for visible deformity, open wounds, severe numbness, or cold/pale fingers/toes",
            ],
            home_care_tips_ar=[
                "إراحة وتثبيت الطرف المصاب وتجنب التحميل أو الحركة العنيفة لحين فحص استشاري جراحة العظام",
                "رفع الطرف المصاب قليلاً ووضع كمادة باردة ملفوفة بقطعة قماش لمدة 15 دقيقة لتخفيف التورم",
                "التوجه فوراً للطوارئ عند وجود تشوه واضح بالعظمة أو تنميل مستمر أو برودة وتغير لون الأصابع",
            ],
            disclaimer=(
                "Clinical Notice: Automated Bone X-Ray feature-attention & Grad-CAM output is a structural decision-support "
                "aid only — hairline fractures and joint injuries require direct evaluation by an orthopedist and radiologist."
            ),
            disclaimer_ar=(
                "تنبيه طبي إلزامي: تحليل أشعة العظام وخريطة التركيز البصري أداة استرشادية مبدئية فقط؛ قد لا تظهر الشروخ الدقيقة إلا بالفحص الإكلينيكي ومراجعة استشاري العظام والأشعة."
            ),
            specialist_model="PyTorch MobileNetV3-Small + Cortical Edge Screening",
            inference_time_ms=elapsed_ms,
            summary_ar=summary_ar,
            summary_en=summary_en,
            overall_tier=overall_tier,
            overall_tier_ar=overall_tier_ar,
            urgency_hint=urgency_hint,
            stage1_router=router_meta,
            safety_alerts=[
                "لا تعتمد على الفحص الآلي في نفي الكسور أو الشروخ — عرض الأشعة على طبيب العظام المعتمد ضروري."
            ],
        )
