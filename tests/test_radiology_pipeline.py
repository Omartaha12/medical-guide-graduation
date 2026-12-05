"""
tests/test_radiology_pipeline.py
================================
Automated verification tests for the OOP Multi-Modality Radiology Pipeline:
  1. BaseRadiologySpecialist ABC contract & RadiologySpecialistFactory registry.
  2. Stage 1 RadiologyModalityRouter classifies chest_xray, brain_mri, bone_xray,
     and unsupported images accurately offline in memory.
  3. Stage 2 OOP specialists (ChestXRaySpecialist, BrainMRISpecialist, BoneXRaySpecialist)
     generate Grad-CAM overlays, categorical findings, and clinical disclaimers.
  4. Unsupported scans (color photos, corrupt bytes) stop at Stage 1 with status='not_available'.
  5. Zero patient scan bytes written to disk across both `/analyze` and `/radiology/analyze`.
"""

import io
import os
import unittest
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.services.image_pipeline.handler_factory import ImageHandlerFactory, TwoStageRadiologyHandler
from backend.app.services.image_pipeline.pipeline_service import ImagePipelineService
from backend.app.services.radiology import (
    BaseRadiologySpecialist,
    BoneXRaySpecialist,
    BrainMRISpecialist,
    ChestXRaySpecialist,
    RadiologyModalityRouter,
    RadiologyOrchestrator,
    RadiologyResult,
    RadiologySpecialistFactory,
)


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_CXR_PATH = os.path.join(ROOT, "data", "reference", "sample_chest_xray.png")


def _make_simulated_brain_mri_bytes() -> bytes:
    mri = Image.new("RGB", (300, 300), color=(5, 5, 5))
    d = ImageDraw.Draw(mri)
    d.ellipse([(40, 30), (260, 270)], fill=(130, 130, 130), outline=(225, 225, 225), width=8)
    d.ellipse([(125, 110), (175, 190)], fill=(45, 45, 45))
    buf = io.BytesIO()
    mri.save(buf, format="PNG")
    return buf.getvalue()


def _make_simulated_bone_xray_bytes() -> bytes:
    bone = Image.new("RGB", (300, 300), color=(8, 8, 8))
    db = ImageDraw.Draw(bone)
    db.rectangle([(130, 20), (170, 280)], fill=(210, 210, 210))
    buf = io.BytesIO()
    bone.save(buf, format="PNG")
    return buf.getvalue()


class TestRadiologyPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()
        resp = cls.client.post("/api/v1/auth/demo/patient")
        assert resp.status_code == 200
        cls.patient_headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_oop_abc_inheritance_and_factory_registry(self):
        """Verifies ABC inheritance and RadiologySpecialistFactory resolution for all 3 modalities."""
        with self.assertRaises(TypeError):
            BaseRadiologySpecialist()  # Cannot instantiate abstract base class directly

        self.assertEqual(
            set(RadiologySpecialistFactory.supported_modalities()),
            {"chest_xray", "brain_mri", "bone_xray"},
        )
        self.assertIsInstance(RadiologySpecialistFactory.create("chest_xray"), ChestXRaySpecialist)
        self.assertIsInstance(RadiologySpecialistFactory.create("brain_mri"), BrainMRISpecialist)
        self.assertIsInstance(RadiologySpecialistFactory.create("bone_xray"), BoneXRaySpecialist)

        for mod in ("chest_xray", "brain_mri", "bone_xray"):
            spec = RadiologySpecialistFactory.create(mod)
            self.assertIsInstance(spec, BaseRadiologySpecialist)
            self.assertEqual(spec.modality_name, mod)

        with self.assertRaises(ValueError):
            RadiologySpecialistFactory.create("unsupported")

        handler = ImageHandlerFactory.create("medical_scan")
        self.assertIsInstance(handler, TwoStageRadiologyHandler)

    def test_stage1_routes_chest_xray_to_stage2_with_gradcam(self):
        """Verifies real Chest X-Ray passes Stage 1 Router -> Stage 2 ChestXRaySpecialist + Grad-CAM."""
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
        self.assertNotIn("100% healthy", str(res).lower())
        self.assertIn("استرشادية", res["disclaimer_ar"])

    def test_stage1_routes_brain_mri_bone_xray_and_blocks_unsupported(self):
        """Verifies Router + Orchestrator route brain_mri and bone_xray with Grad-CAM while blocking unsupported."""
        orchestrator = RadiologyOrchestrator()

        # 1. Axial Brain MRI -> brain_mri specialist + Grad-CAM
        mri_bytes = _make_simulated_brain_mri_bytes()
        mri_res = orchestrator.analyze(mri_bytes, allow_gemini_assist=False)
        self.assertIsInstance(mri_res, RadiologyResult)
        self.assertEqual(mri_res.modality, "brain_mri")
        self.assertEqual(mri_res.status, "screened_brain_mri")
        self.assertEqual(mri_res.recommended_specialty, "Neurology")
        self.assertGreater(len(mri_res.findings), 0)
        self.assertGreater(len(mri_res.home_care_tips), 0)
        self.assertTrue((mri_res.gradcam_base64 or "").startswith("data:image/png;base64,"))

        # 2. Musculoskeletal Bone X-Ray -> bone_xray specialist + Grad-CAM
        bone_bytes = _make_simulated_bone_xray_bytes()
        bone_res = orchestrator.analyze(bone_bytes, allow_gemini_assist=False)
        self.assertEqual(bone_res.modality, "bone_xray")
        self.assertEqual(bone_res.status, "screened_bone_xray")
        self.assertEqual(bone_res.recommended_specialty, "Orthopedics")
        self.assertGreater(len(bone_res.findings), 0)
        self.assertGreater(len(bone_res.home_care_tips), 0)
        self.assertTrue((bone_res.gradcam_base64 or "").startswith("data:image/png;base64,"))

        # 3. Color non-radiographic image -> unsupported + no Grad-CAM
        color_buf = io.BytesIO()
        Image.new("RGB", (250, 250), color=(215, 140, 120)).save(color_buf, format="PNG")
        unsup_res = orchestrator.analyze(color_buf.getvalue(), allow_gemini_assist=False)
        self.assertEqual(unsup_res.modality, "unsupported")
        self.assertEqual(unsup_res.status, "not_available")
        self.assertIsNone(unsup_res.gradcam_base64)
        self.assertEqual(len(unsup_res.findings), 0)

    def test_radiology_pipeline_zero_disk_storage(self):
        """Verifies full OOP Radiology pipeline runs purely in-memory."""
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
        self.assertEqual(res["radiology_result"]["modality"], "chest_xray")

        record = service.get_analysis_by_id(res["id"])
        self.assertIsNotNone(record)
        self.assertEqual(record.stored_path, "memory://in-memory")

    def test_flutter_radiology_api_endpoint_and_sample_scan(self):
        """Verifies /api/v1/images/radiology/analyze and /api/v1/images/analyze-sample/medical_scan."""
        mri_bytes = _make_simulated_brain_mri_bytes()
        resp_mri = self.client.post(
            "/api/v1/images/radiology/analyze",
            files={"file": ("brain_mri.png", mri_bytes, "image/png")},
            headers=self.patient_headers,
        )
        self.assertEqual(resp_mri.status_code, 200)
        body = resp_mri.json()
        self.assertEqual(body["modality"], "brain_mri")
        self.assertEqual(body["recommended_specialty"], "Neurology")
        self.assertTrue(body["gradcam_base64"].startswith("data:image/png;base64,"))
        self.assertGreater(len(body["home_care_tips"]), 0)
        self.assertIn("disclaimer", body)

        resp = self.client.post("/api/v1/images/analyze-sample/medical_scan")
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["modality"], "Medical_Scan")
        s2 = data["stage2_result"]
        self.assertEqual(s2["status"], "screened_chest_xray")
        self.assertTrue(str(s2.get("gradcam_overlay_base64", "")).startswith("data:image/png;base64,"))


if __name__ == "__main__":
    unittest.main()
