#!/usr/bin/env python3
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


ALLOWED_MODES = {"generic", "coolify", "k8s", "production"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Preflight deterministico para validar carpetas origen contra destino existente."
    )
    parser.add_argument("--source-root", required=True, help="Raiz de carpetas origen.")
    parser.add_argument("--destination-base", required=True, help="Raiz destino donde deben existir carpetas.")
    parser.add_argument(
        "--folders",
        nargs="*",
        default=[],
        help="Lista opcional de carpetas origen a validar. Si se omite, toma todas las carpetas directas del source-root.",
    )
    parser.add_argument(
        "--mode",
        default="generic",
        choices=sorted(ALLOWED_MODES),
        help="Perfil de validacion: generic/coolify/k8s/production.",
    )
    parser.add_argument(
        "--report",
        default="",
        help="Ruta opcional para guardar reporte JSON.",
    )
    parser.add_argument(
        "--require-pdfs",
        action="store_true",
        help="Si se activa, marca como invalidas carpetas que no contengan PDFs.",
    )
    return parser.parse_args()


def count_pdfs(path: Path) -> int:
    return sum(1 for _ in path.rglob("*.pdf"))


def list_source_folders(source_root: Path, explicit: list) -> list:
    if explicit:
        return [source_root / name for name in explicit]
    return sorted([p for p in source_root.iterdir() if p.is_dir()], key=lambda p: p.name.lower())


def build_mode_notes(mode: str) -> list:
    notes = {
        "generic": [
            "Validacion basica de existencia de carpetas destino.",
            "Portabilidad sin dependencia de infraestructura."
        ],
        "coolify": [
            "Validar que BASE_STORAGE_DIR sea persistente en volumen.",
            "Validar variable de entorno inyectada por despliegue."
        ],
        "k8s": [
            "Validar PVC montado para BASE_STORAGE_DIR.",
            "Validar permisos de escritura del pod/worker."
        ],
        "production": [
            "Validar monitoreo y alerta ante carpetas faltantes.",
            "Registrar auditoria de preflight en pipeline de release."
        ],
    }
    return notes[mode]


def run(args: argparse.Namespace) -> int:
    source_root = Path(args.source_root).resolve()
    destination_base = Path(args.destination_base).resolve()

    if not source_root.exists() or not source_root.is_dir():
        print("ERROR: --source-root invalido: {0}".format(source_root), file=sys.stderr)
        return 1
    if not destination_base.exists() or not destination_base.is_dir():
        print("ERROR: --destination-base invalido: {0}".format(destination_base), file=sys.stderr)
        return 1

    source_folders = list_source_folders(source_root, args.folders)
    if not source_folders:
        print("ERROR: no se encontraron carpetas origen para validar.", file=sys.stderr)
        return 1

    report_items = []
    allowed = 0
    rejected = 0

    for folder in source_folders:
        exists_source = folder.exists() and folder.is_dir()
        folder_name = folder.name
        destination = destination_base / folder_name
        destination_exists = destination.exists() and destination.is_dir()
        pdf_count = count_pdfs(folder) if exists_source else 0

        reasons = []
        status = "allowed"
        if not exists_source:
            status = "rejected"
            reasons.append("source_missing")
        if exists_source and args.require_pdfs and pdf_count == 0:
            status = "rejected"
            reasons.append("source_without_pdfs")
        if not destination_exists:
            status = "rejected"
            reasons.append("destination_missing")

        if status == "allowed":
            allowed += 1
        else:
            rejected += 1

        report_items.append(
            {
                "folder_name": folder_name,
                "source_path": str(folder),
                "destination_path": str(destination),
                "source_exists": exists_source,
                "destination_exists": destination_exists,
                "pdf_count": pdf_count,
                "status": status,
                "reasons": reasons,
            }
        )

    summary = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "mode": args.mode,
        "source_root": str(source_root),
        "destination_base": str(destination_base),
        "total_folders": len(report_items),
        "allowed_folders": allowed,
        "rejected_folders": rejected,
        "mode_notes": build_mode_notes(args.mode),
        "items": report_items,
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print("report_saved={0}".format(str(report_path)))

    return 0


def main() -> int:
    args = parse_args()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
