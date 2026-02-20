import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional


def get_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS file_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                folder_name TEXT NOT NULL,
                relative_path TEXT NOT NULL,
                filename TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                was_signed INTEGER NOT NULL,
                optimized INTEGER NOT NULL,
                status TEXT NOT NULL,
                message TEXT NOT NULL,
                source_ip_reported TEXT NOT NULL,
                source_hostname TEXT NOT NULL,
                source_ip_real TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_audit_folder_path
                ON file_audit(folder_name, relative_path, filename);
            """
        )
        conn.commit()
    finally:
        conn.close()


def latest_record_by_path(
    db_path: Path, folder_name: str, relative_path: str, filename: str
) -> Optional[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            """
            SELECT *
            FROM file_audit
            WHERE folder_name = ? AND relative_path = ? AND filename = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (folder_name, relative_path, filename),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def insert_audit(db_path: Path, payload: Dict[str, Any]) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO file_audit(
                created_at, folder_name, relative_path, filename, sha256, size_bytes,
                was_signed, optimized, status, message, source_ip_reported,
                source_hostname, source_ip_real
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["created_at"],
                payload["folder_name"],
                payload["relative_path"],
                payload["filename"],
                payload["sha256"],
                payload["size_bytes"],
                payload["was_signed"],
                payload["optimized"],
                payload["status"],
                payload["message"],
                payload["source_ip_reported"],
                payload["source_hostname"],
                payload["source_ip_real"],
            ),
        )
        conn.commit()
    finally:
        conn.close()
