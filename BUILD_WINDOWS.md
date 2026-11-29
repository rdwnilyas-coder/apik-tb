# Kompilasi APIK-TB menjadi .exe (Windows)

> **Penting:** PyInstaller **tidak** bisa cross-compile. `.exe` Windows **harus
> dibangun di komputer Windows** (bukan dari macOS). Pakai PC/VM Windows, atau
> runner Windows di CI (GitHub Actions `windows-latest`).

## Prasyarat (di Windows)

1. Pasang **Python 3.11/3.12 (64-bit)** dari python.org — centang *"Add Python to PATH"*.
2. Salin seluruh folder `aplikasioffline/` ke komputer Windows.
3. Buka **PowerShell** di folder itu, lalu:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
pip install pyinstaller
```

## Build

```powershell
pyinstaller apik_tb.spec
```

Hasil: **`dist\APIK-TB\APIK-TB.exe`** (beserta folder pendukung).
Jalankan `APIK-TB.exe`. Aplikasi menulis datanya ke
`%LOCALAPPDATA%\APIK-TB\` (di luar folder program), jadi folder `dist` boleh
dipindah/di-zip.

## Distribusi

- **Paling mudah:** zip seluruh folder `dist\APIK-TB\` dan kirim. Pengguna
  cukup ekstrak lalu klik `APIK-TB.exe` (tanpa instal Python).
- **Installer rapi (opsional):** buat installer dengan **Inno Setup**
  (https://jrsoftware.org/isinfo.php) yang membungkus folder `dist\APIK-TB\`.

## Catatan teknis

- **Mode onedir** (bukan onefile) sengaja dipakai: paling andal untuk
  **QtWebEngine** (peta/grafik ECharts). Onefile bisa bikin tampilan web kosong
  & start lebih lambat.
- Aset (echarts, geojson, `faskes_bandung.json`, logo) ikut lewat
  `datas=[("app/resources","app/resources")]` di `apik_tb.spec`; kode membaca
  lewat path relatif `__file__` sehingga tetap ketemu saat di-bundle.
- Pembaca Excel **python-calamine** (modul Rust) + `openpyxl`/`xlrd` ikut
  sebagai `hiddenimports`.
- Ukuran hasil ±300–500 MB (mayoritas dari Qt + QtWebEngine) — wajar untuk
  aplikasi desktop berbasis Qt web.

## Bila peta/grafik tampil kosong setelah di-exe

QtWebEngine kurang lengkap ter-bundle. Rebuild dengan mengganti baris
`hiddenimports` di `apik_tb.spec`, tambahkan koleksi penuh PySide6:

```python
from PyInstaller.utils.hooks import collect_all
pyside_datas, pyside_bins, pyside_hidden = collect_all("PySide6")
datas += pyside_datas
# lalu tambahkan: binaries=pyside_bins, hiddenimports += pyside_hidden
```

atau jalankan sekali: `pyinstaller --collect-all PySide6 apik_tb.spec`.

## ⚠️ Lisensi

`PySide6-Fluent-Widgets` (`qfluentwidgets`) berlisensi **GPLv3** untuk versi
gratis. Mendistribusikan `.exe` berarti tunduk GPLv3 (wajib menyediakan kode
sumber), **kecuali** Anda membeli lisensi komersialnya. Pastikan status lisensi
sebelum menyebarkan ke luar.
