Param(
  [string]$PythonExe = ".\.venv\Scripts\python.exe",
  [string]$OutputDir = "dist\portable-client"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $PythonExe)) {
  throw "No existe Python del entorno virtual: $PythonExe"
}

Write-Output "Verificando PyInstaller..."
$pyiCheck = & $PythonExe -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('PyInstaller') else 1)"
if ($LASTEXITCODE -ne 0) {
  Write-Output "Instalando dependencias de build..."
  & $PythonExe -m pip install pyinstaller==6.11.1
  if ($LASTEXITCODE -ne 0) {
    throw "No se pudo instalar PyInstaller."
  }
} else {
  Write-Output "PyInstaller ya disponible, se omite instalacion."
}

Write-Output "Limpiando salida previa..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

Write-Output "Compilando cliente portable..."
& $PythonExe -m PyInstaller `
  --noconfirm `
  --clean `
  --windowed `
  --onedir `
  --name "ParaleloUploader" `
  --add-data "client\config.portable.example.json;." `
  client\app.py

if (-not (Test-Path "dist\ParaleloUploader")) {
  throw "No se generó dist\ParaleloUploader"
}

Write-Output "Preparando carpeta portable..."
if (Test-Path $OutputDir) { Remove-Item -Recurse -Force $OutputDir }
New-Item -ItemType Directory -Path $OutputDir | Out-Null
Copy-Item -Recurse -Force "dist\ParaleloUploader\*" $OutputDir
Copy-Item -Force "client\config.portable.example.json" (Join-Path $OutputDir "config.json")

@"
@echo off
cd /d %~dp0
start "" "ParaleloUploader.exe"
"@ | Set-Content -Encoding ASCII (Join-Path $OutputDir "run_portable.bat")

Write-Output "Portable generado en: $OutputDir"
