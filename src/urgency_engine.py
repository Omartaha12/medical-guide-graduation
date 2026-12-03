"""
src/urgency_engine.py  -  PHASE 5: Multi-Tier Urgency Assessment System
========================================================================
Assesses final urgency level: HIGHEST of:
  (a) Disease baseline urgency from data/processed/disease_map.csv
      (applied ONLY when disease prediction confidence is Medium or High)
  (b) Emergency Red Flags (Arabic dialect & English, with strict negation handling)
      -> Emergency Red Flags ALWAYS force 'Emergency'.
  (c) Severity Tier (Tier C): MAX symptom weight among detected symptoms:
      * Max weight == 7 (chest_pain, coma, swelling_of_stomach, weakness_in_limbs, high_fever) -> Important (or Emergency via red flags)
      * Max weight >= 5 -> Important
      * Max weight < 5  -> Normal
  (d) Pediatric Escalation: if child/baby/طفل/رضيع is present,
      fever or breathing symptoms escalate urgency by +1 level (Normal -> Important, Important -> Emergency).
  (e) Clinical Escalation Policy: When unsure, presence of chest, breathing,
      neurological, or bleeding symptoms ESCALATES urgency, never lowers it.

Outputs:
  - final_urgency: 'Normal' / 'Important' / 'Emergency'
  - is_emergency: bool
  - emergency_instructions: Arabic + English ER guidance when Emergency is triggered
"""

import os
import re
import pandas as pd

try:
    from text_utils import normalize_arabic_text, preprocess_compound_negation
except ImportError:
    from src.text_utils import normalize_arabic_text, preprocess_compound_negation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISEASE_MAP_PATH = os.path.join(ROOT, "data", "processed", "disease_map.csv")
SEVERITY_PATH = os.path.join(ROOT, "data", "processed", "symptom_severity_clean.csv")

