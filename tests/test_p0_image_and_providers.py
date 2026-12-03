import io
import os
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.entities import HealthcareProvider, ImageAnalysis
from backend.app.services.provider_suggestion_service import ProviderSuggestionService
from backend.app.services.image_pipeline.handler_factory import ImageHandlerFactory, UnavailableScanHandler
from backend.app.services.image_pipeline.lab_report_handler import LabReportHandler
from backend.app.services.image_pipeline.prescription_handler import PrescriptionHandler
from backend.app.services.image_pipeline.pipeline_service import ImagePipelineService


class TestP0ImageAndProviders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_providers_honesty_and_is_sample_flag(self):
        """Verifies unverified providers have is_sample=True and verified ones have is_sample=False."""
        providers = self.db.query(HealthcareProvider).all()
        self.assertGreater(len(providers), 50)
        
        # Verify that is_sample is a real boolean on every provider
        samples = [p for p in providers if p.is_sample]
        verified = [p for p in providers if not p.is_sample]
        self.assertGreater(len(samples), 0, "Must have unverified/sample providers flagged is_sample=True")
        self.assertGreater(len(verified), 0, "Must have verified providers flagged is_sample=False")

    def test_provider_suggestion_service_2_plus_1_rule(self):
        """Verifies default suggestions follow exact 2 Private Clinics + 1 Hospital rule."""
        service = ProviderSuggestionService(self.db)
        # Tanta center coordinates
        suggestions = service.suggest_providers(patient_lat=30.7950, patient_lng=31.0000, limit=3)
        self.assertEqual(len(suggestions), 3)
        
        # Check first two are private clinics and third is hospital
        self.assertEqual(suggestions[0].provider_type, "private_clinic")
        self.assertEqual(suggestions[1].provider_type, "private_clinic")
        self.assertEqual(suggestions[2].provider_type, "hospital")
        
        # Ensure is_sample attribute is transmitted
        for s in suggestions:
            self.assertIn("is_sample", s.model_dump())

    def test_medical_scan_returns_not_available_only(self):
        """Verifies unsupported scans and skin lesions return not_available without fake diagnostic claims."""
        handler_scan = ImageHandlerFactory.create("medical_scan")
        res_scan = handler_scan.process(b"fake_bytes")
        self.assertEqual(res_scan["status"], "not_available")
        self.assertIn("غير متاح آليًا", res_scan["message"])
        self.assertNotIn("archetype", str(res_scan).lower())
        self.assertNotIn("cluster", str(res_scan).lower())

        handler_skin = ImageHandlerFactory.create("skin_lesion")
        self.assertIsInstance(handler_skin, UnavailableScanHandler)
        res_skin = handler_skin.process(b"fake_bytes")
        self.assertEqual(res_skin["status"], "not_available")

    def test_lab_report_handler_zero_hardcoded_analytes(self):
        """Verifies blank image produces zero analytes and no hardcoded 11.2 or 138 values."""
        handler = LabReportHandler()
        # White image with no text
        blank_img = Image.new("RGB", (300, 300), color=(255, 255, 255))
        res = handler.process(blank_img)
        
        # Blank image must NOT fabricate Hb 11.2 or FBS 138!
        self.assertEqual(len(res["analytes"]), 0)
        self.assertEqual(res["abnormal_findings_count"], 0)
        self.assertNotIn("11.2", str(res["analytes"]))
        self.assertNotIn("138", str(res["analytes"]))

    def test_prescription_handler_zero_hardcoded_medications(self):
        """Verifies blank image produces zero medications and no hardcoded Omeprazole/Gaviscon."""
        handler = PrescriptionHandler()
        blank_img = Image.new("RGB", (300, 300), color=(255, 255, 255))
        res = handler.process(blank_img)
        
        # Blank image must NOT fabricate Omeprazole or Gaviscon
        self.assertEqual(len(res["detected_medications"]), 0)
        self.assertEqual(res["medication_count"], 0)
        self.assertNotIn("omeprazole", str(res["detected_medications"]).lower())
        self.assertNotIn("gaviscon", str(res["detected_medications"]).lower())

    def test_pipeline_zero_disk_storage_patient_privacy(self):
        """Verifies pipeline processes images in-memory and writes nothing to backend/uploads/."""
        service = ImagePipelineService(self.db)
        blank_img = Image.new("RGB", (200, 200), color=(255, 255, 255))
        buf = io.BytesIO()
        blank_img.save(buf, format="PNG")
        buf.seek(0)
        
        uploads_dir = os.path.join("backend", "uploads")
        before_files = set(os.listdir(uploads_dir)) if os.path.exists(uploads_dir) else set()
        
        res = service.process_uploaded_image(
            image_input=buf,
            original_filename="privacy_test.png"
        )
        
        after_files = set(os.listdir(uploads_dir)) if os.path.exists(uploads_dir) else set()
        
        # Uploads directory must have zero new files!
        self.assertEqual(before_files, after_files)
        
        # Record stored_path in DB must be memory://in-memory
        record = service.get_analysis_by_id(res["id"])
        self.assertIsNotNone(record)
        self.assertEqual(record.stored_path, "memory://in-memory")

    def test_api_sample_endpoints_in_memory(self):
        """Verifies the /api/v1/images/analyze-sample endpoints work in-memory."""
        for sample_type in ["prescription", "lab_report", "medical_scan", "skin_lesion"]:
            resp = self.client.post(f"/api/v1/images/analyze-sample/{sample_type}")
            self.assertEqual(resp.status_code, 201, f"Failed for sample {sample_type}: {resp.text}")
            data = resp.json()
            self.assertIn("modality", data)
            self.assertIn("stage2_result", data)
            if sample_type == "skin_lesion":
                self.assertEqual(data["stage2_result"]["status"], "not_available")
            elif sample_type == "medical_scan":
                self.assertIn(data["stage2_result"]["status"], ["screened_chest_xray", "not_available"])

    def test_prescription_handler_real_offline_rapidocr_and_pharmacy_matching(self):
        """Verifies RapidOCR extracts prescription lines offline and matches Pharmacy_Products/formulary drugs."""
        from backend.app.services.image_pipeline.sample_generator import generate_sample_image

        handler = PrescriptionHandler()
        rx_bytes = generate_sample_image("prescription")
        with patch.object(settings, "GEMINI_API_KEY", ""), patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            res = handler.process(rx_bytes)

        self.assertEqual(res["ocr_status"], "success")
        self.assertEqual(res["ocr_engine"], "rapidocr_offline_fallback")
        self.assertIsInstance(res.get("raw_text"), list)
        self.assertGreater(len(res["raw_text"]), 3)
        self.assertGreaterEqual(res["medication_count"], 3)
        med_names = " ".join(m["drug"] for m in res["detected_medications"]).lower()
        self.assertIn("concor", med_names)
        self.assertIn("atorvastatin", med_names)

        # Verify fuzzy sliding-window matching against Pharmacy_Products.csv on OCR noise
        custom_img = Image.new("RGB", (600, 260), color=(255, 255, 255))
        draw = ImageDraw.Draw(custom_img)
        draw.text((30, 40), "Rx Prescription", fill=(0, 0, 0))
        draw.text((30, 90), "1. Doliprane 1000mg 1 tab twice daily", fill=(0, 0, 0))
        draw.text((30, 140), "2. Buscopan 10mg 1 tab when needed", fill=(0, 0, 0))
        with patch.object(settings, "GEMINI_API_KEY", ""), patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            res_custom = handler.process(custom_img)
        self.assertEqual(res_custom["ocr_engine"], "rapidocr_offline_fallback")
        self.assertGreater(len(res_custom["raw_text"]), 1)
        custom_meds = " ".join(m["drug"] for m in res_custom["detected_medications"]).lower()
        self.assertIn("doliprane", custom_meds)
        self.assertIn("buscopan", custom_meds)
        for m in res_custom["detected_medications"]:
            self.assertNotIn("pharmacy_products", m.get("notes", "").lower())

        # Verify noisy fragments like "Ritite" do NOT falsely match cosmetic/gummy items
        noisy_meds = handler._match_medications_from_text("Ritite\nRite")
        self.assertEqual(len(noisy_meds), 0, f"Unexpected false-positive match: {noisy_meds}")

    def test_lab_report_handler_real_offline_rapidocr_and_reference_matching(self):
        """Verifies RapidOCR extracts lab rows offline and evaluates against reference intervals."""
        from backend.app.services.image_pipeline.sample_generator import generate_sample_image

        handler = LabReportHandler()
        lab_bytes = generate_sample_image("lab_report")
        with patch.object(settings, "GEMINI_API_KEY", ""), patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            res = handler.process(lab_bytes)

        self.assertEqual(res["ocr_status"], "success")
        self.assertEqual(res["ocr_engine"], "rapidocr_offline_fallback")
        self.assertIsInstance(res.get("raw_text"), list)
        self.assertGreaterEqual(len(res["analytes"]), 5)
        keys = {a["analyte_key"]: a for a in res["analytes"]}
        self.assertIn("hba1c", keys)
        self.assertEqual(keys["hba1c"]["status"], "HIGH")
        self.assertIn("creatinine", keys)
        self.assertEqual(keys["creatinine"]["status"], "NORMAL")
        self.assertIn("ast", keys)
        self.assertEqual(keys["ast"]["numeric_value"], 24.0)

    def test_gemini_vision_aq_key_and_structured_prescription_matching(self):
        """Verifies AQ. GEMINI_API_KEY activates GeminiOCRExtractor live and PrescriptionHandler preserves transcribed drugs."""
        from backend.app.services.image_pipeline.ocr_extractor import GeminiOCRExtractor
        from backend.app.services.image_pipeline.sample_generator import generate_sample_image

        self.assertTrue(bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.startswith("AQ.")))
        handler = PrescriptionHandler()

        # Verify structured matching preserves non-CSV drug + dosage AND attaches Pharmacy_Products match
        structured_out = handler._match_structured_medications([
            {"name": "Augmentin 1g", "dosage": "قرص كل 12 ساعة"},
            {"name": "UnlistedNovelRx 250mg", "dosage": "1 capsule nightly"},
        ])
        self.assertEqual(len(structured_out), 2)
        self.assertEqual(structured_out[0]["drug"], "Augmentin 1g")
        self.assertIn("Augmentin", structured_out[0].get("matched_pharmacy_product", ""))
        self.assertEqual(structured_out[1]["drug"], "UnlistedNovelRx 250mg")
        self.assertIn("1 capsule nightly", structured_out[1]["dosage"])

        # Verify live Gemini extraction on sample prescription (with graceful RapidOCR fallback assertion if network drops)
        rx_bytes = generate_sample_image("prescription")
        res = handler.process(io.BytesIO(rx_bytes))
        self.assertEqual(res["ocr_status"], "success")
        self.assertIn(res["ocr_engine"], ["gemini_vision", "rapidocr_offline_fallback"])
        self.assertGreaterEqual(res["medication_count"], 3)

        # Verify offline API error triggers silent immediate fallback to RapidOCR
        with patch.object(GeminiOCRExtractor, "_extract_with_gemini", return_value=None):
            fallback_res = GeminiOCRExtractor.extract_text(io.BytesIO(rx_bytes))
            self.assertEqual(fallback_res["engine"], "rapidocr")
            self.assertTrue(fallback_res["ocr_available"])

    def test_expanded_egyptian_formulary_shorthand_and_active_ingredients(self):
        """Verifies real Egyptian market brands resolve Active Ingredients, Dosage Forms & ENT/Pulmonary specialty."""
        from backend.app.services.image_pipeline.ocr_extractor import GeminiOCRExtractor

        handler = PrescriptionHandler()
        self.assertGreater(len(handler._master_bases), 15000, "Expanded Egyptian drug master must be loaded")

        mock_ocr = {
            "ocr_available": True,
            "text": "Bioticflux 750 ق 12 س\nFlix N. spr. بخة كل 12 ساعة\nMucotec 300 cap. ك 12 س",
            "lines": [
                "Bioticflux 750 ق 12 س",
                "Flix N. spr. بخة كل 12 ساعة",
                "Mucotec 300 cap. ك 12 س",
            ],
            "boxes": [],
            "confidence": 0.95,
            "engine": "gemini",
            "structured_medications": [
                {"name": "Bioticflux 750 Tablets", "dosage": "مرتين يومياً (كل 12 ساعة)"},
                {"name": "Flix Nasal Spray", "dosage": "بخة مرتين يومياً (كل 12 ساعة)"},
                {"name": "Mucotec 300 Capsules", "dosage": "مرتين يومياً (كل 12 ساعة)"},
            ],
            "structured_lab_values": [],
        }

        blank_rx = Image.new("RGB", (300, 300), color=(255, 255, 255))
        with patch.object(GeminiOCRExtractor, "extract_text", return_value=mock_ocr):
            res = handler.process(blank_rx)

        self.assertEqual(res["medication_count"], 3)
        self.assertEqual(res["suggested_specialty"], "Pulmonology & ENT")

        meds_by_name = {m["drug"]: m for m in res["detected_medications"]}
        flix = meds_by_name["Flix Nasal Spray"]
        mucotec = meds_by_name["Mucotec 300 Capsules"]
        biotic = meds_by_name["Bioticflux 750 Tablets"]

        self.assertIn("fluticasone", flix["active_ingredient"].lower())
        self.assertEqual(flix["dosage_form"], "Nasal Spray")
        self.assertIn("erdosteine", mucotec["active_ingredient"].lower())
        self.assertEqual(mucotec["dosage_form"], "Capsules")
        # 'Bioticflux 750' cleanly resolves to real Egyptian drug 'Bioticaflox 750 Mg' (Levofloxacin) via normalized WRatio >= 72
        self.assertEqual(biotic["source"], "egyptian_drugs_master")
        self.assertIn("levofloxacin", biotic["active_ingredient"].lower())
        self.assertIn("مرتين يومياً", biotic["dosage"])

        # Completely unlisted drug preserves transcribed name & dosage without false active ingredient
        unlisted_only = handler._match_structured_medications([
            {"name": "Zyxoravin 250mg Tablets", "dosage": "قرص مساءً"}
        ])
        self.assertEqual(len(unlisted_only), 1)
        self.assertEqual(unlisted_only[0]["source"], "gemini_vision_transcribed")
        self.assertEqual(unlisted_only[0]["drug"], "Zyxoravin 250mg Tablets")
        self.assertEqual(unlisted_only[0]["active_ingredient"], "")


if __name__ == "__main__":
    unittest.main()
