"""
src/build_clinical_profiles.py
==============================
Expands Medical Guide canonical diseases from 41 to 55 comprehensive clinical conditions.
Generates data/processed/clinical_disease_profiles.csv and synchronizes:
  - data/processed/disease_map.csv
  - data/raw/Symptom-severity/symptom_Description.csv
  - data/raw/Symptom-severity/symptom_precaution.csv
  - data/processed/symptom_severity_clean.csv
  - src/canonical_data.py
"""

import os
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
RAW_SEV_DIR = os.path.join(DATA_DIR, "raw", "Symptom-severity")

# ── 1. The 14 New Real-World Clinical Conditions ──────────────────────────────
NEW_DISEASES_DATA = [
    {
        "disease": "Irritable Bowel Syndrome",
        "disease_ar": "القولون العصبي",
        "canonical_display": "Irritable Bowel Syndrome (IBS)",
        "specialty": "Gastroenterology",
        "specialty_ar": "أمراض الباطنة والجهاز الهضمي",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["bloating", "abdominal_cramps"],
        "core_symptoms": ["distention_of_abdomen", "passage_of_gases", "abdominal_pain", "constipation", "diarrhoea"],
        "secondary_symptoms": ["loss_of_appetite", "fatigue", "nausea"],
        "is_critical_emergency": False,
        "notes": "Common functional bowel disorder characterized by cramps, bloating, gas, and alternating bowel habits.",
        "description": "Irritable Bowel Syndrome (IBS) is a common gastrointestinal disorder affecting the large intestine, causing cramping, abdominal pain, bloating, gas, diarrhea, or constipation.",
        "precautions": [
            "Follow a high-fiber or low-FODMAP diet under dietary supervision",
            "Avoid trigger foods such as carbonated drinks, caffeine, and fatty meals",
            "Manage stress through regular exercise and relaxation techniques",
            "Stay well hydrated with plenty of water throughout the day"
        ]
    },
    {
        "disease": "Acute Sinusitis",
        "disease_ar": "التهاب الجيوب الأنفية الحاد",
        "canonical_display": "Acute Sinusitis",
        "specialty": "ENT",
        "specialty_ar": "الأنف والأذن والحنجرة",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["sinus_pressure", "congestion"],
        "core_symptoms": ["headache", "runny_nose", "pain_behind_the_eyes"],
        "secondary_symptoms": ["loss_of_smell", "mild_fever", "fatigue", "cough"],
        "is_critical_emergency": False,
        "notes": "Inflammation of nasal passages and sinuses leading to facial pressure, nasal obstruction, and headache.",
        "description": "Acute Sinusitis is an inflammation of the cavities around your nasal passages that interferes with drainage and causes mucus buildup, facial pain, and pressure.",
        "precautions": [
            "Use warm saline nasal rinses twice daily",
            "Inhale steam to moisturize sinus cavities and relieve congestion",
            "Drink plenty of fluids to help thin out mucus secretions",
            "Consult an ENT specialist if facial pain persists beyond 10 days"
        ]
    },
    {
        "disease": "Acute Tonsillitis & Pharyngitis",
        "disease_ar": "التهاب اللوزتين والحلق الحاد",
        "canonical_display": "Acute Tonsillitis & Pharyngitis",
        "specialty": "ENT",
        "specialty_ar": "الأنف والأذن والحنجرة",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["sore_throat", "difficulty_swallowing"],
        "core_symptoms": ["throat_irritation", "patches_in_throat", "swelled_lymph_nodes", "high_fever"],
        "secondary_symptoms": ["headache", "chills", "malaise"],
        "is_critical_emergency": False,
        "notes": "Acute viral or bacterial infection of tonsils and pharynx presenting with painful swallowing and fever.",
        "description": "Acute Tonsillitis & Pharyngitis is inflammation of the pharynx and tonsils causing painful swallowing, tender swollen neck lymph nodes, and throat redness.",
        "precautions": [
            "Gargle with warm salt water several times a day",
            "Rest your voice and avoid dry, dusty, or smoky environments",
            "Eat soft, soothing foods and drink warm herbal teas",
            "Seek medical evaluation to determine if antibiotic treatment is required"
        ]
    },
    {
        "disease": "Iron Deficiency Anemia",
        "disease_ar": "أنيميا نقص الحديد",
        "canonical_display": "Iron Deficiency Anemia",
        "specialty": "Internal Medicine",
        "specialty_ar": "أمراض الباطنة العامة",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["pale_skin", "fatigue"],
        "core_symptoms": ["dizziness", "weakness_in_limbs", "breathlessness", "palpitations"],
        "secondary_symptoms": ["brittle_nails", "headache", "lethargy", "cold_hands_and_feets"],
        "is_critical_emergency": False,
        "notes": "Low hemoglobin and ferritin causing pallor, fatigue, dizziness, and exertional shortness of breath.",
        "description": "Iron Deficiency Anemia occurs when your body lacks enough iron to produce hemoglobin, leading to persistent fatigue, pallor, and reduced oxygen delivery to tissues.",
        "precautions": [
            "Incorporate iron-rich foods like red meat, lentils, spinach, and liver",
            "Pair iron sources with vitamin C (citrus, peppers) to enhance absorption",
            "Avoid drinking black tea or coffee immediately with meals",
            "Perform complete blood count (CBC) and serum ferritin testing"
        ]
    },
    {
        "disease": "Renal Colic & Kidney Stones",
        "disease_ar": "المغص الكلوي وحصوات الكلى",
        "canonical_display": "Renal Colic & Nephrolithiasis (Kidney Stones)",
        "specialty": "Urology",
        "specialty_ar": "جراحة المسالك البولية والتناسلية",
        "urgency": "Important",
        "epidemiology_prior": 0.75,  # moderate
        "hallmark_symptoms": ["flank_pain", "burning_micturition"],
        "core_symptoms": ["back_pain", "continuous_feel_of_urine", "nausea", "vomiting", "dark_urine"],
        "secondary_symptoms": ["cramps", "sweating", "restlessness", "abdominal_pain"],
        "is_critical_emergency": False,
        "notes": "Severe spasmodic unilateral flank/back pain radiating to groin with urinary urgency or hematuria.",
        "description": "Renal Colic is sudden, severe pain caused by a kidney stone lodged in the urinary tract, characterized by sharp flank spasms radiating toward the lower abdomen.",
        "precautions": [
            "Drink 2.5 to 3 liters of fresh water daily to dilute urine",
            "Seek urgent urological consultation for ultrasound and pain relief",
            "Reduce excessive dietary sodium and high-oxalate foods",
            "Catch passed stones in a strainer for laboratory composition analysis"
        ]
    },
    {
        "disease": "Acute Gastritis",
        "disease_ar": "التهاب المعدة الحاد",
        "canonical_display": "Acute Gastritis",
        "specialty": "Gastroenterology",
        "specialty_ar": "أمراض الباطنة والجهاز الهضمي",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["stomach_pain", "nausea"],
        "core_symptoms": ["acidity", "vomiting", "indigestion", "abdominal_cramps", "loss_of_appetite"],
        "secondary_symptoms": ["bloating", "malaise", "headache"],
        "is_critical_emergency": False,
        "notes": "Acute inflammation of stomach lining triggered by NSAIDs, spicy food, or H. pylori, causing epigastric pain.",
        "description": "Acute Gastritis is an acute inflammatory irritation of the stomach mucosal lining, producing epigastric burning pain, nausea, bloating, and indigestion.",
        "precautions": [
            "Avoid NSAID painkillers (like ibuprofen) without stomach protection",
            "Eat smaller, more frequent meals rather than heavy dinners",
            "Limit spicy, heavily fried foods and acidic citrus juices",
            "Consult a gastroenterologist for H. pylori screening if symptoms persist"
        ]
    },
    {
        "disease": "Otitis Media",
        "disease_ar": "التهاب الأذن الوسطى",
        "canonical_display": "Otitis Media (Middle Ear Infection)",
        "specialty": "ENT",
        "specialty_ar": "الأنف والأذن والحنجرة",
        "urgency": "Normal",
        "epidemiology_prior": 0.75,  # moderate
        "hallmark_symptoms": ["ear_pain"],
        "core_symptoms": ["mild_fever", "headache", "dizziness"],
        "secondary_symptoms": ["loss_of_balance", "irritability", "nausea"],
        "is_critical_emergency": False,
        "notes": "Middle ear infection causing severe throbbing earache, temporary muffled hearing, and mild fever.",
        "description": "Otitis Media is an inflammation or infection of the middle ear space behind the eardrum, presenting with throbbing ear pain, fullness, and hearing dullness.",
        "precautions": [
            "Keep the affected ear completely dry during bathing",
            "Do NOT insert cotton swabs or sharp objects into the ear canal",
            "Apply a warm, dry compress to the outside of the ear for comfort",
            "Have an ENT doctor examine the tympanic membrane with an otoscope"
        ]
    },
    {
        "disease": "Conjunctivitis",
        "disease_ar": "الرمد والتهاب الملتحمة",
        "canonical_display": "Acute Conjunctivitis (Pink Eye)",
        "specialty": "Ophthalmology",
        "specialty_ar": "طب وجراحة العيون",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["redness_of_eyes", "irritation_in_eyes"],
        "core_symptoms": ["eye_redness", "watering_from_eyes"],
        "secondary_symptoms": ["blurred_and_distorted_vision", "itching"],
        "is_critical_emergency": False,
        "notes": "Infection or allergy of conjunctiva causing ocular redness, watery discharge, and gritty foreign body sensation.",
        "description": "Conjunctivitis (Pink Eye) is inflammation of the transparent membrane lining the eyelid and eyeball, producing redness, tearing, itching, and discharge.",
        "precautions": [
            "Wash hands thoroughly with soap before and after touching eyes",
            "Avoid rubbing the eyes to prevent spreading the infection",
            "Discontinue contact lens use until fully cleared by an ophthalmologist",
            "Use clean, separate towels and pillowcases daily"
        ]
    },
    {
        "disease": "Sciatica & Lumbar Disc",
        "disease_ar": "عرق النسا والانزلاق الغضروفي القطني",
        "canonical_display": "Sciatica & Lumbar Disc Herniation",
        "specialty": "Orthopedics",
        "specialty_ar": "جراحة العظام والمفاصل",
        "urgency": "Normal",
        "epidemiology_prior": 0.75,  # moderate
        "hallmark_symptoms": ["painful_walking", "back_pain"],
        "core_symptoms": ["hip_joint_pain", "weakness_in_limbs", "cramps"],
        "secondary_symptoms": ["movement_stiffness", "neck_pain", "muscle_weakness"],
        "is_critical_emergency": False,
        "notes": "Radicular pain traveling from lower back through hip and down the leg caused by sciatic nerve compression.",
        "description": "Sciatica refers to pain radiating along the sciatic nerve pathway from the lower back through the hip and buttock down each leg, usually due to a herniated disc.",
        "precautions": [
            "Avoid heavy lifting and bending forward at the waist",
            "Maintain correct spinal posture when sitting and use lumbar support",
            "Perform gentle hamstring and back mobility stretches as tolerated",
            "Consult an orthopedic or spine specialist for MRI imaging if pain persists"
        ]
    },
    {
        "disease": "Gout",
        "disease_ar": "النقرس والتهاب المفاصل النقرسي",
        "canonical_display": "Gouty Arthritis (Gout)",
        "specialty": "Rheumatology",
        "specialty_ar": "أمراض الروماتيزم والمناعة",
        "urgency": "Important",
        "epidemiology_prior": 0.75,  # moderate
        "hallmark_symptoms": ["joint_redness", "swelling_joints"],
        "core_symptoms": ["joint_pain", "painful_walking", "movement_stiffness"],
        "secondary_symptoms": ["high_fever", "chills"],
        "is_critical_emergency": False,
        "notes": "Acute monoarthritis caused by uric acid crystal deposits, commonly attacking the big toe or ankle with severe swelling.",
        "description": "Gout is a painful form of inflammatory arthritis caused by high uric acid levels in the bloodstream, resulting in sudden severe attacks of pain, swelling, and redness in joints.",
        "precautions": [
            "Limit high-purine foods including red meat, organ meats, and seafood",
            "Avoid sugary fructose-sweetened drinks and alcoholic beverages",
            "Drink plenty of water to help flush excess uric acid through kidneys",
            "Check serum uric acid levels and consult a rheumatologist"
        ]
    },
    {
        "disease": "Heat Exhaustion",
        "disease_ar": "الإجهاد الحراري وضربة الشمس",
        "canonical_display": "Heat Exhaustion & Sunstroke",
        "specialty": "Emergency Medicine",
        "specialty_ar": "طب الطوارئ والحالات الحرجة",
        "urgency": "Important",
        "epidemiology_prior": 0.75,  # moderate
        "hallmark_symptoms": ["heat_intolerance", "sweating"],
        "core_symptoms": ["dehydration", "dizziness", "headache", "nausea", "fatigue", "muscle_pain"],
        "secondary_symptoms": ["fast_heart_rate", "chills", "cramps"],
        "is_critical_emergency": False,
        "notes": "Thermoregulatory failure due to high environmental heat and dehydration, presenting with profuse sweating, dizziness, and cramps.",
        "description": "Heat Exhaustion is a heat-related illness that occurs after exposure to high temperatures and dehydration, causing heavy sweating, dizziness, and extreme weakness.",
        "precautions": [
            "Move immediately to an air-conditioned room or cool shaded area",
            "Sip cool water or electrolyte-balanced fluids slowly",
            "Loosen tight clothing and apply cool damp cloths to skin",
            "Seek emergency care immediately if confusion, fainting, or vomiting occurs"
        ]
    },
    {
        "disease": "Food Poisoning",
        "disease_ar": "التسمم الغذائي الحاد",
        "canonical_display": "Acute Food Poisoning",
        "specialty": "Gastroenterology",
        "specialty_ar": "أمراض الباطنة والجهاز الهضمي",
        "urgency": "Important",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["vomiting", "diarrhoea"],
        "core_symptoms": ["abdominal_cramps", "abdominal_pain", "nausea", "chills", "high_fever"],
        "secondary_symptoms": ["dehydration", "fatigue", "loss_of_appetite"],
        "is_critical_emergency": False,
        "notes": "Acute food-borne bacterial/toxin ingestion causing sudden explosive vomiting, watery diarrhea, and cramping.",
        "description": "Food Poisoning is illness caused by eating food contaminated with infectious organisms or toxins, marked by sudden nausea, vomiting, watery diarrhea, and fever.",
        "precautions": [
            "Sip oral rehydration salts (ORS) frequently to replace electrolytes",
            "Avoid solid food during acute vomiting, then reintroduce bland foods (BRAT)",
            "Do NOT use anti-motility drugs without professional physician approval",
            "Seek emergency evaluation if unable to keep fluids down or blood appears"
        ]
    },
    {
        "disease": "Anxiety & Panic Attack",
        "disease_ar": "نوبة هلع وقلق حاد",
        "canonical_display": "Acute Anxiety & Panic Attack",
        "specialty": "Psychiatry",
        "specialty_ar": "الطب النفسي وعلاج الإدمان",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["anxiety", "palpitations"],
        "core_symptoms": ["fast_heart_rate", "breathlessness", "sweating", "dizziness", "restlessness"],
        "secondary_symptoms": ["chest_pain", "cold_hands_and_feets", "headache", "shivering"],
        "is_critical_emergency": False,
        "notes": "Acute surge of intense fear accompanied by tachycardia, hyperventilation, sweating, and subjective shortness of breath.",
        "description": "A Panic Attack is a sudden episode of intense fear that triggers severe physical reactions including racing heartbeat, trembling, hyperventilation, and dizziness.",
        "precautions": [
            "Practice diaphragmatic slow box-breathing (inhale 4s, hold 4s, exhale 4s)",
            "Remind yourself that panic attacks are temporary and not life-threatening",
            "Limit caffeine, energy drinks, and stimulant intake",
            "Consult a licensed psychiatrist or psychologist for cognitive behavioral guidance"
        ]
    },
    {
        "disease": "Acute Bronchitis",
        "disease_ar": "التهاب الشعب الهوائية الحاد",
        "canonical_display": "Acute Bronchitis",
        "specialty": "Pulmonology",
        "specialty_ar": "الأمراض الصدرية والجهاز التنفسي",
        "urgency": "Normal",
        "epidemiology_prior": 1.0,  # common
        "hallmark_symptoms": ["cough", "phlegm"],
        "core_symptoms": ["chest_pain", "breathlessness", "mild_fever", "malaise", "throat_irritation"],
        "secondary_symptoms": ["fatigue", "chills"],
        "is_critical_emergency": False,
        "notes": "Acute lower respiratory inflammation of bronchi following a viral cold, characterized by persistent productive cough.",
        "description": "Acute Bronchitis is inflammation of the lining of your bronchial tubes, which carry air to and from your lungs, leading to a persistent cough with mucus.",
        "precautions": [
            "Get plenty of rest and drink warm herbal fluids to soothe bronchi",
            "Use a cool-mist humidifier in your bedroom",
            "Avoid exposure to tobacco smoke, dust, and cold damp air",
            "Consult a pulmonologist if cough lasts more than 3 weeks or wheezing occurs"
        ]
    }
]

