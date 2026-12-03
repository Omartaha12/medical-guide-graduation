import os
import sys
from typing import Dict, Any, List, Optional

# Ensure project root is in sys.path to access src modules
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from predict import predict_case

class MLInferenceService:
    """
    Modular wrapper around the verified production CDSS prediction pipeline.
    Preserves 100% compatibility with all clinical rules, temperature calibration (T=0.545),
    emergency red flags, and denial tracking.
    """

    @staticmethod
    def infer(text: str,
              confirmed_symptoms: Optional[List[str]] = None,
              denied_symptoms: Optional[List[str]] = None) -> Dict[str, Any]:
        result = predict_case(
            text=text,
            confirmed_symptoms=confirmed_symptoms,
            denied_symptoms=denied_symptoms
        )
        return result
