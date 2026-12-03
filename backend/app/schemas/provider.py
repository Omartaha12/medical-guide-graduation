from typing import Optional
from pydantic import BaseModel, model_validator

class HealthcareProviderBase(BaseModel):
    doctor_name: str
    doctor_title: Optional[str] = "استشاري"
    specialty: str
    facility_name: str
    facility_type: str = "Hospital"
    provider_type: str = "hospital"  # "private_clinic" | "hospital"
    city: str = "Tanta"
    governorate: str = "Gharbia"
    address: str
    phone: str
    rating: float = 4.8
    source_url: Optional[str] = None
    verified_by: Optional[str] = None
    notes: Optional[str] = None
    availability_timeframe: Optional[str] = None
    latitude: float
    longitude: float
    google_maps_url: Optional[str] = None
    fees: Optional[int] = None
    sub_specialty_tags: Optional[str] = None
    reviews_highlights: Optional[str] = None
    is_emergency: bool = False
    is_sample: bool = False

    @model_validator(mode="after")
    def validate_verified_provider(self):
        """Verified providers (is_sample=False) must have a valid source_url and verified_by."""
        if not self.is_sample:
            if not self.source_url or not str(self.source_url).strip():
                raise ValueError("Verified providers (is_sample=False) must have a valid source_url.")
            if not self.verified_by or not str(self.verified_by).strip():
                raise ValueError("Verified providers (is_sample=False) must specify verified_by.")
        return self

class HealthcareProviderCreate(HealthcareProviderBase):
    pass

class HealthcareProviderUpdate(BaseModel):
    doctor_name: Optional[str] = None
    doctor_title: Optional[str] = None
    specialty: Optional[str] = None
    facility_name: Optional[str] = None
    facility_type: Optional[str] = None
    provider_type: Optional[str] = None
    city: Optional[str] = None
    governorate: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    rating: Optional[float] = None
    source_url: Optional[str] = None
    notes: Optional[str] = None
    availability_timeframe: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    google_maps_url: Optional[str] = None
    is_emergency: Optional[bool] = None
    is_sample: Optional[bool] = None

class HealthcareProviderOut(HealthcareProviderBase):
    id: int
    distance_km: Optional[float] = None
    estimated_drive_minutes: Optional[int] = None
    google_maps_directions_url: Optional[str] = None
    source: Optional[str] = "local_verified_tanta"

    class Config:
        from_attributes = True

class ProviderSuggestionDTO(BaseModel):
    """Essential provider suggestion fields displayed to patients."""
    id: int
    doctor_name: str
    doctor_title: Optional[str] = "استشاري"
    specialty: str
    facility_name: str
    facility_type: str = "Hospital"
    provider_type: str = "hospital"  # "private_clinic" | "hospital"
    city: str = "Tanta"
    address: str
    availability_timeframe: Optional[str] = None
    distance_km: Optional[float] = None
    phone: str
    latitude: float
    longitude: float
    google_maps_url: Optional[str] = None
    google_maps_directions_url: Optional[str] = None
    fees: Optional[int] = None
    sub_specialty_tags: Optional[str] = None
    reviews_highlights: Optional[str] = None
    is_emergency: bool = False
    rating: float = 4.8
    is_sample: bool = False
    source: Optional[str] = "local_verified_tanta"

    class Config:
        from_attributes = True

class NearbySearchRequest(BaseModel):
    latitude: float
    longitude: float
    specialty: Optional[str] = None
    is_emergency: Optional[bool] = None
    radius_km: float = 50.0
    limit: int = 10
    include_live_map: bool = False
