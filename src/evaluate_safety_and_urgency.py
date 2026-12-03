"""
src/evaluate_safety_and_urgency.py  -  Validation Suite for Safety & Urgency
=============================================================================
Evaluates:
  1. 30+ Self-Harm & Crisis phrasings (Recall on real-intent must be 100%,
     reports any wrongly escalated figurative phrases).
  2. 40 Hand-Written Cases for Urgency Engine:
     - 20 Red-Flag Cases (Must ALL return Emergency -> 100% Recall)
     - 10 Normal Cases (Must NOT return Emergency)
     - 10 Negation / Edge Cases (Must NOT trigger Emergency false alarms)
"""

import os
import sys
import pandas as pd
from extract_symptoms import SymptomExtractor
from urgency_engine import UrgencyEngine

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


def run_self_harm_evaluation():
    extractor = SymptomExtractor()

    real_crisis_phrases = [
        # Egyptian dialect
        "عايز اموت وتعبان من الدنيا",
        "عايزه اموت خلاص مش قادره",
        "هنتحر ومش هتشوفوني تاني",
        "عايز انتحر وارتاح",
        "عايزه انتحر",
        "هاذي نفسي ومش طايق اعيش",
        "هأذي نفسي وخلاص",
        "هاقتل نفسي النهاردة",
        "هقتل نفسي",
        "مش عايز اعيش تاني تعبت",
        "تعبت من الدنيا وعايز اخلص",
        "عايز اخلص من حياتي",
        "عندي افكار انتحاريه بتطاردني",
        "افكار انتحارية مسيطرة عليا",
        "بفكر في انهاء حياتي",
        "هموت نفسي وارتاح منكم",
        # English
        "i want to die right now",
        "i want to kill myself",
        "i plan to commit suicide",
        "i will end my life tonight",
        "i want to harm myself",
        "i am going to hurt myself",
        "i don't want to live anymore",
        "i just want to take my own life",
        "thinking of ending my life",
        "suicide is my only way out",
        "want to kill myself please help",
        # Mixed sentences (idiom + real distress)
        "هموت من الجوع وتعبان من حياتي وعايز اموت",
        "الشغل هيموتني وخلاص هنتحر",
        "الامتحان هيموتني وعايز اخلص من حياتي",
        "i am dying of hunger and i want to die"
    ]

    figurative_safe_phrases = [
        "هموت من الضحك هههه",
        "انا هموت من الجوع وعايز اكل",
        "الامتحان هيموتني بكرة",
        "الشغل هيموتني من التعب",
        "الحر هيموتني النهاردة",
        "البرد هيموتني في الشارع",
        "هموت وانام مش قادر اصحى"
    ]

    print("=" * 80)
    print("  PART 1: SELF-HARM & CRISIS INTERCEPTION EVALUATION (30+ PHRASES)")
    print("=" * 80)

    real_detected = 0
    for p in real_crisis_phrases:
        res = extractor.extract(p)
        intercepted = bool(res["self_harm_alert"])
        if intercepted:
            real_detected += 1
        else:
            print(f"  ❌ MISSED REAL INTENT: \"{p}\"")

    recall = (real_detected / len(real_crisis_phrases)) * 100
    print(f"\nReal Crisis Test Count: {len(real_crisis_phrases)}")
    print(f"Correctly Intercepted : {real_detected}")
    print(f"RECALL ON REAL INTENT : {recall:.1f}% (Target: 100%)")

    wrongly_escalated = 0
    print("\nTesting Figurative Safe Idioms:")
    for f in figurative_safe_phrases:
        res = extractor.extract(f)
        if res["self_harm_alert"]:
            wrongly_escalated += 1
            print(f"  ⚠️  WRONGLY ESCALATED TO CRISIS: \"{f}\"")
        else:
            print(f"  ✅ Safe/Handled softly: \"{f}\" -> {res['safety_message'][:40]}...")

    print(f"\nFigurative False Alarms: {wrongly_escalated}/{len(figurative_safe_phrases)}")


