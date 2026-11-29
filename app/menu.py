"""Definisi struktur menu sebagai data (acuan ui/STRUKTUR_MENU.md).
Nama ikon = anggota FluentIcon (string); di-resolve aman di main_window.resolve_icon.
position: TOP | SCROLL | BOTTOM (posisi rail FluentWindow).
children: sub-halaman (NavigationTreeWidget).
"""

# (key, judul, nama_ikon, position, [children: (key, judul, nama_ikon)])
MENU = [
    ("beranda", "Beranda", "HOME", "TOP", []),
    ("impor", "Impor Data", "DOWNLOAD", "TOP", []),

    ("data", "Manajemen Data", "FOLDER", "SCROLL", [
        ("data_register", "Data Register", "DOCUMENT"),
        ("data_tabel", "Daftar Tabel", "TILES"),
        ("data_bersih", "Pembersihan & Dedup.", "BRUSH"),
        ("data_link", "Penautan Pasien", "LINK"),
        ("data_qc", "Kualitas Data", "CERTIFICATE"),
    ]),
    ("kpi", "Analisis KPI", "PIE_SINGLE", "SCROLL", [
        ("set_kpi", "Definisi KPI", "EDIT"),
        ("kpi_penemuan", "Penemuan & Pengobatan", "MARKET"),
        ("kpi_hiv", "TBC-HIV", "HEART"),
        ("kpi_tpt", "TPT", "CERTIFICATE"),
        ("kpi_ik", "Investigasi Kontak", "PEOPLE"),
    ]),
    ("viz", "Visualisasi", "GLOBE", "SCROLL", [
        ("viz_peta", "Peta", "GLOBE"),
        ("viz_tren", "Tren Bulanan", "MARKET"),
        ("viz_faskes", "Beban Faskes", "LIBRARY"),
        ("viz_aliran", "Aliran Domisili", "SEND"),
        ("viz_cascade", "Kaskade", "SHARE"),
    ]),
    ("ekspor", "Ekspor & Laporan", "SAVE_AS", "SCROLL", []),

    ("riwayat", "Riwayat & Log", "HISTORY", "BOTTOM", []),
    ("pengaturan", "Pengaturan", "SETTING", "BOTTOM", [
        ("set_db", "Database & Backup", "SAVE"),
        ("set_aset", "Aset Lokal", "FOLDER"),
        ("set_kolom", "Pemetaan Kolom", "DICTIONARY"),
        ("set_pref", "Preferensi", "PALETTE"),
    ]),
    ("tentang", "Bantuan & Tentang", "INFO", "BOTTOM", []),
]

# subtitle penjelas per halaman (opsional, untuk placeholder)
SUBTITLE = {
    "beranda": "Ringkasan KPI utama & status data terakhir",
    "impor": "Impor berkas ekspor SITB (.xlsx/.xls), kenali register, validasi",
    "data_tabel": "Daftar tabel/register dengan tahun; klik untuk melihat isi tabel",
    "data_register": "Data tersimpan per register beserta sumber baris",
    "data_bersih": "Deduplikasi per register & koreksi nilai",
    "data_link": "Penautan antar-register per pasien (NIK / No. Register SITB)",
    "data_qc": "Kelengkapan, duplikasi, pelanggaran funnel, indikasi truncation",
    "kpi_penemuan": "IND-01..07: CDR, Enrollment, TSR, Penemuan RO, TBC Anak",
    "kpi_hiv": "IND-08 tahu status HIV · IND-09 ARV",
    "kpi_tpt": "IND-10 cakupan TPT · IND-11 penyelesaian TPT",
    "kpi_ik": "IK-01..04 indikator utama + indikator proses funnel",
    "viz": "Peta, tren bulanan, beban faskes, aliran domisili",
    "viz_peta": "Choropleth notifikasi per kelurahan",
    "viz_tren": "Tren notifikasi per bulan",
    "viz_faskes": "Notifikasi per fasyankes",
    "viz_aliran": "Aliran kasus kecamatan domisili → faskes",
    "viz_cascade": "Kaskade pengobatan + IK (kohort tahun registrasi)",
    "ekspor": "Profil ekspor, Excel/CSV/PDF, riwayat ekspor",
    "riwayat": "Riwayat impor/perhitungan/ekspor + log kesalahan",
    "set_db": "Lokasi data.db, backup/restore, migrasi skema",
    "set_aset": "File target & estimasi, populasi, wilayah rujukan",
    "set_kpi": "Definisi numerator/denominator/filter/kohort/target",
    "set_kolom": "Template nomor kolom → nama variabel per register",
    "set_pref": "Tema terang/gelap, bahasa, format tanggal",
    "tentang": "Panduan, versi, pernyataan offline (tanpa jaringan)",
}
