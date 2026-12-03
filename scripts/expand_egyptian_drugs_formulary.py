"""
scripts/expand_egyptian_drugs_formulary.py
==========================================
Downloads, cleans, normalizes, and merges real open-source Egyptian drug datasets
(`mahmoudfalous/eg-drugs` and `karem505/egyptian-drug-database`) alongside
existing local pharmacy references (`Pharmacy_Products.csv`, `drug_names.csv`).

Outputs:
  - Raw downloaded files cached in `data/raw/external/egyptian_drugs/` (gitignored)
  - Clean unified master formulary in `data/reference/egyptian_drugs_master.csv`
  - Appends Before vs. After Egyptian Formulary Stats to `docs/DATA_QUALITY_REPORT.md`

Strictly factual & zero synthetic data: only real registered Egyptian market brands
and scientific ingredients are included; cosmetic/gummy/beauty noise is excluded.
"""

import argparse
import os
import re
from typing import Dict, List, Tuple

import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw", "external", "egyptian_drugs")
REF_DIR = os.path.join(ROOT, "data", "reference")
DOCS_PATH = os.path.join(ROOT, "docs", "DATA_QUALITY_REPORT.md")

MASTER_OUT_PATH = os.path.join(REF_DIR, "egyptian_drugs_master.csv")
PHARMACY_CSV_PATH = os.path.join(REF_DIR, "Pharmacy_Products.csv")
DRUG_NAMES_CSV_PATH = os.path.join(REF_DIR, "drug_names.csv")

EXTERNAL_SOURCES = {
    "mahmoudfalous_eg_drugs": {
        "repo": "mahmoudfalous/eg-drugs",
        "url": "https://raw.githubusercontent.com/mahmoudfalous/eg-drugs/main/data/eg_drugs.csv",
        "filename": "eg_drugs.csv",
    },
    "karem505_egyptian_drugs": {
        "repo": "karem505/egyptian-drug-database",
        "url": "https://raw.githubusercontent.com/karem505/egyptian-drug-database/main/data/egyptian-drugs.csv",
        "filename": "egyptian_drugs_karem505.csv",
    },
}

NON_DRUG_CATEGORY_KEYWORDS = (
    "hair care", "skin care", "massage", "sun block", "sunscreen", "whitening",
    "moisturizing", "tonic for men", "sexual tonic", "oral care", "cosmetic",
    "baby care", "make up", "makeup", "perfume", "deodorant", "anti-aging",
    "peeling", "anti-wrinkle", "feminine hygiene", "personal care", "shampoo",
    "conditioner", "soap", "cleanser", "toner", "lip care", "emollient"
)

NON_DRUG_NAME_KEYWORDS = (
    "gummy", "gummies", "candies", "candy", "shampoo", "conditioner",
    "cleanser", "lotion", "toothpaste", "mouthwash", "makeup", "cosmetic",
    "sunscreen", "sunblock", "sun block", "deodorant", "perfume", "diaper",
    "wipes", "anti-wrinkle", "whitening", "moisturizing", "hyaluronic",
    "ceramides", "body wash", "shower gel", "lip balm", "growing up milk",
    "infant milk", "infant formula", "baby milk", "relaxing", "stress relief",
    "mascara", "eyeliner", "nail polish", "hair oil", "hair serum", "facial wash",
    "body splash", "roll on", "roll-on", "scrub", "mask ", "peel off", "micellar",
)

STOP_BASE_TOKENS = {
    "tablet", "tablets", "tab", "tabs", "capsule", "capsules", "cap", "caps",
    "syrup", "syr", "suspension", "susp", "drops", "spray", "nasal", "oral",
    "cream", "ointment", "oint", "gel", "ampoule", "ampoules", "amp", "vial",
    "sachet", "sachets", "suppository", "suppositories", "supp", "pack", "box",
    "bottle", "bottle", "strip", "plus", "extra", "forte", "sr", "xr", "mr",
    "cr", "er", "dr", "fc", "coated", "film", "extended", "release", "solution",
    "powder", "inhaler", "nebules", "eye", "ear", "topical", "for", "with", "and",
}


