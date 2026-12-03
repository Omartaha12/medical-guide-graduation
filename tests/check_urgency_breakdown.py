import os
import sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from extract_symptoms import SymptomExtractor
from urgency_engine import UrgencyEngine

ext = SymptomExtractor()
eng = UrgencyEngine()
df = pd.read_csv(os.path.join(ROOT, "tests", "urgency_cases.csv"))

b_count = 0
c_count = 0
a_count = 0

print("="*80)
for i, r in df.iterrows():
    res = ext.extract(r['text'])
    urg = eng.evaluate_urgency(r['text'], '', 'Low', res['symptoms'], res['is_pediatric'])
    has_rf = len(urg['red_flags_detected']) > 0
    max_w = urg['max_symptom_weight']
    
    tier_caught = []
    if has_rf:
        tier_caught.append("Tier B (Red Flag)")
        b_count += 1
    if max_w >= 5:
        tier_caught.append(f"Tier C (Max W={max_w})")
        c_count += 1
    if urg['pediatric_escalated']:
        tier_caught.append("Tier D (Pediatric)")

    print(f"{i+1:2d}. [{r['expected_urgency']:9s} -> {urg['final_urgency']:9s}] Cat: {r['category'][:25]:25s} | Tiers: {', '.join(tier_caught)} | Syms: {res['symptoms']}")

print("="*80)
print(f"Total red flags (Tier B) triggered: {b_count}")
print(f"Total Tier C (Max weight >= 5): {c_count}")
