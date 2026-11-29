# PRODUCT REQUIREMENTS DOCUMENT (PRD)
## SITB KPI Desktop — Aplikasi Offline Pengolahan & Dashboard KPI TBC dari Ekspor SITB

**Versi:** 0.2 — Disesuaikan untuk konteks SITB  
**Tanggal:** 23 November 2026  
**Status:** Rancangan kebutuhan produk  
**Platform:** Windows 10/11 (64-bit)  
**Model aplikasi:** Desktop, **sepenuhnya offline (air-gapped, tanpa panggilan jaringan keluar)**  
**Lingkungan pengembangan:** Visual Studio Code

---

# 1. Ringkasan Produk

## 1.1. Deskripsi Produk

SITB KPI Desktop adalah aplikasi desktop Windows untuk **mengimpor berkas ekspor Sistem Informasi Tuberkulosis (SITB/SITK)** dalam bentuk Excel, mengolahnya menjadi indikator kinerja program TBC (KPI), menampilkannya pada **dashboard**, dan **mengekspor KPI** sesuai kebutuhan pelaporan.

Aplikasi menggunakan database lokal tertanam (*embedded database*, SQLite) sehingga bekerja tanpa instalasi atau konfigurasi server database terpisah.

Aplikasi dirancang **tanpa komunikasi jaringan keluar sistem**: tidak ada panggilan HTTP, REST API, sinkronisasi daring, maupun telemetri. Seluruh proses — impor, penguraian, perhitungan KPI, dashboard, dan ekspor — berjalan sepenuhnya di komputer pengguna. Ini sesuai kebutuhan kerahasiaan data pasien TBC dan kebijakan data Dinas Kesehatan.

SITB KPI Desktop didistribusikan sebagai satu file installer Windows (`.exe`). Pengguna dapat menentukan lokasi instalasi, membuat pintasan desktop, dan menjalankan aplikasi tanpa memasang Python atau perangkat pengembangan lain.

## 1.2. Permasalahan yang Diselesaikan

Pengelola program TBC rutin menarik ekspor dari SITB (TB.03 SO/RO, TB.06, TB.16RK, SITK 16RK, TPT/TB.15) lalu menghitung indikator secara manual di Excel: notifikasi kasus, kaskade perawatan, angka keberhasilan pengobatan, cakupan investigasi kontak, dan cakupan TPT. Proses ini memiliki kelemahan:

1. Perhitungan KPI berulang tiap periode memakan waktu.
2. Struktur ekspor SITB berlapis (header bertingkat, baris penanda, sel tergabung) menyulitkan pembacaan otomatis di Excel biasa.
3. Penautan antar-register per pasien (NIK / nomor register SITB) untuk kaskade dilakukan manual dan rawan salah.
4. Perhitungan manual rentan keliru dan sulit ditelusuri sumbernya.
5. Perubahan definisi/periode indikator memaksa pengerjaan ulang dari awal.
6. Data pasien bersifat sensitif sehingga alat bantu berbasis layanan daring tidak dapat dipakai.

SITB KPI Desktop mengatasi hal tersebut melalui alur pengolahan yang terstruktur, dapat digunakan kembali, terdokumentasi, dan **tertutup dari jaringan**.

# 2. Tujuan Produk

## 2.1. Tujuan Utama

Menyediakan aplikasi desktop Windows yang memungkinkan pengelola program TBC mengubah berkas ekspor SITB menjadi KPI terstandardisasi dan dokumen pelaporan, **tanpa bergantung pada database eksternal maupun koneksi internet, dan tanpa mengirim data ke mana pun di luar komputer pengguna**.

## 2.2. Tujuan Khusus

- Mengimpor satu atau banyak berkas ekspor SITB (`.xlsx`/`.xls`) dalam satu proses.
- Mengenali jenis register SITB secara otomatis dan mengurai header bertingkatnya dengan benar.
- Menyimpan data hasil impor secara permanen dalam SQLite, lengkap dengan sumber (berkas, sheet, baris asal).
- Menautkan catatan antar-register per pasien (NIK / nomor register SITB) untuk analisis kaskade.
- Menormalkan nilai (tanggal, wilayah, kategori) dan memfilter domisili.
- Menghitung katalog KPI TBC yang dapat dikonfigurasi (lihat 6.3), per periode dan per wilayah.
- Menampilkan dashboard ringkasan dan visualisasi KPI.
- Mengekspor KPI dan dokumen pelaporan ke Excel/CSV (PDF menyusul).
- Menyimpan riwayat impor, perhitungan, dan ekspor.
- Memasang aplikasi melalui installer Windows tanpa perangkat pengembangan.
- Memisahkan logika bisnis, antarmuka, mesin KPI, dan database agar mudah dikembangkan.

