"""
Abstract Base Class and Shared PyTorch/Grad-CAM Vision Primitives
for all Medical Guide Radiology Specialists.
"""

from abc import ABC, abstractmethod
import base64
import io
import logging
from typing import Any, Dict, Optional, Tuple, Union

import cv2
import numpy as np
from PIL import Image, ImageOps

from backend.app.services.radiology.schemas import RadiologyResult

logger = logging.getLogger(__name__)


class BaseRadiologySpecialist(ABC):
    """
    Abstract base contract for every radiology specialist engine
    (Chest X-Ray, Brain MRI, Bone/Musculoskeletal X-Ray).
    Strictly processes images in memory (io.BytesIO / bytes / PIL.Image) — zero disk writes.
    """

    @property
    @abstractmethod
    def modality_name(self) -> str:
        """Canonical modality identifier (e.g., 'chest_xray', 'brain_mri', 'bone_xray')."""

    @abstractmethod
    def preprocess(self, image_bytes: Union[bytes, io.BytesIO, Image.Image]) -> Tuple[Any, np.ndarray]:
        """Converts raw in-memory image bytes into `(model_tensor, display_rgb_384)`."""

    @abstractmethod
    def predict(self, tensor: Any) -> Dict[str, Any]:
        """Runs model inference on preprocessed tensor and returns structured predictions."""

    @abstractmethod
    def generate_gradcam(self, tensor: Any, display_rgb: Optional[np.ndarray] = None, target_idx: Optional[int] = None) -> Optional[str]:
        """Generates a Grad-CAM overlay encoded as a base64 PNG data URI strictly in memory."""

    @abstractmethod
    def analyze(
        self,
        image_bytes: Union[bytes, io.BytesIO, Image.Image],
        router_info: Optional[Dict[str, Any]] = None,
    ) -> RadiologyResult:
        """Executes end-to-end specialist preprocessing, inference, Grad-CAM, and schema output."""

    # ── Shared In-Memory Vision Utilities (reused by all subclasses) ──────────

    @staticmethod
    def load_pil_in_memory(image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Image.Image:
        if isinstance(image_input, Image.Image):
            return image_input.copy()
        if isinstance(image_input, (bytes, bytearray)):
            return Image.open(io.BytesIO(image_input))
        if hasattr(image_input, "read"):
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            raw = image_input.read()
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            return Image.open(io.BytesIO(raw))
        if isinstance(image_input, str):
            return Image.open(image_input)
        raise ValueError(f"Unsupported radiology image input type: {type(image_input)}")

    @staticmethod
    def confidence_tier(score: float) -> Tuple[str, str]:
        if score >= 0.72:
            return "High", "مرتفع"
        if score >= 0.55:
            return "Moderate", "متوسط"
        return "Low", "منخفض"

    @staticmethod
    def blend_gradcam_heatmap(cam: np.ndarray, display_rgb: np.ndarray) -> str:
        """Blends normalized 2D [0,1] Grad-CAM activation map onto display_rgb as PNG data URI."""
        cam_resized = cv2.resize(
            cam.astype(np.float32),
            (display_rgb.shape[1], display_rgb.shape[0]),
            interpolation=cv2.INTER_CUBIC,
        )
        cam_uint8 = np.uint8(np.clip(cam_resized * 255.0, 0, 255))
        heatmap_bgr = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

        blended = np.clip(
            0.62 * display_rgb.astype(np.float32) + 0.38 * heatmap_rgb.astype(np.float32),
            0,
            255,
        ).astype(np.uint8)
        pil_out = Image.fromarray(blended, mode="RGB")
        buf = io.BytesIO()
        pil_out.save(buf, format="PNG")
        b64_str = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64_str}"

    @classmethod
    def make_square_display_rgb(cls, pil_img: Image.Image, size: int = 384) -> Tuple[Image.Image, np.ndarray]:
        """EXIF-transposes, converts to grayscale, center-crops, and builds RGB display canvas."""
        img = ImageOps.exif_transpose(pil_img).convert("L")
        w, h = img.size
        min_dim = min(w, h)
        left = (w - min_dim) // 2
        top = (h - min_dim) // 2
        cropped = img.crop((left, top, left + min_dim, top + min_dim))

        resample_mode = getattr(Image, "Resampling", Image).BILINEAR
        display_gray = cropped.resize((size, size), resample_mode)
        display_rgb = np.stack([np.array(display_gray, dtype=np.uint8)] * 3, axis=-1)
        return cropped, display_rgb

    _shared_mobilenet_v3: Any = None
    _shared_mobilenet_err: Optional[str] = None

    @staticmethod
    def disable_inplace_activations(model: Any) -> None:
        """Sets inplace=False on activation layers so PyTorch Grad-CAM backward hooks never fail."""
        import torch
        inplace_types = tuple(
            cls for cls in (
                torch.nn.ReLU,
                torch.nn.ReLU6,
                getattr(torch.nn, "Hardswish", torch.nn.ReLU),
                getattr(torch.nn, "Hardsigmoid", torch.nn.ReLU),
            )
        )
        for mod in model.modules():
            if isinstance(mod, inplace_types):
                mod.inplace = False

    @classmethod
    def get_shared_mobilenet_v3(cls) -> Any:
        """Loads and caches lightweight pretrained MobileNetV3-Small on CPU (fallback uninitialized if offline)."""
        if cls._shared_mobilenet_v3 is not None:
            return cls._shared_mobilenet_v3
        try:
            import torchvision.models as tv_models
            try:
                model = tv_models.mobilenet_v3_small(
                    weights=tv_models.MobileNet_V3_Small_Weights.DEFAULT
                )
            except Exception:
                model = tv_models.mobilenet_v3_small(weights=None)
            model.eval()
            cls.disable_inplace_activations(model)
            cls._shared_mobilenet_v3 = model
            cls._shared_mobilenet_err = None
        except Exception as exc:
            cls._shared_mobilenet_err = str(exc)
            logger.warning("MobileNetV3 backbone unavailable: %s", exc)
            cls._shared_mobilenet_v3 = None
        return cls._shared_mobilenet_v3

    @classmethod
    def preprocess_imagenet_gray(
        cls, image_bytes: Union[bytes, io.BytesIO, Image.Image], input_size: int = 224
    ) -> Tuple[Any, np.ndarray, np.ndarray]:
        """
        Converts in-memory radiograph/MRI into:
          - Normalized [1, 3, 224, 224] PyTorch tensor (ImageNet stats)
          - Normalized 224x224 float32 grayscale array [0, 1] for structural statistics
          - 384x384 uint8 RGB display canvas for Grad-CAM blending
        """
        import torch

        pil_img = cls.load_pil_in_memory(image_bytes)
        cropped, display_rgb = cls.make_square_display_rgb(pil_img, size=384)
        resample_mode = getattr(Image, "Resampling", Image).BILINEAR
        gray_224 = cropped.resize((input_size, input_size), resample_mode)
        gray_norm = np.array(gray_224, dtype=np.float32) / 255.0

        rgb_01 = np.stack([gray_norm, gray_norm, gray_norm], axis=0)
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]
        tensor = torch.from_numpy((rgb_01 - mean) / std).unsqueeze(0).float()
        return tensor, gray_norm, display_rgb

    @classmethod
    def compute_pytorch_gradcam(
        cls,
        model: Any,
        target_layer: Any,
        tensor: Any,
        display_rgb: np.ndarray,
        target_idx: int,
    ) -> Optional[str]:
        """Shared PyTorch forward/backward hook Grad-CAM implementation across specialists."""
        activations = []
        gradients = []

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

            act = activations[0].detach()[0].cpu().numpy()
            grad = gradients[0].detach()[0].cpu().numpy()
            weights = np.mean(grad, axis=(1, 2))
            cam = np.zeros(act.shape[1:], dtype=np.float32)
            for idx_c, w_c in enumerate(weights):
                cam += w_c * act[idx_c]

            cam = np.maximum(cam, 0.0)
            max_val = float(np.max(cam))
            if max_val > 1e-8:
                cam = cam / max_val
            else:
                cam = np.zeros_like(cam)

            return cls.blend_gradcam_heatmap(cam, display_rgb)
        except Exception as exc:
            logger.warning("Grad-CAM generation skipped: %s", exc)
            return None
        finally:
            h_fwd.remove()
            h_bwd.remove()
