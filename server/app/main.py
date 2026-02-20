from typing import List

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel
from ipaddress import ip_address

from .config import settings
from .db import init_db, latest_record_by_path
from .schemas import UploadResponse
from .service import normalize_relative_path, process_upload_batch

app = FastAPI(title="PDF Parallel Upload Service", version="1.0.0")


class ManifestItem(BaseModel):
    relative_path: str
    filename: str
    sha256: str


class ManifestRequest(BaseModel):
    folder_name: str
    items: List[ManifestItem]


@app.on_event("startup")
def startup() -> None:
    settings.base_storage.mkdir(parents=True, exist_ok=True)
    init_db(settings.db_path)


def enforce_access(request: Request) -> None:
    if not settings.allow_insecure_http:
        proto = request.headers.get("x-forwarded-proto", request.url.scheme)
        if proto != "https":
            raise HTTPException(status_code=400, detail="HTTPS requerido por configuracion.")

    if settings.client_api_token:
        provided = request.headers.get("x-client-token", "").strip()
        if not provided or provided != settings.client_api_token:
            raise HTTPException(status_code=401, detail="Token de cliente invalido.")

    if settings.allowed_client_networks:
        client_ip = request.client.host if request.client else ""
        if not client_ip:
            raise HTTPException(status_code=403, detail="No se pudo determinar IP cliente.")
        try:
            current = ip_address(client_ip)
        except ValueError:
            raise HTTPException(status_code=403, detail="IP cliente invalida.")
        if not any(current in net for net in settings.allowed_client_networks):
            raise HTTPException(status_code=403, detail="IP cliente no permitida.")


@app.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "storage": str(settings.base_storage),
        "db_path": str(settings.db_path),
        "max_workers": settings.max_workers,
        "size_threshold_bytes": settings.size_threshold_bytes,
        "allow_insecure_http": settings.allow_insecure_http,
        "token_required": bool(settings.client_api_token),
        "allowed_client_networks": [str(net) for net in settings.allowed_client_networks],
    }


@app.post("/api/v1/compare-manifest")
def compare_manifest(request: Request, payload: ManifestRequest) -> dict:
    enforce_access(request)
    existing = []
    modified = []
    new = []
    for item in payload.items:
        rel = normalize_relative_path(item.relative_path)
        row = latest_record_by_path(settings.db_path, payload.folder_name, rel, item.filename)
        if not row:
            new.append({"relative_path": rel, "filename": item.filename})
            continue
        if row["sha256"] == item.sha256:
            existing.append({"relative_path": rel, "filename": item.filename})
        else:
            modified.append({"relative_path": rel, "filename": item.filename})
    return {
        "folder_name": payload.folder_name,
        "new_count": len(new),
        "modified_count": len(modified),
        "existing_count": len(existing),
        "new": new,
        "modified": modified,
        "existing": existing,
    }


@app.post("/api/v1/upload-folder", response_model=UploadResponse)
def upload_folder(
    request: Request,
    folder_name: str = Form(...),
    replace_existing: bool = Form(False),
    source_ip_reported: str = Form(""),
    source_hostname: str = Form(""),
    relative_paths: List[str] = Form(...),
    files: List[UploadFile] = File(...),
) -> UploadResponse:
    enforce_access(request)
    try:
        target_folder, results = process_upload_batch(
            folder_name=folder_name,
            files=files,
            relative_paths=relative_paths,
            replace_existing=replace_existing,
            source_ip_reported=source_ip_reported,
            source_hostname=source_hostname,
            source_ip_real=(request.client.host if request.client else ""),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Error interno al procesar carga: {0}".format(exc))
    return UploadResponse(
        folder_name=folder_name,
        target_folder=target_folder,
        replace_existing=replace_existing,
        results=results,
    )