## 2.3. Indikator Keberhasilan

Produk berhasil apabila pengguna dapat menyelesaikan proses berikut tanpa bantuan perangkat pengembangan dan tanpa koneksi internet:

**Memasang aplikasi → Mengimpor ekspor SITB → Memvalidasi & menautkan data → Menghitung KPI → Melihat dashboard → Mengekspor dokumen KPI.**

Setiap proses dijalankan melalui antarmuka desktop, dengan hasil yang dapat ditelusuri ke berkas sumbernya.

# 3. Pengguna dan Lingkungan Operasional

## 3.1. Pengguna Utama

**Operator/Pengelola Program TBC (Dinas Kesehatan / Fasyankes)**

Pengguna yang menarik ekspor SITB, mengimpornya, memeriksa hasil, membaca dashboard, serta menghasilkan dokumen KPI untuk pelaporan.

**Pengelola Konfigurasi**

Pengguna yang menetapkan pemetaan kolom register, definisi/ambang KPI, cakupan wilayah, dan profil ekspor.

Pada versi MVP kedua fungsi dapat dilakukan satu pengguna Windows. Autentikasi dan hak akses internal belum menjadi kebutuhan wajib.

## 3.2. Lingkungan Operasional

| Aspek | Ketentuan awal |
|---|---|
| Sistem operasi | Windows 10/11, 64-bit |
| Penggunaan | Aplikasi desktop lokal |
| Database | SQLite tertanam |
| Koneksi internet | **Tidak digunakan sama sekali** (air-gapped) |
| Komunikasi jaringan keluar | **Tidak ada** (tanpa HTTP/REST/sinkronisasi/telemetri) |
| Instalasi | Satu file installer `.exe` |
| Direktori instalasi | Dapat dipilih pengguna |
| Penyimpanan data | Direktori data pengguna Windows (lokal) |
| Penggunaan bersama | Tidak termasuk MVP |
| Server lokal | Tidak diperlukan |

# 4. Ruang Lingkup Produk

## 4.1. Cakupan MVP (Must Have)

1. Antarmuka desktop Windows.
2. Impor beberapa berkas ekspor SITB `.xlsx`/`.xls`.
3. Pengenalan jenis register otomatis + penguraian header bertingkat SITB (termasuk baris penanda `(1) (2) (3)…` dan ekspor SITK tanpa penanda).
4. Pemilihan sheet dan pratinjau sebelum impor.
5. Validasi struktur dan isi data, penandaan baris bermasalah.
6. Penyimpanan data ke SQLite dengan jejak sumber (berkas, sheet, baris).
7. Normalisasi nilai (tanggal `dd/mm/yyyy`, nama wilayah, kategori) dan filter domisili.
8. Penautan antar-register per pasien (NIK / nomor register SITB) untuk kaskade.
9. **Mesin KPI** dengan katalog indikator TBC yang dapat dikonfigurasi (6.3).
10. **Dashboard** ringkasan + visualisasi KPI (tabel, grafik, kaskade).
11. Pemotongan waktu (bulanan/triwulanan/tahunan) dan pemfilteran wilayah (kota/kecamatan/kelurahan).
12. Ekspor KPI ke Excel `.xlsx` dan CSV, dengan profil keluaran.
13. Riwayat impor, perhitungan KPI, dan ekspor.
14. **Bekerja sepenuhnya tanpa internet dan tanpa panggilan jaringan keluar.**
15. Installer Windows, shortcut desktop, dan uninstaller.
16. Pencatatan kesalahan aplikasi (lokal).

## 4.2. Pengembangan Lanjutan (Should Have)

- Ekspor PDF dan template laporan Dinkes.
- Peta koroplet KPI per kelurahan/kecamatan (dengan aset geospasial yang dibundel secara lokal).
- Perbandingan antar-periode dan tren.
- Editor definisi KPI visual.
- Pembaruan aplikasi (paket installer baru, tetap luring).
- Pengelolaan beberapa proyek/periode.
- Deteksi anomali/kualitas data lanjutan.

## 4.3. Di Luar Ruang Lingkup MVP

Versi awal **bukan** layanan web multi-pengguna, **bukan** server database terpusat, **bukan** editor Excel lengkap, dan **bukan** klien yang terhubung langsung ke server SITB. Aplikasi **tidak melakukan integrasi API atau pertukaran data daring apa pun**; satu-satunya kanal masuk data adalah berkas ekspor SITB yang diunduh pengguna secara manual.

Aplikasi tidak membutuhkan backend lokal atau layanan Windows yang terus berjalan.

# 5. Alur Kerja Utama

