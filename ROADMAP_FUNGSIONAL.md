# Roadmap Pengembangan Fungsional — APIK‑TB

Pengembangan bertahap. Tiap step menghasilkan fitur yang bisa diuji (lihat `UAT_APIK-TB.xlsx`).
Acuan: `PRD.md`, `DOKUMEN_TEKNIS_INPUT_OUTPUT.md`, `ui/STRUKTUR_MENU.md`.

- [x] **Step 0 — Kerangka aplikasi.** FluentWindow, navigasi bericon (Atas/Scroll/Bawah),
  3 logo + nama **APIK‑TB**, ikon aplikasi, tema + menu aktif berwarna, database SQLite
  (14 tabel) + seed 15 definisi KPI. *(selesai)*

- [x] **Step 1 — Impor Data.** `services/ingest.py`: baca Excel, **deteksi jenis register**
  (TB.06 / TB.03 SO / TB.03 RO / TB.16RK; TB.15 individu), simpan ke `import_batches`/
  `imported_files`/`staging_rows`, **checksum + deteksi impor ulang**, flag truncation.
  GUI `ImportDataPage` (pilih → pratinjau 50 baris → simpan). *(selesai, teruji headless)*

- [ ] **Step 2 — Normalisasi & Manajemen Data.** `services/normalize.py`: nama variabel baku,
  parse tanggal `dd/mm/yyyy`, normalisasi wilayah + filter domisili, `tahun_kohort` dari prefik
  register → isi `normalized_records`. Halaman: **Data Register** (lihat data + sumber),
  **Pembersihan & Dedup** (kunci dedup per register + koreksi nilai TB.03), **Kualitas Data**
  (missing/duplikasi/pelanggaran funnel/truncation).

- [ ] **Step 3 — Penautan Pasien.** `services/linkage.py`: tautkan antar-register via
  NIK / No. Register → `patient_links`. Halaman Penautan Pasien.

- [ ] **Step 4 — Mesin KPI (inti).** `services/kpi_engine.py`: **pohon keputusan `notifikasi_tb`**
  (D1–D8, §5.1 dok teknis), turunan HIV/TPT/IK, hitung **15 indikator** per periode/wilayah/
  strata dengan aturan **kohort** (TSR SO t‑1, TSR RO t‑2, penyelesaian TPT t‑1) → `kpi_results`.
  Halaman **Analisis KPI** (4 sub): kartu N/D/% vs target + tabel terstratifikasi + filter
  periode/wilayah + telusur basis.

- [ ] **Step 5 — Aset Lokal & Target.** Muat **File Target & Estimasi** + **populasi** wilayah
  (Pengaturan › Aset Lokal) → denominator IND‑01/04/07/10 & rate.

- [ ] **Step 6 — Dashboard & Visualisasi.** Beranda: kartu KPI live. Visualisasi & Peta:
  tren waktu, waterfall kaskade, peta koroplet (filter berlaku ke semua).

- [ ] **Step 7 — Ekspor & Laporan.** `services/export.py`: profil ekspor → Excel/CSV (+PDF),
  catat `export_jobs`. Halaman Ekspor.

- [ ] **Step 8 — Pengaturan lanjut & lain‑lain.** Database & Backup (backup/restore/migrasi),
  Definisi KPI (editor), Pemetaan Kolom Register, Preferensi (tema/bahasa); Riwayat & Log;
  Bantuan & Tentang (pernyataan offline).

- [ ] **Step 9 — Pematangan.** Worker thread non‑blocking; parser **header bertingkat SITB mentah**
  + baris penanda `(1)(2)…` memakai template pemetaan kolom (keputusan D‑001); UAT penuh;
  **packaging Windows** (PyInstaller `.spec` + Inno Setup → satu `.exe`).

## Catatan teknis
- Mesin derivasi `notifikasi_tb` (Step 4) adalah komponen paling kritis — diuji terhadap sampel
  berlabel karena offline tidak punya "Clean Data TB06" dari dashboard daring.
- Layanan `services/*` sengaja non‑GUI agar **dapat diuji tanpa display** (FluentWindow tak bisa
  dijalankan headless). GUI diuji langsung di layar pengguna.
