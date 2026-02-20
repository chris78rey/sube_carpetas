#!/usr/bin/env python3
import argparse
import os
import shutil
import sqlite3
import sys


def parse_args():
    parser = argparse.ArgumentParser(
        description="Diagnostica politica Ghostscript + auditoria de subidas PDF."
    )
    parser.add_argument(
        "--db",
        default="storage/audit.db",
        help="Ruta a SQLite de auditoria (relativa a la raiz del proyecto).",
    )
    parser.add_argument(
        "--threshold-bytes",
        type=int,
        default=61440,
        help="Umbral de optimizacion en bytes.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Filas recientes de auditoria a mostrar.",
    )
    return parser.parse_args()


def resolve_ghostscript():
    for cmd in ("gs", "gswin64c", "gswin32c"):
        path = shutil.which(cmd)
        if path:
            return cmd, path
    return "", ""


def run(db_path, threshold_bytes, limit):
    if threshold_bytes <= 0:
        print("ERROR: --threshold-bytes debe ser mayor a 0.", file=sys.stderr)
        return 1
    if limit <= 0:
        print("ERROR: --limit debe ser mayor a 0.", file=sys.stderr)
        return 1
    if not os.path.isfile(db_path):
        print("ERROR: DB no encontrada: {0}".format(db_path), file=sys.stderr)
        return 1

    gs_cmd, gs_path = resolve_ghostscript()
    print("ghostscript_command={0}".format(gs_cmd if gs_cmd else "NO"))
    print("ghostscript_path={0}".format(gs_path if gs_path else "NO"))
    print("threshold_bytes={0}".format(threshold_bytes))

    con = sqlite3.connect(db_path)
    try:
        cur = con.cursor()
        total = cur.execute("SELECT COUNT(*) FROM file_audit").fetchone()[0]
        optimized = cur.execute("SELECT COUNT(*) FROM file_audit WHERE optimized = 1").fetchone()[0]
        print("total_count={0}".format(total))
        print("optimized_count={0}".format(optimized))
        print("recent_rows:")
        rows = cur.execute(
            """
            SELECT created_at, folder_name, filename, source_hostname, source_ip_reported, source_ip_real, was_signed, optimized, status
            FROM file_audit
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        for row in rows:
            print(
                "{0} | {1} | {2} | host={3} | ip_reported={4} | ip_real={5} | signed={6} | optimized={7} | {8}".format(
                    row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8]
                )
            )
    finally:
        con.close()
    return 0


def main():
    args = parse_args()
    return run(args.db, args.threshold_bytes, args.limit)


if __name__ == "__main__":
    sys.exit(main())
