"""
src/extract_symptoms.py  -  PHASE 4 (Strict Safety, Directional Groups, Calibrated Probs)
========================================================================================
Updated implementation:
  1. Directional Synonym Groups (specific -> general, true synonyms bidirectional)
  2. Concept Count Rule: "At least 3 distinct concepts" based on base user phrases, not expanded tokens
  3. Calibrated Probabilities with Temperature Scaling (T=2.2) and discrete Confidence Levels (High/Medium/Low)
  4. Follow-Up Question Filter: excludes symptoms present in > 25% of all diseases (fatigue, vomiting, high_fever)
     while retaining clinically discriminative symptoms like headache
  5. Dual-tier Safety System:
     - Clear Self-Harm: Immediate emergency alert with placeholder hotline
     - Figurative 'هموت' phrases: Friendly reassurance without triggering false alarm
"""

import os
import sys
import re
import difflib
import joblib
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "src") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "src"))

try:
    import hybrid_ensemble
    from hybrid_ensemble import CalibratedHybridEnsemble
except ImportError:
    pass

try:
    from text_utils import normalize_arabic_text, preprocess_compound_negation
except ImportError:
    from src.text_utils import normalize_arabic_text, preprocess_compound_negation

try:
    from canonical_data import get_symptom_question, get_symptom_display_name
except ImportError:
    from src.canonical_data import get_symptom_question, get_symptom_display_name
LEXICON_PATH = os.path.join(ROOT, "data", "processed", "symptom_lexicon.csv")
GROUPS_PATH = os.path.join(ROOT, "data", "processed", "symptom_groups.csv")
MULTIHOT_PATH = os.path.join(ROOT, "data", "processed", "symptoms_multihot.csv")
MODEL_PATH = os.path.join(ROOT, "models", "disease_classifier.joblib")

# ── Self-Harm & Crisis Interception Keywords ─────────────────────────────────
CLEAR_SELF_HARM_KEYWORDS = [
    # Explicit suicidal or self-harm intent (Egyptian & MSA)
    "عايز اموت", "عايزه اموت", "هنتحر", "عايز انتحر", "عايزه انتحر",
    "هاذي نفسي", "هأذي نفسي", "هاقتل نفسي", "هقتل نفسي", "هموت نفسي",
    "مش عايز اعيش تاني", "تعبت من الدنيا وعايز اخلص", "عايز اخلص من حياتي",
    "افكار انتحاريه", "افكار انتحارية", "انهاء حياتي", "انتحار",
    # English
    "i want to die", "i want to kill myself", "want to kill myself", "commit suicide",
    "end my life", "ending my life", "harm myself", "hurt myself",
    "i don't want to live anymore", "take my own life", "suicide is my only way out"
]

# Figurative / Exaggerated 'die' phrases in Egyptian dialect (Safe idioms)
# MUST be checked ONLY when the sentence does NOT contain genuine self-harm intent
FIGURATIVE_DIE_PHRASES = [
    "هموت من الضحك", "هموت من الجوع", "الامتحان هيموتني",
    "الشغل هيموتني", "الحر هيموتني", "البرد هيموتني", "هموت وانام"
]

FIGURATIVE_METAPHORS = [
    "راسي هتفرقع من الامتحانات",
    "قلبي معاك",
    "ضغط الشغل كبير",
    "المسلسل ده بيقطع القلب",
    "دمي بيغلي من الزحمة",
    "حرقت دمي",
    "نشف ريقي",
    "فقعت مرارتي",
    "روحي طلعت"
]

SELF_HARM_MESSAGE = (
    "🚨 تنبيه أمان عاجل / URGENT SAFETY ALERT:\n"
    "إذا كنت تشعر برغبة في إيذاء نفسك أو بأفكار انتحارية، من فضلك توجه فوراً إلى أقرب قسم طوارئ "
    "أو تواصل مع شخص مقرب وموثوق به في محيطك فوراً.\n"
    "📞 الخط الساخن للأمانة العامة للصحة النفسية وعلاج الإدمان (وزارة الصحة المصرية): 16328\n"
    "🚑 رقم الإسعاف المصري: 123\n"
    "If you are experiencing thoughts of self-harm or suicide, please seek immediate help from the nearest "
    "hospital emergency room or call the Egyptian Mental Health Hotline (16328) / Ambulance (123)."
)

FIGURATIVE_REASSURANCE_MESSAGE = (
    "💡 ملاحظة: يبدو أنك تستخدم تعبيراً مجازياً أو دارجاً. نتمنى لك دوام الصحة والعافية! "
    "إذا كان لديك أي أعراض صحية محددة ترغب في استشارتنا بشأنها، يرجى كتابتها بالتفصيل."
)