# ── 2. Clinical Profiles for Existing 41 Diseases ─────────────────────────────
EXISTING_41_HALLMARKS = {
    "(vertigo) Paroymsal  Positional Vertigo": {
        "hallmarks": ["spinning_movements", "loss_of_balance"],
        "core": ["unsteadiness", "nausea", "vomiting", "headache"],
        "secondary": ["dizziness"],
        "prior": 0.75, "is_critical": False
    },
    "AIDS": {
        "hallmarks": ["muscle_wasting", "patches_in_throat"],
        "core": ["high_fever", "extra_marital_contacts"],
        "secondary": ["fatigue"],
        "prior": 0.35, "is_critical": False
    },
    "Acne": {
        "hallmarks": ["blackheads", "pus_filled_pimples"],
        "core": ["skin_rash", "scurring"],
        "secondary": ["nodal_skin_eruptions"],
        "prior": 1.0, "is_critical": False
    },
    "Alcoholic hepatitis": {
        "hallmarks": ["history_of_alcohol_consumption", "distention_of_abdomen"],
        "core": ["abdominal_pain", "vomiting", "yellowish_skin", "swelling_of_stomach"],
        "secondary": ["fluid_overload"],
        "prior": 0.35, "is_critical": False
    },
    "Allergy": {
        "hallmarks": ["continuous_sneezing", "watering_from_eyes"],
        "core": ["chills", "shivering"],
        "secondary": ["skin_rash"],
        "prior": 1.0, "is_critical": False
    },
    "Arthritis": {
        "hallmarks": ["movement_stiffness", "swelling_joints"],
        "core": ["muscle_weakness", "stiff_neck", "painful_walking"],
        "secondary": ["joint_pain"],
        "prior": 0.75, "is_critical": False
    },
    "Bronchial Asthma": {
        "hallmarks": ["breathlessness", "cough"],
        "core": ["high_fever", "mucoid_sputum"],
        "secondary": ["fatigue", "family_history"],
        "prior": 0.75, "is_critical": False
    },
    "Cervical spondylosis": {
        "hallmarks": ["neck_pain", "back_pain"],
        "core": ["weakness_in_limbs", "dizziness"],
        "secondary": ["loss_of_balance"],
        "prior": 0.75, "is_critical": False
    },
    "Chicken pox": {
        "hallmarks": ["blister", "red_spots_over_body"],
        "core": ["skin_rash", "fatigue", "lethargy", "high_fever", "headache", "loss_of_appetite", "mild_fever", "swelled_lymph_nodes", "malaise"],
        "secondary": ["itching"],
        "prior": 0.75, "is_critical": False
    },
    "Chronic cholestasis": {
        "hallmarks": ["yellowing_of_eyes", "loss_of_appetite"],
        "core": ["itching", "vomiting", "yellowish_skin", "nausea", "abdominal_pain"],
        "secondary": ["fatigue"],
        "prior": 0.35, "is_critical": False
    },
    "Common Cold": {
        "hallmarks": ["continuous_sneezing", "runny_nose"],
        "core": ["chills", "fatigue", "cough", "high_fever", "headache", "swelled_lymph_nodes", "malaise", "phlegm", "throat_irritation", "redness_of_eyes", "sinus_pressure", "loss_of_smell", "muscle_pain"],
        "secondary": ["chest_pain"],
        "prior": 1.0, "is_critical": False
    },
    "Dengue": {
        "hallmarks": ["pain_behind_the_eyes", "red_spots_over_body"],
        "core": ["skin_rash", "chills", "joint_pain", "vomiting", "fatigue", "high_fever", "headache", "nausea", "loss_of_appetite", "back_pain", "muscle_pain"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    },
    "Diabetes ": {
        "hallmarks": ["polyuria", "increased_appetite"],
        "core": ["fatigue", "weight_loss", "restlessness", "lethargy", "irregular_sugar_level", "blurred_and_distorted_vision", "obesity", "excessive_hunger"],
        "secondary": ["dry_lips", "internal_itching"],
        "prior": 1.0, "is_critical": False
    },
    "Dimorphic hemmorhoids(piles)": {
        "hallmarks": ["pain_during_bowel_movements", "pain_in_anal_region"],
        "core": ["constipation", "bloody_stool", "irritation_in_anal_region"],
        "secondary": ["internal_itching"],
        "prior": 1.0, "is_critical": False
    },
    "Drug Reaction": {
        "hallmarks": ["itching", "skin_rash"],
        "core": ["stomach_pain", "burning_micturition", "spotting_ urination"],
        "secondary": ["chills"],
        "prior": 0.75, "is_critical": False
    },
    "Fungal infection": {
        "hallmarks": ["itching", "skin_rash"],
        "core": ["nodal_skin_eruptions", "dischromic _patches"],
        "secondary": ["internal_itching"],
        "prior": 1.0, "is_critical": False
    },
    "GERD": {
        "hallmarks": ["acidity", "stomach_pain"],
        "core": ["ulcers_on_tongue", "vomiting", "cough", "chest_pain", "indigestion"],
        "secondary": ["fatigue"],
        "prior": 1.0, "is_critical": False
    },
    "Gastroenteritis": {
        "hallmarks": ["vomiting", "diarrhoea"],
        "core": ["sunken_eyes", "dehydration"],
        "secondary": ["cramps"],
        "prior": 1.0, "is_critical": False
    },
    "Heart attack": {
        "hallmarks": ["chest_pain", "breathlessness"],
        "core": ["vomiting", "sweating"],
        "secondary": ["fast_heart_rate"],
        "prior": 0.35, "is_critical": True
    },
    "Hepatitis B": {
        "hallmarks": ["receiving_blood_transfusion", "yellowing_of_eyes"],
        "core": ["itching", "fatigue", "lethargy", "yellowish_skin", "dark_urine", "loss_of_appetite", "abdominal_pain"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    },
    "Hepatitis C": {
        "hallmarks": ["family_history", "yellowing_of_eyes"],
        "core": ["fatigue", "yellowish_skin", "nausea", "loss_of_appetite"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    },
    "Hepatitis D": {
        "hallmarks": ["joint_pain", "vomiting"],
        "core": ["fatigue", "yellowish_skin", "dark_urine", "nausea", "loss_of_appetite", "abdominal_pain", "yellowing_of_eyes"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    },
    "Hepatitis E": {
        "hallmarks": ["acute_liver_failure", "coma"],
        "core": ["joint_pain", "vomiting", "fatigue", "high_fever", "yellowish_skin", "dark_urine", "nausea", "loss_of_appetite", "abdominal_pain", "yellowing_of_eyes", "stomach_bleeding"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    },
    "Hypertension ": {
        "hallmarks": ["headache", "dizziness"],
        "core": ["chest_pain", "loss_of_balance", "lack_of_concentration"],
        "secondary": ["fast_heart_rate"],
        "prior": 1.0, "is_critical": False
    },
    "Hyperthyroidism": {
        "hallmarks": ["weight_loss", "restlessness"],
        "core": ["fatigue", "mood_swings", "sweating", "diarrhoea", "fast_heart_rate", "excessive_hunger", "muscle_weakness", "irritability", "abnormal_menstruation"],
        "secondary": ["enlarged_thyroid"],
        "prior": 0.75, "is_critical": False
    },
    "Hypoglycemia": {
        "hallmarks": ["sweating", "palpitations"],
        "core": ["vomiting", "headache", "nausea", "blurred_and_distorted_vision", "excessive_hunger", "slurred_speech", "irritability", "shivering"],
        "secondary": ["anxiety"],
        "prior": 0.35, "is_critical": True
    },
    "Hypothyroidism": {
        "hallmarks": ["weight_gain", "cold_hands_and_feets"],
        "core": ["fatigue", "mood_swings", "lethargy", "dizziness", "puffy_face_and_eyes", "enlarged_thyroid", "brittle_nails", "swollen_extremeties", "depression", "irritability", "abnormal_menstruation"],
        "secondary": ["malaise"],
        "prior": 0.75, "is_critical": False
    },
    "Impetigo": {
        "hallmarks": ["yellow_crust_ooze", "red_sore_around_nose"],
        "core": ["skin_rash", "high_fever", "blister"],
        "secondary": ["itching"],
        "prior": 0.75, "is_critical": False
    },
    "Jaundice": {
        "hallmarks": ["yellowish_skin", "yellowing_of_eyes"],
        "core": ["itching", "vomiting", "fatigue", "weight_loss", "high_fever", "dark_urine", "abdominal_pain"],
        "secondary": ["loss_of_appetite"],
        "prior": 0.75, "is_critical": False
    },
    "Malaria": {
        "hallmarks": ["chills", "shivering"],
        "core": ["vomiting", "high_fever", "sweating", "headache", "nausea", "muscle_pain", "diarrhoea"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    },
    "Migraine": {
        "hallmarks": ["headache", "visual_disturbances"],
        "core": ["acidity", "indigestion", "blurred_and_distorted_vision", "excessive_hunger", "stiff_neck", "depression", "irritability"],
        "secondary": ["nausea"],
        "prior": 1.0, "is_critical": False
    },
    "Osteoarthristis": {
        "hallmarks": ["joint_pain", "knee_pain"],
        "core": ["neck_pain", "swelling_joints", "painful_walking"],
        "secondary": ["hip_joint_pain"],
        "prior": 1.0, "is_critical": False
    },
    "Paralysis (brain hemorrhage)": {
        "hallmarks": ["weakness_of_one_body_side", "altered_sensorium"],
        "core": ["vomiting", "headache"],
        "secondary": ["slurred_speech"],
        "prior": 0.35, "is_critical": True
    },
    "Peptic ulcer diseae": {
        "hallmarks": ["stomach_pain", "loss_of_appetite"],
        "core": ["vomiting", "indigestion", "passage_of_gases", "abdominal_pain"],
        "secondary": ["internal_itching"],
        "prior": 0.75, "is_critical": False
    },
    "Pneumonia": {
        "hallmarks": ["cough", "breathlessness"],
        "core": ["chills", "fatigue", "high_fever", "sweating", "malaise", "phlegm", "chest_pain", "fast_heart_rate", "rusty_sputum"],
        "secondary": ["shivering"],
        "prior": 0.75, "is_critical": False
    },
    "Psoriasis": {
        "hallmarks": ["silver_like_dusting", "small_dents_in_nails"],
        "core": ["skin_rash", "joint_pain", "skin_peeling", "inflammatory_nails"],
        "secondary": ["itching"],
        "prior": 0.75, "is_critical": False
    },
    "Tuberculosis": {
        "hallmarks": ["blood_in_sputum", "phlegm"],
        "core": ["chills", "vomiting", "fatigue", "weight_loss", "cough", "high_fever", "breathlessness", "sweating", "loss_of_appetite", "mild_fever", "swelled_lymph_nodes", "malaise", "chest_pain"],
        "secondary": ["chest_pain"],
        "prior": 0.35, "is_critical": False
    },
    "Typhoid": {
        "hallmarks": ["toxic_look_(typhos)", "belly_pain"],
        "core": ["chills", "vomiting", "fatigue", "high_fever", "headache", "nausea", "constipation", "diarrhoea"],
        "secondary": ["abdominal_pain"],
        "prior": 0.35, "is_critical": False
    },
    "Urinary tract infection": {
        "hallmarks": ["burning_micturition", "bladder_discomfort"],
        "core": ["foul_smell_of urine", "continuous_feel_of_urine"],
        "secondary": ["dark_urine"],
        "prior": 1.0, "is_critical": False
    },
    "Varicose veins": {
        "hallmarks": ["prominent_veins_on_calf", "swollen_blood_vessels"],
        "core": ["fatigue", "cramps", "bruising", "obesity", "swollen_legs"],
        "secondary": ["swollen_extremeties"],
        "prior": 1.0, "is_critical": False
    },
    "hepatitis A": {
        "hallmarks": ["yellowish_skin", "yellowing_of_eyes"],
        "core": ["joint_pain", "vomiting", "dark_urine", "nausea", "loss_of_appetite", "abdominal_pain", "diarrhoea", "mild_fever", "muscle_pain"],
        "secondary": ["malaise"],
        "prior": 0.35, "is_critical": False
    }
}

# ── 3. New Canonical Symptoms to Index ─────────────────────────────────────────
NEW_CANONICAL_SYMPTOMS = {
    "abdominal_cramps": 4,
    "bloating": 2,
    "sore_throat": 3,
    "difficulty_swallowing": 5,
    "ear_pain": 4,
    "eye_redness": 3,
    "flank_pain": 5,
    "pale_skin": 3,
    "joint_redness": 4,
    "heat_intolerance": 3
}


def build_clinical_profiles():
    print("=" * 70)
    print("  STEP 1: EXPANDING CLINICAL DISEASE PROFILES (55 TOTAL DISEASES)")
    print("=" * 70)

    # 1. Load existing disease map
    disease_map_path = os.path.join(PROCESSED_DIR, "disease_map.csv")
    df_dm = pd.read_csv(disease_map_path)
    existing_map = {row["disease"]: row for _, row in df_dm.iterrows()}

    # 2. Load canonical display and Arabic names
    from canonical_data import CANONICAL_DISEASE_DISPLAY, DISEASE_NAMES_AR

    profiles = []

    # Process 41 Existing Diseases
    for d_name, info in EXISTING_41_HALLMARKS.items():
        dm_row = existing_map.get(d_name, {})
        spec = str(dm_row.get("specialty", "Internal Medicine")).strip()
        urg = str(dm_row.get("urgency", "Normal")).strip()
        canonical_disp = CANONICAL_DISEASE_DISPLAY.get(d_name.strip(), d_name.strip())
        d_ar = DISEASE_NAMES_AR.get(canonical_disp, d_name)

        profiles.append({
            "disease": d_name,
            "disease_ar": d_ar,
            "canonical_display": canonical_disp,
            "specialty": spec,
            "specialty_ar": "عام / تخصصي",
            "urgency": urg,
            "epidemiology_prior": info["prior"],
            "hallmark_symptoms": ";".join(info["hallmarks"]),
            "core_symptoms": ";".join(info["core"]),
            "secondary_symptoms": ";".join(info["secondary"]),
            "is_critical_emergency": info["is_critical"],
            "notes": str(dm_row.get("notes", f"Clinical profile for {d_name}"))
        })

    # Process 14 New Diseases
    for item in NEW_DISEASES_DATA:
        profiles.append({
            "disease": item["disease"],
            "disease_ar": item["disease_ar"],
            "canonical_display": item["canonical_display"],
            "specialty": item["specialty"],
            "specialty_ar": item["specialty_ar"],
            "urgency": item["urgency"],
            "epidemiology_prior": item["epidemiology_prior"],
            "hallmark_symptoms": ";".join(item["hallmark_symptoms"]),
            "core_symptoms": ";".join(item["core_symptoms"]),
            "secondary_symptoms": ";".join(item["secondary_symptoms"]),
            "is_critical_emergency": item["is_critical_emergency"],
            "notes": item["notes"]
        })

    df_profiles = pd.DataFrame(profiles)
    profiles_csv_path = os.path.join(PROCESSED_DIR, "clinical_disease_profiles.csv")
    df_profiles.to_csv(profiles_csv_path, index=False, encoding="utf-8-sig")
    print(f"✅ Generated {profiles_csv_path} with {len(df_profiles)} total diseases.")

    # 3. Synchronize disease_map.csv
    map_rows = []
    for _, r in df_profiles.iterrows():
        map_rows.append({
            "disease": r["disease"],
            "specialty": r["specialty"],
            "urgency": r["urgency"],
            "notes": r["notes"]
        })
    df_new_map = pd.DataFrame(map_rows)
    df_new_map.to_csv(disease_map_path, index=False, encoding="utf-8")
    print(f"✅ Updated {disease_map_path} with {len(df_new_map)} diseases.")

    # 4. Synchronize symptom_Description.csv
    desc_path = os.path.join(RAW_SEV_DIR, "symptom_Description.csv")
    df_desc = pd.read_csv(desc_path)
    existing_desc = dict(zip(df_desc["Disease"], df_desc["Description"]))
    for item in NEW_DISEASES_DATA:
        existing_desc[item["disease"]] = item["description"]
    df_new_desc = pd.DataFrame([{"Disease": k, "Description": v} for k, v in existing_desc.items()])
    df_new_desc.to_csv(desc_path, index=False, encoding="utf-8")
    print(f"✅ Updated {desc_path} with {len(df_new_desc)} descriptions.")

    # 5. Synchronize symptom_precaution.csv
    prec_path = os.path.join(RAW_SEV_DIR, "symptom_precaution.csv")
    df_prec = pd.read_csv(prec_path)
    existing_prec = {}
    for _, r in df_prec.iterrows():
        existing_prec[r["Disease"]] = [r.get(f"Precaution_{i}", "") for i in range(1, 5)]

    for item in NEW_DISEASES_DATA:
        existing_prec[item["disease"]] = item["precautions"]

    prec_rows = []
    for d, plist in existing_prec.items():
        prec_rows.append({
            "Disease": d,
            "Precaution_1": plist[0] if len(plist) > 0 else "",
            "Precaution_2": plist[1] if len(plist) > 1 else "",
            "Precaution_3": plist[2] if len(plist) > 2 else "",
            "Precaution_4": plist[3] if len(plist) > 3 else ""
        })
    df_new_prec = pd.DataFrame(prec_rows)
    df_new_prec.to_csv(prec_path, index=False, encoding="utf-8")
    print(f"✅ Updated {prec_path} with {len(df_new_prec)} precaution sets.")

    # 6. Synchronize symptom_severity_clean.csv (deduplicated + 10 new symptoms)
    sev_path = os.path.join(PROCESSED_DIR, "symptom_severity_clean.csv")
    df_sev = pd.read_csv(sev_path)
    sev_map = dict(zip(df_sev["symptom"], df_sev["weight"]))
    for sym, w in NEW_CANONICAL_SYMPTOMS.items():
        sev_map[sym] = w
    # Ensure fluid_overload has a single canonical weight
    sev_map["fluid_overload"] = 4
    sev_rows = [{"symptom": k, "weight": int(v)} for k, v in sorted(sev_map.items())]
    df_new_sev = pd.DataFrame(sev_rows)
    df_new_sev.to_csv(sev_path, index=False, encoding="utf-8")
    print(f"✅ Updated {sev_path} with {len(df_new_sev)} canonical symptoms.")

    # 7. Synchronize src/canonical_data.py
    canon_py_path = os.path.join(ROOT, "src", "canonical_data.py")
    with open(canon_py_path, "r", encoding="utf-8") as f:
        canon_code = f.read()

    # Build update code snippet for canonical data
    for item in NEW_DISEASES_DATA:
        d_raw = item["disease"]
        d_disp = item["canonical_display"]
        d_ar = item["disease_ar"]

        if f'"{d_raw}":' not in canon_code:
            # Insert into CANONICAL_DISEASE_DISPLAY
            target_disp = 'CANONICAL_DISEASE_DISPLAY = {'
            replacement_disp = f'CANONICAL_DISEASE_DISPLAY = {{\n    "{d_raw}": "{d_disp}",'
            canon_code = canon_code.replace(target_disp, replacement_disp, 1)

        if f'"{d_disp}":' not in canon_code:
            # Insert into DISEASE_NAMES_AR
            target_ar = 'DISEASE_NAMES_AR = {'
            replacement_ar = f'DISEASE_NAMES_AR = {{\n    "{d_disp}": "{d_ar}",'
            canon_code = canon_code.replace(target_ar, replacement_ar, 1)

    with open(canon_py_path, "w", encoding="utf-8") as f:
        f.write(canon_code)
    print(f"✅ Updated {canon_py_path} with bilingual mappings for all 55 diseases.")


if __name__ == "__main__":
    build_clinical_profiles()
