# Aplikasi KPI TBC Kota Bandung — mode pengembangan

Aplikasi desktop **offline** (tanpa jaringan) berbasis **PySide6 + PyQt-Fluent-Widgets**.
Mengolah ekspor SITB menjadi KPI program TBC. Acuan: [`PRD.md`](./PRD.md),
[`DOKUMEN_TEKNIS_INPUT_OUTPUT.md`](./DOKUMEN_TEKNIS_INPUT_OUTPUT.md), [`ui/STRUKTUR_MENU.md`](./ui/STRUKTUR_MENU.md).

## Struktur proyek

```
aplikasioffline/
├── app/
│   ├── main.py            # entry (QApplication + MainWindow)
│   ├── __main__.py        # `python -m app`
│   ├── main_window.py     # FluentWindow: header 3 logo + navigasi bericon
│   ├── config.py          # nama app, path data lokal (%LOCALAPPDATA%/dev)
│   ├── menu.py            # struktur menu + ikon (data)
│   ├── views.py           # halaman (Dashboard + placeholder) + LogoHeader
│   ├── kpi_catalog.py     # katalog 15 indikator (seed definisi KPI)
│   ├── db/
│   │   ├── schema.sql     # skema SQLite lengkap
│   │   └── database.py    # connect / init_db / seeding
│   └── resources/logos/   # unpad_rc3id.png + dinkes_bandung.png (placeholder)
├── requirements.txt
└── README_DEV.md
```

## Menjalankan (dev)

```bash
cd aplikasioffline
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app                        # buka jendela aplikasi
```

Database `data.db` dibuat otomatis saat pertama kali jalan di:
- Windows: `%LOCALAPPDATA%\SITB-KPI\data.db`
- macOS/Linux (dev): `~/.local/share/SITB-KPI/data.db`
- atau set variabel lingkungan `SITBKPI_DATA` untuk menentukan folder sendiri.

Cek skema database tanpa GUI:
```bash
python -m app.db.database            # buat DB uji + cetak daftar tabel & KPI
```

## Status scaffold (MVP kerangka)

- ✅ Jendela FluentWindow dengan **3 logo** (Unpad+RC3ID, Dinkes) + judul di atas.
- ✅ **Navigasi bericon** lengkap: Beranda, Impor, Manajemen Data (4 sub), Analisis KPI (4 sub),
  Visualisasi & Peta, Ekspor, Riwayat, Pengaturan (5 sub), Bantuan — posisi Atas/Scroll/Bawah.
- ✅ **Database SQLite** dibuat otomatis + definisi 15 indikator ter-seed.
- ⏳ Isi tiap halaman masih **placeholder** (diisi bertahap sesuai dokumen teknis).

## Catatan
- **Logo Dinkes** masih *placeholder* — ganti `app/resources/logos/dinkes_bandung.png` dengan logo resmi.
- **Lisensi** PyQt-Fluent-Widgets: **GPLv3 non-komersial / komersial berbayar** — tentukan model distribusi sebelum rilis.
- Aplikasi **tidak melakukan panggilan jaringan** apa pun (lihat PRD §10, prinsip zero egress).
