import json
import os
import sys
import time
import unittest
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if os.path.join(ROOT, "src") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "src"))

from backend.app.main import app  # noqa: E402
from backend.app.services.providers.live_osm_providers import LiveOSMProviderService, live_osm_service  # noqa: E402
from predict import predict_case, get_condition_self_care, _init_pipeline  # noqa: E402


MOCK_CAIRO_OVERPASS_ELEMENTS = [
    {
        "type": "node",
        "id": 1001,
        "lat": 30.0315,
        "lon": 31.2292,
        "tags": {
            "amenity": "hospital",
            "name:ar": "مستشفى القصر العيني التعليمي",
            "name": "Kasr Al Ainy Hospital",
            "addr:street": "شارع قصر العيني",
            "addr:city": "Cairo",
            "phone": "0223654060",
            "emergency": "yes",
        },
    },
    {
        "type": "way",
        "id": 1002,
        "center": {"lat": 30.0480, "lon": 31.2390},
        "tags": {
            "amenity": "clinic",
            "name:ar": "مركز قلب القاهرة التخصصي",
            "healthcare:speciality": "cardiology",
            "addr:street": "وسط البلد",
            "addr:city": "Cairo",
        },
    },
    {
        "type": "node",
        "id": 1003,
        "lat": 30.0520,
        "lon": 31.2420,
        "tags": {
            "amenity": "doctors",
            "name:ar": "عيادة د. أحمد للقلب والأوعية",
            "specialty": "cardiology",
            "addr:city": "Cairo",
        },
    },
    {
        "type": "node",
        "id": 1004,
        "lat": 30.0450,
        "lon": 31.2360,
        "tags": {
            "amenity": "veterinary",
            "name:ar": "عيادة الرحمة البيطرية",
        },
    },
    {
        "type": "node",
        "id": 1005,
        "lat": 30.0448,
        "lon": 31.2358,
        "tags": {
            "amenity": "pharmacy",
            "name:ar": "صيدلية التحرير",
        },
    },
    {
        "type": "node",
        "id": 1006,
        "lat": 30.0442,
        "lon": 31.2351,
        "tags": {
            "amenity": "clinic",
            "name:ar": "عيادة النور لطب العيون والرمد",
            "healthcare:speciality": "ophthalmology",
        },
    },
]


