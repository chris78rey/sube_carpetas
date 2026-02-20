@echo off
cd /d G:\codex_projects\paralelo
if not exist ".venv\Scripts\python.exe" (
  echo ERROR: No existe .venv\Scripts\python.exe
  exit /b 1
)
if "%API_BASE_URL%"=="" set "API_BASE_URL=http://127.0.0.1:18080"
".venv\Scripts\python.exe" client\app.py
