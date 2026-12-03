"""
tests/run_urgency_tests.py  -  Automated Urgency Benchmark Runner
===================================================================
Runs the UrgencyEngine against:
  1. tests/urgency_cases.csv (standard benchmark)
  2. tests/urgency_cases_human.csv (user-provided test cases if any exist)

Prints:
  - Expected vs Actual for all cases
  - Emergency RECALL (Target: 100%)
  - Under-triage count (Emergency expected but downgraded to Normal/Important)
  - False alarm count
"""

import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from extract_symptoms import SymptomExtractor
from urgency_engine import UrgencyEngine

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


def run_benchmark_on_file(csv_path: str):
    if not os.path.exists(csv_path):
        print(f"File not found: {csv_path}")
        return

    df = pd.read_csv(csv_path)
    if len(df) == 0:
        print(f"[{os.path.basename(csv_path)}] is empty. Skipping.")
        return

    extractor = SymptomExtractor()
    engine = UrgencyEngine()

    rows = []
    emergency_expected = 0
    emergency_hits = 0
    under_triage_count = 0
    false_alarms = 0

    rank = {"Normal": 1, "Important": 2, "Emergency": 3}

    for idx, row in df.iterrows():
        text = str(row["text"]).strip()
        expected = str(row["expected_urgency"]).strip()
        cat = str(row.get("category", "General"))

        ext_res = extractor.extract(text)
        syms = ext_res["symptoms"]
        is_ped = ext_res["is_pediatric"]

        # If model has not predicted yet, use 'Unknown' disease with Low confidence
        urg_res = engine.evaluate_urgency(text, "", "Low", syms, is_ped)
        actual = urg_res["final_urgency"]

        is_emerg_exp = (expected == "Emergency")
        is_emerg_act = (actual == "Emergency")

        if is_emerg_exp:
            emergency_expected += 1
            if is_emerg_act:
                emergency_hits += 1
            else:
                under_triage_count += 1
        elif is_emerg_act and not is_emerg_exp:
            false_alarms += 1

        # Check pass status:
        # For Emergency: exact match.
        # For Important: actual must be >= Important (per prompt: 'right answer is at least Important')
        if expected == "Emergency":
            passed = (actual == "Emergency")
        elif expected == "Important":
            passed = (rank.get(actual, 1) >= rank["Important"])
        else:
            passed = (actual == expected)

        rows.append({
            "Category": cat,
            "Input Text": text[:40] + ("..." if len(text) > 40 else ""),
            "Expected": expected,
            "Actual": actual,
            "Status": "PASS" if passed else "FAIL"
        })

    df_out = pd.DataFrame(rows)
    print("=" * 80)
    print(f"  BENCHMARK REPORT: {os.path.basename(csv_path)} ({len(df)} Cases)")
    print("=" * 80)
    print(df_out.to_string(index=False))

    recall = (emergency_hits / emergency_expected * 100) if emergency_expected > 0 else 100.0
    print("\n" + "-" * 50)
    print(f"Total Cases Evaluated   : {len(df)}")
    print(f"Emergency Expected      : {emergency_expected}")
    print(f"Emergency Correct (Hits): {emergency_hits}")
    print(f"EMERGENCY RECALL        : {recall:.1f}%")
    print(f"UNDER-TRIAGE COUNT      : {under_triage_count} (Emergency missed)")
    print(f"FALSE ALARMS (Emergency): {false_alarms}")
    print("-" * 50 + "\n")


def main():
    std_path = os.path.join(ROOT, "tests", "urgency_cases.csv")
    human_path = os.path.join(ROOT, "tests", "urgency_cases_human.csv")

    run_benchmark_on_file(std_path)
    run_benchmark_on_file(human_path)


if __name__ == "__main__":
    main()
