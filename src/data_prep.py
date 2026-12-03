"""
data_prep.py  –  Phase 3
=========================
Cleans and validates both datasets:
  - data/raw/symptoms_raw.csv   → data/processed/symptoms_clean.csv
  - data/raw/doctors_raw.csv   → data/processed/doctors_clean.csv

Run:  python src/data_prep.py
"""

import pandas as pd
import re
import os
import sys

# Fix Windows console encoding so Arabic + symbols print correctly
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ── Try to import pyarabic (optional but nice for Arabic) ──────────────────
try:
    from pyarabic import araby
    HAS_PYARABIC = True
except ImportError:
    HAS_PYARABIC = False

# ── Paths ──────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_SYMPTOMS  = os.path.join(ROOT, "data", "raw",       "symptoms_raw.csv")
RAW_DOCTORS   = os.path.join(ROOT, "data", "raw",       "doctors_raw.csv")
OUT_SYMPTOMS  = os.path.join(ROOT, "data", "processed", "symptoms_clean.csv")
OUT_DOCTORS   = os.path.join(ROOT, "data", "processed", "doctors_clean.csv")

# ── Specialty name mapping (make sure both files use the same names) ───────
SPECIALTY_MAP = {
    "internal medicine":          "Internal Medicine",
    "باطنة":                      "Internal Medicine",
    "general practice":           "General Practice",
    "طب عام":                     "General Practice",
    "cardiology":                 "Cardiology",
    "قلب":                        "Cardiology",
    "neurology":                  "Neurology",
    "أعصاب":                      "Neurology",
    "gastroenterology":           "Gastroenterology",
    "جهاز هضمي":                  "Gastroenterology",
    "pulmonology":                "Pulmonology",
    "صدر":                        "Pulmonology",
    "dermatology":                "Dermatology",
    "جلدية":                      "Dermatology",
    "orthopedics":                "Orthopedics",
    "عظام":                       "Orthopedics",
    "psychiatry":                 "Psychiatry",
    "نفسية":                      "Psychiatry",
    "urology":                    "Urology",
    "مسالك بولية":                 "Urology",
    "endocrinology":              "Endocrinology",
    "غدد صماء":                   "Endocrinology",
    "ent":                        "ENT",
    "أنف وأذن وحنجرة":            "ENT",
    "ophthalmology":              "Ophthalmology",
    "عيون":                       "Ophthalmology",
    "rheumatology":               "Rheumatology",
    "روماتيزم":                    "Rheumatology",
    "pediatrics":                 "Pediatrics",
    "أطفال":                      "Pediatrics",
    "obstetrics & gynecology":    "Obstetrics & Gynecology",
    "نساء وتوليد":                 "Obstetrics & Gynecology",
    "general surgery":            "General Surgery",
    "جراحة عامة":                  "General Surgery",
    "nephrology":                 "Nephrology",
    "كلى":                        "Nephrology",
    "vascular surgery":           "Vascular Surgery",
    "أوعية دموية":                 "Vascular Surgery",
    "oncology":                   "Oncology",
    "أورام":                      "Oncology",
    "dentistry":                  "Dentistry",
    "أسنان":                      "Dentistry",
    "emergency medicine":         "Emergency Medicine",
    "طوارئ":                      "Emergency Medicine",
}


def normalize_text(text: str) -> str:
    """
    Clean a text string:
    - Strip extra whitespace
    - Normalize Arabic characters (alef, teh marbuta, yeh)
    - Remove Arabic diacritics if pyarabic is installed
    """
    if not isinstance(text, str):
        return ""
    # Remove diacritics with pyarabic if available
    if HAS_PYARABIC:
        text = araby.strip_tashkeel(text)
        text = araby.strip_tatweel(text)
    # Normalize common Arabic character variants
    text = re.sub(r'[إأآا]', 'ا', text)   # alef variants → alef
    text = re.sub(r'ة',      'ه', text)   # teh marbuta → heh
    text = re.sub(r'[يى]',   'ي', text)   # yeh variants → yeh
    text = re.sub(r'\s+',    ' ', text).strip()
    return text


def normalize_specialty(spec: str) -> str:
    """Map any specialty variant to the canonical English name."""
    if not isinstance(spec, str):
        return spec
    key = spec.strip().lower()
    return SPECIALTY_MAP.get(key, spec.strip())