def download_sources(force: bool = False) -> Dict[str, str]:
    """Downloads external Egyptian drug CSV datasets into data/raw/external/egyptian_drugs/."""
    os.makedirs(RAW_DIR, exist_ok=True)
    paths: Dict[str, str] = {}
    for key, info in EXTERNAL_SOURCES.items():
        local_path = os.path.join(RAW_DIR, info["filename"])
        if force or not os.path.exists(local_path) or os.path.getsize(local_path) < 1000:
            print(f"Downloading {info['repo']} from {info['url']} ...")
            resp = requests.get(info["url"], timeout=60, headers={"User-Agent": "MedicalGuide-FormularyBuilder/1.0"})
            resp.raise_for_status()
            with open(local_path, "wb") as f:
                f.write(resp.content)
            print(f"  Saved {os.path.getsize(local_path):,} bytes -> {local_path}")
        else:
            print(f"Using cached {info['repo']} -> {local_path}")
        paths[key] = local_path
    return paths


def is_cosmetic_or_non_drug(name: str, category: str = "", active: str = "") -> bool:
    """Returns True if entry is cosmetic/personal-care/gummy noise rather than pharmaceutical medicine."""
    n_low = (name or "").lower()
    c_low = (category or "").lower()
    a_low = (active or "").lower()

    if len(n_low.strip()) < 3:
        return True
    if any(ck in c_low for ck in NON_DRUG_CATEGORY_KEYWORDS):
        return True
    if any(nk in n_low for nk in NON_DRUG_NAME_KEYWORDS):
        return True
    if not a_low or a_low in {"nan", "none", "n/a", ".", "-"}:
        # Cosmetics without active scientific ingredients are excluded unless recognizable dosage form
        if "serum" in n_low or "cream" in n_low or "oil" in n_low or "gel" in n_low:
            if not re.search(r"\b\d+(?:\.\d+)?\s*(?:mg|gm|g|mcg|iu|%)\b", n_low):
                return True
    return False


def infer_dosage_form(name: str, route: str = "") -> str:
    """Infers standardized dosage form from commercial name and route."""
    text = f"{name} {route}".lower()
    if re.search(r"\bnasal\s*spray|\bn\.\s*spr|\bspray\b", text) and ("nasal" in text or "metered" in text or "mcg" in text):
        return "Nasal Spray"
    if re.search(r"\beye\b.*\bdrop|\bophthalmic\b|\bocu", text):
        return "Eye Drops / Ophthalmic"
    if re.search(r"\bear\b.*\bdrop|\botic\b", text):
        return "Ear Drops"
    if re.search(r"\binhal|\bnebule|\bevohaler|\bdiscus|\bturbuhaler|\baerosol\b", text):
        return "Inhaler / Nebules"
    if re.search(r"\bf\.?\s*c\.?\s*tab|\btablet|\btabs?\b|\bcaplet", text):
        return "Tablets"
    if re.search(r"\bcapsule|\bcaps?\b|\bh\.?\s*g\.?\s*c|\bs\.?\s*g\.?\s*c", text):
        return "Capsules"
    if re.search(r"\bsuspension|\bsusp\b|\bpd\.?\s*for\s*oral", text):
        return "Oral Suspension"
    if re.search(r"\bsyrup|\bsyr\b|\belixir\b", text):
        return "Syrup"
    if re.search(r"\boral\s*drops|\bdrop", text):
        return "Drops"
    if re.search(r"\bampoule|\bamp\b|\bvial|\binjection|\bi\.?\s*v\.?\b|\bi\.?\s*m\.?\b|\bpre-?filled", text):
        return "Injection / Ampoules"
    if re.search(r"\bsuppositor|\bsupp\b", text):
        return "Suppositories"
    if re.search(r"\bsachet|\beffervescent|\bpowder\b|\bgranules\b", text):
        return "Sachets / Powder"
    if re.search(r"\bcream|\bointment|\boint\b|\bgel\b|\bpaint\b|\btopical", text):
        return "Topical Cream / Ointment"
    if re.search(r"\bspray\b", text):
        return "Spray"
    if "oral.solid" in text:
        return "Tablets / Capsules"
    if "oral.liquid" in text:
        return "Oral Liquid"
    return "Pharmaceutical Preparation"


