"""Jendela utama (FluentWindow): navigasi bericon, DB. Logo tampil di Beranda,
bukan di title bar (title bar dibersihkan)."""
from PySide6.QtGui import QIcon

from qfluentwidgets import (FluentWindow, FluentIcon, NavigationItemPosition,
                            setThemeColor)

from .config import APP_NAME, LOGO_DIR, ORG, VERSION
from .menu import MENU, SUBTITLE

FOOTER_H = 32
from .views import PlaceholderPage, DashboardPage, ImportDataPage
from .pages_data import (DataRegisterPage, PembersihanPage, PenautanPage,
                         KualitasDataPage, DaftarTabelPage)
from .pages_more import (KPIAllPage, KPIGroupPage, KPI_GROUP,
                         EksporPage, RiwayatPage, DefinisiKPIPage, PemetaanKolomPage,
                         DatabaseBackupPage, PreferensiPage, AsetLokalPage, TentangPage,
                         PengaturanOverviewPage)
from .pages_viz import PetaPage, TrenPage, FaskesPage, AliranPage, CascadePage
from .db.database import init_db

# halaman fungsional khusus (selain placeholder)
SPECIAL_PAGES = {
    "beranda": DashboardPage,
    "impor": ImportDataPage,
    "data": lambda: DataRegisterPage("data"),   # induk langsung tampilkan data
    "data_tabel": DaftarTabelPage,
    "data_register": DataRegisterPage,
    "data_bersih": PembersihanPage,
    "data_link": PenautanPage,
    "data_qc": KualitasDataPage,
    # Analisis KPI
    "kpi": KPIAllPage,
    "kpi_penemuan": lambda: KPIGroupPage("kpi_penemuan", KPI_GROUP["kpi_penemuan"]),
    "kpi_hiv": lambda: KPIGroupPage("kpi_hiv", KPI_GROUP["kpi_hiv"]),
    "kpi_tpt": lambda: KPIGroupPage("kpi_tpt", KPI_GROUP["kpi_tpt"]),
    "kpi_ik": lambda: KPIGroupPage("kpi_ik", KPI_GROUP["kpi_ik"]),
    # Visualisasi
    "viz": lambda: PetaPage("viz"),
    "viz_peta": PetaPage,
    "viz_tren": TrenPage,
    "viz_faskes": FaskesPage,
    "viz_aliran": AliranPage,
    "viz_cascade": CascadePage,
    "ekspor": EksporPage,
    "riwayat": RiwayatPage,
    "pengaturan": PengaturanOverviewPage,
    "set_db": DatabaseBackupPage,
    "set_aset": AsetLokalPage,
    "set_kpi": DefinisiKPIPage,
    "set_kolom": PemetaanKolomPage,
    "set_pref": PreferensiPage,
    "tentang": TentangPage,
}

THEME_COLOR = "#1565C0"          # biru — warna sorot menu aktif
NAV_EXPAND_WIDTH = 320           # lebar panel navigasi saat terbuka

_POS = {
    "TOP": NavigationItemPosition.TOP,
    "SCROLL": NavigationItemPosition.SCROLL,
    "BOTTOM": NavigationItemPosition.BOTTOM,
}


def resolve_icon(name):
    """FluentIcon dari nama; fallback aman bila nama tak ada di versi terpasang."""
    for n in (name, "TAG", "DOCUMENT", "FOLDER", "INFO"):
        if n and hasattr(FluentIcon, n):
            return getattr(FluentIcon, n)
    return list(FluentIcon)[0]


