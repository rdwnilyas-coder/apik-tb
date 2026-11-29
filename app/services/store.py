"""Akses data tersimpan (staging) untuk Manajemen Data. Non-GUI, dapat diuji.
Data mentah tersimpan sebagai JSON per baris di `staging_rows`; fungsi di sini
merekonstruksinya jadi DataFrame + ringkasan kualitas/dedup/penautan.
"""
from __future__ import annotations
import json
import re
import shutil

import pandas as pd

from ..config import db_path

# Petunjuk kunci deduplikasi per register (substring → dipetakan ke kolom nyata).
# Acuan DOKUMEN_TEKNIS_INPUT_OUTPUT.md §4.
DEDUP_HINTS = {
    "TB06": ["nama", "jenis_kelamin", "umur", "kabupaten", "kecamatan", "kelurahan",
             "kode_faskes", "riwayat", "hasil_diagnosis"],
    "TB03_SO": ["nama", "jenis_kelamin", "umur", "kabupaten", "kecamatan", "kelurahan",
                "kode_faskes", "riwayat", "hasil_akhir_pengobatan"],
    "TB03_RO": ["nama", "umur", "jenis_kelamin", "provinsi", "kabupaten",
                "kriteria_terduga", "hasil_pengobatan", "hasil_akhir"],
    "TB15": ["nama", "umur", "jenis_kelamin", "provinsi", "kabupaten", "kecamatan", "kelurahan"],
    "TB16RK": ["no_register_sitb", "nama_indeks", "nama_kasus_indeks", "umur",
               "tipe_diagnosis", "tgl_hasil_diagnosis", "jenis_kasus_indeks"],
}


def list_imports(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT id, filename, register_type, n_rows, truncated, imported_at "
        "FROM imported_files ORDER BY imported_at DESC").fetchall()
    return [dict(r) for r in rows]


def count_staging(conn, file_id) -> int:
    return conn.execute("SELECT COUNT(*) FROM staging_rows WHERE file_id=?",
                        (file_id,)).fetchone()[0]


def load_staging_df(conn, file_id, limit=None) -> pd.DataFrame:
    q = "SELECT data_json FROM staging_rows WHERE file_id=? ORDER BY row_index"
    if limit:
        q += f" LIMIT {int(limit)}"
    rows = conn.execute(q, (file_id,)).fetchall()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([json.loads(r[0]) for r in rows])


def _is_missing(series) -> pd.Series:
    s = series.astype("object")
    return s.isna() | (s.astype(str).str.strip().isin(["", "nan", "None", "NaN"]))


def quality_summary(conn, file_id) -> dict:
    """Ringkasan kualitas: baris, kolom, missing per kolom, duplikat baris persis."""
    df = load_staging_df(conn, file_id)
    if df.empty:
        return {"n_rows": 0, "n_cols": 0, "missing": [], "exact_dup": 0}
    missing = []
    for c in df.columns:
        m = int(_is_missing(df[c]).sum())
        missing.append({"kolom": c, "missing": m, "persen": round(m / len(df) * 100, 1)})
    missing.sort(key=lambda x: -x["missing"])
    return {"n_rows": len(df), "n_cols": len(df.columns),
            "missing": missing, "exact_dup": int(df.duplicated().sum())}


def _resolve_keys(df, register) -> list[str]:
    """Petakan petunjuk kunci → kolom nyata pertama yang memuat substring itu."""
    hints = DEDUP_HINTS.get(register, [])
    cols = list(df.columns)
    out = []
    for h in hints:
        for c in cols:
            if h in c and c not in out:
                out.append(c)
                break
    return out


def dedup_preview(conn, file_id, register) -> dict:
    """Pratinjau deduplikasi (TIDAK mengubah data): jumlah sebelum, setelah buang
    baris identik persis, dan setelah dedup pada kunci register."""
    df = load_staging_df(conn, file_id)
    if df.empty:
        return {"n_before": 0, "n_exact": 0, "keys": [], "n_key": None}
    n_before = len(df)
    n_exact = len(df.drop_duplicates())
    keys = _resolve_keys(df, register)
    n_key = len(df.drop_duplicates(subset=keys)) if keys else None
    return {"n_before": n_before, "n_exact": n_exact, "keys": keys, "n_key": n_key}


def _nik_col(df):
    for c in df.columns:
        if "nik" in c:
            return c
    return None


