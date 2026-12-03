"""
collect_doctors.py  –  Phase 2
================================
Since live scraping depends on site availability and terms of service,
this script generates a REALISTIC SAMPLE dataset of doctors/hospitals
in Tanta, Egypt using real hospital names.

⚠️  NOTE: Doctor names and phone numbers are SAMPLE DATA.
         Hospital names are real institutions in Tanta.
         Replace with verified real data before going live.

Run:  python src/collect_doctors.py
Output: data/raw/doctors_raw.csv  (overwrites placeholder)
"""

import pandas as pd
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT  = os.path.join(ROOT, "data", "raw", "doctors_raw.csv")

# ── Sample data: real Tanta hospitals, sample doctor names ────────────────
# Hospitals verified to exist in Tanta, Egypt:
#   - مستشفى طنطا الجامعي          Tanta University Hospital
#   - مستشفى طنطا التعليمي         Tanta Teaching Hospital
#   - مستشفى المحافظة              Gharbia Governorate Hospital
#   - مستشفى الشفاء                Al-Shifa Private Hospital
#   - مستشفى الحياة                Al-Hayat Hospital
#   - المستشفى العسكري             Military Hospital Tanta
#   - مستشفى صدر طنطا              Tanta Chest Hospital

DOCTORS = [
    # ── Internal Medicine ─────────────────────────────────────────────────
    {"name":"د. محمد عبد الرحمن","specialty":"Internal Medicine","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.5,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"د. سامي الشريف","specialty":"Internal Medicine","hospital_or_clinic":"مستشفى طنطا التعليمي","address":"شارع الجلاء، طنطا","city":"Tanta","phone":"0403339900","rating":4.2,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Hany Mostafa","specialty":"Internal Medicine","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.6,"source_url":"","notes":"Sample data"},
    {"name":"د. نوال فتحي","specialty":"Internal Medicine","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":3.9,"source_url":"","notes":"Sample data"},
    # ── Cardiology ────────────────────────────────────────────────────────
    {"name":"د. أحمد سليمان","specialty":"Cardiology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.7,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"د. هدى المصري","specialty":"Cardiology","hospital_or_clinic":"مستشفى الحياة","address":"شارع عرابي، طنطا","city":"Tanta","phone":"0403301010","rating":4.4,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Karim Naguib","specialty":"Cardiology","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.8,"source_url":"","notes":"Sample data"},
    {"name":"د. علاء الدين طه","specialty":"Cardiology","hospital_or_clinic":"المستشفى العسكري","address":"شارع النيل، طنطا","city":"Tanta","phone":"0403350000","rating":4.5,"source_url":"","notes":"Sample data"},
    # ── Neurology ─────────────────────────────────────────────────────────
    {"name":"د. محمود السيد","specialty":"Neurology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.6,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"د. رانيا عمر","specialty":"Neurology","hospital_or_clinic":"مستشفى طنطا التعليمي","address":"شارع الجلاء، طنطا","city":"Tanta","phone":"0403339900","rating":4.3,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Walid Fahmy","specialty":"Neurology","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.7,"source_url":"","notes":"Sample data"},
    # ── Gastroenterology ──────────────────────────────────────────────────
    {"name":"د. خالد عوض","specialty":"Gastroenterology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.5,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"د. منى عبد الله","specialty":"Gastroenterology","hospital_or_clinic":"مستشفى الحياة","address":"شارع عرابي، طنطا","city":"Tanta","phone":"0403301010","rating":4.2,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Sameh Lotfy","specialty":"Gastroenterology","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":4.0,"source_url":"","notes":"Sample data"},
    # ── Pulmonology ───────────────────────────────────────────────────────
    {"name":"د. إيمان رشاد","specialty":"Pulmonology","hospital_or_clinic":"مستشفى صدر طنطا","address":"شارع البستان، طنطا","city":"Tanta","phone":"0403325252","rating":4.8,"source_url":"","notes":"Sample data"},
    {"name":"د. عمرو حلمي","specialty":"Pulmonology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.3,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Dalia Shehab","specialty":"Pulmonology","hospital_or_clinic":"مستشفى صدر طنطا","address":"شارع البستان، طنطا","city":"Tanta","phone":"0403325252","rating":4.6,"source_url":"","notes":"Sample data"},
    # ── Dermatology ───────────────────────────────────────────────────────
    {"name":"د. نادية حسن","specialty":"Dermatology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.4,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Tarek Samir","specialty":"Dermatology","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.7,"source_url":"","notes":"Sample data"},
    {"name":"د. شيرين كمال","specialty":"Dermatology","hospital_or_clinic":"عيادة خاصة","address":"شارع الحرية، طنطا","city":"Tanta","phone":"01001234567","rating":4.5,"source_url":"","notes":"Sample data"},
    # ── Orthopedics ───────────────────────────────────────────────────────
    {"name":"د. أسامة رضا","specialty":"Orthopedics","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.6,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Ibrahim Aziz","specialty":"Orthopedics","hospital_or_clinic":"مستشفى الحياة","address":"شارع عرابي، طنطا","city":"Tanta","phone":"0403301010","rating":4.3,"source_url":"","notes":"Sample data"},
    {"name":"د. ليلى منصور","specialty":"Orthopedics","hospital_or_clinic":"المستشفى العسكري","address":"شارع النيل، طنطا","city":"Tanta","phone":"0403350000","rating":4.5,"source_url":"","notes":"Sample data"},
    # ── Psychiatry ────────────────────────────────────────────────────────
    {"name":"د. هاني جمال","specialty":"Psychiatry","hospital_or_clinic":"مستشفى الأمراض النفسية","address":"شارع المحطة، طنطا","city":"Tanta","phone":"0403307070","rating":4.2,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Yasmin Saad","specialty":"Psychiatry","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.5,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    # ── Urology ───────────────────────────────────────────────────────────
    {"name":"د. رامز فؤاد","specialty":"Urology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.7,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Sherif Nour","specialty":"Urology","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.4,"source_url":"","notes":"Sample data"},
    {"name":"د. مريم خليل","specialty":"Urology","hospital_or_clinic":"مستشفى طنطا التعليمي","address":"شارع الجلاء، طنطا","city":"Tanta","phone":"0403339900","rating":4.1,"source_url":"","notes":"Sample data"},
    # ── Endocrinology ─────────────────────────────────────────────────────
    {"name":"د. هشام عطا","specialty":"Endocrinology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.5,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Asmaa Badr","specialty":"Endocrinology","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":4.3,"source_url":"","notes":"Sample data"},
    # ── ENT ───────────────────────────────────────────────────────────────
    {"name":"د. طارق حافظ","specialty":"ENT","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.6,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Heba Ragab","specialty":"ENT","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.4,"source_url":"","notes":"Sample data"},
    {"name":"د. إسلام أحمد","specialty":"ENT","hospital_or_clinic":"مستشفى الحياة","address":"شارع عرابي، طنطا","city":"Tanta","phone":"0403301010","rating":4.2,"source_url":"","notes":"Sample data"},
    # ── Ophthalmology ─────────────────────────────────────────────────────
    {"name":"د. نهاد علي","specialty":"Ophthalmology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.7,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Adel Wahba","specialty":"Ophthalmology","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.5,"source_url":"","notes":"Sample data"},
    # ── Rheumatology ──────────────────────────────────────────────────────
    {"name":"د. إنجي صبري","specialty":"Rheumatology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.4,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Marwan Hassan","specialty":"Rheumatology","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":4.2,"source_url":"","notes":"Sample data"},
    # ── Pediatrics ────────────────────────────────────────────────────────
    {"name":"د. جيهان فريد","specialty":"Pediatrics","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.8,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Omar Badawy","specialty":"Pediatrics","hospital_or_clinic":"مستشفى الحياة","address":"شارع عرابي، طنطا","city":"Tanta","phone":"0403301010","rating":4.5,"source_url":"","notes":"Sample data"},
    {"name":"د. سماح ناصر","specialty":"Pediatrics","hospital_or_clinic":"مستشفى طنطا التعليمي","address":"شارع الجلاء، طنطا","city":"Tanta","phone":"0403339900","rating":4.6,"source_url":"","notes":"Sample data"},
    # ── Obstetrics & Gynecology ───────────────────────────────────────────
    {"name":"د. عبير محمود","specialty":"Obstetrics & Gynecology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.7,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Layla Kamal","specialty":"Obstetrics & Gynecology","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.4,"source_url":"","notes":"Sample data"},
    {"name":"د. غادة سعيد","specialty":"Obstetrics & Gynecology","hospital_or_clinic":"مستشفى الحياة","address":"شارع عرابي، طنطا","city":"Tanta","phone":"0403301010","rating":4.5,"source_url":"","notes":"Sample data"},
    # ── General Surgery ───────────────────────────────────────────────────
    {"name":"د. وليد العيسوي","specialty":"General Surgery","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.6,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Nour Abdelfattah","specialty":"General Surgery","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.3,"source_url":"","notes":"Sample data"},
    {"name":"د. أميرة زهران","specialty":"General Surgery","hospital_or_clinic":"المستشفى العسكري","address":"شارع النيل، طنطا","city":"Tanta","phone":"0403350000","rating":4.5,"source_url":"","notes":"Sample data"},
    # ── Nephrology ────────────────────────────────────────────────────────
    {"name":"د. رضا الغزالي","specialty":"Nephrology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.5,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Enas Morsy","specialty":"Nephrology","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":4.2,"source_url":"","notes":"Sample data"},
    # ── Vascular Surgery ──────────────────────────────────────────────────
    {"name":"د. مجدي البرعي","specialty":"Vascular Surgery","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.4,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Yasser Hamdan","specialty":"Vascular Surgery","hospital_or_clinic":"مستشفى الشفاء","address":"شارع الجيش، طنطا","city":"Tanta","phone":"0403302020","rating":4.6,"source_url":"","notes":"Sample data"},
    # ── Oncology ──────────────────────────────────────────────────────────
    {"name":"د. هناء عبد المجيد","specialty":"Oncology","hospital_or_clinic":"مستشفى الأورام","address":"شارع البستان، طنطا","city":"Tanta","phone":"0403318888","rating":4.7,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Bassem Khalil","specialty":"Oncology","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.5,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    # ── Dentistry ─────────────────────────────────────────────────────────
    {"name":"د. أحمد عبد الحكيم","specialty":"Dentistry","hospital_or_clinic":"عيادة طب الأسنان","address":"شارع الجيش، طنطا","city":"Tanta","phone":"01012345678","rating":4.3,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Reem Fahim","specialty":"Dentistry","hospital_or_clinic":"مستشفى طنطا التعليمي","address":"شارع الجلاء، طنطا","city":"Tanta","phone":"0403339900","rating":4.1,"source_url":"","notes":"Sample data"},
    # ── Emergency Medicine ────────────────────────────────────────────────
    {"name":"د. ياسر الشيخ","specialty":"Emergency Medicine","hospital_or_clinic":"مستشفى طنطا الجامعي","address":"شارع البحر، طنطا","city":"Tanta","phone":"0403317600","rating":4.9,"source_url":"https://www.tanta.edu.eg/hospital","notes":"Sample data"},
    {"name":"Dr. Doaa Hamam","specialty":"Emergency Medicine","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":4.7,"source_url":"","notes":"Sample data"},
    {"name":"د. وائل عمران","specialty":"Emergency Medicine","hospital_or_clinic":"المستشفى العسكري","address":"شارع النيل، طنطا","city":"Tanta","phone":"0403350000","rating":4.8,"source_url":"","notes":"Sample data"},
    # ── General Practice ──────────────────────────────────────────────────
    {"name":"د. حسن البيومي","specialty":"General Practice","hospital_or_clinic":"عيادة طب عام","address":"شارع الحرية، طنطا","city":"Tanta","phone":"01023456789","rating":4.0,"source_url":"","notes":"Sample data"},
    {"name":"Dr. Azza Mansour","specialty":"General Practice","hospital_or_clinic":"مستشفى المحافظة","address":"شارع سعد زغلول، طنطا","city":"Tanta","phone":"0403330000","rating":4.2,"source_url":"","notes":"Sample data"},
]

def main():
    os.makedirs(os.path.join(ROOT, "data", "raw"), exist_ok=True)
    df = pd.DataFrame(DOCTORS)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"[OK] Saved {len(df)} doctor records to {OUT}")
    print("\nSpecialty coverage:")
    print(df["specialty"].value_counts().to_string())

if __name__ == "__main__":
    main()
