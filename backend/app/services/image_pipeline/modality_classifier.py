import io
import os
from typing import Tuple, Dict, Any, Union
import numpy as np
from PIL import Image, ImageOps


class ImageModalityClassifier:
    """
    Stage 1: Classifies medical images into visual modalities using
    deterministic computer vision heuristics and statistical feature extraction.
    Supports in-memory processing (BytesIO, bytes, PIL.Image) and file paths.
    """

    SUPPORTED_MODALITIES = [
        "Prescription",
        "Lab_Report",
        "Medical_Scan",
        "Skin_Lesion"
    ]

    def __init__(self):
        self._last_confidence: float = 0.85
        self._last_features: Dict[str, Any] = {}

    def extract_modality_features(self, img: Image.Image) -> Dict[str, float]:
        """Extracts statistical and visual characteristics from an input PIL image."""
        img = ImageOps.exif_transpose(img)
        w, h = img.size
        aspect_ratio = float(w) / float(h) if h > 0 else 1.0

        # Safe RGBA / transparency handling (composite over white background)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            alpha = img.convert("RGBA")
            bg = Image.new("RGBA", alpha.size, (255, 255, 255, 255))
            bg.paste(alpha, mask=alpha.split()[3])
            rgb_img = bg.convert("RGB")
        else:
            rgb_img = img.convert("RGB")

        # Convert to RGB array
        rgb = np.array(rgb_img, dtype=np.float32)
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

        # Grayscale brightness and contrast
        gray = 0.2989 * r + 0.5870 * g + 0.1140 * b
        mean_brightness = float(np.mean(gray))
        std_contrast = float(np.std(gray))

        # Color saturation / chroma variance
        color_diff = np.sqrt((r - g)**2 + (r - b)**2 + (g - b)**2)
        mean_chroma = float(np.mean(color_diff))

        # White/Paper background ratio (pixels with brightness > 200)
        white_pixel_ratio = float(np.mean(gray > 200.0))

        # Dark/Scan background ratio (pixels with brightness < 50)
        dark_pixel_ratio = float(np.mean(gray < 50.0))

        # Edge/stroke density heuristic (finite difference gradient)
        grad_x = np.abs(np.diff(gray, axis=1))
        grad_y = np.abs(np.diff(gray, axis=0))
        edge_density = float((np.mean(grad_x > 25.0) + np.mean(grad_y > 25.0)) / 2.0)

        # Red pigment ratio (skin lesion vs document)
        red_dominance = float(np.mean((r > g + 15) & (r > b + 15)))

        features = {
            "aspect_ratio": round(aspect_ratio, 3),
            "mean_brightness": round(mean_brightness, 2),
            "std_contrast": round(std_contrast, 2),
            "mean_chroma": round(mean_chroma, 2),
            "white_pixel_ratio": round(white_pixel_ratio, 3),
            "dark_pixel_ratio": round(dark_pixel_ratio, 3),
            "edge_density": round(edge_density, 4),
            "red_dominance": round(red_dominance, 3),
            "width": w,
            "height": h
        }
        self._last_features = features
        return features

    def classify(self, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Tuple[str, float]:
        """
        Executes Stage 1 classification in-memory or from file path.
        Returns: (modality_name, confidence_score)
        """
        if isinstance(image_input, Image.Image):
            feats = self.extract_modality_features(image_input)
        elif isinstance(image_input, (bytes, bytearray)):
            with Image.open(io.BytesIO(image_input)) as img:
                feats = self.extract_modality_features(img)
        elif hasattr(image_input, "read"):
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            with Image.open(image_input) as img:
                feats = self.extract_modality_features(img)
        elif isinstance(image_input, str):
            if not os.path.exists(image_input):
                raise FileNotFoundError(f"Image not found at path: {image_input}")
            with Image.open(image_input) as img:
                feats = self.extract_modality_features(img)
        else:
            raise ValueError(f"Unsupported image input type for classification: {type(image_input)}")

        # Decision rule engine based on computer vision statistics:
        # 1. Dark background or grayscale radiographic contrast with low chroma -> Medical Scan (X-Ray, CT, MRI)
        if (feats["dark_pixel_ratio"] > 0.35 or (feats["std_contrast"] > 28.0 and feats["white_pixel_ratio"] < 0.48)) and feats["mean_chroma"] < 18.0:
            modality = "Medical_Scan"
            conf = min(0.96, 0.80 + feats["dark_pixel_ratio"] * 0.25)

        # 2. High chroma with red/pink pigment dominance and non-document aspect -> Skin Lesion
        elif feats["red_dominance"] > 0.08 or (feats["mean_chroma"] > 35.0 and feats["white_pixel_ratio"] < 0.5):
            modality = "Skin_Lesion"
            conf = min(0.95, 0.70 + feats["mean_chroma"] / 100.0)

        # 3. High white pixel ratio & high edge density -> Document (Prescription vs Lab Report)
        elif feats["white_pixel_ratio"] > 0.55 or feats["mean_brightness"] > 175.0:
            if feats["edge_density"] > 0.045 or feats["aspect_ratio"] > 0.95:
                modality = "Lab_Report"
                conf = 0.88
            else:
                modality = "Prescription"
                conf = 0.89

        # Fallback heuristic
        else:
            if feats["mean_chroma"] < 20.0:
                modality = "Medical_Scan"
                conf = 0.78
            else:
                modality = "Prescription"
                conf = 0.75

        self._last_confidence = round(conf, 2)
        return modality, self._last_confidence

    def get_last_confidence(self) -> float:
        return self._last_confidence

    def get_last_features(self) -> Dict[str, Any]:
        return self._last_features
