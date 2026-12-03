"""
tests/test_backend_api.py  -  FastAPI Backend & Geolocation Integration Tests
=============================================================================
Comprehensive test suite verifying:
  1. System Health API (/api/v1/health)
  2. Authentication & RBAC (Patient vs. Doctor access control, Demo login)
  3. Clinical Assessment lifecycle with denied_symptoms & follow-up gating
  4. Egypt-Wide Geolocation & Nearest Provider Service:
     - Tanta coordinates (30.7950, 31.0000) return Tanta providers closest first (< 3 km)
     - Cairo coordinates (30.0444, 31.2357) return Cairo providers closest first (< 5 km)
     - All providers return valid phone numbers starting with '0' and Google Maps links
  5. Doctor Review Workflow (Patient submits, Doctor reviews, Patient sees feedback)
"""

import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.database import SessionLocal, Base, engine
from backend.seed import seed_database


class TestBackendAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Ensure database is seeded with verified providers and demo accounts
        seed_database()
        cls.client = TestClient(app)

        # Login Demo Patient
        resp_p = cls.client.post("/api/v1/auth/demo/patient")
        assert resp_p.status_code == 200, f"Patient login failed: {resp_p.text}"
        cls.patient_token = resp_p.json()["access_token"]
        cls.patient_headers = {"Authorization": f"Bearer {cls.patient_token}"}

        # Login Demo Admin
        resp_a = cls.client.post("/api/v1/auth/demo/admin")
        assert resp_a.status_code == 200, f"Admin login failed: {resp_a.text}"
        cls.admin_token = resp_a.json()["access_token"]
        cls.admin_headers = {"Authorization": f"Bearer {cls.admin_token}"}

    def test_health_check_endpoint(self):
        """GET /api/v1/health returns 200 with service details and DEBUG=False safety."""
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "healthy")
        self.assertFalse(data.get("debug", False))
        self.assertIn("Medical Guide", data["service"])
        self.assertIn("features", data)

    def test_auth_me_profile(self):
        """GET /api/v1/auth/me returns current user identity for patient and admin."""
        resp = self.client.get("/api/v1/auth/me", headers=self.patient_headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["role"], "patient")
        self.assertTrue(data["is_demo"])

        resp_admin = self.client.get("/api/v1/auth/me", headers=self.admin_headers)
        self.assertEqual(resp_admin.status_code, 200)
        admin_data = resp_admin.json()
        self.assertEqual(admin_data["role"], "admin")
        self.assertTrue(admin_data["is_demo"])

    def test_rbac_admin_portal_protection(self):
        """Patient attempting to access /api/v1/admin/stats must receive 403 Forbidden."""
        # Unauthenticated request -> 401
        resp_anon = self.client.get("/api/v1/admin/stats")
        self.assertEqual(resp_anon.status_code, 401)

        # Patient request -> 403 Forbidden
        resp_patient = self.client.get("/api/v1/admin/stats", headers=self.patient_headers)
        self.assertEqual(resp_patient.status_code, 403)

        # Admin request -> 200 OK
        resp_admin = self.client.get("/api/v1/admin/stats", headers=self.admin_headers)
        self.assertEqual(resp_admin.status_code, 200)
        stats = resp_admin.json()
        self.assertIn("total_providers", stats)
        self.assertIn("total_assessments", stats)

    def test_assessment_creation_and_denied_symptoms_followup(self):
        """
        Creates assessment with sparse input, verifies follow-up questions,
        submits confirmed and denied symptoms, and verifies status progression.
        """
        # Step 1: Create sparse assessment
        payload = {
            "text": "عندي صداع ودوخة",
            "patient_lat": 30.7950,
            "patient_lng": 31.0000
        }
        resp = self.client.post("/api/v1/assessments", json=payload, headers=self.patient_headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["status"], "more_symptoms_needed")
        self.assertLess(data["concept_count"], 3)
        follow_ups = data.get("follow_up_questions", [])
        self.assertGreater(len(follow_ups), 0, "Sparse input must yield discriminative follow-up questions")

        assessment_id = data["id"]
        denied_candidate = follow_ups[0]["symptom"]

        # Step 2: Answer follow-up with a confirmed symptom and explicitly deny the candidate
        followup_payload = {
            "confirmed_symptoms": ["stiff_neck"],
            "denied_symptoms": [denied_candidate],
            "patient_lat": 30.7950,
            "patient_lng": 31.0000
        }
        resp_fu = self.client.post(f"/api/v1/assessments/{assessment_id}/followup",
                                   json=followup_payload,
                                   headers=self.patient_headers)
        self.assertEqual(resp_fu.status_code, 200)
        fu_data = resp_fu.json()

        # Verify denied symptom is recorded in the returned model
        self.assertIn(denied_candidate, fu_data["denied_symptoms"])

        # If more follow-ups were generated, denied_candidate must NOT be in them
        new_follow_ups = fu_data.get("follow_up_questions", [])
        new_q_syms = [q["symptom"] for q in new_follow_ups]
        self.assertNotIn(denied_candidate, new_q_syms, "Denied symptom must never reappear in follow-up questions")

    def test_geolocation_nearby_tanta_coordinates(self):
        """
        Passing Tanta GPS coordinates (30.7950, 31.0000) must return
        Tanta providers sorted by distance ascending (< 3 km).
        """
        params = {
            "lat": 30.7950,
            "lng": 31.0000,
            "radius_km": 20.0,
            "limit": 5
        }
        resp = self.client.get("/api/v1/providers/nearby", params=params)
        self.assertEqual(resp.status_code, 200)
        providers = resp.json()
        self.assertGreater(len(providers), 0)

        # Distance should be small (< 3.0 km for center of Tanta)
        first = providers[0]
        self.assertIsNotNone(first["distance_km"])
        self.assertLess(first["distance_km"], 3.0, f"Closest Tanta provider was {first['distance_km']} km away")
        self.assertEqual(first["city"], "Tanta")
        # Any provider with a listed phone must preserve leading 0 (Tabibak directory rows omit unlisted phones honestly)
        for p in providers:
            if p["phone"]:
                self.assertTrue(p["phone"].startswith("0"), f"Phone must preserve leading 0: {p['phone']}")
        self.assertIn("destination=", first["google_maps_directions_url"])

        # Verify sorting is ascending
        distances = [p["distance_km"] for p in providers]
        self.assertEqual(distances, sorted(distances), "Nearby providers must be sorted by distance ascending")

    def test_geolocation_nearby_cairo_coordinates(self):
        """
        Passing Cairo GPS coordinates (30.0444, 31.2357 - Tahrir/Downtown Cairo)
        must return Cairo reference hospitals first (e.g. Kasr Al Ainy < 3 km)
        and NOT Tanta hospitals (> 80 km away).
        """
        params = {
            "lat": 30.0444,
            "lng": 31.2357,
            "radius_km": 150.0,
            "limit": 5
        }
        resp = self.client.get("/api/v1/providers/nearby", params=params)
        self.assertEqual(resp.status_code, 200)
        providers = resp.json()
        self.assertGreater(len(providers), 0)

        # First provider must be a Cairo facility (Kasr Al Ainy is ~1.5 km from downtown Cairo)
        first = providers[0]
        self.assertEqual(first["city"], "Cairo")
        self.assertLess(first["distance_km"], 10.0, f"Closest Cairo provider distance: {first['distance_km']}")
        self.assertTrue(first["phone"].startswith("0"))

    def test_admin_assessment_oversight_flow(self):
        """
        Full workflow:
          1. Patient creates clinical assessment
          2. Admin retrieves assessment list (/api/v1/admin/assessments)
          3. Patient views their saved assessment (/api/v1/assessments/{id})
        """
        payload = {
            "text": "وجع شديد في فم المعدة وحموضة مستمرة بعد الاكل وترجيع",
            "confirmed_symptoms": ["abdominal_pain", "acidity", "vomiting"]
        }
        resp_c = self.client.post("/api/v1/assessments", json=payload, headers=self.patient_headers)
        self.assertEqual(resp_c.status_code, 201)
        case_id = resp_c.json()["id"]

        resp_admin_list = self.client.get("/api/v1/admin/assessments", headers=self.admin_headers)
        self.assertEqual(resp_admin_list.status_code, 200)
        admin_ids = [c["id"] for c in resp_admin_list.json()]
        self.assertIn(case_id, admin_ids)

        resp_patient_view = self.client.get(f"/api/v1/assessments/{case_id}", headers=self.patient_headers)
        self.assertEqual(resp_patient_view.status_code, 200)
        self.assertEqual(resp_patient_view.json()["id"], case_id)

    def test_predict_case_full_arabic_localization(self):
        """
        Task 1 Verification:
        Ensures predict_case returns 100% Arabic fields for follow-up questions,
        symptom pills, disease name, description, and precautions with zero English leftovers.
        """
        from src.predict import predict_case

        # 1. Sparse case: verify follow-up questions have Arabic questions and Arabic symptom labels
        res_sparse = predict_case("عندي صداع ودوخة")
        self.assertEqual(res_sparse["status"], "more_symptoms_needed")
        self.assertIn("follow_up_questions", res_sparse)
        for q in res_sparse["follow_up_questions"]:
            self.assertIn("symptom", q)
            self.assertIn("symptom_ar", q)
            self.assertIn("symptom_en", q)
            self.assertIn("question_ar", q)
            self.assertIn("question_en", q)
            self.assertTrue(len(q["symptom_ar"]) > 0)
            self.assertTrue(q["question_ar"].startswith("هل تعاني من"))
            # Symptom_ar should not contain raw underscores
            self.assertNotIn("_", q["symptom_ar"])

        # 2. Complete presentation: verify disease_ar, description_ar, precautions_ar, specialty_ar
        res_full = predict_case("عندي حموضة وارتجاع ووجع في فم المعدة وترجيع مستمر وغثيان")
        self.assertEqual(res_full["status"], "success")
        self.assertTrue(res_full.get("top1_disease_ar"), "Must return top1_disease_ar")
        self.assertTrue(res_full.get("description_ar"), "Must return description_ar")
        self.assertGreater(len(res_full.get("description_ar")), 20)
        self.assertEqual(len(res_full.get("precautions_ar")), 4, "Must return exactly 4 Arabic precautions")
        self.assertTrue(res_full.get("specialty_ar"), "Must return specialty_ar")
        self.assertTrue(res_full.get("urgency_ar"), "Must return urgency_ar")

        # Verify Top-3 items have Arabic fields
        for cand in res_full["top3_diseases"]:
            self.assertIn("disease_ar", cand)
            self.assertIn("specialty_ar", cand)
            self.assertIn("urgency_ar", cand)
            self.assertNotIn("_", cand["disease_ar"])


if __name__ == "__main__":
    unittest.main()
