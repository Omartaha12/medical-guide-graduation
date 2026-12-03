from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.repositories.provider_repository import ProviderRepository
from backend.app.schemas.provider import HealthcareProviderOut, ProviderSuggestionDTO
from backend.app.services.geolocation_service import GeolocationService
from backend.app.services.provider_suggestion_service import ProviderSuggestionService

router = APIRouter(prefix="/providers", tags=["Healthcare Providers Directory & Geolocation"])

@router.get("", response_model=List[HealthcareProviderOut])
async def list_providers(specialty: Optional[str] = Query(None, description="Filter by specialty"),
                  city: Optional[str] = Query(None, description="Filter by city: Tanta, Shebin El-Kom, Cairo"),
                  provider_type: Optional[str] = Query(None, description="Filter by provider type: private_clinic or hospital"),
                  governorate: Optional[str] = Query(None, description="Filter by governorate"),
                  is_emergency: Optional[bool] = Query(None, description="Filter emergency facilities"),
                  is_sample: Optional[bool] = Query(None, description="Filter sample vs verified facilities"),
                  search: Optional[str] = Query(None, description="Free-text keyword search"),
                  lat: Optional[float] = Query(None, ge=-90.0, le=90.0, description="Optional GPS latitude for live nationwide OSM lookup"),
                  lng: Optional[float] = Query(None, ge=-180.0, le=180.0, description="Optional GPS longitude for live nationwide OSM lookup"),
                  include_live_map: bool = Query(True, description="Enable live OSM lookup when lat/lng are provided"),
                  skip: int = Query(0, ge=0),
                  limit: int = Query(100, ge=1, le=1000),
                  db: Session = Depends(get_db)):
    """
    Lists and searches verified healthcare providers across Egypt.
    If patient coordinates (lat, lng) are provided, executes live Overpass API lookup
    with automatic fallback to the local verified Tanta directory.
    """
    if lat is not None and lng is not None:
        geo_service = GeolocationService(db)
        return await geo_service.find_nearest_providers(
            lat=lat,
            lng=lng,
            specialty=specialty,
            city=city,
            provider_type=provider_type,
            is_emergency=is_emergency,
            radius_km=8.0,
            limit=limit,
            include_live_map=include_live_map,
        )

    repo = ProviderRepository(db)
    providers = repo.filter_providers(
        specialty=specialty,
        city=city,
        governorate=governorate,
        provider_type=provider_type,
        is_emergency=is_emergency,
        is_sample=is_sample,
        search=search,
        skip=skip,
        limit=limit
    )
    return [HealthcareProviderOut.model_validate(p) for p in providers]

@router.get("/suggest", response_model=List[ProviderSuggestionDTO])
def suggest_providers(lat: float = Query(..., ge=-90.0, le=90.0, description="Patient GPS Latitude"),
                     lng: float = Query(..., ge=-180.0, le=180.0, description="Patient GPS Longitude"),
                     specialty: Optional[str] = Query(None, description="Clinical specialty filter"),
                     city: Optional[str] = Query(None, description="City filter (Tanta, Shebin El-Kom, Cairo)"),
                     provider_type: Optional[str] = Query(None, description="private_clinic or hospital"),
                     is_emergency: Optional[bool] = Query(None, description="Require emergency department"),
                     limit: int = Query(6, ge=1, le=20, description="Number of suggestions"),
                     db: Session = Depends(get_db)):
    """
    Returns curated doctor and private clinic suggestions tailored to patient GPS location and condition.
    Prioritizes private clinics for routine care and 24/7 hospitals for emergencies.
    """
    service = ProviderSuggestionService(db)
    return service.suggest_providers(
        patient_lat=lat,
        patient_lng=lng,
        specialty=specialty,
        city=city,
        provider_type=provider_type,
        is_emergency=is_emergency,
        limit=limit
    )

@router.get("/nearby", response_model=List[HealthcareProviderOut])
async def get_nearby_providers(lat: float = Query(..., ge=-90.0, le=90.0, description="Patient GPS Latitude"),
                              lng: float = Query(..., ge=-180.0, le=180.0, description="Patient GPS Longitude"),
                              specialty: Optional[str] = Query(None, description="Clinical specialty filter"),
                              city: Optional[str] = Query(None, description="City filter"),
                              provider_type: Optional[str] = Query(None, description="private_clinic or hospital"),
                              is_emergency: Optional[bool] = Query(None, description="Require emergency department"),
                              radius_km: float = Query(80.0, ge=1.0, le=500.0, description="Search radius in kilometers"),
                              limit: int = Query(12, ge=1, le=50, description="Maximum providers to return"),
                              include_live_map: bool = Query(False, description="Enable live OSM/Google Places lookup"),
                              db: Session = Depends(get_db)):
    """
    Calculates exact Haversine distance from the patient coordinates.
    Returns nearest verified clinics & hospitals sorted ascending by distance with estimated drive times
    and direct Google Maps navigation links.
    """
    geo_service = GeolocationService(db)
    results = await geo_service.find_nearest_providers(
        lat=lat,
        lng=lng,
        specialty=specialty,
        city=city,
        provider_type=provider_type,
        is_emergency=is_emergency,
        radius_km=radius_km,
        limit=limit,
        include_live_map=include_live_map
    )
    return results
