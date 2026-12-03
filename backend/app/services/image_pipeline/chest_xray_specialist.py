import io
import os
import base64
import time
import logging
from typing import Dict, Any, List, Optional, Tuple, Union
import numpy as np
import cv2
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

# Patient-friendly Bilingual Translations & Clinical Screening Categories for 18 Chest X-Ray Targets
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


class ChestXRaySpecialist:
    """
    Stage 2 Chest X-Ray Specialist Engine using pretrained `torchxrayvision`
    (`densenet121-res224-all`) in CPU evaluation mode with in-memory Grad-CAM.
    - Operates 100% in memory (io.BytesIO / bytes / PIL.Image) — zero disk writes.
    - Outputs calibrated screening indicators mapped to discrete Confidence Tiers
      (High / Moderate / Low) — NEVER claims a definitive medical diagnosis.
    """

    _model: Any = None
    _init_error: Optional[str] = None
    MODEL_WEIGHTS_NAME = "densenet121-res224-all"

    @classmethod
    def get_model(cls):
        """Lazily loads and caches `densenet121-res224-all` on CPU with safe ReLUs for Grad-CAM."""
        if cls._model is not None:
            return cls._model

        try:
            import torch
            import torchxrayvision as xrv

            model = xrv.models.DenseNet(weights=cls.MODEL_WEIGHTS_NAME)
            model.eval()
            # Ensure inplace ReLU layers don't break autograd hooks during Grad-CAM
            for mod in model.modules():
                if isinstance(mod, torch.nn.ReLU):
                    mod.inplace = False
            cls._model = model
            cls._init_error = None
        except Exception as e:
            cls._init_error = str(e)
            logger.error(f"Failed to load torchxrayvision model: {e}")
            cls._model = None

        return cls._model

    @staticmethod
    def _load_pil(image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Image.Image:
        if isinstance(image_input, Image.Image):
            return image_input.copy()
        elif isinstance(image_input, (bytes, bytearray)):
            return Image.open(io.BytesIO(image_input))
        elif hasattr(image_input, "read"):
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            data = image_input.read()
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            return Image.open(io.BytesIO(data))
        elif isinstance(image_input, str):
            return Image.open(image_input)
        raise ValueError(f"Unsupported image input type: {type(image_input)}")

    @classmethod
    def preprocess_xray(cls, pil_img: Image.Image) -> Tuple[Any, np.ndarray]:
        """
        Preprocesses an in-memory Chest X-Ray strictly following torchxrayvision normalization:
        1. EXIF transpose + Grayscale conversion
        2. Center square crop + 224x224 resize
        3. Intensity normalization [-1024, 1024]
        Also returns a 384x384 RGB visualization array for Grad-CAM blending.
        """
        import torch

        img = ImageOps.exif_transpose(pil_img).convert("L")
        w, h = img.size
        min_dim = min(w, h)
        left = (w - min_dim) // 2
        top = (h - min_dim) // 2
        cropped = img.crop((left, top, left + min_dim, top + min_dim))

        resample_mode = getattr(Image, "Resampling", Image).BILINEAR
        display_gray = cropped.resize((384, 384), resample_mode)
        display_rgb = np.stack([np.array(display_gray, dtype=np.uint8)] * 3, axis=-1)

        img_224 = cropped.resize((224, 224), resample_mode)
        arr = np.array(img_224, dtype=np.float32)
        # torchxrayvision standard normalization: [0, 255] -> [-1024, 1024]
        arr_norm = (2.0 * (arr / 255.0) - 1.0) * 1024.0
        tensor = torch.from_numpy(arr_norm).unsqueeze(0).unsqueeze(0).float()
        return tensor, display_rgb

    @classmethod
    def _confidence_tier(cls, score: float) -> Tuple[str, str]:
        if score >= 0.72:
            return "High", "مرتفع"
        elif score >= 0.55:
            return "Moderate", "متوسط"
        return "Low", "منخفض"

    @classmethod
    def _generate_gradcam_overlay(
        cls, model: Any, tensor: Any, display_rgb: np.ndarray, target_idx: int
    ) -> Optional[str]:
        """
        Generates an in-memory Grad-CAM heatmap blended onto the Chest X-Ray
        and returns a base64 PNG data URI. Zero disk writes.
        """
        import torch

        activations = []
        gradients = []

        target_layer = getattr(model.features, "denseblock4", model.features)

        def fwd_hook(_module, _inp, out):
            activations.append(out)

        def bwd_hook(_module, _grad_in, grad_out):
            if grad_out and grad_out[0] is not None:
                gradients.append(grad_out[0])

        h_fwd = target_layer.register_forward_hook(fwd_hook)
        h_bwd = target_layer.register_full_backward_hook(bwd_hook)

        try:
            model.zero_grad()
            inp = tensor.clone().detach().requires_grad_(True)
            out = model(inp)
            target_score = out[0, target_idx]
            target_score.backward()

            if not activations or not gradients:
                return None

            act = activations[0].detach()[0].cpu().numpy()   # (C, H, W)
            grad = gradients[0].detach()[0].cpu().numpy()    # (C, H, W)

            weights = np.mean(grad, axis=(1, 2))             # (C,)
            cam = np.zeros(act.shape[1:], dtype=np.float32)
            for idx_c, w_c in enumerate(weights):
                cam += w_c * act[idx_c]

            cam = np.maximum(cam, 0.0)
            max_val = float(np.max(cam))
            if max_val > 1e-8:
                cam = cam / max_val
            else:
                # Subtle center focus fallback if gradients vanished completely
                cam = np.zeros_like(cam)

            cam_resized = cv2.resize(cam, (display_rgb.shape[1], display_rgb.shape[0]), interpolation=cv2.INTER_CUBIC)
            cam_uint8 = np.uint8(np.clip(cam_resized * 255.0, 0, 255))
            heatmap_bgr = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
            heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

            blended = np.clip(0.62 * display_rgb.astype(np.float32) + 0.38 * heatmap_rgb.astype(np.float32), 0, 255).astype(np.uint8)
            pil_out = Image.fromarray(blended, mode="RGB")
            buf = io.BytesIO()
            pil_out.save(buf, format="PNG")
            b64_str = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/png;base64,{b64_str}"
        except Exception as e:
            logger.warning(f"Grad-CAM generation skipped: {e}")
            return None
        finally:
            h_fwd.remove()
            h_bwd.remove()

    @classmethod
    def analyze(cls, image_input: Union[str, bytes, io.BytesIO, Image.Image], router_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Runs Stage 2 Thoracic Chest X-Ray screening + Grad-CAM in memory.
        """
        t0 = time.time()
        model = cls.get_model()
        if model is None:
            return {
                "modality_type": "Medical_Scan",
                "handler_strategy": "TwoStageRadiologyHandler",
                "status": "not_available",
                "stage1_router": router_info,
                "message": "محرك تحليل أشعة الصدر غير متاح مؤقتًا على الخادم. يُرجى استشارة استشاري الأشعة مباشرة.",
                "message_en": f"Chest X-Ray specialist engine unavailable ({cls._init_error}). Please consult a radiologist.",
                "suggested_specialty": "Pulmonology",
                "features": router_info.get("features", {}),
                "extracted_text": "",
                "clinical_notes": "تعذر تحميل نموذج أشعة الصدر التخصصي؛ يُرجى عرض الأشعة على الطبيب المختص.",
                "safety_alerts": ["الفحص الإكلينيكي ومراجعة استشاري الأشعة ضروريان دائمًا."]
            }

        import torch

        pil_img = cls._load_pil(image_input)
        tensor, display_rgb = cls.preprocess_xray(pil_img)

        # Scoring pass strictly with torch.no_grad()
        with torch.no_grad():
            probs = model(tensor)[0].detach().cpu().numpy()

        pathologies = list(model.pathologies)
        scored_findings: List[Dict[str, Any]] = []
        for idx, name in enumerate(pathologies):
            if not name or str(name).strip() == "":
                continue
            prob = float(np.clip(probs[idx], 0.0, 1.0))
            name_ar, name_en = CHEST_PATHOLOGY_LABELS.get(name, (name, name))
            tier_en, tier_ar = cls._confidence_tier(prob)
            scored_findings.append({
                "pathology": name,
                "label_en": name_en,
                "label_ar": name_ar,
                "score": round(prob, 4),
                "confidence_level": tier_en,
                "confidence_level_ar": tier_ar,
                "positive_indicator": prob >= 0.55
            })

        # Sort by screening probability descending
        scored_findings.sort(key=lambda x: x["score"], reverse=True)
        elevated = [f for f in scored_findings if f["positive_indicator"]]

        # Choose Grad-CAM target: highest positive finding, or Lung Opacity / top index
        top_pathology_name = elevated[0]["pathology"] if elevated else (
            "Lung Opacity" if "Lung Opacity" in pathologies else scored_findings[0]["pathology"]
        )
        target_idx = pathologies.index(top_pathology_name)

        gradcam_b64 = cls._generate_gradcam_overlay(model, tensor, display_rgb, target_idx)
        elapsed_ms = round((time.time() - t0) * 1000.0, 1)

        if len(elevated) == 0:
            summary_ar = "لم يتم رصد مؤشرات عتامة رئوية حادة ضمن فحص الأشعة الاسترشادي (لا يُغني عن التقرير الطبي الرسمي)."
            summary_en = "No Acute Pulmonary Opacity Indicators Detected on Automated Screening (Not a Definitive Diagnosis)."
            overall_tier = "Low Risk Indicator"
            overall_tier_ar = "مؤشرات استرشادية منخفضة الخطورة"
            urgency_hint = "Normal"
        else:
            top_names_ar = "، ".join(f["label_ar"] for f in elevated[:3])
            top_names_en = ", ".join(f["label_en"] for f in elevated[:3])
            max_tier_en, _ = cls._confidence_tier(elevated[0]["score"])
            summary_ar = f"رُصدت مؤشرات إشعاعية تستدعي تقييم الطبيب واستشاري الأشعة: {top_names_ar}."
            summary_en = f"Screening Indicators Detected for Specialist Review: {top_names_en}."
            overall_tier = f"{max_tier_en} Screening Signal"
            overall_tier_ar = f"إشارة فحص بمستوى ثقة {elevated[0]['confidence_level_ar']}"
            urgency_hint = "Important"

        return {
            "modality_type": "Medical_Scan",
            "handler_strategy": "TwoStageRadiologyHandler",
            "status": "screened_chest_xray",
            "stage1_router": router_info,
            "specialist_model": f"torchxrayvision ({cls.MODEL_WEIGHTS_NAME})",
            "inference_time_ms": elapsed_ms,
            "gradcam_target": top_pathology_name,
            "gradcam_overlay_base64": gradcam_b64,
            "screening_summary_ar": summary_ar,
            "screening_summary_en": summary_en,
            "overall_tier": overall_tier,
            "overall_tier_ar": overall_tier_ar,
            "urgency_hint": urgency_hint,
            "detected_indicators": elevated[:5],
            "top_indicators": scored_findings[:5],
            "suggested_specialty": "Pulmonology",
            "features": router_info.get("features", {}),
            "extracted_text": "",
            "clinical_notes": summary_ar,
            "disclaimer_ar": "تنبيه طبي: نتائج تحليل الأشعة بالذكاء الاصطناعي استرشادية مساعدة فقط ولا تُعد تشخيصًا نهائيًا أو بديلاً عن تقرير استشاري الأشعة والطبيب المعالج.",
            "disclaimer_en": "Clinical Disclaimer: Automated Chest X-Ray screening indicators and Grad-CAM overlays are decision-support aids only, NOT a diagnosis. Official radiologist and physician interpretation is mandatory.",
            "safety_alerts": [
                "لا تعتمد على هذا الفحص الاسترشادي وحده — اعرض الأشعة على استشاري أمراض الصدر أو استشاري الأشعة المعتمد."
            ]
        }
