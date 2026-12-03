from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.app.models.entities import Assessment, User
from backend.app.repositories.assessment_repository import AssessmentRepository
from backend.app.schemas.assessment import (
    AssessmentCreate, AssessmentFollowUp, AssessmentOut
)
from backend.app.schemas.provider import HealthcareProviderOut
from backend.app.services.ml_service import MLInferenceService
from backend.app.services.geolocation_service import GeolocationService
from backend.app.services.providers.live_osm_providers import live_osm_service

class AssessmentService:
    """Encapsulates business logic for clinical symptom assessments and triage."""

    def __init__(self, db: Session):
        self.db = db
        self.assessment_repo = AssessmentRepository(db)
        self.geo_service = GeolocationService(db)

    def _resolve_triage_providers(self,
                                  lat: Optional[float],
                                  lng: Optional[float],
                                  specialty: Optional[str],
                                  is_emergency: bool) -> List[HealthcareProviderOut]:
        """
        Resolves top 3 providers for clinical triage.
        - If patient GPS / city falls inside our covered Delta directory (Tanta, Shebin El-Kom,
          Menouf, Banha, El-Mahalla El-Kubra, Berket El-Sabaa) within 12 km, prioritizes the
          closest real Delta clinics & hospitals (with consultation fees & review highlights).
        - Elsewhere in Egypt, queries live OpenStreetMap Overpass first (falling back cleanly to
          local verified Tanta directory if <3 matches or unavailable).
        - Enforces 24/7 Hospitals on emergency, otherwise '2 Private Clinics + 1 Hospital'.
        """
        if lat is not None and lng is not None:
            local_nearby = self.geo_service.find_nearest_local_db(
                lat=lat,
                lng=lng,
                specialty=specialty,
                provider_type="hospital" if is_emergency else "private_clinic",
                is_emergency=True if is_emergency else False,
                radius_km=12.0,
                limit=5,
            )
            in_delta_coverage = [p for p in local_nearby if (p.distance_km or 999.0) <= 12.0]
            if len(in_delta_coverage) >= 2:
                if is_emergency:
                    return in_delta_coverage[:3]
                local_hospitals = self.geo_service.find_nearest_local_db(
                    lat=lat,
                    lng=lng,
                    specialty=specialty,
                    provider_type="hospital",
                    radius_km=25.0,
                    limit=3,
                )
                if not local_hospitals:
                    local_hospitals = self.geo_service.find_nearest_local_db(
                        lat=lat,
                        lng=lng,
                        provider_type="hospital",
                        radius_km=40.0,
                        limit=3,
                    )
                picked_delta: List[HealthcareProviderOut] = []
                picked_delta.extend(in_delta_coverage[:2])
                if local_hospitals:
                    picked_delta.append(local_hospitals[0])
                elif len(in_delta_coverage) > 2:
                    picked_delta.append(in_delta_coverage[2])
                return picked_delta[:3]

            live_matches = live_osm_service.query_overpass_sync(
                lat=lat,
                lng=lng,
                specialty=specialty,
                is_emergency=True if is_emergency else None,
                radius_km=7.0,
                limit=15,
            )
            if len(live_matches) >= 3:
                if is_emergency:
                    hospitals = [p for p in live_matches if p.provider_type == "hospital"]
                    if len(hospitals) >= 3:
                        return hospitals[:3]
                    return live_matches[:3]
                clinics = [p for p in live_matches if p.provider_type == "private_clinic"]
                hospitals = [p for p in live_matches if p.provider_type == "hospital"]
                picked: List[HealthcareProviderOut] = []
                picked.extend(clinics[:2])
                if hospitals:
                    picked.append(hospitals[0])
                if len(picked) < 3:
                    picked_ids = {p.id for p in picked}
                    for p in live_matches:
                        if p.id not in picked_ids:
                            picked.append(p)
                            if len(picked) == 3:
                                break
                return picked[:3]

        user_lat = lat or 30.7865  # Default Tanta
        user_lng = lng or 31.0004
        if is_emergency:
            return self.geo_service.find_nearest_local_db(
                lat=user_lat,
                lng=user_lng,
                specialty=specialty,
                provider_type="hospital",
                is_emergency=True,
                radius_km=80.0,
                limit=3
            )

        # Enforce "2 Private Clinics + 1 Hospital" Rule
        clinics = self.geo_service.find_nearest_local_db(
            lat=user_lat,
            lng=user_lng,
            specialty=specialty,
            provider_type="private_clinic",
            is_emergency=False,
            radius_km=120.0,
            limit=5
        )
        hospitals = self.geo_service.find_nearest_local_db(
            lat=user_lat,
            lng=user_lng,
            specialty=specialty,
            provider_type="hospital",
            radius_km=120.0,
            limit=5
        )
        if not hospitals:
            hospitals = self.geo_service.find_nearest_local_db(
                lat=user_lat,
                lng=user_lng,
                provider_type="hospital",
                radius_km=120.0,
                limit=5
            )

        result: List[HealthcareProviderOut] = []
        result.extend(clinics[:2])
        if hospitals:
            result.append(hospitals[0])
        elif len(clinics) > 2:
            result.append(clinics[2])

        if len(result) < 3:
            existing_ids = {p.id for p in result}
            for p in (clinics[2:] + hospitals[1:]):
                if p.id not in existing_ids:
                    result.append(p)
                    if len(result) == 3:
                        break

        return result[:3]

    def _format_assessment_out(self,
                              assessment: Assessment,
                              providers: Optional[List[HealthcareProviderOut]] = None) -> AssessmentOut:
        # If providers not supplied, resolve via geolocation
        if providers is None:
            providers = self._resolve_triage_providers(
                assessment.patient_lat,
                assessment.patient_lng,
                assessment.specialty,
                assessment.is_emergency
            )

        payload = assessment.full_result_payload or {}
        patient_ctx = getattr(assessment, "patient_context", None) or payload.get("patient_context") or {}
        is_emerg = bool(assessment.is_emergency or (assessment.urgency or "").strip().lower() == "emergency")

        # Strictly suppress temporary home-care tips whenever condition is an emergency
        if is_emerg:
            hc_en: List[str] = []
            hc_ar: List[str] = []
        else:
            hc_en = list(payload.get("home_care_tips_en") or payload.get("home_care_tips") or [])
            hc_ar = list(payload.get("home_care_tips_ar") or [])
        watch_en = list(payload.get("watch_out_signs_en") or payload.get("watch_out_signs") or [])
        watch_ar = list(payload.get("watch_out_signs_ar") or [])

        return AssessmentOut(
            id=assessment.id,
            patient_id=assessment.patient_id,
            raw_text=assessment.raw_text,
            extracted_symptoms=assessment.extracted_symptoms or [],
            extracted_symptoms_ar=payload.get("extracted_symptoms_ar", []),
            confirmed_symptoms=assessment.confirmed_symptoms or [],
            confirmed_symptoms_ar=payload.get("confirmed_symptoms_ar", []),
            denied_symptoms=assessment.denied_symptoms or [],
            denied_symptoms_ar=payload.get("denied_symptoms_ar", []),
            concept_count=assessment.concept_count or 0,
            is_pediatric=assessment.is_pediatric or False,
            patient_context=patient_ctx,
            status=assessment.status,
            model_name=payload.get("model_name", "MultinomialNB"),
            top1_disease=assessment.top1_disease,
            top1_disease_en=payload.get("top1_disease_en") or assessment.top1_canonical,
            top1_disease_ar=payload.get("top1_disease_ar") or assessment.top1_name_ar,
            top1_canonical=assessment.top1_canonical,
            top1_name_ar=assessment.top1_name_ar,
            top3_diseases=assessment.top3_diseases or [],
            confidence_level=assessment.confidence_level,
            confidence_level_ar=payload.get("confidence_level_ar"),
            specialty=assessment.specialty,
            specialty_en=payload.get("specialty_en") or assessment.specialty,
            specialty_ar=payload.get("specialty_ar"),
            specialty_display=assessment.specialty_display,
            specialty_display_ar=payload.get("specialty_display_ar"),
            urgency=assessment.urgency,
            urgency_en=payload.get("urgency_en") or assessment.urgency,
            urgency_ar=payload.get("urgency_ar"),
            is_emergency=assessment.is_emergency or False,
            emergency_instructions=assessment.emergency_instructions,
            description=assessment.description,
            description_en=payload.get("description_en") or assessment.description,
            description_ar=payload.get("description_ar"),
            precautions=assessment.precautions or [],
            precautions_en=payload.get("precautions_en") or assessment.precautions or [],
            precautions_ar=payload.get("precautions_ar", []),
            home_care_tips=hc_en,
            home_care_tips_en=hc_en,
            home_care_tips_ar=hc_ar,
            watch_out_signs=watch_en,
            watch_out_signs_en=watch_en,
            watch_out_signs_ar=watch_ar,
            follow_up_questions=assessment.follow_up_questions or [],
            patient_lat=assessment.patient_lat,
            patient_lng=assessment.patient_lng,
            created_at=assessment.created_at,
            updated_at=assessment.updated_at,
            recommended_providers=providers
        )

    def create_assessment(self,
                          req: AssessmentCreate,
                          patient: Optional[User] = None) -> AssessmentOut:
        # Run ML inference
        pred_dict = MLInferenceService.infer(
            text=req.text,
            confirmed_symptoms=req.confirmed_symptoms,
            denied_symptoms=req.denied_symptoms
        )

        status_val = pred_dict.get("status", "unknown")
        is_emerg = bool(pred_dict.get("is_emergency", False))

        # Extract top candidates
        top3 = pred_dict.get("top3_diseases", [])
        if top3 and isinstance(top3[0], dict):
            top3_serialized = top3
        elif top3:
            top3_serialized = [{"disease": d} for d in top3]
        else:
            top3_serialized = []

        if req.patient_context:
            pred_dict["patient_context"] = req.patient_context

        assessment = Assessment(
            patient_id=patient.id if patient else None,
            raw_text=req.text,
            extracted_symptoms=pred_dict.get("extracted_symptoms", []),
            confirmed_symptoms=req.confirmed_symptoms or [],
            denied_symptoms=pred_dict.get("denied_symptoms", req.denied_symptoms or []),
            concept_count=pred_dict.get("concept_count", 0),
            is_pediatric=bool(pred_dict.get("is_pediatric", False)),
            patient_context=req.patient_context or {},
            status=status_val,
            top1_disease=pred_dict.get("top1_disease"),
            top1_canonical=pred_dict.get("top1_canonical"),
            top1_name_ar=pred_dict.get("top1_name_ar"),
            top3_diseases=top3_serialized,
            confidence_level=pred_dict.get("confidence_level"),
            specialty=pred_dict.get("specialty"),
            specialty_display=pred_dict.get("specialty_display"),
            urgency=pred_dict.get("urgency"),
            is_emergency=is_emerg,
            emergency_instructions=pred_dict.get("emergency_instructions"),
            description=pred_dict.get("description"),
            precautions=pred_dict.get("precautions", []),
            follow_up_questions=pred_dict.get("follow_up_questions", []),
            full_result_payload=pred_dict,
            patient_lat=req.patient_lat,
            patient_lng=req.patient_lng
        )

        saved = self.assessment_repo.create(assessment)

        # Geolocation: find nearest providers based on patient coordinates or default
        user_lat = req.patient_lat or 30.7865
        user_lng = req.patient_lng or 31.0004
        providers = self._resolve_triage_providers(
            lat=user_lat,
            lng=user_lng,
            specialty=assessment.specialty,
            is_emergency=is_emerg
        )

        return self._format_assessment_out(saved, providers)

    def process_followup(self,
                         assessment_id: int,
                         req: AssessmentFollowUp,
                         patient: Optional[User] = None) -> AssessmentOut:
        assessment = self.assessment_repo.get_by_id(assessment_id)
        if not assessment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assessment not found."
            )

        if patient and assessment.patient_id and assessment.patient_id != patient.id and patient.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this assessment."
            )

        # Merge confirmed symptoms
        curr_confirmed = set(assessment.confirmed_symptoms or [])
        if req.confirmed_symptoms:
            curr_confirmed.update(req.confirmed_symptoms)

        # Merge denied symptoms
        curr_denied = set(assessment.denied_symptoms or [])
        if req.denied_symptoms:
            curr_denied.update(req.denied_symptoms)

        # If coordinates provided in follow-up, update them
        if req.patient_lat is not None:
            assessment.patient_lat = req.patient_lat
        if req.patient_lng is not None:
            assessment.patient_lng = req.patient_lng
        if req.patient_context:
            assessment.patient_context = req.patient_context

        # Re-run ML inference with updated confirmed & denied symptoms
        pred_dict = MLInferenceService.infer(
            text=assessment.raw_text,
            confirmed_symptoms=list(curr_confirmed),
            denied_symptoms=list(curr_denied)
        )
        if assessment.patient_context:
            pred_dict["patient_context"] = assessment.patient_context

        status_val = pred_dict.get("status", "unknown")
        is_emerg = bool(pred_dict.get("is_emergency", False))

        top3 = pred_dict.get("top3_diseases", [])
        if top3 and isinstance(top3[0], dict):
            top3_serialized = top3
        elif top3:
            top3_serialized = [{"disease": d} for d in top3]
        else:
            top3_serialized = []

        assessment.status = status_val
        assessment.confirmed_symptoms = list(curr_confirmed)
        assessment.denied_symptoms = pred_dict.get("denied_symptoms", list(curr_denied))
        assessment.concept_count = pred_dict.get("concept_count", assessment.concept_count)
        assessment.top1_disease = pred_dict.get("top1_disease")
        assessment.top1_canonical = pred_dict.get("top1_canonical")
        assessment.top1_name_ar = pred_dict.get("top1_name_ar")
        assessment.top3_diseases = top3_serialized
        assessment.confidence_level = pred_dict.get("confidence_level")
        assessment.specialty = pred_dict.get("specialty")
        assessment.specialty_display = pred_dict.get("specialty_display")
        assessment.urgency = pred_dict.get("urgency")
        assessment.is_emergency = is_emerg
        assessment.emergency_instructions = pred_dict.get("emergency_instructions")
        assessment.description = pred_dict.get("description")
        assessment.precautions = pred_dict.get("precautions", [])
        assessment.follow_up_questions = pred_dict.get("follow_up_questions", [])
        assessment.full_result_payload = pred_dict

        updated = self.assessment_repo.update(assessment)

        user_lat = updated.patient_lat or 30.7865
        user_lng = updated.patient_lng or 31.0004
        providers = self._resolve_triage_providers(
            lat=user_lat,
            lng=user_lng,
            specialty=updated.specialty,
            is_emergency=is_emerg
        )

        return self._format_assessment_out(updated, providers)

    def get_assessment(self, assessment_id: int, user: Optional[User] = None) -> AssessmentOut:
        assessment = self.assessment_repo.get_by_id(assessment_id)
        if not assessment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

        if user and user.role == "patient" and assessment.patient_id and assessment.patient_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        return self._format_assessment_out(assessment)

    def list_patient_assessments(self, patient_id: int, skip: int = 0, limit: int = 50) -> List[AssessmentOut]:
        assessments = self.assessment_repo.get_by_patient(patient_id, skip=skip, limit=limit)
        return [self._format_assessment_out(a) for a in assessments]