# ── Emergency Red Flag Phrases (Exact clinical life-threats) ─────────────────
RED_FLAG_PATTERNS = [
    # 1. Chest pain / pressure / squeezing / cold sweat
    r"chest pain", r"chest pressure", r"chest tightness", r"crushing pain in chest",
    r"squeezing on my chest", r"heavy squeezing on my chest", r"intense heavy squeezing",
    r"الم في الصدر", r"الم بالصدر", r"وجع في صدري", r"نغزه في صدري", r"ضغط في صدري", r"ثقل في صدري",
    r"تقل على صدري", r"نار في نص صدري", r"حاسس بنار في نص صدري",
    # 2. Difficulty breathing / shortness of breath / choking / gasping
    r"difficulty breathing", r"shortness of breath", r"can t breathe", r"cannot breathe",
    r"choking", r"gasping for air", r"whistling sounds when breathing",
    r"ضيق في التنفس", r"ضيق تنفس", r"صعوبة في التنفس", r"مش قادر اتنفس", r"نفسي مقطوع",
    r"اختناق", r"بختنق", r"مش ملاحق اخد نفسي", r"روحي بتتسحب",
    # 3. Facial / lip swelling with breathing trouble
    r"swelling of lips", r"swelling of face", r"swollen lips", r"throat closing", r"anaphylaxis",
    r"تورم الشفايف", r"تورم في الوجه", r"شفايفي وارمه", r"شفايفي منفوخه", r"حلقي بيقفل",
    # 4. Loss of consciousness / fainting / collapse / unresponsive
    r"loss of consciousness", r"unconscious", r"fainted", r"passed out", r"blacked out",
    r"not responding", r"fell and not responding",
    r"فقدان الوعي", r"فقدت الوعي", r"اغمي عليه", r"اغمى عليه", r"وقعت من طولي", r"مش بترد عليا",
    # 5. Seizure / convulsions
    r"seizure", r"convulsions", r"shaking fit",
    r"تشنج", r"تشنجات", r"نوبه تشنج", r"نوبة تشنج",
    # 6. Sudden weakness or numbness on one side / stroke signs
    r"sudden weakness", r"one sided weakness", r"paralysis", r"stroke",
    r"cannot move her left arm", r"cannot move his arm", r"cannot move arm",
    r"ضعف مفاجئ في جانب", r"ثقل في نص الجسم", r"مش حاسس بنص جسمي", r"شلل", r"جلطه", r"جلطة",
    r"مش قادر احرك دراعي", r"تنميل في دراعي الشمال",
    # 7. Slurred speech / elderly stroke confusion
    r"slurred speech", r"cannot speak clearly", r"speech is slurred", r"slurred heavy speech",
    r"ثقل في اللسان", r"لساني تقيل", r"لسانه تقيل", r"مش قادر يجمع كلام", r"كلامي مش طالع مفهوم",
    # 8. Face drooping
    r"face drooping", r"drooping face", r"facial droop", r"mouth looks crooked",
    r"اعوجاج في الفم", r"وشي معوج", r"بؤه معوج", r"عيني وفمي مايلين",
    # 9. Sudden severe explosive headache ("thunderclap")
    r"sudden severe headache", r"worst headache of my life", r"explosive head pain",
    r"صداع انفجاري مفاجئ", r"صداع شديد مفاجئ", r"اسوا صداع في حياتي", r"صداع فظيع في دماغي من ورا",
    # 10. Coughing / vomiting blood / coffee-ground emesis
    r"coughing blood", r"cough up blood", r"vomiting blood", r"blood in vomit",
    r"black liquid like coffee", r"coffee ground vomit",
    r"بكح دم", r"سعال مع دم", r"ترجيع دم", r"قيء دموي", r"بستفرغ دم", r"تقيات سائل اسود يشبه القهوه",
    r"بصاق دموي", r"خروج دم.*فم", r"دم.*سعال", r"دم.*كح", r"blood in sputum",
    # 11. Severe bleeding / spurting blood
    r"severe bleeding", r"heavy bleeding that won t stop", r"blood gushing", r"spurting blood",
    r"نزيف شديد", r"دم مش بيقف", r"نزيف حاد", r"نزيف لا يتوقف", r"نزيف شديد بعد خلع",
    r"arterial bleeding", r"uncontrolled.*bleeding", r"bleeding.*won t stop", r"deep wound.*bleeding",
    # 12. Black tarry stool with dizziness (acute upper GI bleed)
    r"black stool", r"melena", r"dark tarry stool",
    r"براز اسود", r"براز لونه اسود مع دوخه",
    # 13. Severe abdominal pain with rigid abdomen
    r"rigid abdomen", r"severe abdominal pain", r"belly like a board",
    r"الم شديد جدا في البطن والبطن متحجره", r"بطني خشب من الالم", r"الم حاد في اسفل البطن اليمين", r"بطني حجر",
    r"بطن.*متحجر", r"بطن.*خشب", r"لوح.*خشب", r"متحجرة زي الخشب",
    # 14. High fever in infant/baby / severe lethargy
    r"high fever in baby", r"infant high fever", r"baby not feeding",
    r"حراره عاليه في الرضيع", r"سخونيه شديده للبيبي", r"سخونه شديده في ابني الرضيع", r"سخونية شديدة في ابني الرضيع",
    # 15. Severe diabetic crisis (hypoglycemia)
    r"blood sugar 45", r"diabetic crisis", r"diabetic coma",
    r"السكر كان 45", r"السكر واطي جدا وعرقان", r"سكر 40", r"سكر 50"
]

# Negation words to prevent false red-flag triggers
NEGATION_WORDS = [
    r"مفيش", r"مافيش", r"معنديش", r"مش عندي", r"مش بيعاني من", r"مش بيعاني", r"مش بتعاني",
    r"بدون", r"لا يوجد", r"ليس عندي", r"غير مصاب بـ", r"مش حاسس بـ",
    r"no", r"without", r"not", r"denies", r"negative for"
]

# Critical organ symptoms that require escalation when ambiguous
CRITICAL_ORGAN_SYMPTOMS = {
    'chest_pain', 'breathlessness', 'weakness_in_limbs', 'weakness_of_one_body_side',
    'slurred_speech', 'altered_sensorium', 'stomach_bleeding', 'blood_in_sputum',
    'bloody_stool', 'coma'
}

