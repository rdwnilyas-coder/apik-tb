"""Konfigurasi aplikasi: nama, path data lokal (offline)."""
import os
from pathlib import Path

APP_NAME = "APIK-TB"
APP_FULLNAME = "Aplikasi Pemantauan Indikator Kinerja Tuberkulosis Kota Bandung"
APP_ID = "APIK-TB"
ORG = "Universitas Padjadjaran · RC3ID · Dinas Kesehatan Kota Bandung"
VERSION = "0.1.0-dev"

APP_DIR = Path(__file__).resolve().parent          # .../aplikasioffline/app
RES_DIR = APP_DIR / "resources"
LOGO_DIR = RES_DIR / "logos"


def data_dir() -> Path:
    """Direktori data pengguna (lokal, dapat ditulis). Tidak di direktori program."""
    override = os.environ.get("SITBKPI_DATA")
    if override:
        base = Path(override)
    elif os.name == "nt":                           # Windows
        base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_ID
    else:                                            # dev macOS/Linux
        base = Path.home() / ".local" / "share" / APP_ID
    base.mkdir(parents=True, exist_ok=True)
    return base


def db_path() -> Path:
    return data_dir() / "data.db"