class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        init_db()                              # siapkan data.db (offline)
        setThemeColor(THEME_COLOR)             # sorot/latar menu aktif berwarna
        self.setWindowTitle(APP_NAME)
        icon = LOGO_DIR / "icon.png"               # ikon aplikasi APIK-TB
        if not icon.exists():
            icon = LOGO_DIR / "unpad_rc3id.png"
        if icon.exists():
            self.setWindowIcon(QIcon(str(icon)))   # ikon jendela/taskbar
        self.resize(1240, 820)
        self._build_nav()
        self._tune_ui()
        self._add_logo_sidebar()
        self._add_footer()

    def _build_nav(self):
        self._pages = {}
        for key, title, icon, pos, children in MENU:
            if children:
                # induk = akordeon saja (tak bisa dipilih / tak buka halaman)
                self.navigationInterface.addItem(
                    routeKey=key, icon=resolve_icon(icon), text=title,
                    onClick=None, selectable=False, position=_POS[pos])
                for ckey, ctitle, cicon in children:
                    cpage = SPECIAL_PAGES[ckey]() if ckey in SPECIAL_PAGES else \
                        PlaceholderPage(ckey, ctitle, SUBTITLE.get(ckey, ""))
                    self._pages[ckey] = cpage
                    self.addSubInterface(cpage, resolve_icon(cicon), ctitle,
                                         position=_POS[pos], parent=key)
            else:
                page = SPECIAL_PAGES[key]() if key in SPECIAL_PAGES else \
                    PlaceholderPage(key, title, SUBTITLE.get(key, ""))
                self._pages[key] = page
                self.addSubInterface(page, resolve_icon(icon), title, _POS[pos])

    def _tune_ui(self):
        ni = self.navigationInterface
        # lebar panel navigasi (agar label tidak terpotong)
        try:
            ni.setExpandWidth(NAV_EXPAND_WIDTH)
        except Exception:
            pass
        # default: menu TERBUKA (teks tampil), bukan hanya ikon
        for attempt in (
            lambda: ni.setMinimumExpandWidth(1),
            lambda: ni.expand(False),
            lambda: ni.expand(),
        ):
            try:
                attempt()
            except Exception:
                continue
        # hilangkan tombol back/return di pojok kiri
        for attempt in (
            lambda: ni.setReturnButtonVisible(False),
            lambda: ni.panel.returnButton.setVisible(False),
        ):
            try:
                attempt(); break
            except Exception:
                continue
        self._clean_titlebar_and_buttons()

    def _add_logo_sidebar(self):
        """Logo aplikasi di bagian atas sidebar (kiri-atas), sesuai template."""
        try:
            from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel
            from PySide6.QtGui import QPixmap
            from PySide6.QtCore import Qt
            icon = LOGO_DIR / "icon.png"
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(10, 8, 10, 8)
            lb = QLabel()
            if icon.exists():
                lb.setPixmap(QPixmap(str(icon)).scaledToHeight(26, Qt.SmoothTransformation))
            h.addWidget(lb)
            h.addStretch(1)
            self.navigationInterface.addWidget("appLogo", w,
                                               position=NavigationItemPosition.TOP)
        except Exception:
            pass

    def _add_footer(self):
        """Footer full-width persisten di paling bawah (template)."""
        try:
            from PySide6.QtWidgets import QWidget, QHBoxLayout
            from qfluentwidgets import CaptionLabel
            self._footer = QWidget(self)
            self._footer.setObjectName("appFooter")
            self._footer.setStyleSheet(
                "#appFooter{background:#eef1f5;border-top:1px solid #dfe3e8;}")
            fl = QHBoxLayout(self._footer)
            fl.setContentsMargins(16, 0, 16, 0)
            lbl = CaptionLabel(f"{ORG}   ·   v{VERSION}")
            lbl.setStyleSheet("color:#78909c;")
            fl.addWidget(lbl)
            fl.addStretch(1)
            m = self.hBoxLayout.contentsMargins()
            self.hBoxLayout.setContentsMargins(m.left(), m.top(), m.right(),
                                               m.bottom() + FOOTER_H)
            self._footer.show()
            self._footer.raise_()
        except Exception:
            pass

    def resizeEvent(self, e):
        super().resizeEvent(e)
        try:
            if hasattr(self, "_footer"):
                self._footer.setGeometry(0, self.height() - FOOTER_H,
                                         self.width(), FOOTER_H)
                self._footer.raise_()
        except Exception:
            pass

    def _clean_titlebar_and_buttons(self):
        # bersihkan title bar: tanpa logo & judul (logo ada di sidebar/Beranda)
        tb = self.titleBar
        for name in ("titleLabel", "iconLabel"):
            try:
                getattr(tb, name).setVisible(False)
            except Exception:
                pass
        # pindahkan tombol jendela (min/max/close) ke KIRI (konvensi macOS).
        # FluentTitleBar menaruh tombol di `buttonLayout` (di dalam hBoxLayout) →
        # pindahkan buttonLayout ke indeks 0. Fallback: pindah tombol langsung.
        try:
            h = tb.hBoxLayout
            if hasattr(tb, "buttonLayout"):
                h.removeItem(tb.buttonLayout)
                h.insertLayout(0, tb.buttonLayout)
            else:
                for b in (tb.closeBtn, tb.minBtn, tb.maxBtn):
                    h.removeWidget(b)
                for i, b in enumerate((tb.closeBtn, tb.minBtn, tb.maxBtn)):
                    h.insertWidget(i, b)
                h.insertStretch(3, 1)
        except Exception:
            pass
