#!/usr/bin/env python3
"""
Medical Guide — Cross-Platform Startup Script
Starts FastAPI backend + React frontend (and optionally Streamlit)
Usage: python run_project.py [--streamlit]
"""
import subprocess
import sys
import os
import time
import argparse
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))

def run_service(name, cmd, cwd=None):
    """Start a service in a new subprocess."""
    kwargs = dict(
        cwd=cwd or ROOT,
        shell=True,
    )
    if sys.platform == 'win32':
        kwargs['creationflags'] = subprocess.CREATE_NEW_CONSOLE
    print(f"  [▶] Starting {name}...")
    return subprocess.Popen(cmd, **kwargs)

def main():
    parser = argparse.ArgumentParser(description='Medical Guide Project Launcher')
    parser.add_argument('--streamlit', action='store_true', help='Also start legacy Streamlit UI')
    parser.add_argument('--no-browser', action='store_true', help='Do not open browser automatically')
    args = parser.parse_args()

    print()
    print('=' * 60)
    print('  Medical Guide (Tanta, Egypt) — Graduation Project')
    print('=' * 60)
    print()

    procs = []

    # 1. FastAPI Backend
    procs.append(run_service(
        'FastAPI Backend (port 8000)',
        'python -m uvicorn backend.app.main:app --reload --port 8000 --host 0.0.0.0',
    ))
    time.sleep(2)

    # 2. React Frontend
    procs.append(run_service(
        'React Frontend (port 5173)',
        'npm run dev',
        cwd=os.path.join(ROOT, 'frontend'),
    ))
    time.sleep(2)

    # 3. Streamlit (optional)
    if args.streamlit:
        procs.append(run_service(
            'Streamlit Legacy UI (port 8501)',
            'streamlit run app.py',
        ))
        time.sleep(1)

    print()
    print('=' * 60)
    print('  All services started!')
    print()
    print('  React Frontend:   http://localhost:5173')
    print('  FastAPI Backend:  http://localhost:8000')
    print('  Swagger UI:       http://localhost:8000/docs')
    if args.streamlit:
        print('  Streamlit Legacy: http://localhost:8501')
    print()
    print('  Demo Credentials (use 1-click Demo buttons on homepage):')
    print('  Patient: demo_patient@medicalguide.tanta.edu.eg')
    print('  Doctor:  demo_doctor@medicalguide.tanta.edu.eg')
    print('=' * 60)
    print()

    if not args.no_browser:
        time.sleep(3)
        webbrowser.open('http://localhost:5173')

    print('Press Ctrl+C to stop all services.')
    try:
        for p in procs:
            p.wait()
    except KeyboardInterrupt:
        print('\nStopping all services...')
        for p in procs:
            p.terminate()
        print('Done.')

if __name__ == '__main__':
    main()
