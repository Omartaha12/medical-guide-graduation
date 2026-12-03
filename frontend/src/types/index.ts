// ============================================================
// Medical Guide — TypeScript Type Definitions (Refactored)
// ============================================================

export type UserRole = 'patient' | 'admin';

export interface UserOut {
  id: number;
  full_name: string;
  email: string;
  role: UserRole;
  is_demo: boolean;
  created_at: string;
}

export interface Token {
  access_token: string;
  token_type: string;
  user: UserOut;
}

export interface PatientContext {
  age_group?: 'child' | 'adult' | 'elderly' | string;
  sex?: 'male' | 'female' | string;
  duration?: 'acute' | 'subacute' | 'chronic' | string;
  severity?: number;
  chronic_conditions?: string[];
}

export interface HealthcareProviderOut {
  id: number;
  doctor_name: string;
  doctor_title?: string;
  specialty: string;
  facility_name: string;
  facility_type: string;
  provider_type?: 'private_clinic' | 'hospital' | string;
  city: string;
  governorate: string;
  address: string;
  phone: string;
  rating: number;
  source_url?: string;
  notes?: string;
  availability_timeframe?: string;
  latitude: number;
  longitude: number;
  google_maps_url?: string;
  google_maps_directions_url?: string;
  fees?: number | null;
  sub_specialty_tags?: string | null;
  reviews_highlights?: string | null;
  is_emergency: boolean;
  is_sample: boolean;
  distance_km?: number;
  estimated_drive_minutes?: number;
  source?: string;
}

export interface HealthcareProviderCreate {
  doctor_name: string;
  doctor_title?: string;
  specialty: string;
  facility_name: string;
  facility_type?: string;
  provider_type?: 'private_clinic' | 'hospital' | string;
  city?: string;
  governorate?: string;
  address: string;
  phone: string;
  rating?: number;
  source_url?: string;
  notes?: string;
  availability_timeframe?: string;
  latitude: number;
  longitude: number;
  google_maps_url?: string;
  is_emergency?: boolean;
  is_sample?: boolean;
}

export interface HealthcareProviderUpdate extends Partial<HealthcareProviderCreate> {}

export interface ProviderSuggestionDTO {
  id: number;
  doctor_name: string;
  doctor_title?: string;
  specialty: string;
  facility_name: string;
  facility_type: string;
  provider_type?: 'private_clinic' | 'hospital' | string;
  city?: string;
  address: string;
  availability_timeframe?: string;
  distance_km?: number;
  phone: string;
  latitude: number;
  longitude: number;
  google_maps_url?: string;
  google_maps_directions_url?: string;
  fees?: number | null;
  sub_specialty_tags?: string | null;
  reviews_highlights?: string | null;
  is_emergency: boolean;
  rating: number;
  is_sample?: boolean;
  source?: string;
}

export interface SpecialtyOut {
  id: number;
  name_en: string;
  name_ar: string;
  description?: string;
  created_at: string;
}

export interface SpecialtyCreate {
  name_en: string;
  name_ar: string;
  description?: string;
}

export interface SpecialtyUpdate extends Partial<SpecialtyCreate> {}

export interface SymptomConditionOut {
  id: number;
  name_en: string;
  name_ar?: string;
  category: 'symptom' | 'condition';
  related_specialty?: string;
  severity_weight: number;
  created_at: string;
}

export interface SymptomConditionCreate {
  name_en: string;
  name_ar?: string;
  category: 'symptom' | 'condition';
  related_specialty?: string;
  severity_weight?: number;
}

export interface SymptomConditionUpdate extends Partial<SymptomConditionCreate> {}

export interface AdminDashboardStats {
  total_providers: number;
  total_private_clinics?: number;
  total_specialties: number;
  total_symptoms: number;
  total_assessments: number;
  total_users: number;
  total_image_analyses: number;
  emergency_facilities_count: number;
  specialties_breakdown: Record<string, number>;
  cities_breakdown?: Record<string, number>;
}

