#!/usr/bin/env python3
"""Diagram struktur menu SITB KPI Desktop (basis PyQt-Fluent-Widgets / FluentWindow).
Render: ../../.venv/bin/python aplikasioffline/ui/build_struktur_menu.py
Output: struktur_menu.png di folder yang sama.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.dirname(os.path.abspath(__file__))
C_RAIL = "#F3F4F8"; C_TOP = "#1565C0"; C_SCROLL = "#00695C"; C_BOT = "#6A1B9A"
C_ITEM = "#FFFFFF"; C_SUB = "#EEF2F7"; C_KPI = "#E3F2FD"; C_SET = "#F3E5F5"


def rbox(ax, x, y, w, h, fc, ec, lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=1.0",
                                linewidth=lw, edgecolor=ec, facecolor=fc))


fig, ax = plt.subplots(figsize=(12.5, 8.6))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
ax.text(50, 97.5, "Struktur Menu — SITB KPI Desktop (FluentWindow / PyQt-Fluent-Widgets)",
        ha="center", va="top", fontsize=13, weight="bold", color="#263238")

# ---------- NAV RAIL (kiri) ----------
rbox(ax, 3, 6, 33, 88, C_RAIL, "#B0BEC5", 1.4)
ax.text(19.5, 92.6, "Navigasi (rail kiri)", ha="center", fontsize=10, weight="bold", color="#37474F")

# daftar item: (label, level, band)  band: T/S/B
items = [
    ("Beranda (Dashboard)", 0, "T"),
    ("Impor Data", 0, "T"),
    ("Manajemen Data", 0, "S"),
    ("Data Register", 1, "S"),
    ("Pembersihan & Deduplikasi", 1, "S"),
    ("Penautan Pasien (NIK/No.Reg)", 1, "S"),
    ("Kualitas Data", 1, "S"),
    ("Analisis KPI", 0, "S"),
    ("Penemuan Kasus & Pengobatan", 1, "S"),
    ("TBC–HIV", 1, "S"),
    ("TPT", 1, "S"),
    ("Investigasi Kontak", 1, "S"),
    ("Visualisasi & Peta", 0, "S"),
    ("Ekspor & Laporan", 0, "S"),
    ("Riwayat & Log", 0, "B"),
    ("Pengaturan", 0, "B"),
    ("Bantuan & Tentang", 0, "B"),
]
band_col = {"T": C_TOP, "S": C_SCROLL, "B": C_BOT}
band_name = {"T": "ATAS (TOP)", "S": "TENGAH (SCROLL)", "B": "BAWAH (BOTTOM)"}

top = 86.8; rh = 4.35; gap = 2.2
first_of = {}
for i, (_, _, b) in enumerate(items):
    first_of.setdefault(b, i)
# hitung y tiap item dengan jarak antar-band
ys = []
cur = top; prev_b = None
for i, (label, lvl, b) in enumerate(items):
    if prev_b is not None and b != prev_b:
        cur -= gap
    ys.append(cur); cur -= rh; prev_b = b
for i, (label, lvl, b) in enumerate(items):
    y = ys[i]
    # label band di celah atas item pertama band
    if i == first_of[b]:
        ax.text(5.2, y + rh*0.62, band_name[b], fontsize=6.8, color=band_col[b], weight="bold")
    x = 5.5 + lvl * 3.2
    w = 29.5 - lvl * 3.2
    fc = C_ITEM if lvl == 0 else C_SUB
    rbox(ax, x, y - rh*0.38, w, rh*0.76, fc, band_col[b], 1.1 if lvl == 0 else 0.8)
    # strip warna band di kiri item utama
    if lvl == 0:
        ax.add_patch(FancyBboxPatch((x+0.2, y - rh*0.33), 0.7, rh*0.66,
                    boxstyle="square,pad=0", facecolor=band_col[b], edgecolor="none"))
    ax.text(x + (1.6 if lvl == 0 else 1.0), y, ("▸ " if lvl == 1 else "") + label,
            va="center", fontsize=8 if lvl == 0 else 7.2,
            weight="bold" if lvl == 0 else "normal", color="#263238")

# ---------- Panel kanan atas: KPI → indikator ----------
rbox(ax, 40, 48, 57, 40, C_KPI, C_TOP, 1.3)
ax.text(68.5, 85.5, "Analisis KPI  →  kelompok & indikator", ha="center", fontsize=10,
        weight="bold", color=C_TOP)
kpi = [
    ("Penemuan Kasus & Pengobatan",
     "IND-01 Cakupan Penemuan (CDR) · IND-02 Enrollment SO · IND-03 TSR SO\n"
     "IND-04 Penemuan RO · IND-05 Enrollment RO · IND-06 TSR RO · IND-07 TBC Anak"),
    ("TBC–HIV", "IND-08 % Tahu Status HIV · IND-09 % TBC-HIV dapat ARV"),
    ("TPT", "IND-10 Cakupan TPT (total & per umur 0–4/5–14/≥15) · IND-11 Penyelesaian TPT"),
    ("Investigasi Kontak",
     "IK-01..04 indikator utama (IK bakteriologis/klinis, kasus dari IK, TPT)\n"
     "+ 5 indikator proses funnel (skrining→rujukan→periksa→konfirmasi→TPT)"),
]
y = 81
for title, body in kpi:
    ax.text(42, y, "• " + title, fontsize=8.3, weight="bold", color="#0D47A1")
    ax.text(43.5, y - 2.1, body, fontsize=6.9, color="#37474F", va="top")
    y -= (6.0 if "\n" in body else 4.2) + 1.6

# ---------- Panel kanan bawah: Pengaturan → submenu ----------
rbox(ax, 40, 8, 57, 36, C_SET, C_BOT, 1.3)
ax.text(68.5, 41.5, "Pengaturan  →  submenu", ha="center", fontsize=10, weight="bold", color=C_BOT)
sets = [
    ("Database & Backup", "lokasi data.db, backup/restore, migrasi skema"),
    ("Aset Lokal", "File Target & Estimasi (denominator), populasi, wilayah rujukan kelurahan/kecamatan"),
    ("Definisi KPI", "numerator/denominator/filter/kohort/target tiap indikator (dapat dikonfigurasi)"),
    ("Pemetaan Kolom Register", "template nomor kolom → nama variabel per register SITB"),
    ("Preferensi", "tema terang/gelap (Fluent), bahasa, format tanggal"),
]
y = 37.5
for title, body in sets:
    ax.text(42, y, "• " + title, fontsize=8.1, weight="bold", color="#4A148C")
    ax.text(43.5, y - 2.0, body, fontsize=6.8, color="#37474F", va="top")
    y -= 5.8

# catatan
ax.text(50, 3.2,
        "Catatan Fluent: item utama ditambah via addSubInterface(pos=TOP/SCROLL/BOTTOM); "
        "sub-item lewat NavigationTreeWidget. Tanpa kanal jaringan (offline).",
        ha="center", fontsize=7.2, style="italic", color="#546E7A")

p = os.path.join(OUT, "struktur_menu.png")
fig.savefig(p, dpi=300, bbox_inches="tight", facecolor="white")
print("tulis", p)
