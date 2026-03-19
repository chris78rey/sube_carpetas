# Paralelo PDF Transfer

Implementacion base del flujo definido en `inst.md`:

- Cliente Windows con interfaz grafica (PyQt) para enviar carpetas de PDFs.
- API en Linux (FastAPI) para recibir lotes y enrutar por nombre de carpeta.
- Procesamiento paralelo por archivo en servidor.
- Regla de optimizacion: solo PDF no firmado y mayor a 60KB.
- Trazabilidad por archivo: hash, estado, IP reportada, hostname e IP real.
- Deteccion incremental por hash para reenvios de carpeta.

## Estructura

- `server/app/main.py`: API FastAPI.
- `server/app/service.py`: logica de procesamiento.
- `server/app/pdf_utils.py`: firma PDF, hash y Ghostscript.
- `server/app/db.py`: SQLite para auditoria.
- `client/app.py`: GUI de carga y comparacion.

## Ejecutar servidor

1. Instalar dependencias:
```bash
python -m pip install -r server/requirements.txt
```

2. Variables opcionales:
```bash
set BASE_STORAGE_DIR=./storage
set DB_PATH=./storage/audit.db
set MAX_WORKERS=4
set SIZE_THRESHOLD_BYTES=61440
set ALLOW_INSECURE_HTTP=true
set CLIENT_API_TOKEN=mi_token_interno
set ALLOWED_CLIENT_NETWORKS=192.168.1.0/24,10.0.0.0/24
```

Notas:
- `ALLOW_INSECURE_HTTP=true` permite HTTP interno sin TLS.
- Si `CLIENT_API_TOKEN` esta definido en servidor, el cliente debe enviar el mismo valor en header `x-client-token`.
- `ALLOWED_CLIENT_NETWORKS` filtra por IP/subred de origen.

3. Iniciar API:
```bash
python -m uvicorn server.app.main:app --host 0.0.0.0 --port 18080
```

Notas de puertos:
- `run_backend.bat` elige automaticamente el primer puerto libre en `18080-18090`.
- Puedes forzar puerto con `set APP_PORT=18088` antes de iniciar.

## Ejecutar cliente

1. Instalar dependencias:
```bash
python -m pip install -r client/requirements.txt
```

2. Iniciar GUI:
```bash
set CLIENT_API_TOKEN=mi_token_interno
set API_BASE_URL=http://127.0.0.1:18080
python client/app.py
```

## Cliente portable (Windows)

Generar paquete portable:
```bash
powershell -ExecutionPolicy Bypass -File scripts/build_portable_client.ps1
```

Salida:
- `dist/portable-client/ParaleloUploader.exe`
- `dist/portable-client/config.json`
- `dist/portable-client/run_portable.bat`

Configurar servidor/token sin recompilar:
- Editar `dist/portable-client/config.json`
```json
{
  "api_base_url": "http://127.0.0.1:18080",
  "client_api_token": ""
}
```

## Flujo recomendado

1. Seleccionar carpeta en cliente.
2. Ejecutar `Comparar` para ver nuevos/modificados/existentes.
3. Activar `Reemplazar existentes` si se confirma sobreescritura versionada.
4. Ejecutar `Enviar`.

## API relevante

- `GET /health`
- `POST /api/v1/compare-manifest`
- `POST /api/v1/upload-folder` (multipart con `files` + `relative_paths`)

## Ramas del repositorio

| Rama | Descripción |
|------|-------------|
| `master` | Rama principal con el código base estable. |

Para listar todas las ramas actuales:
```bash
git branch -a
```

## Última actualización

| Campo | Valor |
|-------|-------|
| Fecha | 19 de marzo de 2026 |
| Día   | Jueves |
| Hora  | 13:05 UTC |
| Commit | `21b7e9c` — docs: add repository branches section to README.md |

Para consultar siempre la última edición del repositorio:
```bash
git log -1 --format="Commit: %h%nFecha: %ad%nMensaje: %s" --date=format:"%A %d de %B de %Y, %H:%M UTC"
```
