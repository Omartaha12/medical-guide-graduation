// ============================================================
// Medical Guide — Object-Oriented API Client Architecture
// Strictly Enforces OOP Principles (Encapsulation, Inheritance)
// ============================================================

import type {
  Token, UserOut, AssessmentCreate, AssessmentFollowUp, AssessmentOut,
  HealthcareProviderOut, HealthcareProviderCreate, HealthcareProviderUpdate,
  ProviderSuggestionDTO, SpecialtyOut, SpecialtyCreate, SpecialtyUpdate,
  SymptomConditionOut, SymptomConditionCreate, SymptomConditionUpdate,
  AdminDashboardStats, ImageUploadResponse, ImageAnalysisOut,
  NearbySearchParams, SiteSettingOut, SiteSettingUpdate
} from '../types';

export class ApiClient {
  protected baseUrl: string;

  constructor(baseUrl: string = 'http://localhost:8000/api/v1') {
    this.baseUrl = baseUrl;
  }

  protected getToken(): string | null {
    return localStorage.getItem('mg_token');
  }

  protected getLang(): 'ar' | 'en' {
    return (localStorage.getItem('mg_lang') as 'ar' | 'en') || 'ar';
  }

  protected getAuthHeaders(isJson: boolean = true): HeadersInit {
    const token = this.getToken();
    const headers: Record<string, string> = {
      'Accept-Language': this.getLang()
    };
    if (isJson) {
      headers['Content-Type'] = 'application/json';
    }
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
  }

  protected async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const url = `${this.baseUrl}${path}`;
    const res = await fetch(url, options);

    if (!res.ok) {
      let msg = `HTTP ${res.status}`;
      try {
        const err = await res.json();
        msg = err.detail || err.message || msg;
      } catch { /* noop */ }
      throw new Error(msg);
    }

    if (res.status === 204) {
      return null as T;
    }

    return res.json() as Promise<T>;
  }
}