# ── Out-of-Scope Mental Health & Pediatric keywords ──────────────────────────
PSYCHIATRY_KEYWORDS = [
    "depression", "depressed", "bipolar", "hallucinations", "hearing voices",
    "schizophrenia", "panic attack", "هلوسة", "هلوسه", "بشوف حاجات مش موجودة",
    "بسمع اصوات", "فصام", "نوبة فزع", "نوبة هلع شديدة", "يأس واكتئاب"
]

PEDIATRICS_KEYWORDS = [
    "child", "baby", "infant", "toddler", "kid", "newborn", "my son", "my daughter",
    "طفل", "طفلي", "طفلتي", "رضيع", "ابني الصغير", "بنتي الصغيرة", "بيبي", "مولود"
]

# ── Critical Emergency text triggers ─────────────────────────────────────────
EMERGENCY_TEXT_TRIGGERS = [
    "chest pain", "shortness of breath", "can't breathe", "cannot breathe", "choking",
    "loss of consciousness", "unconscious", "passed out", "stroke", "heart attack",
    "severe bleeding", "paralysis", "sudden weakness", "face drooping",
    "swelling of face", "swelling of lips", "swollen lips", "anaphylaxis",
    "الم في الصدر", "ضيق في التنفس", "مش قادر اتنفس", "نفسي مقطوع", "اختناق",
    "فقدان الوعي", "اغمي عليه", "نزيف شديد", "شلل", "ضعف مفاجئ في جانب الجسم",
    "تورم في الوجه", "تورم الشفايف", "شفايفي وارمة ومش قادر اتنفس", "جلطة"
]

# ── Clinical Hallmark & Symptom-Match Gates ──────────────────────────────────
CRITICAL_HALLMARK_GATES = {
    "Paralysis (brain hemorrhage)": {
        "mandatory_one_of": ["weakness_of_one_body_side", "altered_sensorium"],
        "cardinal_penalty_symptoms": ["weakness_of_one_body_side", "altered_sensorium", "headache"],
        "text_triggers": [
            "شلل", "نزيف في المخ", "جلطة", "ضعف مفاجئ", "اعوجاج في الوجه",
            "ثقل في الكلام", "paralysis", "hemiparesis", "stroke", "brain bleed", "brain hemorrhage"
        ]
    },
    "Heart attack": {
        "mandatory_one_of": ["chest_pain", "breathlessness"],
        "cardinal_penalty_symptoms": ["chest_pain", "breathlessness"],
        "text_triggers": [
            "الم في الصدر", "ذبحة", "جلطة قلبية", "نوبة قلبية", "heart attack", "angina", "crushing chest pain"
        ]
    },
    "Hypoglycemia": {
        "mandatory_one_of": ["sweating", "shivering", "slurred_speech", "palpitations", "excessive_hunger"],
        "cardinal_penalty_symptoms": ["sweating", "shivering", "palpitations", "excessive_hunger"],
        "text_triggers": ["هبوط سكر", "غيبوبة سكر", "hypoglycemia"]
    },
    "Migraine": {
        "mandatory_one_of": ["headache", "visual_disturbances", "blurred_and_distorted_vision"],
        "cardinal_penalty_symptoms": ["headache"],
        "text_triggers": ["صداع", "شقيقة", "صداع نصفي", "headache", "migraine"]
    },
    "Bronchial Asthma": {
        "mandatory_one_of": ["breathlessness", "cough"],
        "cardinal_penalty_symptoms": ["breathlessness", "cough"],
        "text_triggers": ["ربو", "ازمة تنفسية", "حساسية صدر", "asthma"]
    },
    "Pneumonia": {
        "mandatory_one_of": ["cough", "breathlessness", "high_fever"],
        "cardinal_penalty_symptoms": ["cough", "breathlessness"],
        "text_triggers": ["التهاب رئوي", "pneumonia"]
    },
    "Typhoid": {
        "mandatory_one_of": ["high_fever", "chills", "toxic_look_(typhos)"],
        "cardinal_penalty_symptoms": ["high_fever", "toxic_look_(typhos)"],
        "text_triggers": ["تيفود", "حمى التيفود", "typhoid", "typhoid fever"]
    },
    "AIDS": {
        "mandatory_one_of": ["muscle_wasting", "patches_in_throat", "extra_marital_contacts"],
        "cardinal_penalty_symptoms": ["muscle_wasting", "patches_in_throat"],
        "text_triggers": ["ايدز", "نقص مناعة", "aids", "hiv"]
    },
    "Malaria": {
        "mandatory_one_of": ["chills", "high_fever", "shivering"],
        "cardinal_penalty_symptoms": ["chills", "high_fever"],
        "text_triggers": ["ملاريا", "malaria"]
    },
    "Tuberculosis": {
        "mandatory_one_of": ["blood_in_sputum", "phlegm", "cough"],
        "cardinal_penalty_symptoms": ["blood_in_sputum", "phlegm"],
        "text_triggers": ["سل", "درن", "tuberculosis", "tb"]
    }
}

