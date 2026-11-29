"""Entry point untuk PyInstaller (paket dijalankan sebagai skrip biasa,
menghindari masalah relative-import saat modul jadi __main__)."""
from app.main import main

if __name__ == "__main__":
    main()
