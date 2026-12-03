import io
import os
from typing import Dict, Any, Union
import numpy as np
from PIL import Image, ImageOps


class RadiologyModalityRouter:
    """
    Stage 1 Radiology Router:
    Inspects incoming in-memory medical scan images and classifies whether the image
    is an authentic Chest X-Ray radiograph ('chest_xray') or an unsupported scan
    modality ('unsupported_scan': e.g., Brain MRI, Musculoskeletal/Bone X-Ray, Ultrasound,
    or Non-Chest Image).
    Enforces strict safety gating so Chest X-Ray specialist weights NEVER evaluate out-of-domain scans.
    """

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
            if not os.path.exists(image_input):
                raise FileNotFoundError(f"Image not found at path: {image_input}")
            return Image.open(image_input)
        raise ValueError(f"Unsupported image input type for radiology router: {type(image_input)}")

    @classmethod
    def route(cls, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Dict[str, Any]:
        """
        Deterministically inspects anatomical and radiographic features in-memory.
        Returns routing decision ('chest_xray' vs 'unsupported_scan'), detected sub-category,
        confidence, and diagnostic visual features.
        """
        try:
            pil_img = cls._load_pil(image_input)
        except Exception as e:
            return {
                "decision": "unsupported_scan",
                "sub_category": "Corrupt / Unreadable Scan",
                "sub_category_ar": "صورة غير صالحة أو تالفة",
                "confidence": 0.99,
                "reason": f"Failed to decode scan image: {str(e)}",
                "features": {}
            }

        img = ImageOps.exif_transpose(pil_img)
        w, h = img.size
        if w < 64 or h < 64:
            return {
                "decision": "unsupported_scan",
                "sub_category": "Low-Resolution / Invalid Image",
                "sub_category_ar": "صورة منخفضة الدقة جداً",
                "confidence": 0.95,
                "reason": "Image dimensions below clinical minimum (64x64).",
                "features": {"width": w, "height": h}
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

        # Thoracic structural zones on normalized 256x256 canvas
        left_lung = float(np.mean(gray[60:195, 35:105]))
        center_med = float(np.mean(gray[60:195, 112:144]))
        right_lung = float(np.mean(gray[60:195, 151:221]))
        avg_lungs = (left_lung + right_lung) / 2.0
        mediastinal_prominence = center_med - avg_lungs
        lung_asymmetry = abs(left_lung - right_lung)

        # Corner air check (Cross-sectional Brain MRI / Ultrasound sector probe signature)
        tl = float(np.mean(gray[0:32, 0:32]))
        tr = float(np.mean(gray[0:32, 224:256]))
        bl = float(np.mean(gray[224:256, 0:32]))
        br = float(np.mean(gray[224:256, 224:256]))
        corner_mean = (tl + tr + bl + br) / 4.0
        top_corners = (tl + tr) / 2.0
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

        # 1. Color / Non-radiographic image rejection (skin lesion, document, photo)
        if mean_chroma > 20.0 or white_ratio > 0.60 or std_contrast < 16.0:
            return {
                "decision": "unsupported_scan",
                "sub_category": "Non-Chest Medical Image",
                "sub_category_ar": "صورة طبية ملونة / غير إشعاعية",
                "confidence": 0.94,
                "reason": "High color saturation, bright paper background, or insufficient radiographic contrast.",
                "features": features
            }

        # 2. Cross-Sectional Brain MRI / Head CT check:
        # Axial slices typically have all 4 black corners + circular/oval contour WITHOUT a bright central vertical spine separating darker bilateral lungs.
        if max(tl, tr, bl, br) < 22.0 and mediastinal_prominence < 10.0 and 0.65 <= aspect_ratio <= 1.35:
            return {
                "decision": "unsupported_scan",
                "sub_category": "MRI / Cross-Sectional Scan",
                "sub_category_ar": "أشعة رنين مغناطيسي أو مقطعية (MRI / CT)",
                "confidence": 0.91,
                "reason": "Cross-sectional 4-corner dark margin without thoracic mediastinal ridge.",
                "features": features
            }

        # 3. Ultrasound fan/sector or extreme banner aspect ratio rejection
        bottom_corners = (bl + br) / 2.0
        if aspect_ratio > 1.50 or aspect_ratio < 0.55 or (top_corners < 15.0 and bottom_corners > 25.0 and bottom_center > 70.0 and mediastinal_prominence < 10.0):
            return {
                "decision": "unsupported_scan",
                "sub_category": "Ultrasound / Panoramic Scan",
                "sub_category_ar": "أشعة تلفزيونية (سونار) أو قطاع غير صدري",
                "confidence": 0.89,
                "reason": "Aspect ratio or sector wedge profile matches Ultrasound / non-PA thoracic scan.",
                "features": features
            }

        # 4. Musculoskeletal / Bone / Limb Fracture X-Ray check:
        # Limb radiographs have large black empty air regions around a narrow bone or strong bilateral asymmetry without bilateral lung fields.
        if dark_ratio > 0.52 or min(left_lung, right_lung) < 28.0 or lung_asymmetry > 70.0 or mediastinal_prominence < 12.0:
            return {
                "decision": "unsupported_scan",
                "sub_category": "Musculoskeletal / Other X-Ray",
                "sub_category_ar": "أشعة عظام أو فحص إشعاعي غير صدري",
                "confidence": 0.87,
                "reason": "Intensity distribution indicates musculoskeletal/limb radiograph or non-thoracic framing.",
                "features": features
            }

        # 5. Verified Chest X-Ray Radiograph (bilateral aerated lung fields flanking brighter central mediastinum)
        thoracic_score = min(0.97, 0.78 + min(0.18, max(0.0, (mediastinal_prominence - 12.0) / 180.0)))
        return {
            "decision": "chest_xray",
            "sub_category": "Chest X-Ray (PA/AP Radiograph)",
            "sub_category_ar": "أشعة صدر (Chest X-Ray)",
            "confidence": round(thoracic_score, 2),
            "reason": "Low-chroma thoracic radiograph with bilateral aerated lung fields and central mediastinal ridge.",
            "features": features
        }