## 5.1. Alur Pengolahan Data

**Ekspor SITB (Excel) → Import Engine → Validasi → Database Staging → Normalisasi & Record Linkage → Mesin KPI → Dashboard → Ekspor.**

**Tahap 1 — Impor.** Pengguna memilih satu/beberapa berkas ekspor SITB. Sistem mengenali jenis register (TB.03 SO/RO, TB.06, TB.16RK, SITK 16RK, TPT/TB.15), membaca struktur workbook, dan menampilkan daftar sheet.

**Tahap 2 — Validasi.** Sistem memeriksa pola header bertingkat dan baris penanda, nama/urutan kolom, tipe nilai, kelengkapan, serta kemungkinan duplikasi. Baris bermasalah ditampilkan beserta alasannya. Catatan truncation ekspor (mis. batas ±16.380 baris) ditandai bila terdeteksi.

**Tahap 3 — Penyimpanan Awal.** Data yang terbaca disimpan ke staging bersama sumber (berkas, sheet, baris asal, checksum).

**Tahap 4 — Normalisasi & Penautan.** Sistem menyamakan tipe (tanggal `dd/mm/yyyy`), menormalkan nama wilayah ke kelurahan/kecamatan rujukan, memfilter domisili, menurunkan tahun kohort dari prefik nomor register, dan menautkan catatan antar-register per pasien (NIK / nomor register SITB).

**Tahap 5 — Perhitungan KPI.** Mesin KPI menghitung indikator (6.3) menurut dimensi waktu (bulan/triwulan/tahun) dan wilayah (kota/kecamatan/kelurahan). Operasi dan basis denominator dicatat agar dapat ditelusuri.

**Tahap 6 — Dashboard & Pratinjau.** Pengguna melihat ringkasan KPI, kaskade, grafik tren, dan daftar data yang tidak memenuhi aturan sebelum mengekspor.

**Tahap 7 — Ekspor.** Sistem membentuk dokumen KPI sesuai profil ekspor dan menyimpannya pada direktori yang dipilih pengguna.

> Catatan: aplikasi **tidak memiliki alur integrasi daring**. Semua data berasal dari berkas yang diimpor pengguna; tidak ada tarik/kirim ke sistem luar.

# 6. Kebutuhan Fungsional

## 6.1. Manajemen File dan Impor SITB

| ID | Kebutuhan | Prioritas |
|---|---|---|
| FR-001 | Pengguna dapat memilih beberapa berkas ekspor SITB sekaligus. | Must |
| FR-002 | Sistem membaca sheet dan baris dari `.xlsx`/`.xls`. | Must |
| FR-003 | Sistem mengenali jenis register SITB secara otomatis dari pola header/sheet. | Must |
| FR-004 | Sistem mengurai header bertingkat SITB, termasuk baris penanda `(1) (2) …`, dan ekspor SITK tanpa penanda. | Must |
| FR-005 | Sistem menampilkan pratinjau data sebelum impor. | Must |
| FR-006 | Sistem memvalidasi struktur dan isi data serta menandai baris bermasalah. | Must |
| FR-007 | Sistem mencatat sumber (berkas, sheet, baris, checksum) tiap impor. | Must |
| FR-008 | Sistem mendeteksi impor ulang berkas identik. | Must |
| FR-009 | Sistem menandai indikasi truncation ekspor (jumlah baris pada batas ekspor). | Should |
| FR-010 | Pengguna dapat mengimpor dengan drag-and-drop. | Should |

**Kriteria penerimaan:** Pengguna dapat memilih minimal dua berkas ekspor SITB berbeda jenis, melihat sheet/kolomnya, menjalankan validasi, dan menyimpan hasil tanpa kehilangan informasi sumber. Berkas yang gagal dibaca ditandai jelas dan tidak merusak database yang ada.

## 6.2. Normalisasi, Penautan, dan Transformasi

| ID | Kebutuhan | Prioritas |
|---|---|---|
| FR-011 | Pemetaan nama kolom register sumber ke atribut internal baku. | Must |
| FR-012 | Normalisasi tanggal `dd/mm/yyyy`, kategori, dan nama wilayah. | Must |
| FR-013 | Filter domisili (mis. Kota Bandung) berdasarkan kolom alamat. | Must |
| FR-014 | Pencocokan kelurahan/kecamatan ke daftar wilayah rujukan (dibundel lokal). | Must |
| FR-015 | Penurunan tahun kohort dari prefik nomor register SITB. | Must |
| FR-016 | Penautan antar-register per pasien (NIK / nomor register SITB) untuk kaskade. | Must |
| FR-017 | Deduplikasi per pasien dengan kebijakan pemilihan baris yang jelas. | Must |
| FR-018 | Menyimpan konfigurasi pemetaan & aturan sebagai profil yang dapat dipakai ulang. | Must |

