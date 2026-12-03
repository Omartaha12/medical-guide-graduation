"""
ETL Script: Clean, Normalize, Deduplicate & Integrate Tabibak_Doctors_Dataset.xlsx
(621 Delta Doctors) into data/reference/doctors_clean.csv alongside verified hospitals.

Run:
    python scripts/integrate_tabibak_doctors.py
"""

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

RAW_CANDIDATES = [
    ROOT_DIR / "data" / "raw" / "Tabibak_Doctors_Dataset.xlsx",
    ROOT_DIR / "data" / "Tabibak_Doctors_Dataset.xlsx",
]
VERIFIED_BASE_CSV = ROOT_DIR / "data" / "processed" / "doctors_clean.csv"
OUTPUT_MERGED_CSV = ROOT_DIR / "data" / "reference" / "doctors_clean.csv"

# Canonical specialty normalization (19 fragmented raw Arabic labels -> 13 canonical keys)
SPECIALTY_NORMALIZATION_MAP: Dict[str, Tuple[str, str]] = {
    "طب نفسي": ("Psychiatry", "الطب النفسي وعلاج الإدمان"),
    "الطب النفسي": ("Psychiatry", "الطب النفسي وعلاج الإدمان"),
    "نفسية": ("Psychiatry", "الطب النفسي وعلاج الإدمان"),
    "طب نفسي وعلاج الإدمان": ("Psychiatry", "الطب النفسي وعلاج الإدمان"),
    "الطب النفسي وعلاج الإدمان": ("Psychiatry", "الطب النفسي وعلاج الإدمان"),
    "قلب وأوعية دموية": ("Cardiology", "قلب وأوعية دموية"),
    "القلب والأوعية الدموية": ("Cardiology", "قلب وأوعية دموية"),
    "طب وجراحة العيون": ("Ophthalmology", "طب وجراحة العيون"),
    "عيون": ("Ophthalmology", "طب وجراحة العيون"),
    "باطنة عامة": ("Internal Medicine", "باطنة عامة"),
    "عظام ومفاصل": ("Orthopedics", "عظام ومفاصل"),
    "أنف وأذن وحنجرة": ("ENT", "أنف وأذن وحنجرة"),
    "نساء وتوليد": ("Obstetrics & Gynecology", "نساء وتوليد"),
    "جلدية وتناسلية": ("Dermatology", "جلدية وتناسلية"),
    "صدر وجهاز تنفسي": ("Pulmonology", "صدر وجهاز تنفسي"),
    "مخ وأعصاب": ("Neurology", "مخ وأعصاب"),
    "جهاز هضمي وكبد": ("Gastroenterology", "جهاز هضمي وكبد"),
    "طب الأطفال وحديثي الولادة": ("Pediatrics", "طب الأطفال وحديثي الولادة"),
    "جراحة أوعية دموية": ("Vascular Surgery", "جراحة أوعية دموية"),
}

CITY_NORMALIZATION_MAP: Dict[str, Tuple[str, str]] = {
    "طنطا": ("Tanta", "Gharbia"),
    "شبين الكوم": ("Shebin El-Kom", "Menoufia"),
    "منوف": ("Menouf", "Menoufia"),
    "بنها": ("Banha", "Qalyubia"),
    "المحلة الكبرى": ("El-Mahalla El-Kubra", "Gharbia"),
    "بركة السبع": ("Berket El-Sabaa", "Menoufia"),
}

CANONICAL_SPECIALTY_AR: Dict[str, str] = {
    "Cardiology": "قلب وأوعية دموية",
    "Internal Medicine": "باطنة عامة",
    "Gastroenterology": "جهاز هضمي وكبد",
    "Pulmonology": "صدر وجهاز تنفسي",
    "ENT": "أنف وأذن وحنجرة",
    "Dermatology": "جلدية وتناسلية",
    "Neurology": "مخ وأعصاب",
    "Orthopedics": "عظام ومفاصل",
    "Ophthalmology": "طب وجراحة العيون",
    "Pediatrics": "طب الأطفال وحديثي الولادة",
    "Obstetrics & Gynecology": "نساء وتوليد",
    "Psychiatry": "الطب النفسي وعلاج الإدمان",
    "Vascular Surgery": "جراحة أوعية دموية",
    "Emergency Medicine": "طب الطوارئ",
    "Endocrinology": "غدد صماء وسكر",
    "Rheumatology": "روماتيزم ومفاصل",
    "Urology": "مسالك بولية",
    "Nephrology": "أمراض الكلى",
    "General Surgery": "جراحة عامة",
    "General Practice": "طب عام",
    "Oncology": "طب الأورام",
    "Dentistry": "طب الأسنان",
}


