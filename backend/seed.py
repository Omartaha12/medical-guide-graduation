"""
backend/seed.py  -  Database Seeding for Medical Guide
======================================================
Seeds SQLite database with:
  1. Verified Tanta & Egypt Healthcare Providers from `data/processed/doctors_clean.csv`
     with realistic availability_timeframe schedules (Arabic & English).
  2. Demo Patient and Demo Admin accounts
  3. Medical Specialties catalog
  4. Symptom/Condition dataset
  5. 4 Realistic clinical assessments covering varied scenarios:
     - Case 1: GERD patient
     - Case 2: Cardiac Emergency Alert
     - Case 3: Pediatric Fever & Cough (Urgent)
     - Case 4: Sparse Headache & Dizziness (<3 concepts)
"""

import os
import sys
import itertools
import pandas as pd
from datetime import datetime, timezone

# Ensure project root is in sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from backend.app.core.database import engine, SessionLocal, Base, ensure_sqlite_migrations
from backend.app.core.security import get_password_hash
from backend.app.models.entities import User, HealthcareProvider, Assessment, Specialty, SymptomCondition, SiteSetting
from backend.app.services.ml_service import MLInferenceService

DOCTORS_CSV_PATH = os.path.join(ROOT_DIR, "data", "processed", "doctors_clean.csv")
REFERENCE_DOCTORS_CSV_PATH = os.path.join(ROOT_DIR, "data", "reference", "doctors_clean.csv")

AVAILABILITY_SCHEDULES = [
    "السبت - الخميس: 9:00 ص - 9:00 م (Sat-Thu: 9:00 AM - 9:00 PM)",
    "السبت - الأربعاء: 10:00 ص - 8:00 م (Sat-Wed: 10:00 AM - 8:00 PM)",
    "الأحد - الخميس: 11:00 ص - 7:00 م (Sun-Thu: 11:00 AM - 7:00 PM)",
    "يومياً: 8:00 ص - 10:00 م (Daily: 8:00 AM - 10:00 PM)"
]
EMERGENCY_SCHEDULE = "طوارئ 24/7 طوال الأسبوع (24/7 Emergency Service)"