**Kriteria penerimaan:** Dua register berbeda (mis. TB.06 dan TB.03) dapat ditautkan per pasien dan menghasilkan kaskade yang konsisten ketika proses diulang pada sumber dan konfigurasi yang sama. Setiap baris hasil dapat ditelusuri ke sumbernya; konflik penautan memiliki kebijakan yang jelas.

## 6.3. Mesin KPI (inti produk)

Mesin menghitung katalog indikator berikut, menurut dimensi **waktu** (bulan/triwulan/tahun) dan **wilayah** (kota/kecamatan/kelurahan). Katalog bersifat **dapat dikonfigurasi** — definisi, pembilang/penyebut, dan ambang disimpan sebagai konfigurasi, bukan ditanam di antarmuka.

| ID | KPI | Ringkasan definisi |
|---|---|---|
| KPI-01 | Notifikasi kasus | Jumlah kasus terdiagnosis & tercatat per periode/wilayah (total; pecahan SO/RO, bakteriologis/klinis, baru/ulang, dewasa/anak). |
| KPI-02 | Kaskade perawatan pengobatan | Terduga → diperiksa bakteriologis → terdiagnosis → mulai pengobatan → berhasil; beserta kehilangan antar-tahap. |
| KPI-03 | Angka keberhasilan pengobatan | (Sembuh + Pengobatan lengkap) / mulai pengobatan; termasuk LTFU, meninggal, gagal, pindah. Kohort menurut triwulan registrasi dengan jendela pematangan. |
| KPI-04 | Investigasi kontak (IK) | Indeks → kontak teridentifikasi → diinvestigasi → diperiksa → sakit TBC (TB yield); kontak serumah vs erat; rujukan anak <5 th. |
| KPI-05 | Cakupan TPT | Eligible → mulai → selesai TPT. |
| KPI-06 | Durasi transisi (lag) | Statistik deskriptif T1 terduga→diagnosis, T2 diagnosis→mulai, T3/T4 mulai→hasil. |
| KPI-07 | Rate per 100.000 | KPI berbasis populasi memakai denominator populasi wilayah (aset lokal). |
| KPI-08 | Kualitas data | Kelengkapan (missing per kolom kunci), duplikasi, pelanggaran funnel (tujuan>sumber), indikasi truncation. |

| ID | Kebutuhan | Prioritas |
|---|---|---|
| FR-019 | Menghitung seluruh KPI pada 6.3 untuk data yang diimpor. | Must |
| FR-020 | Memotong KPI menurut periode (bulan/triwulan/tahun). | Must |
| FR-021 | Memotong & menggulung KPI menurut wilayah (kelurahan→kecamatan→kota). | Must |
| FR-022 | Menstratifikasi KPI (umur, jenis kelamin, tipe diagnosis, HIV, DM, riwayat, faskes). | Must |
| FR-023 | Menyediakan denominator populasi untuk KPI berbasis rate dari aset lokal. | Must |
| FR-024 | Menyimpan definisi KPI (pembilang/penyebut/ambang) sebagai konfigurasi. | Must |
| FR-025 | Menampilkan basis perhitungan tiap KPI agar dapat ditelusuri. | Must |
| FR-026 | Menghitung ulang KPI secara konsisten dari data & konfigurasi yang sama. | Must |

**Kriteria penerimaan:** Untuk kumpulan ekspor SITB yang sama, mesin menghasilkan nilai KPI yang identik pada perhitungan ulang. Tiap angka KPI dapat dibuka hingga basis barisnya (pembilang & penyebut).

## 6.4. Dashboard dan Visualisasi

| ID | Kebutuhan | Prioritas |
|---|---|---|
| FR-027 | Dashboard menampilkan ringkasan KPI utama (kartu angka) untuk periode terpilih. | Must |
| FR-028 | Visualisasi kaskade (waterfall) dan tren waktu (garis/bar). | Must |
| FR-029 | Penyaring periode dan wilayah yang berlaku ke seluruh visual. | Must |
| FR-030 | Tabel KPI terstratifikasi yang dapat diurutkan dan dicari. | Must |
| FR-031 | Peta koroplet KPI per wilayah (aset geospasial lokal). | Should |
| FR-032 | Semua visual dirender secara lokal tanpa mengambil sumber daya daring. | Must |

**Kriteria penerimaan:** Dashboard memuat KPI untuk periode/wilayah terpilih dan seluruh visual diperbarui ketika penyaring diubah, tanpa akses jaringan.

## 6.5. Ekspor Data

