import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Dict, List, Tuple

from fastapi import UploadFile

from . import db
from .config import settings
from .pdf_utils import is_pdf_signed, optimize_pdf_with_ghostscript, sha256_bytes


def resolve_target_folder(base_storage: Path, folder_name: str) -> Path:
    folder_name = folder_name.strip()
    if not folder_name:
        raise ValueError("folder_name es obligatorio.")

    matches = [p for p in base_storage.rglob("*") if p.is_dir() and p.name == folder_name]
    if matches:
        matches.sort(key=lambda p: len(str(p)))
        return matches[0]

    raise ValueError(
        "No existe carpeta destino con nombre '{0}' dentro de BASE_STORAGE_DIR.".format(folder_name)
    )


def normalize_relative_path(relative_path: str) -> str:
    clean = relative_path.replace("\\", "/").strip("/")
    parts = [p for p in clean.split("/") if p and p not in {".", ".."}]
    return "/".join(parts)


def build_destination(target_folder: Path, relative_path: str, filename: str) -> Path:
    rel = normalize_relative_path(relative_path)
    dest_dir = target_folder / rel if rel else target_folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    return dest_dir / filename


def version_existing_file(path: Path) -> None:
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    backup = path.with_suffix(path.suffix + ".bak." + stamp)
    path.replace(backup)


def process_file(
    *,
    folder_name: str,
    target_folder: Path,
    upload_file: UploadFile,
    relative_path: str,
    replace_existing: bool,
    source_ip_reported: str,
    source_hostname: str,
    source_ip_real: str,
) -> Dict[str, Any]:
    filename = os.path.basename(upload_file.filename or "")
    if not filename.lower().endswith(".pdf"):
        return {
            "filename": filename,
            "relative_path": normalize_relative_path(relative_path),
            "sha256": "",
            "status": "ignored",
            "optimized": False,
            "was_signed": False,
            "message": "Archivo ignorado: no es PDF.",
            "target_path": "",
        }

    raw = upload_file.file.read()
    if not raw:
        return {
            "filename": filename,
            "relative_path": normalize_relative_path(relative_path),
            "sha256": "",
            "status": "error",
            "optimized": False,
            "was_signed": False,
            "message": "Archivo vacio.",
            "target_path": "",
        }

    file_hash = sha256_bytes(raw)
    rel = normalize_relative_path(relative_path)
    destination = build_destination(target_folder, rel, filename)
    previous = db.latest_record_by_path(settings.db_path, folder_name, rel, filename)
    if previous and previous["sha256"] == file_hash and destination.exists():
        return {
            "filename": filename,
            "relative_path": rel,
            "sha256": file_hash,
            "status": "skipped",
            "optimized": False,
            "was_signed": bool(previous["was_signed"]),
            "message": "Sin cambios (hash igual y archivo ya presente en destino).",
            "target_path": str(destination),
        }
    if destination.exists() and not replace_existing:
        return {
            "filename": filename,
            "relative_path": rel,
            "sha256": file_hash,
            "status": "conflict",
            "optimized": False,
            "was_signed": False,
            "message": "Existe archivo y replace_existing=false.",
            "target_path": str(destination),
        }
    if destination.exists() and replace_existing:
        version_existing_file(destination)

    signed = is_pdf_signed(raw)
    optimized = False
    message = "Copiado sin optimizar."

    with NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp_path = Path(tmp.name)
        tmp.write(raw)

    try:
        if (not signed) and len(raw) > settings.size_threshold_bytes:
            optimized, message = optimize_pdf_with_ghostscript(tmp_path, destination)
            if not optimized and not destination.exists():
                destination.write_bytes(raw)
        else:
            destination.write_bytes(raw)
            if signed:
                message = "PDF firmado; no se optimiza."
            else:
                message = "PDF menor o igual al umbral; no se optimiza."
    finally:
        try:
            tmp_path.unlink()
        except OSError:
            pass

    status = "optimized" if optimized else "stored"
    audit_payload = {
        "created_at": datetime.utcnow().isoformat() + "Z",
        "folder_name": folder_name,
        "relative_path": rel,
        "filename": filename,
        "sha256": file_hash,
        "size_bytes": len(raw),
        "was_signed": 1 if signed else 0,
        "optimized": 1 if optimized else 0,
        "status": status,
        "message": message,
        "source_ip_reported": source_ip_reported,
        "source_hostname": source_hostname,
        "source_ip_real": source_ip_real,
    }
    db.insert_audit(settings.db_path, audit_payload)

    return {
        "filename": filename,
        "relative_path": rel,
        "sha256": file_hash,
        "status": status,
        "optimized": optimized,
        "was_signed": signed,
        "message": message,
        "target_path": str(destination),
    }


def process_upload_batch(
    *,
    folder_name: str,
    files: List[UploadFile],
    relative_paths: List[str],
    replace_existing: bool,
    source_ip_reported: str,
    source_hostname: str,
    source_ip_real: str,
) -> Tuple[str, List[Dict[str, Any]]]:
    if len(files) != len(relative_paths):
        raise ValueError("files y relative_paths deben tener la misma cantidad.")
    if not files:
        raise ValueError("Debe enviarse al menos un archivo.")

    settings.base_storage.mkdir(parents=True, exist_ok=True)
    target_folder = resolve_target_folder(settings.base_storage, folder_name)

    results: List[Dict[str, Any]] = []
    workers = max(1, settings.max_workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        for index, upload_file in enumerate(files):
            rel = relative_paths[index]
            futures.append(
                pool.submit(
                    process_file,
                    folder_name=folder_name,
                    target_folder=target_folder,
                    upload_file=upload_file,
                    relative_path=rel,
                    replace_existing=replace_existing,
                    source_ip_reported=source_ip_reported,
                    source_hostname=source_hostname,
                    source_ip_real=source_ip_real,
                )
            )
        for future in as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda item: (item["relative_path"], item["filename"]))
    return str(target_folder), results
