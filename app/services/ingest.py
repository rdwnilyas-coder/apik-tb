"""Layanan impor ekspor SITB: baca Excel, kenali jenis register, simpan ke DB.
Non-GUI → dapat diuji tanpa display.

Catatan: versi MVP membaca header baris-0 (cocok untuk ekspor yang sudah bersih /
sampel dari basis data). Penanganan header bertingkat + baris penanda `(1)(2)…`
pada ekspor SITB mentah menyusul bersama template pemetaan kolom (keputusan D-001).
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

import pandas as pd

from . import sitb_reader

TRUNCATION_ROWS = 16380        # batas ekspor .xls SITB → tanda truncation


def _cols(df) -> set:
    return {str(c).strip().lower() for c in df.columns}


def _has(cols: set, *subs) -> bool:
    """True bila salah satu substring muncul di salah satu nama kolom."""
    return any(any(sub in c for c in cols) for sub in subs)


def detect_register(df) -> str | None:
    """Kenali jenis register dari tanda tangan kolom (nama eksak). Urutan penting.
    Pembeda kunci (dari skema SITB):
      - TB.16RK : punya `nama_kasus_indeks`/`status_ik`/`no_reg_sitb`
      - TB.06   : satu-satunya yang punya kolom eksak `hasil_diagnosis`
      - TB.15   : punya `faktor_risiko`/`hasil_akhir_tpt`
      - TB.03   : punya `nomor_register_sitb` + `hasil_akhir_pengobatan*`
                  → SO bila ada `tipe_diagnosis_tbc`, selain itu RO
    """
    c = _cols(df)
    if {"nama_kasus_indeks", "status_ik", "no_reg_sitb"} & c:
        return "TB16RK"
    if "hasil_diagnosis" in c:
        return "TB06"
    if {"faktor_risiko", "hasil_akhir_tpt"} & c or _has(c, "kontak_serumah"):
        return "TB15"   # TB.15 individu (faktor_risiko) atau laporan TPT agregat
    if "nomor_register_sitb" in c and _has(c, "hasil_akhir_pengobatan"):
        return "TB03_SO" if _has(c, "tipe_diagnosis_tbc") else "TB03_RO"
    return None


REGISTER_LABEL = {
    "TB06": "TB.06 (terduga/notifikasi)",
    "TB03_SO": "TB.03 SO (pengobatan SO)",
    "TB03_RO": "TB.03 RO (pengobatan RO)",
    "TB15": "TB.15 (TPT)",
    "TB16RK": "TB.16RK (investigasi kontak)",
}


def read_export(path) -> tuple[str | None, pd.DataFrame]:
    """Baca berkas ekspor SITB (header bertingkat ditangani) → (jenis_register, df).
    Jenis register diambil dari NAMA BERKAS dulu (paling andal untuk ekspor mentah),
    lalu fallback ke tanda tangan kolom."""
    df = sitb_reader.read_report(path)
    df = df.dropna(how="all")
    reg = sitb_reader.register_from_filename(Path(path).name) or detect_register(df)
    return reg, df


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def already_imported(conn, checksum) -> bool:
    row = conn.execute("SELECT 1 FROM imported_files WHERE checksum=?", (checksum,)).fetchone()
    return row is not None


def import_history(conn, filename, checksum) -> dict:
    """Riwayat impor untuk validasi: berkas identik (checksum sama) &/atau
    nama berkas sama pernah masuk. Kembalikan dict dengan baris (dict) atau None."""
    ident = conn.execute(
        "SELECT filename, register_type, n_rows, imported_at FROM imported_files "
        "WHERE checksum=? ORDER BY imported_at DESC LIMIT 1", (checksum,)).fetchone()
    same = conn.execute(
        "SELECT checksum, register_type, n_rows, imported_at FROM imported_files "
        "WHERE filename=? ORDER BY imported_at DESC LIMIT 1", (filename,)).fetchone()
    return {"identical": dict(ident) if ident else None,
            "same_name": dict(same) if same else None}


def save_import(conn, path, register_type, df, sheet=None) -> dict:
    """Simpan hasil impor: batch + file + baris staging. Deteksi impor ulang."""
    path = Path(path)
    checksum = sha256_file(path)
    if already_imported(conn, checksum):
        return {"status": "duplicate", "checksum": checksum,
                "message": "Berkas identik sudah pernah diimpor (checksum sama)."}
    n = len(df)
    truncated = 1 if n == TRUNCATION_ROWS else 0
    # Transaksi tunggal: metadata berkas + SEMUA baris staging di-commit sekaligus.
    # Bila ada kegagalan di tengah → rollback (nama berkas TIDAK tersimpan),
    # sehingga keberadaan nama di imported_files menjamin seluruh baris sudah masuk.
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO import_batches(note) VALUES (?)", (f"Impor {register_type}",))
        batch_id = cur.lastrowid
        cur.execute(
            """INSERT INTO imported_files
               (batch_id, path, filename, checksum, register_type, sheet, n_rows, truncated)
               VALUES (?,?,?,?,?,?,?,?)""",
            (batch_id, str(path), path.name, checksum, register_type, sheet, n, truncated),
        )
        file_id = cur.lastrowid
        rows = [(file_id, register_type, i,
                 json.dumps(rec, default=str, ensure_ascii=False))
                for i, rec in enumerate(df.to_dict("records"))]
        cur.executemany(
            "INSERT INTO staging_rows(file_id, register_type, row_index, data_json) VALUES (?,?,?,?)",
            rows,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"status": "ok", "file_id": file_id, "register": register_type,
            "n_rows": n, "truncated": bool(truncated), "checksum": checksum}