| ID | Kebutuhan | Prioritas |
|---|---|---|
| FR-033 | Ekspor KPI sebagai Excel `.xlsx`. | Must |
| FR-034 | Ekspor KPI sebagai CSV. | Must |
| FR-035 | Pengaturan urutan, nama kolom, dan periode/wilayah keluaran. | Must |
| FR-036 | Profil format keluaran yang dapat dipakai ulang. | Must |
| FR-037 | Pengguna menentukan direktori dan nama file hasil. | Must |
| FR-038 | Riwayat dan status ekspor tercatat. | Must |
| FR-039 | Template Excel laporan Dinkes dengan format khusus. | Should |
| FR-040 | Ekspor PDF ringkasan dashboard. | Should |

**Kriteria penerimaan:** Pengguna memilih profil ekspor, memeriksa hasil pada dashboard/pratinjau, menentukan lokasi, dan memperoleh file sesuai skema kolom yang dikonfigurasi. Format khusus Dinkes ditetapkan setelah ada contoh keluaran yang diharapkan.

## 6.6. Database Lokal

| ID | Kebutuhan | Prioritas |
|---|---|---|
| FR-041 | Sistem membuat & mengelola SQLite otomatis. | Must |
| FR-042 | Database tetap tersedia setelah aplikasi ditutup. | Must |
| FR-043 | Menyimpan riwayat impor, perhitungan KPI, dan ekspor. | Must |
| FR-044 | Backup dan restore database. | Must |
| FR-045 | Pembaruan aplikasi mempertahankan data pengguna. | Must |
| FR-046 | Migrasi skema database antarversi. | Must |

**Kriteria penerimaan:** Pengguna dapat menutup dan membuka ulang aplikasi tanpa kehilangan data. Pembaruan executable tidak menghapus database atau mengubah data tanpa prosedur migrasi.

# 7. Desain Antarmuka Pengguna

## 7.1. Struktur Halaman

| Halaman | Fungsi |
|---|---|
| Dashboard | Ringkasan KPI, kaskade, tren, dan proses terakhir untuk periode/wilayah terpilih. |
| Import Data | Memilih ekspor SITB, memilih sheet, mengenali register, dan memvalidasi. |
| Data Management | Melihat data tersimpan, sumber, status validasi & penautan per pasien. |
| KPI & Analitik | Mengatur periode/wilayah/strata, melihat tabel KPI dan definisinya. |
| Export Data | Memilih profil keluaran dan menghasilkan file KPI. |
| Settings | Mengatur database, profil pemetaan, definisi KPI, aset wilayah/populasi, backup, dan informasi aplikasi. |

> Tidak ada halaman atau pengaturan untuk koneksi/API jaringan — aplikasi tidak memiliki kanal daring.

## 7.2. Ketentuan Antarmuka

Antarmuka dikembangkan dengan PySide6 (Qt Widgets). Desain mengutamakan kejelasan alur, keterbacaan tabel/KPI, dan respons terhadap proses lama.

Operasi impor, penautan, perhitungan KPI, dan ekspor dijalankan melalui worker yang tidak memblokir thread antarmuka. Sistem menampilkan status proses, jumlah data diproses, jumlah kesalahan, dan lokasi hasil keluaran.

# 8. Arsitektur Teknis

## 8.1. Pendekatan Arsitektur

Pendekatan **modular monolith**: satu aplikasi desktop dengan modul bertanggung jawab terpisah.

**Presentation Layer** — tampilan, formulir, tabel, dialog, dashboard (PySide6).

**Application Service Layer** — alur operasi, validasi perintah, koordinasi modul, transaksi, status pemrosesan.

**Data Processing Layer** — pembacaan ekspor SITB, penguraian header bertingkat, normalisasi, penautan per pasien, pembentukan keluaran.

**KPI/Analytics Layer** — definisi & perhitungan indikator (6.3), agregasi menurut waktu/wilayah/strata, denominator populasi.

**Persistence Layer** — akses, transaksi, migrasi, dan backup SQLite melalui repository.

> **Tidak ada Integration/Network Layer.** Aplikasi tidak memuat klien HTTP dan tidak membuka soket keluar.

## 8.2. Pilihan Teknologi

| Komponen | Teknologi |
|---|---|
| Bahasa | Python |
| GUI | PySide6 |
| Database | SQLite |
| Pemrosesan Excel | pandas, openpyxl (xlrd untuk `.xls` lama) |
| Visualisasi | matplotlib tertanam / Qt Charts (render lokal) |
| Packaging executable | PyInstaller |
| Installer Windows | Inno Setup |
| Pengujian | pytest |
| Editor dan debugging | VS Code |
| Version control | Git |

