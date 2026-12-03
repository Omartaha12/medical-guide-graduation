# Contributing Guidelines — Medical Guide Graduation Project

Welcome to the **Medical Guide** engineering repository! Because this codebase powers clinical triage, medical imaging screening, and pharmacy verification APIs, please follow these branch, privacy, and testing standards strictly.

---

## 1. Branching Workflow (`main` is Protected)

Never push commits directly to `main`. Every feature, bugfix, dataset update, or UI tweak goes through a feature branch and Pull Request:

1. Sync your local `main` branch:
   ```bash
   git checkout main
   git pull origin main
   ```
2. Create a descriptive branch following `feat/<your-name>-<task>` (or `fix/<your-name>-<issue>`):
   ```bash
   git checkout -b feat/omar-pharmacy-polish
   ```
3. Commit small, focused changes with clear messages (`feat:`, `fix:`, `docs:`, `test:`).
4. Push your branch and open a Pull Request to `main`:
   ```bash
   git push -u origin feat/omar-pharmacy-polish
   gh pr create --base main --fill
   ```

---

## 2. Secret Protection & Patient Privacy Rules

Before staging or pushing **any** commit, ensure:
- **NEVER commit `.env` or `backend/.env`** (API keys like `GEMINI_API_KEY` or production `JWT_SECRET_KEY`). Verify anytime with:
  ```bash
  git ls-files backend/.env
  ```
  This must always return **empty** output.
- **NEVER commit SQLite databases (`*.db`, `*.sqlite3`), uploaded images (`backend/uploads/`), `node_modules/`, or `frontend/dist/`.**
- **In-Memory Processing:** All prescription, lab report, and chest X-ray uploads must remain strictly in-memory (`io.BytesIO`) with zero disk persistence.
- **Clinical Honesty:** Never fabricate phone numbers, drug matches, or model accuracy numbers. Preserve `is_sample` / `source` badges honestly across backend schemas and UI cards.

---

## 3. Mandatory Pre-PR Verification Checks

All Pull Requests to `main` must pass **both** backend tests and frontend production compilation locally:

```bash
# 1. Backend API, ML, Security, Radiology & Provider Tests (73 tests)
pytest -v

# 2. Frontend TypeScript Check & Production Bundle Build (0 errors)
cd frontend
npm run build
```

Ensure `git status` is clean of temporary artifacts (`*.log`, `scratch/`) before requesting review.
