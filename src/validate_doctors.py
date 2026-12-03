"""
src/validate_doctors.py  -  Validation Tool for Tanta Doctor CSV Data
====================================================================
Designed for students & teammates to easily verify crowdsourced doctor data:
  1. Checks required columns and missing values.
  2. Validates specialty against data/templates/allowed_specialties.csv.
  3. Detects duplicate names and duplicate phone numbers.
  4. Validates that ratings are between 0.0 and 5.0.
  5. Prints a specialty distribution breakdown (highlights missing specialties).

Usage:
  python src/validate_doctors.py                                 # Checks data/processed/doctors_clean.csv
  python src/validate_doctors.py data/templates/doctors_template.csv # Checks a new template file
"""

import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED_SPECIALTIES_PATH = os.path.join(ROOT, "data", "templates", "allowed_specialties.csv")
DEFAULT_DOCTORS_PATH = os.path.join(ROOT, "data", "processed", "doctors_clean.csv")

REQUIRED_COLUMNS = ["name", "specialty", "hospital_or_clinic", "phone"]
OPTIONAL_COLUMNS = ["address", "city", "rating", "source_url", "is_sample", "verified_by", "date_collected"]


def validate_doctors_csv(csv_path: str) -> bool:
    print("\n" + "=" * 75)
    print(f"🔍 DOCTOR DATA VALIDATOR: {os.path.basename(csv_path)}")
    print("=" * 75)

    if not os.path.exists(csv_path):
        print(f"❌ Error: File not found at '{csv_path}'")
        return False

    if not os.path.exists(ALLOWED_SPECIALTIES_PATH):
        print(f"❌ Error: Allowed specialties file missing at '{ALLOWED_SPECIALTIES_PATH}'")
        return False

    # 1. Load allowed specialties
    df_allowed = pd.read_csv(ALLOWED_SPECIALTIES_PATH)
    allowed_specialties = set(df_allowed["specialty"].str.strip().str.lower())
    specialty_name_map = dict(zip(df_allowed["specialty"].str.strip().str.lower(), df_allowed["specialty"].str.strip()))

    # 2. Load Doctors CSV
    try:
        df = pd.read_csv(csv_path, dtype={"phone": str})
    except Exception as e:
        print(f"❌ Error reading CSV file: {e}")
        return False

    errors = []
    warnings = []

    # 3. Check Required Columns
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns in CSV header: {missing_cols}")
        print("\n❌ Header validation failed!")
        for err in errors:
            print(f"   * {err}")
        return False

    print(f"📄 Loaded {len(df)} doctor records successfully.")

    # Track duplicates
    seen_names = {}
    seen_phones = {}

    # Track specialties distribution
    specialty_counts = {s: 0 for s in df_allowed["specialty"].str.strip()}

    # 4. Row by Row Inspection
    for idx, row in df.iterrows():
        row_num = idx + 2  # 1-based indexing + header row

        # A. Check required fields for blanks
        for col in REQUIRED_COLUMNS:
            val = str(row.get(col, "")).strip()
            if not val or val.lower() == "nan":
                errors.append(f"Row {row_num}: Missing required field '{col}'.")

        # B. Check specialty validity
        spec = str(row.get("specialty", "")).strip()
        spec_lower = spec.lower()
        if spec_lower in allowed_specialties:
            canonical_name = specialty_name_map[spec_lower]
            specialty_counts[canonical_name] += 1
        else:
            errors.append(f"Row {row_num}: Invalid specialty '{spec}'. Must match one of {len(allowed_specialties)} allowed specialties.")

        # C. Check rating range
        rating_val = row.get("rating")
        if pd.notna(rating_val):
            try:
                r_float = float(rating_val)
                if not (0.0 <= r_float <= 5.0):
                    errors.append(f"Row {row_num}: Rating '{rating_val}' is out of bounds (must be between 0.0 and 5.0).")
            except ValueError:
                errors.append(f"Row {row_num}: Rating '{rating_val}' is not a valid number.")

        # D. Check duplicates
        doc_name = str(row.get("name", "")).strip().lower()
        hosp = str(row.get("hospital_or_clinic", "")).strip().lower()
        key_name = (doc_name, hosp)
        if doc_name and doc_name != "nan":
            if key_name in seen_names:
                warnings.append(f"Row {row_num}: Duplicate doctor '{row.get('name')}' at hospital '{row.get('hospital_or_clinic')}' (previously seen in Row {seen_names[key_name]}).")
            else:
                seen_names[key_name] = row_num

        phone = str(row.get("phone", "")).strip()
        if phone and phone != "nan" and len(phone) >= 7:
            if phone in seen_phones:
                warnings.append(f"Row {row_num}: Duplicate phone number '{phone}' (same as Row {seen_phones[phone]}).")
            else:
                seen_phones[phone] = row_num

    # 5. Print Specialties Distribution
    print("\n📊 SPECIALTY COVERAGE DISTRIBUTION:")
    print("-" * 65)
    print(f"{'Specialty':<28} | {'Doctor Count':<12} | {'Status'}")
    print("-" * 65)

    zero_coverage = []
    for spec, count in sorted(specialty_counts.items(), key=lambda x: x[0]):
        status_flag = "✅ Good" if count >= 3 else ("⚠️ Low" if count > 0 else "❌ Missing (0)")
        if count == 0:
            zero_coverage.append(spec)
        print(f"{spec:<28} | {count:<12} | {status_flag}")
    print("-" * 65)

    # 6. Sample vs Verified Breakdown
    if "is_sample" in df.columns:
        sample_count = df["is_sample"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()
        verified_count = len(df) - sample_count
        print(f"\n🔍 Data Integrity: {verified_count} Verified Real Doctors | {sample_count} Sample/Demo Placeholders")
    else:
        warnings.append("Column 'is_sample' is missing. Please add it to distinguish sample test rows from verified real doctors.")

    # 7. Print Errors and Warnings
    print("\n" + "=" * 75)
    if warnings:
        print(f"⚠️  WARNINGS FOUND ({len(warnings)}):")
        for w in warnings[:15]:
            print(f"   * {w}")
        if len(warnings) > 15:
            print(f"   ... and {len(warnings) - 15} more warnings.")

    if errors:
        print(f"\n❌ ERRORS FOUND ({len(errors)}):")
        for e in errors[:20]:
            print(f"   * {e}")
        if len(errors) > 20:
            print(f"   ... and {len(errors) - 20} more errors.")
        print("\n❌ VALIDATION RESULT: FAILED (Please fix errors above)")
        print("=" * 75 + "\n")
        return False
    else:
        print("\n✅ VALIDATION RESULT: PASSED (All required fields and specialties valid!)")
        if zero_coverage:
            print(f"💡 Suggestion: Collect real doctors for missing specialties: {', '.join(zero_coverage[:5])}")
        print("=" * 75 + "\n")
        return True


if __name__ == "__main__":
    if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    target_csv = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DOCTORS_PATH
    success = validate_doctors_csv(target_csv)
    sys.exit(0 if success else 1)