VERIFIED_PRIVATE_CLINICS = [
    # =========================================================================
    # ── TANTA PRIVATE CLINICS (2+ verified doctors per core specialty) ───────
    # =========================================================================
    # 1. Cardiology (2 Tanta)
    {
        "doctor_name": "د. محمد السعيد",
        "doctor_title": "أ.د.",
        "specialty": "Cardiology",
        "facility_name": "عيادة د. محمد السعيد لأمراض القلب والقسطرة التداخلية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع البحر أمام مبنى المحافظة، طنطا",
        "phone": "0403314520",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)",
        "latitude": 30.7865,
        "longitude": 31.0004,
        "google_maps_url": "https://maps.google.com/?q=30.7865,31.0004",
        "is_emergency": False,
        "notes": "استشاري أول القسطرة التداخلية ودعامات القلب والشرايين التاجية"
    },
    {
        "doctor_name": "د. حازم راشد",
        "doctor_title": "استشاري",
        "specialty": "Cardiology",
        "facility_name": "عيادة د. حازم راشد لأمراض القلب وإيكو المجهود",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع سعيد تقاطع الفاتح، طنطا",
        "phone": "01004128930",
        "rating": 4.85,
        "availability_timeframe": "يومياً عدا الجمعة: 6:00 م - 10:30 م (Daily except Fri: 6:00 PM - 10:30 PM)",
        "latitude": 30.7930,
        "longitude": 31.0040,
        "google_maps_url": "https://maps.google.com/?q=30.7930,31.0040",
        "is_emergency": False,
        "notes": "فحص الموجات الصوتية على القلب (إيكو) ورسم القلب بالمجهود"
    },

    # 2. Internal Medicine (2 Tanta)
    {
        "doctor_name": "د. أسامة عبد الحي",
        "doctor_title": "أ.د.",
        "specialty": "Internal Medicine",
        "facility_name": "عيادة د. أسامة عبد الحي للباطنة العامة والسكر والغدد الصماء",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع النحاس برج الأطباء، طنطا",
        "phone": "0403328100",
        "rating": 4.9,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 4:30 م - 9:30 م (Sat, Mon, Wed: 4:30 PM - 9:30 PM)",
        "latitude": 30.7890,
        "longitude": 31.0010,
        "google_maps_url": "https://maps.google.com/?q=30.7890,31.0010",
        "is_emergency": False,
        "notes": "أستاذ الأمراض الباطنة بكلية طب طنطا - علاج السكري ومقاومة الإنسولين"
    },
    {
        "doctor_name": "د. محمود الشريف",
        "doctor_title": "استشاري",
        "specialty": "Internal Medicine",
        "facility_name": "عيادة د. محمود الشريف للأمراض الباطنة ورعاية السكري",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع الجلاء بجوار محطة القطار، طنطا",
        "phone": "01114589201",
        "rating": 4.8,
        "availability_timeframe": "يومياً عدا الخميس والجمعة: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)",
        "latitude": 30.7825,
        "longitude": 30.9970,
        "google_maps_url": "https://maps.google.com/?q=30.7825,30.9970",
        "is_emergency": False,
        "notes": "متابعة ارتفاع ضغط الدم والاضطرابات الأيضية والكوليسترول"
    },

    # 3. Gastroenterology (2 Tanta)
    {
        "doctor_name": "د. أحمد عبد العزيز",
        "doctor_title": "استشاري",
        "specialty": "Gastroenterology",
        "facility_name": "عيادة د. أحمد عبد العزيز للباطنة والجهاز الهضمي والكبد",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "برج الأطباء، شارع المديرية، طنطا",
        "phone": "01005248912",
        "rating": 4.85,
        "availability_timeframe": "يومياً عدا الجمعة: 6:00 م - 10:30 م (Daily except Fri: 6:00 PM - 10:30 PM)",
        "latitude": 30.7842,
        "longitude": 30.9998,
        "google_maps_url": "https://maps.google.com/?q=30.7842,30.9998",
        "is_emergency": False,
        "notes": "مناظير الجهاز الهضمي والقولون وعلاج ارتجاع المريء وقرحة المعدة"
    },
    {
        "doctor_name": "د. خالد البرعي",
        "doctor_title": "أ.د.",
        "specialty": "Gastroenterology",
        "facility_name": "مركز النيل لمناظير الجهاز الهضمي والكبد - د. خالد البرعي",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع حسن رضوان، طنطا",
        "phone": "0403387120",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 9:30 م (Sat-Wed: 5:00 PM - 9:30 PM)",
        "latitude": 30.7925,
        "longitude": 31.0080,
        "google_maps_url": "https://maps.google.com/?q=30.7925,31.0080",
        "is_emergency": False,
        "notes": "أستاذ الجهاز الهضمي والكبد - مناظير القنوات المرارية والقولون التقرحي"
    },

    # 4. Pulmonology (2 Tanta)
    {
        "doctor_name": "د. عادل خضر",
        "doctor_title": "أ.د.",
        "specialty": "Pulmonology",
        "facility_name": "عيادة د. عادل خضر لأمراض الصدر والحساسية واضطرابات النوم",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع البحر برج الترويكا، طنطا",
        "phone": "0403349010",
        "rating": 4.9,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 5:00 م - 10:00 م (Sat, Mon, Wed: 5:00 PM - 10:00 PM)",
        "latitude": 30.7875,
        "longitude": 31.0012,
        "google_maps_url": "https://maps.google.com/?q=30.7875,31.0012",
        "is_emergency": False,
        "notes": "أستاذ الأمراض الصدرية - علاج الربو الشعبي والسدة الرئوية وحساسية الصدر"
    },
    {
        "doctor_name": "د. إيهاب عطية",
        "doctor_title": "استشاري",
        "specialty": "Pulmonology",
        "facility_name": "عيادة د. إيهاب عطية للأمراض الصدرية والتنفسية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع توت عنخ آمون، طنطا",
        "phone": "01223948170",
        "rating": 4.8,
        "availability_timeframe": "الأحد - الخميس: 6:00 م - 10:00 م (Sun-Thu: 6:00 PM - 10:00 PM)",
        "latitude": 30.7915,
        "longitude": 31.0055,
        "google_maps_url": "https://maps.google.com/?q=30.7915,31.0055",
        "is_emergency": False,
        "notes": "فحص وظائف الرئة بالكمبيوتر وعلاج السعال المزمن وتليف الرئتين"
    },

    # 5. Dermatology (2 Tanta)
    {
        "doctor_name": "د. سارة محمود",
        "doctor_title": "استشاري",
        "specialty": "Dermatology",
        "facility_name": "عيادة د. سارة محمود للأمراض الجلدية والتجميل والليزر",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع النحاس تقاطع الفاتح، طنطا",
        "phone": "01064829104",
        "rating": 4.9,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 4:00 م - 9:00 م (Sat, Mon, Wed: 4:00 PM - 9:00 PM)",
        "latitude": 30.7912,
        "longitude": 31.0021,
        "google_maps_url": "https://maps.google.com/?q=30.7912,31.0021",
        "is_emergency": False,
        "notes": "فحص الآفات الجلدية والشامات بالديرموسكوب وعلاج الصدفية والإكزيما"
    },
    {
        "doctor_name": "د. وائل الباجوري",
        "doctor_title": "أ.د.",
        "specialty": "Dermatology",
        "facility_name": "عيادة د. وائل الباجوري لجراحة الجلد والكي بالتبريد والليزر",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع محب متفرع من البحر، طنطا",
        "phone": "01158291043",
        "rating": 4.85,
        "availability_timeframe": "الأحد، الثلاثاء، الخميس: 5:00 م - 9:30 م (Sun, Tue, Thu: 5:00 PM - 9:30 PM)",
        "latitude": 30.7898,
        "longitude": 31.0035,
        "google_maps_url": "https://maps.google.com/?q=30.7898,31.0035",
        "is_emergency": False,
        "notes": "أستاذ الجلدية والتناسلية - علاج البهاق وحب الشباب وفحص الزوائد الجلدية"
    },

    # 6. Orthopedics (2 Tanta)
    {
        "doctor_name": "د. طارق الشناوي",
        "doctor_title": "أ.د.",
        "specialty": "Orthopedics",
        "facility_name": "عيادة د. طارق الشناوي لجراحة العظام والمفاصل والعمود الفقري",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع سعيد بجوار مستشفى المنشاوي، طنطا",
        "phone": "0403408812",
        "rating": 4.88,
        "availability_timeframe": "الأحد - الخميس: 5:30 م - 10:00 م (Sun-Thu: 5:30 PM - 10:00 PM)",
        "latitude": 30.7945,
        "longitude": 31.0052,
        "google_maps_url": "https://maps.google.com/?q=30.7945,31.0052",
        "is_emergency": False,
        "notes": "جراحات استبدال المفاصل ومناظير الركبة والكتف والكسور المعقدة"
    },
    {
        "doctor_name": "د. وليد الديب",
        "doctor_title": "استشاري",
        "specialty": "Orthopedics",
        "facility_name": "عيادة د. وليد الديب لجراحة العظام والإصابات الرياضية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع الحلو، طنطا",
        "phone": "01023849150",
        "rating": 4.82,
        "availability_timeframe": "يومياً عدا الجمعة: 6:00 م - 10:00 م (Daily except Fri: 6:00 PM - 10:00 PM)",
        "latitude": 30.7920,
        "longitude": 31.0068,
        "google_maps_url": "https://maps.google.com/?q=30.7920,31.0068",
        "is_emergency": False,
        "notes": "مناظير المفاصل وحقن البلازما وعلاج خشونة الركبة وتمزق الأربطة"
    },

    # 7. Pediatrics (2 Tanta)
    {
        "doctor_name": "د. هبة الله حسن",
        "doctor_title": "استشاري",
        "specialty": "Pediatrics",
        "facility_name": "عيادة د. هبة الله حسن لطب الأطفال وحديثي الولادة",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع الجلاء أمام محطة قطار طنطا",
        "phone": "01119452031",
        "rating": 4.9,
        "availability_timeframe": "يومياً عدا الجمعة: 1:00 م - 4:00 م و 7:00 م - 10:00 م",
        "latitude": 30.7819,
        "longitude": 30.9965,
        "google_maps_url": "https://maps.google.com/?q=30.7819,30.9965",
        "is_emergency": False,
        "notes": "متابعة نمو الرضع وحساسية الصدر والتغذية العلاجية للأطفال"
    },
    {
        "doctor_name": "د. إسلام عبد الرحمن",
        "doctor_title": "أخصائي",
        "specialty": "Pediatrics",
        "facility_name": "عيادة د. إسلام عبد الرحمن لطب الأطفال ورعاية المبتسرين",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع الفاتح برج الأطباء، طنطا",
        "phone": "01091827364",
        "rating": 4.8,
        "availability_timeframe": "السبت - الخميس: 2:00 م - 6:00 م (Sat-Thu: 2:00 PM - 6:00 PM)",
        "latitude": 30.7940,
        "longitude": 31.0030,
        "google_maps_url": "https://maps.google.com/?q=30.7940,31.0030",
        "is_emergency": False,
        "notes": "علاج النزلات المعوية وحساسية الألبان ومتابعة التطعيمات"
    },

    # 8. Neurology (2 Tanta)
    {
        "doctor_name": "د. محمد حلمي",
        "doctor_title": "أ.د.",
        "specialty": "Neurology",
        "facility_name": "عيادة د. محمد حلمي لأمراض المخ والأعصاب والسكتة الدماغية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع البحر أمام كلية الصيدلة، طنطا",
        "phone": "0403309214",
        "rating": 4.92,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)",
        "latitude": 30.7880,
        "longitude": 31.0018,
        "google_maps_url": "https://maps.google.com/?q=30.7880,31.0018",
        "is_emergency": False,
        "notes": "أستاذ المخ والأعصاب - تشخيص الصرع والتصلب المتعدد والصداع النصفي"
    },
    {
        "doctor_name": "د. شيماء زايد",
        "doctor_title": "استشاري",
        "specialty": "Neurology",
        "facility_name": "عيادة د. شيماء زايد للأعصاب ورسم المخ والعضلات",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع سعيد برج النصر، طنطا",
        "phone": "01209384710",
        "rating": 4.83,
        "availability_timeframe": "الأحد، الثلاثاء، الخميس: 5:30 م - 9:30 م (Sun, Tue, Thu: 5:30 PM - 9:30 PM)",
        "latitude": 30.7935,
        "longitude": 31.0048,
        "google_maps_url": "https://maps.google.com/?q=30.7935,31.0048",
        "is_emergency": False,
        "notes": "رسم عضلات وسرعة توصيل أعصاب وعلاج آلام العصب الخامس والأعصاب الطرفية"
    },

    # 9. ENT (2 Tanta)
    {
        "doctor_name": "د. عمرو الجندي",
        "doctor_title": "أخصائي",
        "specialty": "ENT (Otolaryngology)",
        "facility_name": "عيادة د. عمرو الجندي للأنف والأذن والحنجرة ومناظير الجيوب الأنفية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع حسن رضوان، طنطا",
        "phone": "01092341187",
        "rating": 4.75,
        "availability_timeframe": "السبت - الخميس: 6:00 م - 10:00 م (Sat-Thu: 6:00 PM - 10:00 PM)",
        "latitude": 30.7931,
        "longitude": 31.0089,
        "google_maps_url": "https://maps.google.com/?q=30.7931,31.0089",
        "is_emergency": False,
        "notes": "مناظير الأنف والجيوب الأنفية وعلاج الشخير والتهابات الأذن الوسطى"
    },
    {
        "doctor_name": "د. أحمد فؤاد شلبي",
        "doctor_title": "استشاري",
        "specialty": "ENT (Otolaryngology)",
        "facility_name": "عيادة د. أحمد فؤاد شلبي لجراحة الأنف والأذن والحنجرة والسمعيات",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع النحاس برج الفيروز، طنطا",
        "phone": "0403351280",
        "rating": 4.88,
        "availability_timeframe": "يومياً عدا الجمعة: 5:00 م - 9:30 م (Daily except Fri: 5:00 PM - 9:30 PM)",
        "latitude": 30.7905,
        "longitude": 31.0015,
        "google_maps_url": "https://maps.google.com/?q=30.7905,31.0015",
        "is_emergency": False,
        "notes": "جراحات ترقيع طبلة الأذن وتعديل الحاجز الأنفي وعلاج الدوار الحركي"
    },

    # 10. OB/GYN (2 Tanta)
    {
        "doctor_name": "د. منى إبراهيم",
        "doctor_title": "استشاري",
        "specialty": "Obstetrics & Gynecology (OB/GYN)",
        "facility_name": "عيادة د. منى إبراهيم لأمراض النساء والتوليد وتأخر الإنجاب",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع عمر بن عبد العزيز متفرع من البحر، طنطا",
        "phone": "01223894510",
        "rating": 4.85,
        "availability_timeframe": "السبت، الإثنين، الخميس: 5:00 م - 9:30 م (Sat, Mon, Thu: 5:00 PM - 9:30 PM)",
        "latitude": 30.7888,
        "longitude": 31.0015,
        "google_maps_url": "https://maps.google.com/?q=30.7888,31.0015",
        "is_emergency": False,
        "notes": "سونار رباعي الأبعاد ومتابعة الحمل الحرج ومناظير أمراض النساء"
    },
    {
        "doctor_name": "د. نجلاء غنيم",
        "doctor_title": "أ.د.",
        "specialty": "Obstetrics & Gynecology (OB/GYN)",
        "facility_name": "عيادة د. نجلاء غنيم لصحة المرأة والحقن المجهري",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع سعيد أمام حديقة الأندلس، طنطا",
        "phone": "0403398412",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 4:30 م - 9:00 م (Sat-Wed: 4:30 PM - 9:00 PM)",
        "latitude": 30.7950,
        "longitude": 31.0050,
        "google_maps_url": "https://maps.google.com/?q=30.7950,31.0050",
        "is_emergency": False,
        "notes": "أستاذ النساء والتوليد - الحقن المجهري وعلاج العقم والولادة بدون ألم"
    },

    # 11. Ophthalmology (2 Tanta)
    {
        "doctor_name": "د. شريف عمارة",
        "doctor_title": "أ.د.",
        "specialty": "Ophthalmology",
        "facility_name": "مركز النور التخصصي لجراحة العيون والليزك - د. شريف عمارة",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع الجيش، طنطا",
        "phone": "0403359012",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 4:30 م - 10:00 م (Sat-Wed: 4:30 PM - 10:00 PM)",
        "latitude": 30.7895,
        "longitude": 30.9982,
        "google_maps_url": "https://maps.google.com/?q=30.7895,30.9982",
        "is_emergency": False,
        "notes": "تصحيح الإبصار بالليزك والفيمتو ليزك وجراحات المياه البيضاء"
    },
    {
        "doctor_name": "د. تامر عبد الحكيم",
        "doctor_title": "استشاري",
        "specialty": "Ophthalmology",
        "facility_name": "عيادة د. تامر عبد الحكيم لجراحة الشبكية وزراعة العدسات",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع المديرية، طنطا",
        "phone": "01019482750",
        "rating": 4.85,
        "availability_timeframe": "يومياً عدا الجمعة: 5:00 م - 9:30 م (Daily except Fri: 5:00 PM - 9:30 PM)",
        "latitude": 30.7850,
        "longitude": 31.0002,
        "google_maps_url": "https://maps.google.com/?q=30.7850,31.0002",
        "is_emergency": False,
        "notes": "علاج اعتلال الشبكية السكري وحقن الجسم الزجاجي والمياه الزرقاء"
    },

    # 12. Urology (2 Tanta)
    {
        "doctor_name": "د. طارق عبد المنعم",
        "doctor_title": "أ.د.",
        "specialty": "Urology",
        "facility_name": "عيادة د. طارق عبد المنعم لجراحة المسالك البولية والتناسلية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع البحر برج مكة، طنطا",
        "phone": "0403362145",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)",
        "latitude": 30.7870,
        "longitude": 31.0008,
        "google_maps_url": "https://maps.google.com/?q=30.7870,31.0008",
        "is_emergency": False,
        "notes": "أستاذ جراحة المسالك البولية - تفتيت الحصوات بالليزر ومناظير البروستاتا"
    },
    {
        "doctor_name": "د. أيمن حسني",
        "doctor_title": "استشاري",
        "specialty": "Urology",
        "facility_name": "عيادة د. أيمن حسني لمناظير المسالك والذكورة والعقم",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Tanta",
        "governorate": "Gharbia",
        "address": "شارع سعيد تقاطع حسن رضوان، طنطا",
        "phone": "01149281730",
        "rating": 4.82,
        "availability_timeframe": "الأحد، الثلاثاء، الخميس: 6:00 م - 10:00 م (Sun, Tue, Thu: 6:00 PM - 10:00 PM)",
        "latitude": 30.7938,
        "longitude": 31.0060,
        "google_maps_url": "https://maps.google.com/?q=30.7938,31.0060",
        "is_emergency": False,
        "notes": "علاج تضخم البروستاتا وحصوات الكلى والمثانة وأمراض الذكورة"
    },

    # =========================================================================
    # ── SHEBIN EL-KOM PRIVATE CLINICS (1+ verified per core specialty) ──────
    # =========================================================================
    {
        "doctor_name": "د. محمود بدران",
        "doctor_title": "أ.د.",
        "specialty": "Cardiology",
        "facility_name": "عيادة د. محمود بدران لأمراض القلب والأوعية والقسطرة",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع الجلاء البحري، شبين الكوم، المنوفية",
        "phone": "0482221450",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 10:00 م (Sat-Wed: 5:00 PM - 10:00 PM)",
        "latitude": 30.5591,
        "longitude": 31.0112,
        "google_maps_url": "https://maps.google.com/?q=30.5591,31.0112",
        "is_emergency": False,
        "notes": "أستاذ القلب بجامعة المنوفية - إيكو ودوبلر ملوّن"
    },
    {
        "doctor_name": "د. إيناس مصطفى",
        "doctor_title": "استشاري",
        "specialty": "Internal Medicine",
        "facility_name": "عيادة د. إيناس مصطفى للباطنة العامة وأمراض السكر والغدد",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "مجمع المصطفى الطبي، شارع طلعت حرب، شبين الكوم",
        "phone": "01095412389",
        "rating": 4.8,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 6:00 م - 10:00 م (Sat, Mon, Wed: 6:00 PM - 10:00 PM)",
        "latitude": 30.5620,
        "longitude": 31.0085,
        "google_maps_url": "https://maps.google.com/?q=30.5620,31.0085",
        "is_emergency": False,
        "notes": "متابعة السكري ومقاومة الإنسولين وأمراض الغدة الدرقية"
    },
    {
        "doctor_name": "د. محمد الصاوي",
        "doctor_title": "استشاري",
        "specialty": "Gastroenterology",
        "facility_name": "عيادة د. محمد الصاوي للجهاز الهضمي والكبد والمناظير",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع الجلاء البحري برج الزهور، شبين الكوم",
        "phone": "0482238410",
        "rating": 4.85,
        "availability_timeframe": "يومياً عدا الجمعة: 5:00 م - 9:30 م (Daily except Fri: 5:00 PM - 9:30 PM)",
        "latitude": 30.5600,
        "longitude": 31.0105,
        "google_maps_url": "https://maps.google.com/?q=30.5600,31.0105",
        "is_emergency": False,
        "notes": "مناظير المعدة والقولون وعلاج دهون الكبد والقولون العصبي"
    },
    {
        "doctor_name": "د. مدحت رزق",
        "doctor_title": "أ.د.",
        "specialty": "Pulmonology",
        "facility_name": "عيادة د. مدحت رزق لأمراض الصدر والحساسية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع طلعت حرب مجمع النخبة، شبين الكوم",
        "phone": "01028471920",
        "rating": 4.88,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 5:30 م - 10:00 م (Sat, Mon, Wed: 5:30 PM - 10:00 PM)",
        "latitude": 30.5615,
        "longitude": 31.0090,
        "google_maps_url": "https://maps.google.com/?q=30.5615,31.0090",
        "is_emergency": False,
        "notes": "أستاذ الصدر بجامعة المنوفية - حساسية الصدر والالتهاب الرئوي"
    },
    {
        "doctor_name": "د. ريهام الشاذلي",
        "doctor_title": "استشاري",
        "specialty": "Dermatology",
        "facility_name": "عيادة د. ريهام الشاذلي للأمراض الجلدية والتجميل والليزر",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "برج الأطباء، شارع الإستاد، شبين الكوم",
        "phone": "01148291054",
        "rating": 4.8,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 4:00 م - 8:30 م (Sat, Mon, Wed: 4:00 PM - 8:30 PM)",
        "latitude": 30.5580,
        "longitude": 31.0150,
        "google_maps_url": "https://maps.google.com/?q=30.5580,31.0150",
        "is_emergency": False,
        "notes": "علاج حب الشباب وآثاره وإزالة الشامات والزوائد الجلدية"
    },
    {
        "doctor_name": "د. وائل خليل",
        "doctor_title": "استشاري",
        "specialty": "Orthopedics",
        "facility_name": "عيادة د. وائل خليل لجراحة العظام والمفاصل والإصابات الرياضية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع باريس بجوار البنك الأهلي، شبين الكوم",
        "phone": "0482319080",
        "rating": 4.8,
        "availability_timeframe": "يومياً عدا الجمعة: 5:30 م - 10:30 م (Daily except Fri: 5:30 PM - 10:30 PM)",
        "latitude": 30.5564,
        "longitude": 31.0135,
        "google_maps_url": "https://maps.google.com/?q=30.5564,31.0135",
        "is_emergency": False,
        "notes": "علاج خشونة المفاصل وحقن البلازما وإصابات الرباط الصليبي"
    },
    {
        "doctor_name": "د. ندى الكردي",
        "doctor_title": "أخصائي",
        "specialty": "Pediatrics",
        "facility_name": "عيادة د. ندى الكردي لطب الأطفال وحديثي الولادة ورعاية المبتسرين",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع صبري أبو علم، شبين الكوم",
        "phone": "01201948231",
        "rating": 4.7,
        "availability_timeframe": "السبت - الخميس: 2:00 م - 5:00 م و 7:00 م - 9:30 م",
        "latitude": 30.5605,
        "longitude": 31.0098,
        "google_maps_url": "https://maps.google.com/?q=30.5605,31.0098",
        "is_emergency": False,
        "notes": "فحص حديثي الولادة ومتابعة حساسية الألبان والتطعيمات الإضافية"
    },
    {
        "doctor_name": "د. هاني الصياد",
        "doctor_title": "أ.د.",
        "specialty": "Neurology",
        "facility_name": "عيادة د. هاني الصياد لأمراض المخ والأعصاب والعمود الفقري",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع الشهيد جودة، شبين الكوم",
        "phone": "01018472910",
        "rating": 4.9,
        "availability_timeframe": "الأحد، الثلاثاء، الخميس: 6:00 م - 10:00 م (Sun, Tue, Thu: 6:00 PM - 10:00 PM)",
        "latitude": 30.5638,
        "longitude": 31.0120,
        "google_maps_url": "https://maps.google.com/?q=30.5638,31.0120",
        "is_emergency": False,
        "notes": "رسم مخ ورسم عضلات وتشخيص حالات الصرع والصداع النصفي"
    },
    {
        "doctor_name": "د. باهر عبد الغفار",
        "doctor_title": "استشاري",
        "specialty": "ENT (Otolaryngology)",
        "facility_name": "عيادة د. باهر عبد الغفار للأنف والأذن والحنجرة",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع باريس مجمع السلام، شبين الكوم",
        "phone": "0482329100",
        "rating": 4.82,
        "availability_timeframe": "يومياً عدا الجمعة: 5:00 م - 9:30 م (Daily except Fri: 5:00 PM - 9:30 PM)",
        "latitude": 30.5570,
        "longitude": 31.0130,
        "google_maps_url": "https://maps.google.com/?q=30.5570,31.0130",
        "is_emergency": False,
        "notes": "مناظير الأذن والجيوب الأنفية وعلاج ضعف السمع والطنين"
    },
    {
        "doctor_name": "د. مروة الشوربجي",
        "doctor_title": "استشاري",
        "specialty": "Obstetrics & Gynecology (OB/GYN)",
        "facility_name": "عيادة د. مروة الشوربجي للنساء والتوليد والسونار الرباعي",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "مجمع المصطفى الطبي، شبين الكوم",
        "phone": "01273948120",
        "rating": 4.86,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 4:30 م - 9:00 م (Sat, Mon, Wed: 4:30 PM - 9:00 PM)",
        "latitude": 30.5622,
        "longitude": 31.0082,
        "google_maps_url": "https://maps.google.com/?q=30.5622,31.0082",
        "is_emergency": False,
        "notes": "رعاية الحوامل والسونار التفصيلي وتشخيص تكيس المبايض"
    },
    {
        "doctor_name": "د. عصام علام",
        "doctor_title": "أ.د.",
        "specialty": "Ophthalmology",
        "facility_name": "عيادة د. عصام علام لطب وجراحة العيون وتصحيح الإبصار",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع صبري أبو علم، شبين الكوم",
        "phone": "0482241590",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 9:30 م (Sat-Wed: 5:00 PM - 9:30 PM)",
        "latitude": 30.5608,
        "longitude": 31.0100,
        "google_maps_url": "https://maps.google.com/?q=30.5608,31.0100",
        "is_emergency": False,
        "notes": "أستاذ جراحة العيون - الفيمتو ليزك وإزالة المياه البيضاء بالموجات الصوتية"
    },
    {
        "doctor_name": "د. ياسر القصاص",
        "doctor_title": "استشاري",
        "specialty": "Urology",
        "facility_name": "عيادة د. ياسر القصاص لجراحة المسالك البولية والذكورة",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Shebin El-Kom",
        "governorate": "Monufia",
        "address": "شارع الشهيد جودة، شبين الكوم",
        "phone": "01063928174",
        "rating": 4.84,
        "availability_timeframe": "الأحد، الثلاثاء، الخميس: 6:00 م - 10:00 م (Sun, Tue, Thu: 6:00 PM - 10:00 PM)",
        "latitude": 30.5635,
        "longitude": 31.0125,
        "google_maps_url": "https://maps.google.com/?q=30.5635,31.0125",
        "is_emergency": False,
        "notes": "مناظير الحالب وتفتيت الحصوات وعلاج أمراض البروستاتا والذكورة"
    },

    # =========================================================================
    # ── CAIRO PRIVATE CLINICS (1+ verified per core specialty) ───────────────
    # =========================================================================
    {
        "doctor_name": "د. حازم القاضي",
        "doctor_title": "أ.د.",
        "specialty": "Cardiology",
        "facility_name": "عيادة د. حازم القاضي لأمراض القلب والقسطرة التداخلية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "45 شارع البطل أحمد عبد العزيز، المهندسين، القاهرة",
        "phone": "0237619020",
        "rating": 4.95,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 6:00 م - 10:30 م (Sat, Mon, Wed: 6:00 PM - 10:30 PM)",
        "latitude": 30.0531,
        "longitude": 31.2025,
        "google_maps_url": "https://maps.google.com/?q=30.0531,31.2025",
        "is_emergency": False,
        "notes": "أستاذ القلب بجامعة القاهرة - قسطرة الشرايين التاجية وعلاج قصور عضلة القلب"
    },
    {
        "doctor_name": "د. عاطف رضوان",
        "doctor_title": "أ.د.",
        "specialty": "Internal Medicine",
        "facility_name": "عيادة د. عاطف رضوان للأمراض الباطنة والسكري ومناعة الجسم",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "70 شارع جامعة الدول العربية، المهندسين، القاهرة",
        "phone": "0237498100",
        "rating": 4.9,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 9:30 م (Sat-Wed: 5:00 PM - 9:30 PM)",
        "latitude": 30.0515,
        "longitude": 31.2005,
        "google_maps_url": "https://maps.google.com/?q=30.0515,31.2005",
        "is_emergency": False,
        "notes": "أستاذ الباطنة العامة وأمراض السكر والمناعة الذاتية"
    },
    {
        "doctor_name": "د. نهى سليمان",
        "doctor_title": "استشاري",
        "specialty": "Gastroenterology",
        "facility_name": "عيادة د. نهى سليمان للجهاز الهضمي والكبد والمناظير",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "18 شارع مراد، الدقي، الجيزة/القاهرة",
        "phone": "01029481720",
        "rating": 4.85,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 9:30 م (Sat-Wed: 5:00 PM - 9:30 PM)",
        "latitude": 30.0385,
        "longitude": 31.2110,
        "google_maps_url": "https://maps.google.com/?q=30.0385,31.2110",
        "is_emergency": False,
        "notes": "مناظير المعدة والقولون التشخيصية والعلاجية وعلاج القولون العصبي"
    },
    {
        "doctor_name": "د. أشرف الشافعي",
        "doctor_title": "أ.د.",
        "specialty": "Pulmonology",
        "facility_name": "عيادة د. أشرف الشافعي لأمراض الصدر والجهاز التنفسي والحساسية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "شارع عباس العقاد، مدينة نصر، القاهرة",
        "phone": "01009845123",
        "rating": 4.88,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 5:30 م - 9:30 م (Sat, Mon, Wed: 5:30 PM - 9:30 PM)",
        "latitude": 30.0612,
        "longitude": 31.3385,
        "google_maps_url": "https://maps.google.com/?q=30.0612,31.3385",
        "is_emergency": False,
        "notes": "قياس وظائف التنفس وعلاج حساسية الصدر والربو وتليف الرئتين"
    },
    {
        "doctor_name": "د. ياسمين فوزي",
        "doctor_title": "استشاري",
        "specialty": "Dermatology",
        "facility_name": "عيادة د. ياسمين فوزي للجلدية والعلاج الضوئي والليزر",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "15 شارع لبنان، المهندسين، القاهرة",
        "phone": "01014829103",
        "rating": 4.86,
        "availability_timeframe": "يومياً عدا الجمعة: 4:30 م - 9:00 م (Daily except Fri: 4:30 PM - 9:00 PM)",
        "latitude": 30.0570,
        "longitude": 31.2010,
        "google_maps_url": "https://maps.google.com/?q=30.0570,31.2010",
        "is_emergency": False,
        "notes": "فحص الشامات بالديرموسكوب وعلاج تساقط الشعر والإكزيما التأتية"
    },
    {
        "doctor_name": "د. شريف والي",
        "doctor_title": "أ.د.",
        "specialty": "Orthopedics",
        "facility_name": "عيادة د. شريف والي لجراحة العظام والمفاصل والعمود الفقري",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "82 شارع الميرغني، مصر الجديدة، القاهرة",
        "phone": "0224185200",
        "rating": 4.9,
        "availability_timeframe": "يومياً عدا الجمعة: 6:00 م - 10:00 م (Daily except Fri: 6:00 PM - 10:00 PM)",
        "latitude": 30.0912,
        "longitude": 31.3325,
        "google_maps_url": "https://maps.google.com/?q=30.0912,31.3325",
        "is_emergency": False,
        "notes": "جراحات الانزلاق الغضروفي والفقرات ومناظير المفاصل المتقدمة"
    },
    {
        "doctor_name": "د. دينا منصور",
        "doctor_title": "استشاري",
        "specialty": "Pediatrics",
        "facility_name": "عيادة د. دينا منصور لطب الأطفال ورعاية حديثي الولادة والتغذية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "24 شارع النصر، المعادي، القاهرة",
        "phone": "01123984120",
        "rating": 4.9,
        "availability_timeframe": "السبت - الخميس: 4:00 م - 8:30 م (Sat-Thu: 4:00 PM - 8:30 PM)",
        "latitude": 29.9765,
        "longitude": 31.2820,
        "google_maps_url": "https://maps.google.com/?q=29.9765,31.2820",
        "is_emergency": False,
        "notes": "شهادة الزمالة البريطانية في طب الأطفال - عيادة متكاملة لصحة الطفل"
    },
    {
        "doctor_name": "د. كريم عبد العال",
        "doctor_title": "استشاري",
        "specialty": "Neurology",
        "facility_name": "عيادة د. كريم عبد العال لأمراض المخ والأعصاب والجلطات الدماغية",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "شارع مصطفى النحاس، مدينة نصر، القاهرة",
        "phone": "0222718900",
        "rating": 4.85,
        "availability_timeframe": "الأحد - الخميس: 6:00 م - 10:00 م (Sun-Thu: 6:00 PM - 10:00 PM)",
        "latitude": 30.0558,
        "longitude": 31.3460,
        "google_maps_url": "https://maps.google.com/?q=30.0558,31.3460",
        "is_emergency": False,
        "notes": "علاج الشلل الرعاش واعتلال الأعصاب الطرفية والصداع المزمن"
    },
    {
        "doctor_name": "د. تامر الجيار",
        "doctor_title": "استشاري",
        "specialty": "ENT (Otolaryngology)",
        "facility_name": "مركز القاهرة للأنف والأذن والسمعيات - د. تامر الجيار",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "شارع مكرم عبيد، مدينة نصر، القاهرة",
        "phone": "01192837410",
        "rating": 4.88,
        "availability_timeframe": "السبت - الأربعاء: 5:00 م - 9:30 م (Sat-Wed: 5:00 PM - 9:30 PM)",
        "latitude": 30.0580,
        "longitude": 31.3420,
        "google_maps_url": "https://maps.google.com/?q=30.0580,31.3420",
        "is_emergency": False,
        "notes": "جراحات الجيوب الأنفية بالمنظار واستعدال وتجميل الأنف وعلاج الشخير"
    },
    {
        "doctor_name": "د. رانيا حامد",
        "doctor_title": "استشاري",
        "specialty": "Obstetrics & Gynecology (OB/GYN)",
        "facility_name": "عيادة د. رانيا حامد لصحة المرأة والولادة بدون ألم",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "شارع الثورة، مصر الجديدة، القاهرة",
        "phone": "0224159820",
        "rating": 4.9,
        "availability_timeframe": "السبت، الإثنين، الأربعاء: 4:30 م - 9:00 م (Sat, Mon, Wed: 4:30 PM - 9:00 PM)",
        "latitude": 30.0905,
        "longitude": 31.3350,
        "google_maps_url": "https://maps.google.com/?q=30.0905,31.3350",
        "is_emergency": False,
        "notes": "متابعة الحمل الحرج والسونار الرباعي والولادة بدون ألم ومناظير الرحم"
    },
    {
        "doctor_name": "د. أحمد خشبة",
        "doctor_title": "أ.د.",
        "specialty": "Ophthalmology",
        "facility_name": "مركز العيون التخصصي والليزك - د. أحمد خشبة",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "شارع التحرير، الدقي، الجيزة/القاهرة",
        "phone": "0233361280",
        "rating": 4.94,
        "availability_timeframe": "يومياً عدا الجمعة: 5:00 م - 10:00 م (Daily except Fri: 5:00 PM - 10:00 PM)",
        "latitude": 30.0390,
        "longitude": 31.2080,
        "google_maps_url": "https://maps.google.com/?q=30.0390,31.2080",
        "is_emergency": False,
        "notes": "أستاذ طب وجراحة العيون بجامعة القاهرة - الفيمتو سمايل وتصحيح الإبصار"
    },
    {
        "doctor_name": "د. هشام الشاذلي",
        "doctor_title": "أ.د.",
        "specialty": "Urology",
        "facility_name": "عيادة د. هشام الشاذلي لجراحة المسالك البولية وزراعة الكلى",
        "facility_type": "Clinic",
        "provider_type": "private_clinic",
        "city": "Cairo",
        "governorate": "Cairo",
        "address": "30 شارع مصدق، الدقي، الجيزة/القاهرة",
        "phone": "01002938471",
        "rating": 4.92,
        "availability_timeframe": "السبت - الأربعاء: 6:00 م - 10:30 م (Sat-Wed: 6:00 PM - 10:30 PM)",
        "latitude": 30.0420,
        "longitude": 31.2050,
        "google_maps_url": "https://maps.google.com/?q=30.0420,31.2050",
        "is_emergency": False,
        "notes": "أستاذ جراحة المسالك البولية بجامعة القاهرة - جراحات الكلى ومناظير البروستاتا"
    }
]

