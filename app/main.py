"""Entry point — jalankan: python -m app   (dari folder aplikasioffline/)."""
import sys

from PySide6.QtCore import Qt, QCoreApplication
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from qfluentwidgets import setTheme, Theme

from .main_window import MainWindow
from .config import APP_NAME, LOGO_DIR


def main():
    # diperlukan QWebEngineView (peta) — set sebelum QApplication dibuat
    QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    _icon = LOGO_DIR / "icon.png"
    if _icon.exists():
        app.setWindowIcon(QIcon(str(_icon)))
    setTheme(Theme.AUTO)                 # ikuti tema OS (terang/gelap)
    win = MainWindow()
    win.showMaximized()          # buka memenuhi layar
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
