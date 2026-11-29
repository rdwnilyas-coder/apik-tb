"""Halaman di bawah Manajemen Data: Analisis KPI, Visualisasi, Ekspor, Riwayat,
Pengaturan (+5 sub), Bantuan & Tentang.

KPI otomatis (perhitungan) menyusul di Step 4; di sini Analisis KPI menampilkan
katalog indikator (definisi/sumber/kohort/target) dari basis data.
"""
import pandas as pd
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QComboBox,
                               QTableWidget, QTableWidgetItem, QAbstractItemView,
                               QFileDialog, QHeaderView)

from qfluentwidgets import (TitleLabel, CaptionLabel, BodyLabel, StrongBodyLabel,
                            PushButton, PrimaryPushButton, FluentIcon, CardWidget,
                            InfoBar, InfoBarPosition, setTheme, Theme,
                            IndeterminateProgressRing, MessageBox, TransparentToolButton)

from .services import store, kpi_engine, geo_viz
from .db.database import connect
from .ui_util import fit_columns, page_title
from .config import APP_NAME, APP_FULLNAME, ORG, VERSION, db_path

_NOEDIT = QAbstractItemView.NoEditTriggers
_KOHORT = {0: "berjalan", 1: "t-1", 2: "t-2"}
KPI_GROUP = {"kpi_penemuan": "Penemuan Kasus & Pengobatan", "kpi_hiv": "TBC-HIV",
             "kpi_tpt": "TPT", "kpi_ik": "Investigasi Kontak"}


def _toast(parent, text, err=False, title="APIK-TB"):
    (InfoBar.error if err else InfoBar.success)(
        title, text, duration=5000, position=InfoBarPosition.TOP, parent=parent)


def _fill(table, headers, rows):
    table.clear()
    table.setColumnCount(len(headers))
    table.setRowCount(len(rows))
    table.setHorizontalHeaderLabels(headers)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            table.setItem(i, j, QTableWidgetItem("" if v is None else str(v)))
    fit_columns(table)


class _TablePage(QWidget):
    """Halaman tabel baca-saja dengan tombol muat ulang. provider(conn)->(headers,rows)."""

    def __init__(self, object_name, title, subtitle, provider, note=None, on_click=None):
        super().__init__()
        self.setObjectName(object_name)
        self._provider = provider
        self._on_click = on_click
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, title))
        lay.addWidget(CaptionLabel(subtitle))
        top = QHBoxLayout()
        btn = PushButton(FluentIcon.SYNC, "Muat ulang")
        btn.clicked.connect(self._refresh)
        top.addWidget(btn)
        top.addStretch(1)
        lay.addLayout(top)
        self.table = QTableWidget()
        self.table.setEditTriggers(_NOEDIT)
        self.table.setAlternatingRowColors(True)
        if on_click:
            self.table.setSelectionBehavior(QTableWidget.SelectRows)
            self.table.cellClicked.connect(lambda r, _c: on_click(self.table, r))
        lay.addWidget(self.table, 1)
        if note:
            lay.addWidget(CaptionLabel(note))
        self._refresh()

    def _refresh(self):
        conn = connect()
        headers, rows = self._provider(conn)
        conn.close()
        _fill(self.table, headers, rows)


# ---------- providers ----------
def _kpi_rows(conn, kelompok=None):
    defs = store.kpi_definitions(conn, kelompok)
    rows = [[d["indikator_id"], d["nama"], d["kelompok"], d["sumber"],
             _KOHORT.get(d["kohort_offset"], d["kohort_offset"]),
             "-" if d["target_pct"] is None else f"{d['target_pct']:g}%"] for d in defs]
    return ["ID", "Indikator", "Kelompok", "Sumber", "Kohort", "Target"], rows


def _fmt(n):
    return "-" if n is None else f"{n:,}"


class _KpiWorker(QThread):
    done = Signal(object, object)   # R, defs
    fail = Signal(str)

    def __init__(self, group, year, mode="normal"):
        super().__init__()
        self.group, self.year, self.mode = group, year, mode

    def run(self):
        try:
            conn = connect()
            defs = store.kpi_definitions(conn, self.group)
            R = kpi_engine.compute_all(conn, self.year, self.mode)
            conn.close()
            self.done.emit(R, defs)
        except Exception as e:  # noqa: BLE001
            self.fail.emit(str(e))