def linkage_summary(conn) -> list[dict]:
    """Ringkasan penautan antar-register berdasarkan NIK (per berkas impor)."""
    out = []
    for imp in list_imports(conn):
        df = load_staging_df(conn, imp["id"])
        nik = _nik_col(df) if not df.empty else None
        if nik is not None:
            s = df[nik].astype(str).str.strip()
            s = s[s.str.len() >= 10]
            niks = set(s)
        else:
            niks = set()
        out.append({"file_id": imp["id"], "filename": imp["filename"],
                    "register": imp["register_type"], "n": imp["n_rows"],
                    "nik_col": nik, "n_nik": len(niks), "_niks": niks})
    # irisan NIK antar-berkas
    for a in out:
        a["overlap"] = {}
        for b in out:
            if a is b or not a["_niks"] or not b["_niks"]:
                continue
            inter = len(a["_niks"] & b["_niks"])
            if inter:
                a["overlap"][b["register"] or b["filename"]] = inter
    for a in out:
        del a["_niks"]
    return out


# ---------- KPI, ekspor, riwayat, pengaturan ----------
def kpi_definitions(conn, kelompok=None) -> list[dict]:
    q = ("SELECT indikator_id, nama, kelompok, sumber, kohort_offset, target_pct "
         "FROM kpi_definitions")
    args = ()
    if kelompok:
        q += " WHERE kelompok=?"
        args = (kelompok,)
    q += " ORDER BY indikator_id"
    return [dict(r) for r in conn.execute(q, args).fetchall()]


def set_kpi_target(conn, indikator_id, target_pct):
    """Ubah angka target (%) sebuah indikator. target_pct None = hapus target."""
    conn.execute("UPDATE kpi_definitions SET target_pct=? WHERE indikator_id=?",
                 (target_pct, indikator_id))
    conn.commit()


def register_summary(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT register_type, COUNT(*) nfile, COALESCE(SUM(n_rows),0) nrows "
        "FROM imported_files GROUP BY register_type ORDER BY register_type").fetchall()
    return [dict(r) for r in rows]


def register_columns(conn) -> dict:
    """Kolom per register dari impor terakhir tiap register (untuk Pemetaan Kolom)."""
    out = {}
    for imp in list_imports(conn):
        reg = imp["register_type"] or "?"
        if reg in out:
            continue
        df = load_staging_df(conn, imp["id"], limit=1)
        out[reg] = {"filename": imp["filename"],
                    "cols": [] if df.empty else list(df.columns)}
    return out


def export_jobs(conn) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT id, path, status, log, created_at FROM export_jobs "
        "ORDER BY created_at DESC").fetchall()]


def export_staging(conn, file_id, path, fmt="xlsx") -> dict:
    df = load_staging_df(conn, file_id)
    if fmt == "csv":
        df.to_csv(path, index=False)
    else:
        df.to_excel(path, index=False)
    conn.execute("INSERT INTO export_jobs(path, status, log) VALUES (?,?,?)",
                 (str(path), "ok", f"{len(df)} baris, {len(df.columns)} kolom"))
    conn.commit()
    return {"n_rows": len(df), "n_cols": len(df.columns), "path": str(path)}


def backup_db(dest) -> str:
    shutil.copy2(db_path(), dest)
    return str(dest)


def restore_db(src) -> str:
    shutil.copy2(src, db_path())
    return str(db_path())


def delete_import(conn, file_id) -> int:
    """Hapus satu berkas impor beserta SELURUH barisnya (staging cascade) dan
    batch yatim. Mengembalikan jumlah baris staging yang terhapus."""
    n = conn.execute("SELECT COUNT(*) FROM staging_rows WHERE file_id=?",
                     (file_id,)).fetchone()[0]
    row = conn.execute("SELECT batch_id FROM imported_files WHERE id=?",
                       (file_id,)).fetchone()
    conn.execute("DELETE FROM imported_files WHERE id=?", (file_id,))  # cascade staging_rows
    if row and row[0] is not None:
        sisa = conn.execute("SELECT COUNT(*) FROM imported_files WHERE batch_id=?",
                            (row[0],)).fetchone()[0]
        if sisa == 0:
            conn.execute("DELETE FROM import_batches WHERE id=?", (row[0],))
    conn.commit()
    return n


def register_tables(conn) -> list[dict]:
    """Kelompokkan impor per register (ala daftar tabel): jumlah berkas, total
    baris, tahun (dari nama berkas), dan id berkas untuk browse gabungan."""
    groups = {}
    for i in list_imports(conn):
        reg = i["register_type"] or "?"
        g = groups.setdefault(reg, {"register": reg, "nfile": 0, "nrows": 0,
                                    "years": set(), "file_ids": []})
        g["nfile"] += 1
        g["nrows"] += i["n_rows"] or 0
        g["file_ids"].append(i["id"])
        for y in re.findall(r"20\d\d", i["filename"] or ""):
            g["years"].add(y)
    out = []
    for reg in sorted(groups):
        g = groups[reg]
        g["years"] = sorted(g["years"])
        out.append(g)
    return out