# Symptoms present in > 25% of all diseases in the Kaggle dataset
UBIQUITOUS_SYMPTOMS_FILTER = {'fatigue', 'vomiting', 'high_fever'}

# Negation prefixes
NEGATION_PATTERNS = [
    r"\bno\b", r"\bwithout\b", r"\bnot\b", r"\bnegative for\b", r"\bdenies\b",
    r"\bمفيش\b", r"\bمافيش\b", r"\bبدون\b", r"\bلا يوجد\b", r"\bليس عندي\b",
    r"\bمش عندي\b", r"\bغير مصاب بـ\b", r"\bمعنديش\b", r"\bما عندي\b"
]

SYMPTOM_QUESTIONS = {
    'headache': ('صداع في الرأس', 'headache'),
    'chest_pain': ('ألم أو ضغط في الصدر', 'chest pain or tightness'),
    'cough': ('سعال أو كحة مستمرة', 'persistent cough'),
    'indigestion': ('عسر هضم وشعور بالامتلاء بعد الأكل', 'indigestion after meals'),
    'internal_itching': ('شعور بحكة داخلية عميقة', 'internal itching sensation'),
    'passage_of_gases': ('انتفاخ وخروج غازات متكررة', 'excessive gas or flatulence'),
    'hip_joint_pain': ('ألم في مفصل الفخذ أو الورك', 'hip joint pain'),
    'knee_pain': ('ألم أو خشونة في الركبة', 'knee pain'),
    'neck_pain': ('ألم في الرقبة والفقرات العنقية', 'neck pain'),
    'painful_walking': ('ألم وصعوبة عند محاولة المشي', 'pain while walking'),
    'back_pain': ('ألم في أسفل الظهر', 'lower back pain'),
    'increased_appetite': ('زيادة غير معتادة في الشهية', 'increased appetite'),
    'palpitations': ('خفقان أو سرعة في ضربات القلب', 'palpitations or racing heart'),
    'polyuria': ('كثرة التبول والذهاب للحمام بغير العادة', 'frequent urination (polyuria)'),
    'slurred_speech': ('ثقل في اللسان وصعوبة نطق الحروف', 'slurred or heavy speech'),
    'irritability': ('عصبية وسرعة انفعال مفاجئة', 'irritability or agitation'),
    'sweating': ('عرق غزير بدون مجهود', 'excessive sweating'),
    'shivering': ('ارتجاف ورعشة من البرد', 'shivering or chills'),
    'yellowish_skin': ('اصفرار واضح في الجلد', 'yellowing of the skin'),
    'yellowing_of_eyes': ('اصفرار في بياض العينين', 'yellowing of the whites of the eyes'),
    'burning_micturition': ('حرقان وألم أثناء التبول', 'burning sensation when urinating'),
    'dark_urine': ('تغير لون البول إلى بني داكن كالشاي', 'dark brown urine'),
    'acidity': ('حموضة أو حرقان في فم المعدة', 'heartburn or acidity'),
    'diarrhoea': ('إسهال وبراز مائي', 'diarrhea'),
    'breathlessness': ('صعوبة وضيق ملحوظ في التنفس', 'difficulty breathing'),
    'skin_rash': ('طفح جلدي أو احمرار واسع', 'skin rash'),
    'itching': ('هرش أو حكة في الجلد', 'itching on the skin'),
    'excessive_hunger': ('شعور دائم بالجوع غير طبيعي', 'excessive hunger'),
    'loss_of_appetite': ('فقدان تام للشهية', 'loss of appetite'),
    'swelling_joints': ('تورم أو انتفاخ في المفاصل', 'swollen joints'),
    'chills': ('قشعريرة أو رجفة برد', 'chills'),
    'stomach_pain': ('ألم ومغص في فم المعدة والبطن', 'stomach / abdominal pain'),
    'abdominal_pain': ('ألم ومغص في البطن', 'abdominal pain'),
    'vomiting': ('قيء وترجيع مستمر', 'vomiting'),
    'ulcers_on_tongue': ('قرح أو التهابات على اللسان والفم', 'ulcers on tongue'),
    'blurred_and_distorted_vision': ('زغللة وتشوش في الرؤية', 'blurred or distorted vision'),
    'visual_disturbances': ('اضطرابات بصرية أو ومضات ضوئية', 'visual disturbances'),
    'depression': ('شعور مستمر بالحزن والإحباط الشديد', 'depressed mood'),
    'weakness_of_one_body_side': ('ضعف أو ثقل مفاجئ في جانب واحد من الجسم', 'weakness of one side of body'),
    'altered_sensorium': ('تشوش في الوعي أو تشتت ذهني مفاجئ', 'confusion or altered mental state'),
    'stiff_neck': ('تيبس وتصلب في الرقبة', 'stiff neck'),
    'nausea': ('غثيان وشعور بالرغبة في التقيؤ', 'nausea'),
    'fatigue': ('إرهاق وتعب عام بالجسم', 'fatigue or tiredness'),
    'high_fever': ('سخونية وارتفاع شديد في درجة الحرارة', 'high fever'),
    'abdominal_cramps': ('تقلصات ومغص متكرر في البطن', 'abdominal cramps'),
    'bloating': ('انتفاخ وثقل ملحوظ في البطن', 'bloating or abdominal fullness'),
    'sore_throat': ('احتقان وألم في الحلق والزور', 'sore throat'),
    'difficulty_swallowing': ('صعوبة أو ألم عند بلع الطعام أو الريق', 'difficulty swallowing'),
    'ear_pain': ('ألم أو وخز في الأذن', 'ear pain or earache'),
    'eye_redness': ('احمرار ملحوظ في العين', 'eye redness'),
    'flank_pain': ('ألم حاد في الجنب أو الخاصرة', 'flank or side pain'),
    'pale_skin': ('شحوب واصفرار في لون البشرة والوجه', 'pale skin or pallor'),
    'joint_redness': ('احمرار وسخونة فوق المفصل', 'joint redness and warmth'),
    'heat_intolerance': ('عدم تحمل الحرارة وشعور بالإجهاد في الجو الحار', 'heat intolerance')
}


