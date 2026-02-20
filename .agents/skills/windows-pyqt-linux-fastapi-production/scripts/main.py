#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path


REQUIRED_CONTROLS = [
    "HTTPS",
    "autenticación",
    "PostgreSQL",
    "cola",
    "carpeta destino ya existe",
    "Ghostscript",
    "source_hostname",
    "source_ip_reported",
    "source_ip_real",
    "backups",
    "runbook",
]


def parse_args():
    parser = argparse.ArgumentParser(
        description="Valida checklist de producción para PyQt(Windows)+FastAPI(Linux)."
    )
    parser.add_argument(
        "--checklist",
        default="docs/production-checklist.md",
        help="Ruta del checklist a validar.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    checklist = Path(args.checklist)
    if not checklist.exists() or not checklist.is_file():
        print("ERROR: checklist no encontrado: {0}".format(checklist), file=sys.stderr)
        return 1

    content = checklist.read_text(encoding="utf-8", errors="replace")
    pass_count = 0
    fail_count = 0

    for control in REQUIRED_CONTROLS:
        if control.lower() in content.lower():
            print("PASS: {0}".format(control))
            pass_count += 1
        else:
            print("FAIL: {0}".format(control))
            fail_count += 1

    print("pass_count={0}".format(pass_count))
    print("fail_count={0}".format(fail_count))
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