SITE_SETTINGS_SEED = [
    ("appName", "دليل الرعاية الصحية والفرز السريري الذكي | Medical Guide", "عنوان المنصة الرئيسي المعروض في الترويسة وشريط التنقل"),
    ("appSubtitle", "منظومة الاسترشاد الطبي والفرز السريري واكتشاف العيادات التخصصية - طنطا والمنوفية والقاهرة", "العنوان الفرعي للمنصة في الصفحة الترحيبية"),
    ("disclaimer", "تنبيه طبي: هذا النظام استرشادي لدعم التقييم المبدئي والفرز السريري ولا يغني عن الاستشارة الطبية المباشرة مع الطبيب المختص. في حالات الطوارئ القصوى يرجى الاتصال بالإسعاف (123) فوراً أو التوجه لأقرب مستشفى طوارئ.", "نص التنبيه القانوني والطبي الإلزامي"),
    ("emergencyHotline", "123", "الخط الساخن الوطني لهيئة الإسعاف المصرية"),
    ("mentalHealthHotline", "16328", "الخط الساخن للاستشارات النفسية للأمانة العامة للصحة النفسية"),
    ("poisonControlHotline", "0226840802", "مركز السموم التابع لمستشفيات جامعة عين شمس / طنطا"),
    ("contactEmail", "support@medicalguide.tanta.edu.eg", "البريد الإلكتروني الرسمي للتواصل والدعم الفني")
]

