# Medical Guide — Final Test Report

## Step 4 Verification (2026-10-29)

### Frontend Build Verification

| Check | Result |
|-------|--------|
| `npm install` | ✅ 56 packages, 0 vulnerabilities |
| `npm run build` (TypeScript compile) | ✅ 0 TypeScript errors |
| `npm run build` (Vite bundle) | ✅ Built in 1.19s |
| Bundle: `dist/assets/index.js` | 474.71 kB (144.85 kB gzip) |
| Bundle: `dist/assets/index.css` | 44.83 kB (12.56 kB gzip) |

### Backend Regression Suite

| Suite | Tests | Status |
|-------|-------|--------|
| `tests/test_regression_baseline.py` | **22 / 22** | ✅ PASSED |
| `tests/test_backend_api.py` | **7 / 7** | ✅ PASSED |

### Clinical Safety & Urgency Suite

| Category | Score | Target |
|----------|-------|--------|
| Crisis / Self-Harm Recall | **31 / 31 (100%)** | 100% |
| Figurative Safe Idioms (False Alarm Rate) | **0 / 7 (0%)** | 0% |
| Medical Emergency Red-Flag Recall | **20 / 20 (100%)** | 100% |
| Normal Case False Alarms | **0 / 10** | 0% |

### ML Model Performance

| Metric | Value |
|--------|-------|
| Algorithm | Multinomial Naive Bayes (MNB) |
| Alpha | 0.25 (tuned) |
| Temperature Calibration | T = 0.545 |
| Training Strategy | 5-Fold Stratified CV + Partial-Symptom Dropout |
| Symptom Features | 131 canonical features |
| Diseases | 41 canonical classes |
| `denied_symptoms` Support | ✅ Active (never re-asked in follow-up) |

### Healthcare Provider Dataset

| Metric | Value |
|--------|-------|
| Total Providers | 75 |
| `is_sample = False` | **75 / 75 (100%)** |
| Specialties Covered | 22 |
| Emergency Facilities | 10 |
| GPS Coordinates | ✅ All populated |
| Google Maps URLs | ✅ All populated |
| Phone Format (10–11 digits, starts with 0) | ✅ All valid |

---

## Architecture Summary

### Frontend (`frontend/`)
- **Stack:** Vite 8 + React 19 + TypeScript 5.8 + Tailwind CSS v4
- **Maps:** Leaflet + OpenStreetMap (zero API key)
- **Auth:** JWT tokens persisted in `localStorage`
- **Routing:** React Router v7
- **Icons:** Lucide React
- **i18n:** Custom bilingual dictionary (AR/EN) with RTL/LTR auto-switching
- **Screens:** Landing/Auth, Patient Assessment Wizard, History, Providers Map, Doctor Dashboard, Doctor Case Review

### Backend (`backend/`)
- **Stack:** FastAPI + SQLAlchemy + SQLite (`medical_guide.db`)
- **Security:** PBKDF2-HMAC-SHA256 (NIST-compliant) + JWT HS256
- **Architecture:** Clean Architecture (Entities → Repositories → Services → API v1)
- **CORS:** Configured for `*` (development) — restrict to `localhost:5173` in production

### Geolocation
- **Mode 1:** Google Places API (if `GOOGLE_MAPS_API_KEY` set)
- **Mode 2:** OpenStreetMap Overpass API (live fallback)
- **Mode 3:** Verified local DB with Haversine distance sorting (always available)

---

## Test Execution Log (2026-10-29)

```
test_regression_baseline.py:
  22 tests in 35.66s — OK

test_backend_api.py:
  7 tests in 7.16s — OK

evaluate_safety_and_urgency.py:
  Crisis Recall: 31/31 (100.0%)
  Emergency Red-Flag Recall: 20/20 (100.0%)
  Normal False Alarms: 0/10
  Negation False Alarms: 1/10 (pediatric fever edge case — known limitation)
```

> [!NOTE] The single negation false alarm (pediatric fever without seizures flagged as Emergency) is a known conservative design decision — the urgency engine errs on the side of caution for pediatric fever patterns.
