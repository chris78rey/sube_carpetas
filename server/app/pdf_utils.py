import hashlib
import shutil
import subprocess
from pathlib import Path
from typing import Tuple


SIGNATURE_MARKERS = [
    b"/ByteRange",
    b"/Sig",
    b"/Type /Sig",
    b"/Contents",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_pdf_signed(raw_pdf: bytes) -> bool:
    return any(marker in raw_pdf for marker in SIGNATURE_MARKERS)


def optimize_pdf_with_ghostscript(source: Path, target: Path) -> Tuple[bool, str]:
    gs_cmd = shutil.which("gs") or shutil.which("gswin64c") or shutil.which("gswin32c")
    if not gs_cmd:
        shutil.copy2(str(source), str(target))
        return False, "Ghostscript no instalado, archivo copiado sin optimizar."

    command = [
        gs_cmd,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        "-dPDFSETTINGS=/ebook",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        "-sOutputFile={0}".format(str(target)),
        str(source),
    ]
    run = subprocess.run(command, capture_output=True, text=True)
    if run.returncode != 0:
        shutil.copy2(str(source), str(target))
        message = run.stderr.strip() or "Ghostscript fallo sin detalle."
        return False, "Ghostscript fallo, archivo copiado. " + message
    return True, "Optimizado con Ghostscript."