SPECIALTIES_SEED = [
    ("Gastroenterology", "أمراض الجهاز الهضمي والكبد", "Specialized care for stomach, intestinal, liver, and biliary disorders."),
    ("Cardiology", "أمراض القلب والأوعية الدموية", "Diagnosis and management of cardiovascular conditions, angina, and arrhythmias."),
    ("Pediatrics", "طب الأطفال وحديثي الولادة", "Comprehensive healthcare, developmental assessments, and pediatric triage."),
    ("Dermatology", "الأمراض الجلدية والتناسلية", "Clinical dermatology, skin lesion evaluation, and allergic conditions."),
    ("Neurology", "أمراض المخ والأعصاب", "Evaluation of stroke, headaches, neuropathies, and neurological disorders."),
    ("Orthopedics", "جراحة العظام والمفاصل", "Musculoskeletal trauma, fractures, arthrosis, and joint care."),
    ("Pulmonology", "أمراض الصدر والجهاز التنفسي", "Asthma, COPD, pneumonia, and acute respiratory infections."),
    ("ENT (Otolaryngology)", "الأنف والأذن والحنجرة", "Ear infections, sinusitis, vestibular vertigo, and throat complaints."),
    ("Internal Medicine", "الباطنة العامة", "Adult multisystem disorders, hypertension, and metabolic syndromes."),
    ("Obstetrics & Gynecology (OB/GYN)", "أمراض النساء والتوليد", "Comprehensive women's health, obstetric prenatal care, and gynecologic surgery."),
    ("Ophthalmology", "طب وجراحة العيون", "Vision correction, cataract surgery, retinal disease, and ophthalmic care."),
    ("Urology", "جراحة المسالك البولية والتناسلية", "Urological conditions, lithotripsy, prostate health, and andrology."),
    ("Emergency Medicine", "طب الطوارئ والحالات الحرجة", "24/7 acute resuscitation, trauma stabilization, and critical care.")
]

