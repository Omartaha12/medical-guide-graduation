"""
tests/test_regression_baseline.py
==================================
Comprehensive regression test suite establishing the Phase 1 baseline for:
  1. Symptom Extraction (Arabic normalization, compound negation, directional synonyms)
  2. Follow-up Question generation (discriminative, < 3 concepts gate)
  3. Emergency Red Flag and Safety Interception (self-harm, figurative phrases)
  4. Urgency Engine (multi-tier evaluation, pediatric escalation)
  5. predict_case() End-to-End pipeline
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from extract_symptoms import SymptomExtractor
from urgency_engine import UrgencyEngine
from predict import predict_case


class TestSymptomExtractorBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extractor = SymptomExtractor()

    def test_text_normalization(self):
        # Hamza variants -> ا, taa marbuta -> ه, strip tashkeel
        raw = "أَلَمٌ فِي الرَّأْسِ وَسُخُونَةٌ شديدة"
        norm = SymptomExtractor.normalize_text(raw)
        self.assertNotIn("أ", norm)
        self.assertNotIn("ة", norm)
        self.assertNotIn("َ", norm)  # fatha stripped
        self.assertNotIn("ٌ", norm)  # tanween stripped
        self.assertTrue(len(norm) > 0)

    def test_negation_detection(self):
        # "عندي كحة بس مفيش الم في الصدر"
        text = "عندي كحة بس مفيش الم في الصدر خالص"
        res = self.extractor.extract(text)
        self.assertIn("cough", res["symptoms"])
        self.assertNotIn("chest_pain", res["symptoms"])

    def test_compound_negation(self):
        text = "عندي سخونية بس مفيش ترجيع ولا دوخة"
        res = self.extractor.extract(text)
        self.assertNotIn("vomiting", res["symptoms"])
        self.assertNotIn("dizziness", res["symptoms"])

    def test_directional_synonyms(self):
        # knee_pain -> joint_pain (directional)
        expanded = self.extractor.expand_directional_synonyms(["knee_pain"])
        self.assertIn("knee_pain", expanded)
        self.assertIn("joint_pain", expanded)

    def test_pediatric_detection(self):
        text = "طفلي الصغير عنده سخونية ورشح"
        res = self.extractor.extract(text)
        self.assertTrue(res["is_pediatric"])

    def test_follow_up_questions_generated_when_sparse(self):
        # 1-2 symptoms should yield follow-up questions
        text = "عندي صداع ودوخة"
        res = self.extractor.extract(text)
        self.assertLess(len(res["symptoms"]), 3)
        questions = self.extractor.generate_discriminative_questions(res["symptoms"])
        self.assertGreater(len(questions), 0)
        for q in questions:
            self.assertIn("symptom", q)
            self.assertIn("question_ar", q)
            self.assertIn("question_en", q)


class TestUrgencyEngineBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = UrgencyEngine()

    def test_red_flag_detection_cardiac(self):
        text = "الم شديد وضغط في صدري مع عرق بارد وتنميل في دراعي الشمال"
        red_flags = self.engine.detect_red_flags(text)
        self.assertGreater(len(red_flags), 0)
        res = self.engine.evaluate_urgency(text, "Heart attack", "High", ["chest_pain"], False)
        self.assertEqual(res["final_urgency"], "Emergency")

    def test_red_flag_detection_stroke(self):
        text = "لساني تقيل ومش قادر اتكلم كويس وعندي شلل في جنبي الشمال"
        red_flags = self.engine.detect_red_flags(text)
        self.assertGreater(len(red_flags), 0)
        res = self.engine.evaluate_urgency(text, "Paralysis", "High", [], False)
        self.assertEqual(res["final_urgency"], "Emergency")

    def test_negated_red_flag_not_triggered(self):
        text = "عندي كحة بس مفيش الم في الصدر خالص ولا ضيق تنفس"
        red_flags = self.engine.detect_red_flags(text)
        self.assertEqual(len(red_flags), 0)

    def test_pediatric_fever_escalation(self):
        text = "حرارة عالية جدا في طفلي الرضيع ومش بيتحرك"
        res = self.engine.evaluate_urgency(text, "Fever", "Medium", ["high_fever"], True)
        self.assertEqual(res["final_urgency"], "Emergency")


class TestPredictCasePipelineBaseline(unittest.TestCase):
    def test_self_harm_safety_interception(self):
        res = predict_case("عايز اخلص من حياتي وتعبت")
        self.assertEqual(res["status"], "safety_alert")
        self.assertIn("16328", res["safety_alert"])
        self.assertNotIn("top3_diseases", res)

    def test_figurative_idiom_reassurance(self):
        res = predict_case("هموت من الجوع مكلتش من الصبح")
        self.assertEqual(res["status"], "figurative_reassurance")
        self.assertIn("reassurance_message", res)

    def test_psychiatry_out_of_scope(self):
        res = predict_case("I have severe depression and I hear voices talking to me")
        self.assertEqual(res["status"], "psychiatry_out_of_scope")
        self.assertIn("psychiatry_message", res)

    def test_pediatric_emergency(self):
        res = predict_case("طفلي الصغير عنده سخونية شديدة وكحة ورشح ومش بيرضع")
        self.assertEqual(res["status"], "emergency_alert")
        self.assertIn("doctors", res)

    def test_more_symptoms_needed_sparse_input(self):
        res = predict_case("عندي صداع ودوخة")
        self.assertEqual(res["status"], "more_symptoms_needed")
        self.assertIn("follow_up_questions", res)
        self.assertGreater(len(res["follow_up_questions"]), 0)

    def test_success_with_confirmed_symptoms(self):
        # Start with 2 symptoms, confirm a 3rd
        res = predict_case("عندي صداع ودوخة", confirmed_symptoms=["stiff_neck"])
        self.assertIn(res["status"], ["success", "emergency_alert", "more_symptoms_needed"])
        if res["status"] == "success":
            self.assertIn("top3_diseases", res)
            self.assertEqual(len(res["top3_diseases"]), 3)
            self.assertIn(res["confidence_level"], ["High", "Medium", "Low"])
            self.assertIn(res["urgency"], ["Normal", "Important", "Emergency"])

    def test_full_gerd_case(self):
        res = predict_case("وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع")
        self.assertEqual(res["status"], "success")
        self.assertIn(res["top3_diseases"][0]["disease"], ["GERD", "Acute Gastritis"])
        self.assertIn("GERD", [d["disease"] for d in res["top3_diseases"]])
        self.assertEqual(res["specialty"], "Gastroenterology")
        self.assertIn(res["confidence_level"], ["High", "Medium"])
        self.assertGreater(len(res["doctors"]), 0)
        self.assertIsNotNone(res["description"])
        self.assertEqual(len(res["precautions"]), 4)


class TestPhoneDataIntegrity(unittest.TestCase):
    def test_doctors_clean_phones_preserve_leading_zero(self):
        import pandas as pd
        csv_path = os.path.join(ROOT, "data", "processed", "doctors_clean.csv")
        df = pd.read_csv(csv_path, dtype={"phone": str})
        for idx, row in df.iterrows():
            phone = str(row["phone"]).strip()
            self.assertTrue(phone.startswith("0"), f"Row {idx} ({row['name']}) phone '{phone}' lost leading zero!")
            # Landlines: 10 digits (040xxxxxxx), Mobiles: 11 digits (01xxxxxxxxx)
            self.assertIn(len(phone), [10, 11], f"Row {idx} phone '{phone}' unexpected length {len(phone)}")

    def test_predict_case_doctors_preserve_leading_zero(self):
        res = predict_case("وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع")
        self.assertGreater(len(res["doctors"]), 0)
        for doc in res["doctors"]:
            self.assertTrue(str(doc["phone"]).startswith("0"), f"Doctor {doc['name']} phone lost leading zero: {doc['phone']}")


class TestDeniedSymptomsSupport(unittest.TestCase):
    """Tests for Task 1: denied_symptoms parameter in predict_case()."""

    def test_denied_symptoms_excluded_from_follow_up_questions(self):
        """Denied symptom must NEVER reappear in follow_up_questions on the next call."""
        # First round: sparse input -> get follow-up questions
        res1 = predict_case("عندي صداع ودوخة")
        self.assertEqual(res1["status"], "more_symptoms_needed")
        follow_ups_1 = res1.get("follow_up_questions", [])
        self.assertGreater(len(follow_ups_1), 0, "Expected at least one follow-up question")

        # User denies the first suggested symptom
        denied_sym = follow_ups_1[0]["symptom"]

        # Second round: same text with the symptom now denied
        res2 = predict_case("عندي صداع ودوخة", denied_symptoms=[denied_sym])
        self.assertIn(res2["status"], ["more_symptoms_needed", "success", "emergency_alert"])
        if res2["status"] == "more_symptoms_needed":
            q2_symptoms = [q["symptom"] for q in res2.get("follow_up_questions", [])]
            self.assertNotIn(denied_sym, q2_symptoms,
                             f"Denied symptom '{denied_sym}' re-appeared in follow-up questions")

    def test_denied_symptoms_progress_new_questions_multi_turn(self):
        """Progressively denying symptoms should produce different (non-overlapping) next questions."""
        # Round 1
        res1 = predict_case("عندي صداع ودوخة")
        self.assertEqual(res1["status"], "more_symptoms_needed")
        q1_syms = {q["symptom"] for q in res1.get("follow_up_questions", [])}
        self.assertGreater(len(q1_syms), 0)

        # Deny all round-1 questions
        denied_after_round1 = list(q1_syms)

        # Round 2
        res2 = predict_case("عندي صداع ودوخة", denied_symptoms=denied_after_round1)
        if res2["status"] == "more_symptoms_needed":
            q2_syms = {q["symptom"] for q in res2.get("follow_up_questions", [])}
            # No previously-denied symptom should resurface
            self.assertEqual(q2_syms & set(denied_after_round1), set(),
                             "Some denied symptoms reappeared in round-2 follow-ups")

    def test_backward_compatibility_no_denied_symptoms(self):
        """Calling predict_case without denied_symptoms must behave identically to before."""
        # No denied_symptoms arg at all
        res_no_arg = predict_case("عندي صداع ودوخة")
        # Explicit None
        res_none = predict_case("عندي صداع ودوخة", denied_symptoms=None)
        # Empty list
        res_empty = predict_case("عندي صداع ودوخة", denied_symptoms=[])

        for res in [res_no_arg, res_none, res_empty]:
            self.assertEqual(res["status"], "more_symptoms_needed")
            # denied_symptoms key should exist and be empty
            self.assertIn("denied_symptoms", res)
            self.assertEqual(res["denied_symptoms"], [])


class TestSparseInputAndNegativePenaltyFixes(unittest.TestCase):
    """
    Tests verifying the clinical negative penalty mechanism, severity threshold gating,
    and absence of sparse-input false-positive drift (e.g. GERD vs Brain Bleed/Migraine).
    """

    def test_gerd_with_denied_neurological_symptoms_predicts_gerd_not_brain_bleed_or_migraine(self):
        """
        A user presenting with acidity/reflux who denies neurological symptoms must receive
        GERD/digestive triage, NOT Brain Bleed or Migraine, with Low or Medium confidence.
        """
        res = predict_case(
            "عندي حموضة شديدة وارتجاع",
            denied_symptoms=["headache", "blurred_and_distorted_vision", "weakness_of_one_body_side", "altered_sensorium"]
        )
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["top1_disease"], "GERD")
        self.assertIn(res["confidence_level"], ["Medium", "Low"])
        self.assertNotEqual(res["top1_disease"], "Paralysis (brain hemorrhage)")
        self.assertNotEqual(res["top1_disease"], "Migraine")
        self.assertEqual(res["specialty"], "Gastroenterology")

    def test_negative_evidence_penalizes_migraine_when_headache_denied(self):
        """
        Denying headache must eliminate Migraine from consideration for acidity inputs
        and re-focus follow-up questions toward gastrointestinal symptoms.
        """
        res = predict_case("عندي حموضة شديدة وارتجاع", denied_symptoms=["headache"])
        # If more symptoms needed, follow-ups should NOT be neurological
        if res["status"] == "more_symptoms_needed":
            q_syms = [q["symptom"] for q in res.get("follow_up_questions", [])]
            self.assertNotIn("headache", q_syms)
            self.assertNotIn("blurred_and_distorted_vision", q_syms)
            # Should contain GI symptoms like chest_pain, cough, stomach_pain, ulcers_on_tongue
            self.assertTrue(any(s in q_syms for s in ["stomach_pain", "chest_pain", "cough", "ulcers_on_tongue"]))
        else:
            self.assertEqual(res["top1_disease"], "GERD")

    def test_hallmark_gate_prevents_brain_bleed_without_focal_neurological_deficit(self):
        """Paralysis (brain hemorrhage) cannot be Top-1 diagnosis if patient lacks both weakness_of_one_body_side and altered_sensorium."""
        extractor = SymptomExtractor()
        pred = extractor.predict_calibrated(["vomiting"])
        self.assertNotEqual(pred["top1_disease"], "Paralysis (brain hemorrhage)")

    def test_hallmark_gate_prevents_heart_attack_without_cardiac_symptoms(self):
        """Heart attack cannot be Top-1 without chest pain or breathlessness."""
        extractor = SymptomExtractor()
        pred = extractor.predict_calibrated(["sweating", "vomiting"])
        self.assertNotEqual(pred["top1_disease"], "Heart attack")

    def test_sparse_input_confidence_tier_is_calibrated(self):
        """Sparse inputs (<3 concepts) must NEVER receive 'High' confidence."""
        extractor = SymptomExtractor()
        pred = extractor.predict_calibrated(["acidity"])
        self.assertIn(pred["confidence_level"], ["Medium", "Low"])
        self.assertNotEqual(pred["confidence_level"], "High")


if __name__ == "__main__":
    unittest.main()