class KPIComputePage(QWidget):
    """Hitung & tampilkan capaian KPI (N/D/%/target/status) dari data terimpor."""

    def __init__(self, object_name, title, group_label=None):
        super().__init__()
        self.setObjectName(object_name)
        self._group = group_label
        self._last = None
        self._worker = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, title))
        lay.addWidget(CaptionLabel("Pilih tahun (sesuai ketersediaan data) lalu 'Hitung KPI'. "
                                   "Setelah dihitung, hasil bisa diekspor ke Excel."))
        top = QHBoxLayout()
        top.addWidget(BodyLabel("Tahun:"))
        self.year = QComboBox()
        self.year.setMinimumWidth(130)
        top.addWidget(self.year)
        top.addWidget(BodyLabel("Mode:"))
        self.mode = QComboBox()
        self.mode.setMinimumWidth(250)
        self.mode.addItem("Non-kaskade (periode kejadian)", "normal")
        self.mode.addItem("Kaskade (kohort tahun registrasi)", "cascade")
        self.mode.setToolTip("Kaskade: mulai & sembuh dihitung pada tahun pasien "
                             "mula-mula teregistrasi (hasil lintas-tahun tetap di kohort awal).")
        top.addWidget(self.mode)
        self.btn = PrimaryPushButton(FluentIcon.PLAY, "Hitung KPI")
        self.btn.clicked.connect(self._compute)
        top.addWidget(self.btn)
        self.btn_exp = PushButton(FluentIcon.SAVE, "Ekspor Excel")
        self.btn_exp.setEnabled(False)
        self.btn_exp.clicked.connect(self._export)
        top.addWidget(self.btn_exp)
        self.btn_ref = PushButton(FluentIcon.SYNC, "Muat Ulang Tahun")
        self.btn_ref.clicked.connect(self._reload_years)
        top.addWidget(self.btn_ref)
        self.status = BodyLabel("")
        top.addWidget(self.status)
        top.addStretch(1)
        lay.addLayout(top)
        self.table = QTableWidget()
        self.table.setEditTriggers(_NOEDIT)
        self.table.setAlternatingRowColors(True)
        lay.addWidget(self.table, 1)

        # overlay loading menutupi area tabel saat menghitung
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(247,249,252,0.92);")
        ol = QVBoxLayout(self.overlay)
        ol.setAlignment(Qt.AlignCenter)
        self.spinner = IndeterminateProgressRing()
        self.spinner.setFixedSize(56, 56)
        ol.addWidget(self.spinner, 0, Qt.AlignCenter)
        ol.addSpacing(10)
        ol.addWidget(StrongBodyLabel("Menghitung KPI\u2026"), 0, Qt.AlignCenter)
        self.overlay.hide()

        self._reload_years()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.overlay.isVisible():
            self.overlay.setGeometry(self.table.geometry())

    def _show_overlay(self, on):
        if on:
            self.overlay.setGeometry(self.table.geometry())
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
        years = kpi_engine.year_options(conn)
        conn.close()
        cur = self.year.currentText()
        self.year.clear()
        self.year.addItem("Semua tahun", None)
        for y in years:
            self.year.addItem(y, y)
        i = self.year.findText(cur)
        if i >= 0:
            self.year.setCurrentIndex(i)

    def _compute(self):
        self.btn.setEnabled(False)
        self.btn_exp.setEnabled(False)
        self.status.setText("Menghitung\u2026")
        self._show_overlay(True)
        self._worker = _KpiWorker(self._group, self.year.currentData(), self.mode.currentData())
        self._worker.done.connect(self._on_done)
        self._worker.fail.connect(self._on_fail)
        self._worker.start()

    def _on_done(self, R, defs):
        year = self.year.currentData()
        headers = ["ID", "Indikator", "Numerator", "Denominator", "Capaian",
                   "Target", "Status", "Catatan"]
        rows = []
        for d in defs:
            r = R.get(d["indikator_id"], {})
            pct, tgt = r.get("pct"), d["target_pct"]
            if pct is not None and tgt is not None:
                status = "tercapai" if pct >= tgt else "belum"
            else:
                status = "-"
            rows.append([d["indikator_id"], d["nama"], _fmt(r.get("N")), _fmt(r.get("D")),
                         f"{pct}%" if pct is not None else "-",
                         f"{tgt:g}%" if tgt is not None else "-", status, r.get("catatan", "")])
        _fill(self.table, headers, rows)
        self._last = (headers, rows, year)
        self._show_overlay(False)
        self.btn_exp.setEnabled(True)
        self.btn.setEnabled(True)
        m = "kaskade" if self.mode.currentData() == "cascade" else "periode"
        self.status.setText(f"Selesai (tahun: {year or 'semua'} · {m}).")

    def _on_fail(self, msg):
        self._show_overlay(False)
        self.btn.setEnabled(True)
        self.status.setText(f"Gagal: {msg}")

    def _export(self):
        if not self._last:
            return
        headers, rows, year = self._last
        path, _ = QFileDialog.getSaveFileName(
            self, "Simpan hasil KPI", f"kpi_{year or 'semua'}.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        try:
            pd.DataFrame(rows, columns=headers).to_excel(path, index=False)
        except Exception as e:  # noqa: BLE001
            _toast(self, f"Gagal ekspor: {e}", err=True)
            return
        _toast(self, f"Hasil KPI diekspor: {path}")


def KPIAllPage():
    return KPIComputePage("kpi", "Analisis KPI (semua indikator)")


def KPIGroupPage(object_name, label):
    return KPIComputePage(object_name, f"KPI — {label}", label)


class VisualisasiPage(QWidget):
    """Peta choropleth kelurahan + grafik kecamatan (ECharts offline, QWebEngineView)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("viz")
        from PySide6.QtWebEngineWidgets import QWebEngineView
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 12)
        lay.setSpacing(8)
        lay.addWidget(page_title(self, "Visualisasi & Peta"))
        lay.addWidget(CaptionLabel("Peta notifikasi TBC per kelurahan + grafik per kecamatan "
                                   "(offline). Pilih tahun lalu 'Muat'."))
        top = QHBoxLayout()
        top.addWidget(BodyLabel("Tahun:"))
        self.year = QComboBox()
        self.year.setMinimumWidth(130)
        top.addWidget(self.year)
        self.btn = PrimaryPushButton(FluentIcon.GLOBE, "Muat Peta & Grafik")
        self.btn.clicked.connect(self._load)
        top.addWidget(self.btn)
        self.status = BodyLabel("")
        top.addWidget(self.status)
        top.addStretch(1)
        lay.addLayout(top)
        self.web = QWebEngineView()
        lay.addWidget(self.web, 1)
        self.web.setHtml("<body style='font-family:sans-serif;color:#607D8B;padding:20px'>"
                         "Klik <b>Muat Peta &amp; Grafik</b> untuk menampilkan peta choropleth "
                         "notifikasi TBC per kelurahan.</body>")
        self._reload_years()

    def _reload_years(self):
        conn = connect()
        years = kpi_engine.year_options(conn)
        conn.close()
        self.year.clear()
        self.year.addItem("Semua tahun", None)
        for y in years:
            self.year.addItem(y, y)

    def _load(self):
        from PySide6.QtCore import QUrl
        self.status.setText("Memuat…")
        year = self.year.currentData()
        try:
            conn = connect()
            d = geo_viz.notif_per_wilayah(conn, year)
            conn.close()
        except Exception as e:  # noqa: BLE001
            self.status.setText(f"Gagal: {e}")
            return
        if d["total"] == 0:
            self.web.setHtml("<body style='font-family:sans-serif;color:#b71c1c;padding:20px'>"
                             "Tidak ada data notifikasi (impor TB.06 dulu / ganti tahun).</body>")
            self.status.setText("Kosong.")
            return
        path = geo_viz.render_html(d, year)
        self.web.load(QUrl.fromLocalFile(path))
        self.status.setText(f"{d['total']:,} kasus · {len(d['by_desa'])} kelurahan · "
                            f"{len(d['by_kec'])} kecamatan.")


def RiwayatPage():
    def prov(conn):
        imp = [["IMPOR", i["filename"], i["register_type"], f"{i['n_rows']:,}", i["imported_at"]]
               for i in store.list_imports(conn)]
        exp = [["EKSPOR", e["path"], e["status"], e.get("log", ""), e["created_at"]]
               for e in store.export_jobs(conn)]
        return ["Jenis", "Berkas/Lokasi", "Register/Status", "Baris/Log", "Waktu"], imp + exp
    return _TablePage("riwayat", "Riwayat & Log",
                      "Riwayat impor & ekspor.", prov)


# deskripsi · rumus · dependensi data per indikator (selaras kpi_engine.compute_all)
KPI_DOC = {
    "IND-01": ("Case Detection Rate (CDR) — proporsi kasus TBC ternotifikasi terhadap perkiraan insiden.",
               "Notifikasi TBC / Estimasi insiden TBC × 100%",
               ["TB.06: hasil_diagnosis (TBC SO/RO)",
                "TB.06: tindak_lanjut (kecuali 'Melanjutkan Pengobatan Sebelumnya' & 'Pengobatan Pencegahan')",
                "Aset target/estimasi insiden"]),
    "IND-02": ("Proporsi pasien TBC SO ternotifikasi yang memulai pengobatan.",
               "SO mulai pengobatan / SO ditemukan × 100%",
               ["TB.06: hasil_diagnosis = TBC SO", "TB.06: tanggal_mulai_pengobatan (terisi)"]),
    "IND-03": ("Treatment Success Rate (TSR) TBC SO — hasil pengobatan sembuh/lengkap.",
               "(Sembuh + Pengobatan Lengkap) / Pasien SO diobati × 100%",
               ["TB.03 SO: hasil_akhir_pengobatan"]),
    "IND-04": ("Cakupan penemuan kasus TBC Resistan Obat (RO).",
               "Notifikasi TBC RO / Estimasi TBC RO × 100%",
               ["TB.06: hasil_diagnosis = TBC RO", "Aset target/estimasi RO"]),
    "IND-05": ("Proporsi pasien TBC RO ternotifikasi yang memulai pengobatan.",
               "RO mulai pengobatan / RO ditemukan × 100%",
               ["TB.06: hasil_diagnosis = TBC RO", "TB.06: tanggal_mulai_pengobatan (terisi)"]),
    "IND-06": ("Treatment Success Rate (TSR) TBC RO.",
               "(Sembuh + Pengobatan Lengkap) / Pasien RO diobati × 100%",
               ["TB.03 RO: hasil_akhir_pengobatan"]),
    "IND-07": ("Cakupan penemuan kasus TBC pada anak 0–14 tahun.",
               "Kasus TBC anak (<15 th) / Estimasi TBC anak × 100%",
               ["TB.06: umur", "TB.06: hasil_diagnosis", "Aset target/estimasi anak"]),
    "IND-08": ("Proporsi pasien TBC yang mengetahui status HIV-nya.",
               "Pasien TBC tahu status HIV / Kasus TBC ditemukan × 100%",
               ["TB.06: status_hiv", "TB.06: hasil_tes_hiv"]),
    "IND-09": ("Proporsi pasien TBC-HIV positif yang mendapat ARV.",
               "TBC-HIV(+) mendapat ARV / TBC-HIV(+) × 100%",
               ["TB.06: status_hiv / hasil_tes_hiv = ODHIV", "TB.06: art = Ya"]),
    "IND-10": ("Cakupan pemberian TPT pada kontak serumah.",
               "Kontak serumah mendapat TPT / Estimasi kontak eligible × 100%",
               ["TB.15 (agregat): kolom 'mendapatkan TPT'", "Aset target/estimasi"]),
    "IND-11": ("Proporsi penerima TPT yang menuntaskan pengobatan pencegahan.",
               "TPT pengobatan lengkap / Kohort hasil akhir TPT × 100%",
               ["TB.15 (agregat): pengobatan_lengkap, gagal, meninggal, putus_berobat, tidak_dievaluasi"]),
    "IK-01": ("Proporsi kasus indeks bakteriologis yang dilakukan investigasi kontak.",
              "Indeks bakteriologis 'Sudah IK' / Total indeks bakteriologis × 100%",
              ["TB.16RK: status_ik", "TB.16RK: tipe_diagnosis = Terkonfirmasi bakteriologis"]),
    "IK-02": ("Proporsi kasus indeks klinis yang dilakukan investigasi kontak.",
              "Indeks klinis 'Sudah IK' / Total indeks klinis × 100%",
              ["TB.16RK: status_ik", "TB.16RK: tipe_diagnosis = Terdiagnosis klinis"]),
    "IK-03": ("Proporsi kasus indeks yang telah dilakukan investigasi kontak.",
              "Indeks 'Sudah IK' / Total indeks × 100%",
              ["TB.16RK: status_ik"]),
    "IK-04": ("Proporsi kontak eligible yang mendapat TPT (menunggu kolom data).",
              "Kontak mendapat TPT / Kontak eligible × 100%",
              ["TB.16RK: kolom penerima TPT (belum tersedia pada ekspor saat ini)"]),
}


def _show_kpi_doc(parent, iid, nama):
    doc = KPI_DOC.get(iid)
    if not doc:
        return
    desc, rumus, data = doc
    deps = "\n".join(f"   • {d}" for d in data)
    body = (f"Deskripsi:\n{desc}\n\n"
            f"Rumus perhitungan:\n   {rumus}\n\n"
            f"Dependensi data:\n{deps}")
    box = MessageBox(f"{iid} — {nama}", body, parent)
    box.yesButton.setText("Tutup")
    box.cancelButton.setVisible(False)
    box.exec()


class DefinisiKPIPage(QWidget):
    """Daftar definisi KPI. Kolom Aksi: 👁 lihat keterangan/rumus · ✏ edit target."""

    def __init__(self):
        super().__init__()
        self.setObjectName("set_kpi")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Definisi KPI"))
        lay.addWidget(CaptionLabel("Klik ikon mata untuk melihat deskripsi, rumus & dependensi data; "
                                   "ikon pensil untuk mengubah angka target."))
        top = QHBoxLayout()
        btn = PushButton(FluentIcon.SYNC, "Muat ulang")
        btn.clicked.connect(self._refresh)
        top.addWidget(btn)
        top.addStretch(1)
        lay.addLayout(top)
        self.table = QTableWidget()
        self.table.setEditTriggers(_NOEDIT)
        self.table.setAlternatingRowColors(True)
        lay.addWidget(self.table, 1)
        self._refresh()

    def _refresh(self):
        conn = connect()
        defs = store.kpi_definitions(conn)
        conn.close()
        cols = ["ID", "Indikator", "Kelompok", "Sumber", "Kohort", "Target", "Aksi"]
        self.table.setColumnCount(len(cols))
        self.table.setRowCount(len(defs))
        self.table.setHorizontalHeaderLabels(cols)
        for r, d in enumerate(defs):
            vals = [d["indikator_id"], d["nama"], d["kelompok"], d["sumber"],
                    _KOHORT.get(d["kohort_offset"], d["kohort_offset"]),
                    "-" if d["target_pct"] is None else f"{d['target_pct']:g}%"]
            for c, v in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(str(v)))
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(4, 0, 4, 0)
            hl.setSpacing(2)
            eye = TransparentToolButton(FluentIcon.VIEW)
            eye.setToolTip("Lihat keterangan & rumus")
            eye.clicked.connect(
                lambda _c=False, iid=d["indikator_id"], nm=d["nama"]: _show_kpi_doc(self.window(), iid, nm))
            pen = TransparentToolButton(FluentIcon.EDIT)
            pen.setToolTip("Edit angka target")
            pen.clicked.connect(
                lambda _c=False, iid=d["indikator_id"], nm=d["nama"], cur=d["target_pct"]: self._edit_target(iid, nm, cur))
            hl.addWidget(eye)
            hl.addWidget(pen)
            hl.addStretch(1)
            self.table.setCellWidget(r, len(vals), w)
        fit_columns(self.table)

    def _edit_target(self, iid, nama, cur):
        from PySide6.QtWidgets import QInputDialog
        val, ok = QInputDialog.getInt(
            self.window(), "Edit Target",
            f"{iid} — {nama}\nTarget (%), 0 = tanpa target:",
            int(cur or 0), 0, 100)
        if not ok:
            return
        conn = connect()
        store.set_kpi_target(conn, iid, None if val == 0 else val)
        conn.close()
        self._refresh()
        InfoBar.success("Target diperbarui",
                        f"{iid}: {'tanpa target' if val == 0 else str(val) + '%'}",
                        duration=3000, position=InfoBarPosition.TOP, parent=self)


def PemetaanKolomPage():
    def prov(conn):
        rc = store.register_columns(conn)
        rows = [[reg, info["filename"], len(info["cols"]), ", ".join(info["cols"][:12]) + (" …" if len(info["cols"]) > 12 else "")]
                for reg, info in rc.items()]
        return ["Register", "Berkas contoh", "Jumlah kolom", "Kolom (sebagian)"], rows
    return _TablePage("set_kolom", "Pemetaan Kolom Register",
                      "Kolom terdeteksi per register dari impor terakhir.", prov)


# ---------- halaman aksi ----------
class EksporPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("ekspor")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Ekspor & Laporan"))
        lay.addWidget(CaptionLabel("Ekspor data berkas terimpor ke Excel/CSV."))
        top = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.setMinimumWidth(420)
        self.fmt = QComboBox()
        self.fmt.addItems(["xlsx", "csv"])
        self.btn_ref = PushButton(FluentIcon.SYNC, "Muat ulang")
        self.btn_ref.clicked.connect(self._reload)
        self.btn_go = PrimaryPushButton(FluentIcon.SAVE, "Ekspor…")
        self.btn_go.clicked.connect(self._export)
        for w in (self.combo, self.fmt, self.btn_ref, self.btn_go):
            top.addWidget(w)
        top.addStretch(1)
        lay.addLayout(top)
        self.info = BodyLabel("Pilih berkas lalu Ekspor.")
        lay.addWidget(self.info)
        lay.addStretch(1)
        self._reload()

    def _reload(self):
        conn = connect()
        self._imps = store.list_imports(conn)
        conn.close()
        self.combo.clear()
        for i in self._imps:
            self.combo.addItem(f"[{i['register_type']}] {i['filename']} ({i['n_rows']:,})", i["id"])

    def _export(self):
        if self.combo.currentIndex() < 0:
            _toast(self, "Belum ada data untuk diekspor.", err=True)
            return
        fid = self.combo.currentData()
        fmt = self.fmt.currentText()
        path, _ = QFileDialog.getSaveFileName(self, "Simpan ekspor", f"ekspor.{fmt}",
                                              f"{fmt.upper()} (*.{fmt})")
        if not path:
            return
        try:
            conn = connect()
            res = store.export_staging(conn, fid, path, fmt)
            conn.close()
        except Exception as e:                       # noqa: BLE001
            _toast(self, f"Gagal ekspor: {e}", err=True)
            return
        self.info.setText(f"Tersimpan: {res['path']} ({res['n_rows']:,} baris × {res['n_cols']} kolom)")
        _toast(self, f"Ekspor berhasil: {res['n_rows']:,} baris.")


class DatabaseBackupPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("set_db")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Database & Backup"))
        lay.addWidget(CaptionLabel(f"Lokasi database: {db_path()}"))
        row = QHBoxLayout()
        b1 = PushButton(FluentIcon.SAVE, "Backup database…")
        b1.clicked.connect(self._backup)
        b2 = PushButton(FluentIcon.FOLDER, "Restore database…")
        b2.clicked.connect(self._restore)
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        lay.addLayout(row)
        self.info = BodyLabel("")
        lay.addWidget(self.info)
        lay.addStretch(1)

    def _backup(self):
        path, _ = QFileDialog.getSaveFileName(self, "Simpan backup", "apik-tb-backup.db",
                                              "SQLite (*.db)")
        if not path:
            return
        try:
            store.backup_db(path)
        except Exception as e:                       # noqa: BLE001
            _toast(self, f"Gagal backup: {e}", err=True)
            return
        self.info.setText(f"Backup tersimpan: {path}")
        _toast(self, "Backup berhasil.")

    def _restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pilih file backup", "", "SQLite (*.db)")
        if not path:
            return
        try:
            store.restore_db(path)
        except Exception as e:                       # noqa: BLE001
            _toast(self, f"Gagal restore: {e}", err=True)
            return
        self.info.setText("Restore selesai. Tutup & buka ulang aplikasi agar data termuat.")
        _toast(self, "Restore selesai — restart aplikasi.")


class PreferensiPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("set_pref")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Preferensi"))
        lay.addWidget(CaptionLabel("Tema tampilan."))
        row = QHBoxLayout()
        row.addWidget(BodyLabel("Tema:"))
        self.combo = QComboBox()
        self.combo.addItems(["Ikuti sistem", "Terang", "Gelap"])
        self.combo.currentIndexChanged.connect(self._apply)
        row.addWidget(self.combo)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addStretch(1)

    def _apply(self, idx):
        setTheme([Theme.AUTO, Theme.LIGHT, Theme.DARK][idx])


class AsetLokalPage(QWidget):
    """Muat file populasi wilayah & target/estimasi (denominator KPI)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("set_aset")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Aset Lokal"))
        lay.addWidget(CaptionLabel("Muat populasi wilayah & target/estimasi (dipakai sebagai "
                                   "denominator KPI cakupan)."))
        row = QHBoxLayout()
        b1 = PushButton(FluentIcon.FOLDER, "Muat Populasi…")
        b1.clicked.connect(self._load_pop)
        b2 = PushButton(FluentIcon.FOLDER, "Muat Target & Estimasi…")
        b2.clicked.connect(self._load_tgt)
        br = PushButton(FluentIcon.SYNC, "Muat ulang")
        br.clicked.connect(self._refresh)
        for w in (b1, b2, br):
            row.addWidget(w)
        row.addStretch(1)
        lay.addLayout(row)
        self.info = StrongBodyLabel("")
        lay.addWidget(self.info)
        hint = CardWidget()
        cl = QVBoxLayout(hint)
        cl.setContentsMargins(18, 12, 18, 12)
        cl.addWidget(StrongBodyLabel("Format file (CSV/Excel)"))
        cl.addWidget(CaptionLabel("Populasi: kolom kelurahan · kecamatan · populasi.   "
                                  "Target: indikator_id · tahun · wilayah_level · wilayah_kode · "
                                  "estimasi_denom · target_pct."))
        lay.addWidget(hint)
        lay.addStretch(1)
        self._refresh()

    def _refresh(self):
        conn = connect()
        s = store.aset_summary(conn)
        conn.close()
        self.info.setText(f"Populasi: {s['n_kelurahan']} kelurahan "
                          f"(total {s['total_populasi']:,} jiwa)   |   "
                          f"Target/estimasi: {s['n_target']} baris")

    def _load_pop(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pilih file populasi", "",
                                              "Data (*.csv *.xlsx *.xls)")
        if not path:
            return
        try:
            conn = connect()
            n = store.load_populasi(conn, path)
            conn.close()
        except Exception as e:                       # noqa: BLE001
            _toast(self, f"Gagal: {e}", err=True)
            return
        _toast(self, f"Populasi dimuat: {n} kelurahan.")
        self._refresh()

    def _load_tgt(self):
        path, _ = QFileDialog.getOpenFileName(self, "Pilih file target/estimasi", "",
                                              "Data (*.csv *.xlsx *.xls)")
        if not path:
            return
        try:
            conn = connect()
            n = store.load_target(conn, path)
            conn.close()
        except Exception as e:                       # noqa: BLE001
            _toast(self, f"Gagal: {e}", err=True)
            return
        _toast(self, f"Target/estimasi dimuat: {n} baris.")
        self._refresh()


class PengaturanOverviewPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("pengaturan")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(8)
        lay.addWidget(page_title(self, "Pengaturan"))
        lay.addWidget(CaptionLabel("Pilih sub-menu di navigasi kiri:"))
        for t, d in [("Database & Backup", "lokasi data.db, backup & restore"),
                     ("Aset Lokal", "file target & estimasi, populasi"),
                     ("Definisi KPI", "definisi 15 indikator"),
                     ("Pemetaan Kolom", "kolom per register"),
                     ("Preferensi", "tema terang/gelap")]:
            card = CardWidget()
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 10, 16, 10)
            cl.addWidget(StrongBodyLabel(t))
            cl.addWidget(CaptionLabel(d))
            lay.addWidget(card)
        lay.addStretch(1)


