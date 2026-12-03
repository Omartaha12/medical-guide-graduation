# Medical Guide — User Flow Documentation

## System Overview
The Medical Guide is a bilingual (Arabic RTL / English LTR) clinical decision-support prototype for Tanta, Egypt and all of Egypt. It consists of three coordinated services:

| Service | Tech | URL |
|---------|------|-----|
| **React Frontend** | Vite + TypeScript + Tailwind CSS | `http://localhost:5173` |
| **FastAPI Backend** | Python + SQLAlchemy + JWT | `http://localhost:8000` |
| **Streamlit Legacy UI** | Python + Streamlit | `http://localhost:8501` |

---

## Flow 1: Patient Journey

```
Landing Page (/)
    │
    ├── Demo Login (POST /auth/demo/patient)
    │       └──► Patient Dashboard (/patient)
    │
    └── Standard Login / Register
            └──► Patient Dashboard (/patient)
```

### 1.1 Symptom Assessment Wizard

```
Patient Dashboard (/patient)
    │
    ├── [Input] Type symptoms (Arabic / Egyptian dialect / English)
    │       OR click a Quick Test Chip:
    │         • "حموضة شديدة" (GERD — Normal)
    │         • "صداع ودوخة" (Sparse — triggers Follow-Up)
    │         • "ألم الصدر" (Emergency — Red Flag)
    │         • "أزمة نفسية" (Crisis — Safety Interception)
    │         • "بطني بتموتني" (Figurative Idiom — Safe)
    │
    ├── [Optional] Set GPS Location
    │       • "📍 تحديد موقعي الحالي" (Browser Geolocation)
    │       • Quick City Presets: Tanta | Cairo | Alexandria | Mansoura
    │
    └── POST /api/v1/assessments
            │
            ├── status: "safety_alert"
            │       └──► 🆘 Crisis Card + Mental Health Hotline 16328 + Ambulance 123
            │
            ├── status: "emergency_alert"
            │       └──► 🚨 Emergency Red Banner + Call 123 + Nearest Emergency Hospitals (Map)
            │
            ├── status: "more_symptoms_needed"
            │       └──► Follow-Up Question Cards (Yes / No)
            │               • "Yes" → confirmed_symptoms accumulates
            │               • "No"  → denied_symptoms accumulates (never re-asked)
            │               └──► POST /api/v1/assessments/{id}/followup (repeat)
            │                       └──► Eventually reaches "success"
            │
            └── status: "success"
                    ├── Primary Condition Card
                    │     • Disease name (Arabic + English)
                    │     • Urgency Badge (Emergency / Important / Normal)
                    │     • Confidence Badge (High / Medium / Low)
                    │     • Recommended Specialty
                    │     • Medical Description + 4 Precautions
                    ├── Top-3 Differential Diagnosis
                    ├── Confirmed / Denied Symptom Pills
                    ├── Doctor Review (if submitted + reviewed)
                    ├── [Button] POST /assessments/{id}/submit-review
                    └── Nearest Hospitals Map + Provider Cards (sorted by GPS distance)
```

### 1.2 Patient History
```
/patient/history
    └── GET /api/v1/assessments
            └── Chronological list with:
                  • Urgency badge
                  • "✓ Reviewed by Doctor" badge (if reviewed)
                  • "⏳ Awaiting Review" badge (if submitted, not yet reviewed)
                  • Click → opens full assessment details
```

---

## Flow 2: Doctor Portal Journey

```
Landing Page (/)
    └── Demo Doctor Login (POST /auth/demo/doctor)
            └──► Doctor Dashboard (/doctor)
```

### 2.1 Doctor Dashboard
```
/doctor
    ├── GET /api/v1/doctor/stats → KPI Cards:
    │     Total Cases | Pending | Completed | Emergency Count
    │
    ├── Filter by Urgency: All | Emergency | Important | Normal
    ├── Filter by Status:  All | Pending | Reviewed
    │
    └── GET /api/v1/doctor/cases → Case List Cards
            └── Click a case → /doctor/cases/{id}
```

### 2.2 Doctor Case Review Workspace
```
/doctor/cases/{id}
    ├── LEFT PANEL — Patient Presentation:
    │     • Symptom text (raw)
    │     • Confirmed Symptoms (green pills)
    │     • Denied Symptoms (red pills)
    │
    │   AI Decision-Support Box (labeled "NOT a Final Diagnosis"):
    │     • Top-3 AI candidate diseases
    │     • Confidence level & recommended specialty
    │     • AI urgency flag
    │
    └── RIGHT PANEL — Doctor's Clinical Form:
          • Toggle: "Agree with AI" / "Modify Triage"
          • Urgency Override (Emergency / Important / Normal)
          • Specialty Override (dropdown)
          • Clinical Diagnosis Notes (required textarea)
          • Patient Recommendations (required textarea)
          └── POST /api/v1/doctor/cases/{id}/review
                  └──► Review instantly visible in Patient's History (/patient/history)
```

---

## Flow 3: Healthcare Provider Locator

```
/providers (standalone tab, also embedded in Assessment Results)
    │
    ├── Filters: Specialty | Emergency Only
    ├── GPS Location: Browser detect OR Quick City Preset
    │
    ├── GET /api/v1/providers/nearby?latitude=...&longitude=...
    │       └── Haversine-sorted results (nearest first)
    │           OR fallback to full directory GET /api/v1/providers
    │
    ├── Interactive Leaflet Map (OpenStreetMap tiles — zero API key)
    │     • Blue pin: Patient location
    │     • Red pin: Emergency hospitals
    │     • Green pin: Regular clinics
    │
    └── Provider Cards (sorted by distance_km):
          • ✓ Verified Facility badge (is_sample=False)
          • ⚠️ Sample Data badge (is_sample=True) [none currently — all verified]
          • 🚨 Emergency badge
          • Distance in km + estimated drive time
          • Clickable phone number (preserving leading 0)
          • 🗺️ Google Maps Directions button
```

---

## Language & Role Switching

| Action | Behaviour |
|--------|-----------|
| Language Toggle (EN / العربية) | Instant switch — all labels, directions (RTL↔LTR), and content update |
| Switch Demo Role button (navbar) | Calls `POST /auth/demo/{opposite_role}` and navigates to the new role's home |

---

## Safety Architecture

| Trigger | Response |
|---------|----------|
| Self-harm / suicide intent | `safety_alert` → crisis card + 16328 hotline + 123 ambulance |
| Figurative Egyptian idioms | Soft reassurance message (not intercepted as real crisis) |
| Medical emergency keywords | `emergency_alert` → red banner + nearest ERs on map + call 123 |
| Emergency recall | **100%** — 31/31 crisis, 20/20 red-flag emergency |
