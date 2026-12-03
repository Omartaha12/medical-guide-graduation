import os
from pydantic import BaseModel, model_validator
from typing import List
from dotenv import load_dotenv

# Locate and load .env from backend/.env or root .env
_backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_env_path = os.path.join(_backend_dir, ".env")
if os.path.exists(_env_path):
    load_dotenv(_env_path)
else:
    load_dotenv()

DEFAULT_INSECURE_SECRET = "medical_guide_graduation_secret_key_2026_tanta"

class Settings(BaseModel):
    PROJECT_NAME: str = "Medical Guide API"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    
    # Environment & Demo Mode
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() in ["true", "1", "yes"]
    DEBUG: bool = os.getenv("DEBUG", "false").lower() in ["true", "1", "yes"]

    # Security & JWT
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", DEFAULT_INSECURE_SECRET)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    @model_validator(mode="after")
    def validate_production_security(self):
        """Enforces that non-demo production deployments cannot use the default development secret."""
        if not self.DEMO_MODE:
            if not self.JWT_SECRET_KEY or self.JWT_SECRET_KEY == DEFAULT_INSECURE_SECRET:
                raise RuntimeError(
                    "Production Security Violation: In non-demo mode (DEMO_MODE=false), "
                    "a secure, non-default JWT_SECRET_KEY must be provided."
                )
        return self
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./medical_guide.db")
    
    # Geolocation & Maps
    GOOGLE_MAPS_API_KEY: str = os.getenv("GOOGLE_MAPS_API_KEY", "")
    OVERPASS_URL: str = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
    ENABLE_LIVE_OSM: bool = os.getenv("ENABLE_LIVE_OSM", "true").lower() in ["true", "1", "yes"]
    
    # Gemini Vision OCR Extraction API
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]

settings = Settings()