_ALUR_STAGES = [
    ("\U0001F4E5", "1. Impor Data", "#1565C0", "#e3f2fd", [
        "Pilih berkas ekspor SITB (.xlsx / .xls)",
        "Register dikenali otomatis (TB.06 / TB.03 / 16RK / TPT)",
        "Tersimpan ke basis data lokal",
    ]),
    ("\U0001F5C2️", "2. Manajemen Data", "#00838f", "#e0f7fa", [
        "Data Register — daftar & hapus berkas",
        "Daftar Tabel — isi per register (gabungan)",
        "Pembersihan & Dedup · Penautan NIK",
        "Kualitas Data (kelengkapan, duplikasi)",
    ]),
    ("\U0001F4C8", "3. Analisis KPI", "#5e35b1", "#ede7f6", [
        "Pilih Tahun + Mode (periode / kaskade)",
        "Klik Hitung KPI",
        "Kelompok: Penemuan · TBC-HIV · TPT · IK",
        "Ekspor hasil ke Excel",
    ]),
    ("\U0001F5FA️", "4. Visualisasi", "#ef6c00", "#fff3e0", [
        "Peta (kelurahan / kecamatan) + Top 8",
        "Tren Bulanan · Beban Faskes",
        "Aliran Domisili (Sankey)",
        "Kaskade pengobatan + investigasi kontak",
    ]),
    ("\U0001F4BE", "5. Ekspor & Laporan", "#2e7d32", "#e8f5e9", [
        "Ekspor hasil (Excel / CSV)",
        "Riwayat & Log impor/perhitungan",
    ]),
]