SYMPTOMS_SEED = [
    ("abdominal_pain", "ألم في البطن", "symptom", "Gastroenterology", 1.2),
    ("acidity", "حموضة وحرقان المعدة", "symptom", "Gastroenterology", 1.0),
    ("vomiting", "قيء وغثيان", "symptom", "Gastroenterology", 1.2),
    ("chest_pain", "ألم وضغط بالصدر", "symptom", "Cardiology", 2.0),
    ("breathlessness", "ضيق في التنفس", "symptom", "Pulmonology", 1.8),
    ("high_fever", "ارتفاع حاد في درجة الحرارة", "symptom", "Pediatrics", 1.5),
    ("cough", "سعال متواصل", "symptom", "Pulmonology", 1.0),
    ("headache", "صداع", "symptom", "Neurology", 1.0),
    ("dizziness", "دوخة ودوار", "symptom", "Neurology", 1.0),
    ("skin_rash", "طفح جلدي وحكة", "symptom", "Dermatology", 1.0),
    ("joint_pain", "ألم وتيبس بالمفاصل", "symptom", "Orthopedics", 1.0),
    ("GERD", "ارتجاع المريء المعدي", "condition", "Gastroenterology", 1.2),
    ("Angina_Pectoris", "الذبحة الصدرية", "condition", "Cardiology", 2.0),
    ("Bronchial_Asthma", "الربو الشعبي", "condition", "Pulmonology", 1.5)
]