def clean_symptoms(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the symptoms dataframe."""
    print(f"  [symptoms] Raw rows: {len(df)}")

    # Drop completely empty rows
    df = df.dropna(how="all")

    # Normalize text column
    df["symptoms_text"] = df["symptoms_text"].apply(normalize_text)

    # Drop rows where symptoms_text is empty
    df = df[df["symptoms_text"].str.strip() != ""]

    # Normalize specialty
    df["specialty"] = df["specialty"].apply(normalize_specialty)

    # Normalize urgency values
    urgency_map = {
        "normal":    "Normal",
        "important": "Important",
        "emergency": "Emergency",
    }
    df["urgency"] = df["urgency"].str.strip().str.lower().map(urgency_map).fillna(df["urgency"])

    # Remove duplicates based on symptoms_text
    before = len(df)
    df = df.drop_duplicates(subset=["symptoms_text"])
    print(f"  [symptoms] Removed {before - len(df)} duplicate rows")

    # Strip whitespace from all string columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    print(f"  [symptoms] Clean rows: {len(df)}")
    return df.reset_index(drop=True)


def clean_doctors(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the doctors dataframe, preserving string phone numbers with leading zeros."""
    print(f"  [doctors] Raw rows: {len(df)}")

    # Drop completely empty rows
    df = df.dropna(how="all")

    # Normalize specialty to match symptoms file
    df["specialty"] = df["specialty"].apply(normalize_specialty)

    # Ensure city is always Tanta
    df["city"] = df["city"].fillna("Tanta").str.strip()

    # Convert rating to float, fill missing with 0.0
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0.0)

    # Preserve phone as string and restore missing leading zero if stripped
    def format_phone(val):
        if pd.isna(val):
            return ""
        s = str(val).strip()
        if s.endswith(".0"):
            s = s[:-2]
        if not s:
            return ""
        # Tanta landline (040xxxxxxx) - 9 digits missing leading 0
        if len(s) == 9 and s.startswith("40"):
            return "0" + s
        # Egyptian mobile (01xxxxxxxxx) - 10 digits missing leading 0
        if len(s) == 10 and s.startswith("1"):
            return "0" + s
        return s

    df["phone"] = df["phone"].apply(format_phone)

    # Ensure is_sample indicator exists
    if "is_sample" not in df.columns:
        df["is_sample"] = True

    # Remove duplicates by (name, specialty)
    before = len(df)
    df = df.drop_duplicates(subset=["name", "specialty"])
    print(f"  [doctors] Removed {before - len(df)} duplicate rows")

    # Strip whitespace from string columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    print(f"  [doctors] Clean rows: {len(df)}")
    return df.reset_index(drop=True)


def print_report(sym_df: pd.DataFrame, doc_df: pd.DataFrame):
    """Print a short quality report."""
    print("\n" + "="*55)
    print("  DATA QUALITY REPORT")
    print("="*55)

    print(f"\n[1] Symptoms dataset: {len(sym_df)} rows")
    print("\n  Urgency balance:")
    print(sym_df["urgency"].value_counts().to_string(header=False))
    print("\n  Top diseases:")
    print(sym_df["disease"].value_counts().head(10).to_string(header=False))
    print("\n  Specialty balance:")
    print(sym_df["specialty"].value_counts().to_string(header=False))

    # Check for missing values
    missing = sym_df.isnull().sum()
    if missing.any():
        print("\n  [!] Missing values in symptoms:")
        print(missing[missing > 0].to_string())
    else:
        print("\n  [OK] No missing values in symptoms dataset")

    print(f"\n[2] Doctors dataset: {len(doc_df)} rows")
    print("\n  Specialty coverage:")
    print(doc_df["specialty"].value_counts().to_string(header=False))

    # Check specialties in symptoms that have NO doctors
    sym_specs  = set(sym_df["specialty"].unique())
    doc_specs  = set(doc_df["specialty"].unique())
    missing_docs = sym_specs - doc_specs
    if missing_docs:
        print(f"\n  [!] Specialties in symptoms but NO doctors listed:")
        for s in sorted(missing_docs):
            print(f"     - {s}")
    else:
        print("\n  [OK] All specialties have at least one doctor entry")

    print("\n" + "="*55)


def main():
    os.makedirs(os.path.join(ROOT, "data", "processed"), exist_ok=True)

    print("\n── Loading raw data ────────────────────────────────")
    sym_df = pd.read_csv(RAW_SYMPTOMS)
    doc_df = pd.read_csv(RAW_DOCTORS, dtype={"phone": str})

    print("\n── Cleaning symptoms ───────────────────────────────")
    sym_clean = clean_symptoms(sym_df)

    print("\n── Cleaning doctors ────────────────────────────────")
    doc_clean = clean_doctors(doc_df)

    print("\n── Saving processed files ──────────────────────────")
    sym_clean.to_csv(OUT_SYMPTOMS, index=False, encoding="utf-8-sig")
    doc_clean.to_csv(OUT_DOCTORS,  index=False, encoding="utf-8-sig")
    print(f"  ✅ {OUT_SYMPTOMS}")
    print(f"  ✅ {OUT_DOCTORS}")

    print_report(sym_clean, doc_clean)


if __name__ == "__main__":
    main()