export interface SiteSettingOut {
  id: number;
  key: string;
  value: string;
  description?: string;
  updated_at?: string;
}

export interface SiteSettingUpdate {
  value: string;
  description?: string;
}

export interface ImageUploadResponse {
  id: number;
  original_filename: string;
  modality: 'Prescription' | 'Lab_Report' | 'Medical_Scan' | 'Skin_Lesion' | string;
  stage1_confidence: number;
  stage1_features: Record<string, any>;
  stage2_result: Record<string, any>;
  extracted_text?: string;
  created_at: string;
}

export interface ImageAnalysisOut {
  id: number;
  patient_id?: number;
  original_filename: string;
  modality?: string;
  stage1_confidence?: number;
  stage2_result: Record<string, any>;
  extracted_text?: string;
  features: Record<string, any>;
  created_at: string;
}

export interface DiseaseCandidate {
  disease: string;
  disease_en?: string;
  disease_ar?: string;
  canonical_name?: string;
  name_ar?: string;
  specialty?: string;
  specialty_ar?: string;
  urgency?: string;
  urgency_ar?: string;
  confidence_level?: string;
  confidence_level_ar?: string;
}

export interface FollowUpQuestion {
  symptom: string;
  symptom_ar?: string;
  symptom_en?: string;
  question_ar?: string;
  question_en?: string;
  question?: string;
}

export interface AssessmentOut {
  id: number;
  patient_id?: number;
  raw_text: string;
  extracted_symptoms: string[];
  extracted_symptoms_ar?: string[];
  confirmed_symptoms: string[];
  confirmed_symptoms_ar?: string[];
  denied_symptoms: string[];
  denied_symptoms_ar?: string[];
  concept_count: number;
  is_pediatric: boolean;
  patient_context?: PatientContext;
  status: 'more_symptoms_needed' | 'success' | 'safety_alert' | 'emergency_alert' | 'error';
  top1_disease?: string;
  top1_disease_en?: string;
  top1_disease_ar?: string;
  top1_canonical?: string;
  top1_name_ar?: string;
  top3_diseases: DiseaseCandidate[];
  confidence_level?: string;
  confidence_level_ar?: string;
  specialty?: string;
  specialty_en?: string;
  specialty_ar?: string;
  specialty_display?: string;
  specialty_display_ar?: string;
  urgency?: 'Emergency' | 'Important' | 'Normal' | string;
  urgency_en?: string;
  urgency_ar?: string;
  is_emergency: boolean;
  emergency_instructions?: string;
  description?: string;
  description_en?: string;
  description_ar?: string;
  precautions: string[];
  precautions_en?: string[];
  precautions_ar?: string[];
  home_care_tips?: string[];
  home_care_tips_en?: string[];
  home_care_tips_ar?: string[];
  watch_out_signs?: string[];
  watch_out_signs_en?: string[];
  watch_out_signs_ar?: string[];
  follow_up_questions: FollowUpQuestion[];
  patient_lat?: number;
  patient_lng?: number;
  created_at: string;
  updated_at: string;
  recommended_providers: HealthcareProviderOut[];
}

export interface AssessmentCreate {
  text: string;
  confirmed_symptoms?: string[];
  denied_symptoms?: string[];
  patient_lat?: number;
  patient_lng?: number;
  patient_context?: PatientContext;
}

export interface AssessmentFollowUp {
  confirmed_symptoms?: string[];
  denied_symptoms?: string[];
  patient_lat?: number;
  patient_lng?: number;
  patient_context?: PatientContext;
}

export type Language = 'ar' | 'en';

export interface NearbySearchParams {
  latitude: number;
  longitude: number;
  specialty?: string;
  is_emergency?: boolean;
  city?: string;
  provider_type?: string;
  radius_km?: number;
  limit?: number;
  include_live_map?: boolean;
}
