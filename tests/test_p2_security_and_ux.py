import io
import unittest
from PIL import Image
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.main import app
from backend.app.core.config import Settings, DEFAULT_INSECURE_SECRET
from backend.app.schemas.provider import HealthcareProviderCreate
from backend.app.core.security import create_access_token


class TestP2SecurityAndUX(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        # Create a valid test JWT token for authorized endpoints
        cls.patient_token = create_access_token(subject=1, role="patient")
        cls.auth_headers = {"Authorization": f"Bearer {cls.patient_token}"}

    def test_anonymous_image_upload_rejected_401(self):
        """Verifies anonymous image upload without JWT is strictly rejected with 401 Unauthorized."""
        img = Image.new("RGB", (100, 100), color=(255, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        # Call POST /api/v1/images/analyze without Authorization header
        response = self.client.post(
            "/api/v1/images/analyze",
            files={"file": ("test.png", buf.getvalue(), "image/png")}
        )
        self.assertEqual(response.status_code, 401, f"Expected 401 Unauthorized, got {response.status_code}")
        self.assertIn("Authentication token is required", response.text)

    def test_invalid_file_type_rejected_400(self):
        """Verifies non-image file extensions (.txt, .exe) are rejected with 400 Bad Request."""
        fake_txt = io.BytesIO(b"Hello medical text")
        response = self.client.post(
            "/api/v1/images/analyze",
            headers=self.auth_headers,
            files={"file": ("report.txt", fake_txt.getvalue(), "text/plain")}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("غير مدعومة", response.text)

        fake_exe = io.BytesIO(b"MZ\x90\x00\x03\x00\x00\x00")
        response_exe = self.client.post(
            "/api/v1/images/analyze",
            headers=self.auth_headers,
            files={"file": ("malware.exe", fake_exe.getvalue(), "application/octet-stream")}
        )
        self.assertEqual(response_exe.status_code, 400)

    def test_oversized_image_rejected(self):
        """Verifies image file larger than 10MB is rejected with 413 (or 400)."""
        # Create a 10MB + 10KB payload with a .png extension
        oversized_bytes = b"0" * (10 * 1024 * 1024 + 10240)
        response = self.client.post(
            "/api/v1/images/analyze",
            headers=self.auth_headers,
            files={"file": ("large_scan.png", oversized_bytes, "image/png")}
        )
        self.assertIn(response.status_code, [413, 400])
        self.assertIn("10", response.text)

    def test_corrupted_image_rejected_without_500(self):
        """Verifies corrupt image bytes are rejected with 400 Bad Request without 500 crash."""
        corrupted_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRcorruptedjunkpayload"
        response = self.client.post(
            "/api/v1/images/analyze",
            headers=self.auth_headers,
            files={"file": ("corrupt.png", corrupted_bytes, "image/png")}
        )
        self.assertEqual(response.status_code, 400)
        self.assertNotEqual(response.status_code, 500)
        self.assertIn("تالف", response.text)

    def test_non_demo_mode_requires_secure_jwt_secret(self):
        """Verifies Settings raises RuntimeError when DEMO_MODE=False and default secret is used."""
        with self.assertRaises(RuntimeError) as ctx:
            Settings(DEMO_MODE=False, JWT_SECRET_KEY=DEFAULT_INSECURE_SECRET)
        self.assertIn("Production Security Violation", str(ctx.exception))

        with self.assertRaises(RuntimeError) as ctx:
            Settings(DEMO_MODE=False, JWT_SECRET_KEY="")
        self.assertIn("Production Security Violation", str(ctx.exception))

        # With a strong custom key, it must succeed
        valid_prod_settings = Settings(DEMO_MODE=False, JWT_SECRET_KEY="super_secure_production_secret_key_12345!")
        self.assertEqual(valid_prod_settings.DEMO_MODE, False)

    def test_provider_schema_verification_guard(self):
        """Verifies is_sample=False strictly requires source_url and verified_by."""
        # 1. is_sample=False with missing source_url must fail validation
        with self.assertRaises(ValidationError):
            HealthcareProviderCreate(
                doctor_name="د. أحمد علي",
                specialty="Cardiology",
                facility_name="مستشفى دار الشفاء",
                address="طنطا",
                phone="0401234567",
                latitude=30.79,
                longitude=31.00,
                is_sample=False,
                source_url="",
                verified_by="Tanta Syndicate"
            )

        # 2. is_sample=False with missing verified_by must fail validation
        with self.assertRaises(ValidationError):
            HealthcareProviderCreate(
                doctor_name="د. أحمد علي",
                specialty="Cardiology",
                facility_name="مستشفى دار الشفاء",
                address="طنطا",
                phone="0401234567",
                latitude=30.79,
                longitude=31.00,
                is_sample=False,
                source_url="https://maps.google.com/?q=123",
                verified_by=None
            )

        # 3. is_sample=False with both valid source_url and verified_by must succeed
        valid_verified = HealthcareProviderCreate(
            doctor_name="د. أحمد علي",
            specialty="Cardiology",
            facility_name="مستشفى دار الشفاء",
            address="طنطا",
            phone="0401234567",
            latitude=30.79,
            longitude=31.00,
            is_sample=False,
            source_url="https://maps.google.com/?q=123",
            verified_by="Tanta Medical Syndicate / Directory Audit"
        )
        self.assertEqual(valid_verified.is_sample, False)
        self.assertEqual(valid_verified.verified_by, "Tanta Medical Syndicate / Directory Audit")

        # 4. is_sample=True can omit source_url and verified_by
        sample_provider = HealthcareProviderCreate(
            doctor_name="د. تجريبي سامبل",
            specialty="Pediatrics",
            facility_name="عيادة تجريبية",
            address="طنطا",
            phone="01000000000",
            latitude=30.79,
            longitude=31.00,
            is_sample=True,
            source_url=None,
            verified_by=None
        )
        self.assertEqual(sample_provider.is_sample, True)


if __name__ == "__main__":
    unittest.main()
