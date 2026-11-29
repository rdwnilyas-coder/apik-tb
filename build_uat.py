#!/usr/bin/env python3
"""Bangun tabel UAT (User Acceptance Testing) APIK-TB per menu → Excel.
Jalankan: python build_uat.py   (butuh openpyxl)
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "UAT_APIK-TB.xlsx")

# (Menu, ID, Skenario, Langkah, Data Uji, Hasil Diharapkan)
CASES = [
    ("Aplikasi (umum)", "APP-01", "Peluncuran aplikasi", "Jalankan `python -m app`", "-",
     "Jendela APIK-TB terbuka; judul & ikon benar; tanpa error"),
    ("Aplikasi (umum)", "APP-02", "Mode offline (tanpa jaringan)", "Matikan internet lalu gunakan aplikasi", "-",
     "Seluruh fungsi berjalan; tidak ada panggilan jaringan keluar"),
    ("Aplikasi (umum)", "APP-03", "Inisialisasi database", "Buka aplikasi pertama kali", "-",
     "data.db dibuat di folder data pengguna; 14 tabel + 15 definisi KPI"),

    ("Beranda", "BRN-01", "Header logo & judul", "Buka menu Beranda", "-",
     "3 logo (Unpad+RC3ID, Kota Bandung, Dinkes) + nama lengkap aplikasi tampil"),
    ("Beranda", "BRN-02", "Kartu kelompok KPI", "Lihat Beranda", "-",
     "4 kartu kelompok (Penemuan&Pengobatan, TBC-HIV, TPT, IK) dengan jumlah indikator"),
    ("Beranda", "BRN-03", "Menu aktif berwarna", "Klik beberapa menu", "-",
     "Menu aktif berlatar biru; konten berpindah; tanpa tombol back"),

    ("Impor Data", "IMP-01", "Impor TB.06 valid", "Pilih berkas → pratinjau", "Ekspor TB.06 .xlsx",
     "Register terdeteksi 'TB.06'; pratinjau tampil; jumlah baris benar"),
    ("Impor Data", "IMP-02", "Deteksi jenis register", "Impor TB.03 SO/RO, TB.15, TB.16RK", "Ekspor tiap register",
     "Jenis register dikenali otomatis dengan benar"),
    ("Impor Data", "IMP-03", "Simpan ke database", "Klik 'Simpan ke database'", "-",
     "Baris tersimpan ke staging; tercatat di imported_files (sumber, checksum, jumlah)"),
    ("Impor Data", "IMP-04", "Berkas tidak valid", "Impor file non-SITB", "File acak .xlsx",
     "Ditolak/ditandai jelas; database yang ada tidak rusak"),
    ("Impor Data", "IMP-05", "Deteksi impor ulang", "Impor berkas identik dua kali", "File sama",
     "Terdeteksi duplikat via checksum; diberi peringatan"),
    ("Impor Data", "IMP-06", "Indikasi truncation", "Impor berkas ~16.380 baris", "Ekspor terpotong",
     "Ditandai kemungkinan terpotong (truncation)"),

    ("Manajemen Data › Data Register", "MD-01", "Lihat data tersimpan", "Buka Data Register", "-",
     "Data per register tampil beserta sumber baris (berkas/sheet/baris asal)"),
    ("Manajemen Data › Pembersihan", "MD-02", "Deduplikasi & koreksi", "Jalankan pembersihan", "-",
     "Jumlah berkurang sesuai kunci dedup; 'Sembuh'+klinis → 'Pengobatan Lengkap'"),
    ("Manajemen Data › Penautan", "MD-03", "Penautan pasien", "Tautkan antar-register", "-",
     "Catatan tertaut via NIK/No. Register; kaskade konsisten"),
    ("Manajemen Data › Kualitas Data", "MD-04", "Ringkasan kualitas", "Buka Kualitas Data", "-",
     "Tampil missing per kolom, duplikasi, pelanggaran funnel, indikasi truncation"),

    ("Analisis KPI › Penemuan & Pengobatan", "KPI-01", "Hitung IND-01..07", "Pilih periode/wilayah", "Data TB.06/03",
     "N/D/% sesuai hitung manual Kemenkes; dibandingkan target (CDR 90%, dst.)"),
    ("Analisis KPI › TBC-HIV", "KPI-02", "IND-08 & IND-09", "Hitung tahu status HIV & ARV", "Data TB.06",
     "Hasil sesuai algoritma status HIV / hasil tes / ART"),
    ("Analisis KPI › TPT", "KPI-03", "IND-10 & IND-11", "Hitung cakupan & penyelesaian TPT", "Data TB.15",
     "Benar untuk total & per kelompok umur (0-4/5-14/≥15)"),
    ("Analisis KPI › Investigasi Kontak", "KPI-04", "IK-01..04 + proses", "Hitung indikator IK", "Data TB.16RK",
     "Indikator utama & proses funnel benar"),
    ("Analisis KPI (umum)", "KPI-05", "Filter periode & wilayah", "Ubah periode & kota/kec/kelurahan", "-",
     "Nilai & tabel KPI ikut berubah sesuai filter"),
    ("Analisis KPI (umum)", "KPI-06", "Aturan kohort", "Hitung TSR SO/RO & penyelesaian TPT", "-",
     "TSR SO pakai kohort t-1; TSR RO t-2; penyelesaian TPT t-1"),
    ("Analisis KPI (umum)", "KPI-07", "Keterlacakan basis", "Buka detail satu KPI", "-",
     "Baris numerator & denominator dapat ditelusuri"),

    ("Visualisasi & Peta", "VIZ-01", "Tren waktu", "Buka Visualisasi", "-",
     "Grafik tren notifikasi/indikator per periode tampil"),
    ("Visualisasi & Peta", "VIZ-02", "Waterfall kaskade", "Lihat kaskade", "-",
     "Waterfall penemuan→enrollment→keberhasilan tampil"),
    ("Visualisasi & Peta", "VIZ-03", "Peta koroplet", "Lihat peta wilayah", "-",
     "Peta per kecamatan/kelurahan terwarnai sesuai nilai"),
    ("Visualisasi & Peta", "VIZ-04", "Filter berlaku ke semua", "Ubah filter", "-",
     "Semua visual diperbarui tanpa akses jaringan"),

    ("Ekspor & Laporan", "EXP-01", "Ekspor Excel", "Ekspor KPI ke .xlsx", "-",
     "File .xlsx terbentuk sesuai profil kolom"),
    ("Ekspor & Laporan", "EXP-02", "Ekspor CSV", "Ekspor KPI ke .csv", "-",
     "File .csv terbentuk benar"),
    ("Ekspor & Laporan", "EXP-03", "Atur keluaran", "Pilih kolom/periode/wilayah", "-",
     "Keluaran mengikuti profil yang dipilih"),
    ("Ekspor & Laporan", "EXP-04", "Riwayat ekspor", "Lihat riwayat", "-",
     "Ekspor tercatat (waktu, lokasi, status)"),

    ("Riwayat & Log", "LOG-01", "Riwayat proses", "Buka Riwayat & Log", "-",
     "Riwayat impor/perhitungan/ekspor tampil"),
    ("Riwayat & Log", "LOG-02", "Log kesalahan", "Picu error lalu cek log", "-",
     "Kesalahan tercatat; aplikasi tidak merusak data"),

    ("Pengaturan › Database & Backup", "SET-01", "Backup & restore", "Backup lalu restore data.db", "-",
     "Backup tersimpan; restore memulihkan data tanpa kehilangan"),
    ("Pengaturan › Aset Lokal", "SET-02", "Muat target & populasi", "Impor file target/estimasi & populasi", "File aset",
     "Denominator estimasi & populasi tersedia untuk KPI"),
    ("Pengaturan › Definisi KPI", "SET-03", "Lihat/ubah definisi", "Buka Definisi KPI", "-",
     "15 indikator tampil; numerator/denominator/target dapat dikonfigurasi"),
    ("Pengaturan › Pemetaan Kolom", "SET-04", "Template kolom register", "Atur pemetaan kolom", "-",
     "Template nomor kolom → nama variabel per register tersimpan"),
    ("Pengaturan › Preferensi", "SET-05", "Tema & bahasa", "Ganti tema terang/gelap", "-",
     "Tampilan berubah sesuai tema; preferensi tersimpan"),

    ("Bantuan & Tentang", "ABT-01", "Info aplikasi", "Buka Bantuan & Tentang", "-",
     "Nama, versi, afiliasi tampil"),
    ("Bantuan & Tentang", "ABT-02", "Pernyataan offline", "Lihat halaman Tentang", "-",
     "Pernyataan tanpa jaringan (zero network egress) tampil"),
]

HEAD = ["No", "Menu", "ID Uji", "Skenario", "Langkah Uji", "Data Uji",
        "Hasil Diharapkan", "Hasil Aktual", "Status", "Catatan"]
WIDTHS = [5, 30, 9, 26, 30, 16, 42, 24, 14, 22]


def build():
    wb = Workbook()
    ws = wb.active
    ws.title = "UAT APIK-TB"
    thin = Side(style="thin", color="B0B0B0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="1565C0")
    grp_fill = PatternFill("solid", fgColor="E3F2FD")

    # judul
    ws.merge_cells("A1:J1")
    c = ws["A1"]; c.value = "UAT — APIK-TB (Aplikasi Pemantauan Indikator Kinerja Tuberkulosis Kota Bandung)"
    c.font = Font(bold=True, size=13, color="0D47A1"); c.alignment = Alignment(vertical="center")
    ws.merge_cells("A2:J2")
    ws["A2"].value = "Isi kolom 'Hasil Aktual' & 'Status' saat pengujian. Status: Belum Diuji / Lulus / Gagal / Terblokir."
    ws["A2"].font = Font(italic=True, size=10, color="546E7A")

    hr = 4
    for j, h in enumerate(HEAD, 1):
        cell = ws.cell(hr, j, h)
        cell.font = Font(bold=True, color="FFFFFF"); cell.fill = head_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    for j, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[chr(64 + j)].width = w

    r = hr + 1
    prev_menu = None
    for i, (menu, cid, skn, lang, data, exp) in enumerate(CASES, 1):
        vals = [i, menu, cid, skn, lang, data, exp, "", "Belum Diuji", ""]
        for j, v in enumerate(vals, 1):
            cell = ws.cell(r, j, v)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True,
                                       horizontal="center" if j in (1, 3, 9) else "left")
            if menu != prev_menu and j == 2:
                cell.font = Font(bold=True)
        if menu.split(" › ")[0] != (prev_menu.split(" › ")[0] if prev_menu else None):
            for j in range(1, 11):
                ws.cell(r, j).fill = grp_fill
        prev_menu = menu
        r += 1

    # dropdown status
    dv = DataValidation(type="list", formula1='"Belum Diuji,Lulus,Gagal,Terblokir"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"I{hr+1}:I{r-1}")

    ws.freeze_panes = f"A{hr+1}"
    ws.auto_filter.ref = f"A{hr}:J{r-1}"
    wb.save(OUT)
    print("tulis", OUT, "|", len(CASES), "kasus uji")


if __name__ == "__main__":
    build()
