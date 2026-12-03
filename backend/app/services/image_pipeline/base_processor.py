from abc import ABC, abstractmethod
from typing import Dict, Any
import numpy as np

class BaseImageProcessor(ABC):
    """
    Abstract Base Class defining the contract for modality-specific medical image processors
    (OOP Abstraction & Strategy Pattern).
    Supports in-memory processing (io.BytesIO, bytes) as well as file paths.
    """

    @abstractmethod
    def preprocess(self, image_input: Any) -> np.ndarray:
        """
        Loads the image and performs modality-tailored normalization,
        resizing, color-space conversion, or grayscale transformation.
        Accepts file path string, bytes, or in-memory BytesIO stream.
        """
        pass

    @abstractmethod
    def extract_features(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Performs computer vision feature extraction (e.g. edge density, text heuristics,
        color histogram, brightness, structural texture analysis).
        """
        pass

    @abstractmethod
    def process(self, image_input: Any) -> Dict[str, Any]:
        """
        Full execution pipeline: preprocesses image, extracts domain features,
        runs OCR / regex matching, and formats factual clinical output.
        Accepts file path string, bytes, or in-memory BytesIO stream.
        """
        pass