class TestLiveOSMProviders(unittest.TestCase):
    def setUp(self):
        live_osm_service.clear_cache()

    def test_parse_filters_veterinary_pharmacy_and_mismatched_specialty(self):
        svc = LiveOSMProviderService()
        parsed = svc.parse_overpass_elements(
            elements=MOCK_CAIRO_OVERPASS_ELEMENTS,
            origin_lat=30.0444,
            origin_lng=31.2357,
            specialty="Cardiology",
            city_hint="Cairo",
        )
        names = [p.facility_name for p in parsed]
        self.assertEqual(len(parsed), 3)
        self.assertNotIn("عيادة الرحمة البيطرية", names)
        self.assertNotIn("صيدلية التحرير", names)
        self.assertNotIn("عيادة النور لطب العيون والرمد", names)

        for p in parsed:
            self.assertEqual(p.source, "live_osm")
            self.assertFalse(p.is_sample)
            self.assertIn("https://www.google.com/maps/search/?api=1&query=", p.google_maps_url)
            self.assertTrue(p.source_url.startswith("https://www.openstreetmap.org/"))
            self.assertEqual(p.verified_by, "OpenStreetMap Contributors")
            self.assertLessEqual(p.distance_km, 8.0)

    def test_24h_cache_hit_sub_5ms_and_fallback_when_sparse(self):
        svc = LiveOSMProviderService(cache_ttl_seconds=86400)

        class _FakeResp:
            status_code = 200

            @staticmethod
            def json():
                return {"elements": MOCK_CAIRO_OVERPASS_ELEMENTS}

        with patch("httpx.Client.post", return_value=_FakeResp()) as mock_post:
            first = svc.query_overpass_sync(30.0444, 31.2357, specialty="Cardiology", limit=5)
            self.assertEqual(len(first), 3)
            self.assertEqual(mock_post.call_count, 1)

            # Nearby jitter inside same grid cell hits cache in < 5ms without network call
            t0 = time.perf_counter()
            cached = svc.query_overpass_sync(30.0449, 31.2359, specialty="Cardiology", limit=5)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            self.assertEqual(len(cached), 3)
            self.assertEqual(mock_post.call_count, 1)
            self.assertLess(elapsed_ms, 5.0)

    def test_api_nearby_live_and_local_tanta_fallback(self):
        client = TestClient(app)
        live_osm_service.clear_cache()

        # 1. Mock >= 3 live OSM results -> source must be live_osm
        class _FakeAsyncResp:
            status_code = 200

            @staticmethod
            def json():
                return {"elements": MOCK_CAIRO_OVERPASS_ELEMENTS}

        async def _fake_post(*args, **kwargs):
            return _FakeAsyncResp()

        with patch("httpx.AsyncClient.post", side_effect=_fake_post):
            resp = client.get(
                "/api/v1/providers/nearby",
                params={"lat": 30.0444, "lng": 31.2357, "specialty": "Cardiology", "include_live_map": "true", "limit": 5},
            )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 3)
        self.assertEqual(data[0]["source"], "live_osm")
        self.assertFalse(data[0]["is_sample"])

        # 2. Mock < 3 results -> falls back cleanly to local_verified_tanta
        live_osm_service.clear_cache()

        class _SparseResp:
            status_code = 200

            @staticmethod
            def json():
                return {"elements": MOCK_CAIRO_OVERPASS_ELEMENTS[:1]}

        async def _fake_sparse(*args, **kwargs):
            return _SparseResp()

        with patch("httpx.AsyncClient.post", side_effect=_fake_sparse):
            fb_resp = client.get(
                "/api/v1/providers/nearby",
                params={"lat": 30.7865, "lng": 31.0004, "specialty": "Pulmonology", "include_live_map": "true", "limit": 5},
            )
        self.assertEqual(fb_resp.status_code, 200)
        fb_data = fb_resp.json()
        self.assertGreater(len(fb_data), 0)
        self.assertIn(fb_data[0]["source"], ("local_verified_tanta", "tabibak_delta_directory"))


