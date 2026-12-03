"""
Live Geo-Spatial Healthcare Provider Lookup via OpenStreetMap Overpass API.

Queries free, keyless OpenStreetMap Overpass (`https://overpass-api.de/api/interpreter`)
within a 5km-8km radius around user GPS coordinates or a selected Egyptian city,
filters out veterinary clinics/pharmacies and clearly unrelated single-specialty
clinics, extracts Arabic/English names, addresses, phones, coordinates, and
Google Maps links, and caches results per rounded grid cell + specialty for 24h.
"""

import logging
import math
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from backend.app.core.config import settings
from backend.app.schemas.provider import HealthcareProviderOut

logger = logging.getLogger(__name__)

DEFAULT_OVERPASS_TIMEOUT_SECONDS = 6.0
DEFAULT_LIVE_RADIUS_KM = 7.0
MIN_LIVE_RADIUS_KM = 5.0
MAX_LIVE_RADIUS_KM = 8.0
CACHE_TTL_SECONDS = 24 * 60 * 60  # 24 hours

# Non-human / non-clinical facilities to exclude from patient provider lookups
EXCLUDED_AMENITIES = {"veterinary", "pharmacy", "dentist"}
EXCLUDED_NAME_TERMS = (
    "بيطري",
    "بيطرية",
    "البيطري",
    "veterinary",
    "vet clinic",
    "صيدلية",
    "pharmacy",
    "أسنان",
    "اسنان",
    "تقويم الأسنان",
    "dental",
    "dentist",
)

