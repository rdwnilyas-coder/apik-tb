-- Skema database SITB KPI Desktop (SQLite). Offline, tanpa jaringan.
-- Semua tabel IF NOT EXISTS agar aman dijalankan berulang.
PRAGMA foreign_keys = ON;

-- ---------- Versi skema (migrasi) ----------
CREATE TABLE IF NOT EXISTS schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ---------- Impor ----------
CREATE TABLE IF NOT EXISTS import_batches (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    note        TEXT
);

CREATE TABLE IF NOT EXISTS imported_files (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id      INTEGER REFERENCES import_batches(id) ON DELETE CASCADE,
    path          TEXT NOT NULL,
    filename      TEXT NOT NULL,
    checksum      TEXT,                 -- deteksi impor ulang file identik
    register_type TEXT,                 -- TB06 | TB03_SO | TB03_RO | TB15 | TB16RK_SITB | TB16RK_SITK
    sheet         TEXT,
    n_rows        INTEGER,
    truncated     INTEGER DEFAULT 0,    -- indikasi truncation ekspor
    imported_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_files_checksum ON imported_files(checksum);
CREATE INDEX IF NOT EXISTS ix_files_register ON imported_files(register_type);

-- ---------- Staging (baris sumber sebelum normalisasi) ----------
CREATE TABLE IF NOT EXISTS staging_rows (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id       INTEGER REFERENCES imported_files(id) ON DELETE CASCADE,
    register_type TEXT,
    row_index     INTEGER,              -- nomor baris asal di sumber
    data_json     TEXT                  -- isi baris mentah (JSON) utk menampung variasi struktur
);
CREATE INDEX IF NOT EXISTS ix_staging_file ON staging_rows(file_id);

-- ---------- Hasil normalisasi per register ----------
CREATE TABLE IF NOT EXISTS normalized_records (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id         INTEGER REFERENCES imported_files(id) ON DELETE CASCADE,
    register_type   TEXT,
    no_register     TEXT,               -- no_register_sitb / nomor_register_sitb
    nik             TEXT,
    nama            TEXT,
    umur            INTEGER,
    jk              TEXT,
    kabupaten       TEXT,
    kecamatan       TEXT,
    kelurahan       TEXT,
    faskes          TEXT,
    jenis_tb        TEXT,               -- SO | RO
    tipe_dx         TEXT,               -- Bakteriologis | Klinis
    tahun_kohort    INTEGER,
    tgl_daftar      TEXT,
    tgl_diagnosis   TEXT,
    tgl_mulai       TEXT,
    tgl_hasil       TEXT,
    hasil_akhir     TEXT,               -- Sembuh | Pengobatan Lengkap | ...
    notifikasi_tb   INTEGER DEFAULT 0,  -- hasil mesin derivasi (§5.1 dok teknis)
    flags_json      TEXT,               -- variabel turunan tambahan (hiv_positif, art_final, dst.)
    data_json       TEXT                -- salinan atribut lengkap
);
CREATE INDEX IF NOT EXISTS ix_norm_register ON normalized_records(register_type);
CREATE INDEX IF NOT EXISTS ix_norm_noreg ON normalized_records(no_register);
CREATE INDEX IF NOT EXISTS ix_norm_nik ON normalized_records(nik);
CREATE INDEX IF NOT EXISTS ix_norm_wil ON normalized_records(kecamatan, kelurahan);
CREATE INDEX IF NOT EXISTS ix_norm_kohort ON normalized_records(tahun_kohort);

-- ---------- Penautan pasien antar-register ----------
CREATE TABLE IF NOT EXISTS patient_links (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_key   TEXT NOT NULL,        -- kunci kanonik (NIK / no_register)
    nik           TEXT,
    no_register   TEXT,
    register_type TEXT,
    record_id     INTEGER REFERENCES normalized_records(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_link_key ON patient_links(patient_key);

-- ---------- Referensi wilayah + populasi ----------
CREATE TABLE IF NOT EXISTS region_reference (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    level      TEXT,                    -- kota | kecamatan | kelurahan
    kode       TEXT,
    nama       TEXT,
    kecamatan  TEXT,
    populasi   INTEGER
);
CREATE INDEX IF NOT EXISTS ix_region_level ON region_reference(level);

-- ---------- Definisi KPI (dapat dikonfigurasi) ----------
CREATE TABLE IF NOT EXISTS kpi_definitions (
    indikator_id    TEXT PRIMARY KEY,   -- IND-01 .. IK-04
    nama            TEXT NOT NULL,
    kelompok        TEXT,               -- Penemuan & Pengobatan | TBC-HIV | TPT | Investigasi Kontak
    numerator_desc  TEXT,
    denominator_desc TEXT,
    sumber          TEXT,
    kohort_offset   INTEGER DEFAULT 0,  -- 0=berjalan, 1=t-1, 2=t-2
    target_pct      REAL,
    config_json     TEXT,
    aktif           INTEGER DEFAULT 1
);

-- ---------- Target & estimasi denominator (aset lokal) ----------
CREATE TABLE IF NOT EXISTS kpi_targets (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    indikator_id   TEXT REFERENCES kpi_definitions(indikator_id) ON DELETE CASCADE,
    tahun          INTEGER,
    wilayah_level  TEXT,
    wilayah_kode   TEXT,
    estimasi_denom REAL,                -- perkiraan insiden/kontak/dsb.
    target_pct     REAL
);
CREATE INDEX IF NOT EXISTS ix_target_ind ON kpi_targets(indikator_id, tahun);

-- ---------- Hasil perhitungan KPI ----------
CREATE TABLE IF NOT EXISTS kpi_results (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    indikator_id  TEXT REFERENCES kpi_definitions(indikator_id) ON DELETE CASCADE,
    periode       TEXT,                 -- mis. 2025 / 2025-S1 / 2025-Q1 / 2025-07
    wilayah_level TEXT,
    wilayah_kode  TEXT,
    numerator     REAL,
    denominator   REAL,
    capaian_pct   REAL,
    basis_json    TEXT,                 -- jejak basis perhitungan (dapat ditelusuri)
    computed_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_result_key ON kpi_results(indikator_id, periode, wilayah_level, wilayah_kode);

-- ---------- Profil ----------
CREATE TABLE IF NOT EXISTS transform_profiles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    register_type TEXT,
    config_json   TEXT
);
CREATE TABLE IF NOT EXISTS export_profiles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    config_json TEXT
);
CREATE TABLE IF NOT EXISTS export_jobs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id  INTEGER REFERENCES export_profiles(id) ON DELETE SET NULL,
    path        TEXT,
    status      TEXT,
    log         TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ---------- Pengaturan umum ----------
CREATE TABLE IF NOT EXISTS app_settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