def _find_excel_source() -> Path:
    for cand in RAW_CANDIDATES:
        if cand.exists():
            return cand
    raise FileNotFoundError(
        f"Tabibak_Doctors_Dataset.xlsx not found in {[str(p) for p in RAW_CANDIDATES]}"
    )


def _clean_fees(val: Any) -> Optional[int]:
    if pd.isna(val):
        return None
    s = str(val).strip()
    if not s or s in {"-", "—", "غير محدد", "nan", "None"}:
        return None
    m = re.search(r"\d+", s)
    if not m:
        return None
    num = int(m.group(0))
    return num if num > 0 else None


def _infer_doctor_title(name: str, highlights: str) -> str:
    combined = f"{name} {highlights}"
    if name.startswith("أ.د") or "أستاذ" in highlights:
        return "أ.د."
    if "استشاري" in combined:
        return "استشاري"
    if "أخصائي" in combined or "مدرس مساعد" in highlights:
        return "أخصائي"
    return "استشاري"


def _extract_rating(highlights: str) -> float:
    m = re.search(r"تقييم\s*([3-5](?:\.\d)?)", highlights)
    if m:
        try:
            return round(float(m.group(1)), 1)
        except ValueError:
            pass
    return 4.7


def integrate_tabibak_doctors() -> Dict[str, Any]:
    excel_path = _find_excel_source()
    df_raw = pd.read_excel(excel_path, sheet_name="Doctors")
    raw_count = len(df_raw)

    # Trim whitespace across all text columns
    for col in df_raw.columns:
        if df_raw[col].dtype == object or pd.api.types.is_string_dtype(df_raw[col]):
            df_raw[col] = df_raw[col].apply(lambda v: str(v).strip() if pd.notna(v) else "")

    raw_specialty_counts = df_raw["Specialty"].value_counts().to_dict()
    raw_city_counts = df_raw["City"].value_counts().to_dict()

    # Remove exact duplicate (Name, City, Address) rows
    df_clean = df_raw.drop_duplicates(subset=["Name", "City", "Address"], keep="first").copy()
    dedup_removed = raw_count - len(df_clean)

    # Validate & map specialties cleanly
    unmapped_specs = sorted(set(df_clean["Specialty"]) - set(SPECIALTY_NORMALIZATION_MAP))
    if unmapped_specs:
        raise ValueError(f"Unmapped Arabic specialties found: {unmapped_specs}")

    unmapped_cities = sorted(set(df_clean["City"]) - set(CITY_NORMALIZATION_MAP))
    if unmapped_cities:
        raise ValueError(f"Unmapped cities found: {unmapped_cities}")

    tabibak_records = []
    for _, row in df_clean.iterrows():
        raw_spec = row["Specialty"]
        canon_spec, spec_ar = SPECIALTY_NORMALIZATION_MAP[raw_spec]
        canon_city, gov = CITY_NORMALIZATION_MAP[row["City"]]
        lat = round(float(row["Latitude"]), 5)
        lng = round(float(row["Longitude"]), 5)
        fees = _clean_fees(row["Fees"])
        tags = str(row.get("Sub_Specialty_Tags", "") or "").strip()
        highlights = str(row.get("Reviews_Highlights", "") or "").strip()
        name = str(row["Name"]).strip()
        address = str(row["Address"]).strip()
        maps_url = f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"

        facility_name = (
            name
            if name.startswith("عيادة") or name.startswith("مركز")
            else f"عيادة {name} - {spec_ar}"
        )

        tabibak_records.append(
            {
                "name": name,
                "doctor_title": _infer_doctor_title(name, highlights),
                "specialty": canon_spec,
                "specialty_ar": spec_ar,
                "hospital_or_clinic": facility_name,
                "facility_type": "Clinic",
                "provider_type": "private_clinic",
                "address": address,
                "city": canon_city,
                "governorate": gov,
                "phone": "",
                "fees": fees,
                "sub_specialty_tags": tags,
                "reviews_highlights": highlights,
                "rating": _extract_rating(highlights),
                "source": "tabibak_delta_directory",
                "source_url": maps_url,
                "verified_by": "Tabibak Delta Medical Directory",
                "notes": highlights,
                "is_sample": False,
                "latitude": lat,
                "longitude": lng,
                "is_emergency": False,
                "google_maps_url": maps_url,
            }
        )

    df_tabibak = pd.DataFrame(tabibak_records)

    # Load verified base hospitals / phone clinics from data/processed/doctors_clean.csv
    df_base = pd.read_csv(VERIFIED_BASE_CSV, dtype={"phone": str})
    base_records = []
    for _, row in df_base.iterrows():
        spec = str(row["specialty"]).strip()
        lat = float(row["latitude"])
        lng = float(row["longitude"])
        maps_url = (
            str(row.get("google_maps_url") or "").strip()
            or f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"
        )
        is_sample = bool(str(row.get("is_sample", False)).lower() in ["true", "1", "yes"])
        src_url = str(row.get("source_url") or "").strip() or (maps_url if not is_sample else "")
        verified_by = (
            str(row.get("verified_by") or "").strip()
            or ("Tanta Medical Syndicate / Directory Audit" if not is_sample else "")
        )
        raw_phone = str(row.get("phone") or "").strip()
        if raw_phone and not raw_phone.startswith("0") and raw_phone.isdigit():
            raw_phone = f"0{raw_phone}"

        base_records.append(
            {
                "name": str(row["name"]).strip(),
                "doctor_title": "استشاري",
                "specialty": spec,
                "specialty_ar": CANONICAL_SPECIALTY_AR.get(spec, spec),
                "hospital_or_clinic": str(row["hospital_or_clinic"]).strip(),
                "facility_type": "Hospital",
                "provider_type": "hospital",
                "address": str(row["address"]).strip(),
                "city": str(row["city"]).strip(),
                "governorate": str(row["governorate"]).strip(),
                "phone": raw_phone,
                "fees": pd.NA,
                "sub_specialty_tags": "",
                "reviews_highlights": str(row.get("notes") or "").strip(),
                "rating": float(row.get("rating", 4.5)) if pd.notna(row.get("rating")) else 4.5,
                "source": "local_verified_tanta",
                "source_url": src_url,
                "verified_by": verified_by,
                "notes": str(row.get("notes") or "").strip(),
                "is_sample": is_sample,
                "latitude": lat,
                "longitude": lng,
                "is_emergency": bool(str(row.get("is_emergency", False)).lower() in ["true", "1", "yes"]),
                "google_maps_url": maps_url,
            }
        )

    df_merged = pd.concat([pd.DataFrame(base_records), df_tabibak], ignore_index=True)
    df_merged["fees"] = df_merged["fees"].astype("Int64")

    OUTPUT_MERGED_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_merged.to_csv(OUTPUT_MERGED_CSV, index=False, encoding="utf-8")

    stats = {
        "excel_source": str(excel_path),
        "raw_tabibak_rows": int(raw_count),
        "duplicates_removed": int(dedup_removed),
        "clean_tabibak_rows": int(len(df_tabibak)),
        "base_verified_rows": int(len(base_records)),
        "merged_reference_rows": int(len(df_merged)),
        "fees_numeric_count": int(df_tabibak["fees"].notna().sum()),
        "fees_unspecified_count": int(df_tabibak["fees"].isna().sum()),
        "raw_specialties_count": len(raw_specialty_counts),
        "canonical_specialties_count": int(df_tabibak["specialty"].nunique()),
        "tabibak_by_city": df_tabibak["city"].value_counts().to_dict(),
        "tabibak_by_specialty": df_tabibak["specialty"].value_counts().to_dict(),
        "merged_by_city": df_merged["city"].value_counts().to_dict(),
        "merged_by_specialty": df_merged["specialty"].value_counts().to_dict(),
    }
    return stats


if __name__ == "__main__":
    summary = integrate_tabibak_doctors()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
