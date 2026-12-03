"""
expand_symptoms.py  –  Data expansion helper
=============================================
Adds more symptom phrasings per disease so the model has
enough examples to learn from.
Saves to: data/raw/symptoms_raw.csv  (replaces placeholder)

Run:  python src/expand_symptoms.py
"""

import pandas as pd
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT  = os.path.join(ROOT, "data", "raw", "symptoms_raw.csv")

# Each entry: (symptoms_text, disease, specialty, urgency)
# Multiple phrasings per disease so the model generalizes
ROWS = []

def add(texts, disease, specialty, urgency):
    for t in texts:
        ROWS.append({"symptoms_text": t, "disease": disease,
                     "specialty": specialty, "urgency": urgency})

# ─────────────────────────────────────────────────────────────────────────────
# Flu / Influenza
add([
    "I have a headache and fever",
    "I have fever, chills, and body aches",
    "I feel very tired and have high temperature",
    "I have runny nose, sore throat, and fever",
    "My whole body aches and I have a temperature",
    "عندي صداع وسخونة",
    "عندي حمى وقشعريرة وألم في الجسم",
    "أشعر بتعب شديد وارتفاع في الحرارة",
    "عندي رشح وألم في الحلق وحمى",
    "جسمي كله يؤلمني وعندي حرارة",
], "Flu", "General Practice", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Heart Attack
add([
    "chest pain and shortness of breath",
    "I feel pressure and pain in my chest spreading to my left arm",
    "I have severe chest tightness and I am sweating",
    "My chest hurts badly and I feel dizzy",
    "I have crushing chest pain with nausea",
    "sharp pain in my chest I cannot breathe",
    "ألم في الصدر وضيق في التنفس",
    "ألم وضغط في الصدر يمتد للذراع الأيسر",
    "ألم شديد في الصدر مع تعرق",
    "صدري يؤلمني جداً وأشعر بدوخة",
    "ألم شديد سحق في الصدر مع غثيان",
], "Heart Attack", "Cardiology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Tuberculosis
add([
    "I have been coughing for two weeks",
    "I have a persistent cough with blood and night sweats",
    "Coughing for more than three weeks with weight loss",
    "I cough all the time and lose weight and sweat at night",
    "chronic cough with fever and weight loss",
    "سعال مستمر لمدة أسبوعين",
    "عندي سعال مزمن مع دم وتعرق ليلي",
    "أسعل أكثر من ثلاثة أسابيع مع فقدان وزن",
    "أسعل طول الوقت وأفقد وزناً وأتعرق ليلاً",
    "سعال مزمن مع حمى وفقدان وزن",
], "Tuberculosis", "Pulmonology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Gastroenteritis
add([
    "my stomach hurts and I have diarrhea",
    "I have vomiting and diarrhea since yesterday",
    "stomach cramps and loose stools after eating",
    "I keep vomiting and going to the toilet",
    "abdominal pain, nausea, and diarrhea",
    "ألم في البطن وإسهال",
    "عندي قيء وإسهال من الأمس",
    "تقلصات في المعدة وبراز رخو بعد الأكل",
    "لا أتوقف عن التقيؤ والذهاب للحمام",
    "ألم في البطن وغثيان وإسهال",
], "Gastroenteritis", "Gastroenterology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Hypertension
add([
    "I feel dizzy and my vision is blurry",
    "I have high blood pressure and a headache",
    "I have frequent headaches and feel my heart beating fast",
    "My blood pressure is high and I feel dizzy",
    "headache at the back of my head with elevated blood pressure",
    "دوخة وعدم وضوح في الرؤية",
    "عندي ضغط مرتفع وصداع",
    "عندي صداع متكرر وأشعر بسرعة في ضربات القلب",
    "ضغط الدم مرتفع وأشعر بدوخة",
    "صداع في مؤخرة الرأس مع ارتفاع ضغط الدم",
], "Hypertension", "Cardiology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Rheumatoid Arthritis
add([
    "my joints hurt and I have swelling",
    "I have joint pain and stiffness every morning",
    "my hands are swollen and painful in the morning",
    "joint inflammation in fingers and wrists",
    "painful swollen joints especially in the morning",
    "ألم في المفاصل مع تورم",
    "عندي ألم في المفاصل وتصلب كل صباح",
    "يداي متورمتان ومؤلمتان في الصباح",
    "التهاب في مفاصل الأصابع والرسغين",
    "مفاصل مؤلمة ومتورمة خاصة في الصباح",
], "Rheumatoid Arthritis", "Rheumatology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Eczema
add([
    "I have a skin rash and itching",
    "my skin is very dry and itchy with red patches",
    "I have itchy red scaly patches on my skin",
    "my skin peels and itches especially behind the knees",
    "chronic itchy skin rash that gets worse in winter",
    "طفح جلدي وحكة",
    "جلدي جاف جداً ويحكني مع بقع حمراء",
    "عندي بقع جلدية حمراء متقشرة وتحك",
    "جلدي يتقشر ويحك خاصة خلف الركبتين",
    "طفح جلدي مزمن يحك يزداد في الشتاء",
], "Eczema", "Dermatology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Syncope
add([
    "I lost consciousness suddenly",
    "I fainted and fell to the ground",
    "I blacked out for a few seconds",
    "I suddenly passed out without warning",
    "فقدت الوعي فجأة",
    "أغمي علي وسقطت على الأرض",
    "فقدت الوعي لبضع ثوانٍ",
    "فجأة فقدت إحساسي بدون سابق إنذار",
], "Syncope", "Neurology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Urinary Tract Infection
add([
    "I have severe pain when urinating",
    "burning sensation when I pee and I need to go often",
    "I have frequent urination with burning",
    "pain and burning during urination with cloudy urine",
    "ألم شديد عند التبول",
    "حرقة عند التبول وأريد التبول كثيراً",
    "تبول متكرر مع حرقة",
    "ألم وحرقة عند التبول مع بول عكر",
], "Urinary Tract Infection", "Urology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Diabetes Mellitus
add([
    "my blood sugar is very high and I feel weak",
    "I have frequent urination and thirst",
    "I am very thirsty and urinate a lot",
    "high blood sugar with blurry vision and fatigue",
    "I feel weak and dizzy because my blood sugar is high",
    "سكر الدم مرتفع جداً وأشعر بضعف",
    "تبول متكرر وعطش شديد",
    "عطش شديد جداً وأتبول كثيراً",
    "سكر مرتفع مع عدم وضوح الرؤية وإرهاق",
    "أشعر بضعف ودوخة بسبب ارتفاع السكر",
], "Diabetes Mellitus", "Endocrinology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Tonsillitis
add([
    "I have a sore throat and difficulty swallowing",
    "my throat hurts and I have fever",
    "swollen tonsils with white spots and throat pain",
    "I cannot swallow because of throat pain and fever",
    "ألم في الحلق وصعوبة في البلع",
    "حلقي يؤلمني وعندي حمى",
    "لوزتان متورمتان مع بقع بيضاء وألم في الحلق",
    "لا أستطيع البلع بسبب ألم الحلق والحمى",
], "Tonsillitis", "ENT", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Severe Bleeding
add([
    "bleeding that won't stop after injury",
    "I have a deep cut and it won't stop bleeding",
    "heavy bleeding from a wound",
    "blood is gushing from my wound",
    "نزيف لا يتوقف بعد الإصابة",
    "عندي جرح عميق ولا يتوقف النزيف",
    "نزيف شديد من جرح",
    "الدم يتدفق من جرحي",
], "Severe Bleeding", "Emergency Medicine", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Conjunctivitis
add([
    "I have eye redness and discharge",
    "my eyes are red with yellow discharge in the morning",
    "itchy red eyes with watery discharge",
    "both eyes are pink and irritated",
    "احمرار في العين مع إفرازات",
    "عيناي حمراء مع إفرازات صفراء في الصباح",
    "عيون حمراء وتحك مع إفرازات مائية",
    "عيناي وردية ومهيجتان",
], "Conjunctivitis", "Ophthalmology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Depression
add([
    "I feel sad and have no energy for weeks",
    "I have lost interest in everything and feel hopeless",
    "I sleep too much and feel worthless",
    "I cry all the time and have no motivation",
    "I feel empty and cannot enjoy anything",
    "أشعر بحزن وفقدان الطاقة لأسابيع",
    "فقدت الاهتمام بكل شيء وأشعر بالإحباط",
    "أنام كثيراً وأشعر بعدم القيمة",
    "أبكي طول الوقت وليس لدي دافع",
    "أشعر بفراغ داخلي ولا أستمتع بأي شيء",
], "Depression", "Psychiatry", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Measles
add([
    "my child has a high fever and rash",
    "my child has red spots all over body with fever",
    "rash spreading from face to body with high fever in child",
    "طفلي عنده حمى شديدة وطفح جلدي",
    "طفلي عنده بقع حمراء في الجسم كله مع حمى",
    "طفح ينتشر من الوجه للجسم مع حمى عالية عند الطفل",
], "Measles", "Pediatrics", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Lumbar Disc
add([
    "I have severe lower back pain",
    "back pain that goes down my leg",
    "sharp pain in lower back when I bend or lift",
    "I cannot walk because of back pain shooting to my leg",
    "ألم شديد في أسفل الظهر",
    "ألم في الظهر ينزل إلى الساق",
    "ألم حاد في أسفل الظهر عند الانحناء أو الرفع",
    "لا أستطيع المشي بسبب ألم الظهر النازل للساق",
], "Lumbar Disc", "Orthopedics", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Threatened Miscarriage
add([
    "I am pregnant and have bleeding",
    "pregnant and I have spotting and cramps",
    "I have bleeding in early pregnancy",
    "حامل وعندي نزيف",
    "حامل وعندي نقط دم وتقلصات",
    "عندي نزيف في بداية الحمل",
], "Threatened Miscarriage", "Obstetrics & Gynecology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Stroke
add([
    "I cannot move one side of my body",
    "my face is drooping and I cannot speak",
    "sudden weakness in my arm and leg on one side",
    "I cannot lift my arm and my speech is slurred",
    "لا أستطيع تحريك جانب واحد من جسمي",
    "وجهي يتدلى ولا أستطيع الكلام",
    "ضعف مفاجئ في ذراعي وساقي من جانب واحد",
    "لا أستطيع رفع ذراعي وكلامي مختلط",
], "Stroke", "Neurology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Meningitis
add([
    "I have a strong headache with neck stiffness",
    "severe headache, stiff neck, and fever with light sensitivity",
    "I cannot bend my neck and have high fever and headache",
    "صداع شديد مع تصلب في الرقبة",
    "صداع شديد وتصلب في الرقبة وحمى مع حساسية للضوء",
    "لا أستطيع ثني رقبتي وعندي حمى وصداع",
], "Meningitis", "Neurology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Foreign Body Aspiration
add([
    "I swallowed something and I'm choking",
    "something is stuck in my throat and I cannot breathe",
    "my child swallowed a small object and is choking",
    "ابتلعت شيء وأنا أختنق",
    "شيء عالق في حلقي ولا أستطيع التنفس",
    "طفلي ابتلع جسماً صغيراً ويختنق",
], "Foreign Body Aspiration", "Emergency Medicine", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Otitis Media
add([
    "my ear hurts and I have hearing loss",
    "ear pain with fluid coming from my ear",
    "I have ear pain and muffled hearing after a cold",
    "ألم في الأذن وفقدان السمع",
    "ألم في الأذن مع خروج سائل",
    "ألم في الأذن وسمع مكتوم بعد نزلة برد",
], "Otitis Media", "ENT", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Jaundice
add([
    "I have yellow skin and eyes",
    "my skin and whites of my eyes are yellow",
    "yellow discoloration in skin and urine is dark",
    "اصفرار في الجلد والعينين",
    "جلدي وبياض عيني أصفر",
    "اصفرار في الجلد والبول داكن",
], "Jaundice", "Gastroenterology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Hemoptysis
add([
    "I cough up blood",
    "I am coughing blood when I cough",
    "there is blood in my sputum",
    "أسعل دماً",
    "أسعل وأخرج دماً",
    "يوجد دم في بلغمي",
], "Hemoptysis", "Pulmonology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# GERD
add([
    "I have a burning sensation in my chest after eating",
    "heartburn after every meal",
    "acid comes up into my throat especially when lying down",
    "أشعر بحرقة في الصدر بعد الأكل",
    "حرقة معدة بعد كل وجبة",
    "حمض يصعد إلى حلقي خاصة عند الاستلقاء",
], "GERD", "Gastroenterology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Knee Injury
add([
    "my knee is swollen after a fall",
    "knee pain and swelling after sports",
    "I cannot bend my knee after twisting it",
    "ركبتي متورمة بعد سقوط",
    "ألم وتورم في الركبة بعد الرياضة",
    "لا أستطيع ثني ركبتي بعد التواء",
], "Knee Injury", "Orthopedics", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# PCOS
add([
    "I have irregular periods and pelvic pain",
    "my periods are late and I have facial hair and acne",
    "irregular menstrual cycle with weight gain",
    "دورتي غير منتظمة وألم في الحوض",
    "دورتي متأخرة وعندي شعر في الوجه وحبوب",
    "دورة شهرية غير منتظمة مع زيادة في الوزن",
], "PCOS", "Obstetrics & Gynecology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Arrhythmia
add([
    "I feel palpitations and fast heartbeat",
    "my heart beats irregularly and fast",
    "I have sudden episodes of rapid heartbeat",
    "أشعر بخفقان وتسارع في ضربات القلب",
    "قلبي يدق بشكل غير منتظم وسريع",
    "عندي نوبات مفاجئة من سرعة ضربات القلب",
], "Arrhythmia", "Cardiology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Asthma
add([
    "my child has difficulty breathing at night",
    "I feel chest tightness and wheeze when I exercise",
    "shortness of breath and wheezing that comes and goes",
    "I need my inhaler often because of breathlessness",
    "طفلي يصعب عليه التنفس في الليل",
    "أشعر بضيق في الصدر وصفير عند التمرين",
    "ضيق تنفس وصفير يأتي ويذهب",
    "أحتاج بخاخي كثيراً بسبب ضيق التنفس",
], "Asthma", "Pulmonology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Migraine
add([
    "I have a headache only on one side with nausea",
    "throbbing headache on one side with light sensitivity",
    "my head is pounding on one side and I feel like vomiting",
    "صداع في جانب واحد مع غثيان",
    "صداع نابض في جانب واحد مع حساسية للضوء",
    "رأسي يدق في جانب واحد وأشعر أنني سأتقيأ",
], "Migraine", "Neurology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Retinal Detachment
add([
    "my vision suddenly disappeared in one eye",
    "I see flashes of light and a curtain over my vision",
    "I have floaters and sudden vision loss",
    "اختفت رؤيتي في عين واحدة فجأة",
    "أرى وميضاً وستارة أمام عيني",
    "عندي أجسام طائرة وفقدان مفاجئ في الرؤية",
], "Retinal Detachment", "Ophthalmology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Parkinson's Disease
add([
    "I have tremors in my hands and walk slowly",
    "my hands shake and I have trouble with balance",
    "slow movements, trembling hands, and stiff muscles",
    "يدي ترتجف وأمشي ببطء",
    "يداي ترتعشان ولدي مشكلة في التوازن",
    "حركات بطيئة وارتجاف يدين وتصلب عضلات",
], "Parkinson's Disease", "Neurology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Breast Mass
add([
    "I feel a lump in my breast",
    "I found a hard lump in my breast",
    "I have a painless mass in my breast",
    "أشعر بكتلة في الثدي",
    "وجدت كتلة صلبة في ثديي",
    "عندي كتلة غير مؤلمة في الثدي",
], "Breast Mass", "Oncology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Urinary Retention
add([
    "I cannot pass urine and have lower abdominal pain",
    "I feel I need to urinate but nothing comes out",
    "bladder is full but I cannot urinate",
    "لا أستطيع التبول وألم أسفل البطن",
    "أشعر أنني أريد التبول لكن لا يخرج شيء",
    "المثانة ممتلئة لكن لا أستطيع التبول",
], "Urinary Retention", "Urology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Gallstones
add([
    "I have pain in the right side and nausea after eating fatty food",
    "sharp pain in upper right abdomen after meals",
    "right upper belly pain that radiates to shoulder",
    "ألم في الجانب الأيمن وغثيان بعد الأكل الدسم",
    "ألم حاد في أعلى البطن الأيمن بعد الوجبات",
    "ألم في أعلى البطن الأيمن يمتد للكتف",
], "Gallstones", "Gastroenterology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Epilepsy
add([
    "I had a seizure",
    "I shook uncontrollably and lost awareness",
    "I had convulsions and fell",
    "تعرضت لنوبة تشنجية",
    "اهتززت بشكل لا إرادي وفقدت الوعي",
    "أصابني تشنج وسقطت",
], "Epilepsy", "Neurology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Appendicitis
add([
    "I have severe pain around my navel that moved to the right",
    "pain in lower right abdomen with fever and nausea",
    "my right lower belly hurts badly and I have fever",
    "I have pain in lower right abdomen",
    "ألم شديد حول السرة انتقل للجانب الأيمن",
    "ألم في أسفل البطن الأيمن مع حمى وغثيان",
    "أسفل بطني الأيمن يؤلمني بشدة ومعه حمى",
    "ألم في أسفل البطن الأيمن",
], "Appendicitis", "General Surgery", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Pneumonia
add([
    "I have fever and difficulty breathing after travel",
    "high fever, cough with green sputum, and chest pain",
    "I have a productive cough and fever and shortness of breath",
    "حمى وصعوبة في التنفس بعد السفر",
    "حمى عالية وسعال مع بلغم أخضر وألم في الصدر",
    "عندي سعال مع بلغم وحمى وضيق تنفس",
], "Pneumonia", "Pulmonology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Gout
add([
    "I have a swollen and painful big toe",
    "sudden severe pain in my big toe at night",
    "my toe is red, swollen, and very painful",
    "إبهام القدم متورم ومؤلم",
    "ألم شديد مفاجئ في إبهام قدمي ليلاً",
    "إبهامي أحمر ومتورم ومؤلم جداً",
], "Gout", "Rheumatology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Hypothyroidism
add([
    "I feel tired all the time and have hair loss and weight gain",
    "I am always cold, gaining weight, and losing hair",
    "fatigue, constipation, weight gain, and dry skin",
    "أشعر بتعب دائم وتساقط شعر وزيادة وزن",
    "أشعر بالبرد دائماً وأزيد في الوزن وشعري يتساقط",
    "إرهاق وإمساك وزيادة وزن وجفاف الجلد",
], "Hypothyroidism", "Endocrinology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Hyperthyroidism
add([
    "I have palpitations, weight loss, and sweating",
    "my heart races, I lose weight, and I am always nervous",
    "I sweat a lot, my hands shake, and I lose weight",
    "خفقان وفقدان وزن وتعرق",
    "قلبي يتسارع وأفقد وزناً وأكون دائماً متوتراً",
    "أتعرق كثيراً ويداي ترتعشان وأفقد وزناً",
], "Hyperthyroidism", "Endocrinology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Kidney Stones
add([
    "I have severe pain in my side radiating to the groin",
    "sharp stabbing pain in my back that moves to the lower abdomen",
    "excruciating pain in my flank that comes in waves",
    "ألم شديد في الجانب يمتد للأربية",
    "ألم طعن حاد في ظهري ينتقل لأسفل البطن",
    "ألم شديد في الخاصرة يجيء على شكل موجات",
], "Kidney Stones", "Urology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Anxiety Disorder
add([
    "I feel anxious all the time and cannot sleep",
    "I have constant worry and my heart races",
    "I feel nervous, cannot relax, and have panic attacks",
    "أشعر بقلق دائم ولا أستطيع النوم",
    "عندي قلق مستمر وقلبي يتسارع",
    "أشعر بتوتر ولا أستطيع الاسترخاء وعندي نوبات هلع",
], "Anxiety Disorder", "Psychiatry", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Heart Failure
add([
    "I have swelling in both legs and difficulty breathing",
    "my ankles and legs are swollen and I get breathless lying flat",
    "swollen ankles and shortness of breath",
    "تورم في الساقين وصعوبة في التنفس",
    "كاحلاي وساقاي متورمتان وأشعر بضيق تنفس عند الاستلقاء",
    "تورم في الكاحلين وضيق تنفس",
], "Heart Failure", "Cardiology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Anemia
add([
    "I feel extreme fatigue and cannot get out of bed",
    "I am very pale and tired and feel dizzy when I stand",
    "I feel weak and breathless with a fast heartbeat",
    "أشعر بإرهاق شديد ولا أستطيع النهوض من الفراش",
    "وجهي شاحب جداً وأشعر بدوخة عند الوقوف",
    "أشعر بضعف وضيق تنفس مع سرعة في القلب",
], "Anemia", "Internal Medicine", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Scabies
add([
    "I have severe itching at night especially between fingers",
    "itching that is worse at night with small lines on skin",
    "very itchy rash between my fingers and on wrists",
    "حكة شديدة ليلاً خاصة بين الأصابع",
    "حكة تزداد ليلاً مع خطوط صغيرة على الجلد",
    "طفح يحك بين الأصابع وعلى الرسغين",
], "Scabies", "Dermatology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Sinusitis
add([
    "I have nasal congestion and yellow discharge",
    "my face hurts and my nose is blocked with thick mucus",
    "headache around the eyes and nose with blocked nose",
    "احتقان في الأنف وإفرازات صفراء",
    "وجهي يؤلمني وأنفي مسدود مع مخاط سميك",
    "صداع حول العينين والأنف مع احتقان",
], "Sinusitis", "ENT", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Shingles
add([
    "I have a rash that forms a band around my waist with pain",
    "painful blistering rash on one side of my body",
    "burning painful rash that wraps around my chest",
    "طفح على شكل حزام حول الخصر مع ألم",
    "طفح بثري مؤلم على جانب واحد من جسمي",
    "طفح حارق مؤلم يلتف حول صدري",
], "Shingles", "Dermatology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Deep Vein Thrombosis
add([
    "I have swelling in my leg after a long trip",
    "my leg is swollen, red, and painful after a flight",
    "one leg is swollen and warm and painful",
    "تورم في الساق بعد سفر طويل",
    "ساقي متورمة وحمراء ومؤلمة بعد رحلة جوية",
    "ساق واحدة متورمة ودافئة ومؤلمة",
], "Deep Vein Thrombosis", "Vascular Surgery", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Anaphylaxis
add([
    "I have a severe allergic reaction, face is swelling",
    "my throat is closing and I cannot breathe after eating",
    "severe allergic reaction with hives and face swelling",
    "لدي حساسية شديدة ووجهي يتورم",
    "حلقي يضيق ولا أستطيع التنفس بعد الأكل",
    "حساسية شديدة مع شرى وتورم في الوجه",
], "Anaphylaxis", "Emergency Medicine", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Peripheral Neuropathy
add([
    "I have numbness in my hands and feet",
    "tingling and burning in my feet",
    "pins and needles in my hands and legs",
    "تنميل في اليدين والقدمين",
    "وخز وحرقة في قدمي",
    "تنميل في يدي وساقي",
], "Peripheral Neuropathy", "Neurology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Colorectal Disease
add([
    "I have blood in my stool",
    "I notice fresh blood when I use the toilet",
    "blood mixed with stool and change in bowel habits",
    "يوجد دم في البراز",
    "ألاحظ دماً عند استخدام الحمام",
    "دم مع البراز وتغير في عادات الأمعاء",
], "Colorectal Disease", "Gastroenterology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Suicidal Ideation
add([
    "I feel sad, worthless, and have thoughts of self harm",
    "I am thinking about ending my life",
    "I have thoughts of hurting myself",
    "أشعر بالحزن والعجز ولدي أفكار إيذاء النفس",
    "أفكر في إنهاء حياتي",
    "عندي أفكار لإيذاء نفسي",
], "Suicidal Ideation", "Psychiatry", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Peptic Ulcer Bleeding
add([
    "I have stomach pain and black stool",
    "dark tarry stools and stomach pain",
    "I vomited blood and have black stool",
    "ألم في المعدة وبراز أسود",
    "براز داكن قطراني وألم في المعدة",
    "تقيأت دماً وعندي براز أسود",
], "Peptic Ulcer Bleeding", "Gastroenterology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Fracture
add([
    "I have a broken bone after an accident",
    "I fell and my arm is very painful and deformed",
    "my bone cracked and I cannot move it",
    "كسر في العظام بعد حادث",
    "سقطت وذراعي مؤلمة جداً ومشوهة",
    "عظمتي تكسرت ولا أستطيع تحريكها",
], "Fracture", "Orthopedics", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Hypertensive Crisis
add([
    "I have high blood pressure and headache",
    "my blood pressure is dangerously high and I have a severe headache",
    "very high BP with headache and blurred vision",
    "ضغط الدم مرتفع جداً وصداع شديد",
    "ضغطي عالٍ بشكل خطير وعندي صداع شديد",
    "ضغط مرتفع جداً مع صداع وعدم وضوح في الرؤية",
], "Hypertensive Crisis", "Cardiology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Hernia
add([
    "I have a painless swelling in the groin",
    "a bulge in my groin that appears when I stand",
    "I have a lump in my groin that goes in when I lie down",
    "تورم غير مؤلم في منطقة الأربية",
    "انتفاخ في الأربية يظهر عند الوقوف",
    "عندي كتلة في الأربية تختفي عند الاستلقاء",
], "Hernia", "General Surgery", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Pyelonephritis
add([
    "I feel burning when urinating and have fever",
    "high fever, back pain, and pain when urinating",
    "I have fever, chills, and painful urination",
    "حرقة عند التبول مع حمى",
    "حمى عالية وألم في الظهر وألم عند التبول",
    "عندي حمى وقشعريرة وألم عند التبول",
], "Pyelonephritis", "Nephrology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Pulmonary Fibrosis
add([
    "I have a persistent dry cough and breathlessness",
    "I am getting more breathless over months with dry cough",
    "progressive shortness of breath and dry cough",
    "سعال جاف مستمر وضيق تنفس",
    "ضيق تنفسي يزداد على مدى أشهر مع سعال جاف",
    "ضيق تنفس تدريجي وسعال جاف",
], "Pulmonary Fibrosis", "Pulmonology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Type 1 Diabetes
add([
    "I have increased thirst, frequent urination, and weight loss",
    "child is very thirsty, urinating a lot, and losing weight",
    "sudden weight loss with excessive thirst in a young person",
    "عطش شديد وتبول متكرر وفقدان وزن",
    "الطفل عطشان جداً ويتبول كثيراً ويفقد وزناً",
    "فقدان وزن مفاجئ مع عطش مفرط عند شخص صغير",
], "Type 1 Diabetes", "Endocrinology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Lymphoma
add([
    "I feel weak and have weight loss and night sweats",
    "painless lump in my neck with fever and night sweats",
    "I have swollen lymph nodes and I lose weight",
    "أشعر بضعف وفقدان وزن وتعرق ليلي",
    "كتلة غير مؤلمة في رقبتي مع حمى وتعرق ليلي",
    "عندي تضخم في الغدد الليمفاوية وأفقد وزناً",
], "Lymphoma", "Oncology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Glaucoma
add([
    "I feel severe pain around my eye and light sensitivity",
    "severe eye pain with nausea and blurred vision",
    "sudden eye pain with seeing rainbow halos",
    "ألم شديد حول عيني وحساسية للضوء",
    "ألم شديد في العين مع غثيان وعدم وضوح",
    "ألم مفاجئ في العين مع رؤية هالات قوس قزح",
], "Glaucoma", "Ophthalmology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Hematuria
add([
    "I have blood in my urine",
    "my urine is red or pink",
    "I noticed blood when I urinated",
    "يوجد دم في البول",
    "بولي أحمر أو وردي",
    "لاحظت دماً عند التبول",
], "Hematuria", "Urology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Febrile Convulsion
add([
    "my child has a fever with a febrile seizure",
    "my child had a seizure because of high fever",
    "طفلي تشنج من الحمى",
    "طفلي أصابه تشنج بسبب الحمى العالية",
], "Febrile Convulsion", "Pediatrics", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Cellulitis
add([
    "I have pain and redness in my leg with warmth",
    "my skin is red, swollen, and warm to touch",
    "redness spreading on my leg with fever",
    "ألم واحمرار في الساق مع دفء",
    "جلدي أحمر ومتورم ودافئ عند اللمس",
    "احمرار منتشر في ساقي مع حمى",
], "Cellulitis", "Dermatology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Melanoma
add([
    "I have a mole that changed color and shape",
    "a dark spot on my skin is growing and has irregular edges",
    "new mole that bleeds and changes shape",
    "خال غير لونه وشكله",
    "بقعة داكنة على جلدي تكبر وحوافها غير منتظمة",
    "خال جديد ينزف ويتغير شكله",
], "Melanoma", "Dermatology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Constipation
add([
    "I have constipation and bloating for a week",
    "I have not passed stool in several days with abdominal pain",
    "hard stools, straining, and bloating",
    "إمساك وانتفاخ لمدة أسبوع",
    "لم أتبرز لعدة أيام مع ألم في البطن",
    "براز صلب وجهد عند التبرز وانتفاخ",
], "Constipation", "Gastroenterology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Burn
add([
    "I burned my hand with hot water",
    "I have a burn from a flame on my arm",
    "skin is red and blistered after a burn",
    "أحرقت يدي بالماء الساخن",
    "عندي حرق من لهب في ذراعي",
    "الجلد أحمر ومتقرح بعد الحرق",
], "Burn", "Emergency Medicine", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Poisoning
add([
    "I have swallowed a poisonous substance",
    "my child ate something poisonous",
    "I took too many pills by accident",
    "ابتلعت مادة سامة",
    "طفلي أكل شيئاً ساماً",
    "تناولت حبوباً كثيرة بالخطأ",
], "Poisoning", "Emergency Medicine", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Croup
add([
    "my child has a barking cough at night",
    "my child has a strange barking cough and hoarse voice",
    "طفلي عنده سعال نباحي في الليل",
    "طفلي عنده سعال نباحي غريب وصوت أجش",
], "Croup", "Pediatrics", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Atrial Fibrillation
add([
    "I feel my heart skipping beats",
    "my heart flutters and is irregular",
    "أشعر أن قلبي يتوقف بين الحين والآخر",
    "قلبي يرفرف وغير منتظم",
], "Atrial Fibrillation", "Cardiology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Dementia
add([
    "I feel confused and do not recognize my family",
    "my parent forgets everything and gets lost at home",
    "أشعر بارتباك ولا أعرف عائلتي",
    "والدي ينسى كل شيء ويضيع في البيت",
], "Dementia", "Neurology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Traumatic Brain Injury
add([
    "I fell and hit my head, now I am vomiting",
    "after hitting my head I have severe headache and vomiting",
    "سقطت وضربت رأسي والآن أتقيأ",
    "بعد ضربة الرأس عندي صداع شديد وقيء",
], "Traumatic Brain Injury", "Neurology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Skin Cancer
add([
    "I have a bump on my skin that bleeds",
    "a wound on my skin that does not heal",
    "عندي كتلة على الجلد تنزف",
    "جرح على جلدي لا يلتئم",
], "Skin Cancer", "Dermatology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Peripheral Artery Disease
add([
    "I have pain in my calf when walking",
    "leg pain that stops me when I walk",
    "ألم في الساق عند المشي",
    "ألم في الساق يوقفني عند المشي",
], "Peripheral Artery Disease", "Vascular Surgery", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Varicose Veins
add([
    "I have swollen painful varicose veins in my leg",
    "I have twisted bulging veins in my legs",
    "دوالي مؤلمة في الساق",
    "عندي أوردة ملتوية ومنتفخة في ساقي",
], "Varicose Veins", "Vascular Surgery", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Tinnitus
add([
    "I have difficulty hearing and ringing in my ears",
    "constant ringing buzzing in my ears",
    "صعوبة في السمع وطنين في الأذنين",
    "طنين مستمر في أذني",
], "Tinnitus", "ENT", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# PTSD
add([
    "I have frequent nightmares and flashbacks after an accident",
    "I cannot stop reliving a traumatic event",
    "كوابيس متكررة وذكريات مؤلمة بعد حادث",
    "لا أستطيع التوقف عن استعادة حدث مؤلم",
], "PTSD", "Psychiatry", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Unexplained Weight Loss
add([
    "I lost a lot of weight without trying",
    "unexplained rapid weight loss",
    "فقدت وزناً كثيراً بدون سبب",
    "فقدان وزن سريع بدون سبب واضح",
], "Unexplained Weight Loss", "Oncology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Carpal Tunnel Syndrome
add([
    "I have pain and swelling in my wrist",
    "numbness and tingling in my hand that wakes me at night",
    "ألم وتنميل في الرسغ",
    "تنميل في يدي يوقظني في الليل",
], "Carpal Tunnel Syndrome", "Orthopedics", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Allergic Rhinitis
add([
    "I have watery eyes and sneezing every spring",
    "itchy nose, sneezing, and watery eyes",
    "دموع وعطس كل ربيع",
    "أنف يحك وعطس ودموع",
], "Allergic Rhinitis", "ENT", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Thyroid Nodule
add([
    "I have a lump in my neck that is growing",
    "I feel a mass in my neck",
    "كتلة في الرقبة تكبر",
    "أشعر بكتلة في رقبتي",
], "Thyroid Nodule", "Endocrinology", "Important")

# ─────────────────────────────────────────────────────────────────────────────
# Liver Abscess
add([
    "I have pain in the upper right abdomen and fever",
    "right upper quadrant pain with high fever",
    "ألم في أعلى البطن الأيمن وحمى",
    "ألم في الربع العلوي الأيمن مع حمى عالية",
], "Liver Abscess", "Gastroenterology", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Epiglottitis
add([
    "I have painful swallowing and drooling",
    "I cannot swallow and I am drooling and have fever",
    "ألم شديد عند البلع وسيلان اللعاب",
    "لا أستطيع البلع ولعابي يسيل وعندي حمى",
], "Epiglottitis", "ENT", "Emergency")

# ─────────────────────────────────────────────────────────────────────────────
# Diabetic Neuropathy
add([
    "I feel burning in my foot and cannot feel it well",
    "my feet are numb and burn",
    "أشعر بحرقة في قدمي وفقدان الإحساس",
    "قدماي خدراتان وتحترقان",
], "Diabetic Neuropathy", "Endocrinology", "Normal")

# ─────────────────────────────────────────────────────────────────────────────
# Respiratory Failure
add([
    "I cannot breathe and my lips are turning blue",
    "severe breathing difficulty with blue lips",
    "لا أستطيع التنفس وشفاهي تزرق",
    "صعوبة شديدة في التنفس مع زرقة في الشفاه",
], "Respiratory Failure", "Emergency Medicine", "Emergency")

def main():
    df = pd.DataFrame(ROWS)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"[OK] Saved {len(df)} rows to {OUT}")
    print(f"     Unique diseases: {df['disease'].nunique()}")
    print(f"     Min rows/disease: {df['disease'].value_counts().min()}")
    print(f"     Avg rows/disease: {df['disease'].value_counts().mean():.1f}")

if __name__ == "__main__":
    main()
