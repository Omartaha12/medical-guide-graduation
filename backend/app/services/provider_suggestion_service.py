import re
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from backend.app.schemas.provider import ProviderSuggestionDTO
from backend.app.services.geolocation_service import GeolocationService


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


class ProviderSuggestionService:
    """Service encapsulating patient provider suggestion logic based on proximity, specialty, and provider type."""

    def __init__(self, db: Session):
        self.db = db
        self.geo_service = GeolocationService(db)

    def suggest_providers(self,
                          patient_lat: float,
                          patient_lng: float,
                          specialty: Optional[str] = None,
                          city: Optional[str] = None,
                          provider_type: Optional[str] = None,
                          is_emergency: Optional[bool] = None,
                          radius_km: float = 120.0,
                          limit: int = 3) -> List[ProviderSuggestionDTO]:
        """
        Calculates Haversine distance from patient GPS and returns essential provider suggestions.
        Enforces the clinical '2 Private Doctors + 1 Hospital' recommendation rule:
          Card #1: Nearest matching Private Clinic (private_clinic)
          Card #2: Second nearest matching Private Clinic (private_clinic)
          Card #3: Nearest matching Hospital (hospital) for diagnostics & backup
        Adheres to ProviderSuggestionDTO schema.
        """
        # 1. If emergency, prioritize 24/7 hospitals
        if is_emergency:
            providers = self.geo_service.find_nearest_local_db(
                lat=patient_lat,
                lng=patient_lng,
                specialty=specialty,
                city=city,
                provider_type="hospital" if not provider_type else provider_type,
                is_emergency=True,
                radius_km=radius_km,
                limit=limit
            )
        # 2. If explicit provider_type requested by user (e.g. user toggled clinic-only or hospital-only)
        elif provider_type and provider_type.lower() not in ["all", "الكل", ""]:
            providers = self.geo_service.find_nearest_local_db(
                lat=patient_lat,
                lng=patient_lng,
                specialty=specialty,
                city=city,
                provider_type=provider_type,
                is_emergency=False,
                radius_km=radius_km,
                limit=limit
            )
        # 3. Default Clinical Recommendation: Exact '2 Private Clinics + 1 Hospital' Rule
        else:
            clinics = self.geo_service.find_nearest_local_db(
                lat=patient_lat,
                lng=patient_lng,
                specialty=specialty,
                city=city,
                provider_type="private_clinic",
                is_emergency=False,
                radius_km=radius_km,
                limit=max(limit, 10)
            )
            hospitals = self.geo_service.find_nearest_local_db(
                lat=patient_lat,
                lng=patient_lng,
                specialty=specialty,
                city=city,
                provider_type="hospital",
                radius_km=radius_km,
                limit=max(limit, 10)
            )
            # If no hospital found matching the specialty, fallback to general/emergency hospital nearby
            if not hospitals:
                hospitals = self.geo_service.find_nearest_local_db(
                    lat=patient_lat,
                    lng=patient_lng,
                    city=city,
                    provider_type="hospital",
                    radius_km=radius_km,
                    limit=max(limit, 10)
                )

            # Build curated 2+1 list
            recommended = []
            clinic_pool = clinics[:2]
            recommended.extend(clinic_pool)

            if hospitals:
                recommended.append(hospitals[0])
            elif len(clinics) > 2:
                recommended.append(clinics[2])

            # Defensive fallback: If less than 2 clinics existed, fill with hospitals
            if len(clinic_pool) < 2 and len(hospitals) > 1:
                needed = 2 - len(clinic_pool)
                for h in hospitals[1:1+needed]:
                    if h.id not in {r.id for r in recommended}:
                        recommended.append(h)

            # If limit > 3 and more providers requested, append remaining sorted by distance
            if limit > len(recommended):
                chosen_ids = {r.id for r in recommended}
                remaining = [p for p in (clinics[2:] + hospitals[1:]) if p.id not in chosen_ids]
                remaining.sort(key=lambda x: x.distance_km if x.distance_km is not None else 999.0)
                recommended.extend(remaining[:limit - len(recommended)])

            providers = recommended[:limit]

        dtos = []
        for p in providers:
            clean_title, clean_name = format_clean_doctor_info(p.doctor_title, p.doctor_name)
            dtos.append(ProviderSuggestionDTO(
                id=p.id,
                doctor_name=clean_name or p.doctor_name,
                doctor_title=clean_title or (p.doctor_title or "استشاري"),
                specialty=p.specialty,
                facility_name=p.facility_name,
                facility_type=p.facility_type,
                provider_type=p.provider_type or "hospital",
                city=p.city or "Tanta",
                address=f"{p.address}, {p.city}",
                availability_timeframe=p.availability_timeframe,
                distance_km=p.distance_km,
                phone=p.phone,
                latitude=p.latitude,
                longitude=p.longitude,
                google_maps_url=p.google_maps_url,
                google_maps_directions_url=p.google_maps_directions_url,
                fees=getattr(p, "fees", None),
                sub_specialty_tags=getattr(p, "sub_specialty_tags", None),
                reviews_highlights=getattr(p, "reviews_highlights", None),
                is_emergency=p.is_emergency,
                rating=p.rating,
                is_sample=bool(getattr(p, 'is_sample', False)),
                source=getattr(p, 'source', 'local_verified_tanta')
            ))
        return dtos
