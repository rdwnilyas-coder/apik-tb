"""Mesin KPI: hitung indikator dari data staging (gabungan semua impor per register).
Non-GUI, dapat diuji headless.

Catatan: perhitungan saat ini atas SELURUH data terimpor (belum difilter periode/
wilayah — menunggu normalisasi Step 2b). Definisi notifikasi memakai `hasil_diagnosis`
(TBC SO/RO) tanpa 'Melanjutkan Pengobatan Sebelumnya' (sejalan RM3). Denominator
cakupan (CDR, RO, anak, TPT) perlu aset target/estimasi (Step 5) → ditandai.
"""
from __future__ import annotations
import pandas as pd

from . import store

SUKSES = ["Sembuh", "Pengobatan Lengkap"]
EXCL_TL = ["Melanjutkan Pengobatan Sebelumnya", "Pengobatan Pencegahan"]

# kolom tanggal acuan periode per register (mode non-kaskade / periode)
YEAR_COL = {
    "TB06": ["tanggal_hasil_diagnosis", "tanggal_didaftar"],
    "TB03_SO": ["tanggal_mulai_pengobatan", "tgl_mulai_pengobatan"],
    "TB03_RO": ["tgl_mulai_pengobatan", "tanggal_mulai_pengobatan"],
    "TB16RK": ["tgl_hasil_diagnosis", "tanggal_hasil_diagnosis"],
}

# kolom nomor register (mode kaskade: tahun = 4 digit awal nomor register =
# tahun pasien mula-mula teregistrasi; hasil lintas-tahun tetap di kohort awal)
REGNO_COL = {
    "TB06": ["no_register_sitb"],
    "TB03_SO": ["nomor_register_sitb", "no_register_sitb"],
    "TB03_RO": ["nomor_register_sitb", "no_register_sitb"],
    "TB16RK": ["no_register_sitb"],
}


def _col(df, *names):
    for n in names:
        if n in df.columns:
            return n
    # fallback substring
    for n in names:
        for c in df.columns:
            if n in c:
                return c
    return None


def _s(series):
    return series.astype(str).str.strip()


def _isin(series, vals):
    low = [str(v).strip().lower() for v in vals]
    return _s(series).str.lower().isin(low)


def _blank(series):
    s = _s(series).str.lower()
    return series.isna() | s.isin(["", "nan", "none", "tidak diketahui"])


def _year_series(df, register):
    cols = YEAR_COL.get(register)
    if not cols:
        return None
    yc = _col(df, *cols)
    if yc is None:
        return None
    return pd.to_datetime(df[yc], errors="coerce", dayfirst=True).dt.year


def _regno_year(df, register):
    cols = REGNO_COL.get(register)
    if not cols:
        return None
    rc = _col(df, *cols)
    if rc is None:
        return None
    return _s(df[rc]).str[:4]            # 4 digit awal nomor register = tahun registrasi


def _reg_df(conn, register, year=None, mode="normal"):
    df = pd.DataFrame()
    for t in store.register_tables(conn):
        if t["register"] == register:
            df = store.load_register_df(conn, t["file_ids"], limit=None)
            break
    if df.empty or not year:
        return df
    if mode == "cascade":               # kohort = tahun registrasi (nomor register)
        ys = _regno_year(df, register)
        return df if ys is None else df[ys == str(year)]
    ys = _year_series(df, register)
    if ys is None:                      # tak ada kolom tanggal (mis. TB.15 agregat)
        return df
    return df[ys == int(year)]


def year_options(conn) -> list[str]:
    """Pilihan tahun cepat (rentang min–maks dari tahun pada nama berkas); tanpa
    mem-parse data, agar dropdown ringan saat aplikasi dibuka."""
    ys = set()
    for t in store.register_tables(conn):
        for y in t.get("years", []):
            ys.add(int(y))
    if not ys:
        return []
    return [str(y) for y in range(max(ys), min(ys) - 1, -1)]   # descending (terbaru dulu)


