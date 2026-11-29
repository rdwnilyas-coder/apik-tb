"""Halaman Visualisasi (ECharts/HTML offline, QWebEngineView): Peta, Tren Bulanan,
Beban Faskes, Aliran Domisili, Kaskade. Filter = tahun. Loading overlay saat Muat."""
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox

from qfluentwidgets import (TitleLabel, CaptionLabel, BodyLabel, StrongBodyLabel,
                            PrimaryPushButton, FluentIcon, IndeterminateProgressRing)

from .services import geo_viz, kpi_engine
from .db.database import connect
from .ui_util import page_title


class _VizWorker(QThread):
    done = Signal(object)
    fail = Signal(str)

    def __init__(self, build_fn, year):
        super().__init__()
        self.build_fn, self.year = build_fn, year

    def run(self):
        try:
            conn = connect()
            path = self.build_fn(conn, self.year)
            conn.close()
            self.done.emit(path)
        except Exception as e:                       # noqa: BLE001
            self.fail.emit(str(e))


class _WebVizPage(QWidget):
    TITLE = ""
    SUBTITLE = ""

    def __init__(self, object_name):
        super().__init__()
        self.setObjectName(object_name)
        self._worker = None
        from PySide6.QtWebEngineWidgets import QWebEngineView
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 12)
        lay.setSpacing(8)
        lay.addWidget(page_title(self, self.TITLE))
        lay.addWidget(CaptionLabel(self.SUBTITLE))
        top = QHBoxLayout()
        top.addWidget(BodyLabel("Tahun:"))
        self.year = QComboBox()
        self.year.setMinimumWidth(130)
        top.addWidget(self.year)
        self._extra_controls(top)          # kontrol tambahan subkelas (mis. tingkat peta)
        self.btn = PrimaryPushButton(FluentIcon.GLOBE, "Muat")   # nempel setelah dropdown terakhir
        self.btn.clicked.connect(self._load)
        top.addWidget(self.btn)
        self.status = BodyLabel("")
        top.addWidget(self.status)
        top.addStretch(1)
        lay.addLayout(top)
        self.web = QWebEngineView()
        lay.addWidget(self.web, 1)
        self.web.setHtml("<body style='font-family:sans-serif;color:#607D8B;padding:20px'>"
                         "Pilih tahun lalu klik <b>Muat</b>.</body>")

        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(247,249,252,0.92);")
        ol = QVBoxLayout(self.overlay)
        ol.setAlignment(Qt.AlignCenter)
        self.spinner = IndeterminateProgressRing()
        self.spinner.setFixedSize(56, 56)
        ol.addWidget(self.spinner, 0, Qt.AlignCenter)
        ol.addSpacing(10)
        ol.addWidget(StrongBodyLabel("Memuat visualisasi…"), 0, Qt.AlignCenter)
        self.overlay.hide()
        self._reload_years()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.overlay.isVisible():
            self.overlay.setGeometry(self.web.geometry())

    def _show_overlay(self, on):
        if on:
            self.overlay.setGeometry(self.web.geometry())
            self.overlay.show()
            self.overlay.raise_()
            try:
                self.spinner.start()
            except Exception:
                pass
        else:
            try:
                self.spinner.stop()
            except Exception:
                pass
            self.overlay.hide()

    def _reload_years(self):
        conn = connect()
        ys = kpi_engine.year_options(conn)
        conn.close()
        self.year.clear()
        self.year.addItem("Semua tahun", None)
        for y in ys:
            self.year.addItem(y, y)

    def _extra_controls(self, top):
        """Subkelas boleh menambah widget ke baris kontrol (default: tak ada)."""

    def _before_load(self):
        """Dipanggil di main thread sebelum worker (snapshot nilai kontrol GUI)."""

    def _load(self):
        self._before_load()
        self.btn.setEnabled(False)
        self.status.setText("Memuat…")
        self._show_overlay(True)
        self._worker = _VizWorker(self.build, self.year.currentData())
        self._worker.done.connect(self._on_done)
        self._worker.fail.connect(self._on_fail)
        self._worker.start()

    def _on_done(self, path):
        from PySide6.QtCore import QUrl
        self._show_overlay(False)
        self.btn.setEnabled(True)
        if not path:
            self.web.setHtml("<body style='font-family:sans-serif;color:#b71c1c;padding:20px'>"
                             "Tidak ada data (impor dulu / ganti tahun).</body>")
            self.status.setText("Kosong.")
            return
        self.web.load(QUrl.fromLocalFile(path))
        self.status.setText("Selesai.")

    def _on_fail(self, msg):
        self._show_overlay(False)
        self.btn.setEnabled(True)
        self.status.setText(f"Gagal: {msg}")

    def build(self, conn, year):
        raise NotImplementedError