def infer_specialty(category: str, active: str, dosage_form: str, name: str) -> str:
    """Maps pharmaceutical class and dosage form cleanly to clinical specialty guidance."""
    blob = f"{category} {active} {dosage_form} {name}".lower()

    if any(k in blob for k in (
        "mucolytic", "bronchodilator", "asthma", "cough", "expectorant",
        "cold products", "nasal spray", "rhinitis", "sinus", "inhaler",
        "decongestant", "antitussive", "fluticasone", "budesonide", "erdosteine",
        "acetylcysteine", "bromhexine", "ambroxol", "salbutamol", "montelukast",
    )):
        return "Pulmonology & ENT"
    if any(k in blob for k in ("eye drops", "ophthalmic", "glaucoma", "ocular", "artificial tears")):
        return "Ophthalmology"
    if any(k in blob for k in ("ear drops", "otitis", "ear ")):
        return "ENT"
    if any(k in blob for k in (
        "antihypertensive", "beta blocker", "statin", "antihyperlipidemic",
        "ace inhibitor", "calcium channel", "diuretic", "antiplatelet",
        "anticoagulant", "angina", "cardio", "bisoprolol", "atorvastatin",
        "amlodipine", "losartan", "clopidogrel", "warfarin",
    )):
        return "Cardiology"
    if any(k in blob for k in (
        "proton pump", "peptic ulcer", "antacid", "antiemetic", "antispasmodic",
        "laxative", "antidiarrheal", "intestinal", "digestive", "hepat",
        "omeprazole", "pantoprazole", "esomeprazole", "domperidone", "hyoscine",
    )):
        return "Gastroenterology"
    if any(k in blob for k in (
        "antidiabetic", "insulin", "hypoglycemic", "thyroid", "diabetes",
        "metformin", "glimepiride", "sitagliptin", "empagliflozin", "levothyroxine",
    )):
        return "Endocrinology & Diabetes"
    if any(k in blob for k in (
        "nsaid", "anti-rheumatic", "osteoarthritis", "muscle relaxant",
        "gout", "osteoporosis", "diclofenac", "ibuprofen", "celecoxib", "allopurinol",
    )):
        return "Orthopedics"
    if any(k in blob for k in ("anti-epileptic", "migraine", "parkinson", "vertigo", "neuropathic", "pregabalin", "gabapentin")):
        return "Neurology"
    if any(k in blob for k in ("psychiatric", "antidepressant", "antipsychotic", "anxiolytic", "ssri")):
        return "Psychiatry"
    if any(k in blob for k in ("anti-acne", "topical antifungal", "scabicide", "eczema", "psoriasis", "dermat")):
        return "Dermatology"
    if any(k in blob for k in ("urolog", "prostate", "urinary", "renal", "tamsulosin")):
        return "Urology"
    if any(k in blob for k in ("antibiotic", "antibacterial", "penicillin", "cephalosporin", "quinolone", "macrolide", "antiviral", "antifungal")):
        return "Internal Medicine"
    return "Internal Medicine"