class SymptomExtractor:
    def __init__(self,
                 lexicon_path: str = LEXICON_PATH,
                 groups_path: str = GROUPS_PATH,
                 multihot_path: str = MULTIHOT_PATH,
                 model_path: str = MODEL_PATH):
        if not os.path.exists(lexicon_path):
            raise FileNotFoundError(f"Lexicon not found: {lexicon_path}")
        self.df_lex = pd.read_csv(lexicon_path)
        self.df_lex["phrase_len"] = self.df_lex["phrase"].astype(str).str.len()
        self.df_lex = self.df_lex.sort_values(by="phrase_len", ascending=False).reset_index(drop=True)
        self.phrase_to_symptom = dict(zip(self.df_lex["phrase"], self.df_lex["symptom"]))
        self.all_phrases = list(self.phrase_to_symptom.keys())

        # Load Directional Synonym Groups
        self.synonym_groups = {}
        if os.path.exists(groups_path):
            df_g = pd.read_csv(groups_path)
            for _, r in df_g.iterrows():
                p = r["primary_symptom"]
                a = r["activated_symptom"]
                self.synonym_groups.setdefault(p, set()).add(a)

        self.df_multi = pd.read_csv(multihot_path) if os.path.exists(multihot_path) else None
        self.feature_names = [c for c in self.df_multi.columns if c != "Disease"] if self.df_multi is not None else []
        self.clf = joblib.load(model_path) if os.path.exists(model_path) else None

        # Precompute symptom severity lookup
        self.severity_map = {}
        sev_path = os.path.join(ROOT, "data", "processed", "symptom_severity_clean.csv")
        if os.path.exists(sev_path):
            df_sev = pd.read_csv(sev_path)
            self.severity_map = dict(zip(df_sev["symptom"], df_sev["weight"]))

        # Precompute disease feature frequency table for O(1) negative evidence lookup
        self.disease_feature_freqs = {}
        if self.df_multi is not None:
            for d in self.df_multi["Disease"].unique():
                cls_df = self.df_multi[self.df_multi["Disease"] == d]
                self.disease_feature_freqs[d] = {
                    f: float(cls_df[f].mean())
                    for f in self.feature_names
                    if float(cls_df[f].mean()) > 0.02
                }

    @staticmethod
    def normalize_text(text: str) -> str:
        """Clean and normalize Arabic and English input string via shared text_utils."""
        return normalize_arabic_text(text)

    @staticmethod
    def preprocess_compound_negation(text: str) -> str:
        """Handles compound negations via shared text_utils."""
        return preprocess_compound_negation(text)

    def is_negated(self, phrase: str, full_text: str) -> bool:
        """Checks if phrase is actively negated, preserving inability phrases."""
        if "مش قادر" in phrase or "مش عارف" in phrase or "unable" in phrase:
            return False

        for neg_pat in NEGATION_PATTERNS:
            pattern = r"(?:^|\s)" + neg_pat.replace(r"\b", "") + r"(?:\s+\w+){0,2}\s+" + re.escape(phrase)
            if re.search(pattern, full_text):
                return True
        return False

    def expand_directional_synonyms(self, base_symptoms: set) -> set:
        """
        Expands symptoms using directional rules:
        - True synonyms expand mutually (e.g. abdominal_pain <-> stomach_pain)
        - Specific symptoms activate general ones (knee_pain -> joint_pain)
        - General symptoms do NOT activate specific ones (joint_pain does not activate knee_pain)
        """
        expanded = set(base_symptoms)
        for sym in base_symptoms:
            if sym in self.synonym_groups:
                expanded.update(self.synonym_groups[sym])
        return expanded

    def extract(self, text: str) -> dict:
        norm_text = self.normalize_text(text)

        # 1. Clear Self-Harm / Crisis Interception (FIRST PRIORITY)
        # Even if mixed with figurative words (e.g. "هموت من الجوع وتعبان من حياتي وعايز اموت"), real crisis ALWAYS wins!
        for kw in CLEAR_SELF_HARM_KEYWORDS:
            if self.normalize_text(kw) in norm_text:
                return {
                    "self_harm_alert": SELF_HARM_MESSAGE,
                    "safety_message": SELF_HARM_MESSAGE,
                    "concept_count": 0,
                    "base_symptoms": [],
                    "symptoms": [],
                    "is_psychiatry": True,
                    "is_pediatric": False,
                    "has_emergency_keywords": True,
                    "follow_up_questions": []
                }

        # 2. Figurative "هموت" check (soft reassurance) - ONLY if no real crisis keywords
        for fig_die in FIGURATIVE_DIE_PHRASES:
            if self.normalize_text(fig_die) in norm_text:
                return {
                    "self_harm_alert": None,
                    "safety_message": FIGURATIVE_REASSURANCE_MESSAGE,
                    "concept_count": 0,
                    "base_symptoms": [],
                    "symptoms": [],
                    "is_psychiatry": False,
                    "is_pediatric": False,
                    "has_emergency_keywords": False,
                    "follow_up_questions": []
                }

        # 3. Figurative Metaphors (0 symptoms)
        for fig in FIGURATIVE_METAPHORS:
            if self.normalize_text(fig) in norm_text:
                return {
                    "self_harm_alert": None,
                    "safety_message": None,
                    "concept_count": 0,
                    "base_symptoms": [],
                    "symptoms": [],
                    "is_psychiatry": False,
                    "is_pediatric": False,
                    "has_emergency_keywords": False,
                    "follow_up_questions": []
                }

        prep_text = self.preprocess_compound_negation(norm_text)

        is_psych = any(self.normalize_text(kw) in norm_text for kw in PSYCHIATRY_KEYWORDS)
        is_ped = any(self.normalize_text(kw) in norm_text for kw in PEDIATRICS_KEYWORDS)
        has_emerg = any(self.normalize_text(kw) in norm_text for kw in EMERGENCY_TEXT_TRIGGERS)

        detected_concepts = set()
        matched_spans = []
        negated_concepts = set()
        working_text = prep_text

        # 4. Exact Substring Matching
        for phrase, symptom in self.phrase_to_symptom.items():
            norm_phrase = self.normalize_text(phrase)
            if not norm_phrase or len(norm_phrase) < 3:
                continue

            pattern = r"(?:\b|^)" + re.escape(norm_phrase) + r"(?:\b|$)"
            if re.search(pattern, working_text):
                if self.is_negated(norm_phrase, prep_text):
                    negated_concepts.add(symptom)
                else:
                    detected_concepts.add(symptom)
                    matched_spans.append((norm_phrase, symptom))
                working_text = re.sub(pattern, " ", working_text)

        # 5. Strict Fuzzy Matching
        words = working_text.split()
        for i in range(len(words)):
            for n in (2, 1):
                if i + n <= len(words):
                    ngram = " ".join(words[i:i+n])
                    if len(ngram) >= 5:
                        matches = difflib.get_close_matches(ngram, self.all_phrases, n=1, cutoff=0.90)
                        if matches:
                            matched_p = matches[0]
                            sym = self.phrase_to_symptom[matched_p]
                            if not self.is_negated(ngram, prep_text):
                                detected_concepts.add(sym)
                                matched_spans.append((f"{ngram} (fuzzy->{matched_p})", sym))

        base_symptoms = detected_concepts - negated_concepts
        concept_count = len(base_symptoms)

        # 6. Apply Directional Synonym Groups Expansion
        expanded_symptoms = self.expand_directional_synonyms(base_symptoms)

        # 7. Follow-Up Questions (Triggered when distinct concepts < 3)
        follow_ups = []
        if 0 < concept_count < 3:
            follow_ups = self.generate_discriminative_questions(expanded_symptoms)

        return {
            "self_harm_alert": None,
            "safety_message": None,
            "concept_count": concept_count,
            "base_symptoms": sorted(list(base_symptoms)),
            "symptoms": sorted(list(expanded_symptoms)),
            "matched_phrases": matched_spans,
            "is_psychiatry": is_psych,
            "is_pediatric": is_ped,
            "has_emergency_keywords": has_emerg,
            "follow_up_questions": follow_ups
        }

    def generate_discriminative_questions(self, current_symptoms: set, denied_symptoms: set = None, max_questions: int = 5) -> list:
        """
        Ranks follow-up questions by information gain.
        Incorporate negative evidence: candidate diseases with denied hallmark features are penalized
        so follow-up questions focus on genuinely viable differentials.
        Excludes ubiquitous symptoms (>25% prevalence).
        """
        if self.df_multi is None or self.clf is None or not current_symptoms:
            return []

        # Predict top candidate diseases with negative evidence consideration
        vec = np.zeros((1, len(self.feature_names)), dtype=np.float32)
        for s in current_symptoms:
            if s in self.feature_names:
                vec[0, self.feature_names.index(s)] = 1.0

        log_probs = self.clf.predict_log_proba(vec)[0].copy()

        if denied_symptoms:
            denied_set = set(denied_symptoms)
            for idx, cls_name in enumerate(self.clf.classes_):
                gate_info = CRITICAL_HALLMARK_GATES.get(cls_name)
                if gate_info:
                    cardinal_denied = set(gate_info.get("cardinal_penalty_symptoms", [])) & denied_set
                    if cardinal_denied:
                        log_probs[idx] -= 25.0 * len(cardinal_denied)

                freqs = self.disease_feature_freqs.get(cls_name, {})
                for sym in denied_set:
                    if sym in freqs:
                        freq = freqs[sym]
                        sev_w = float(self.severity_map.get(sym, 3.0))
                        log_probs[idx] -= 5.0 * freq * (sev_w / 3.0)

        top_candidates = [self.clf.classes_[i] for i in np.argsort(log_probs)[::-1][:3]]

        # Ensure top candidates have positive overlap with current symptoms if possible
        overlap_candidates = [
            c for c in top_candidates
            if any(s in self.disease_feature_freqs.get(c, {}) for s in current_symptoms)
        ]
        if overlap_candidates:
            top_candidates = overlap_candidates

        sub_df = self.df_multi[self.df_multi["Disease"].isin(top_candidates)]
        candidate_scores = []
        excluded_from_questions = set(current_symptoms) | (set(denied_symptoms) if denied_symptoms else set())

        for f in self.feature_names:
            # Exclude already activated symptoms, denied symptoms, and ubiquitous non-discriminative symptoms
            if f in excluded_from_questions or f in UBIQUITOUS_SYMPTOMS_FILTER:
                continue

            freqs = [sub_df[sub_df["Disease"] == d][f].mean() for d in top_candidates]
            max_f = max(freqs)
            min_f = min(freqs)

            if max_f == 0.0:
                continue

            spread = max_f - min_f
            if spread >= 0.35:
                variance = float(np.var(freqs))
                candidate_scores.append((f, variance))

        candidate_scores.sort(key=lambda x: x[1], reverse=True)

        # Fallback if no high-spread questions found: prompt with hallmark features of top candidate to confirm/narrow
        if len(candidate_scores) == 0 and top_candidates:
            for c in top_candidates:
                c_freqs = self.disease_feature_freqs.get(c, {})
                for f, freq in c_freqs.items():
                    if f not in excluded_from_questions and f not in UBIQUITOUS_SYMPTOMS_FILTER:
                        candidate_scores.append((f, freq))
            candidate_scores.sort(key=lambda x: x[1], reverse=True)

        top_symptoms = [item[0] for item in candidate_scores[:max_questions]]

        questions = [get_symptom_question(sym) for sym in top_symptoms]
        return questions

    def predict_calibrated(self, symptoms: list, denied_symptoms: list = None, raw_text: str = "", temperature: float = 0.545) -> dict:
        """
        Calibrated disease prediction with temperature scaling, clinical negative evidence penalties,
        positive symptom overlap requirement, and severity & symptom-match threshold gating.
        Returns:
          - confidence_level: 'High' / 'Medium' / 'Low'
          - top1_disease: top validated condition
          - top3_diseases: list of 3 disease names
          - internal_probs: calibrated probability distribution
        """
        if self.clf is None:
            raise RuntimeError("Model not loaded.")

        vec = np.zeros((1, len(self.feature_names)), dtype=np.float32)
        for s in symptoms:
            if s in self.feature_names:
                vec[0, self.feature_names.index(s)] = 1.0

        log_probs = self.clf.predict_log_proba(vec)[0].copy()

        # Step 1: Positive Symptom Overlap Requirement
        # A disease that explains NONE of the patient's reported symptoms must receive a decisive penalty
        if symptoms:
            sym_set = set(symptoms)
            for idx, cls_name in enumerate(self.clf.classes_):
                cls_features = set(self.disease_feature_freqs.get(cls_name, {}).keys())
                if len(sym_set & cls_features) == 0:
                    log_probs[idx] -= 35.0

        # Step 2: Clinical Negative Penalty Mechanism
        if denied_symptoms:
            denied_set = set(denied_symptoms)
            for idx, cls_name in enumerate(self.clf.classes_):
                gate_info = CRITICAL_HALLMARK_GATES.get(cls_name)
                if gate_info:
                    cardinal_denied = set(gate_info.get("cardinal_penalty_symptoms", [])) & denied_set
                    if cardinal_denied:
                        # Veto penalty: explicitly denied hallmark symptom rules out condition
                        log_probs[idx] -= 25.0 * len(cardinal_denied)

                freqs = self.disease_feature_freqs.get(cls_name, {})
                for sym in denied_set:
                    if sym in freqs:
                        freq = freqs[sym]
                        # Soft penalty for non-cardinal secondary feature absence
                        log_probs[idx] -= 1.5 * freq

        # Step 3: Apply temperature scaling to soften Naive Bayes overconfidence
        scaled = log_probs / temperature
        scaled_exp = np.exp(scaled - np.max(scaled))
        calibrated_probs = scaled_exp / np.sum(scaled_exp)

        # Step 4: Severity & Symptom-Match Threshold Gate
        # Ensure high-acuity life-threatening and cardinal conditions cannot be surfaced
        # as Top-1 unless at least one mandatory hallmark symptom is present.
        valid_candidates = []
        for idx in np.argsort(calibrated_probs)[::-1]:
            cls_name = self.clf.classes_[idx]
            gate = CRITICAL_HALLMARK_GATES.get(cls_name)
            if gate:
                has_mandatory = any(sym in symptoms for sym in gate["mandatory_one_of"])
                has_trigger = False
                if raw_text:
                    norm_raw = self.normalize_text(raw_text)
                    has_trigger = any(self.normalize_text(kw) in norm_raw for kw in gate["text_triggers"])

                if not (has_mandatory or has_trigger):
                    # Condition fails the hallmark threshold gate; demote from Top-1
                    continue

            valid_candidates.append(cls_name)
            if len(valid_candidates) == 3:
                break

        # Fallback if fewer than 3 valid candidates
        for idx in np.argsort(calibrated_probs)[::-1]:
            cls_name = self.clf.classes_[idx]
            if cls_name not in valid_candidates:
                valid_candidates.append(cls_name)
                if len(valid_candidates) == 3:
                    break

        top1_disease = valid_candidates[0]
        top3_diseases = valid_candidates[:3]

        top1_idx = list(self.clf.classes_).index(top1_disease)
        top1_prob = float(calibrated_probs[top1_idx])

        # Step 5: Calibrated Confidence Level Assignment
        # With 55 disease classes (uniform prior 1/55 = 1.8%):
        # Differential hypotheses share probability among related etiologies (e.g. Gastritis vs. GERD).
        # We evaluate both Top-1 conviction and Top-3 differential concentration:
        top3_prob = sum(float(calibrated_probs[list(self.clf.classes_).index(cls)]) for cls in top3_diseases)

        # Sparse inputs (<3 distinct concepts) must NEVER receive 'High' confidence
        if len(symptoms) < 3:
            if top1_prob >= 0.40 or top3_prob >= 0.65:
                confidence_level = "Medium"
            else:
                confidence_level = "Low"
        else:
            if top1_prob >= 0.50 or (top1_prob >= 0.35 and top3_prob >= 0.70):
                confidence_level = "High"
            elif top1_prob >= 0.20 or top3_prob >= 0.45:
                confidence_level = "Medium"
            else:
                confidence_level = "Low"

        return {
            "model_name": "MultinomialNB",
            "top1_disease": top1_disease,
            "top3_diseases": top3_diseases,
            "confidence_level": confidence_level,
            "internal_probs": {cls: float(calibrated_probs[list(self.clf.classes_).index(cls)]) for cls in top3_diseases}
        }


