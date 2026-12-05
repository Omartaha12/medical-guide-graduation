"""
Stage 1 Multi-Modality Radiology Router (`router.py`).

Classifies incoming medical scans strictly in memory into one of 4 canonical routes:
  - 'chest_xray'  -> ChestXRaySpecialist
  - 'brain_mri'   -> BrainMRISpecialist
  - 'bone_xray'   -> BoneXRaySpecialist
  - 'unsupported' -> Safe 'not_available' gate (never runs diagnostic inference)

Combines deterministic radiographic visual features (fast <10ms offline fallback)
with optional Gemini Vision classification assist on ambiguous grayscale scans when online.
"""

import io
import json
import logging
import os
from typing import Any, Dict, Optional, Union

import numpy as np
from PIL import Image, ImageOps

from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class RadiologyModalityRouter:
    """Top-level Vision Modality Router for Stage 1 radiology gating."""

    @staticmethod
    def _load_pil(image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Image.Image:
        if isinstance(image_input, Image.Image):
            return image_input.copy()
        if isinstance(image_input, (bytes, bytearray)):
            return Image.open(io.BytesIO(image_input))
        if hasattr(image_input, "read"):
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            data = image_input.read()
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            return Image.open(io.BytesIO(data))
        if isinstance(image_input, str):
            if not os.path.exists(image_input):
                raise FileNotFoundError(f"Image not found at path: {image_input}")
            return Image.open(image_input)
        raise ValueError(f"Unsupported image input type for radiology router: {type(image_input)}")

    @staticmethod
    def _assist_with_gemini(pil_img: Image.Image) -> Optional[str]:
        """Optional fast Gemini Vision modality classification on ambiguous borderline scans."""
        api_key = (settings.GEMINI_API_KEY or "").strip()
        if not api_key:
            return None
        try:
            from google import genai
            from google.genai import types

            buf = io.BytesIO()
            pil_img.convert("RGB").resize((256, 256)).save(buf, format="JPEG", quality=85)
            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=3000),
            )
            prompt = (
                "Classify this medical scan image into strictly ONE word from: "
                "chest_xray, brain_mri, bone_xray, unsupported. Reply ONLY valid JSON: "
                '{"modality": "<choice>"}'
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=[
                    types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg"),
                    prompt,
                ],
                config=types.GenerateContentConfig(temperature=0.0, response_mime_type="application/json"),
            )
            parsed = json.loads(resp.text or "{}")
            mod = str(parsed.get("modality") or "").strip().lower()
            if mod in {"chest_xray", "brain_mri", "bone_xray", "unsupported"}:
                return mod
        except Exception as exc:
            logger.debug("Gemini router assist skipped (using deterministic features): %s", exc)
        return None

    @classmethod
    def route(
        cls,
        image_input: Union[str, bytes, io.BytesIO, Image.Image],
        allow_gemini_assist: bool = True,
    ) -> Dict[str, Any]:
        """
        Deterministically inspects anatomical and radiographic features strictly in memory.
        Returns canonical `decision` in ('chest_xray', 'brain_mri', 'bone_xray', 'unsupported').
        """
        try:
            pil_img = cls._load_pil(image_input)
        except Exception as exc:
            return {
                "decision": "unsupported",
                "sub_category": "Corrupt / Unreadable Scan",
                "sub_category_ar": "صورة غير صالحة أو تالفة",
                "confidence": 0.99,
                "reason": f"Failed to decode scan image: {exc}",
                "features": {},
            }

        img = ImageOps.exif_transpose(pil_img)
        w, h = img.size
        if w < 64 or h < 64:
            return {
                "decision": "unsupported",
                "sub_category": "Low-Resolution / Invalid Image",
                "sub_category_ar": "صورة منخفضة الدقة جداً",
                "confidence": 0.95,
                "reason": "Image dimensions below clinical minimum (64x64).",
                "features": {"width": w, "height": h},
            }

        rgb_img = img.convert("RGB").resize((256, 256))
        rgb = np.array(rgb_img, dtype=np.float32)
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

        gray = 0.2989 * r + 0.5870 * g + 0.1140 * b
        mean_chroma = float(np.mean(np.sqrt((r - g) ** 2 + (r - b) ** 2 + (g - b) ** 2)))
        mean_brightness = float(np.mean(gray))
        std_contrast = float(np.std(gray))
        white_ratio = float(np.mean(gray > 215.0))
        dark_ratio = float(np.mean(gray < 40.0))
        aspect_ratio = float(w) / float(h) if h > 0 else 1.0

        # Thoracic structural zones
        left_lung = float(np.mean(gray[60:195, 35:105]))
        center_med = float(np.mean(gray[60:195, 112:144]))
        right_lung = float(np.mean(gray[60:195, 151:221]))
        avg_lungs = (left_lung + right_lung) / 2.0
        mediastinal_prominence = center_med - avg_lungs
        lung_asymmetry = abs(left_lung - right_lung)

        # Corner air profile (Brain MRI & Ultrasound)
        tl = float(np.mean(gray[0:32, 0:32]))
        tr = float(np.mean(gray[0:32, 224:256]))
        bl = float(np.mean(gray[224:256, 0:32]))
        br = float(np.mean(gray[224:256, 224:256]))
        corner_mean = (tl + tr + bl + br) / 4.0
        top_corners = (tl + tr) / 2.0
        bottom_corners = (bl + br) / 2.0
        bottom_center = float(np.mean(gray[170:240, 64:192]))

        features = {
            "aspect_ratio": round(aspect_ratio, 3),
            "mean_chroma": round(mean_chroma, 2),
            "mean_brightness": round(mean_brightness, 2),
            "std_contrast": round(std_contrast, 2),
            "white_ratio": round(white_ratio, 3),
            "dark_ratio": round(dark_ratio, 3),
            "left_lung_mean": round(left_lung, 1),
            "center_mediastinum_mean": round(center_med, 1),
            "right_lung_mean": round(right_lung, 1),
            "mediastinal_prominence": round(mediastinal_prominence, 1),
            "lung_asymmetry": round(lung_asymmetry, 1),
            "corner_mean": round(corner_mean, 1),
        }

        # 1. Color photo / paper / flat non-radiograph -> unsupported
        if mean_chroma > 20.0 or white_ratio > 0.60 or std_contrast < 16.0:
            return {
                "decision": "unsupported",
                "sub_category": "Non-Radiographic / Color Medical Image",
                "sub_category_ar": "صورة طبية ملونة / غير إشعاعية",
                "confidence": 0.94,
                "reason": "High color saturation, bright background, or insufficient radiographic contrast.",
                "features": features,
            }

        # 2. Ultrasound fan / panoramic unsupported check
        if aspect_ratio > 1.50 or aspect_ratio < 0.55 or (
            top_corners < 15.0 and bottom_corners > 25.0 and bottom_center > 70.0 and mediastinal_prominence < 10.0
        ):
            return {
                "decision": "unsupported",
                "sub_category": "Ultrasound / Panoramic Scan",
                "sub_category_ar": "أشعة تلفزيونية (سونار) أو فحص غير مدعوم",
                "confidence": 0.89,
                "reason": "Aspect ratio or wedge fan intensity profile matches Ultrasound / non-supported scan.",
                "features": features,
            }

        # 3. Axial Brain MRI (4 black corners around cranium contour without mediastinal ridge)
        if max(tl, tr, bl, br) < 22.0 and mediastinal_prominence < 10.0 and 0.65 <= aspect_ratio <= 1.35:
            return {
                "decision": "brain_mri",
                "sub_category": "Brain MRI (Axial / Cross-Sectional)",
                "sub_category_ar": "أشعة رنين مغناطيسي على المخ (Brain MRI)",
                "confidence": 0.91,
                "reason": "Cross-sectional 4-corner dark air margin matching axial Brain MRI framing.",
                "features": features,
            }

        # 4. Musculoskeletal / Bone X-Ray (high air margin or focal limb bone ridge)
        if dark_ratio > 0.52 or min(left_lung, right_lung) < 28.0 or lung_asymmetry > 70.0 or mediastinal_prominence < 12.0:
            return {
                "decision": "bone_xray",
                "sub_category": "Musculoskeletal / Bone X-Ray",
                "sub_category_ar": "أشعة سينية للعظام والمفاصل (Bone X-Ray)",
                "confidence": 0.88,
                "reason": "Intensity distribution matches skeletal/limb radiograph framing.",
                "features": features,
            }

        # 5. Chest X-Ray (bilateral aerated lung fields flanking brighter mediastinum)
        thoracic_score = min(0.97, 0.78 + min(0.18, max(0.0, (mediastinal_prominence - 12.0) / 180.0)))
        decision = "chest_xray"
        sub_cat = "Chest X-Ray (PA/AP Radiograph)"
        sub_cat_ar = "أشعة صدر (Chest X-Ray)"
        reason = "Low-chroma thoracic radiograph with bilateral aerated lung fields and central mediastinal ridge."

        # Optional Gemini online verification ONLY when deterministic thoracic confidence < 0.80
        if allow_gemini_assist and thoracic_score < 0.80:
            gem_mod = cls._assist_with_gemini(pil_img)
            if gem_mod == "brain_mri":
                decision = "brain_mri"
                sub_cat = "Brain MRI (Gemini Vision Routed)"
                sub_cat_ar = "أشعة رنين مغناطيسي على المخ"
                thoracic_score = 0.86
                reason = "Ambiguous grayscale scan routed to Brain MRI specialist via Vision assist."
            elif gem_mod == "bone_xray":
                decision = "bone_xray"
                sub_cat = "Musculoskeletal / Bone X-Ray (Gemini Vision Routed)"
                sub_cat_ar = "أشعة سينية للعظام والمفاصل"
                thoracic_score = 0.86
                reason = "Ambiguous grayscale scan routed to Bone X-Ray specialist via Vision assist."
            elif gem_mod == "unsupported":
                decision = "unsupported"
                sub_cat = "Unsupported Medical Scan"
                sub_cat_ar = "فحص إشعاعي غير مدعوم"
                thoracic_score = 0.86
                reason = "Borderline image flagged as outside supported scan modalities."

        return {
            "decision": decision,
            "sub_category": sub_cat,
            "sub_category_ar": sub_cat_ar,
            "confidence": round(thoracic_score, 2),
            "reason": reason,
            "features": features,
        }
