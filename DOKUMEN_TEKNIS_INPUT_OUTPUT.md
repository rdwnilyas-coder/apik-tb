# DOKUMEN TEKNIS — Alur Data SITB: Input → Proses → Output KPI

**Untuk:** SITB KPI Desktop (aplikasi offline; lihat [`PRD.md`](./PRD.md))
**Versi:** 0.1 — 24 November 2026
**Sumber definisi:** materi resmi Tim Monitoring & Evaluasi, Tim Kerja TBC Kementerian Kesehatan (folder `KPI/`, update 2026): Pemantauan Data Program TBC, Penemuan Kasus & Enrollment, TSR SO, TSR RO, TPT, Investigasi Kontak, TBC Anak, TBC HIV.

Dokumen ini menjabarkan **dari berkas ekspor SITB hingga angka KPI**, cukup rinci untuk menjadi acuan implementasi mesin pengolahan. Semua perhitungan direplikasi **secara lokal** (offline) dari register mentah — aplikasi tidak memakai layanan daring SITB.

---

## 1. Peta alur data (ringkas)

```
Berkas ekspor SITB (.xlsx/.xls)
  → [1] INGEST        : kenali register, baca sheet, petakan nomor kolom → nama variabel
  → [2] CLEAN         : buang koma tcm_sebelum, samakan format tanggal, deduplikasi per register
  → [3] DERIVE        : variabel turunan (notifikasi_tb, terkonfirmasi_tbc, tipe_diagnosis,
                         tahu_status_hiv, hiv_positif, art_final, total_tpt, status_ik, …)
  → [4] FILTER        : periode (kohort), wilayah/domisili, kelompok (umur/tipe dx/faktor risiko)
  → [5] KPI ENGINE    : hitung numerator & denominator tiap indikator
  → [6] OUTPUT        : tabel capaian (N/D/%), dibanding target, stratifikasi, visual, ekspor
```

Denominator estimasi (perkiraan insiden, perkiraan kontak serumah, dsb.) berasal dari **File Target & Indikator Program TBC** yang dibundel sebagai **aset lokal** (lihat §7).

---

## 2. INPUT — Register & laporan SITB yang dipakai

| Kode | Register/Laporan | Peran | Catatan ekspor |
|---|---|---|---|
| R1 | **TBC.06** | Register terduga → notifikasi kasus; sumber penemuan kasus, enrollment, TBC anak, status HIV/ARV | Ekspor Fasyankes/Kabkota. Versi 2026: Dashboard "Clean Data TB06" memberi variabel siap `terkonfirmasi_tbc` & `tindak_lanjut`. Offline → direplikasi (§5, IND-01). |
| R2 | **TBC.03 SO** | Hasil akhir pengobatan TB sensitif obat | Kohort **1 tahun sebelumnya** untuk TSR SO. |
| R3 | **TBC.03 RO** | Hasil akhir pengobatan TB resistan obat | Kohort **2 tahun sebelumnya** untuk TSR RO. |
| R4 | **TBC.15** | TPT individu (kontak serumah & kelompok risiko) | Cakupan TPT = tahun berjalan; penyelesaian TPT = kohort **1 tahun sebelumnya**. |
| R5 | **TBC.16RK — SITB** | Investigasi kontak (petugas) | Digabung dengan R6. |
| R6 | **TBC.16RK — SITK** | Investigasi kontak (kader) | Ditandai `sumber=SITK`, `status_ik=Sudah IK`. |
| A1 | **File Target & Indikator TBC 2024–2030** | Denominator estimasi (insiden, kontak serumah, dll.) | Bukan ekspor SITB; **aset lokal** (§7). |

**Aturan ingest umum (semua register):**
- Ekspor SITB memakai header bertingkat; baris berisi penanda `(1) (2) (3)…` menandai batas header→data. Nomor kolom pada satu baris diganti menjadi **nama variabel** baku (template nama variabel per register).
- Kolom `tcm_sebelum` sering memuat koma → **hilangkan koma** sebelum pencocokan nilai.
- Tanggal diperlakukan sebagai teks `dd/mm/yyyy` (SITK kadang `dd-mm-yyyy` → normalkan `-`→`/`).
- Ekspor SITK TB.16RK tidak memiliki baris penanda (baris 0 = header).

---

## 3. Variabel kunci per register (yang dipakai KPI)

