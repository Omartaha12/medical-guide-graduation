"""
End-to-End Live Smoke Test for Medical Guide FastAPI Backend (`http://127.0.0.1:8000/api/v1`).

Covers:
  1. Health Check (`GET /health`)
  2. Auth Flow (`POST /auth/register`, `POST /auth/login`, `POST /auth/demo/patient`, `GET /auth/me`)
  3. Triage Flow (`POST /assessments` routine + follow-up + red-flag emergency)
  4. Radiology Flow (`POST /images/radiology/analyze` strictly in-memory sample)
  5. Providers Directory (`GET /providers`)
  6. History Retrieval (`GET /assessments`)
"""

import argparse
import io
import os
import sys
import time
from typing import List, Tuple

import httpx

ROOT_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app.services.image_pipeline.sample_generator import (
    generate_sample_image,
)


def run_smoke_suite(base_url: str) -> int:
    results: List[Tuple[str, bool, float, str]] = []
    client = httpx.Client(base_url=base_url.rstrip("/"), timeout=45.0)
    unique_email = f"smoke_{int(time.time())}@medicalguide.eg"
    password = "SmokeTestPassword123!"
    token = ""

    def record(name: str, passed: bool, elapsed_ms: float, detail: str) -> None:
        results.append((name, passed, elapsed_ms, detail))

    # 1. Health
    t0 = time.perf_counter()
    try:
        r = client.get("/health")
        data = r.json()
        ok = r.status_code == 200 and data.get("status") == "healthy"
        record("Health Check", ok, (time.perf_counter() - t0) * 1000, data.get("database", ""))
    except Exception as exc:
        record("Health Check", False, (time.perf_counter() - t0) * 1000, str(exc))

    # 2. Register, Login, Demo Patient, /me
    t0 = time.perf_counter()
    try:
        reg = client.post(
            "/auth/register",
            json={
                "full_name": "Smoke Test Patient",
                "email": unique_email,
                "password": password,
                "role": "patient",
            },
        )
        assert reg.status_code in (200, 201), f"register={reg.status_code}: {reg.text}"
        log = client.post(
            "/auth/login",
            json={"email": unique_email, "password": password},
        )
        assert log.status_code == 200, f"login={log.status_code}: {log.text}"
        token = log.json()["access_token"]

        me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200 and me.json()["email"] == unique_email

        demo = client.post("/auth/demo/patient")
        assert demo.status_code == 200 and "access_token" in demo.json()
        record("Auth (Register/Login/Me/Demo)", True, (time.perf_counter() - t0) * 1000, unique_email)
    except Exception as exc:
        record("Auth (Register/Login/Me/Demo)", False, (time.perf_counter() - t0) * 1000, str(exc))

    headers = {"Authorization": f"Bearer {token}"} if token else {}

    # 3. Triage (Routine + Emergency)
    t0 = time.perf_counter()
    try:
        routine = client.post(
            "/assessments",
            headers=headers,
            json={
                "text": "عندي حموضة شديدة وحرقان في المعدة وارتجاع بعد الأكل",
                "patient_lat": 30.7965,
                "patient_lng": 31.0004,
            },
        )
        assert routine.status_code in (200, 201), f"routine={routine.status_code}: {routine.text}"
        r_data = routine.json()
        if r_data.get("status") == "more_symptoms_needed" and r_data.get("follow_up_questions"):
            q_sym = r_data["follow_up_questions"][0]["symptom"]
            fu = client.post(
                f"/assessments/{r_data['id']}/followup",
                headers=headers,
                json={"confirmed_symptoms": [q_sym], "denied_symptoms": []},
            )
            assert fu.status_code == 200
            r_data = fu.json()

        emerg = client.post(
            "/assessments",
            headers=headers,
            json={
                "text": "ألم ضاغط وشديد في الصدر بيمتد للذراع الأيسر مع عرق غزير وضيق تنفس",
                "patient_lat": 30.7965,
                "patient_lng": 31.0004,
            },
        )
        assert emerg.status_code in (200, 201)
        e_data = emerg.json()
        assert e_data.get("is_emergency") is True
        assert (e_data.get("home_care_tips") or []) == []
        assert (e_data.get("home_care_tips_ar") or []) == []
        record(
            "Triage (Routine + Emergency)",
            True,
            (time.perf_counter() - t0) * 1000,
            f"status={r_data.get('status')}, emerg=True",
        )
    except Exception as exc:
        record("Triage (Routine + Emergency)", False, (time.perf_counter() - t0) * 1000, str(exc))

    # 4. Radiology (In-Memory Sample Scan)
    t0 = time.perf_counter()
    try:
        scan_bytes = generate_sample_image("medical_scan")
        rad = client.post(
            "/images/radiology/analyze",
            headers=headers,
            files={"file": ("sample_chest.png", io.BytesIO(scan_bytes), "image/png")},
        )
        assert rad.status_code == 200, f"rad={rad.status_code}: {rad.text}"
        rad_json = rad.json()
        assert rad_json.get("modality") == "chest_xray"
        assert bool(rad_json.get("gradcam_base64"))
        record(
            "Radiology (In-Memory Grad-CAM)",
            True,
            (time.perf_counter() - t0) * 1000,
            f"modality={rad_json.get('modality')}",
        )
    except Exception as exc:
        record("Radiology (In-Memory Grad-CAM)", False, (time.perf_counter() - t0) * 1000, str(exc))

    # 5. Providers Directory
    t0 = time.perf_counter()
    try:
        prov = client.get("/providers", params={"city": "Tanta", "limit": 20})
        assert prov.status_code == 200
        p_list = prov.json()
        assert isinstance(p_list, list) and len(p_list) > 0
        record(
            "Providers Directory",
            True,
            (time.perf_counter() - t0) * 1000,
            f"count={len(p_list)}",
        )
    except Exception as exc:
        record("Providers Directory", False, (time.perf_counter() - t0) * 1000, str(exc))

    # 6. History
    t0 = time.perf_counter()
    try:
        hist = client.get("/assessments", headers=headers)
        assert hist.status_code == 200
        h_list = hist.json()
        assert isinstance(h_list, list) and len(h_list) >= 1
        record(
            "History Retrieval",
            True,
            (time.perf_counter() - t0) * 1000,
            f"records={len(h_list)}",
        )
    except Exception as exc:
        record("History Retrieval", False, (time.perf_counter() - t0) * 1000, str(exc))

    client.close()

    print("\n=== Medical Guide Live API Smoke Test ===")
    all_passed = True
    for name, passed, ms, detail in results:
        tag = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"[{tag}] {name:<32} | {ms:7.1f} ms | {detail}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smoke-test live Medical Guide API.")
    parser.add_argument(
        "--base-url",
        default=os.getenv("MEDICAL_GUIDE_API_URL", "http://127.0.0.1:8000/api/v1"),
    )
    args = parser.parse_args()
    raise SystemExit(run_smoke_suite(args.base_url))
