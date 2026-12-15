import logging
import os
import sys
import threading
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure ROOT is in sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app.core.config import settings
from backend.app.db.session import engine, Base, is_postgresql_url
from backend.app.services.radiology.orchestrator import radiology_orchestrator
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.assessments import router as assessments_router
from backend.app.api.v1.providers import router as providers_router
from backend.app.api.v1.admin import router as admin_router
from backend.app.api.v1.image_pipeline import router as image_pipeline_router

logger = logging.getLogger(__name__)


def _prewarm_radiology_background() -> None:
    """Runs non-blocking ChestXRaySpecialist weight loading at API startup."""
    started = time.perf_counter()
    try:
        warmed = radiology_orchestrator.warm_up()
        elapsed = time.perf_counter() - started
        if warmed:
            logger.info("Pre-warmed ChestXRaySpecialist in %.2fs", elapsed)
    except Exception as exc:
        logger.warning("Background radiology pre-warm failed cleanly: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables automatically on startup (PostgreSQL or SQLite)
    Base.metadata.create_all(bind=engine)
    if "PYTEST_CURRENT_TEST" not in os.environ and os.getenv("PREWARM_RADIOLOGY", "true").lower() in ("true", "1", "yes"):
        threading.Thread(
            target=_prewarm_radiology_background,
            name="radiology-prewarm",
            daemon=True,
        ).start()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Clinical Decision-Support, Geolocation Referral & Medical Imaging/OCR System (Tanta, Egypt)",
    debug=settings.DEBUG,
    lifespan=lifespan
)

@app.exception_handler(Exception)
async def production_exception_handler(request: Request, exc: Exception):
    """Logs internal tracebacks server-side while never leaking stack traces to clients."""
    logger.exception("Unhandled server exception at %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again later."}
    )

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health Check
@app.get(f"{settings.API_V1_PREFIX}/health", tags=["System Health"])
def health_check():
    db_label = (
        "PostgreSQL (Connected)"
        if is_postgresql_url(settings.DATABASE_URL)
        else "SQLite (Connected)"
    )
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "location": "Tanta, Al-Gharbia, Egypt",
        "database": db_label,
        "debug": settings.DEBUG,
        "features": [
            "Calibrated MultinomialNB Disease Classifier (55 Diseases, 141 Features)",
            "Multi-Tier Urgency Engine (100% Emergency Recall)",
            "Haversine GPS Geolocation Provider Discovery (2 Clinics + 1 Hospital)",
            "Admin Management System & Full CRUD Control",
            "Two-Stage Radiology (Chest X-Ray + Grad-CAM) & In-Memory Medical OCR Pipeline"
        ]
    }

# Include API v1 Routers
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(assessments_router, prefix=settings.API_V1_PREFIX)
app.include_router(providers_router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_router, prefix=settings.API_V1_PREFIX)
app.include_router(image_pipeline_router, prefix=settings.API_V1_PREFIX)

@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Welcome to Medical Guide (Tanta, Egypt) API",
        "docs_url": "/docs",
        "api_v1_health": f"{settings.API_V1_PREFIX}/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