**TBC.06 (R1):** `no_register_sitb`, `nama`, `umur`, `jk`, `prov/kab/kec/kel_pasien`, `kode_faskes`, `riwayat_pengobatan`/`tindak_lanjut`, `hasil_diagnosis`, `tipe_diagnosis`, `lokasi_anatomi`, `tcm_sebelum`, `hasil_lpa_lini1_R`, `hasil_lpa_lini1_H`, `tcm_xdr_Hlow`, `hasil_mikroskopis_1`, `hasil_mikroskopis_2`, `hasil_biakan`, `tanggal_didaftar`, `tanggal_hasil_diagnosis`, `tanggal_mulai_pengobatan`, `klasifikasi_status_hiv`, `hasil_tes_hiv`, `hiv_art`. (Versi dashboard: `terkonfirmasi_tbc`.)

**TBC.03 SO (R2):** `nomor_register_sitb`, identitas & wilayah, `tipe_diagnosis_tbc`, `lokasi_penyakit_nama`, `hasil_akhir_pengobatan`, `tanggal_mulai_pengobatan`, `tcm_sebelum`.

**TBC.03 RO (R3):** `nomor_register_sitb`, `nama_lengkap`, `umur`, `jenis_kelamin`, `propinsi_pasien`, `kabupaten_pasien`, `kriteria_terduga_tbc_ro`, `hasil_pengobatan`/`hasil_akhir_pengobatan`, `tcm_sebelum`.

**TBC.15 (R4):** `nik`, `nama_pasien`, `umur`, `jenis_kelamin`, `prov/kab/kec/kel_pasien`, `faktor_risiko`, `hasil_akhir_tpt`, `tpt_<5th`, `tpt_>=5th`, `selesai_tpt_<5th`, `selesai_tpt_>=5th`.

**TBC.16RK (R5+R6):** `provinsi`, `kabkota`, `no_reg_sitb`, `nama_kasus_indeks`, `umur`, `tipe_diagnosis`, `tgl_hasil_diagnosis`, `jenis_kasus_indeks`, `status_ik`, variabel funnel kontak (skrining/rujukan/pemeriksaan/terkonfirmasi), `tpt_<5th`, `tpt_>=5th`, `selesai_tpt_<5th`, `selesai_tpt_>=5th`, `sumber`.

---

## 4. Aturan pembersihan & deduplikasi (per register)

Deduplikasi dilakukan pada **data individu** dengan kunci berikut (identik dengan prosedur Kemenkes). Satu baris dipertahankan per kombinasi kunci.

| Register | Kunci deduplikasi |
|---|---|
| TBC.06 | nama, jk, umur, (prov,kab,kec,kel) pasien, kode_faskes, riwayat_pengobatan, hasil_diagnosis |
| TBC.03 SO | nama, jk, umur, (prov,kab,kec,kel) pasien, kode_faskes, riwayat_pengobatan, hasil_akhir_pengobatan |
| TBC.03 RO | nama_lengkap, umur, jenis_kelamin, propinsi_pasien, kabupaten_pasien, kriteria_terduga_tbc_ro, hasil_pengobatan |
| TBC.15 | nama_pasien, umur, jenis_kelamin, (prov,kab,kec,kel) pasien |
| TBC.16RK | provinsi, kabkota, no_reg_sitb, nama_kasus_indeks, umur, tipe_diagnosis, tgl_hasil_diagnosis, jenis_kasus_indeks |

**Koreksi nilai sebelum perhitungan (TB.03 SO):**
- `tipe_diagnosis_tbc` kosong → jika ada hasil laboratorium pendukung ⇒ "Terkonfirmasi bakteriologis"; jika tidak ⇒ "Terdiagnosis klinis".
- `lokasi_penyakit_nama` kosong + ada hasil lab pendukung ⇒ "TBC Paru".
- `hasil_akhir_pengobatan` = "Sembuh" **dan** `tipe_diagnosis` = "Terdiagnosis klinis" ⇒ ubah menjadi "Pengobatan Lengkap" (status "Sembuh" hanya sah untuk terkonfirmasi bakteriologis).

---

## 5. Variabel turunan (derived) — spesifikasi mesin

### 5.1 `notifikasi_tb` / `terkonfirmasi_tbc` (SO/RO + tipe diagnosis) — dari TBC.06

Inti penemuan kasus. Replikasi logika "Clean Data TB06" dari register mentah. Evaluasi **berurutan**; begitu satu baris ter-notifikasi, tandai `notifikasi_tb=1` dan tetapkan `jenis_tb` (SO/RO) & `tipe_diagnosis`.