# Canonical specialty -> Arabic & English matching keywords for OSM tags & names
SPECIALTY_OSM_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "cardiology": ("قلب", "أوعية", "قسطرة", "شرايين", "cardio", "heart"),
    "pulmonology": ("صدر", "تنفس", "حساسية", "pulmon", "chest", "respirat", "lung"),
    "gastroenterology": ("جهاز هضمي", "باطنة", "كبد", "معدة", "gastro", "liver", "digestive"),
    "dermatology": ("جلدية", "تناسلي", "بشرة", "derm", "skin"),
    "ent": ("أنف", "أذن", "حنجرة", "ent", "otolaryngol", "ear", "nose", "throat"),
    "orthopedics": ("عظام", "مفاصل", "كسور", "عمود فقري", "ortho", "bone"),
    "neurology": ("مخ", "أعصاب", "neuro", "brain", "nerve"),
    "ophthalmology": ("عيون", "رمد", "ابصار", "ophthalm", "eye", "vision"),
    "urology": ("مسالك", "بولية", "كلى", "urol", "kidney"),
    "endocrinology": ("غدد", "صماء", "سكر", "endocrin", "diabet", "thyroid"),
    "rheumatology": ("روماتيزم", "مفاصل", "مناعة", "rheumat"),
    "psychiatry": ("نفسية", "عصبية", "psych", "mental"),
    "general surgery": ("جراحة", "surg"),
    "vascular surgery": ("أوعية دموية", "اوعية", "دوالي", "vascular"),
    "emergency medicine": ("طوارئ", "اسعاف", "emergency", "trauma"),
    "internal medicine": ("باطنة", "باطنية", "internal"),
    "pediatrics": ("أطفال", "اطفال", "pediatric", "child"),
    "general practice": ("طبيب عام", "أسرة", "اسرة", "مركز طبي", "general", "family"),
    "obstetrics & gynecology": ("نساء", "توليد", "ولادة", "gynec", "obstet", "matern"),
    "ob/gyn": ("نساء", "توليد", "ولادة", "gynec", "obstet", "matern"),
}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    )
    return round(earth_r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


def _google_maps_place_url(lat: float, lng: float) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"


def _google_maps_directions_url(
    dest_lat: float,
    dest_lng: float,
    origin_lat: Optional[float] = None,
    origin_lng: Optional[float] = None,
) -> str:
    base = f"https://www.google.com/maps/dir/?api=1&destination={dest_lat},{dest_lng}"
    if origin_lat is not None and origin_lng is not None:
        base += f"&origin={origin_lat},{origin_lng}"
    return base


def _normalize_specialty_key(specialty: Optional[str]) -> str:
    if not specialty:
        return ""
    s = specialty.strip().lower()
    if "ent" in s or "otolaryngol" in s:
        return "ent"
    if "obstet" in s or "gynec" in s or "ob/gyn" in s:
        return "obstetrics & gynecology"
    if "internal" in s:
        return "internal medicine"
    return s


def _build_address(tags: Dict[str, Any], fallback_city: str) -> str:
    if tags.get("addr:full"):
        return str(tags["addr:full"]).strip()
    parts: List[str] = []
    for key in ("addr:housenumber", "addr:street", "addr:suburb", "addr:district", "addr:city", "addr:state"):
        val = tags.get(key)
        if val and str(val).strip() not in parts:
            parts.append(str(val).strip())
    if parts:
        return ", ".join(parts)
    return fallback_city


def _extract_phone(tags: Dict[str, Any]) -> str:
    for key in ("phone", "contact:phone", "contact:mobile", "telephone"):
        raw = tags.get(key)
        if raw:
            first_num = str(raw).split(";")[0].split("/")[0].strip()
            if first_num:
                return first_num
    return ""


def _score_specialty_match(
    tags: Dict[str, Any],
    display_name: str,
    requested_specialty: Optional[str],
    amenity: str,
) -> int:
    """
    Scores how well an OSM node/way matches the requested medical specialty.
    Returns:
      2 -> Direct keyword/tag match
      1 -> Multi-specialty hospital / general medical center
      0 -> Untagged clinic/doctor
     -1 -> Clearly another single specialty clinic (e.g. eye clinic for cardiology)
    """
    norm_req = _normalize_specialty_key(requested_specialty)
    if not norm_req:
        return 1 if amenity == "hospital" else 0

    searchable = " ".join(
        str(tags.get(k, "") or "")
        for k in ("healthcare:speciality", "specialty", "medical_system", "description")
    ).lower()
    searchable = f"{searchable} {display_name.lower()}".strip()

    req_keywords = SPECIALTY_OSM_KEYWORDS.get(norm_req, (norm_req,))
    if any(kw in searchable for kw in req_keywords):
        return 2

    # Hospitals usually house multiple outpatient & emergency departments
    if amenity == "hospital":
        return 1

    # Exclude clinics explicitly branded for another narrow specialty
    for other_spec, kws in SPECIALTY_OSM_KEYWORDS.items():
        if other_spec == norm_req or other_spec in ("internal medicine", "general practice", "emergency medicine"):
            continue
        if any(kw in searchable for kw in kws):
            return -1

    return 0


class LiveOSMProviderService:
    """
    Free, keyless OpenStreetMap Overpass healthcare provider lookup with
    per-grid-cell 24h in-memory TTL caching and clinical filtering.
    """

    def __init__(self, cache_ttl_seconds: int = CACHE_TTL_SECONDS):
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: Dict[Tuple[Any, ...], Tuple[float, List[HealthcareProviderOut]]] = {}
        self._failure_backoff_until: float = 0.0
        self._lock = threading.Lock()

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()
            self._failure_backoff_until = 0.0

    @staticmethod
    def build_overpass_query(lat: float, lng: float, radius_km: float = DEFAULT_LIVE_RADIUS_KM) -> str:
        clamped_km = min(max(float(radius_km or DEFAULT_LIVE_RADIUS_KM), MIN_LIVE_RADIUS_KM), MAX_LIVE_RADIUS_KM)
        radius_m = int(round(clamped_km * 1000))
        return (
            "[out:json][timeout:6];\n"
            "(\n"
            f'  node["amenity"="hospital"](around:{radius_m},{lat:.5f},{lng:.5f});\n'
            f'  way["amenity"="hospital"](around:{radius_m},{lat:.5f},{lng:.5f});\n'
            f'  node["amenity"="clinic"](around:{radius_m},{lat:.5f},{lng:.5f});\n'
            f'  way["amenity"="clinic"](around:{radius_m},{lat:.5f},{lng:.5f});\n'
            f'  node["amenity"="doctors"](around:{radius_m},{lat:.5f},{lng:.5f});\n'
            f'  way["amenity"="doctors"](around:{radius_m},{lat:.5f},{lng:.5f});\n'
            ");\n"
            "out center 60;"
        )

    @staticmethod
    def _cache_key(
        lat: float,
        lng: float,
        specialty: Optional[str],
        provider_type: Optional[str],
        is_emergency: Optional[bool],
        radius_km: float,
    ) -> Tuple[Any, ...]:
        clamped_km = round(min(max(float(radius_km or DEFAULT_LIVE_RADIUS_KM), MIN_LIVE_RADIUS_KM), MAX_LIVE_RADIUS_KM), 1)
        return (
            round(lat, 2),
            round(lng, 2),
            _normalize_specialty_key(specialty),
            (provider_type or "all").lower(),
            bool(is_emergency) if is_emergency is not None else None,
            clamped_km,
        )

    def _get_cached(
        self,
        key: Tuple[Any, ...],
        origin_lat: float,
        origin_lng: float,
        limit: int,
    ) -> Optional[List[HealthcareProviderOut]]:
        now = time.monotonic()
        with self._lock:
            entry = self._cache.get(key)
            if not entry:
                return None
            expires_at, cached_items = entry
            if expires_at <= now:
                self._cache.pop(key, None)
                return None
            # Re-project exact distance/directions from caller coordinates without hitting network
            cloned: List[HealthcareProviderOut] = []
            for item in cached_items:
                dist = _haversine_km(origin_lat, origin_lng, item.latitude, item.longitude)
                cloned.append(
                    item.model_copy(
                        update={
                            "distance_km": dist,
                            "estimated_drive_minutes": max(3, int(round((dist / 35.0) * 60.0))),
                            "google_maps_directions_url": _google_maps_directions_url(
                                item.latitude, item.longitude, origin_lat, origin_lng
                            ),
                        }
                    )
                )
        cloned.sort(key=lambda p: (p.distance_km if p.distance_km is not None else 9999.0))
        return cloned[:limit]

    def _set_cached(self, key: Tuple[Any, ...], items: List[HealthcareProviderOut]) -> None:
        with self._lock:
            self._cache[key] = (time.monotonic() + self.cache_ttl_seconds, list(items))

    def parse_overpass_elements(
        self,
        elements: List[Dict[str, Any]],
        origin_lat: float,
        origin_lng: float,
        specialty: Optional[str] = None,
        city_hint: Optional[str] = None,
        provider_type: Optional[str] = None,
        is_emergency: Optional[bool] = None,
    ) -> List[HealthcareProviderOut]:
        """Filters, normalizes, and ranks raw OpenStreetMap Overpass elements."""
        parsed_scored: List[Tuple[int, float, HealthcareProviderOut]] = []
        seen_names = set()
        fallback_city = city_hint or "Egypt"

        for idx, elem in enumerate(elements):
            tags = elem.get("tags") or {}
            amenity = str(tags.get("amenity") or "").strip().lower()
            healthcare_tag = str(tags.get("healthcare") or "").strip().lower()

            if amenity in EXCLUDED_AMENITIES or healthcare_tag in EXCLUDED_AMENITIES:
                continue

            name_ar = (tags.get("name:ar") or "").strip()
            name_raw = (tags.get("name") or "").strip()
            name_en = (tags.get("name:en") or "").strip()
            display_name = name_ar or name_raw or name_en
            if not display_name:
                continue

            lowered_name = f"{name_ar} {name_raw} {name_en}".lower()
            if amenity != "hospital" and any(term in lowered_name for term in EXCLUDED_NAME_TERMS):
                continue
            if any(vet in lowered_name for vet in ("بيطر", "veterinary", "vet clinic")):
                continue

            p_lat = elem.get("lat") or (elem.get("center") or {}).get("lat")
            p_lng = elem.get("lon") or (elem.get("center") or {}).get("lon")
            if p_lat is None or p_lng is None:
                continue
            p_lat = float(p_lat)
            p_lng = float(p_lng)

            p_type = "hospital" if amenity == "hospital" else "private_clinic"
            if provider_type and provider_type.lower() not in ("all", "") and p_type != provider_type:
                continue

            elem_emergency = amenity == "hospital" or str(tags.get("emergency") or "").lower() == "yes"
            if is_emergency is True and not elem_emergency:
                continue

            dedup_key = f"{display_name.lower()}_{round(p_lat, 4)}_{round(p_lng, 4)}"
            if dedup_key in seen_names:
                continue
            seen_names.add(dedup_key)

            score = _score_specialty_match(tags, f"{display_name} {name_en}", specialty, amenity)
            if score < 0:
                continue

            dist = _haversine_km(origin_lat, origin_lng, p_lat, p_lng)
            elem_type = elem.get("type", "node")
            elem_id = elem.get("id", 80000 + idx)
            osm_city = (tags.get("addr:city") or city_hint or "Egypt").strip()
            address = _build_address(tags, osm_city)
            phone = _extract_phone(tags)
            spec_label = specialty or (tags.get("healthcare:speciality") or "").replace(";", ", ").strip() or (
                "Emergency Medicine" if p_type == "hospital" else "General Practice"
            )
            maps_url = _google_maps_place_url(p_lat, p_lng)

            out = HealthcareProviderOut(
                id=800000 + int(elem_id) if isinstance(elem_id, int) else (800000 + idx),
                doctor_name=display_name,
                doctor_title="مرفق طبي" if p_type == "hospital" else "عيادة / مركز طبي",
                specialty=spec_label,
                facility_name=display_name,
                facility_type="Hospital" if p_type == "hospital" else "Clinic",
                provider_type=p_type,
                city=osm_city,
                governorate=str(tags.get("addr:state") or "Egypt"),
                address=address,
                phone=phone,
                rating=4.4 if p_type == "hospital" else 4.3,
                source_url=f"https://www.openstreetmap.org/{elem_type}/{elem_id}",
                verified_by="OpenStreetMap Contributors",
                notes="Live OpenStreetMap Overpass record",
                availability_timeframe=(
                    "طوارئ 24/7 (24/7 Emergency)" if elem_emergency else "السبت - الخميس: حسب مواعيد العيادة (Clinic Hours)"
                ),
                latitude=p_lat,
                longitude=p_lng,
                google_maps_url=maps_url,
                is_emergency=elem_emergency,
                is_sample=False,
                distance_km=dist,
                estimated_drive_minutes=max(3, int(round((dist / 35.0) * 60.0))),
                google_maps_directions_url=_google_maps_directions_url(p_lat, p_lng, origin_lat, origin_lng),
                source="live_osm",
            )
            parsed_scored.append((score, dist, out))

        # Rank specialty matches highest, then general hospitals, sorted by distance ascending within tier
        parsed_scored.sort(key=lambda tup: (-tup[0], tup[1]))
        ranked = [tup[2] for tup in parsed_scored]
        # Preserve pure distance sort on top results if specialty had no specific hits
        if not specialty:
            ranked.sort(key=lambda p: (p.distance_km if p.distance_km is not None else 9999.0))
        return ranked

    @staticmethod
    def _overpass_endpoints_and_headers() -> Tuple[List[str], Dict[str, str]]:
        headers = {
            "User-Agent": "MedicalGuideEgypt/1.0 (Academic Clinical Triage)",
            "Accept": "application/json",
        }
        urls = [settings.OVERPASS_URL]
        if "overpass-api.de" in settings.OVERPASS_URL:
            urls.append("https://overpass.kumi.systems/api/interpreter")
        return urls, headers

    async def query_overpass(
        self,
        lat: float,
        lng: float,
        specialty: Optional[str] = None,
        city_hint: Optional[str] = None,
        provider_type: Optional[str] = None,
        is_emergency: Optional[bool] = None,
        radius_km: float = DEFAULT_LIVE_RADIUS_KM,
        limit: int = 10,
    ) -> List[HealthcareProviderOut]:
        """Async live lookup against Overpass API with 24h in-memory TTL cache."""
        if not settings.ENABLE_LIVE_OSM:
            return []

        key = self._cache_key(lat, lng, specialty, provider_type, is_emergency, radius_km)
        cached = self._get_cached(key, lat, lng, limit)
        if cached is not None:
            return cached
        if time.monotonic() < self._failure_backoff_until:
            return []

        query = self.build_overpass_query(lat, lng, radius_km=radius_km)
        urls, headers = self._overpass_endpoints_and_headers()
        data = None
        for idx, url in enumerate(urls):
            req_timeout = 3.5 if len(urls) > 1 else DEFAULT_OVERPASS_TIMEOUT_SECONDS
            try:
                async with httpx.AsyncClient(timeout=req_timeout) as client:
                    resp = await client.post(url, data={"data": query}, headers=headers)
                    if resp.status_code == 200:
                        data = resp.json()
                        self._failure_backoff_until = 0.0
                        break
                    logger.warning("Overpass API (%s) returned HTTP %s", url, resp.status_code)
            except Exception as exc:
                logger.warning("Overpass API async query (%s) failed: %s", url, exc)
                if isinstance(exc, httpx.TimeoutException):
                    break  # Stay strictly within ~6s total latency budget
        if not data:
            self._failure_backoff_until = time.monotonic() + 30.0
            return []

        elements = data.get("elements", [])
        results = self.parse_overpass_elements(
            elements=elements,
            origin_lat=lat,
            origin_lng=lng,
            specialty=specialty,
            city_hint=city_hint,
            provider_type=provider_type,
            is_emergency=is_emergency,
        )
        if results:
            self._set_cached(key, results)
        return results[:limit]

    def query_overpass_sync(
        self,
        lat: float,
        lng: float,
        specialty: Optional[str] = None,
        city_hint: Optional[str] = None,
        provider_type: Optional[str] = None,
        is_emergency: Optional[bool] = None,
        radius_km: float = DEFAULT_LIVE_RADIUS_KM,
        limit: int = 10,
    ) -> List[HealthcareProviderOut]:
        """Sync live lookup against Overpass API with 24h in-memory TTL cache."""
        if not settings.ENABLE_LIVE_OSM:
            return []

        key = self._cache_key(lat, lng, specialty, provider_type, is_emergency, radius_km)
        cached = self._get_cached(key, lat, lng, limit)
        if cached is not None:
            return cached
        if time.monotonic() < self._failure_backoff_until:
            return []

        query = self.build_overpass_query(lat, lng, radius_km=radius_km)
        urls, headers = self._overpass_endpoints_and_headers()
        data = None
        for idx, url in enumerate(urls):
            req_timeout = 3.5 if len(urls) > 1 else DEFAULT_OVERPASS_TIMEOUT_SECONDS
            try:
                with httpx.Client(timeout=req_timeout) as client:
                    resp = client.post(url, data={"data": query}, headers=headers)
                    if resp.status_code == 200:
                        data = resp.json()
                        self._failure_backoff_until = 0.0
                        break
                    logger.warning("Overpass API (%s) returned HTTP %s", url, resp.status_code)
            except Exception as exc:
                logger.warning("Overpass API sync query (%s) failed: %s", url, exc)
                if isinstance(exc, httpx.TimeoutException):
                    break  # Stay strictly within ~6s total latency budget
        if not data:
            self._failure_backoff_until = time.monotonic() + 30.0
            return []

        elements = data.get("elements", [])
        results = self.parse_overpass_elements(
            elements=elements,
            origin_lat=lat,
            origin_lng=lng,
            specialty=specialty,
            city_hint=city_hint,
            provider_type=provider_type,
            is_emergency=is_emergency,
        )
        if results:
            self._set_cached(key, results)
        return results[:limit]


live_osm_service = LiveOSMProviderService()