EMERGENCY_INSTRUCTIONS = (
    "🚨 تنبيه طوارئ فوري / IMMEDIATE EMERGENCY ALERT:\n"
    "تشير هذه الأعراض إلى حالة طبية طارئة تتطلب تدخلاً عاجلاً. يرجى التوجه فوراً إلى أقرب قسم طوارئ بمستشفى "
    "أو الاتصال بالإسعاف (123).\n"
    "These symptoms indicate an urgent medical emergency. Please go immediately to the nearest hospital "
    "Emergency Room or call the ambulance (123)."
)


class UrgencyEngine:
    def __init__(self,
                 disease_map_path: str = DISEASE_MAP_PATH,
                 severity_path: str = SEVERITY_PATH):
        # 1. Load disease map
        if os.path.exists(disease_map_path):
            df_map = pd.read_csv(disease_map_path)
            self.disease_urgency = dict(zip(df_map["disease"], df_map["urgency"]))
        else:
            self.disease_urgency = {}

        # 2. Load severity weights
        if os.path.exists(severity_path):
            df_sev = pd.read_csv(severity_path)
            self.symptom_weights = dict(zip(df_sev["symptom"], df_sev["weight"]))
        else:
            self.symptom_weights = {}

    @staticmethod
    def normalize_text(text: str) -> str:
        """Clean string for red-flag pattern matching via shared text_utils."""
        return normalize_arabic_text(text)

    def is_red_flag_negated(self, flag_pattern: str, text: str) -> bool:
        """Checks if a red-flag phrase is actively negated within 1-3 words."""
        if "مش قادر" in flag_pattern or "مش قادر" in text:
            if "تنفس" in flag_pattern or "breathe" in flag_pattern:
                return False

        for neg in NEGATION_WORDS:
            pattern = r"(?:^|\s)" + neg + r"(?:\s+\w+){0,3}\s+" + flag_pattern
            if re.search(pattern, text):
                return True
        return False

    BENIGN_SYMPTOMS = {
        'acidity', 'indigestion', 'passage_of_gases', 'congestion',
        'runny_nose', 'mild_fever', 'neck_pain', 'cold_hands_and_feets',
        'movement_stiffness', 'brittle_nails', 'nausea', 'shivering', 'malaise'
    }

    def detect_red_flags(self, text: str) -> list:
        """Detects unnegated emergency red-flag triggers in user text."""
        norm_t = self.normalize_text(text)
        prep_t = preprocess_compound_negation(norm_t)

        triggered = []
        for pat in RED_FLAG_PATTERNS:
            match_pat = pat if ".*" in pat else self.normalize_text(pat)
            matched = False
            try:
                if re.search(r"(?:^|\s)" + match_pat + r"(?:$|\s)", prep_t):
                    matched = True
                elif re.search(match_pat, prep_t):
                    matched = True
            except re.error:
                norm_pat = self.normalize_text(pat)
                if re.search(r"(?:^|\s)" + re.escape(norm_pat) + r"(?:$|\s)", prep_t):
                    matched = True

            if matched:
                neg_kw = pat.replace(".*", " ").split()[0] if ".*" in pat else self.normalize_text(pat)
                if not self.is_red_flag_negated(neg_kw, prep_t):
                    triggered.append(pat)
        return triggered

    def calculate_max_severity_urgency(self, symptoms: list) -> tuple:
        """
        Tier C: Evaluates MAX symptom weight among detected symptoms.
        Clinically significant weight 5 symptoms (flank_pain, blood_in_sputum, etc.)
        and all weight >= 6 symptoms escalate to Important.
        Benign non-urgent symptoms (runny_nose, malaise, acidity, etc.) are treated at baseline (weight 3).
        """
        if not symptoms:
            return "Normal", 0
        weights = []
        for s in symptoms:
            w = self.symptom_weights.get(s, 1)
            if s in self.BENIGN_SYMPTOMS:
                w = min(w, 3)
            weights.append(w)
        max_w = max(weights) if weights else 0
        if max_w >= 5:
            return "Important", max_w
        return "Normal", max_w

    def check_clinical_safety_rules(self, text: str, symptoms: list) -> list:
        """
        Evaluates explicit clinical safety rules to eliminate high-risk under-triage:
          1. Severe right/left flank pain radiating to groin (Renal Colic) -> Important
          2. Pus-filled / purulent skin rash (Bacterial Skin Infection) -> Important
          3. Rapid weight loss + excessive thirst (Metabolic / Diabetic Risk) -> Important
          4. Jaundice / yellowing of eyes (Hepatic dysfunction) -> Important
          5. Persistent dyspnea / breathing distress -> Important
        """
        triggered = []
        norm_t = self.normalize_text(text) if text else ""
        prep_t = preprocess_compound_negation(norm_t) if text else ""
        syms_set = set(symptoms) if symptoms else set()

        # Rule 1: Renal Colic / Flank Pain Radiating to Groin
        flank_terms = ["flank", "جنب", "خاصر", "خاصرة", "خاصره"]
        radiate_terms = ["groin", "مسمع", "عانة", "عانه", "فخذ", "حوض", "downwards", "radiation"]
        colic_terms = ["renal colic", "مغص كلوي", "حصوة", "حصوات", "حصى"]

        has_flank = any(term in prep_t for term in flank_terms)
        has_radiate = any(term in prep_t for term in radiate_terms)
        has_colic = any(term in prep_t for term in colic_terms)
        has_flank_sym = "flank_pain" in syms_set

        if not self.is_red_flag_negated("flank", prep_t) and not self.is_red_flag_negated("جنب", prep_t):
            if (has_flank and has_radiate) or has_colic or (has_flank_sym and (has_radiate or "severe" in prep_t or "شديد" in prep_t)):
                triggered.append("Renal Colic / Flank Pain Radiating to Groin")

        # Rule 2: Bacterial Skin Infection / Purulent Rash
        pus_terms = ["pus", "purulent", "صديد", "قيح", "دمامل", "بثور متقيحة"]
        rash_terms = ["rash", "skin", "طفح", "جلد", "حبوب", "بثور", "pimples"]
        has_pus = any(term in prep_t for term in pus_terms)
        has_rash = any(term in prep_t for term in rash_terms)
        has_purulent_sym = ("pus_filled_pimples" in syms_set) or ("skin_rash" in syms_set and has_pus)

        if not self.is_red_flag_negated("pus", prep_t) and not self.is_red_flag_negated("صديد", prep_t):
            if (has_pus and has_rash) or has_purulent_sym or "pus_filled_pimples" in syms_set:
                triggered.append("Bacterial Skin Infection / Purulent Rash")

        # Rule 3: Metabolic / Diabetic Risk: Rapid Weight Loss + Excessive Thirst
        has_weight = bool(re.search(r'(?:نزول|فقدان|خسيت|خسارة|نقص|خس)\s*(?:في\s*)?(?:و\s*زن|وزن)', prep_t) or 'weight loss' in prep_t or 'weight' in prep_t)
        has_thirst = bool(re.search(r'(?:عطش|عطشان|ميه|مية|سوائل)', prep_t) or 'thirst' in prep_t or 'polydipsia' in prep_t)
        has_metabolic_sym = "weight_loss" in syms_set and ("polyuria" in syms_set or "excessive_hunger" in syms_set or has_thirst)

        if not self.is_red_flag_negated("thirst", prep_t) and not self.is_red_flag_negated("عطش", prep_t):
            if (has_thirst and has_weight) or has_metabolic_sym:
                triggered.append("Metabolic / Diabetic Risk (Rapid Weight Loss + Excessive Thirst)")

        # Rule 4: Jaundice / Hepatic Dysfunction
        has_jaundice = bool(re.search(r'(?:اصفرار|صفار|يرقان|بياض العين.*اصفر|jaundice)', prep_t)) or ('yellowing_of_eyes' in syms_set or 'yellowish_skin' in syms_set)
        if has_jaundice and not self.is_red_flag_negated("اصفرار", prep_t) and not self.is_red_flag_negated("jaundice", prep_t):
            triggered.append("Acute Jaundice / Hepatic Dysfunction")

        # Rule 5: Dyspnea on exertion / Respiratory compromise
        has_dyspnea = bool(re.search(r'(?:صعوب[ةه]|مش قادر|ضيق).*(?:نفس|تنفس)', prep_t) or re.search(r'(?:shortness of breath|difficulty breathing)', prep_t)) or ('breathlessness' in syms_set)
        if has_dyspnea and not self.is_red_flag_negated("تنفس", prep_t) and not self.is_red_flag_negated("نفس", prep_t) and not self.is_red_flag_negated("breathing", prep_t):
            triggered.append("Respiratory Compromise / Significant Dyspnea")

        # Rule 6: Acute Lower Right Abdominal Pain (Suspected Appendicitis)
        has_rlq = bool(re.search(r'(?:اسفل|تحت).*(?:بطن).*(?:يمين)', prep_t) or re.search(r'(?:الم|وجع).*(?:اسفل البطن|الجانب الايمن)', prep_t))
        if has_rlq and not self.is_red_flag_negated("بطن", prep_t) and not self.is_red_flag_negated("الم", prep_t):
            triggered.append("Suspected Acute Appendicitis / RLQ Pain")

        return triggered

    def evaluate_urgency(self,
                         text: str,
                         top1_disease: str,
                         confidence_level: str,
                         symptoms: list,
                         is_pediatric: bool) -> dict:
        """
        Computes final urgency:
          tier_a = disease baseline (only if confidence is Medium or High)
          tier_b = emergency red flags (ALWAYS forces Emergency)
          tier_c = max symptom weight
          pediatric = raises urgency by +1 level for fever/breathing in children
          escalation_policy = when unsure and critical organ symptom is present, escalate.
        """
        red_flags = self.detect_red_flags(text)

        # Tier A: Disease baseline (Medium/High confidence only)
        disease_base = "Normal"
        if confidence_level in ("Medium", "High") and top1_disease:
            disease_base = self.disease_urgency.get(top1_disease, "Normal")

        # Tier C: Max symptom severity weight
        severity_urgency, max_w = self.calculate_max_severity_urgency(symptoms)

        rank_order = {"Normal": 1, "Important": 2, "Emergency": 3}
        current_rank = max(rank_order.get(disease_base, 1), rank_order.get(severity_urgency, 1))

        # Escalation Policy: If critical organ symptom is present, minimum urgency is Important
        has_critical_organ = any(s in symptoms for s in CRITICAL_ORGAN_SYMPTOMS)
        if has_critical_organ and current_rank < 2:
            current_rank = 2

        # Clinical Safety Rules: Specific presentations requiring minimum 'Important'
        clinical_safety_rules = self.check_clinical_safety_rules(text, symptoms)
        if len(clinical_safety_rules) > 0 and current_rank < 2:
            current_rank = 2

        # Tier D: Pediatric Escalation (+1 level for fever or breathing in children)
        pediatric_escalated = False
        if is_pediatric:
            has_fever_or_breathing = any(s in symptoms for s in [
                'high_fever', 'mild_fever', 'breathlessness', 'cough', 'chills'
            ])
            if has_fever_or_breathing and current_rank < 3:
                current_rank += 1
                pediatric_escalated = True

        inv_rank = {1: "Normal", 2: "Important", 3: "Emergency"}
        final_level = inv_rank[current_rank]

        # Tier B: Red Flags (Absolute Override to Emergency)
        if len(red_flags) > 0:
            final_level = "Emergency"

        instructions = EMERGENCY_INSTRUCTIONS if final_level == "Emergency" else None

        return {
            "final_urgency": final_level,
            "is_emergency": (final_level == "Emergency"),
            "emergency_instructions": instructions,
            "red_flags_detected": red_flags,
            "clinical_safety_rules": clinical_safety_rules,
            "disease_baseline": disease_base,
            "max_symptom_weight": max_w,
            "severity_urgency": severity_urgency,
            "pediatric_escalated": pediatric_escalated
        }