class PetaPage(_WebVizPage):
    TITLE = "Peta"
    SUBTITLE = "Choropleth notifikasi TBC per wilayah — Kota Bandung (offline)."

    def __init__(self, object_name="viz_peta"):
        self._level = "kelurahan"
        super().__init__(object_name)

    def _extra_controls(self, top):
        top.addWidget(BodyLabel("Tingkat:"))
        self.lvl = QComboBox()
        self.lvl.setMinimumWidth(130)
        self.lvl.addItem("Kelurahan", "kelurahan")
        self.lvl.addItem("Kecamatan", "kecamatan")
        top.addWidget(self.lvl)

    def _before_load(self):
        self._level = self.lvl.currentData()

    def build(self, conn, year):
        d = geo_viz.notif_per_wilayah(conn, year)
        return geo_viz.render_map(d, year, self._level) if d["total"] else None


class TrenPage(_WebVizPage):
    TITLE = "Tren Bulanan"
    SUBTITLE = "Jumlah notifikasi TBC per bulan."

    def __init__(self, object_name="viz_tren"):
        super().__init__(object_name)

    def build(self, conn, year):
        s = geo_viz.notif_per_bulan(conn, year)
        return geo_viz.render_tren(s, year) if s else None


class FaskesPage(_WebVizPage):
    TITLE = "Beban Faskes"
    SUBTITLE = "Notifikasi TBC per fasyankes (terbanyak di atas)."

    def __init__(self, object_name="viz_faskes"):
        self._tipe = "Semua"
        super().__init__(object_name)

    def _extra_controls(self, top):
        top.addWidget(BodyLabel("Jenis faskes:"))
        self.tipe = QComboBox()
        self.tipe.setMinimumWidth(190)
        for t in geo_viz.FASKES_KATEGORI:
            self.tipe.addItem(t, t)
        top.addWidget(self.tipe)

    def _before_load(self):
        self._tipe = self.tipe.currentData()

    def build(self, conn, year):
        r = geo_viz.notif_per_faskes(conn, year, self._tipe)
        return geo_viz.render_faskes(r, year, self._tipe) if r else None


class AliranPage(_WebVizPage):
    TITLE = "Aliran Domisili"
    SUBTITLE = "Alur kasus dari kecamatan domisili ke fasyankes (Sankey)."

    def __init__(self, object_name="viz_aliran"):
        super().__init__(object_name)

    def build(self, conn, year):
        g = geo_viz.aliran_domisili(conn, year)
        return geo_viz.render_aliran(g, year) if g["links"] else None


class CascadePage(_WebVizPage):
    TITLE = "Kaskade"
    SUBTITLE = ("Kaskade pengobatan + investigasi kontak. "
                "Kohort menurut TAHUN REGISTRASI (bukan tahun sembuh).")

    def __init__(self, object_name="viz_cascade"):
        super().__init__(object_name)

    def build(self, conn, year):
        d = geo_viz.cascade_data(conn, year)
        return geo_viz.render_cascade(d, year) if d["terduga"] or d["ik_indeks"] else None