class TestSelfCareAndTantaDirectory(unittest.TestCase):
    def test_condition_self_care_covers_all_55_diseases(self):
        dm_path = os.path.join(ROOT, "data", "processed", "disease_map.csv")
        sc_path = os.path.join(ROOT, "data", "reference", "condition_self_care.json")
        dm = pd.read_csv(dm_path)
        with open(sc_path, "r", encoding="utf-8") as f:
            sc = json.load(f)

        canonical_diseases = set(dm["disease"].tolist())
        self.assertEqual(len(canonical_diseases), 55)
        self.assertEqual(set(sc.keys()), canonical_diseases)

        for disease, entry in sc.items():
            self.assertTrue(len(entry["watch_out_signs_ar"]) >= 1, f"{disease} missing watch_out_signs_ar")
            self.assertTrue(len(entry["watch_out_signs_en"]) >= 1, f"{disease} missing watch_out_signs_en")
            if entry["is_emergency"]:
                self.assertEqual(entry["home_care_tips_ar"], [], f"Emergency disease {disease} must suppress AR home care")
                self.assertEqual(entry["home_care_tips_en"], [], f"Emergency disease {disease} must suppress EN home care")
            else:
                self.assertGreaterEqual(len(entry["home_care_tips_ar"]), 3, f"{disease} needs >=3 AR home care tips")
                self.assertGreaterEqual(len(entry["home_care_tips_en"]), 3, f"{disease} needs >=3 EN home care tips")

    def test_predict_case_home_care_normal_vs_emergency_suppression(self):
        _init_pipeline()
        # Non-emergency clinical complaint (>= 3 concepts)
        gerd_res = predict_case("وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع")
        self.assertEqual(gerd_res["status"], "success")
        self.assertFalse(gerd_res["is_emergency"])
        self.assertGreaterEqual(len(gerd_res.get("home_care_tips_ar", [])), 3)
        self.assertGreaterEqual(len(gerd_res.get("home_care_tips_en", [])), 3)
        self.assertGreaterEqual(len(gerd_res.get("watch_out_signs_ar", [])), 1)

        # Emergency red-flag complaint -> home care strictly suppressed
        emerg_res = predict_case("ألم ضاغط شديد في الصدر بيمتد للذراع الأيسر مع ضيق تنفس وعرق غزير")
        self.assertTrue(emerg_res["is_emergency"])
        self.assertEqual(emerg_res.get("home_care_tips", []), [])
        self.assertEqual(emerg_res.get("home_care_tips_ar", []), [])
        self.assertEqual(emerg_res.get("home_care_tips_en", []), [])

        # Direct helper check when urgency flag is forced True
        forced = get_condition_self_care("GERD", is_emergency=True)
        self.assertEqual(forced["home_care_tips_ar"], [])
        self.assertEqual(forced["home_care_tips_en"], [])

    def test_verified_tanta_major_hospitals_present_in_csv(self):
        df = pd.read_csv(os.path.join(ROOT, "data", "processed", "doctors_clean.csv"), dtype={"phone": str})
        combined = " ".join((df["name"].astype(str) + " " + df["hospital_or_clinic"].astype(str)).tolist())
        for kw in ["الطوارئ الجامعي", "الباطنة", "صدر طنطا", "رمد طنطا", "المنشاوي", "حميات طنطا", "المبرة"]:
            self.assertIn(kw, combined, f"Verified Tanta hospital '{kw}' missing from doctors_clean.csv")

    def test_tabibak_reference_csv_and_delta_api_fields(self):
        ref_path = os.path.join(ROOT, "data", "reference", "doctors_clean.csv")
        self.assertTrue(os.path.exists(ref_path), "Merged reference doctors_clean.csv must exist")
        df_ref = pd.read_csv(ref_path, dtype={"phone": str})
        tabibak_rows = df_ref[df_ref["source"] == "tabibak_delta_directory"]
        self.assertEqual(len(tabibak_rows), 619)
        self.assertEqual(
            tabibak_rows.duplicated(subset=["name", "city", "address"]).sum(),
            0,
            "Tabibak merged dataset must have zero (name, city, address) duplicates",
        )
        # Verify canonical normalization of Psychiatry, Cardiology, Ophthalmology
        for spec in ["Psychiatry", "Cardiology", "Ophthalmology"]:
            self.assertGreaterEqual(len(tabibak_rows[tabibak_rows["specialty"] == spec]), 49)

        # Verify live API exposes fees, sub_specialty_tags, reviews_highlights across Delta cities
        client = TestClient(app)
        resp_menouf = client.get(
            "/api/v1/providers/nearby",
            params={"lat": 30.4658, "lng": 30.9315, "specialty": "Cardiology", "include_live_map": "true", "limit": 5},
        )
        self.assertEqual(resp_menouf.status_code, 200)
        menouf_providers = resp_menouf.json()
        self.assertGreaterEqual(len(menouf_providers), 3)
        self.assertEqual(menouf_providers[0]["city"], "Menouf")
        self.assertEqual(menouf_providers[0]["source"], "tabibak_delta_directory")
        self.assertIsNotNone(menouf_providers[0]["fees"])
        self.assertTrue(menouf_providers[0]["sub_specialty_tags"])
        self.assertTrue(menouf_providers[0]["reviews_highlights"])

        resp_psych = client.get("/api/v1/providers", params={"specialty": "Psychiatry", "city": "Banha", "limit": 50})
        self.assertEqual(resp_psych.status_code, 200)
        self.assertGreaterEqual(len(resp_psych.json()), 7)


if __name__ == "__main__":
    unittest.main()