| Aturan | Kondisi (pada `tcm_sebelum` dan hasil lab) | Hasil |
|---|---|---|
| D1 | TCM = **Rif Res** (mis. MTB Pos Rif Res (RD) INH Low/High/Sen) | **RO**, bakteriologis |
| D2 | TCM = Rif Sen **dan** TCM-XDR (H low) = RD/Resistance Detected | **RO**, bakteriologis |
| D3 | TCM = Rif Sen **dan** LPA Lini 1 (R) = RD / Res I/RI | **RO**, bakteriologis |
| D4 | TCM = Rif Sen **dan** LPA Lini 1 (R)∈{IDT,RND,blank} **dan** LPA Lini 1 (H) = RD / Res I/RI | **RO**, bakteriologis |
| D5 | TCM ∈ {Rif Sen, MTB Pos Rif Sen INH Sen, Low D, Rif Indet} **dan** TCM-XDR(Hlow)∈{RND,blank} **dan** LPA(R,H)∈{IDT,RND,blank} | **SO**, bakteriologis |
| D6 | TCM ∈ {ERROR, INVALID, NO RESULT, IDT, MTB UNR, INC, blank} **dan** hasil_biakan = positif | **SO**, bakteriologis |
| D7 | TCM ∈ {ERROR, INVALID, NO RESULT, MTB UNR, IDT, INC, blank} **dan** mikroskopis(1 atau 2) ∈ {1-9,1+,2+,3+} **dan** biakan = blank | **SO**, bakteriologis |
| D8 | `notifikasi_tb` masih blank **dan** `hasil_diagnosis` = "TBC SO" | **SO**, klinis |
| X9 | `tindak_lanjut`/`riwayat` = "Melanjutkan Pengobatan Sebelumnya" (dan versi 2026: juga "Pengobatan Pencegahan") | **dikeluarkan** dari notifikasi (`notifikasi_tb`←blank) |

**Total kasus ternotifikasi** = Σ baris dengan `notifikasi_tb=1` setelah X9. (Versi 2026 setara: filter `terkonfirmasi_tbc` ∈ {TBC SO, TBC RO} **dan** `tindak_lanjut` ∉ {Melanjutkan Pengobatan Sebelumnya, Pengobatan Pencegahan}.)

### 5.2 Variabel turunan HIV (TBC.06)
- `tahu_status_hiv = 1` bila **(a)** `klasifikasi_status_hiv` ∈ {ODHIV, Bukan ODHIV} **dan** `hasil_tes_hiv` ∈ {blank, Tidak Diketahui}; **atau (b)** `hasil_tes_hiv` ∈ {ODHIV, Bukan ODHIV} (apa pun status).
- `hiv_positif = 1` bila **(a)** `klasifikasi_status_hiv` = ODHIV **dan** `hasil_tes_hiv` ∈ {blank, Tidak Diketahui}; **atau (b)** `hasil_tes_hiv` = ODHIV.
- `art_final = 1` bila `hiv_positif = 1` **dan** `hiv_art` = "Ya".

### 5.3 Variabel turunan TPT (TBC.16RK gabungan) & IK
- `sumber` ∈ {SITB, SITK}; untuk SITK set `status_ik = "Sudah IK"`.
- `total_tpt = tpt_<5th + tpt_>=5th`; `total_selesai_tpt = selesai_tpt_<5th + selesai_tpt_>=5th`.
- Penggabungan R5+R6 dilakukan sebelum deduplikasi (kunci TB.16RK, §4).

---

## 6. OUTPUT — Katalog KPI (numerator / denominator / sumber / kohort / target)

Konstanta semua indikator = 100%. "Capaian = N/D × 100%". Dimensi keluaran: **periode** (tahun/semester/triwulan) × **wilayah** (kota/kecamatan/kelurahan) × **stratifikasi** relevan.

### A. Penemuan kasus & pengobatan

