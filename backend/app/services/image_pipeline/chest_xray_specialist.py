"""Backward-compatible adapter delegating to OOP ChestXRaySpecialist."""

from typing import Any, Dict, Union
import io
from PIL import Image

from backend.app.services.radiology.chest_xray_specialist import (
    CHEST_PATHOLOGY_LABELS,
    ChestXRaySpecialist as _OOPChestXRaySpecialist,
)


class ChestXRaySpecialist(_OOPChestXRaySpecialist):
    """Preserves legacy classmethod `.analyze(image_input, router_info) -> dict` signature cleanly."""

    @classmethod
    def analyze_dict(
        cls,
        image_input: Union[str, bytes, io.BytesIO, Image.Image],
        router_info: Dict[str, Any],
    ) -> Dict[str, Any]:
        return cls().analyze(image_input, router_info=router_info).to_stage2_dict()


__all__ = ["CHEST_PATHOLOGY_LABELS", "ChestXRaySpecialist"]