// ── Auth Service (Inherits ApiClient) ──────────────────────────────────────────
export class AuthService extends ApiClient {
  async loginDemo(role: 'patient' | 'admin'): Promise<Token> {
    return this.request<Token>(`/auth/demo/${role}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    });
  }

  async login(email: string, password: string): Promise<Token> {
    return this.request<Token>('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
  }

  async register(data: { full_name: string; email: string; password: string }): Promise<Token> {
    return this.request<Token>('/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...data, role: 'patient' })
    });
  }

  async getProfile(): Promise<UserOut> {
    return this.request<UserOut>('/auth/me', {
      headers: this.getAuthHeaders()
    });
  }
}

// ── Assessment Service (Inherits ApiClient) ────────────────────────────────────
export class ClinicalAssessmentService extends ApiClient {
  async createAssessment(data: AssessmentCreate): Promise<AssessmentOut> {
    return this.request<AssessmentOut>('/assessments', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async submitFollowUp(id: number, data: AssessmentFollowUp): Promise<AssessmentOut> {
    return this.request<AssessmentOut>(`/assessments/${id}/followup`, {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async getAssessments(): Promise<AssessmentOut[]> {
    return this.request<AssessmentOut[]>('/assessments', {
      headers: this.getAuthHeaders()
    });
  }

  async getAssessment(id: number): Promise<AssessmentOut> {
    return this.request<AssessmentOut>(`/assessments/${id}`, {
      headers: this.getAuthHeaders()
    });
  }
}

// ── Provider Suggestion Service (Inherits ApiClient) ──────────────────────────
export class ProviderSuggestionService extends ApiClient {
  async getSuggestions(params: {
    lat: number;
    lng: number;
    specialty?: string;
    is_emergency?: boolean;
    city?: string;
    provider_type?: string;
    limit?: number;
  }): Promise<ProviderSuggestionDTO[]> {
    const qs = new URLSearchParams({
      lat: String(params.lat),
      lng: String(params.lng),
      ...(params.specialty ? { specialty: params.specialty } : {}),
      ...(params.is_emergency !== undefined ? { is_emergency: String(params.is_emergency) } : {}),
      ...(params.city ? { city: params.city } : {}),
      ...(params.provider_type ? { provider_type: params.provider_type } : {}),
      limit: String(params.limit ?? 5)
    });
    return this.request<ProviderSuggestionDTO[]>(`/providers/suggest?${qs}`, {
      headers: this.getAuthHeaders()
    });
  }

  async getNearbyProviders(params: NearbySearchParams): Promise<HealthcareProviderOut[]> {
    const qs = new URLSearchParams({
      lat: String(params.latitude),
      lng: String(params.longitude),
      ...(params.specialty ? { specialty: params.specialty } : {}),
      ...(params.is_emergency !== undefined ? { is_emergency: String(params.is_emergency) } : {}),
      ...(params.city ? { city: params.city } : {}),
      ...(params.provider_type ? { provider_type: params.provider_type } : {}),
      radius_km: String(params.radius_km ?? 50),
      limit: String(params.limit ?? 10),
      include_live_map: String(params.include_live_map ?? true)
    });
    return this.request<HealthcareProviderOut[]>(`/providers/nearby?${qs}`, {
      headers: this.getAuthHeaders()
    });
  }

  async getAllProviders(params?: {
    specialty?: string;
    is_emergency?: boolean;
    city?: string;
    provider_type?: string;
    search?: string;
  }): Promise<HealthcareProviderOut[]> {
    const qs = new URLSearchParams({
      ...(params?.specialty ? { specialty: params.specialty } : {}),
      ...(params?.is_emergency !== undefined ? { is_emergency: String(params.is_emergency) } : {}),
      ...(params?.city ? { city: params.city } : {}),
      ...(params?.provider_type ? { provider_type: params.provider_type } : {}),
      ...(params?.search ? { search: params.search } : {})
    });
    return this.request<HealthcareProviderOut[]>(`/providers?${qs}`, {
      headers: this.getAuthHeaders()
    });
  }
}

// ── Admin Management Service (Inherits ApiClient) ─────────────────────────────
export class AdminService extends ApiClient {
  async getStats(): Promise<AdminDashboardStats> {
    return this.request<AdminDashboardStats>('/admin/stats', {
      headers: this.getAuthHeaders()
    });
  }

  // Provider CRUD
  async listProviders(skip: number = 0, limit: number = 100): Promise<HealthcareProviderOut[]> {
    return this.request<HealthcareProviderOut[]>(`/admin/providers?skip=${skip}&limit=${limit}`, {
      headers: this.getAuthHeaders()
    });
  }

  async createProvider(data: HealthcareProviderCreate): Promise<HealthcareProviderOut> {
    return this.request<HealthcareProviderOut>('/admin/providers', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async updateProvider(id: number, data: HealthcareProviderUpdate): Promise<HealthcareProviderOut> {
    return this.request<HealthcareProviderOut>(`/admin/providers/${id}`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async deleteProvider(id: number): Promise<void> {
    return this.request<void>(`/admin/providers/${id}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
  }

  // Specialty CRUD
  async listSpecialties(): Promise<SpecialtyOut[]> {
    return this.request<SpecialtyOut[]>('/admin/specialties', {
      headers: this.getAuthHeaders()
    });
  }

  async createSpecialty(data: SpecialtyCreate): Promise<SpecialtyOut> {
    return this.request<SpecialtyOut>('/admin/specialties', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async updateSpecialty(id: number, data: SpecialtyUpdate): Promise<SpecialtyOut> {
    return this.request<SpecialtyOut>(`/admin/specialties/${id}`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async deleteSpecialty(id: number): Promise<void> {
    return this.request<void>(`/admin/specialties/${id}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
  }

  // Symptom/Condition CRUD
  async listSymptoms(): Promise<SymptomConditionOut[]> {
    return this.request<SymptomConditionOut[]>('/admin/symptoms', {
      headers: this.getAuthHeaders()
    });
  }

  async createSymptom(data: SymptomConditionCreate): Promise<SymptomConditionOut> {
    return this.request<SymptomConditionOut>('/admin/symptoms', {
      method: 'POST',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async updateSymptom(id: number, data: SymptomConditionUpdate): Promise<SymptomConditionOut> {
    return this.request<SymptomConditionOut>(`/admin/symptoms/${id}`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }

  async deleteSymptom(id: number): Promise<void> {
    return this.request<void>(`/admin/symptoms/${id}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
  }

  // System Records Management
  async listAssessments(): Promise<AssessmentOut[]> {
    return this.request<AssessmentOut[]>('/admin/assessments', {
      headers: this.getAuthHeaders()
    });
  }

  async deleteAssessment(id: number): Promise<void> {
    return this.request<void>(`/admin/assessments/${id}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
  }

  async listUsers(): Promise<UserOut[]> {
    return this.request<UserOut[]>('/admin/users', {
      headers: this.getAuthHeaders()
    });
  }

  async deleteUser(id: number): Promise<void> {
    return this.request<void>(`/admin/users/${id}`, {
      method: 'DELETE',
      headers: this.getAuthHeaders()
    });
  }

  // Site Settings Management
  async listSettings(): Promise<SiteSettingOut[]> {
    return this.request<SiteSettingOut[]>('/admin/settings');
  }

  async updateSetting(key: string, data: SiteSettingUpdate): Promise<SiteSettingOut> {
    return this.request<SiteSettingOut>(`/admin/settings/${encodeURIComponent(key)}`, {
      method: 'PUT',
      headers: this.getAuthHeaders(),
      body: JSON.stringify(data)
    });
  }
}

// ── Image Upload & Analysis Service (Inherits ApiClient) ──────────────────────
export class ImageUploadService extends ApiClient {
  async analyzeImage(file: File): Promise<ImageUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const token = this.getToken();
    const headers: Record<string, string> = {
      'Accept-Language': this.getLang()
    };
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const res = await fetch(`${this.baseUrl}/images/analyze`, {
      method: 'POST',
      headers,
      body: formData
    });

    if (!res.ok) {
      let msg = `HTTP ${res.status}`;
      try {
        const err = await res.json();
        msg = err.detail || err.message || msg;
      } catch { /* noop */ }
      throw new Error(msg);
    }
    return res.json() as Promise<ImageUploadResponse>;
  }

  getSampleImageUrl(sampleType: string): string {
    return `${this.baseUrl}/images/samples/${encodeURIComponent(sampleType)}`;
  }

  async analyzeSampleImage(sampleType: string): Promise<ImageUploadResponse> {
    return this.request<ImageUploadResponse>(`/images/analyze-sample/${encodeURIComponent(sampleType)}`, {
      method: 'POST',
      headers: this.getAuthHeaders()
    });
  }

  async getAnalysis(id: number): Promise<ImageAnalysisOut> {
    return this.request<ImageAnalysisOut>(`/images/${id}`, {
      headers: this.getAuthHeaders()
    });
  }

  async listAnalyses(): Promise<ImageAnalysisOut[]> {
    return this.request<ImageAnalysisOut[]>('/images', {
      headers: this.getAuthHeaders()
    });
  }
}

// ── Singletons & Backward Compatibility Exports ───────────────────────────────
export const authService = new AuthService();
export const assessmentService = new ClinicalAssessmentService();
export const providerService = new ProviderSuggestionService();
export const adminService = new AdminService();
export const imageService = new ImageUploadService();

// Functional Facade Wrappers (matching original API interface)
export const loginDemo = (role: 'patient' | 'admin') => authService.loginDemo(role);
export const login = (email: string, pass: string) => authService.login(email, pass);
export const register = (data: { full_name: string; email: string; password: string }) => authService.register(data);

export const createAssessment = (data: AssessmentCreate) => assessmentService.createAssessment(data);
export const submitFollowUp = (id: number, data: AssessmentFollowUp) => assessmentService.submitFollowUp(id, data);
export const getAssessments = () => assessmentService.getAssessments();
export const getAssessment = (id: number) => assessmentService.getAssessment(id);

export const getNearbyProviders = (params: NearbySearchParams) => providerService.getNearbyProviders(params);
export const getAllProviders = (params?: { specialty?: string; is_emergency?: boolean; city?: string; provider_type?: string; search?: string }) =>
  providerService.getAllProviders(params);
export const getSiteSettings = () => adminService.listSettings();

export const checkHealth = async () => {
  const client = new ApiClient();
  const res = await fetch('http://localhost:8000/api/v1/health');
  return res.json();
};
