@echo off
REM ================================================================
REM  Medical Guide — One-Click Project Startup Script (Windows)
REM  Starts: FastAPI Backend + React Frontend (Streamlit optional)
REM ================================================================

title Medical Guide — Startup

echo.
echo  ============================================================
echo   Medical Guide (Tanta, Egypt) — Graduation Project
echo  ============================================================
echo.

REM -- Change to project root ---
cd /d "%~dp0"

REM -- Check Python ---
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    pause & exit /b 1
)

REM -- Check Node ---
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    pause & exit /b 1
)

echo [1] Starting FastAPI Backend on http://localhost:8000 ...
start "Medical Guide — FastAPI Backend" cmd /k "python -m uvicorn backend.app.main:app --reload --port 8000 --host 0.0.0.0"

timeout /t 3 /nobreak >nul

echo [2] Starting React Frontend on http://localhost:5173 ...
start "Medical Guide — React Frontend" cmd /k "cd frontend && npm run dev"

timeout /t 3 /nobreak >nul

echo.
echo  ============================================================
echo   Services Started!
echo.
echo   React Frontend:   http://localhost:5173
echo   FastAPI Backend:  http://localhost:8000
echo   Swagger UI:       http://localhost:8000/docs
echo.
echo   Demo Accounts (auto-login buttons available on homepage):
echo   Patient: demo_patient@medicalguide.tanta.edu.eg
echo   Doctor:  demo_doctor@medicalguide.tanta.edu.eg
echo  ============================================================
echo.

echo Press any key to also start the legacy Streamlit UI (optional)...
pause >nul

echo [3] Starting Legacy Streamlit UI on http://localhost:8501 ...
start "Medical Guide — Streamlit Legacy" cmd /k "streamlit run app.py"

echo.
echo  All services started. Close individual windows to stop each service.
echo.
pause