**Tidak ada pustaka jaringan** (mis. `requests`/`httpx`) dalam dependensi produksi. Versi Python dan dependensi dikunci serta diuji bersama sebelum distribusi.

## 8.3. Rancangan Awal Database

Database `data.db` dengan kelompok tabel:

| Tabel | Fungsi |
|---|---|
| `import_batches` | Mencatat satu rangkaian proses impor. |
| `imported_files` | Berkas sumber, checksum, jenis register, metadata sheet. |
| `staging_rows` | Baris sumber sebelum normalisasi (dapat JSON untuk menampung variasi). |
| `normalized_records` | Hasil normalisasi ke struktur internal per register. |
| `patient_links` | Penautan antar-register per pasien (NIK / nomor register SITB). |
| `kpi_definitions` | Definisi KPI (pembilang/penyebut/ambang/dimensi). |
| `kpi_results` | Nilai KPI terhitung per periode/wilayah/strata + basis perhitungan. |
| `region_reference` | Daftar kelurahan/kecamatan rujukan + populasi (aset lokal). |
| `transform_profiles` | Aturan pemetaan & normalisasi. |
| `export_profiles` | Struktur & pengaturan format keluaran. |
| `export_jobs` | Riwayat ekspor. |
| `app_settings` | Konfigurasi umum nonrahasia. |

Database mendukung transaksi, foreign key, indeks pada kolom pencarian, dan migrasi skema terkendali. Model `normalized_records` disempurnakan setelah skema tiap register SITB dipetakan.

## 8.4. Lokasi Penyimpanan

