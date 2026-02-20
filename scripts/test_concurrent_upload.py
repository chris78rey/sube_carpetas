from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import socket
import sys

import requests


API_URL = "http://127.0.0.1:8000"


def upload_folder(folder: Path) -> dict:
    pdf_files = sorted([p for p in folder.rglob("*.pdf") if p.is_file()])
    if not pdf_files:
        raise ValueError("No hay PDFs en {0}".format(folder))

    data = [
        ("folder_name", folder.name),
        ("replace_existing", "false"),
        ("source_ip_reported", safe_ip()),
        ("source_hostname", socket.gethostname()),
    ]
    multipart = []
    handles = []
    try:
        for path in pdf_files:
            rel = str(path.parent.relative_to(folder.parent)).replace("\\", "/")
            data.append(("relative_paths", rel))
            fh = open(str(path), "rb")
            handles.append(fh)
            multipart.append(("files", (path.name, fh, "application/pdf")))

        response = requests.post(
            API_URL + "/api/v1/upload-folder",
            data=data,
            files=multipart,
            timeout=300,
        )
        response.raise_for_status()
        payload = response.json()
        return {
            "folder": folder.name,
            "count": len(payload.get("results", [])),
            "optimized": len([x for x in payload.get("results", []) if x.get("optimized")]),
            "statuses": sorted(list(set([x.get("status") for x in payload.get("results", [])]))),
        }
    finally:
        for fh in handles:
            try:
                fh.close()
            except Exception:
                pass


def safe_ip() -> str:
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return ""


def main() -> int:
    if len(sys.argv) < 3:
        print("Uso: python scripts/test_concurrent_upload.py <carpeta_1> <carpeta_2>")
        return 1

    folders = [Path(sys.argv[1]), Path(sys.argv[2])]
    for folder in folders:
        if not folder.exists() or not folder.is_dir():
            print("Error: carpeta invalida -> {0}".format(folder))
            return 1

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(upload_folder, folders))

    for result in results:
        print(
            "folder={0} total={1} optimized={2} statuses={3}".format(
                result["folder"], result["count"], result["optimized"], ",".join(result["statuses"])
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