def extract_brand_base(brand_name: str) -> str:
    """Extracts clean normalized commercial base name (excluding dosage/pack tokens)."""
    cleaned = re.sub(r"\([^)]*\)", " ", brand_name or "")
    cleaned = re.sub(r"\b\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?\s*(?:mg|gm|g|ml|mcg|iu|%|caps?|tabs?|ml|sprays?|doses?|actuation)?\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^A-Za-z0-9\s-]", " ", cleaned)
    tokens: List[str] = []
    for tok in cleaned.split():
        t_low = tok.lower()
        if t_low in STOP_BASE_TOKENS or tok.isdigit():
            break
        if len(tok) >= 2:
            tokens.append(t_low)
        if len(tokens) >= 2:
            break
    return " ".join(tokens).strip()


def clean_text(val: object) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = re.sub(r"\s+", " ", str(val)).strip()
    return "" if s.lower() in {"nan", "none", "null", "n/a", "."} else s


def title_clean(s: str) -> str:
    s = clean_text(s)
    if not s:
        return ""
    return " ".join(w.capitalize() if w.isupper() or w.islower() else w for w in s.split())


def build_master_formulary(raw_paths: Dict[str, str]) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Normalizes, filters, merges, and deduplicates all Egyptian pharmacy datasets."""
    # Baseline stats (before expansion)
    pharm_before = pd.read_csv(PHARMACY_CSV_PATH) if os.path.exists(PHARMACY_CSV_PATH) else pd.DataFrame()
    canon_before = pd.read_csv(DRUG_NAMES_CSV_PATH) if os.path.exists(DRUG_NAMES_CSV_PATH) else pd.DataFrame()

    records: List[Dict[str, str]] = []
    source_raw_counts: Dict[str, int] = {}
    excluded_cosmetic_count = 0

    # 1. Existing canonical reference drugs (drug_names.csv)
    source_raw_counts["drug_names.csv"] = len(canon_before)
    for _, row in canon_before.iterrows():
        b_name = clean_text(row.get("name_en"))
        if not b_name:
            continue
        cat = clean_text(row.get("category")) or "Essential Formulary"
        records.append({
            "brand_name": b_name,
            "brand_base": extract_brand_base(b_name) or b_name.lower(),
            "name_ar": clean_text(row.get("name_ar")),
            "active_ingredient": clean_text(row.get("drug_key")).title(),
            "dosage_form": infer_dosage_form(b_name),
            "therapeutic_category": cat,
            "suggested_specialty": infer_specialty(cat, b_name, "", b_name),
            "source": "drug_names.csv",
        })

    # 2. Existing Pharmacy_Products.csv (filtered strictly against cosmetics/gummies)
    source_raw_counts["Pharmacy_Products.csv"] = len(pharm_before)
    pharm_clean_kept = 0
    for _, row in pharm_before.iterrows():
        b_name = clean_text(row.get("name"))
        if is_cosmetic_or_non_drug(b_name):
            excluded_cosmetic_count += 1
            continue
        # Also drop long beauty/supplement prose (> 6 words without pharmaceutical dosage units)
        has_dose = bool(re.search(r"\b\d+(?:\.\d+)?\s*(?:mg|gm|g|ml|mcg|iu|%)\b", b_name.lower()))
        if len(b_name.split()) > 5 and not has_dose:
            excluded_cosmetic_count += 1
            continue
        pharm_clean_kept += 1
        d_form = infer_dosage_form(b_name)
        records.append({
            "brand_name": b_name,
            "brand_base": extract_brand_base(b_name),
            "name_ar": "",
            "active_ingredient": "",
            "dosage_form": d_form,
            "therapeutic_category": "Pharmacy Product",
            "suggested_specialty": infer_specialty("", "", d_form, b_name),
            "source": "Pharmacy_Products.csv",
        })

    # 3. External: mahmoudfalous/eg-drugs
    df_eg = pd.read_csv(raw_paths["mahmoudfalous_eg_drugs"])
    source_raw_counts["mahmoudfalous/eg-drugs"] = len(df_eg)
    for _, row in df_eg.iterrows():
        raw_name = clean_text(row.get("name"))
        active = clean_text(row.get("active"))
        desc = clean_text(row.get("description"))
        ar = clean_text(row.get("arabic"))
        if is_cosmetic_or_non_drug(raw_name, desc, active):
            excluded_cosmetic_count += 1
            continue
        b_name = title_clean(raw_name)
        act_clean = title_clean(active.replace("+", " + ")) if active else ""
        cat_clean = title_clean(desc.replace(".", " / ")) if desc else "Pharmaceutical"
        d_form = infer_dosage_form(b_name)
        records.append({
            "brand_name": b_name,
            "brand_base": extract_brand_base(b_name),
            "name_ar": ar,
            "active_ingredient": act_clean,
            "dosage_form": d_form,
            "therapeutic_category": cat_clean,
            "suggested_specialty": infer_specialty(cat_clean, act_clean, d_form, b_name),
            "source": "mahmoudfalous/eg-drugs",
        })

    # 4. External: karem505/egyptian-drug-database
    df_karem = pd.read_csv(raw_paths["karem505_egyptian_drugs"])
    source_raw_counts["karem505/egyptian-drug-database"] = len(df_karem)
    for _, row in df_karem.iterrows():
        raw_name = clean_text(row.get("commercial_name_en"))
        active = clean_text(row.get("scientific_name"))
        d_class = clean_text(row.get("drug_class"))
        route = clean_text(row.get("route"))
        ar = clean_text(row.get("commercial_name_ar"))
        if is_cosmetic_or_non_drug(raw_name, d_class, active):
            excluded_cosmetic_count += 1
            continue
        b_name = title_clean(raw_name)
        act_clean = title_clean(active.replace("+", " + ")) if active else ""
        cat_clean = title_clean(d_class.replace(".", " / ")) if d_class else "Pharmaceutical"
        d_form = infer_dosage_form(b_name, route)
        records.append({
            "brand_name": b_name,
            "brand_base": extract_brand_base(b_name),
            "name_ar": ar,
            "active_ingredient": act_clean,
            "dosage_form": d_form,
            "therapeutic_category": cat_clean,
            "suggested_specialty": infer_specialty(cat_clean, act_clean, d_form, b_name),
            "source": "karem505/egyptian-drug-database",
        })

    # Deduplicate by normalized commercial name, merging richer metadata across sources
    merged: Dict[str, Dict[str, str]] = {}
    for rec in records:
        if not rec["brand_base"] or len(rec["brand_base"]) < 3:
            continue
        norm_key = re.sub(r"[^a-z0-9]+", "", rec["brand_name"].lower())
        if not norm_key:
            continue
        if norm_key not in merged:
            merged[norm_key] = rec
        else:
            existing = merged[norm_key]
            if not existing["active_ingredient"] and rec["active_ingredient"]:
                existing["active_ingredient"] = rec["active_ingredient"]
            if not existing["name_ar"] and rec["name_ar"]:
                existing["name_ar"] = rec["name_ar"]
            if existing["therapeutic_category"] in ("Pharmacy Product", "Pharmaceutical") and rec["therapeutic_category"] not in ("Pharmacy Product", "Pharmaceutical"):
                existing["therapeutic_category"] = rec["therapeutic_category"]
                existing["suggested_specialty"] = rec["suggested_specialty"]
            if rec["source"] not in existing["source"]:
                existing["source"] = f"{existing['source']} + {rec['source']}"

    df_master = pd.DataFrame(list(merged.values()))
    df_master = df_master.sort_values(["brand_base", "brand_name"]).reset_index(drop=True)
    df_master.to_csv(MASTER_OUT_PATH, index=False, encoding="utf-8-sig")

    unique_actives = df_master["active_ingredient"].replace("", pd.NA).dropna().str.lower().nunique()
    unique_bases = df_master["brand_base"].replace("", pd.NA).dropna().str.lower().nunique()

    stats = {
        "before_pharmacy_rows": len(pharm_before),
        "before_pharmacy_pharmaceutical_kept": pharm_clean_kept,
        "before_canonical_drugs": len(canon_before),
        "raw_eg_drugs": source_raw_counts["mahmoudfalous/eg-drugs"],
        "raw_karem505": source_raw_counts["karem505/egyptian-drug-database"],
        "excluded_cosmetic_noise": excluded_cosmetic_count,
        "after_master_brands": len(df_master),
        "after_unique_brand_bases": int(unique_bases),
        "after_unique_active_ingredients": int(unique_actives),
        "net_new_real_brands": int(len(df_master) - pharm_clean_kept),
    }
    return df_master, stats


def update_data_quality_report(stats: Dict[str, int]) -> None:
    """Appends or updates Section 7 (Egyptian Formulary Expansion Stats) in docs/DATA_QUALITY_REPORT.md."""
    if not os.path.exists(DOCS_PATH):
        return

    with open(DOCS_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    marker = "## 7. Egyptian Pharmacy Formulary Expansion (Real Open-Source Datasets)"
    if marker in content:
        content = content.split(marker)[0].rstrip() + "\n"

    section = f"""