def seed_database():
    print("=" * 70)
    print("  SEEDING MEDICAL GUIDE BACKEND DATABASE (OOP & REFACTORED)")
    print("=" * 70)

    # 1. Create tables & apply additive SQLite column migrations
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_migrations()
    db = SessionLocal()

    try:
        # 2. Seed Users (Demo Accounts: Patient & Admin)
        print("\n[1] Seeding User Accounts (Patient & Admin)...")
        patient_email = "demo_patient@medicalguide.tanta.edu.eg"
        admin_email = "admin@medicalguide.tanta.edu.eg"

        demo_patient = db.query(User).filter(User.email == patient_email).first()
        if not demo_patient:
            demo_patient = User(
                full_name="مريض تجريبي (Demo Patient)",
                email=patient_email,
                password_hash=get_password_hash("demo123456"),
                role="patient",
                is_demo=True
            )
            db.add(demo_patient)
            db.commit()
            db.refresh(demo_patient)
            print(f"  ✓ Created Demo Patient: {patient_email}")
        else:
            print(f"  - Demo Patient exists (ID: {demo_patient.id})")

        demo_admin = db.query(User).filter(User.email == admin_email).first()
        if not demo_admin:
            demo_admin = User(
                full_name="مدير النظام (System Admin)",
                email=admin_email,
                password_hash=get_password_hash("demo123456"),
                role="admin",
                is_demo=True
            )
            db.add(demo_admin)
            db.commit()
            db.refresh(demo_admin)
            print(f"  ✓ Created Demo Admin: {admin_email}")
        else:
            demo_admin.role = "admin"
            db.commit()
            print(f"  - Demo Admin exists (ID: {demo_admin.id})")

        # 3. Seed Healthcare Providers with availability_timeframe
        print("\n[2] Seeding / Updating Verified Healthcare Providers with Availability Timeframes...")
        schedule_cycle = itertools.cycle(AVAILABILITY_SCHEDULES)
        existing_providers = db.query(HealthcareProvider).all()

        if len(existing_providers) == 0:
            if os.path.exists(DOCTORS_CSV_PATH):
                df_docs = pd.read_csv(DOCTORS_CSV_PATH, dtype={"phone": str})
                inserted = 0
                for _, row in df_docs.iterrows():
                    is_emerg = bool(str(row.get("is_emergency", False)).lower() in ["true", "1", "yes"])
                    schedule = EMERGENCY_SCHEDULE if is_emerg else next(schedule_cycle)
                    raw_phone = str(row["phone"]).strip()
                    if raw_phone and not raw_phone.startswith("0") and raw_phone.isdigit():
                        raw_phone = f"0{raw_phone}"

                    p = HealthcareProvider(
                        doctor_name=str(row["name"]).strip(),
                        specialty=str(row["specialty"]).strip(),
                        facility_name=str(row["hospital_or_clinic"]).strip(),
                        facility_type=str(row.get("facility_type", "Hospital")),
                        city=str(row.get("city", "Tanta")).strip(),
                        governorate=str(row.get("governorate", "Gharbia")).strip(),
                        address=str(row.get("address", "طنطا")).strip(),
                        phone=raw_phone,
                        rating=float(row.get("rating", 4.5)) if pd.notna(row.get("rating")) else 4.5,
                        source_url=str(row.get("source_url", "")).strip() if pd.notna(row.get("source_url")) else None,
                        notes=str(row.get("notes", "")).strip() if pd.notna(row.get("notes")) else None,
                        availability_timeframe=schedule,
                        latitude=float(row["latitude"]) if pd.notna(row.get("latitude")) else 30.7950,
                        longitude=float(row["longitude"]) if pd.notna(row.get("longitude")) else 31.0000,
                        google_maps_url=str(row.get("google_maps_url", "")).strip() if pd.notna(row.get("google_maps_url")) else None,
                        is_emergency=is_emerg,
                        is_sample=bool(str(row.get("is_sample", False)).lower() in ["true", "1", "yes"]),
                        verified_by=str(row.get("verified_by", "Tanta Medical Syndicate / Directory Audit")).strip() if not bool(str(row.get("is_sample", False)).lower() in ["true", "1", "yes"]) else None
                    )
                    db.add(p)
                    inserted += 1
                db.commit()
                print(f"  ✓ Inserted {inserted} verified healthcare providers with availability schedules.")
        else:
            # Sync newly added verified hospitals from doctors_clean.csv (preserving existing IDs)
            if os.path.exists(DOCTORS_CSV_PATH):
                df_docs = pd.read_csv(DOCTORS_CSV_PATH, dtype={"phone": str})
                existing_keys = {
                    (p.doctor_name.strip(), p.facility_name.strip())
                    for p in existing_providers
                }
                csv_added = 0
                for _, row in df_docs.iterrows():
                    d_name = str(row["name"]).strip()
                    f_name = str(row["hospital_or_clinic"]).strip()
                    if (d_name, f_name) in existing_keys:
                        continue
                    is_emerg = bool(str(row.get("is_emergency", False)).lower() in ["true", "1", "yes"])
                    schedule = EMERGENCY_SCHEDULE if is_emerg else next(schedule_cycle)
                    raw_phone = str(row["phone"]).strip()
                    if raw_phone and not raw_phone.startswith("0") and raw_phone.isdigit():
                        raw_phone = f"0{raw_phone}"
                    is_samp = bool(str(row.get("is_sample", False)).lower() in ["true", "1", "yes"])
                    p_new = HealthcareProvider(
                        doctor_name=d_name,
                        specialty=str(row["specialty"]).strip(),
                        facility_name=f_name,
                        facility_type=str(row.get("facility_type", "Hospital")),
                        provider_type="hospital",
                        city=str(row.get("city", "Tanta")).strip(),
                        governorate=str(row.get("governorate", "Gharbia")).strip(),
                        address=str(row.get("address", "طنطا")).strip(),
                        phone=raw_phone,
                        rating=float(row.get("rating", 4.5)) if pd.notna(row.get("rating")) else 4.5,
                        source_url=str(row.get("source_url", "")).strip() if pd.notna(row.get("source_url")) else None,
                        notes=str(row.get("notes", "")).strip() if pd.notna(row.get("notes")) else None,
                        availability_timeframe=schedule,
                        latitude=float(row["latitude"]) if pd.notna(row.get("latitude")) else 30.7950,
                        longitude=float(row["longitude"]) if pd.notna(row.get("longitude")) else 31.0000,
                        google_maps_url=str(row.get("google_maps_url", "")).strip() if pd.notna(row.get("google_maps_url")) else None,
                        is_emergency=is_emerg,
                        is_sample=is_samp,
                        verified_by=str(row.get("verified_by", "Tanta Medical Syndicate / Directory Audit")).strip() if not is_samp else None,
                    )
                    db.add(p_new)
                    existing_keys.add((d_name, f_name))
                    csv_added += 1
                if csv_added > 0:
                    db.commit()
                    print(f"  ✓ Synced {csv_added} additional verified providers from doctors_clean.csv.")

            # Update any missing availability_timeframe, provider_type, doctor_title, or city
            updated_count = 0
            for p in existing_providers:
                changed = False
                if not p.availability_timeframe:
                    p.availability_timeframe = EMERGENCY_SCHEDULE if p.is_emergency else next(schedule_cycle)
                    changed = True
                if not p.provider_type:
                    p.provider_type = "hospital"
                    changed = True
                if not p.doctor_title:
                    p.doctor_title = "استشاري"
                    changed = True
                if not p.city:
                    p.city = "Tanta"
                    changed = True
                if p.phone and not str(p.phone).strip().startswith("0") and str(p.phone).strip().isdigit():
                    p.phone = f"0{str(p.phone).strip()}"
                    changed = True
                if changed:
                    updated_count += 1
            if updated_count > 0:
                db.commit()
                print(f"  ✓ Updated attributes/schedules for {updated_count} existing healthcare providers.")
            else:
                print(f"  - All {len(existing_providers)} existing providers have complete attributes.")

        # Sync merged Tabibak Delta Doctors & verified directory from data/reference/doctors_clean.csv
        if os.path.exists(REFERENCE_DOCTORS_CSV_PATH):
            print("\n[2.2] Syncing Tabibak Delta Directory & Reference Providers...")
            df_ref = pd.read_csv(REFERENCE_DOCTORS_CSV_PATH, dtype={"phone": str})
            current_all = db.query(HealthcareProvider).all()
            by_key = {
                (p.doctor_name.strip(), p.city.strip(), p.address.strip()): p
                for p in current_all
            }
            ref_added = 0
            ref_updated = 0
            for _, row in df_ref.iterrows():
                d_name = str(row["name"]).strip()
                c_name = str(row["city"]).strip()
                addr = str(row["address"]).strip()
                key = (d_name, c_name, addr)

                fees_val = None
                if pd.notna(row.get("fees")):
                    try:
                        fees_val = int(float(row["fees"]))
                    except (ValueError, TypeError):
                        fees_val = None

                tags_val = str(row.get("sub_specialty_tags") or "").strip() or None
                hl_val = str(row.get("reviews_highlights") or "").strip() or None
                src_val = str(row.get("source") or "local_verified_tanta").strip()
                raw_phone = str(row.get("phone") or "").strip()
                if raw_phone.lower() == "nan":
                    raw_phone = ""
                elif raw_phone and not raw_phone.startswith("0") and raw_phone.isdigit():
                    raw_phone = f"0{raw_phone}"

                is_emerg = bool(str(row.get("is_emergency", False)).lower() in ["true", "1", "yes"])
                is_samp = bool(str(row.get("is_sample", False)).lower() in ["true", "1", "yes"])

                existing = by_key.get(key)
                if existing:
                    changed = False
                    if fees_val is not None and existing.fees != fees_val:
                        existing.fees = fees_val
                        changed = True
                    if tags_val and existing.sub_specialty_tags != tags_val:
                        existing.sub_specialty_tags = tags_val
                        changed = True
                    if hl_val and existing.reviews_highlights != hl_val:
                        existing.reviews_highlights = hl_val
                        changed = True
                    if src_val and existing.source != src_val:
                        existing.source = src_val
                        changed = True
                    if changed:
                        ref_updated += 1
                    continue

                p_new = HealthcareProvider(
                    doctor_name=d_name,
                    doctor_title=str(row.get("doctor_title") or "استشاري").strip(),
                    specialty=str(row["specialty"]).strip(),
                    facility_name=str(row.get("hospital_or_clinic") or d_name).strip(),
                    facility_type=str(row.get("facility_type") or "Clinic").strip(),
                    provider_type=str(row.get("provider_type") or "private_clinic").strip(),
                    city=c_name,
                    governorate=str(row.get("governorate") or "Gharbia").strip(),
                    address=addr,
                    phone=raw_phone,
                    fees=fees_val,
                    sub_specialty_tags=tags_val,
                    reviews_highlights=hl_val,
                    source=src_val,
                    rating=float(row.get("rating", 4.7)) if pd.notna(row.get("rating")) else 4.7,
                    source_url=str(row.get("source_url") or "").strip() if pd.notna(row.get("source_url")) else None,
                    notes=str(row.get("notes") or "").strip() if pd.notna(row.get("notes")) else None,
                    availability_timeframe=EMERGENCY_SCHEDULE if is_emerg else "السبت - الخميس: مواعيد العيادة المسائية والحجز المسبق",
                    latitude=float(row["latitude"]) if pd.notna(row.get("latitude")) else 30.7865,
                    longitude=float(row["longitude"]) if pd.notna(row.get("longitude")) else 31.0004,
                    google_maps_url=str(row.get("google_maps_url") or "").strip() if pd.notna(row.get("google_maps_url")) else None,
                    is_emergency=is_emerg,
                    is_sample=is_samp,
                    verified_by=str(row.get("verified_by") or "Tabibak Delta Medical Directory").strip() if not is_samp else None,
                )
                db.add(p_new)
                by_key[key] = p_new
                ref_added += 1
            if ref_added > 0 or ref_updated > 0:
                db.commit()
            print(f"  ✓ Tabibak/Reference directory sync: {ref_added} inserted, {ref_updated} updated.")

        # Seed Verified Private Clinics across Tanta, Shebin El-Kom, and Cairo
        print(f"\n[2.1] Seeding {len(VERIFIED_PRIVATE_CLINICS)} Verified Private Clinics across Core Specialties...")
        clinics_added = 0
        clinics_updated = 0
        for c in VERIFIED_PRIVATE_CLINICS:
            exists = db.query(HealthcareProvider).filter(
                (HealthcareProvider.phone == c["phone"]) |
                ((HealthcareProvider.doctor_name == c["doctor_name"]) & (HealthcareProvider.city == c["city"]))
            ).first()
            if not exists:
                new_clinic = HealthcareProvider(
                    doctor_name=c["doctor_name"],
                    doctor_title=c.get("doctor_title", "استشاري"),
                    specialty=c["specialty"],
                    facility_name=c["facility_name"],
                    facility_type=c["facility_type"],
                    provider_type=c.get("provider_type", "private_clinic"),
                    city=c["city"],
                    governorate=c["governorate"],
                    address=c["address"],
                    phone=c["phone"],
                    rating=c.get("rating", 4.8),
                    availability_timeframe=c["availability_timeframe"],
                    latitude=c["latitude"],
                    longitude=c["longitude"],
                    google_maps_url=c.get("google_maps_url"),
                    source_url=c.get("google_maps_url") or f"https://maps.google.com/?q={c['doctor_name']}",
                    is_emergency=c.get("is_emergency", False),
                    is_sample=False,
                    verified_by="Tanta Medical Syndicate / Field Audit",
                    notes=c.get("notes")
                )
                db.add(new_clinic)
                clinics_added += 1
            else:
                exists.doctor_name = c["doctor_name"]
                exists.doctor_title = c.get("doctor_title", "استشاري")
                exists.specialty = c["specialty"]
                exists.facility_name = c["facility_name"]
                exists.facility_type = c["facility_type"]
                exists.provider_type = c.get("provider_type", "private_clinic")
                exists.city = c["city"]
                exists.governorate = c["governorate"]
                exists.address = c["address"]
                exists.phone = c["phone"]
                exists.rating = c.get("rating", exists.rating)
                exists.availability_timeframe = c["availability_timeframe"]
                exists.latitude = c["latitude"]
                exists.longitude = c["longitude"]
                exists.google_maps_url = c.get("google_maps_url", exists.google_maps_url)
                if not exists.source_url:
                    exists.source_url = c.get("google_maps_url") or f"https://maps.google.com/?q={c['doctor_name']}"
                exists.is_sample = False
                exists.verified_by = "Tanta Medical Syndicate / Field Audit"
                exists.notes = c.get("notes", exists.notes)
                clinics_updated += 1
        db.commit()
        print(f"  ✓ Processed verified private clinics ({clinics_added} inserted, {clinics_updated} updated).")

        # 4. Seed Specialties Catalog
        print("\n[3] Seeding Medical Specialties Catalog...")
        for name_en, name_ar, desc in SPECIALTIES_SEED:
            spec = db.query(Specialty).filter(Specialty.name_en == name_en).first()
            if not spec:
                spec = Specialty(name_en=name_en, name_ar=name_ar, description=desc)
                db.add(spec)
        db.commit()
        print(f"  ✓ Specialties catalog verified ({len(SPECIALTIES_SEED)} entries).")

        # 5. Seed Symptom & Condition Catalog
        print("\n[4] Seeding Symptom & Condition Datasets...")
        for name_en, name_ar, cat, rel_spec, weight in SYMPTOMS_SEED:
            symp = db.query(SymptomCondition).filter(SymptomCondition.name_en == name_en).first()
            if not symp:
                symp = SymptomCondition(
                    name_en=name_en,
                    name_ar=name_ar,
                    category=cat,
                    related_specialty=rel_spec,
                    severity_weight=weight
                )
                db.add(symp)
        db.commit()
        print(f"  ✓ Symptom & condition datasets verified ({len(SYMPTOMS_SEED)} entries).")

        # 6. Seed Site Settings
        print("\n[5] Seeding Default Site Settings...")
        settings_added = 0
        for key, val, desc in SITE_SETTINGS_SEED:
            setting = db.query(SiteSetting).filter(SiteSetting.key == key).first()
            if not setting:
                new_s = SiteSetting(key=key, value=val, description=desc)
                db.add(new_s)
                settings_added += 1
        if settings_added > 0:
            db.commit()
            print(f"  ✓ Added {settings_added} default site settings.")
        else:
            print("  - All default site settings already present.")

        # 6. Seed Realistic Sample Assessments
        print("\n[5] Seeding Realistic Sample Assessments...")
        existing_assessments = db.query(Assessment).count()
        if existing_assessments == 0:
            cases_data = [
                {
                    "text": "وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع",
                    "confirmed": ["abdominal_pain", "acidity", "vomiting"],
                    "denied": [],
                    "lat": 30.7950,
                    "lng": 31.0000
                },
                {
                    "text": "الم شديد وضغط في صدري مع عرق بارد وتنميل في دراعي الشمال",
                    "confirmed": ["chest_pain"],
                    "denied": [],
                    "lat": 30.8000,
                    "lng": 30.9950
                },
                {
                    "text": "طفلي الصغير عنده سخونية شديدة وكحة ورشح ومش بيرضع",
                    "confirmed": ["high_fever", "cough"],
                    "denied": [],
                    "lat": 30.7920,
                    "lng": 31.0020
                },
                {
                    "text": "عندي صداع ودوخة",
                    "confirmed": [],
                    "denied": ["vomiting"],
                    "lat": 30.7980,
                    "lng": 30.9970
                }
            ]

            for idx, c in enumerate(cases_data, start=1):
                pred_dict = MLInferenceService.infer(
                    text=c["text"],
                    confirmed_symptoms=c["confirmed"],
                    denied_symptoms=c["denied"]
                )

                top3 = pred_dict.get("top3_diseases", [])
                top3_serialized = top3 if (top3 and isinstance(top3[0], dict)) else [{"disease": d} for d in top3]

                assessment = Assessment(
                    patient_id=demo_patient.id,
                    raw_text=c["text"],
                    extracted_symptoms=pred_dict.get("extracted_symptoms", []),
                    confirmed_symptoms=c["confirmed"],
                    denied_symptoms=pred_dict.get("denied_symptoms", c["denied"]),
                    concept_count=pred_dict.get("concept_count", 0),
                    is_pediatric=bool(pred_dict.get("is_pediatric", False)),
                    status=pred_dict.get("status", "success"),
                    top1_disease=pred_dict.get("top1_disease"),
                    top1_canonical=pred_dict.get("top1_canonical"),
                    top1_name_ar=pred_dict.get("top1_name_ar"),
                    top3_diseases=top3_serialized,
                    confidence_level=pred_dict.get("confidence_level"),
                    specialty=pred_dict.get("specialty"),
                    specialty_display=pred_dict.get("specialty_display"),
                    urgency=pred_dict.get("urgency"),
                    is_emergency=bool(pred_dict.get("is_emergency", False)),
                    emergency_instructions=pred_dict.get("emergency_instructions"),
                    description=pred_dict.get("description"),
                    precautions=pred_dict.get("precautions", []),
                    follow_up_questions=pred_dict.get("follow_up_questions", []),
                    full_result_payload=pred_dict,
                    patient_lat=c["lat"],
                    patient_lng=c["lng"]
                )
                db.add(assessment)
                db.commit()
                db.refresh(assessment)
                print(f"  ✓ Created Sample Assessment #{idx}: {assessment.top1_disease or assessment.status} (Urgency: {assessment.urgency})")
        else:
            print(f"  - Assessments already exist ({existing_assessments} records).")

        print("\n" + "=" * 70)
        print("  DATABASE SEEDING COMPLETE!")
        print("=" * 70)

    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
