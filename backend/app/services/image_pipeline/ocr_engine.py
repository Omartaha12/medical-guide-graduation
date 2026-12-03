import io
import re
from typing import Dict, Any, Optional
from PIL import Image, ImageOps, ImageFilter


class OCREngine:
    """
    Real OCR Extraction Engine.
    - Attempts extraction via pytesseract if Tesseract binary is present on the host OS.
    - Attempts graceful fallback to easyocr if installed.
    - If neither OCR binary/library is functional, reports 'unavailable' honestly.
    - NEVER fabricates or hardcodes text.
    """

    _tesseract_available: Optional[bool] = None
    _easyocr_reader: Any = None
    _easyocr_checked: bool = False

    @classmethod
    def is_tesseract_available(cls) -> bool:
        if cls._tesseract_available is not None:
            return cls._tesseract_available

        try:
            import pytesseract
            # Test if tesseract binary can actually run
            pytesseract.get_tesseract_version()
            cls._tesseract_available = True
        except Exception:
            cls._tesseract_available = False

        return cls._tesseract_available

    @classmethod
    def get_easyocr_reader(cls):
        if cls._easyocr_checked:
            return cls._easyocr_reader

        cls._easyocr_checked = True
        try:
            import easyocr
            # Lazy initialize easyocr reader for English and Arabic
            cls._easyocr_reader = easyocr.Reader(['en', 'ar'], gpu=False)
        except Exception:
            cls._easyocr_reader = None

        return cls._easyocr_reader

    @classmethod
    def preprocess_image_for_ocr(cls, pil_img: Image.Image) -> Image.Image:
        """
        Enhances document contrast and sharpness in-memory for clearer character recognition.
        """
        img = ImageOps.exif_transpose(pil_img)
        gray = img.convert('L')
        # Mild sharpening to highlight text strokes
        sharpened = gray.filter(ImageFilter.SHARPEN)
        # Contrast auto-level
        autocontrast = ImageOps.autocontrast(sharpened, cutoff=1)
        return autocontrast

    @classmethod
    def extract_text(cls, image_input: Any) -> Dict[str, Any]:
        """
        Extracts text from an image (PIL Image, bytes, or file-like BytesIO).
        Returns a dictionary with status, text, estimated confidence, and engine name.
        """
        # Convert input to PIL Image
        try:
            if isinstance(image_input, (bytes, bytearray)):
                pil_img = Image.open(io.BytesIO(image_input))
            elif hasattr(image_input, "read"):
                image_input.seek(0)
                pil_img = Image.open(image_input)
            elif isinstance(image_input, Image.Image):
                pil_img = image_input
            elif isinstance(image_input, str):
                pil_img = Image.open(image_input)
            else:
                raise ValueError("Unsupported image input type for OCR")

            processed_img = cls.preprocess_image_for_ocr(pil_img)
        except Exception as e:
            return {
                "status": "error",
                "text": "",
                "confidence": 0.0,
                "engine": "none",
                "message": f"Failed to load or preprocess image: {str(e)}"
            }

        # 1. Try pytesseract first
        if cls.is_tesseract_available():
            try:
                import pytesseract
                # Extract text and data for confidence calculation
                data = pytesseract.image_to_data(processed_img, output_type=pytesseract.Output.DICT)
                confidences = [
                    float(c) for c in data.get("conf", [])
                    if str(c).strip() not in ("-1", "", "None") and float(c) >= 0
                ]
                mean_conf = round(sum(confidences) / max(1, len(confidences)) / 100.0, 3) if confidences else 0.0
                extracted_text = pytesseract.image_to_string(processed_img).strip()

                return {
                    "status": "success",
                    "text": extracted_text,
                    "confidence": mean_conf,
                    "engine": "pytesseract",
                    "message": "Text extracted successfully via pytesseract"
                }
            except Exception as e:
                # Fall through to easyocr
                pass

        # 2. Try easyocr fallback
        reader = cls.get_easyocr_reader()
        if reader is not None:
            try:
                import numpy as np
                img_np = np.array(processed_img)
                results = reader.readtext(img_np)
                lines = [res[1] for res in results if len(res) > 1]
                confs = [float(res[2]) for res in results if len(res) > 2]
                mean_conf = round(sum(confs) / max(1, len(confs)), 3) if confs else 0.0
                extracted_text = "\n".join(lines).strip()

                return {
                    "status": "success",
                    "text": extracted_text,
                    "confidence": mean_conf,
                    "engine": "easyocr",
                    "message": "Text extracted successfully via easyocr"
                }
            except Exception:
                pass

        # 3. Neither engine is available on the host OS
        return {
            "status": "unavailable",
            "text": "",
            "confidence": 0.0,
            "engine": "none",
            "message": "OCR engine unavailable — please enter values manually"
        }