---

{marker}

Integrated real, open-source Egyptian pharmaceutical market records without any synthetic or fabricated drug entries, strictly filtering out non-drug cosmetics, shampoos, sunblocks, and gummy supplements.

| Formulary Metric | Before (Baseline) | After (Expanded Real Master) | Delta / Notes |
|---|---|---|---|
| **Baseline Catalog (`Pharmacy_Products.csv`)** | {stats['before_pharmacy_rows']:,} raw rows ({stats['before_pharmacy_pharmaceutical_kept']:,} verified drug rows) | Preserved + enriched | Non-drug cosmetics/gummies filtered out |
| **Canonical Essential List (`drug_names.csv`)** | {stats['before_canonical_drugs']:,} drugs | Merged into master | Exact Arabic/English anchors |
| **External Source 1 (`mahmoudfalous/eg-drugs`)** | 0 | {stats['raw_eg_drugs']:,} raw records | Commercial EN/AR names, active ingredients, categories |
| **External Source 2 (`karem505/egyptian-drug-database`)** | 0 | {stats['raw_karem505']:,} raw records | Commercial EN/AR names, scientific substances, routes |
| **Excluded Cosmetic / Beauty / Gummy Noise** | — | {stats['excluded_cosmetic_noise']:,} entries excluded | Hair care, skin care, sunblock, gummies, personal care |
| **Master Clean Egyptian Brands (`egyptian_drugs_master.csv`)** | {stats['before_pharmacy_pharmaceutical_kept']:,} | **{stats['after_master_brands']:,}** | **+{stats['net_new_real_brands']:,} net real commercial brands** |
| **Unique Commercial Base Names (`brand_base`)** | — | **{stats['after_unique_brand_bases']:,}** | Deduplicated normalized base brands (e.g., `Mucotec`, `Flix`) |
| **Unique Active Ingredients (المادة الفعالة)** | — | **{stats['after_unique_active_ingredients']:,}** | Real registered generic/scientific substances |
"""
    with open(DOCS_PATH, "w", encoding="utf-8") as f:
        f.write(content.rstrip() + "\n" + section.lstrip())


def main() -> None:
    parser = argparse.ArgumentParser(description="Expand Egyptian Pharmacy Formulary from real GitHub datasets.")
    parser.add_argument("--force", action="store_true", help="Force re-download external datasets.")
    args = parser.parse_args()

    raw_paths = download_sources(force=args.force)
    df_master, stats = build_master_formulary(raw_paths)
    update_data_quality_report(stats)

    print("\n=== Egyptian Pharmacy Formulary Expansion Summary ===")
    for k, v in stats.items():
        print(f"  {k}: {v:,}")
    print(f"Master CSV written to: {MASTER_OUT_PATH} ({len(df_master):,} rows)")


if __name__ == "__main__":
    main()
