"""Pembaca ekspor SITB mentah (header bertingkat/merged, baris penanda `(1)`).
Diadaptasi dari etl/common.py (tanpa ketergantungan MySQL). Menghasilkan kolom
snake_case yang selaras dengan skema data.

Struktur ekspor SITB (dikonfirmasi dari data/mentah/2026):
  baris 0-1 kosong · baris judul · metadata (Fasyankes/Kab/Provinsi/Periode) ·
  baris label kolom (multi-baris, sel tergabung) · baris penanda `(1)(2)…` ·
  data. Ada 2 kolom pad kosong di depan. Ekspor SITK tak punya penanda (baris 0 = header).
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd


def _safe_read_excel(path, sheet):
    """Baca Excel cepat & tahan banting. Utamakan engine `calamine` (Rust):
    ~3x lebih cepat dari openpyxl untuk .xlsx dan sanggup membaca .xls bermasalah
    yang bikin xlrd gagal (AssertionError). Fallback: engine bawaan, lalu .xlsx
    sebelahnya (nama sama), selain itu pesan jelas."""
    for eng in ("calamine", None):            # None = auto (openpyxl/xlrd)
        try:
            return pd.read_excel(path, sheet_name=sheet, header=None, engine=eng)
        except Exception:
            continue
    p = Path(path)
    if p.suffix.lower() == ".xls":
        alt = p.with_suffix(".xlsx")
        if alt.exists():
            return _safe_read_excel(str(alt), sheet)
        raise ValueError(
            f"Berkas .xls '{p.name}' gagal dibaca — kemungkinan melebihi "
            f"65.536 baris (batas format .xls). Simpan ulang sebagai .xlsx "
            f"lalu impor berkas .xlsx-nya.")
    raise ValueError(f"Berkas '{p.name}' gagal dibaca sebagai Excel.")


def sanitize(name, maxlen=60):
    """Nama kolom → snake_case ASCII, maks 60 karakter."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s).strip("_").lower()
    return s[:maxlen] or "kol"


def build_columns(header_rows):
    """Gabung header multi-baris (merged cells) jadi satu nama per kolom.
    Sel kosong mewarisi nilai kolom kirinya (span merge) selama tak ada level di
    atasnya yang memulai nilai baru (sub-header tak bocor melewati grup induk)."""
    nrow, ncol = header_rows.shape
    vals = header_rows.values
    filled = [[None] * ncol for _ in range(nrow)]
    for c in range(ncol):
        fresh_above = False
        for r in range(nrow):
            v = vals[r][c]
            v = str(v).strip() if pd.notna(v) and str(v).strip() else None
            if v is not None:
                filled[r][c] = v
                fresh_above = True
            elif c > 0 and not fresh_above:
                filled[r][c] = filled[r][c - 1]
    cols = []
    for c in range(ncol):
        uniq = []
        for r in range(nrow):
            p = filled[r][c]
            if p and p not in uniq:
                uniq.append(p)
        cols.append(sanitize("_".join(uniq)))
    seen, out = {}, []
    for c in cols:
        seen[c] = seen.get(c, 0) + 1
        out.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
    return out


def read_report(path, sheet=0):
    """Baca 1 sheet ekspor SITB → DataFrame dengan kolom snake_case.
    Deteksi baris penanda `(1)` sebagai batas header/data; header = klaster padat
    di atas penanda; buang kolom pad kosong depan; tanpa penanda → baris 0 = header."""
    raw = _safe_read_excel(path, sheet)
    nn = raw.notna().sum(axis=1)
    marker_row = None
    for i in range(min(30, len(raw))):
        for j in range(min(6, raw.shape[1])):
            if str(raw.iloc[i, j]).strip() == "(1)":
                marker_row = i
                break
        if marker_row is not None:
            break
    if marker_row is None:
        header_rows, data = raw.iloc[:1], raw.iloc[1:]
    else:
        thresh = max(4, 0.35 * nn.iloc[marker_row])
        dense = [i for i in range(marker_row) if nn.iloc[i] >= thresh]
        if dense:
            hs = min(dense)
            while hs - 1 >= 0 and nn.iloc[hs - 1] > 0:
                hs -= 1
        else:
            hs = 0
        header_rows, data = raw.iloc[hs:marker_row], raw.iloc[marker_row + 1:]
    data = data.dropna(how="all").copy()
    data.columns = build_columns(header_rows)
    lead_drop = 0
    for c in range(header_rows.shape[1]):
        if header_rows.iloc[:, c].notna().any():
            break
        lead_drop += 1
    if lead_drop:
        data = data.iloc[:, lead_drop:]
    return data


_FNAME_RULES = [
    ("TB03_RO", ("03RO", "03_RO", "TB_03RO")),
    ("TB03_SO", ("03SO", "03_SO", "TB_03SO")),
    ("TB16RK", ("16RK", "TB_16RK", "16_RK")),
    ("TB15", ("TB_15", "TB15", "TPT")),
    ("TB06", ("TB_06", "TB06", "_06_")),
]


def register_from_filename(name):
    """Kenali jenis register dari nama berkas ekspor SITB. None bila tak cocok."""
    up = str(name).upper()
    for reg, tokens in _FNAME_RULES:
        if any(t in up for t in tokens):
            return reg
    return None
