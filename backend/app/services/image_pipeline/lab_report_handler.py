import io
import os
import re
from typing import Dict, Any, List, Union, Optional
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from backend.app.services.image_pipeline.base_processor import BaseImageProcessor
from backend.app.services.image_pipeline.ocr_extractor import GeminiOCRExtractor

REFERENCE_CSV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))),
    "data", "reference", "lab_reference_ranges.csv"
)


class LabReportHandler(BaseImageProcessor):
    """
    Stage 2 Handler: Real Laboratory Report Analysis & Value Extraction.
    Inherits from BaseImageProcessor (OOP Polymorphism & Strategy Pattern).
    Uses Gemini Vision API / Local OCR for text extraction and strictly compares
    visible test numbers against cited clinical reference intervals (lab_reference_ranges.csv).
    Zero hardcoded values or simulated outcomes.
    """

    def __init__(self):
        self._reference_df: Optional[pd.DataFrame] = None
        self._load_reference_ranges()

    def _load_reference_ranges(self) -> None:
        """Loads and caches standard adult laboratory reference ranges."""
        try:
            if os.path.exists(REFERENCE_CSV_PATH):
                self._reference_df = pd.read_csv(REFERENCE_CSV_PATH)
            else:
                self._reference_df = pd.DataFrame(columns=[
                    "analyte_key", "aliases", "display_name_en", "display_name_ar",
                    "unit", "low", "high", "related_specialty", "source"
                ])
        except Exception:
            self._reference_df = pd.DataFrame()

    def preprocess(self, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> np.ndarray:
        """Loads and normalizes laboratory report in-memory."""
        if isinstance(image_input, Image.Image):
            pil_img = image_input
        elif isinstance(image_input, (bytes, bytearray)):
            pil_img = Image.open(io.BytesIO(image_input))
        elif hasattr(image_input, "read"):
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            pil_img = Image.open(image_input)
        elif isinstance(image_input, str):
            pil_img = Image.open(image_input)
        else:
            raise ValueError(f"Unsupported image input type: {type(image_input)}")

        img = ImageOps.exif_transpose(pil_img)
        gray_img = img.convert("L").resize((900, 1100))
        arr = np.array(gray_img, dtype=np.float32)
        norm = (arr - np.min(arr)) / max(1.0, (np.max(arr) - np.min(arr))) * 255.0
        return norm

    def extract_features(self, image: np.ndarray) -> Dict[str, Any]:
        """Detects tabular structure and layout heuristics from normalized image array."""
        if image.size == 0:
            return {"layout_format": "Empty/Unprocessed"}
        binary = (image < 180.0).astype(np.uint8)
        h_proj = np.sum(binary, axis=1)
        row_separators = np.where(h_proj > (image.shape[1] * 0.25))[0]
        v_proj = np.sum(binary, axis=0)
        col_separators = np.where(v_proj > (image.shape[0] * 0.15))[0]

        return {
            "table_rows_detected": max(1, len(row_separators) // 10),
            "columns_detected": max(1, len(col_separators) // 25),
            "text_pixel_ratio": round(float(np.mean(binary)), 4),
            "layout_format": "Tabular Clinical Lab Report"
        }

    def _extract_analyte_value_from_line(self, line: str, aliases: List[str]) -> Optional[float]:
        """Safely parses the test result number from an OCR line matching an analyte."""
        # Case 1: Key-value with colon (e.g., 'Hemoglobin (Hb): 11.2 g/dL')
        if ":" in line:
            parts = line.split(":", 1)
            after_colon = parts[1].strip()
            # Try starting number or first standalone/unit-attached number
            m = re.search(r'(?:^|\s)([0-9]+(?:\.[0-9]+)?)(?=\s|[a-zA-Z%µ/]|$)', after_colon)
            if m:
                try:
                    return float(m.group(1))
                except ValueError:
                    pass

        # Case 2: Tabular whitespace format (e.g., 'Hemoglobin A1c (HbA1c)  7.6%  4.0 - 5.6' or 'AST(SGOT)  24U/L')
        cleaned = re.sub(r'\(.*?\)', ' ', line)
        for a in aliases:
            cleaned = re.sub(r'(?i)\b' + re.escape(a) + r'\b', ' ', cleaned)

        # Match the first floating-point number representing the result (even if attached to unit like 24U/L or 7.6%)
        m = re.search(r'(?:^|\s)([0-9]+(?:\.[0-9]+)?)(?=\s|[a-zA-Z%µ/]|$)', cleaned)
        if m:
            try:
                return float(m.group(1))
            except ValueError:
                pass

        return None

    def _parse_analytes_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Parses extracted OCR text against cited reference intervals."""
        if not text or self._reference_df is None or self._reference_df.empty:
            return []

        results = []
        seen_keys = set()
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        # Sort analytes by longest alias first to avoid substring confusion (e.g., hba1c before hb)
        sorted_analytes = self._reference_df.copy()
        sorted_analytes["max_len"] = sorted_analytes["aliases"].apply(
            lambda x: max(len(a) for a in str(x).split("|")) if pd.notna(x) else 0
        )
        sorted_analytes = sorted_analytes.sort_values(by="max_len", ascending=False)

        for line in lines:
            for _, row in sorted_analytes.iterrows():
                key = str(row["analyte_key"]).strip().lower()
                if key in seen_keys:
                    continue

                aliases = [a.strip() for a in str(row["aliases"]).split("|") if a.strip()]
                aliases.sort(key=len, reverse=True)

                matched = False
                for alias in aliases:
                    if re.search(r'(?i)\b' + re.escape(alias) + r'\b', line):
                        # Extra guard: prevent 'hb' from matching 'hba1c'
                        if key == "hb" and re.search(r'(?i)\b(hba1c|a1c)\b', line):
                            continue
                        matched = True
                        break

                if matched:
                    val = self._extract_analyte_value_from_line(line, aliases)
                    if val is not None:
                        seen_keys.add(key)
                        low = float(row["low"])
                        high = float(row["high"])

                        if val < low:
                            status = "LOW"
                            flag = "warning"
                            status_ar = "منخفض"
                        elif val > high:
                            status = "HIGH"
                            flag = "danger"
                            status_ar = "مرتفع"
                        else:
                            status = "NORMAL"
                            flag = "normal"
                            status_ar = "طبيعي"

                        results.append({
                            "name": row["display_name_en"],
                            "test_name": row["display_name_en"],
                            "name_ar": row["display_name_ar"],
                            "analyte_key": key,
                            "value": str(val),
                            "numeric_value": val,
                            "unit": str(row["unit"]),
                            "reference_range": f"{low} - {high}",
                            "low": low,
                            "high": high,
                            "status": status,
                            "status_ar": status_ar,
                            "flag": flag,
                            "related_specialty": str(row.get("related_specialty", "Internal Medicine")),
                            "source": str(row.get("source", "Standard Clinical Reference Guidelines"))
                        })
                        break

        return results

    def process(self, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Dict[str, Any]:
        """Executes full laboratory analysis pipeline with zero hardcoded values."""
        # 1. Image preprocessing & feature inspection
        try:
            preprocessed = self.preprocess(image_input)
            feats = self.extract_features(preprocessed)
        except Exception:
            feats = {"layout_format": "Unprocessed"}

        # 2. Real OCR extraction via Gemini Vision / offline RapidOCR fallback
        ocr_res = GeminiOCRExtractor.extract_text(image_input)
        extracted_text = ocr_res.get("text", "")
        raw_lines = ocr_res.get("lines") or [l.strip() for l in extracted_text.splitlines() if l.strip()]
        raw_engine = ocr_res.get("engine", "none")
        if raw_engine == "gemini":
            ocr_engine_name = "gemini_vision"
        elif raw_engine in ("rapidocr", "tesseract", "easyocr", "local_ocr"):
            ocr_engine_name = "rapidocr_offline_fallback"
        else:
            ocr_engine_name = raw_engine
        ocr_available = ocr_res.get("ocr_available", False)

        # 3. Match against reference database
        analytes = self._parse_analytes_from_text(extracted_text)
        abnormal_count = sum(1 for a in analytes if a["status"] != "NORMAL")

        # 4. Determine suggested specialty based on abnormal test findings
        suggested_specialty = "Internal Medicine"
        if abnormal_count > 0:
            abnormal_specialties = [a["related_specialty"] for a in analytes if a["status"] != "NORMAL"]
            if abnormal_specialties:
                suggested_specialty = abnormal_specialties[0]

        # 5. Formulate clinical guidance note
        if not ocr_available or not extracted_text:
            clinical_notes = (
                "لم يتمكن محرك القراءة الآلية من استخراج نصوص واضحة من الصورة. "
                "يرجى التأكد من وضوح التقرير وإضاءته الجيدة، أو مراجعة الطبيب المعالج مباشرة."
            )
        elif len(analytes) == 0:
            clinical_notes = (
                "تم مسح الصورة واستخراج النص، ولكن لم يتم التعرف على تحاليل مطابقة لجدول القيم المرجعية المعتمدة. "
                "يُرجى عرض التقرير على الطبيب المختص أو التحقق من وضوح أسماء الفحوصات."
            )
        else:
            clinical_notes = (
                f"تم التعرف على {len(analytes)} فحص مخبري من التقرير ({abnormal_count} فحص خارج النطاق المرجعي الطبيعي). "
                "هذه البيانات مستخرجة آليًا للأغراض الإرشادية والتنظيمية فقط وليست تشخيصًا نهائيًا. "
                "يجب استشارة الطبيب لتقييم النتائج بدقة في سياق الحالة السريرية الكاملة."
            )

        return {
            "modality_type": "Lab_Report",
            "handler_strategy": "LabReportHandler",
            "ocr_status": "success" if ocr_available else "unavailable",
            "ocr_engine": ocr_engine_name,
            "features": feats,
            "analytes": analytes,
            "detected_tests": analytes,
            "lab_values": analytes,
            "abnormal_findings_count": abnormal_count,
            "suggested_specialty": suggested_specialty,
            "extracted_text": extracted_text,
            "raw_text": raw_lines,
            "ocr_lines": raw_lines,
            "clinical_notes": clinical_notes,
            "safety_alerts": [
                "نتائج التحاليل تتطلب دائمًا قراءة سريرية من الطبيب المعالج بالاقتران مع الفحص الإكلينيكي والسيرة المرضية."
            ]
        }
