import io
import os
import re
from typing import Dict, Any, List, Optional, Union
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from rapidfuzz import process, fuzz

from backend.app.services.image_pipeline.base_processor import BaseImageProcessor
from backend.app.services.image_pipeline.ocr_extractor import GeminiOCRExtractor

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))),
    "data", "reference"
)
PHARMACY_CSV_PATH = os.path.join(DATA_DIR, "Pharmacy_Products.csv")
DRUG_NAMES_CSV_PATH = os.path.join(DATA_DIR, "drug_names.csv")
EGYPTIAN_MASTER_CSV_PATH = os.path.join(DATA_DIR, "egyptian_drugs_master.csv")

DOSAGE_FORM_STRIP_REGEX = re.compile(
    r'\b(?:'
    r'n\.?\s*spr\.?|nasal\s*spray|oral\s*susp\.?|eye\s*drops?|ear\s*drops?|'
    r'caps?\.?|cp\.?|capsules?|tabs?\.?|t\.?|tablets?|f\.?\s*c\.?\s*tabs?\.?|f\.?\s*c\.?\s*t\.?|'
    r'syr\.?|syrup|susp\.?|suspension|amp\.?|ampoules?|vial|vials|supp\.?|suppositories?|'
    r'sachets?|powder|drops?|inhaler|nebules?|cream|ointment|oint\.?|gel|spray|solution|oral'
    r')\b',
    re.IGNORECASE
)

SPECIALTY_AR_MAP = {
    "Pulmonology & ENT": "أمراض صدرية وجهاز تنفسي / أنف وأذن وحنجرة",
    "Pulmonology": "أمراض صدرية وتنفسية",
    "ENT": "أنف وأذن وحنجرة",
    "Cardiology": "أمراض القلب والأوعية الدموية",
    "Gastroenterology": "باطنة وجهاز هضمي",
    "Endocrinology & Diabetes": "غدد صماء وسكر",
    "Ophthalmology": "طب وجراحة العيون",
    "Dermatology": "أمراض جلدية وتناسلية",
    "Orthopedics": "جراحة العظام والروماتيزم",
    "Neurology": "أمراض المخ والأعصاب",
    "Psychiatry": "الطب النفسي",
    "Urology": "المسالك البولية",
    "Nephrology": "أمراض الكلى",
    "Internal Medicine": "أمراض باطنة عامة",
}

CATEGORY_SPECIALTY_MAP = {
    "Beta Blocker": "Cardiology",
    "Antiplatelet": "Cardiology",
    "Statin / Lipid Lowering": "Cardiology",
    "Lipid Lowering": "Cardiology",
    "ACE Inhibitor": "Cardiology",
    "Calcium Channel Blocker": "Cardiology",
    "Diuretic": "Cardiology",
    "Proton Pump Inhibitor": "Gastroenterology",
    "Antacid": "Gastroenterology",
    "Antiemetic / Prokinetic": "Gastroenterology",
    "Antispasmodic": "Gastroenterology",
    "Intestinal Antiseptic": "Gastroenterology",
    "Antiprotozoal / Antibacterial": "Gastroenterology",
    "Antidiabetic": "Endocrinology & Diabetes",
    "Antibiotic": "Internal Medicine",
    "NSAID": "Orthopedics",
    "Analgesic / Antipyretic": "Internal Medicine",
    "Corticosteroid": "Internal Medicine"
}

# Common prescription/instruction/packaging words excluded from fuzzy drug matching
NON_DRUG_STOP_TOKENS = {
    "tablet", "tablets", "tabletonce", "tabletdaily", "tabletat", "capsule", "capsules",
    "syrup", "drops", "cream", "ointment", "suspension", "injection", "ampoule", "vial",
    "sachet", "tabs", "caps", "daily", "once", "twice", "three", "times", "morning",
    "evening", "night", "bedtime", "before", "after", "breakfast", "lunch", "dinner",
    "meal", "meals", "food", "water", "main", "pain", "relief", "fever", "treatment",
    "cough", "cold", "adults", "children", "kids", "plus", "extra", "forte", "fast",
    "oral", "solution", "spray", "nasal", "skin", "face", "body", "vitamin", "supplement",
    "dose", "dosage", "take", "every", "hour", "hours", "days", "week", "weeks",
    "month", "months", "doctor", "doctors", "clinic", "hospital", "medical", "consultant",
    "medicine", "internal", "cardiology", "prescription", "patient", "name", "date",
    "age", "license", "signature", "verified", "tanta", "khaled", "ibrahim", "mohamed",
    "sayed", "min", "sig", "effective", "with", "for", "and", "the", "from", "this",
    "tablet", "cap", "tab", "amp", "syr", "inj"
}