| ID | Indikator | Numerator (N) | Denominator (D) | Sumber | Periode/Kohort | Target |
|---|---|---|---|---|---|---|
| IND-01 | Cakupan penemuan TBC (CDR) | Σ kasus ternotifikasi (§5.1) | Perkiraan jumlah semua kasus TBC (insiden) | R1 + A1 | tahun/semester berjalan | 90% |
| IND-02 | Enrollment TBC SO (% mulai pengobatan) | Σ kasus (terkonfirmasi) dengan `tanggal_mulai_pengobatan` terisi | Σ kasus terkonfirmasi ternotifikasi | R1 | berjalan | 95% |
| IND-03 | TSR TBC SO | Σ TB SO "Sembuh" + "Pengobatan Lengkap" | Σ TB SO ditemukan & diobati (terdaftar TB.03 SO) | R2 | kohort **t−1** | 90% |
| IND-04 | Cakupan penemuan TBC RO | Σ kasus TBC RR/MDR (ternotifikasi RO) | Perkiraan kasus TBC RR/MDR | R1/R3 + A1 | berjalan | — |
| IND-05 | Enrollment TBC RO | Σ kasus RO yang mulai pengobatan | Σ seluruh kasus RR/MDR (TCM/konvensional) | R3 | berjalan | — |
| IND-06 | TSR TBC RO | Σ TB RO "Sembuh" + "Pengobatan Lengkap" | Σ TB RO ditemukan & diobati | R3 | kohort **t−2** | 80% |
| IND-07 | Cakupan penemuan TBC Anak | Σ kasus ternotifikasi dengan umur **0–14 th** | Perkiraan jumlah kasus TBC anak | R1 + A1 | berjalan | 90% |

### B. TBC-HIV

| ID | Indikator | N | D | Sumber | Target |
|---|---|---|---|---|---|
| IND-08 | % pasien TBC mengetahui status HIV | Σ `tahu_status_hiv=1` | Σ kasus TBC ditemukan (terkonfirmasi) | R1 | 85% (2025) |
| IND-09 | % pasien TBC-HIV mendapat ARV | Σ `art_final=1` | Σ `hiv_positif=1` | R1 | 95% |

> Catatan: indikator lama "% ODHIV baru mulai ART yang diskrining TBC" bersumber **SIHA** (di luar SITB) → **di luar ruang lingkup** aplikasi offline ini.

### C. TPT (TBC.15)

| ID | Indikator | N | D | Sumber | Kohort |
|---|---|---|---|---|---|
| IND-10 | Cakupan TPT pada total kontak serumah | Σ kontak `faktor_risiko` ∈ {Kontak Serumah, WBP} yang mendapat TPT | Perkiraan total kontak serumah memenuhi syarat TPT | R4 + A1 | berjalan |
| IND-10a–d | Cakupan TPT per umur 0–4 / 5–14 / ≥15 / kelompok risiko lain | sama, difilter `umur`/kelompok | estimasi per kelompok umur | R4 + A1 | berjalan |
| IND-11 | % penyelesaian TPT kontak serumah | Σ `hasil_akhir_tpt` = "Pengobatan Lengkap" (faktor risiko kontak serumah/WBP) | Σ kontak serumah/WBP yang mendapat TPT | R4 | kohort **t−1** |
| IND-11a–d | % penyelesaian TPT per umur | sama, difilter umur | per kelompok umur | R4 | t−1 |

### D. Investigasi Kontak (TBC.16RK gabungan SITB+SITK)

**Indikator utama IK:**

| ID | Indikator | N | D | Sumber |
|---|---|---|---|---|
| IK-01 | % indeks terkonfirmasi bakteriologis dilakukan IK | Σ indeks bakteriologis `status_ik=Sudah IK` | Σ kasus bakteriologis di wilayah kerja (internal+rujukan) | R5+R6 (∩ R1 utk D) |
| IK-02 | % indeks terdiagnosis klinis dilakukan IK | Σ indeks klinis `status_ik=Sudah IK` | Σ kasus klinis di wilayah kerja | R5+R6 (∩ R1) |
| IK-03 | % kasus TBC ditemukan dari hasil IK | Σ kasus TBC ditemukan dari IK | Total penemuan semua kasus TBC di wilayah | R5+R6 |
| IK-04 | % kontak mendapat TPT | Σ kontak mendapat TPT | Σ kontak sasaran TPT yang memenuhi kriteria | R5+R6 |

**Indikator proses IK (funnel):** (1) % kontak diskrining = diskrining/teridentifikasi; (2) % memenuhi syarat rujukan terduga = memenuhi syarat/diskrining; (3) % terduga dirujuk & diperiksa = diperiksa/memenuhi syarat; (4) % terkonfirmasi di antara yang dirujuk-diperiksa = terkonfirmasi/diperiksa; (5) % memenuhi syarat TPT = memenuhi syarat TPT/dirujuk TPT. Semua dari R5+R6.

> Denominator IK-01/IK-02 memakai jumlah kasus bakteriologis/klinis dari analisis TBC.06 (§5.1) pada periode & wilayah yang sama.

---

## 7. Aset lokal (pengganti sumber daring)

