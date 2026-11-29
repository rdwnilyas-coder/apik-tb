# Struktur Menu — SITB KPI Desktop

Basis UI: **PyQt-Fluent-Widgets** (`FluentWindow`). Diagram: [`struktur_menu.png`](./struktur_menu.png).
Navigasi memakai tiga posisi rail kiri Fluent: **TOP · SCROLL · BOTTOM**. Item utama ditambah dengan `addSubInterface(widget, icon, text, position)`; sub-item (anak) ditambah dengan `addSubInterface(childWidget, icon, text, parent=parentWidget)` (otomatis jadi `NavigationTreeWidget`).

## Pohon navigasi

```
ATAS (TOP)
├─ Beranda (Dashboard)            ringkasan KPI utama + status data terakhir
└─ Impor Data                     pilih ekspor SITB, kenali register, pratinjau, validasi

TENGAH (SCROLL)
├─ Manajemen Data
│   ├─ Data Register              lihat data tersimpan per register + sumber baris
│   ├─ Pembersihan & Deduplikasi  kunci dedup per register, koreksi nilai
│   ├─ Penautan Pasien            linkage NIK / No. Register SITB antar-register
│   └─ Kualitas Data              missing, duplikasi, pelanggaran funnel, truncation
├─ Analisis KPI
│   ├─ Penemuan Kasus & Pengobatan  IND-01 CDR · IND-02/05 Enrollment SO/RO · IND-03/06 TSR SO/RO · IND-04 Penemuan RO · IND-07 TBC Anak
│   ├─ TBC–HIV                      IND-08 tahu status HIV · IND-09 ARV
│   ├─ TPT                          IND-10 cakupan (total & per umur) · IND-11 penyelesaian
│   └─ Investigasi Kontak           IK-01..04 utama + 5 indikator proses funnel
├─ Visualisasi & Peta             tren, waterfall kaskade, koroplet per wilayah
└─ Ekspor & Laporan               profil ekspor, Excel/CSV/PDF, riwayat ekspor

BAWAH (BOTTOM)
├─ Riwayat & Log                  riwayat impor/perhitungan/ekspor + log error
├─ Pengaturan
│   ├─ Database & Backup          lokasi data.db, backup/restore, migrasi
│   ├─ Aset Lokal                 File Target & Estimasi, populasi, wilayah rujukan
│   ├─ Definisi KPI               numerator/denominator/filter/kohort/target (konfigurasi)
│   ├─ Pemetaan Kolom Register    template nomor kolom → nama variabel per register
│   └─ Preferensi                 tema terang/gelap (Fluent), bahasa, format tanggal
└─ Bantuan & Tentang              panduan, versi, pernyataan offline (zero network egress)
```

## Pemetaan menu → tahap pipeline (lihat DOKUMEN_TEKNIS_INPUT_OUTPUT.md)

| Menu | Tahap | PRD |
|---|---|---|
| Impor Data | [1] INGEST | §6.1 |
| Manajemen Data › Pembersihan, Penautan, Kualitas | [2] CLEAN, [3] DERIVE | §6.2 |
| Analisis KPI (4 sub) | [4] FILTER, [5] KPI ENGINE | §6.3 |
| Beranda · Visualisasi & Peta | [6] OUTPUT (dashboard) | §6.4 |
| Ekspor & Laporan | [6] OUTPUT (ekspor) | §6.5 |
| Pengaturan › Database/Aset/Definisi/Pemetaan | konfigurasi & persistence | §6.6, §8.3 |

## Catatan implementasi (Fluent)

- Setiap menu = satu `QWidget` interface dengan `objectName` unik (wajib di Fluent untuk routing).
- **Analisis KPI**: 4 sub-halaman; tiap halaman memuat indikator kelompoknya sebagai **kartu KPI** (N/D/%, status vs target) + **tabel terstratifikasi** + **grafik**. Penyaring **Periode** & **Wilayah** (kota/kecamatan/kelurahan) diletakkan di header bersama (mis. `CommandBar`) agar berlaku lintas indikator.
- **Beranda** menampilkan ringkasan lintas kelompok + pintasan ke halaman detail.
- **Pengaturan** memakai pola `SettingCardGroup`/`ScrollArea` Fluent untuk kelima submenu.
- **Tanpa kanal jaringan**: tidak ada menu/aksi daring; "Bantuan & Tentang" mencantumkan pernyataan offline.
- Dukungan **tema terang/gelap** bawaan Fluent lewat `setTheme(Theme.AUTO/LIGHT/DARK)` di Preferensi.

> ⚠ Lisensi PyQt-Fluent-Widgets: **GPLv3 (non-komersial)** / komersial berbayar — putuskan model distribusi aplikasi sebelum rilis.
