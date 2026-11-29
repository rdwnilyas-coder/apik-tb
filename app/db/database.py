"""Akses database SQLite: koneksi, init skema, seeding definisi KPI, migrasi.
Hanya stdlib (sqlite3) — tidak butuh GUI, bisa diuji terpisah.
"""
import sqlite3
from pathlib import Path

from ..config import db_path, APP_NAME, VERSION
from ..kpi_catalog import INDICATORS, KELOMPOK

SCHEMA = Path(__file__).resolve().parent / "schema.sql"
SCHEMA_VERSION = 1


def connect(path=None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path or db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None) -> sqlite3.Connection:
    """Buat skema (idempoten) lalu seed data referensi minimal."""
    conn = connect(path)
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    _seed_version(conn)
    _seed_settings(conn)
    _seed_kpi_definitions(conn)
    conn.commit()
    return conn


def _seed_version(conn):
    if conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 0:
        conn.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))


def _seed_settings(conn):
    # app_name & version selalu disegarkan; network_egress jangan di-override
    for k, v in [("app_name", APP_NAME), ("version", VERSION)]:
        conn.execute("INSERT OR REPLACE INTO app_settings(key, value) VALUES (?, ?)", (k, v))
    conn.execute("INSERT OR IGNORE INTO app_settings(key, value) VALUES (?, ?)",
                 ("network_egress", "disabled"))


def _seed_kpi_definitions(conn):
    for ind_id, nama, grp, sumber, koh, target in INDICATORS:
        conn.execute(
            """INSERT OR IGNORE INTO kpi_definitions
               (indikator_id, nama, kelompok, sumber, kohort_offset, target_pct, aktif)
               VALUES (?,?,?,?,?,?,1)""",
            (ind_id, nama, KELOMPOK[grp], sumber, koh, target),
        )


def table_names(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    return [r[0] for r in rows]


if __name__ == "__main__":
    import sys, tempfile
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "sitbkpi_check.db"
    c = init_db(dest)
    print("DB:", dest)
    print("Tabel:", table_names(c))
    print("KPI terdaftar:", c.execute("SELECT COUNT(*) FROM kpi_definitions").fetchone()[0])
    print("Settings:", dict(c.execute("SELECT key,value FROM app_settings").fetchall()))
