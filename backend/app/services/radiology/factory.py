"""
Factory Pattern Registry for OOP Radiology Specialists.
Maps canonical modalities ('chest_xray', 'brain_mri', 'bone_xray') to
concrete BaseRadiologySpecialist implementations.
"""

from typing import Dict, List, Type

from backend.app.services.radiology.base_specialist import BaseRadiologySpecialist
from backend.app.services.radiology.chest_xray_specialist import ChestXRaySpecialist
from backend.app.services.radiology.brain_mri_specialist import BrainMRISpecialist
from backend.app.services.radiology.bone_xray_specialist import BoneXRaySpecialist


class RadiologySpecialistFactory:
    """Extensible OOP Factory instantiating modality-specific radiology specialists."""

    _registry: Dict[str, Type[BaseRadiologySpecialist]] = {}

    @classmethod
    def register(cls, modality: str, specialist_cls: Type[BaseRadiologySpecialist]) -> None:
        if not issubclass(specialist_cls, BaseRadiologySpecialist):
            raise TypeError(f"{specialist_cls.__name__} must inherit from BaseRadiologySpecialist.")
        cls._registry[modality.strip().lower()] = specialist_cls

    @classmethod
    def supported_modalities(cls) -> List[str]:
        return list(cls._registry.keys())

    @classmethod
    def create(cls, modality: str) -> BaseRadiologySpecialist:
        key = (modality or "").strip().lower()
        specialist_cls = cls._registry.get(key)
        if not specialist_cls:
            raise ValueError(
                f"Unsupported radiology modality '{modality}'. Supported: {cls.supported_modalities()}"
            )
        return specialist_cls()


# Register concrete specialists on import
RadiologySpecialistFactory.register("chest_xray", ChestXRaySpecialist)
RadiologySpecialistFactory.register("brain_mri", BrainMRISpecialist)
RadiologySpecialistFactory.register("bone_xray", BoneXRaySpecialist)
