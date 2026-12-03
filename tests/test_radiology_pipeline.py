"""
tests/test_radiology_pipeline.py
================================
Automated verification tests for the 2-Stage Radiology Pipeline:
  1. Stage 1 RadiologyModalityRouter classifies authentic Chest X-Rays as 'chest_xray'
     and routes to Stage 2 ChestXRaySpecialist (densenet121-res224-all + Grad-CAM).
  2. Stage 1 blocks non-chest scans (simulated Brain MRI, Bone/Limb X-Ray, Color Photo)
     with status='not_available' and NEVER runs Chest X-Ray inference on them.
  3. Zero patient scan bytes written to disk (strictly io.BytesIO / memory://in-memory).
  4. /api/v1/images/analyze-sample/medical_scan executes 2-stage screening cleanly.
"""

import io
import os
import unittest
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.services.image_pipeline.handler_factory import ImageHandlerFactory, TwoStageRadiologyHandler
from backend.app.services.image_pipeline.radiology_router import RadiologyModalityRouter
from backend.app.services.image_pipeline.pipeline_service import ImagePipelineService


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_CXR_PATH = os.path.join(ROOT, "data", "reference", "sample_chest_xray.png")


class TestRadiologyPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_factory_uses_two_stage_radiology_handler(self):
        handler = ImageHandlerFactory.create("medical_scan")
        self.assertIsInstance(handler, TwoStageRadiologyHandler)

    def test_stage1_routes_chest_xray_to_stage2_with_gradcam(self):
        """Verifies real Chest X-Ray passes Stage 1 Router -> Stage 2 Specialist + Grad-CAM."""
        self.assertTrue(os.path.exists(SAMPLE_CXR_PATH), f"Missing sample Chest X-Ray: {SAMPLE_CXR_PATH}")
        with open(SAMPLE_CXR_PATH, "rb") as f:
            cxr_bytes = f.read()

        handler = ImageHandlerFactory.create("medical_scan")
        res = handler.process(io.BytesIO(cxr_bytes))

        self.assertEqual(res["handler_strategy"], "TwoStageRadiologyHandler")
        self.assertEqual(res["status"], "screened_chest_xray")
        self.assertEqual(res["stage1_router"]["decision"], "chest_xray")
        self.assertIn("torchxrayvision", res["specialist_model"])
        self.assertIn("densenet121-res224-all", res["specialist_model"])
        self.assertTrue(str(res.get("gradcam_overlay_base64", "")).startswith("data:image/png;base64,"))
        self.assertGreater(len(res.get("top_indicators", [])), 0)
        # Ensure clinical safety language (decision-support disclaimer, never '100% healthy')
        self.assertNotIn("100% healthy", str(res).lower())
        self.assertIn("استرشادية", res["disclaimer_ar"])

    def test_stage1_blocks_brain_mri_and_bone_xray_without_stage2(self):
        """Verifies non-chest scans stop at Stage 1 with status='not_available'."""
        handler = ImageHandlerFactory.create("medical_scan")

        # 1. Simulated Axial Brain MRI
        mri = Image.new("RGB", (300, 300), color=(5, 5, 5))
        d = ImageDraw.Draw(mri)
        d.ellipse([(40, 30), (260, 270)], fill=(130, 130, 130), outline=(225, 225, 225), width=8)
        d.ellipse([(125, 110), (175, 190)], fill=(45, 45, 45))
        res_mri = handler.process(mri)
        self.assertEqual(res_mri["status"], "not_available")
        self.assertEqual(res_mri["stage1_router"]["decision"], "unsupported_scan")
        self.assertIn("MRI", res_mri["detected_scan_category"])
        self.assertNotIn("gradcam_overlay_base64", res_mri)

        # 2. Simulated Musculoskeletal / Bone Fracture X-Ray
        bone = Image.new("RGB", (300, 300), color=(8, 8, 8))
        db = ImageDraw.Draw(bone)
        db.rectangle([(130, 20), (170, 280)], fill=(210, 210, 210))
        res_bone = handler.process(bone)
        self.assertEqual(res_bone["status"], "not_available")
        self.assertEqual(res_bone["stage1_router"]["decision"], "unsupported_scan")
        self.assertIn("Musculoskeletal", res_bone["detected_scan_category"])
        self.assertNotIn("gradcam_overlay_base64", res_bone)

        # 3. Color non-radiographic image
        color_img = Image.new("RGB", (250, 250), color=(215, 140, 120))
        res_color = handler.process(color_img)
        self.assertEqual(res_color["status"], "not_available")
        self.assertEqual(res_color["stage1_router"]["decision"], "unsupported_scan")

    def test_radiology_pipeline_zero_disk_storage(self):
        """Verifies full Two-Stage Radiology pipeline runs purely in-memory."""
        with open(SAMPLE_CXR_PATH, "rb") as f:
            cxr_bytes = f.read()

        uploads_dir = os.path.join(ROOT, "backend", "uploads")
        before_files = set(os.listdir(uploads_dir)) if os.path.exists(uploads_dir) else set()

        service = ImagePipelineService(self.db)
        res = service.process_uploaded_image(
            image_input=io.BytesIO(cxr_bytes),
            original_filename="chest_privacy_check.png"
        )

        after_files = set(os.listdir(uploads_dir)) if os.path.exists(uploads_dir) else set()
        self.assertEqual(before_files, after_files)
        self.assertEqual(res["modality"], "Medical_Scan")
        self.assertEqual(res["stage2_result"]["status"], "screened_chest_xray")

        record = service.get_analysis_by_id(res["id"])
        self.assertIsNotNone(record)
        self.assertEqual(record.stored_path, "memory://in-memory")

    def test_sample_medical_scan_api_endpoint(self):
        """Verifies /api/v1/images/analyze-sample/medical_scan executes 2-stage CXR + Grad-CAM."""
        resp = self.client.post("/api/v1/images/analyze-sample/medical_scan")
        self.assertEqual(resp.status_code, 201, resp.text)
        data = resp.json()
        self.assertEqual(data["modality"], "Medical_Scan")
        s2 = data["stage2_result"]
        self.assertEqual(s2["status"], "screened_chest_xray")
        self.assertEqual(s2["stage1_router"]["decision"], "chest_xray")
        self.assertTrue(str(s2.get("gradcam_overlay_base64", "")).startswith("data:image/png;base64,"))


if __name__ == "__main__":
    unittest.main()
