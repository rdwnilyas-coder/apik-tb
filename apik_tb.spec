# PyInstaller spec — APIK-TB (offline desktop)
# Jalankan DI WINDOWS:  pyinstaller apik_tb.spec
# Hasil: dist/APIK-TB/APIK-TB.exe (mode onedir, paling andal untuk QtWebEngine)
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# aset bundel: resources/web (echarts, geojson, faskes) + resources/logos
datas = [("app/resources", "app/resources")]
datas += collect_data_files("qfluentwidgets")       # ikon/qss qfluentwidgets

hiddenimports = collect_submodules("qfluentwidgets") + [
    "python_calamine", "openpyxl", "xlrd",
    "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineCore",
]

a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    excludes=["tkinter", "matplotlib", "scipy", "PyQt5", "PyQt6"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="APIK-TB",
    debug=False,
    strip=False,
    upx=False,                       # UPX sering merusak DLL Qt → matikan
    console=False,                   # aplikasi GUI (tanpa jendela konsol)
    icon="app/resources/logos/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="APIK-TB",
)
