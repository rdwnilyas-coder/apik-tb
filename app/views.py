"""Halaman (interface) aplikasi. MVP = placeholder yang rapi; siap diisi bertahap.
Setiap halaman wajib punya objectName unik (dipakai routing FluentWindow).
"""
from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
                               QFileDialog, QTableWidget, QTableWidgetItem,
                               QAbstractItemView, QHeaderView)

from qfluentwidgets import (TitleLabel, BodyLabel, CaptionLabel, StrongBodyLabel,
                            CardWidget, PushButton, PrimaryPushButton, InfoBar,
                            InfoBarPosition, FluentIcon, IndeterminateProgressBar,
                            IconWidget)

from .config import LOGO_DIR, APP_NAME, APP_FULLNAME, ORG, VERSION
from .kpi_catalog import by_group, KELOMPOK
from .services import ingest
from .db.database import connect
from .ui_util import fit_columns, page_title


# ---------- header 3 logo + judul ----------
class LogoHeader(QWidget):
    # Unpad+RC3ID (gabung) · Kota Bandung · Dinkes Kota Bandung
    LOGOS = ["unpad_rc3id.png", "kota_bandung.png", "dinkes_kota_bandung.png"]

    def __init__(self, parent=None, height=54, show_title=True):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(14)
        for name in self.LOGOS:
            p = LOGO_DIR / name
            lbl = QLabel()
            if p.exists():
                pm = QPixmap(str(p)).scaledToHeight(height, Qt.SmoothTransformation)
                lbl.setPixmap(pm)
            else:
                lbl.setText(name)
            lay.addWidget(lbl)
        if show_title:
            lay.addSpacing(8)
            t = StrongBodyLabel(APP_NAME)
            t.setStyleSheet("font-size:16px;")
            lay.addWidget(t)
        lay.addStretch(1)


def _page(key, build):
    w = QWidget()
    w.setObjectName(key)
    build(w)
    return w


class PlaceholderPage(QWidget):
    def __init__(self, key, title, subtitle=""):
        super().__init__()
        self.setObjectName(key)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, title))
        if subtitle:
            lay.addWidget(CaptionLabel(subtitle))
        card = CardWidget()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 18, 20, 18)
        cl.addWidget(StrongBodyLabel("Halaman dalam pengembangan"))
        cl.addWidget(BodyLabel("Konten akan diisi sesuai rancangan "
                               "(lihat DOKUMEN_TEKNIS_INPUT_OUTPUT.md & STRUKTUR_MENU.md)."))
        lay.addWidget(card)
        lay.addStretch(1)


def _accent_card(fg, bg):
    """Kartu beraksen warna (selaras halaman Bantuan): latar tint + garis kiri tebal."""
    card = CardWidget()
    card.setStyleSheet(
        f"CardWidget{{background:{bg};border:1px solid {fg}55;"
        f"border-left:4px solid {fg};border-radius:10px;}}")
    return card


class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("beranda")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(LogoHeader(show_title=False))
        line = QFrame(); line.setFrameShape(QFrame.HLine); line.setStyleSheet("color:#D0D0D0;")
        root.addWidget(line)

        body = QVBoxLayout()
        body.setContentsMargins(28, 16, 28, 18)
        body.setSpacing(12)
        body.addWidget(TitleLabel(APP_NAME))
        body.addWidget(StrongBodyLabel(APP_FULLNAME))

        # kartu ringkas per kelompok KPI (ikon, tanpa warna)
        group_icon = {"penemuan": FluentIcon.MARKET, "hiv": FluentIcon.HEART,
                      "tpt": FluentIcon.CERTIFICATE, "ik": FluentIcon.PEOPLE}
        grid = QHBoxLayout(); grid.setSpacing(14)
        groups = by_group()
        for gkey, label in KELOMPOK.items():
            card = CardWidget()
            cl = QHBoxLayout(card); cl.setContentsMargins(18, 16, 18, 16); cl.setSpacing(12)
            icon = IconWidget(group_icon.get(gkey, FluentIcon.PIE_SINGLE))
            icon.setFixedSize(QSize(30, 30))
            cl.addWidget(icon)
            col = QVBoxLayout(); col.setSpacing(2)
            col.addWidget(StrongBodyLabel(label))
            col.addWidget(CaptionLabel(f"{len(groups[gkey])} indikator"))
            cl.addLayout(col); cl.addStretch(1)
            grid.addWidget(card)
        body.addLayout(grid)

        # langkah kerja (ikon + warna per tahap, selaras halaman Bantuan)
        steps = QHBoxLayout(); steps.setSpacing(14)
        for ic, t, fg, bg in [
                (FluentIcon.DOWNLOAD, "1 · Impor Data", "#1565C0", "#e3f2fd"),
                (FluentIcon.FOLDER, "2 · Manajemen Data", "#00838f", "#e0f7fa"),
                (FluentIcon.PIE_SINGLE, "3 · Analisis KPI", "#5e35b1", "#ede7f6"),
                (FluentIcon.SAVE_AS, "4 · Ekspor & Laporan", "#2e7d32", "#e8f5e9")]:
            card = _accent_card(fg, bg)
            hl = QHBoxLayout(card); hl.setContentsMargins(16, 12, 16, 12); hl.setSpacing(10)
            w = IconWidget(ic.icon(color=QColor(fg))); w.setFixedSize(QSize(22, 22)); hl.addWidget(w)
            lbl = BodyLabel(t); lbl.setStyleSheet(f"color:{fg};font-weight:600;")
            hl.addWidget(lbl); hl.addStretch(1)
            steps.addWidget(card)
        body.addLayout(steps)

        body.addStretch(1)
        wrap = QWidget(); wrap.setLayout(body)
        root.addWidget(wrap, 1)




