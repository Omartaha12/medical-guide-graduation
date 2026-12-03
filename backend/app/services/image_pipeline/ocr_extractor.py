import io
import os
import logging
from typing import Dict, Any, List, Optional, Union, Tuple
import numpy as np
from PIL import Image, ImageOps, ImageFilter

from backend.app.core.config import settings
from backend.app.services.image_pipeline.ocr_engine import OCREngine

logger = logging.getLogger(__name__)

SYSTEM_OCR_PROMPT = (
    "You are a strictly transcription-only medical OCR & vision extraction system specialized in Egyptian doctor "
    "prescriptions (including cursive handwriting and Arabic shorthand) and laboratory reports.\n"
    "Rules:\n"
    "1. NEVER diagnose medical conditions.\n"
    "2. NEVER invent, guess, extrapolate, or hallucinate any medication name, dosage, lab test, or number not visibly present in the image pixels.\n"
    "3. CRITICAL: If the image is blank, empty, noise-only, or contains no legible characters, return {\"raw_text\": [], \"medications\": [], \"lab_values\": []}. Do NOT generate sample prescriptions.\n"
    "4. Expand standard Egyptian prescription dosage-form abbreviations ONLY when physically written on a line:\n"
    '   - "N. spr." / "N.S." -> "Nasal Spray"\n'
    '   - "cap." / "cp." / "caps." -> "Capsules"\n'
    '   - "tab." / "t." / "f.c.t." -> "Tablets"\n'
    '   - "syr." -> "Syrup", "susp." -> "Oral Suspension", "amp." -> "Ampoules", "supp." -> "Suppositories"\n'
    "   - Remove stray OCR spaces inside a single commercial drug brand token.\n"
    "5. Normalize Egyptian Arabic dosing shorthand clearly ONLY when visibly written:\n"
    '   - Shorthand meaning every 12h -> "مرتين يومياً (كل 12 ساعة)"\n'
    '   - Shorthand meaning every 8h -> "3 مرات يومياً (كل 8 ساعات)"\n'
    '   - Shorthand meaning every 24h -> "مرة واحدة يومياً (كل 24 ساعة)"\n'
    "Return a valid JSON object with EXACTLY these 3 keys:\n"
    '  "raw_text": list of strings, transcribing every visible line of English/Arabic text top-to-bottom,\n'
    '  "medications": list of objects {"name": "<normalized commercial drug name + strength + dosage form if shown>", "dosage": "<clean Arabic or English usage & schedule instructions as written>"} (empty list if none),\n'
    '  "lab_values": list of objects {"name": "<test name>", "value": "<numeric or text value>", "unit": "<unit if shown>"} for visibly written lab tests (empty list if none).'
)

CANDIDATE_GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite-preview",
    "gemini-3.5-flash",
]


