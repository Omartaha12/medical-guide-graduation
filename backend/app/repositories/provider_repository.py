from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, not_
from backend.app.models.entities import HealthcareProvider
from backend.app.repositories.base import BaseRepository

SPECIALTY_ALIASES = {
    "ent": ["ent", "otolaryngology", "الأنف والأذن", "أنف وأذن"],
    "ent (otolaryngology)": ["ent", "otolaryngology", "الأنف والأذن", "أنف وأذن"],
    "otolaryngology": ["ent", "otolaryngology", "الأنف والأذن", "أنف وأذن"],
    "ob/gyn": ["ob/gyn", "obstetrics", "gynecology", "نساء وتوليد"],
    "obstetrics & gynecology": ["ob/gyn", "obstetrics", "gynecology", "نساء وتوليد"],
    "obstetrics and gynecology": ["ob/gyn", "obstetrics", "gynecology", "نساء وتوليد"],
    "internal medicine": ["internal medicine", "باطنة", "الباطنة"],
    "psychiatry": ["psychiatry", "طب نفسي", "الطب النفسي", "نفسية"],
    "cardiology": ["cardiology", "قلب", "القلب"],
    "ophthalmology": ["ophthalmology", "عيون", "رمد"],
    "vascular surgery": ["vascular surgery", "أوعية دموية"],
}

CITY_ALIASES = {
    "tanta": ["tanta", "طنطا"],
    "طنطا": ["tanta", "طنطا"],
    "shebin el-kom": ["shebin el-kom", "شبين الكوم"],
    "شبين الكوم": ["shebin el-kom", "شبين الكوم"],
    "menouf": ["menouf", "منوف"],
    "منوف": ["menouf", "منوف"],
    "banha": ["banha", "بنها"],
    "بنها": ["banha", "بنها"],
    "el-mahalla el-kubra": ["el-mahalla el-kubra", "mahalla", "المحلة", "المحلة الكبرى"],
    "المحلة الكبرى": ["el-mahalla el-kubra", "mahalla", "المحلة", "المحلة الكبرى"],
    "المحلة": ["el-mahalla el-kubra", "mahalla", "المحلة", "المحلة الكبرى"],
    "berket el-sabaa": ["berket el-sabaa", "بركة السبع"],
    "بركة السبع": ["berket el-sabaa", "بركة السبع"],
    "cairo": ["cairo", "القاهرة"],
    "القاهرة": ["cairo", "القاهرة"],
}

class ProviderRepository(BaseRepository[HealthcareProvider]):
    """Encapsulates data queries for healthcare facilities and private clinics (Repository Pattern)."""

    def __init__(self, db: Session):
        super().__init__(HealthcareProvider, db)

    def _build_specialty_filter(self, specialty: str):
        spec_clean = specialty.strip().lower()
        
        # If specialty is ENT, make sure it does NOT match Gastroenterology
        if spec_clean in ["ent", "ent (otolaryngology)", "otolaryngology"]:
            aliases = SPECIALTY_ALIASES["ent"]
            alias_or = or_(*[HealthcareProvider.specialty.ilike(f"%{a}%") for a in aliases])
            return and_(alias_or, not_(HealthcareProvider.specialty.ilike("%gastroenterology%")))

        # If specialty is Urology, make sure it does NOT match Neurology
        if spec_clean == "urology":
            return and_(
                HealthcareProvider.specialty.ilike("%urology%"),
                not_(HealthcareProvider.specialty.ilike("%neurology%"))
            )

        if spec_clean in SPECIALTY_ALIASES:
            aliases = SPECIALTY_ALIASES[spec_clean]
            return or_(*[HealthcareProvider.specialty.ilike(f"%{a}%") for a in aliases])

        return HealthcareProvider.specialty.ilike(f"%{specialty}%")

    def _build_city_filter(self, city: str):
        c_clean = city.strip().lower()
        if c_clean in CITY_ALIASES:
            return or_(*[HealthcareProvider.city.ilike(f"%{alias}%") for alias in CITY_ALIASES[c_clean]])
        return HealthcareProvider.city.ilike(f"%{city}%")

    def filter_providers(self,
                         specialty: Optional[str] = None,
                         city: Optional[str] = None,
                         governorate: Optional[str] = None,
                         provider_type: Optional[str] = None,
                         is_emergency: Optional[bool] = None,
                         is_sample: Optional[bool] = None,
                         search: Optional[str] = None,
                         skip: int = 0,
                         limit: int = 100) -> List[HealthcareProvider]:
        query = self.db.query(HealthcareProvider)

        if specialty:
            query = query.filter(self._build_specialty_filter(specialty))
        if city and city.lower() not in ["all", "الكل", ""]:
            query = query.filter(self._build_city_filter(city))
        if governorate:
            query = query.filter(HealthcareProvider.governorate.ilike(f"%{governorate}%"))
        if provider_type and provider_type.lower() not in ["all", "الكل", ""]:
            query = query.filter(HealthcareProvider.provider_type == provider_type)
        if is_emergency is not None:
            query = query.filter(HealthcareProvider.is_emergency == is_emergency)
        if is_sample is not None:
            query = query.filter(HealthcareProvider.is_sample == is_sample)
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    HealthcareProvider.doctor_name.ilike(pattern),
                    HealthcareProvider.facility_name.ilike(pattern),
                    HealthcareProvider.address.ilike(pattern),
                    HealthcareProvider.specialty.ilike(pattern),
                    HealthcareProvider.city.ilike(pattern),
                    HealthcareProvider.sub_specialty_tags.ilike(pattern),
                    HealthcareProvider.reviews_highlights.ilike(pattern),
                )
            )

        return query.order_by(HealthcareProvider.rating.desc()).offset(skip).limit(limit).all()

    def get_all_active_for_geo(self,
                               specialty: Optional[str] = None,
                               city: Optional[str] = None,
                               provider_type: Optional[str] = None,
                               is_emergency: Optional[bool] = None) -> List[HealthcareProvider]:
        query = self.db.query(HealthcareProvider)
        if specialty:
            query = query.filter(self._build_specialty_filter(specialty))
        if city and city.lower() not in ["all", "الكل", ""]:
            query = query.filter(self._build_city_filter(city))
        if provider_type and provider_type.lower() not in ["all", "الكل", ""]:
            query = query.filter(HealthcareProvider.provider_type == provider_type)
        if is_emergency is not None:
            query = query.filter(HealthcareProvider.is_emergency == is_emergency)
        return query.all()