Karena aplikasi offline, dua sumber non-register dibundel sebagai aset lokal yang dapat diperbarui pengguna:
- **Target & estimasi** (A1): perkiraan insiden TBC, perkiraan kasus RO, perkiraan kasus anak, perkiraan total kontak serumah memenuhi syarat TPT, serta **target nasional** per indikator & tahun. Disimpan sebagai tabel `region_reference`/`kpi_targets` (lihat PRD §8.3).
- **Populasi wilayah** (untuk KPI berbasis rate per 100.000, bila diaktifkan).

Nilai estimasi bersifat per wilayah & per tahun; dipakai sebagai denominator IND-01/04/07/10.

---

## 8. Aturan periode & kohort (ringkas)

| Indikator | Basis periode |
|---|---|
| IND-01, IND-02, IND-04, IND-05, IND-07, IND-08, IND-09, IND-10, IK-01..04 | Periode berjalan (tahun/semester/triwulan) menurut tanggal relevan (diagnosis/registrasi). |
| IND-03 (TSR SO) | Kohort pasien **1 tahun** sebelum tahun capaian. |
| IND-06 (TSR RO) | Kohort pasien **2 tahun** sebelum tahun capaian. |
| IND-11 (penyelesaian TPT) | Kohort **1 tahun** sebelum tahun capaian. |

Pemotongan periode memakai tanggal yang tepat per register (TB.06: tanggal diagnosis/registrasi; TB.03: kohort pengobatan; TB.15: tanggal mulai TPT; TB.16RK: `tgl_hasil_diagnosis`).

---

## 9. Bentuk OUTPUT (hasil analisis)

Untuk setiap indikator × periode × wilayah, aplikasi menghasilkan:
1. **Numerator, Denominator, Capaian (%)**, serta **selisih terhadap target** (dan status tercapai/belum).
2. **Tabel KPI** terstratifikasi (umur, jenis kelamin, tipe diagnosis, wilayah, faktor risiko) yang dapat diurutkan & difilter.
3. **Visual**: kartu angka, tren waktu, waterfall kaskade (penemuan→enrollment→keberhasilan; funnel IK), serta peta per wilayah (opsional).
4. **Daftar tindak-lanjut** bergaya *Alert & Reminder* (opsional): terduga belum ada permohonan/hasil lab, RO belum mulai obat, SO diobati belum terdaftar, SO belum ada paduan obat.
5. **Ekspor**: Excel/CSV per indikator dan rekap, dengan jejak basis perhitungan (baris numerator & denominator dapat ditelusuri). Template laporan Dinkes menyusul (PRD §6.5).

---

## 10. Pemetaan ke rancangan program

| Tahap (§1) | Modul program (PRD §8.1) | Keluaran antara (SQLite) |
|---|---|---|
| INGEST | Data Processing Layer — parser register + pengenalan jenis | `imported_files`, `staging_rows` |
| CLEAN + DERIVE | Data Processing Layer — normalizer + rule `notifikasi_tb`/HIV/TPT/IK | `normalized_records`, `patient_links` |
| FILTER + KPI | KPI/Analytics Layer — definisi dari `kpi_definitions` | `kpi_results` (+ basis perhitungan) |
| OUTPUT | Presentation + Export | dashboard, `export_jobs` |

**Implikasi desain penting:**
- Mesin derivasi §5.1 (pohon keputusan SO/RO/tipe) **wajib direplikasi di aplikasi** karena offline tidak memiliki "Clean Data TB06" dari dashboard daring. Logika ini menjadi komponen inti yang diuji terhadap sampel berlabel.
- Definisi indikator (N/D/filter/kohort/target) disimpan sebagai **konfigurasi** (`kpi_definitions`), bukan ditanam di antarmuka, agar mudah diperbarui saat pedoman berubah.
- Estimasi & target (A1) adalah **aset lokal** yang dapat diganti pengguna per tahun/wilayah.

---

## 11. Hal yang perlu dikonfirmasi (sebelum implementasi)

1. **Nama variabel baku per register** — perlu template nama variabel resmi SITB (slide menyebut "ganti nomor kolom → nama variabel") untuk memetakan nomor kolom ekspor.
2. **Daftar nilai lengkap `tcm_sebelum`, LPA, mikroskopis, biakan** untuk melengkapi tabel keputusan §5.1 (RO memiliki kategori NTM tambahan).
3. **Sumber & format A1** (file target & estimasi) agar dapat dibundel dan dipetakan ke wilayah Kota Bandung.
4. **Definisi "wilayah kerja fasyankes"** untuk denominator IK-01/02 (internal + rujukan).
5. **Pembulatan & pembilang-penyebut tepi** (mis. penanganan blank, "Tidak Diketahui") agar konsisten dengan hitung manual Kemenkes.
