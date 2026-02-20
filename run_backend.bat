@echo off
cd /d G:\codex_projects\paralelo
if not exist ".venv\Scripts\python.exe" (
  echo ERROR: No existe .venv\Scripts\python.exe
  exit /b 1
)
set "BASE_STORAGE_DIR=G:\codex_projects\paralelo\storage"
set "APP_HOST=127.0.0.1"
if "%APP_PORT%"=="" (
  set "APP_PORT="
  for /l %%P in (18080,1,18090) do (
    netstat -ano | findstr /R /C:":%%P .*LISTENING" >nul
    if errorlevel 1 (
      set "APP_PORT=%%P"
      goto :port_found
    )
  )
  :port_found
  if "%APP_PORT%"=="" (
    echo ERROR: No hay puertos libres en el rango 18080-18090.
    exit /b 1
  )
)
echo Backend en http://%APP_HOST%:%APP_PORT%
".venv\Scripts\python.exe" -m uvicorn server.app.main:app --host %APP_HOST% --port %APP_PORT%
