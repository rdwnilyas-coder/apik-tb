"""Katalog indikator KPI (acuan DOKUMEN_TEKNIS_INPUT_OUTPUT.md §6).
Dipakai untuk seeding `kpi_definitions` dan tampilan Analisis KPI.
Tiap entri: (id, nama, kelompok, sumber, kohort_offset, target_pct).
kohort_offset: 0=periode berjalan, 1=t-1, 2=t-2.
"""

KELOMPOK = {
    "penemuan": "Penemuan Kasus & Pengobatan",
    "hiv": "TBC-HIV",
    "tpt": "TPT",
    "ik": "Investigasi Kontak",
}

INDICATORS = [
    # id        nama                                      kelompok     sumber             koh  target
    ("IND-01", "Cakupan Penemuan Kasus TBC (CDR)",        "penemuan", "TBC.06",           0,  90),
    ("IND-02", "Enrollment TBC SO (mulai pengobatan)",    "penemuan", "TBC.06",           0,  95),
    ("IND-03", "Treatment Success Rate TBC SO",           "penemuan", "TBC.03 SO",        1,  90),
    ("IND-04", "Cakupan Penemuan TBC RO",                 "penemuan", "TBC.06 / 03 RO",   0,  None),
    ("IND-05", "Enrollment TBC RO (mulai pengobatan)",    "penemuan", "TBC.03 RO",        0,  None),
    ("IND-06", "Treatment Success Rate TBC RO",           "penemuan", "TBC.03 RO",        2,  80),
    ("IND-07", "Cakupan Penemuan TBC Anak (0-14 th)",     "penemuan", "TBC.06",           0,  90),
    ("IND-08", "% Pasien TBC Mengetahui Status HIV",      "hiv",      "TBC.06",           0,  85),
    ("IND-09", "% Pasien TBC-HIV Mendapat ARV",           "hiv",      "TBC.06",           0,  95),
    ("IND-10", "Cakupan TPT Kontak Serumah",              "tpt",      "TBC.15",           0,  None),
    ("IND-11", "% Penyelesaian TPT Kontak Serumah",       "tpt",      "TBC.15",           1,  None),
    ("IK-01",  "% Indeks Bakteriologis Dilakukan IK",     "ik",       "TBC.16RK",         0,  None),
    ("IK-02",  "% Indeks Klinis Dilakukan IK",            "ik",       "TBC.16RK",         0,  None),
    ("IK-03",  "% Kasus TBC Ditemukan dari IK",           "ik",       "TBC.16RK",         0,  None),
    ("IK-04",  "% Kontak Mendapat TPT",                   "ik",       "TBC.16RK",         0,  None),
]


def by_group():
    out = {k: [] for k in KELOMPOK}
    for ind in INDICATORS:
        out[ind[2]].append(ind)
    return out
