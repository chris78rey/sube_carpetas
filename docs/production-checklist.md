# Production Checklist: PyQt (Windows) + FastAPI (Linux)

## 1. Seguridad
- Forzar HTTPS en toda comunicación cliente-servidor.
- Rechazar tráfico HTTP en el borde (redirigir a HTTPS).
- Implementar autenticación del cliente contra API (token firmado o mTLS).
- Aplicar autorización por usuario/equipo para subida y consulta.
- Rotar secretos periódicamente y no hardcodear credenciales.

## 2. Backend Linux
- Ejecutar FastAPI detrás de reverse proxy (`nginx` o `traefik`).
- Correr API con proceso administrado (`systemd` o contenedor con restart policy).
- Definir `APP_HOST`, `APP_PORT`, `BASE_STORAGE_DIR`, `DB_*`, `REDIS_*` por entorno.
- Separar ambientes `dev`, `staging`, `production`.

## 3. Persistencia y Cola
- Usar PostgreSQL en producción (no SQLite para carga concurrente alta).
- Usar Redis/RabbitMQ como broker de cola para trabajos asíncronos.
- Configurar reintentos controlados y backoff exponencial.
- Garantizar idempotencia por hash de archivo.

## 4. Reglas de Negocio Críticas
- Solo subir si carpeta destino ya existe en `BASE_STORAGE_DIR`.
- Si carpeta destino no existe: devolver error y no crearla.
- Mantener detección de firma digital antes de optimizar.
- Optimizar solo si PDF no firmado y tamaño > `SIZE_THRESHOLD_BYTES`.
- Si Ghostscript falla: conservar original y registrar mensaje explícito.

## 5. Observabilidad y Auditoría
- Guardar auditoría por archivo: `source_hostname`, `source_ip_reported`, `source_ip_real`, estado, mensaje.
- Emitir logs estructurados (JSON) en API y workers.
- Monitorear: tasa de subida, errores, latencia, tamaño cola, tiempo por archivo.
- Configurar alertas por caída de API, cola bloqueada y error masivo.

## 6. Cliente Windows (PyQt)
- Empaquetar con PyInstaller y firmar ejecutable.
- Validar conectividad API antes de subir.
- Mostrar mensajes por carpeta: `OK` / `ERROR` + resumen final.
- Mantener reintentos de red acotados con timeout definido.

## 7. Operación
- Definir backups automáticos de PostgreSQL y prueba de restore.
- Definir retención y limpieza de temporales.
- Documentar runbook de incidentes (API caída, broker caído, DB saturada).
- Ejecutar pruebas de carga antes de producción.

## 8. Verificación de Salida a Producción
- Prueba E2E con carpetas reales y concurrencia objetivo.
- Confirmar trazabilidad completa en auditoría.
- Confirmar política de carpeta destino existente.
- Confirmar TLS y autenticación funcionando.
- Confirmar rollback operativo documentado y probado.