def load_register_df(conn, file_ids, limit=500) -> pd.DataFrame:
    """Gabungkan baris staging dari beberapa berkas (satu register)."""
    if not file_ids:
        return pd.DataFrame()
    ph = ",".join("?" * len(file_ids))
    q = (f"SELECT data_json FROM staging_rows WHERE file_id IN ({ph}) "
         "ORDER BY file_id, row_index")
    if limit:
        q += f" LIMIT {int(limit)}"
    rows = conn.execute(q, list(file_ids)).fetchall()
    return pd.DataFrame([json.loads(r[0]) for r in rows]) if rows else pd.DataFrame()


def _read_any(path):
    p = str(path).lower()
    if p.endswith(".csv"):
        return pd.read_csv(path, dtype=str)
    return pd.read_excel(path, dtype=str)


def _find_col(df, *subs):
    for s in subs:
        for c in df.columns:
            if s in str(c).strip().lower():
                return c
    return None


def load_populasi(conn, path) -> int:
    """Muat file populasi (kolom fleksibel: kelurahan/desa, kecamatan, populasi)
    → tabel region_reference (level='kelurahan'). Mengganti data kelurahan lama."""
    df = _read_any(path)
    ck = _find_col(df, "kelurahan", "desa", "nama")
    ckec = _find_col(df, "kecamatan", "kec")
    cp = _find_col(df, "populasi", "jumlah_penduduk", "penduduk", "pop")
    if ck is None or cp is None:
        raise ValueError("File populasi harus punya kolom kelurahan & populasi.")
    conn.execute("DELETE FROM region_reference WHERE level='kelurahan'")
    n = 0
    for _, r in df.iterrows():
        nama = str(r[ck]).strip()
        if not nama or nama.lower() == "nan":
            continue
        pop = pd.to_numeric(r[cp], errors="coerce")
        conn.execute(
            "INSERT INTO region_reference(level,kode,nama,kecamatan,populasi) VALUES('kelurahan',?,?,?,?)",
            (None, nama, (str(r[ckec]).strip() if ckec else None),
             None if pd.isna(pop) else int(pop)))
        n += 1
    conn.commit()
    return n


def load_target(conn, path) -> int:
    """Muat file target & estimasi (kolom: indikator_id, tahun, wilayah_level,
    wilayah_kode, estimasi_denom, target_pct) → kpi_targets."""
    df = _read_any(path)
    ci = _find_col(df, "indikator", "indicator", "id")
    cth = _find_col(df, "tahun", "year")
    cwl = _find_col(df, "wilayah_level", "level")
    cwk = _find_col(df, "wilayah_kode", "wilayah", "kode")
    cest = _find_col(df, "estimasi", "denominator", "denom", "perkiraan")
    ctg = _find_col(df, "target")
    if ci is None or (cest is None and ctg is None):
        raise ValueError("File target harus punya kolom indikator_id & (estimasi atau target).")
    n = 0
    for _, r in df.iterrows():
        ind = str(r[ci]).strip()
        if not ind or ind.lower() == "nan":
            continue
        conn.execute(
            """INSERT INTO kpi_targets(indikator_id,tahun,wilayah_level,wilayah_kode,estimasi_denom,target_pct)
               VALUES (?,?,?,?,?,?)""",
            (ind,
             int(pd.to_numeric(r[cth], errors="coerce")) if cth and pd.notna(pd.to_numeric(r[cth], errors="coerce")) else None,
             str(r[cwl]).strip() if cwl else None,
             str(r[cwk]).strip() if cwk else None,
             float(pd.to_numeric(r[cest], errors="coerce")) if cest and pd.notna(pd.to_numeric(r[cest], errors="coerce")) else None,
             float(pd.to_numeric(r[ctg], errors="coerce")) if ctg and pd.notna(pd.to_numeric(r[ctg], errors="coerce")) else None))
        n += 1
    conn.commit()
    return n


def aset_summary(conn) -> dict:
    pop = conn.execute("SELECT COUNT(*), COALESCE(SUM(populasi),0) FROM region_reference WHERE level='kelurahan'").fetchone()
    tgt = conn.execute("SELECT COUNT(*) FROM kpi_targets").fetchone()[0]
    return {"n_kelurahan": pop[0], "total_populasi": pop[1], "n_target": tgt}