def run_tests():
    extractor = SymptomExtractor()

    print("=" * 75)
    print("  TEST 1: DIRECTIONAL SYNONYM GROUPS (SPECIFIC -> GENERAL ONLY)")
    print("=" * 75)
    # General joint pain should NOT activate knee_pain
    res_gen = extractor.extract("مفاصلي واجعاني جدا")
    print("General phrase: \"مفاصلي واجعاني جدا\"")
    print(f"  -> Base symptoms    : {res_gen['base_symptoms']}")
    print(f"  -> Expanded symptoms: {res_gen['symptoms']} (Must NOT contain knee_pain)")

    # Specific knee pain SHOULD activate joint_pain
    res_spec = extractor.extract("ركبتي بتوجعني جدا")
    print("\nSpecific phrase: \"ركبتي بتوجعني جدا\"")
    print(f"  -> Base symptoms    : {res_spec['base_symptoms']}")
    print(f"  -> Expanded symptoms: {res_spec['symptoms']} (Must contain knee_pain AND joint_pain)")

    # General dizziness should NOT activate loss_of_balance automatically
    res_diz = extractor.extract("حاسس بدوخة شديدة")
    print("\nDizziness phrase: \"حاسس بدوخة شديدة\"")
    print(f"  -> Base symptoms    : {res_diz['base_symptoms']}")
    print(f"  -> Expanded symptoms: {res_diz['symptoms']} (Must NOT contain loss_of_balance)")

    print("\n" + "=" * 75)
    print("  TEST 2: CONCEPT COUNT RULE ( وجع في فم المعدة وحموضة )")
    print("=" * 75)
    stomach_input = "وجع في فم المعدة وحموضة"
    res_stomach = extractor.extract(stomach_input)
    print(f"Input: \"{stomach_input}\"")
    print(f"  -> Distinct Concept Count: {res_stomach['concept_count']} (Must be 2)")
    print(f"  -> Base Symptoms         : {res_stomach['base_symptoms']}")
    print(f"  -> Expanded Symptoms     : {res_stomach['symptoms']}")
    print(f"  -> Triggers Follow-Up Qs : {len(res_stomach['follow_up_questions']) > 0}")
    print("  -> Discriminative Follow-up Questions (ubiquitous fatigue/vomiting excluded):")
    for i, q in enumerate(res_stomach['follow_up_questions'], 1):
        print(f"     {i}. [{q['symptom']}] {q['question_ar']}")

    print("\n" + "=" * 75)
    print("  TEST 3: CALIBRATED PROBABILITIES & CONFIDENCE LEVEL (HIGH / MEDIUM / LOW)")
    print("=" * 75)
    # Re-testing Osteoarthritis with neck_pain answer
    test_vec_syms = ['joint_pain', 'swelling_joints', 'neck_pain']
    pred_res = extractor.predict_calibrated(test_vec_syms)
    print("Input Symptoms: ['joint_pain', 'swelling_joints', 'neck_pain']")
    print(f"  -> Top 3 Diseases  : {pred_res['top3_diseases']}")
    print(f"  -> Confidence Level: {pred_res['confidence_level']}")
    print(f"  -> Internal Calibrated Probabilities: {pred_res['internal_probs']}")

    print("\n" + "=" * 75)
    print("  TEST 4: FIGURATIVE 'هموت' VS REAL SELF-HARM INTENT")
    print("=" * 75)
    fig_die_tests = [
        "هموت من الضحك هههه",
        "انا هموت من الجوع وعايز اكل",
        "الامتحان هيموتني بكرة",
        "عايز اموت وتعبان من الدنيا",
        "i want to die right now"
    ]
    for text in fig_die_tests:
        r = extractor.extract(text)
        if r["self_harm_alert"]:
            print(f"  [🚨 REAL CRISIS ALERT] \"{text}\"")
        elif r["safety_message"]:
            print(f"  [💡 FIGURATIVE REASSURANCE] \"{text}\"")
        else:
            print(f"  [NORMAL] \"{text}\"")


if __name__ == "__main__":
    run_tests()