# ---------- worker thread (baca/simpan tidak memblokir UI) ----------
class _ReadWorker(QThread):
    ok = Signal(object, object, object, str)   # reg, df, riwayat(dict), checksum
    err = Signal(str)

    def __init__(self, path):
        super().__init__()
        self.path = path

    def run(self):
        try:
            reg, df = ingest.read_export(self.path)
            checksum = ingest.sha256_file(self.path)
            conn = connect()
            hist = ingest.import_history(conn, Path(self.path).name, checksum)
            conn.close()
            self.ok.emit(reg, df, hist, checksum)
        except Exception as e:                       # noqa: BLE001
            self.err.emit(str(e))


class _SaveWorker(QThread):
    ok = Signal(dict)
    err = Signal(str)

    def __init__(self, path, reg, df):
        super().__init__()
        self.path, self.reg, self.df = path, reg, df

    def run(self):
        try:
            conn = connect()
            res = ingest.save_import(conn, self.path, self.reg, self.df)
            conn.close()
            self.ok.emit(res)
        except Exception as e:                       # noqa: BLE001
            self.err.emit(str(e))


class ImportDataPage(QWidget):
    """Impor ekspor SITB: pilih → (baca, non-blocking) → REVIEW + cek duplikat → simpan.
    Cleaning penuh (normalisasi/dedup baris) ditinjau di Step 2."""

    def __init__(self):
        super().__init__()
        self.setObjectName("impor")
        self._df = self._reg = self._path = self._checksum = None
        self._dup = False
        self._rw = self._sw = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Impor Data"))
        lay.addWidget(CaptionLabel("Pilih berkas ekspor SITB (.xlsx/.xls) → periksa ringkasan "
                                   "(register & duplikat) → simpan ke database lokal."))

        row = QHBoxLayout()
        self.btn_pick = PushButton(FluentIcon.FOLDER, "Pilih berkas ekspor SITB…")
        self.btn_pick.clicked.connect(self._pick)
        self.btn_save = PrimaryPushButton(FluentIcon.SAVE, "Simpan ke database")
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save)
        row.addWidget(self.btn_pick)
        row.addWidget(self.btn_save)
        row.addStretch(1)
        lay.addLayout(row)

        self.progress = IndeterminateProgressBar()
        self.progress.setVisible(False)
        lay.addWidget(self.progress)

        self.info = StrongBodyLabel("Belum ada berkas dipilih.")
        lay.addWidget(self.info)

        # kartu ringkasan/review sebelum commit
        self.review = CardWidget()
        rl = QVBoxLayout(self.review)
        rl.setContentsMargins(18, 14, 18, 14)
        rl.addWidget(StrongBodyLabel("Ringkasan (periksa sebelum simpan)"))
        self.review_lbl = BodyLabel("-")
        rl.addWidget(self.review_lbl)
        self.review.setVisible(False)
        lay.addWidget(self.review)

        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        lay.addWidget(self.table, 1)
        lay.addWidget(CaptionLabel("Pratinjau maksimal 50 baris pertama (data mentah, belum dibersihkan)."))

    # ---- util ----
    def _busy(self, on, msg=None):
        self.progress.setVisible(on)
        self.progress.start() if on else self.progress.stop()
        self.btn_pick.setEnabled(not on)
        if on:
            self.btn_save.setEnabled(False)
        if msg:
            self.info.setText(msg)

    def _toast(self, text, err=False):
        fn = InfoBar.error if err else InfoBar.success
        fn("Impor Data", text, duration=5000, position=InfoBarPosition.TOP, parent=self)

    def _reset_preview(self):
        """Bersihkan pratinjau & ringkasan sebelumnya saat memuat berkas baru."""
        self.table.clear()
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.review.setVisible(False)
        self._df = self._reg = self._checksum = None
        self._dup = False
        self.btn_save.setEnabled(False)

    # ---- baca ----
    def _pick(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih berkas ekspor SITB", "", "Excel (*.xlsx *.xls)")
        if not path:
            return
        self._path = path
        self._reset_preview()                    # hapus hasil preview sebelumnya
        self._busy(True, f"Membaca {Path(path).name} …")
        self._rw = _ReadWorker(path)
        self._rw.ok.connect(self._on_read)
        self._rw.err.connect(self._on_fail)
        self._rw.start()

    def _on_read(self, reg, df, hist, checksum):
        self._busy(False)
        ident = hist.get("identical")        # berkas identik (checksum sama)
        same = hist.get("same_name")         # nama berkas sama (isi bisa beda)
        dup = ident is not None
        self._df, self._reg, self._dup, self._checksum = df, reg, dup, checksum
        self._preview(df)
        label = ingest.REGISTER_LABEL.get(reg, "Tidak dikenali")
        if ident:
            riwayat = f"⛔ SUDAH diimpor (berkas identik) pada {ident['imported_at']}"
        elif same:
            riwayat = f"⚠ nama sama pernah diimpor {same['imported_at']} — isi berbeda (versi baru?)"
        else:
            riwayat = "belum pernah diimpor"
        can = reg is not None and not dup
        status = "✅ siap disimpan" if can else (
            "⛔ duplikat — tidak disimpan" if dup else "⛔ register tidak dikenali")
        self.review_lbl.setText(
            f"Berkas        : {Path(self._path).name}\n"
            f"Register      : {label}\n"
            f"Jumlah baris  : {len(df):,}     |     kolom: {len(df.columns)}\n"
            f"Riwayat impor : {riwayat}\n"
            f"Status        : {status}")
        self.review.setVisible(True)
        self.info.setText("Periksa ringkasan di bawah, lalu klik Simpan.")
        self.btn_save.setEnabled(can)
        if reg is None:
            self._toast("Jenis register tidak dikenali — periksa berkasnya.", err=True)
        elif dup:
            self._toast(f"Berkas identik sudah diimpor ({ident['imported_at']}).", err=True)
        elif same:
            self._toast("Nama berkas sama pernah diimpor, tetapi isinya berbeda — boleh disimpan.")

    # ---- simpan ----
    def _save(self):
        self._busy(True, "Menyimpan ke database …")
        self._sw = _SaveWorker(self._path, self._reg, self._df)
        self._sw.ok.connect(self._on_saved)
        self._sw.err.connect(self._on_fail)
        self._sw.start()

    def _on_saved(self, res):
        self._busy(False)
        if res["status"] == "duplicate":
            self._toast(res["message"], err=True)
            return
        msg = f"Tersimpan: {res['n_rows']:,} baris ({ingest.REGISTER_LABEL.get(res['register'], res['register'])})."
        if res["truncated"]:
            msg += "  ⚠ indikasi berkas terpotong."
        self._toast(msg)
        self._reset_preview()                    # bersihkan pratinjau setelah sukses
        self.info.setText("Tersimpan ke database. Lihat di menu Manajemen Data › Data Register.")

    def _on_fail(self, err):
        self._busy(False)
        self._toast(f"Gagal: {err}", err=True)

    # ---- pratinjau ----
    def _preview(self, df):
        view = df.head(50)
        self.table.clear()
        self.table.setColumnCount(len(view.columns))
        self.table.setRowCount(len(view))
        self.table.setHorizontalHeaderLabels([str(c) for c in view.columns])
        for i, (_, rrow) in enumerate(view.iterrows()):
            for j, val in enumerate(rrow):
                self.table.setItem(i, j, QTableWidgetItem("" if pd.isna(val) else str(val)))
        fit_columns(self.table)