class PrescriptionHandler(BaseImageProcessor):
    """
    Stage 2 Handler: Real Prescription OCR & Pharmacological Entity Matching.
    Inherits from BaseImageProcessor (OOP Polymorphism & Strategy Pattern).
    Extracts text via offline RapidOCR / Gemini Vision API, cleans lines into tokens
    and sliding windows, and deterministically matches drug names against
    Pharmacy_Products.csv and drug_names.csv using rapidfuzz.
    Zero hardcoded medications, simulated signatures, or diagnostic claims.
    """

    def __init__(self):
        self._pharmacy_names: List[str] = []
        self._pharmacy_pharmaceutical_names: List[str] = []
        self._pharmacy_brand_map: Dict[str, str] = {}
        self._pharmacy_brands: List[str] = []
        self._canonical_drugs: List[Dict[str, str]] = []
        self._canonical_names_map: Dict[str, Dict[str, str]] = {}
        self._master_by_base: Dict[str, List[Dict[str, str]]] = {}
        self._master_bases: List[str] = []
        self._load_catalogs()

    def _load_catalogs(self) -> None:
        """Loads and indexes reference medications from reference databases."""
        try:
            if os.path.exists(DRUG_NAMES_CSV_PATH):
                df_drugs = pd.read_csv(DRUG_NAMES_CSV_PATH)
                for _, row in df_drugs.iterrows():
                    entry = {
                        "key": str(row["drug_key"]).strip().lower(),
                        "name_en": str(row["name_en"]).strip(),
                        "name_ar": str(row.get("name_ar", "")).strip(),
                        "category": str(row.get("category", "General Medication")).strip()
                    }
                    self._canonical_drugs.append(entry)
                    self._canonical_names_map[entry["name_en"]] = entry
        except Exception:
            self._canonical_drugs = []
            self._canonical_names_map = {}

        try:
            if os.path.exists(PHARMACY_CSV_PATH):
                df_pharm = pd.read_csv(PHARMACY_CSV_PATH)
                if "name" in df_pharm.columns:
                    cosmetic_gummy_keywords = (
                        "gummy", "gummies", "candies", "candy", "shampoo", "conditioner",
                        "serum", "cleanser", "lotion", "toothpaste", "makeup", "cosmetic",
                        "sunscreen", "deodorant", "perfume", "diaper", "wipes", "facial",
                        "anti-wrinkle", "whitening", "moisturizing", "hyaluronic", "ceramides",
                        "body wash", "face ", "lip balm", "growing up milk", "relaxing", "stress relief"
                    )
                    self._pharmacy_names = df_pharm["name"].dropna().unique().tolist()
                    # Build clean short brand prefixes (>= 5 chars) excluding non-drug cosmetic/gummy items
                    for full_name in self._pharmacy_names:
                        full_str = str(full_name).strip()
                        full_lower = full_str.lower()
                        if any(ck in full_lower for ck in cosmetic_gummy_keywords):
                            continue
                        # Filter out non-pharmaceutical multi-word supplement/beauty products (> 4 words without dosage unit)
                        has_dosage = bool(re.search(r'\b[0-9]+(?:\.[0-9]+)?\s*(?:mg|gm|g|ml|mcg|iu|%)\b', full_lower))
                        if len(full_str.split()) > 4 and not has_dosage:
                            continue

                        self._pharmacy_pharmaceutical_names.append(full_str)

                        clean = re.split(r'\b(?:for|with|and|to|treatment|relief|care|supplement)\b|[-,]', full_str, maxsplit=1, flags=re.IGNORECASE)[0]
                        clean = re.sub(r'\b[0-9]+(?:\.[0-9]+)?\s*(?:mg|gm|g|ml|mcg|%|iu)\b', '', clean, flags=re.IGNORECASE)
                        clean = re.sub(r'[^A-Za-z0-9\s]', ' ', clean).strip()
                        tokens = [t for t in clean.split() if len(t) >= 3]
                        if tokens:
                            brand_key = " ".join(tokens[:2]).strip()
                            if len(brand_key) >= 5 and brand_key not in self._pharmacy_brand_map:
                                self._pharmacy_brand_map[brand_key] = full_str
                            first_word = tokens[0].strip()
                            if len(first_word) >= 5 and first_word.lower() not in NON_DRUG_STOP_TOKENS:
                                if first_word not in self._pharmacy_brand_map:
                                    self._pharmacy_brand_map[first_word] = full_str
                    self._pharmacy_brands = list(self._pharmacy_brand_map.keys())
        except Exception:
            self._pharmacy_names = []
            self._pharmacy_pharmaceutical_names = []
            self._pharmacy_brand_map = {}
            self._pharmacy_brands = []

        # Load unified expanded Egyptian Drug Formulary (real open-source Egyptian market brands)
        try:
            if os.path.exists(EGYPTIAN_MASTER_CSV_PATH):
                df_master = pd.read_csv(EGYPTIAN_MASTER_CSV_PATH, keep_default_na=False)
                by_base: Dict[str, List[Dict[str, str]]] = {}
                for row in df_master.to_dict(orient="records"):
                    b_base = str(row.get("brand_base", "")).strip().lower()
                    if not b_base or len(b_base) < 3:
                        continue
                    by_base.setdefault(b_base, []).append({
                        "brand_name": str(row.get("brand_name", "")).strip(),
                        "brand_base": b_base,
                        "name_ar": str(row.get("name_ar", "")).strip(),
                        "active_ingredient": str(row.get("active_ingredient", "")).strip(),
                        "dosage_form": str(row.get("dosage_form", "")).strip(),
                        "therapeutic_category": str(row.get("therapeutic_category", "")).strip(),
                        "suggested_specialty": str(row.get("suggested_specialty", "Internal Medicine")).strip() or "Internal Medicine",
                    })
                self._master_by_base = by_base
                self._master_bases = list(by_base.keys())
        except Exception:
            self._master_by_base = {}
            self._master_bases = []

    def preprocess(self, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> np.ndarray:
        """Loads and normalizes prescription image in-memory."""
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
        gray_img = img.convert("L").resize((800, 1000))
        arr = np.array(gray_img, dtype=np.float32)
        p_min, p_max = np.percentile(arr, 2), np.percentile(arr, 98)
        if p_max > p_min:
            normalized = np.clip((arr - p_min) / (p_max - p_min) * 255.0, 0, 255)
        else:
            normalized = arr
        return normalized

    def extract_features(self, image: np.ndarray) -> Dict[str, Any]:
        """Analyzes text lines and layout heuristics from normalized image array."""
        if image.size == 0:
            return {"layout_format": "Empty/Unprocessed"}
        threshold = np.mean(image) * 0.85
        binary = (image < threshold).astype(np.uint8)

        horizontal_proj = np.sum(binary, axis=1)
        line_indices = np.where(horizontal_proj > (image.shape[1] * 0.05))[0]
        line_count = max(1, len(line_indices) // 18)

        h, w = image.shape
        header_density = float(np.mean(binary[0:int(h * 0.25), :]))
        body_density = float(np.mean(binary[int(h * 0.25):int(h * 0.75), :]))
        footer_density = float(np.mean(binary[int(h * 0.75):, :]))

        return {
            "estimated_lines_count": line_count,
            "header_density": round(header_density, 4),
            "body_density": round(body_density, 4),
            "footer_density": round(footer_density, 4)
        }

    def _clean_line_sliding_windows(self, line: str) -> List[str]:
        """
        Strips punctuation and dosage units from an OCR line, filters common
        non-drug stopwords, and builds 1-gram, 2-gram, and 3-gram sliding windows.
        """
        # Strip leading list numbering like "1." or "2)" and remove dosage patterns
        cleaned = re.sub(r'^[0-9]+[\.\-\)]\s*', '', line)
        cleaned = re.sub(r'\b[0-9]+(?:\.[0-9]+)?\s*(?:mg|gm|g|ml|mcg|iu|مجم|مل)\b', ' ', cleaned, flags=re.IGNORECASE)
        # Keep English/Arabic word characters and spaces
        cleaned = re.sub(r'[^\w\s]', ' ', cleaned)

        tokens = []
        for tok in cleaned.split():
            tok_lower = tok.lower()
            if tok.isdigit() or len(tok) < 5:
                continue
            if tok_lower in NON_DRUG_STOP_TOKENS:
                continue
            tokens.append(tok)

        if not tokens:
            return []

        windows: List[str] = []
        # Generate 2-gram and 3-gram windows first, then individual tokens
        for size in (3, 2, 1):
            for i in range(len(tokens) - size + 1):
                w = " ".join(tokens[i:i + size]).strip()
                if w not in windows:
                    windows.append(w)
        return windows

    def _match_medications_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Matches recognized text lines against known pharmaceuticals using:
        1. Exact regex matching against canonical formulary drugs.
        2. Sliding-window fuzzy matching (rapidfuzz WRatio / token_set_ratio >= 72)
           against canonical formulary & Pharmacy_Products.csv.
        """
        if not text:
            return []

        matched_meds: List[Dict[str, Any]] = []
        seen_keys = set()
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        canonical_names_list = list(self._canonical_names_map.keys())

        for idx, line in enumerate(lines):
            line_lower = line.lower()

            # Skip pure administrative headers or footer notes unless they contain a canonical drug name
            if any(w in line_lower for w in ["hospital", "clinic", "date:", "dr.", "dr ", "doctor", "signature", "phone", "tel:", "license", "patient name", "consultant", "verified"]):
                if not any(cd["name_en"].lower() in line_lower for cd in self._canonical_drugs):
                    continue

            # Skip standalone Sig: dosage instructions lines (unless a drug name is in it)
            if line_lower.startswith("sig:") or line_lower.startswith("sig "):
                if not any(cd["name_en"].lower() in line_lower for cd in self._canonical_drugs):
                    continue

            # Extract dosage if visibly present in the line (e.g. '5mg', '20 mg', '10ml', '81mg')
            dosage_match = re.search(r'\b([0-9]+(?:\.[0-9]+)?\s*(?:mg|gm|g|ml|mcg|مجم|مل|iu))\b', line, re.IGNORECASE)
            dosage_str = dosage_match.group(1) if dosage_match else ""

            # Look ahead to next line if it's a Sig: frequency instruction
            freq_source = line
            if idx + 1 < len(lines) and lines[idx + 1].lower().startswith("sig"):
                freq_source = lines[idx + 1]

            freq_match = re.search(
                r'(?:sig:\s*.*|(?:daily|twice|once|tid|bid|qid|bedtime|قبل|بعد|يوميا|صباحا|مساء|قرص|كبسولة|tablet|capsule)[^\n\r]*)',
                freq_source,
                re.IGNORECASE
            )
            frequency_str = re.sub(r'^sig:\s*', '', freq_match.group(0), flags=re.IGNORECASE).strip() if freq_match else "حسب إرشادات الطبيب"

            # 1. Exact regex matching against canonical formulary drugs (handles multi-drug lines like "Concor 5mg (Bisoprolol)")
            line_matched = False
            for cd in self._canonical_drugs:
                en_name = cd["name_en"]
                ar_name = cd["name_ar"]
                if re.search(r'(?i)\b' + re.escape(en_name) + r'\b', line) or (ar_name and ar_name in line):
                    if cd["key"] not in seen_keys:
                        seen_keys.add(cd["key"])
                        matched_meds.append({
                            "drug": en_name,
                            "drug_name": en_name,
                            "name": en_name,
                            "name_ar": ar_name,
                            "dosage": dosage_str or "حسب الوصفة",
                            "frequency": frequency_str,
                            "category": cd["category"],
                            "notes": f"فئة الدواء: {cd['category']}",
                            "raw_line": line,
                            "match_confidence": 0.98,
                            "source": "canonical_formulary"
                        })
                        line_matched = True
                        break

            if line_matched:
                continue

            # 2. Cleaned sliding-window & token fuzzy matching
            windows = self._clean_line_sliding_windows(line)
            if not windows:
                continue

            # 2a. Try fuzzy matching windows against canonical formulary (catches OCR typos like 'Cardiopirin' -> 'Cardipirin')
            best_canon_match = None
            best_canon_score = 0.0
            if canonical_names_list:
                for win in windows:
                    if " " in win:
                        continue  # Canonical names are single active ingredients/brands
                    m = process.extractOne(
                        win,
                        canonical_names_list,
                        scorer=fuzz.WRatio,
                        score_cutoff=80
                    )
                    if m and m[1] > best_canon_score:
                        best_canon_score = m[1]
                        best_canon_match = m[0]

            if best_canon_match:
                cd = self._canonical_names_map[best_canon_match]
                if cd["key"] not in seen_keys:
                    seen_keys.add(cd["key"])
                    matched_meds.append({
                        "drug": cd["name_en"],
                        "drug_name": cd["name_en"],
                        "name": cd["name_en"],
                        "name_ar": cd["name_ar"],
                        "dosage": dosage_str or "حسب الوصفة",
                        "frequency": frequency_str,
                        "category": cd["category"],
                        "notes": f"فئة الدواء: {cd['category']}",
                        "raw_line": line,
                        "match_confidence": round(best_canon_score / 100.0, 2),
                        "source": "canonical_formulary_fuzzy"
                    })
                    continue

            # 2b. Strict fuzzy matching against pharmaceutical catalog (token_sort_ratio >= 82, token len >= 5)
            if self._pharmacy_brands:
                best_pharm_brand = None
                best_pharm_score = 0.0

                for win in windows:
                    if len(win) < 5:
                        continue
                    m_sort = process.extractOne(
                        win,
                        self._pharmacy_brands,
                        scorer=fuzz.token_sort_ratio,
                        score_cutoff=82
                    )
                    if m_sort and m_sort[1] > best_pharm_score:
                        best_pharm_score = m_sort[1]
                        best_pharm_brand = m_sort[0]

                if best_pharm_brand:
                    prod_name = self._pharmacy_brand_map[best_pharm_brand]
                    key = best_pharm_brand.lower()[:25]
                    if key not in seen_keys:
                        seen_keys.add(key)
                        matched_meds.append({
                            "drug": prod_name,
                            "drug_name": prod_name,
                            "name": prod_name,
                            "name_ar": "",
                            "dosage": dosage_str or "حسب الوصفة",
                            "frequency": frequency_str,
                            "category": "Pharmacy Product",
                            "notes": "مستحضر صيدلاني مسجل",
                            "raw_line": line,
                            "match_confidence": round(best_pharm_score / 100.0, 2),
                            "source": "pharmacy_products_db"
                        })

        return matched_meds

    @staticmethod
    def _normalize_drug_base(raw_name: str) -> str:
        """Strips strength digits/units and Egyptian dosage-form abbreviations to extract clean base brand."""
        s = re.sub(r'\([^)]*\)', ' ', raw_name or '')
        s = re.sub(r'\b[0-9]+(?:\.[0-9]+)?(?:/[0-9]+(?:\.[0-9]+)?)?\s*(?:mg|gm|g|ml|mcg|iu|%|مجم|مل|جم)?\b', ' ', s, flags=re.IGNORECASE)
        s = DOSAGE_FORM_STRIP_REGEX.sub(' ', s)
        s = re.sub(r'[^A-Za-z0-9\s]', ' ', s).lower()
        tokens = [t for t in s.split() if len(t) >= 2 and not t.isdigit() and t not in NON_DRUG_STOP_TOKENS]
        return " ".join(tokens[:2]).strip()

    @staticmethod
    def _pick_best_presentation(candidates: List[Dict[str, str]], clean_name: str, strength_num: str) -> Dict[str, str]:
        """Selects the presentation from master formulary candidates best matching strength/form and active ingredient."""
        name_low = (clean_name or "").lower()
        scored: List[tuple] = []
        for c in candidates:
            score = 0
            b_low = c["brand_name"].lower()
            act_low = c["active_ingredient"].lower()
            form_low = c["dosage_form"].lower()
            # Prefer real scientific active ingredient over bare drug_key alias
            if act_low and act_low != c["brand_base"]:
                score += 10
            if strength_num and re.search(r'\b' + re.escape(strength_num) + r'\b', b_low):
                score += 6
            if ("spray" in name_low or "spr" in name_low) and "spray" in (b_low + " " + form_low):
                score += 5
            if ("cap" in name_low or "cp" in name_low) and "caps" in (b_low + " " + form_low):
                score += 5
            if ("tab" in name_low or "f.c" in name_low) and "tab" in (b_low + " " + form_low):
                score += 5
            if ("syr" in name_low or "susp" in name_low) and ("syrup" in form_low or "susp" in form_low):
                score += 5
            if c.get("suggested_specialty", "Internal Medicine") != "Internal Medicine":
                score += 2
            scored.append((score, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[0][1]

    def _match_master_formulary(self, clean_name: str, strength_str: str) -> Optional[Dict[str, Any]]:
        """Matches normalized prescription brand against `egyptian_drugs_master.csv` (`WRatio >= 72`)."""
        if not self._master_by_base:
            return None

        base_q = self._normalize_drug_base(clean_name)
        if not base_q:
            return None

        strength_num_m = re.search(r'([0-9]+(?:\.[0-9]+)?)', strength_str or clean_name)
        strength_num = strength_num_m.group(1) if strength_num_m else ""

        matched_base = None
        match_score = 0.0

        # 1. O(1) exact normalized base lookup (handles 'mucotec', 'flix', 'concor', 'augmentin')
        if base_q in self._master_by_base:
            matched_base = base_q
            match_score = 98.0
        else:
            first_tok = base_q.split()[0]
            if len(first_tok) >= 4 and first_tok in self._master_by_base:
                matched_base = first_tok
                match_score = 94.0

        # 2. Controlled fuzzy matching (rapidfuzz WRatio >= 72 with length parity guard so 3-letter tokens don't hijack long brands)
        if matched_base is None and len(base_q) >= 4:
            len_min = max(4, int(len(base_q) * 0.68))
            len_max = int(len(base_q) * 1.45) + 2
            eligible_bases = [b for b in self._master_bases if len_min <= len(b) <= len_max]
            if eligible_bases:
                m = process.extractOne(base_q, eligible_bases, scorer=fuzz.WRatio, score_cutoff=72)
                if m and fuzz.QRatio(base_q, m[0]) >= 72:
                    matched_base = m[0]
                    match_score = float(m[1])

        if matched_base is None:
            return None

        best_row = self._pick_best_presentation(self._master_by_base[matched_base], clean_name, strength_num)
        return {
            "entry": best_row,
            "score": match_score,
        }

    def _match_structured_medications(self, structured_meds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Matches Gemini Vision structured medications (`{"name": ..., "dosage": ...}`)
        against the expanded real Egyptian drug formulary (`egyptian_drugs_master.csv`),
        canonical `drug_names.csv`, and `Pharmacy_Products.csv` (`rapidfuzz` `WRatio >= 72`).
        Always preserves transcribed drug name + dosage even if an exact brand isn't in the CSV.
        """
        if not structured_meds:
            return []

        matched_meds: List[Dict[str, Any]] = []
        seen_keys = set()
        canonical_names_list = list(self._canonical_names_map.keys())

        for item in structured_meds:
            if isinstance(item, dict):
                raw_name = str(item.get("name") or item.get("drug") or "").strip()
                dosage_hint = str(item.get("dosage") or item.get("instructions") or "").strip()
            else:
                raw_name = str(item).strip()
                dosage_hint = ""

            clean_name = re.sub(r'^(?:R[xX/]?[:\.\s-]*|[0-9]+[\.\-\)]\s*)', '', raw_name).strip()
            if len(clean_name) < 2 or clean_name.isdigit():
                continue

            dedup_key = re.sub(r'\s+', ' ', clean_name.lower())
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            # Separate strength (even bare strength like "750" or "300" when present)
            strength_match = re.search(r'\b([0-9]+(?:\.[0-9]+)?\s*(?:mg|gm|g|ml|mcg|iu|%|مجم|مل|جم)?)\b', clean_name, re.IGNORECASE)
            strength_str = strength_match.group(1).strip() if strength_match else ""
            query_name = self._normalize_drug_base(clean_name)

            # Keep clean, single usage text without repeating strength/schedule twice
            if dosage_hint:
                dosage_display = dosage_hint
            elif strength_str:
                dosage_display = strength_str
            else:
                dosage_display = "حسب إرشادات الطبيب"

            # 1. Check expanded real Egyptian formulary (`egyptian_drugs_master.csv`)
            master_hit = self._match_master_formulary(clean_name, strength_str)

            # 2. Check canonical formulary (`drug_names.csv`)
            canon_entry = None
            canon_score = 0.0
            for cd in self._canonical_drugs:
                en_name = cd["name_en"]
                ar_name = cd["name_ar"]
                if re.search(r'(?i)\b' + re.escape(en_name) + r'\b', clean_name) or (ar_name and ar_name in clean_name):
                    canon_entry = cd
                    canon_score = 98.0
                    break
            if canon_entry is None and canonical_names_list and query_name:
                m_c = process.extractOne(query_name, canonical_names_list, scorer=fuzz.WRatio, score_cutoff=80)
                if m_c and fuzz.QRatio(query_name.lower(), m_c[0].lower()) >= 75:
                    canon_entry = self._canonical_names_map[m_c[0]]
                    canon_score = float(m_c[1])

            # 3. Check baseline `Pharmacy_Products.csv`
            matched_pharm_product = None
            pharm_score = 0.0
            if query_name and self._pharmacy_brands:
                eligible_pb = [b for b in self._pharmacy_brands if len(b) >= max(4, int(len(query_name) * 0.68))]
                if eligible_pb:
                    m_brand = process.extractOne(query_name, eligible_pb, scorer=fuzz.WRatio, score_cutoff=75)
                    if m_brand and fuzz.QRatio(query_name.lower(), m_brand[0].lower()) >= 72:
                        matched_pharm_product = self._pharmacy_brand_map[m_brand[0]]
                        pharm_score = float(m_brand[1])

            if master_hit is not None:
                m_row = master_hit["entry"]
                best_score = max(master_hit["score"], canon_score, pharm_score)
                act_ing = m_row["active_ingredient"]
                d_form = m_row["dosage_form"]
                cat = m_row["therapeutic_category"] or (canon_entry["category"] if canon_entry else "Registered Egyptian Medication")
                spec = m_row["suggested_specialty"] or CATEGORY_SPECIALTY_MAP.get(cat, "Internal Medicine")
                matched_label = m_row["brand_name"]
                matched_meds.append({
                    "drug": clean_name,
                    "drug_name": clean_name,
                    "name": clean_name,
                    "name_ar": m_row["name_ar"] or (canon_entry["name_ar"] if canon_entry else ""),
                    "matched_pharmacy_product": matched_label,
                    "active_ingredient": act_ing,
                    "dosage_form": d_form,
                    "dosage": dosage_display,
                    "frequency": dosage_display,
                    "category": cat,
                    "suggested_specialty": spec,
                    "notes": f"المادة الفعالة: {act_ing} | الشكل الصيدلي: {d_form}" if act_ing else f"مستحضر مسجل: {matched_label}",
                    "raw_line": f"{clean_name} — {dosage_hint}".strip(" —"),
                    "match_confidence": round(best_score / 100.0, 2),
                    "source": "egyptian_drugs_master" if canon_entry is None else "gemini_vision_formulary",
                })
            elif canon_entry is not None:
                spec = CATEGORY_SPECIALTY_MAP.get(canon_entry["category"], "Internal Medicine")
                matched_meds.append({
                    "drug": clean_name,
                    "drug_name": clean_name,
                    "name": clean_name,
                    "name_ar": canon_entry["name_ar"],
                    "matched_pharmacy_product": matched_pharm_product or canon_entry["name_en"],
                    "active_ingredient": canon_entry["key"].title(),
                    "dosage_form": "Pharmaceutical Preparation",
                    "dosage": dosage_display,
                    "frequency": dosage_display,
                    "category": canon_entry["category"],
                    "suggested_specialty": spec,
                    "notes": f"فئة الدواء: {canon_entry['category']}",
                    "raw_line": f"{clean_name} — {dosage_hint}".strip(" —"),
                    "match_confidence": round(max(canon_score, pharm_score) / 100.0, 2),
                    "source": "gemini_vision_formulary",
                })
            elif matched_pharm_product is not None:
                matched_meds.append({
                    "drug": clean_name,
                    "drug_name": clean_name,
                    "name": clean_name,
                    "name_ar": "",
                    "matched_pharmacy_product": matched_pharm_product,
                    "active_ingredient": "",
                    "dosage_form": "Pharmacy Product",
                    "dosage": dosage_display,
                    "frequency": dosage_display,
                    "category": "Pharmacy Product",
                    "suggested_specialty": "Internal Medicine",
                    "notes": f"مستحضر صيدلاني مسجل: {matched_pharm_product}",
                    "raw_line": f"{clean_name} — {dosage_hint}".strip(" —"),
                    "match_confidence": round(pharm_score / 100.0, 2),
                    "source": "gemini_vision_pharmacy_match",
                })
            else:
                # Preserve transcribed drug + dosage cleanly without fabricating an active ingredient
                inferred_spec = "Pulmonology & ENT" if re.search(r"spray|nasal|inhal|nebule", clean_name, re.I) else "Internal Medicine"
                matched_meds.append({
                    "drug": clean_name,
                    "drug_name": clean_name,
                    "name": clean_name,
                    "name_ar": "",
                    "active_ingredient": "",
                    "dosage_form": "",
                    "dosage": dosage_display,
                    "frequency": dosage_display,
                    "category": "Transcribed Medication",
                    "suggested_specialty": inferred_spec,
                    "notes": "تم استخراج الدواء والجرعة من الروشتة — يُرجى التحقق مع الصيدلي",
                    "raw_line": f"{clean_name} — {dosage_hint}".strip(" —"),
                    "match_confidence": 0.90,
                    "source": "gemini_vision_transcribed",
                })

        return matched_meds

    def process(self, image_input: Union[str, bytes, io.BytesIO, Image.Image]) -> Dict[str, Any]:
        """Executes full prescription analysis pipeline with zero hardcoded entries."""
        # 1. Structural features
        try:
            preprocessed = self.preprocess(image_input)
            feats = self.extract_features(preprocessed)
        except Exception:
            feats = {"layout_format": "Unprocessed"}

        # 2. Real OCR extraction via Gemini Vision (when key active) or offline RapidOCR fallback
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
        structured_meds = ocr_res.get("structured_medications") or []

        # 3. Match structured Gemini Vision medications OR fallback text lines against reference catalogs
        if structured_meds:
            detected_meds = self._match_structured_medications(structured_meds)
        else:
            detected_meds = self._match_medications_from_text(extracted_text)

        # 4. Determine suggested specialty prioritizing organ-specific therapeutic drug classes over generic Internal Medicine
        spec_votes: Dict[str, int] = {}
        for m in detected_meds:
            spec = m.get("suggested_specialty") or CATEGORY_SPECIALTY_MAP.get(m.get("category", ""), "Internal Medicine")
            if spec and spec != "Internal Medicine":
                spec_votes[spec] = spec_votes.get(spec, 0) + 1
        if spec_votes:
            suggested_specialty = max(spec_votes.items(), key=lambda kv: kv[1])[0]
        else:
            suggested_specialty = "Internal Medicine"
            for m in detected_meds:
                cat = m.get("category", "")
                if cat in CATEGORY_SPECIALTY_MAP and CATEGORY_SPECIALTY_MAP[cat] != "Internal Medicine":
                    suggested_specialty = CATEGORY_SPECIALTY_MAP[cat]
                    break

        # 5. Formulate clinical guidance note
        if not ocr_available or not extracted_text:
            clinical_notes = (
                "لم يتمكن محرك القراءة الآلية من قراءة الروشتة بوضوح. "
                "يرجى التأكد من وضوح الصورة أو مراجعة الصيدلي مباشرة لصرف الدواء بدقة."
            )
        elif len(detected_meds) == 0:
            clinical_notes = (
                "تم استخراج النص من الصورة ولكن لم يتم التعرف على أسماء أدوية مطابقة لقاعدة البيانات الدوائية المعتمدة. "
                "يُرجى الاطلاع على النص المستخرج أدناه ومراجعة الصيدلي أو الطبيب المعالج للتحقق من أسماء الأدوية."
            )
        else:
            clinical_notes = (
                f"تم التعرف على {len(detected_meds)} مستحضر دوائي من الروشتة. "
                "هذه المعلومات مستخرجة لأغراض إرشادية وتذكيرية فقط. "
                "يجب دائمًا مراجعة الصيدلي أو الطبيب المعالج للتأكد من ملاءمة الجرعات ومواعيد تناول الدواء."
            )

        return {
            "modality_type": "Prescription",
            "handler_strategy": "PrescriptionHandler",
            "ocr_status": "success" if ocr_available else "unavailable",
            "ocr_engine": ocr_engine_name,
            "ocr_model": ocr_res.get("model", ""),
            "features": feats,
            "detected_medications": detected_meds,
            "medications": detected_meds,
            "medication_count": len(detected_meds),
            "suggested_specialty": suggested_specialty,
            "extracted_text": extracted_text,
            "raw_text": raw_lines,
            "ocr_lines": raw_lines,
            "clinical_notes": clinical_notes,
            "safety_alerts": [
                "لا تتناول أو توقف أي دواء دون مراجعة الطبيب المعالج أو الصيدلي المعتمد."
            ]
        }