def _alur_html():
    cards = []
    for i, (icon, title, col, bg, steps) in enumerate(_ALUR_STAGES):
        li = "".join(f"<li>{s}</li>" for s in steps)
        cards.append(
            f'<div class="stage" style="border-color:{col}">'
            f'<div class="hd" style="background:{bg};color:{col}">'
            f'<span class="ic">{icon}</span>{title}</div>'
            f'<ul style="--c:{col}">{li}</ul></div>')
        if i < len(_ALUR_STAGES) - 1:
            cards.append('<div class="arr">→</div>')
    body = "".join(cards)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:#ffffff;font-family:'Segoe UI',system-ui,sans-serif;color:#263238}}
.wrap{{padding:6px 18px 20px}}
h3{{margin:6px 0 2px;font-size:16px}} .intro{{color:#607D8B;font-size:13px;margin-bottom:14px}}
.flow{{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px}}
.stage{{flex:1 1 210px;min-width:200px;border:2px solid;border-radius:12px;background:#fff;overflow:hidden}}
.stage .hd{{padding:10px 12px;font-weight:700;font-size:14px;display:flex;align-items:center;gap:8px}}
.stage .ic{{font-size:18px}}
.stage ul{{margin:0;padding:10px 14px 12px 14px;list-style:none}}
.stage li{{position:relative;padding:4px 0 4px 16px;font-size:12.5px;color:#37474f;line-height:1.35}}
.stage li::before{{content:'';position:absolute;left:0;top:11px;width:7px;height:7px;border-radius:50%;background:var(--c)}}
.arr{{align-self:center;color:#b0bec5;font-size:22px;font-weight:700}}
.note{{margin-top:16px;border:1px solid #e0e4ea;border-left:4px solid #5e35b1;border-radius:8px;padding:10px 14px;background:#faf9fe;font-size:12.5px;color:#455a64}}
.note b{{color:#5e35b1}}
.note2{{margin-top:8px;border-left-color:#1565C0;background:#f5f9ff}} .note2 b{{color:#1565C0}}
</style></head><body><div class="wrap">
<h3>Alur Penggunaan APIK-TB</h3>
<div class="intro">Ikuti tahap kiri ke kanan. Warna blok = kelompok menu di sidebar.</div>
<div class="flow">{body}</div>
<div class="note"><b>Mode Kaskade (Analisis KPI):</b> capaian <i>mulai</i> &amp; <i>sembuh</i>
dihitung pada tahun pasien mula-mula teregistrasi — jika mulai 2025 lalu sembuh 2026,
tetap masuk kohort 2025. Mode <i>periode</i> memakai tahun kejadian seperti biasa.</div>
<div class="note note2"><b>Offline:</b> aplikasi tak melakukan panggilan jaringan; seluruh data
diproses &amp; disimpan di komputer ini.</div>
</div></body></html>"""


class TentangPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("tentang")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 18, 28, 18)
        lay.setSpacing(6)
        lay.addWidget(page_title(self, "Bantuan & Tentang"))
        lay.addWidget(StrongBodyLabel(f"{APP_NAME} — {APP_FULLNAME}"))
        lay.addWidget(CaptionLabel(f"Versi {VERSION}  ·  {ORG}"))
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView
            from PySide6.QtCore import QUrl
            from .config import data_dir
            out = data_dir() / "alur_penggunaan.html"
            out.write_text(_alur_html(), encoding="utf-8")
            web = QWebEngineView()
            web.load(QUrl.fromLocalFile(str(out)))
            lay.addWidget(web, 1)
        except Exception:
            card = CardWidget()
            cl = QVBoxLayout(card)
            cl.setContentsMargins(18, 14, 18, 14)
            cl.addWidget(StrongBodyLabel("Mode offline (tanpa jaringan)"))
            cl.addWidget(BodyLabel("Seluruh data diproses dan disimpan di komputer ini."))
            lay.addWidget(card)
            lay.addStretch(1)