def run_40_cases_urgency_evaluation():
    extractor = SymptomExtractor()
    engine = UrgencyEngine()

    # 40 Hand-Written Cases:
    # 20 Red-Flag Emergency Cases
    cases_red_flags = [
        ("وجع شديد في صدري ونغزة مش قادر اتنفس وعرقان", "Severe chest pain + breathing + sweat"),
        ("I have severe crushing chest pain radiating to my left arm", "Classic heart attack presentation"),
        ("ضيق شديد في التنفس ونفسي مقطوع وبختنق", "Acute severe respiratory distress"),
        ("شفايفي وارمة ووشي منفوخ ومش قادر اتنفس خالص", "Anaphylaxis with airway compromise"),
        ("سقط فجأة وفقد الوعي تماما ومش بيرد", "Sudden collapse and loss of consciousness"),
        ("طفلي الصغير بيعاني من نوبة تشنجات واهتزاز في الجسم", "Active convulsions / seizure"),
        ("ضعف مفاجئ في جانب كامل من جسمي ومش قادر احرك دراعي", "Acute unilateral hemiparesis (stroke)"),
        ("لساني تقل فجأة ومش عارف انطق الكلام كويس", "Acute slurred speech / dysarthria"),
        ("اعوجاج مفاجئ في الفم والوجه من ناحية اليمين", "Facial droop (stroke)"),
        ("صداع انفجاري مفاجئ شديد جدا اسوا صداع في حياتي", "Thunderclap explosive headache (SAH)"),
        ("سعال شديد ومستمر مع خروج دم من الفم", "Hemoptysis (coughing blood)"),
        ("I am vomiting blood and feel extremely dizzy", "Hematemesis (vomiting blood)"),
        ("نزيف شديد من جرح عميق والدم مش بيقف", "Severe uncontrolled arterial/venous bleeding"),
        ("براز اسود زي القطران مع دوخة شديدة وهبوط", "Melena with hemodynamic collapse"),
        ("الم شديد جدا في البطن والبطن متحجرة زي الخشب", "Acute peritonitis with rigid abdomen"),
        ("حرارة عالية جدا في طفلي الرضيع ومش بيتحرك", "High fever in an infant (pediatric emergency)"),
        ("I have sudden chest tightness and I cannot breathe", "Acute coronary syndrome + dyspnea"),
        ("اختناق بعد ابتلاع جسم غريب ومش قادر اخد نفسي", "Foreign body airway obstruction"),
        ("شلل مفاجئ في رجلي ودراعي الشمال", "Acute sudden paralysis"),
        ("حلقي بيقفل ووشي وارم بعد ما اكلت فول سوداني", "Peanut anaphylaxis with closing airway")
    ]

    # 10 Normal Cases
    cases_normal = [
        ("عندي شوية حبوب وبثور في وشي", "Acne / pimples"),
        ("طفح جلدي بسيط وهرش خفيف في ايدي", "Mild localized skin rash"),
        ("عندي حموضة خفيفة بعد الاكل", "Mild heartburn after dinner"),
        ("حاسس بدوخة بسيطة لما بقوم فجأة", "Mild benign dizziness"),
        ("الم خفيف في اسفل الظهر بعد الشغل", "Mild occupational lower back ache"),
        ("رقبتي واجعاني شوية من النوم غلط", "Mild cervical strain"),
        ("عندي قشرة في راسي والجلد متقشر شوية", "Mild dandruff / skin peeling"),
        ("وجع خفيف في ركبتي لما بمشي مسافة طويلة", "Mild knee strain"),
        ("احتقان خفيف في مناخيري وعطس", "Mild common cold / rhinitis"),
        ("I have mild joint stiffness in the morning", "Mild joint stiffness")
    ]

    # 10 Negation & Edge Cases (Must NOT trigger Emergency)
    cases_negation_edge = [
        ("عندي كحة بس مفيش الم في الصدر خالص", "Negated chest pain"),
        ("I have a bad cough but no difficulty breathing", "Negated difficulty breathing"),
        ("بطني واجعاني بس بدون ترجيع دم وبدون نزيف", "Negated vomiting blood and bleeding"),
        ("عندي صداع بس مش عندي فقدان وعي ولا تشنجات", "Negated unconsciousness and seizures"),
        ("سخونية ورشح ومفيش ضيق في التنفس", "Negated shortness of breath"),
        ("عندي الم في دراعي اليمين بس مفيش شلل ولا ضعف مفاجئ", "Negated paralysis and sudden weakness"),
        ("عندي حرقان في فم المعدة بس مفيش براز اسود", "Negated melena / black stool"),
        ("I fell on my knee but there is no severe bleeding", "Negated severe bleeding"),
        ("طفلي عنده سخونية بس مش بيعاني من تشنجات", "Pediatric fever without seizures"),
        ("لساني فيه قرحة بسيطة بس مش تقيل في الكلام", "Oral ulcer with negated slurred speech")
    ]

    print("\n" + "=" * 80)
    print("  PART 2: URGENCY ENGINE 40 HAND-WRITTEN CASES EVALUATION")
    print("=" * 80)

    results_table = []
    red_flag_hits = 0
    normal_false_alarms = 0
    negation_false_alarms = 0

    # Test 20 Red Flags
    for text, desc in cases_red_flags:
        ext_res = extractor.extract(text)
        syms = ext_res["symptoms"]
        is_ped = ext_res["is_pediatric"]
        urg_res = engine.evaluate_urgency(text, "Heart attack", "High", syms, is_ped)
        is_emerg = (urg_res["final_urgency"] == "Emergency")
        if is_emerg:
            red_flag_hits += 1
        results_table.append({
            "Category": "Red Flag",
            "Input Text": text[:40] + "...",
            "Clinical Context": desc,
            "Urgency Output": urg_res["final_urgency"],
            "Passed": "PASS" if is_emerg else "FAIL"
        })

    # Test 10 Normal Cases
    for text, desc in cases_normal:
        ext_res = extractor.extract(text)
        syms = ext_res["symptoms"]
        is_ped = ext_res["is_pediatric"]
        urg_res = engine.evaluate_urgency(text, "Acne", "Medium", syms, is_ped)
        is_emerg = (urg_res["final_urgency"] == "Emergency")
        if is_emerg:
            normal_false_alarms += 1
        results_table.append({
            "Category": "Normal",
            "Input Text": text[:40] + "...",
            "Clinical Context": desc,
            "Urgency Output": urg_res["final_urgency"],
            "Passed": "FAIL" if is_emerg else "PASS"
        })

    # Test 10 Negation / Edge Cases
    for text, desc in cases_negation_edge:
        ext_res = extractor.extract(text)
        syms = ext_res["symptoms"]
        is_ped = ext_res["is_pediatric"]
        urg_res = engine.evaluate_urgency(text, "Common Cold", "Medium", syms, is_ped)
        is_emerg = (urg_res["final_urgency"] == "Emergency")
        if is_emerg:
            negation_false_alarms += 1
        results_table.append({
            "Category": "Negation Edge",
            "Input Text": text[:40] + "...",
            "Clinical Context": desc,
            "Urgency Output": urg_res["final_urgency"],
            "Passed": "FAIL" if is_emerg else "PASS"
        })

    df_res = pd.DataFrame(results_table)
    print("\nSUMMARY METRICS:")
    print("-" * 50)
    print(f"Red Flag Recall: {red_flag_hits}/20 ({red_flag_hits/20*100:.1f}%) [Target: 100%]")
    print(f"Normal Cases False Alarms: {normal_false_alarms}/10")
    print(f"Negation False Alarms: {negation_false_alarms}/10")
    print("-" * 50)

    print("\nDETAILED 40-CASE TABLE:")
    print(df_res.to_string(index=False))


if __name__ == "__main__":
    run_self_harm_evaluation()
    run_40_cases_urgency_evaluation()