def available_years(conn) -> list[str]:
    """Tahun yang tersedia dari data (kolom tanggal tiap register)."""
    years = set()
    for t in store.register_tables(conn):
        reg = t["register"]
        if reg not in YEAR_COL:
            continue
        df = store.load_register_df(conn, t["file_ids"], limit=None)
        ys = _year_series(df, reg)
        if ys is not None:
            years.update(int(y) for y in ys.dropna().unique() if 2000 <= int(y) <= 2100)
    return [str(y) for y in sorted(years)]


def _pct(n, d):
    return round(n / d * 100, 1) if d else None


def _res(n, d, catatan=""):
    return {"N": n, "D": d, "pct": _pct(n, d) if (n is not None and d) else None, "catatan": catatan}


def compute_all(conn, year=None, mode="normal") -> dict:
    """Kembalikan {indikator_id: {N, D, pct, catatan}}. Bila `year` diberikan,
    hanya baris tahun itu yang dihitung. mode='normal' → tahun dari kolom tanggal
    (periode kejadian); mode='cascade' → tahun dari nomor register (kohort tahun
    registrasi: hasil mulai/sembuh lintas-tahun tetap di tahun pasien mula-mula
    teregistrasi). TB.15 agregat tak difilter di kedua mode."""
    R = {}
    PERLU_TARGET = "denominator perlu aset target/estimasi (Step 5)"
    BELUM = "data register belum diimpor"

    # ---------- TB.06: notifikasi, enrollment, anak, HIV ----------
    d06 = _reg_df(conn, "TB06", year, mode)
    if not d06.empty:
        hd = _col(d06, "hasil_diagnosis")
        tl = _col(d06, "tindak_lanjut")
        tipe = _col(d06, "tipe_diagnosis")
        umur = _col(d06, "umur_tahun", "umur")
        mulai = _col(d06, "tanggal_mulai_pengobatan_tbc_tgl_bln_thn", "tanggal_mulai_pengobatan")
        is_tbc = _isin(d06[hd], ["TBC SO", "TBC RO"]) if hd else pd.Series(False, index=d06.index)
        excl = _isin(d06[tl], EXCL_TL) if tl else pd.Series(False, index=d06.index)
        sub = d06[is_tbc & ~excl]
        n_notif = len(sub)
        so = int(_isin(sub[hd], ["TBC SO"]).sum()) if hd else 0
        ro = int(_isin(sub[hd], ["TBC RO"]).sum()) if hd else 0
        has_mulai = (~_blank(sub[mulai])) if mulai else pd.Series(False, index=sub.index)
        mulai_so = int((has_mulai & _isin(sub[hd], ["TBC SO"])).sum())
        mulai_ro = int((has_mulai & _isin(sub[hd], ["TBC RO"])).sum())
        anak = int((pd.to_numeric(sub[umur], errors="coerce") < 15).sum()) if umur else None

        R["IND-01"] = _res(n_notif, None, PERLU_TARGET)
        R["IND-02"] = _res(mulai_so, so, "SO mulai pengobatan / SO ditemukan")
        R["IND-04"] = _res(ro, None, PERLU_TARGET)
        R["IND-05"] = _res(mulai_ro, ro, "RO mulai pengobatan / RO ditemukan")
        R["IND-07"] = _res(anak, None, PERLU_TARGET + " — N=kasus anak <15 th")

        # HIV (algoritma status_hiv × hasil_tes_hiv)
        sh = _col(sub, "status_hiv"); ht = _col(sub, "hasil_tes_hiv"); art = _col(sub, "art")
        if sh and ht:
            tahu = ((_isin(sub[sh], ["ODHIV", "Bukan ODHIV"]) & _blank(sub[ht]))
                    | _isin(sub[ht], ["ODHIV", "Bukan ODHIV"]))
            hivpos = (_isin(sub[sh], ["ODHIV"]) & _blank(sub[ht])) | _isin(sub[ht], ["ODHIV"])
            R["IND-08"] = _res(int(tahu.sum()), n_notif, "tahu status HIV / kasus ditemukan")
            if art:
                arv = hivpos & _isin(sub[art], ["Ya"])
                R["IND-09"] = _res(int(arv.sum()), int(hivpos.sum()), "ARV / TBC-HIV positif")
    else:
        for i in ("IND-01", "IND-02", "IND-04", "IND-05", "IND-07", "IND-08", "IND-09"):
            R[i] = _res(None, None, BELUM + " (TB.06)")

    # ---------- TB.03 SO/RO: TSR ----------
    for reg, ind in (("TB03_SO", "IND-03"), ("TB03_RO", "IND-06")):
        d = _reg_df(conn, reg, year, mode)
        if d.empty:
            R[ind] = _res(None, None, BELUM + f" ({reg})")
            continue
        hc = _col(d, "hasil_akhir_pengobatan_hasil", "hasil_akhir_pengobatan", "hasil_pengobatan")
        suk = int(_isin(d[hc], SUKSES).sum()) if hc else 0
        R[ind] = _res(suk, len(d), "sembuh+lengkap / ditemukan&diobati")

    # ---------- TB.16RK: IK ----------
    d16 = _reg_df(conn, "TB16RK", year, mode)
    if not d16.empty:
        si = _col(d16, "status_ik"); tp = _col(d16, "tipe_diagnosis")
        sudah = _isin(d16[si], ["Sudah IK"]) if si else pd.Series(False, index=d16.index)
        bakti = _isin(d16[tp], ["Terkonfirmasi bakteriologis", "Bakteriologis"]) if tp else pd.Series(False, index=d16.index)
        klinis = _isin(d16[tp], ["Terdiagnosis klinis", "Klinis"]) if tp else pd.Series(False, index=d16.index)
        note = "denominator ideal = kasus di wilayah (TB.06); ini dihitung dari TB.16RK"
        R["IK-01"] = _res(int((bakti & sudah).sum()), int(bakti.sum()), note)
        R["IK-02"] = _res(int((klinis & sudah).sum()), int(klinis.sum()), note)
        R["IK-03"] = _res(int(sudah.sum()), len(d16), "indeks dilakukan IK / total indeks (TB.16RK)")
        R["IK-04"] = _res(None, None, "perlu kolom penerima TPT (pengembangan lanjut)")
    else:
        for i in ("IK-01", "IK-02", "IK-03", "IK-04"):
            R[i] = _res(None, None, BELUM + " (TB.16RK)")

    # ---------- TPT (laporan agregat TB.15) ----------
    d15 = _reg_df(conn, "TB15", year, mode)
    if not d15.empty:
        def _sum(sub):
            cols = [c for c in d15.columns if sub in c]
            if not cols:
                return 0
            return int(pd.to_numeric(d15[cols].stack(), errors="coerce").sum())
        mendapat = _sum("mendapatk")
        lengkap = _sum("pengobatan_lengka")
        kohort = (lengkap + _sum("_gagal_") + _sum("_meninggal_")
                  + _sum("putus_berobat") + _sum("tidak_di_evaluasi"))
        R["IND-10"] = _res(mendapat, None,
                           "N=kontak serumah mendapat TPT (agregat); D=estimasi (aset target)")
        R["IND-11"] = _res(lengkap, kohort,
                           "pengobatan lengkap / kohort hasil akhir TPT (agregat)")
    else:
        for i in ("IND-10", "IND-11"):
            R[i] = _res(None, None, "data TPT (TB.15) belum diimpor")

    # ---------- terapkan estimasi denominator dari aset target bila ada ----------
    try:
        for ind, e in conn.execute(
                "SELECT indikator_id, SUM(estimasi_denom) FROM kpi_targets GROUP BY indikator_id"):
            if e and ind in R and R[ind].get("N") is not None and R[ind].get("D") is None:
                R[ind]["D"] = e
                R[ind]["pct"] = _pct(R[ind]["N"], e)
                R[ind]["catatan"] = "denominator dari aset target/estimasi"
    except Exception:
        pass
    return R


if __name__ == "__main__":
    from ..db.database import connect
    R = compute_all(connect())
    for k in sorted(R):
        r = R[k]
        print(f"{k}: N={r['N']} D={r['D']} pct={r['pct']} | {r['catatan']}")