**Direktori program:** `C:\Program Files\SITB-KPI\` (nilai bawaan, dapat diubah lewat installer).

**Direktori data pengguna:** `%LOCALAPPDATA%\SITB-KPI\` — menyimpan database, konfigurasi, aset wilayah/populasi, log, dan data operasional yang butuh izin tulis.

File database tidak disimpan di dalam executable maupun direktori instalasi yang dilindungi Windows.

# 9. Packaging dan Distribusi

## 9.1. Format Distribusi

Produk akhir: satu file `SITB-KPI-Setup.exe`, dibuat dengan Inno Setup setelah dikemas PyInstaller. Aset lokal (daftar wilayah, populasi, peta) dibundel di dalam installer agar aplikasi berfungsi penuh tanpa jaringan.

## 9.2. Kebutuhan Installer

- Pemilihan direktori instalasi.
- Shortcut Start Menu dan opsi shortcut desktop.
- Registrasi pada daftar aplikasi Windows.
- Fasilitas uninstall.
- Penggantian file program saat pembaruan.
- Perlindungan data pengguna selama instalasi dan pembaruan.

Penghapusan database saat uninstall tidak boleh diam-diam; harus melalui pilihan eksplisit.

## 9.3. Pengembangan dan Build

Pengembangan dalam virtual environment Python melalui VS Code.

**Source code → Automated testing → PyInstaller → Inno Setup → Installer Windows → Uji instalasi.**

Build produksi dibuat dan diuji pada Windows target. Code signing direkomendasikan untuk distribusi eksternal.

# 10. Kebutuhan Nonfungsional

| Aspek | Persyaratan |
|---|---|
| **Zero network egress** | Aplikasi **tidak melakukan panggilan jaringan keluar sama sekali** (tanpa HTTP/REST/sinkronisasi/telemetri). Tidak ada klien jaringan dalam dependensi produksi. |
| Offline total | Impor, penautan, perhitungan KPI, dashboard, database, dan ekspor berfungsi penuh tanpa internet. |
| Instalasi | Tidak membutuhkan Python maupun server DBMS terpisah. |
| Privasi data | Data pasien tidak pernah meninggalkan komputer pengguna. |
| Responsivitas | Antarmuka tetap dapat dipakai saat proses panjang berlangsung. |
| Integritas | Proses database memakai transaksi untuk mencegah perubahan sebagian. |
| Keandalan | Kegagalan proses tercatat dan tidak merusak data yang sudah tersimpan. |
| Keterlacakan | KPI dapat dihubungkan ke data sumber, konfigurasi, dan basis perhitungannya. |
| Pemeliharaan | Modul memiliki batas tanggung jawab dan dapat diuji terpisah. |
| Pembaruan | Data lokal tetap tersedia setelah pembaruan aplikasi. |
| Pemulihan | Pengguna dapat backup dan restore database. |

## 10.1. Kinerja

Lingkungan acuan minimum: Windows 64-bit, RAM 8 GB, SSD. Target uji awal: memproses total ±300.000 baris dari beberapa ekspor SITB (skala register TB.06 beberapa tahun) dengan menjaga respons antarmuka. Batas waktu dan ukuran maksimum ditetapkan setelah ada sampel representatif dan hasil benchmark.

## 10.2. Keamanan Data

Aplikasi memperlakukan berkas ekspor SITB sebagai sumber data tidak tepercaya: input divalidasi; kesalahan data tidak dieksekusi sebagai kode/perintah sistem. Karena aplikasi tidak memiliki kanal jaringan, permukaan serang jaringan nihil.

SQLite tidak menyediakan enkripsi bawaan. Karena data pasien bersifat sensitif, kebutuhan enkripsi saat disimpan (mis. SQLCipher) serta perlindungan direktori data ditetapkan sebelum rilis produksi.

# 11. Pengujian dan Kriteria Penerimaan MVP

## 11.1. Pengujian Fungsional

1. Impor ekspor SITB valid dan tidak valid (tiap jenis register).
2. Pengenalan register otomatis dan penguraian header bertingkat/baris penanda.
3. Impor beberapa berkas dalam satu proses.
4. Validasi kolom, tipe, kelengkapan, dan deteksi truncation.
5. Normalisasi tanggal/wilayah dan filter domisili.
6. Penautan antar-register per pasien dan deduplikasi.
7. Perhitungan tiap KPI (6.3) terhadap sampel dengan nilai harapan yang disepakati.
8. Pemotongan KPI menurut periode/wilayah/strata.
9. Dashboard dan pembaruan visual saat penyaring berubah.
10. Ekspor Excel dan CSV sesuai profil.
11. Penyimpanan dan pemulihan data SQLite.
12. **Verifikasi tidak adanya lalu lintas jaringan keluar** selama seluruh operasi.
13. Penggunaan sepenuhnya tanpa koneksi internet.

## 11.2. Pengujian Instalasi

Installer diuji pada Windows bersih tanpa Python/DBMS. Dipastikan shortcut desktop berfungsi, direktori instalasi dapat dipilih, aplikasi tercatat pada daftar aplikasi Windows, aset lokal terpasang, dan uninstall berjalan semestinya.

## 11.3. Definition of Done

- Seluruh kebutuhan prioritas Must terimplementasi.
- Pengguna menyelesaikan alur impor SITB → KPI → dashboard → ekspor melalui antarmuka.
- Nilai KPI sesuai data dan aturan uji yang disepakati, dan konsisten saat dihitung ulang.
- Data tetap tersedia setelah aplikasi ditutup dan dibuka kembali.
- Aplikasi beroperasi tanpa internet dan **terbukti tidak melakukan panggilan jaringan keluar**.
- Installer Windows terpasang pada perangkat uji bersih.
- Pembaruan aplikasi tidak menghilangkan database pengguna.
- Pengujian otomatis utama lulus tanpa kesalahan kritis.

# 12. Tahapan Pengembangan

## Fase 1 — Fondasi Aplikasi
Struktur proyek, environment, PySide6, SQLite, konfigurasi, dan kerangka pengujian.
**Hasil:** Aplikasi desktop dasar yang berjalan melalui VS Code.

## Fase 2 — Modul Impor SITB dan Database
Pengenalan register, penguraian header bertingkat/penanda, pratinjau, validasi, pencatatan sumber, staging, dan riwayat impor.
**Hasil:** Pengguna dapat mengimpor dan menyimpan beberapa ekspor SITB secara permanen.

## Fase 3 — Normalisasi, Penautan, dan Mesin KPI
Pemetaan kolom, normalisasi, filter domisili, penautan per pasien, serta perhitungan katalog KPI (6.3) menurut waktu/wilayah/strata.
**Hasil:** KPI TBC dapat dihitung konsisten dari ekspor SITB.

## Fase 4 — Dashboard dan Ekspor
Dashboard ringkasan/kaskade/tren, penyaring, tabel terstratifikasi, profil ekspor, serta ekspor Excel/CSV.
**Hasil:** Pengguna melihat KPI pada dashboard dan menghasilkan dokumen pelaporan.

## Fase 5 — Packaging dan Pengujian Akhir
Executable PyInstaller, installer Inno Setup, aset lokal dibundel, ikon/uninstaller, serta uji instalasi, pembaruan, pemulihan, dan **verifikasi nol lalu lintas jaringan**.
**Hasil:** File `SITB-KPI-Setup.exe` siap didistribusikan.

# 13. Risiko dan Mitigasi

| Risiko | Mitigasi |
|---|---|
| Struktur ekspor SITB berlapis & bervariasi | Parser header bertingkat + pengenalan register + profil pemetaan + validasi. |
| Truncation ekspor (batas baris) | Deteksi jumlah baris pada batas ekspor dan tandai pada KPI terdampak. |
| Penautan antar-register meleset | Kunci NIK/nomor register + kebijakan konflik + jejak sumber. |
| Data duplikat dari impor ulang | Checksum berkas dan aturan identifikasi record. |
| Konsumsi memori saat file besar | Pembacaan bertahap / pemrosesan berbasis database bila perlu. |
| Database rusak atau hilang | Transaksi, backup, dan restore. |
| Definisi KPI berubah | Simpan definisi KPI sebagai konfigurasi berversi. |
| Perubahan skema antarversi | Migrasi database dan pengujian pembaruan. |
| Kerahasiaan data pasien | Tanpa kanal jaringan (zero egress) + opsi enkripsi saat disimpan + perlindungan direktori data. |
| Installer tidak dikenal Windows | Code signing dan pengujian distribusi. |

# 14. Keputusan Terbuka

**D-001 — Pemetaan skema tiap register SITB.** Perlu sampel ekspor TB.03 SO/RO, TB.06, TB.16RK, SITK 16RK, TPT/TB.15 untuk memetakan nama kolom, sheet, dan pola header secara pasti.

**D-002 — Definisi & ambang KPI final.** Perlu disepakati definisi pembilang/penyebut, kohort/jendela pematangan, dan ambang tiap KPI (6.3) sesuai pedoman program.

**D-003 — Aturan penautan per pasien.** Tetapkan kunci (NIK vs nomor register), kebijakan konflik, dan penanganan NIK tidak valid.

**D-004 — Aset wilayah & populasi.** Tetapkan sumber dan vintage daftar kelurahan/kecamatan serta populasi untuk KPI rate; dibundel lokal.

**D-005 — Format keluaran & template laporan.** Perlu contoh dokumen laporan Dinkes (nama kolom, urutan, format) sebelum menetapkan profil ekspor.

**D-006 — Volume data & kinerja.** Perkirakan jumlah/ukuran berkas, jumlah baris, dan frekuensi pemrosesan untuk menetapkan strategi dan batas kinerja.

**D-007 — Keamanan penyimpanan.** Tetapkan apakah perlu enkripsi saat disimpan (SQLCipher) dan perlindungan direktori data, mengingat data pasien sensitif.

# 15. Prinsip Implementasi

1. **Zero egress / offline-penuh:** aplikasi tidak melakukan panggilan jaringan keluar; seluruh proses lokal.
2. **SITB-aware:** parser dan model data mengikuti struktur register SITB yang sebenarnya.
3. **KPI sebagai konfigurasi:** definisi indikator tidak ditanam permanen di antarmuka.
4. **Modular:** antarmuka, logika bisnis, mesin KPI, dan database dipisahkan jelas.
5. **Data persistence:** data pengguna tidak ditempatkan di direktori yang dapat tertimpa saat pembaruan.
6. **Traceability:** tiap KPI dapat ditelusuri ke data sumber dan basis perhitungannya.
7. **Reliability:** kesalahan impor/penautan/perhitungan tidak merusak data yang sudah valid.
8. **Testability:** tiap layanan utama memiliki pengujian otomatis, termasuk uji nilai KPI.
9. **Windows-ready:** hasil akhir dapat dipasang dan dijalankan tanpa lingkungan development.

---

# 16. Kesimpulan

SITB KPI Desktop dikembangkan sebagai aplikasi desktop Windows berbasis Python, PySide6, dan SQLite dengan arsitektur modular monolith, yang **berjalan sepenuhnya luring tanpa panggilan jaringan keluar**.

Aplikasi berfungsi sebagai mesin pengolahan ekspor SITB menjadi KPI program TBC: mengimpor, memvalidasi, menormalkan, menautkan antar-register per pasien, menghitung indikator, menyajikannya pada dashboard, serta mengekspor dokumen pelaporan berdasarkan definisi yang dapat dikonfigurasi.

Karena data pasien bersifat sensitif, aplikasi sengaja dirancang tanpa integrasi daring apa pun; satu-satunya kanal masuk data adalah berkas ekspor SITB yang diunduh pengguna secara manual.

Distribusi dilakukan melalui satu file installer Windows yang memungkinkan pemilihan direktori instalasi, pembuatan shortcut desktop, dan pengelolaan aplikasi melalui fasilitas Windows.

**Dokumen PRD ini menjadi dasar perancangan arsitektur perangkat lunak, desain database, kontrak modul, mesin KPI, implementasi, dan penyusunan pengujian.**

Spesifikasi pemetaan register dan definisi KPI final perlu dilengkapi menggunakan sampel ekspor SITB nyata dan kesepakatan indikator sebelum tahap implementasi mesin pengolahan.