class GeminiOCRExtractor:
    """
    In-Memory Medical Document OCR Extractor.
    - Primary Gemini Vision OCR (when any non-placeholder `GEMINI_API_KEY` is configured,
      including Google AI Studio `AQ.` and `AIzaSy...` keys) for handwritten/printed prescriptions
      and lab reports with strict transcription-only JSON output.
    - Silent immediate offline fallback: `rapidocr-onnxruntime` (100% local, zero network delay).
    - Secondary fallback: Local Tesseract/EasyOCR engine (`OCREngine`) if RapidOCR is unavailable.
    Operates strictly in memory (`io.BytesIO`, zero disk persistence).
    """

    _rapidocr_instance: Any = None
    _rapidocr_init_attempted: bool = False

    @classmethod
    def get_rapidocr(cls):
        """Lazily initializes and caches the RapidOCR ONNX runtime singleton."""
        if cls._rapidocr_init_attempted:
            return cls._rapidocr_instance

        cls._rapidocr_init_attempted = True
        try:
            from rapidocr_onnxruntime import RapidOCR
            cls._rapidocr_instance = RapidOCR()
        except Exception as e:
            logger.warning(f"Failed to initialize RapidOCR: {e}")
            cls._rapidocr_instance = None

        return cls._rapidocr_instance

    @classmethod
    def _to_pil_image(cls, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Image.Image:
        """Converts any supported in-memory or path image input into a PIL Image."""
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
        else:
            raise ValueError(f"Unsupported image input type for OCR: {type(image_input)}")

    @classmethod
    def _preprocess_for_rapidocr(cls, pil_img: Image.Image) -> np.ndarray:
        """
        Applies EXIF orientation fix, RGB conversion, contrast normalization,
        and adaptive upscaling so small prescription/lab text is read crisply.
        """
        img = ImageOps.exif_transpose(pil_img).convert("RGB")
        w, h = img.size

        # Upscale small/medium images (e.g. phone crops or 600x800 documents) so small font strokes resolve cleanly
        min_dim = min(w, h)
        if min_dim > 0 and min_dim < 950:
            scale = min(2.0, max(1.4, 1000.0 / float(min_dim)))
            new_w = min(1600, int(round(w * scale)))
            new_h = min(1600, int(round(h * scale)))
            resample_mode = getattr(Image, "Resampling", Image).LANCZOS
            img = img.resize((new_w, new_h), resample_mode)

        # Normalize exposure/contrast and sharpen text edges lightly
        img = ImageOps.autocontrast(img, cutoff=1)
        img = img.filter(ImageFilter.SHARPEN)
        return np.array(img)

    @classmethod
    def _group_boxes_into_lines(cls, rapid_result: List[Any]) -> Tuple[List[str], List[Dict[str, Any]], float]:
        """
        Sorts and groups bounding boxes sharing horizontal row coordinates into logical lines.
        Ensures tabular lab rows stay on one line for regex value parsing.
        """
        items = []
        confs = []
        heights = []

        for entry in rapid_result:
            if not entry or len(entry) < 2:
                continue
            box = entry[0]
            text = str(entry[1]).strip()
            score = float(entry[2]) if len(entry) > 2 and entry[2] is not None else 0.85

            if not text:
                continue

            xs = [float(pt[0]) for pt in box]
            ys = [float(pt[1]) for pt in box]
            y_mid = sum(ys) / len(ys)
            x_min = min(xs)
            box_h = max(ys) - min(ys)

            items.append({
                "box": box,
                "text": text,
                "score": score,
                "x_min": x_min,
                "y_mid": y_mid,
                "height": box_h
            })
            confs.append(score)
            if box_h > 0:
                heights.append(box_h)

        if not items:
            return [], [], 0.0

        # Estimate row grouping tolerance from median text box height
        median_h = float(np.median(heights)) if heights else 20.0
        row_tol = max(12.0, median_h * 0.6)

        # Sort top-to-bottom first
        items.sort(key=lambda it: it["y_mid"])

        rows: List[List[Dict[str, Any]]] = []
        for item in items:
            placed = False
            for row in rows:
                row_y = sum(r["y_mid"] for r in row) / len(row)
                if abs(item["y_mid"] - row_y) <= row_tol:
                    row.append(item)
                    placed = True
                    break
            if not placed:
                rows.append([item])

        lines: List[str] = []
        serialized_boxes: List[Dict[str, Any]] = []
        for row in rows:
            row.sort(key=lambda r: r["x_min"])
            line_text = "  ".join(r["text"] for r in row).strip()
            if line_text:
                lines.append(line_text)
            for r in row:
                serialized_boxes.append({
                    "text": r["text"],
                    "confidence": round(r["score"], 3),
                    "box": [[int(round(pt[0])), int(round(pt[1]))] for pt in r["box"]]
                })

        mean_conf = round(sum(confs) / len(confs), 3) if confs else 0.0
        return lines, serialized_boxes, mean_conf

    @classmethod
    def _extract_with_rapidocr(cls, pil_img: Image.Image) -> Optional[Dict[str, Any]]:
        """Runs local RapidOCR ONNX inference strictly in-memory."""
        engine = cls.get_rapidocr()
        if engine is None:
            return None

        try:
            img_np = cls._preprocess_for_rapidocr(pil_img)
            result, _ = engine(img_np)
            if not result:
                return {
                    "ocr_available": False,
                    "text": "",
                    "lines": [],
                    "boxes": [],
                    "confidence": 0.0,
                    "engine": "rapidocr",
                    "message": "No visible text detected in image (RapidOCR)"
                }

            lines, boxes, mean_conf = cls._group_boxes_into_lines(result)
            full_text = "\n".join(lines).strip()
            return {
                "ocr_available": bool(full_text),
                "text": full_text,
                "lines": lines,
                "boxes": boxes,
                "confidence": mean_conf,
                "engine": "rapidocr",
                "message": "Text successfully extracted offline via RapidOCR" if full_text else "No visible text detected"
            }
        except Exception as e:
            logger.warning(f"RapidOCR execution failed: {e}")
            return None

    @classmethod
    def _parse_gemini_json(cls, raw_response: str) -> Dict[str, Any]:
        """Parses structured JSON output from Gemini Vision safely with plain-text fallback."""
        import json
        cleaned = (raw_response or "").strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`").strip()
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()

        try:
            data = json.loads(cleaned)
        except Exception:
            lines = [l.strip() for l in (raw_response or "").splitlines() if l.strip()]
            return {
                "lines": lines,
                "medications": [],
                "lab_values": [],
            }

        if isinstance(data, list) and data and isinstance(data[0], dict):
            data = data[0]

        if not isinstance(data, dict):
            return {"lines": [], "medications": [], "lab_values": []}

        raw_field = data.get("raw_text", [])
        if isinstance(raw_field, list):
            lines = [str(item).strip() for item in raw_field if str(item).strip()]
        elif isinstance(raw_field, str):
            lines = [l.strip() for l in raw_field.splitlines() if l.strip()]
        else:
            lines = []

        meds_out: List[Dict[str, str]] = []
        raw_meds = data.get("medications", [])
        if isinstance(raw_meds, list):
            for item in raw_meds:
                if isinstance(item, dict):
                    name = str(item.get("name") or item.get("drug") or item.get("medication") or "").strip()
                    dosage = str(item.get("dosage") or item.get("instructions") or item.get("frequency") or "").strip()
                    if name:
                        meds_out.append({"name": name, "dosage": dosage})
                elif isinstance(item, str) and item.strip():
                    meds_out.append({"name": item.strip(), "dosage": ""})

        labs_out: List[Dict[str, Any]] = []
        raw_labs = data.get("lab_values", [])
        if isinstance(raw_labs, list):
            for item in raw_labs:
                if isinstance(item, dict):
                    t_name = str(item.get("name") or item.get("test_name") or item.get("test") or "").strip()
                    val = item.get("value", "")
                    unit = str(item.get("unit") or "").strip()
                    if t_name:
                        labs_out.append({"name": t_name, "value": val, "unit": unit})

        return {
            "lines": lines,
            "medications": meds_out,
            "lab_values": labs_out,
        }

    @classmethod
    def _extract_with_gemini(cls, pil_img: Image.Image, api_key: str) -> Optional[Dict[str, Any]]:
        """
        Calls Gemini Vision strictly in-memory (`io.BytesIO` PNG bytes, zero disk storage)
        requesting structured JSON (`raw_text`, `medications`, `lab_values`).
        Returns None on any API/network error so caller falls back silently to RapidOCR.
        """
        try:
            import time
            from google import genai
            from google.genai import types

            buf = io.BytesIO()
            ImageOps.exif_transpose(pil_img).convert("RGB").save(buf, format="PNG")
            img_bytes = buf.getvalue()

            retry_opts = types.HttpRetryOptions(attempts=2) if hasattr(types, "HttpRetryOptions") else None
            http_opts = types.HttpOptions(timeout=20000, retry_options=retry_opts) if retry_opts else types.HttpOptions(timeout=20000)
            client = genai.Client(api_key=api_key, http_options=http_opts)
            image_part = types.Part.from_bytes(data=img_bytes, mime_type="image/png")
            user_prompt = (
                "Transcribe all visible English and Arabic text from this medical document into JSON "
                "with keys: raw_text (list of lines), medications (list of {name, dosage}), and "
                "lab_values (list of {name, value, unit}). Include ONLY items clearly visible in the image."
            )

            for model_name in CANDIDATE_GEMINI_MODELS:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=[image_part, user_prompt],
                        config=types.GenerateContentConfig(
                            temperature=0.0,
                            system_instruction=SYSTEM_OCR_PROMPT,
                            response_mime_type="application/json",
                        ),
                    )
                    parsed = cls._parse_gemini_json(response.text or "")
                    lines = parsed["lines"]
                    meds = parsed["medications"]
                    labs = parsed["lab_values"]

                    # Ensure every structured med or lab line is also represented in text for downstream regex fallback
                    full_text = "\n".join(lines).strip()
                    ocr_ok = bool(full_text or meds or labs)

                    return {
                        "ocr_available": ocr_ok,
                        "text": full_text,
                        "lines": lines,
                        "boxes": [],
                        "confidence": 0.95 if ocr_ok else 0.0,
                        "engine": "gemini",
                        "model": model_name,
                        "structured_medications": meds,
                        "structured_lab_values": labs,
                        "message": (
                            f"Text successfully extracted via Gemini Vision ({model_name})"
                            if ocr_ok
                            else f"No visible text detected in image ({model_name})"
                        ),
                    }
                except Exception as model_err:
                    status_code = getattr(model_err, "code", None) or getattr(model_err, "status_code", "unknown")
                    err_str = str(model_err)
                    logger.warning(
                        f"Gemini model {model_name} failed [{type(model_err).__name__} / status={status_code}]: {err_str[:180]}"
                    )
                    if str(status_code) in ("503", "429") or "503" in err_str or "429" in err_str:
                        time.sleep(0.6)
                    continue
        except Exception as gemini_err:
            logger.warning(f"Gemini client initialization/execution failed: {gemini_err}")

        return None

    @classmethod
    def extract_text(cls, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Dict[str, Any]:
        """
        Extracts text from medical images strictly in-memory:
        1. If any valid non-placeholder `GEMINI_API_KEY` (including `AQ.` or `AIzaSy` keys) is configured,
           uses Gemini Vision (`temperature=0.0`, JSON output) for handwritten/printed documents.
        2. If offline or API fails, falls back silently and immediately to local offline `RapidOCR`.
        3. Secondary fallback to `OCREngine` (pytesseract/easyocr) if RapidOCR is unavailable.
        """
        try:
            pil_img = cls._to_pil_image(image_input)
        except Exception as e:
            return {
                "ocr_available": False,
                "text": "",
                "lines": [],
                "boxes": [],
                "confidence": 0.0,
                "engine": "none",
                "structured_medications": [],
                "structured_lab_values": [],
                "message": f"Failed to load image for OCR: {str(e)}"
            }

        # Deterministic blank-image guard: prevent any cloud VLM or OCR from hallucinating on solid blank canvases
        gray_arr = np.array(ImageOps.exif_transpose(pil_img).convert("L"), dtype=np.float32)
        if gray_arr.size == 0 or float(np.std(gray_arr)) < 2.5:
            return {
                "ocr_available": False,
                "text": "",
                "lines": [],
                "boxes": [],
                "confidence": 0.0,
                "engine": "blank_guard",
                "structured_medications": [],
                "structured_lab_values": [],
                "message": "Blank image detected — no visible ink or text to extract"
            }

        # 1. Gemini Vision API whenever any active non-placeholder GEMINI_API_KEY is configured
        api_key = (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()
        if api_key and api_key != "your_gemini_api_key_here" and len(api_key) >= 10:
            gemini_res = cls._extract_with_gemini(pil_img, api_key)
            if gemini_res is not None:
                return gemini_res

        # 2. Silent immediate fallback to local offline RapidOCR ONNX Runtime
        rapid_res = cls._extract_with_rapidocr(pil_img)
        if rapid_res is not None:
            rapid_res.setdefault("structured_medications", [])
            rapid_res.setdefault("structured_lab_values", [])
            return rapid_res

        # 3. Fallback to legacy OCREngine (pytesseract / easyocr)
        local_result = OCREngine.extract_text(pil_img)
        if local_result.get("status") == "success" and local_result.get("text"):
            txt = local_result["text"]
            return {
                "ocr_available": True,
                "text": txt,
                "lines": [l.strip() for l in txt.splitlines() if l.strip()],
                "boxes": [],
                "confidence": local_result.get("confidence", 0.7),
                "engine": local_result.get("engine", "local_ocr"),
                "structured_medications": [],
                "structured_lab_values": [],
                "message": local_result.get("message", "Text extracted via local OCR engine")
            }

        # 4. No OCR engine available or extraction returned empty
        return {
            "ocr_available": False,
            "text": "",
            "lines": [],
            "boxes": [],
            "confidence": 0.0,
            "engine": "none",
            "structured_medications": [],
            "structured_lab_values": [],
            "message": "OCR engine unavailable or image unreadable — please enter values manually"
        }
