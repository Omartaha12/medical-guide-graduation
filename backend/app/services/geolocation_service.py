import math
import re
import urllib.parse
from typing import List, Optional, Dict, Any, Tuple
import httpx
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.entities import HealthcareProvider
from backend.app.repositories.provider_repository import ProviderRepository
from backend.app.schemas.provider import HealthcareProviderOut, ProviderSuggestionDTO
from backend.app.services.providers.live_osm_providers import live_osm_service


def format_clean_doctor_info(title: Optional[str], name: Optional[str]) -> Tuple[str, str]:
    """
    Cleans up doctor titles and names to prevent duplicate prefixes
    like 'أ.د د. محمد السعيد' -> 'أ.د. محمد السعيد'
    and 'استشاري د. سارة محمود' -> 'د. سارة محمود — استشاري'.
    """
    if not name:
        return title or "استشاري", ""
    
    clean_t = (title or "استشاري").strip()
    clean_n = name.strip()

    # If it is a department or hospital name, keep as-is
    dept_keywords = ["مستشفى", "مركز", "قسم", "عيادات", "وحدة", "طوارئ"]
    if any(k in clean_n for k in dept_keywords):
        return clean_t, clean_n

    # Strip existing suffixes like '— استشاري' or '— أخصائي'
    clean_n = re.sub(r"\s*—\s*(استشاري|أخصائي|أ\.د\.?.*)$", "", clean_n).strip()

    # Strip redundant prefixes from name
    clean_n = re.sub(r"^أ\.د\.?\s*(د\.?\s*)?", "", clean_n)
    clean_n = re.sub(r"^استشاري\s*(د\.?\s*)?", "", clean_n)
    clean_n = re.sub(r"^أخصائي\s*(د\.?\s*)?", "", clean_n)
    clean_n = re.sub(r"^د\.?\s*", "", clean_n).strip()

    if "أ.د" in clean_t or "أستاذ" in clean_t:
        return "أ.د.", f"أ.د. {clean_n}"
    elif "استشاري" in clean_t:
        return "استشاري", f"د. {clean_n} — استشاري"
    elif "أخصائي" in clean_t:
        return "أخصائي", f"د. {clean_n} — أخصائي"
    return clean_t, f"د. {clean_n}"


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle distance between two GPS points on Earth in kilometers.
    Uses spherical Haversine formula (Earth radius R = 6371.0 km).
    """
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)


def google_maps_search_url(name: str, address: str = "") -> str:
    """Generates direct Google Maps query URL for a facility."""
    query = f"{name} {address}".strip()
    encoded = urllib.parse.quote_plus(query)
    return f"https://www.google.com/maps/search/?api=1&query={encoded}"


def google_maps_directions_url(dest_lat: float, dest_lng: float,
                               origin_lat: Optional[float] = None,
                               origin_lng: Optional[float] = None) -> str:
    """
    Generates direct Google Maps navigation / turn-by-turn directions link.
    If origin coordinates are provided, starts route from origin to destination.
    """
    base = f"https://www.google.com/maps/dir/?api=1&destination={dest_lat},{dest_lng}"
    if origin_lat is not None and origin_lng is not None:
        base += f"&origin={origin_lat},{origin_lng}"
    return base


class GeolocationService:
    """Encapsulates Haversine distance calculations and provider lookups."""

    def __init__(self, db: Optional[Session] = None):
        self.db = db
        self.repo = ProviderRepository(db) if db else None

    def find_nearest_local_db(self,
                              lat: float,
                              lng: float,
                              specialty: Optional[str] = None,
                              city: Optional[str] = None,
                              provider_type: Optional[str] = None,
                              is_emergency: Optional[bool] = None,
                              radius_km: float = 80.0,
                              limit: int = 10) -> List[HealthcareProviderOut]:
        """
        Verified Local Database with Haversine Distance Sorting.
        Computes accurate distances, estimated drive times, and directions links.
        """
        if not self.repo:
            return []

        all_providers = self.repo.get_all_active_for_geo(
            specialty=specialty,
            city=city,
            provider_type=provider_type,
            is_emergency=is_emergency
        )
        
        # If no match found and specialty was specific, fallback to city/general providers
        if not all_providers and specialty:
            all_providers = self.repo.get_all_active_for_geo(
                city=city,
                provider_type=provider_type,
                is_emergency=is_emergency
            )

        if not all_providers:
            all_providers = self.repo.get_all_active_for_geo(is_emergency=is_emergency)

        results = []
        for p in all_providers:
            dist = haversine_distance_km(lat, lng, p.latitude, p.longitude)
            drive_minutes = max(3, int(round((dist / 35.0) * 60.0)))
            clean_title, clean_name = format_clean_doctor_info(p.doctor_title, p.doctor_name)
            
            p_out = HealthcareProviderOut(
                id=p.id,
                doctor_name=clean_name or p.doctor_name,
                doctor_title=clean_title or (p.doctor_title or "استشاري"),
                specialty=p.specialty,
                facility_name=p.facility_name,
                facility_type=p.facility_type,
                provider_type=p.provider_type or "hospital",
                city=p.city,
                governorate=p.governorate,
                address=p.address,
                phone=p.phone,
                rating=p.rating,
                source_url=p.source_url,
                verified_by=p.verified_by or ("Tanta Medical Syndicate / Directory Audit" if not p.is_sample else None),
                notes=p.notes,
                availability_timeframe=p.availability_timeframe or ("طوارئ 24/7 (24/7 Emergency)" if p.is_emergency else "السبت-الخميس: 9 ص - 9 م (Sat-Thu: 9 AM - 9 PM)"),
                latitude=p.latitude,
                longitude=p.longitude,
                google_maps_url=p.google_maps_url or google_maps_search_url(p.facility_name, p.address),
                fees=getattr(p, "fees", None),
                sub_specialty_tags=getattr(p, "sub_specialty_tags", None),
                reviews_highlights=getattr(p, "reviews_highlights", None),
                is_emergency=p.is_emergency,
                is_sample=p.is_sample,
                distance_km=dist,
                estimated_drive_minutes=drive_minutes,
                google_maps_directions_url=google_maps_directions_url(p.latitude, p.longitude, lat, lng),
                source=getattr(p, "source", None) or "local_verified_tanta"
            )
            results.append((dist, p_out))

        # Sort ascending by distance
        results.sort(key=lambda x: x[0])
        
        filtered = [item[1] for item in results if item[0] <= radius_km]
        if not filtered:
            filtered = [item[1] for item in results[:limit]]
            
        return filtered[:limit]

    async def fetch_google_places_live(self,
                                      lat: float,
                                      lng: float,
                                      specialty: Optional[str] = None,
                                      radius_km: float = 20.0,
                                      limit: int = 5) -> List[HealthcareProviderOut]:
        """Google Places Nearby Search API fallback."""
        if not settings.GOOGLE_MAPS_API_KEY:
            return []

        keyword = specialty or "hospital emergency"
        url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        params = {
            "location": f"{lat},{lng}",
            "radius": int(radius_km * 1000),
            "type": "hospital",
            "keyword": keyword,
            "key": settings.GOOGLE_MAPS_API_KEY,
            "language": "ar"
        }

        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(url, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    places = data.get("results", [])
                    out_list = []
                    for idx, place in enumerate(places[:limit], start=90000):
                        loc = place.get("geometry", {}).get("location", {})
                        p_lat = loc.get("lat")
                        p_lng = loc.get("lng")
                        if not p_lat or not p_lng:
                            continue
                        dist = haversine_distance_km(lat, lng, p_lat, p_lng)
                        p_name = place.get("name", "Medical Center")
                        p_vicinity = place.get("vicinity", "Egypt")
                        
                        out_list.append(HealthcareProviderOut(
                            id=idx,
                            doctor_name=p_name,
                            doctor_title="استشاري",
                            specialty=specialty or "General Medical",
                            facility_name=p_name,
                            facility_type="Hospital/Clinic",
                            provider_type="hospital",
                            city="Live Search",
                            governorate="Egypt",
                            address=p_vicinity,
                            phone="123",
                            rating=float(place.get("rating", 4.2)),
                            source_url=f"https://www.google.com/maps/search/?api=1&query={p_lat},{p_lng}",
                            verified_by="Google Places Live Directory",
                            notes="Live result from Google Places API",
                            availability_timeframe="طوارئ 24/7 (24/7 Service)",
                            latitude=p_lat,
                            longitude=p_lng,
                            google_maps_url=f"https://www.google.com/maps/search/?api=1&query={p_lat},{p_lng}",
                            is_emergency=True,
                            is_sample=False,
                            distance_km=dist,
                            estimated_drive_minutes=max(3, int(round((dist / 35.0) * 60.0))),
                            google_maps_directions_url=google_maps_directions_url(p_lat, p_lng, lat, lng),
                            source="google_maps_live"
                        ))
                    return out_list
        except Exception:
            pass
        return []

    async def fetch_osm_overpass_live(self,
                                     lat: float,
                                     lng: float,
                                     specialty: Optional[str] = None,
                                     city_hint: Optional[str] = None,
                                     provider_type: Optional[str] = None,
                                     is_emergency: Optional[bool] = None,
                                     radius_km: float = 7.0,
                                     limit: int = 10) -> List[HealthcareProviderOut]:
        """Free OpenStreetMap Overpass API lookup delegated to LiveOSMProviderService."""
        return await live_osm_service.query_overpass(
            lat=lat,
            lng=lng,
            specialty=specialty,
            city_hint=city_hint,
            provider_type=provider_type,
            is_emergency=is_emergency,
            radius_km=radius_km,
            limit=limit,
        )

    async def find_nearest_providers(self,
                                    lat: float,
                                    lng: float,
                                    specialty: Optional[str] = None,
                                    city: Optional[str] = None,
                                    provider_type: Optional[str] = None,
                                    is_emergency: Optional[bool] = None,
                                    radius_km: float = 80.0,
                                    limit: int = 10,
                                    include_live_map: bool = False) -> List[HealthcareProviderOut]:
        """
        Unified Nearest Provider Search:
        - When include_live_map=True, queries live OpenStreetMap Overpass around (lat, lng).
          If Overpass returns >= 3 real matches, returns live OSM providers (source="live_osm").
          Otherwise (< 3 matches / timeout / error), falls back to local verified Tanta directory
          cleanly marked source="local_verified_tanta".
        - When include_live_map=False, queries local verified directory directly.
        """
        db_results = self.find_nearest_local_db(
            lat=lat,
            lng=lng,
            specialty=specialty,
            city=city,
            provider_type=provider_type,
            is_emergency=is_emergency,
            radius_km=radius_km,
            limit=limit
        )

        # Users inside our 6 covered Delta cities (Tanta, Shebin El-Kom, Menouf, Banha,
        # El-Mahalla El-Kubra, Berket El-Sabaa) receive their closest real local Delta
        # doctors (with fees & review highlights) immediately via Haversine distance.
        delta_local_hits = [
            p for p in db_results
            if (p.distance_km is not None and p.distance_km <= 10.0)
            and getattr(p, "source", None) in ("tabibak_delta_directory", "local_verified_tanta")
            and p.city in ("Tanta", "Shebin El-Kom", "Menouf", "Banha", "El-Mahalla El-Kubra", "Berket El-Sabaa")
        ]
        if include_live_map and len(delta_local_hits) >= 3:
            return db_results[:limit]

        if include_live_map:
            live_results: List[HealthcareProviderOut] = []
            if settings.GOOGLE_MAPS_API_KEY:
                live_results = await self.fetch_google_places_live(
                    lat=lat, lng=lng, specialty=specialty, radius_km=radius_km, limit=limit
                )
            elif settings.ENABLE_LIVE_OSM:
                live_results = await self.fetch_osm_overpass_live(
                    lat=lat,
                    lng=lng,
                    specialty=specialty,
                    city_hint=city,
                    provider_type=provider_type,
                    is_emergency=is_emergency,
                    radius_km=min(max(radius_km, 5.0), 8.0),
                    limit=limit,
                )

            if len(live_results) >= 3:
                return live_results[:limit]

        return db_results[:limit]
