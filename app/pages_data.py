"""Halaman Manajemen Data: Data Register, Pembersihan & Dedup, Penautan, Kualitas.
Semua baca dari staging (lihat services/store.py)."""
import pandas as pd
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QComboBox,
                               QTableWidget, QTableWidgetItem, QAbstractItemView,
                               QHeaderView)

from qfluentwidgets import (TitleLabel, CaptionLabel, BodyLabel, StrongBodyLabel,
                            PushButton, PrimaryPushButton, FluentIcon, CardWidget,
                            MessageBox, InfoBar, InfoBarPosition)

from .services import store, ingest
from .db.database import connect
from .ui_util import fit_columns, page_title, busy

_NOEDIT = QAbstractItemView.NoEditTriggers


def _fill(table, df, maxcols=None):
    df = df if maxcols is None else df.iloc[:, :maxcols]
    table.clear()
    table.setColumnCount(len(df.columns))
    table.setRowCount(len(df))
    table.setHorizontalHeaderLabels([str(c) for c in df.columns])
    for i, (_, row) in enumerate(df.iterrows()):
        for j, v in enumerate(row):
            table.setItem(i, j, QTableWidgetItem("" if pd.isna(v) else str(v)))
    fit_columns(table)


def _reg_label(reg):
    return ingest.REGISTER_LABEL.get(reg, str(reg) if reg else "Tidak dikenali")


class DataRegisterPage(QWidget):
    """Daftar berkas terimpor + lihat datanya."""

    def __init__(self, object_name="data_register"):
        super().__init__()
        self.setObjectName(object_name)
        self._ids = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Data Register"))
        lay.addWidget(CaptionLabel("Daftar berkas yang sudah diimpor. Klik satu baris untuk melihat datanya."))
        top = QHBoxLayout()
        self.btn_ref = PushButton(FluentIcon.SYNC, "Muat ulang")
        self.btn_ref.clicked.connect(self._refresh)
        top.addWidget(self.btn_ref)
        top.addStretch(1)
        lay.addLayout(top)

        self.tbl_imp = QTableWidget()
        self.tbl_imp.setEditTriggers(_NOEDIT)
        self.tbl_imp.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl_imp.cellClicked.connect(self._on_select)
        self.tbl_imp.setMinimumHeight(260)
        self.tbl_imp.setMaximumHeight(420)
        lay.addWidget(self.tbl_imp, 1)

        lay.addWidget(StrongBodyLabel("Pratinjau data berkas terpilih (maks 200 baris):"))
        self.tbl_data = QTableWidget()
        self.tbl_data.setEditTriggers(_NOEDIT)
        self.tbl_data.setAlternatingRowColors(True)
        lay.addWidget(self.tbl_data, 1)
        self._refresh()

    def _refresh(self):
        busy(self, self._fetch_imports, self._apply_imports)

    def _fetch_imports(self):
        conn = connect()
        imps = store.list_imports(conn)
        conn.close()
        return imps

    def _apply_imports(self, imps):
        self._ids = [i["id"] for i in imps]
        cols = ["Berkas", "Register", "Baris", "Waktu impor", "Aksi"]
        self.tbl_imp.setColumnCount(len(cols))
        self.tbl_imp.setRowCount(len(imps))
        self.tbl_imp.setHorizontalHeaderLabels(cols)
        for r, i in enumerate(imps):
            vals = [i["filename"], _reg_label(i["register_type"]),
                    f"{i['n_rows']:,}", i["imported_at"]]
            for c, v in enumerate(vals):
                self.tbl_imp.setItem(r, c, QTableWidgetItem(str(v)))
            btn = PushButton(FluentIcon.DELETE, "Hapus")
            btn.clicked.connect(
                lambda _checked=False, fid=i["id"], fn=i["filename"]: self._confirm_delete(fid, fn))
            self.tbl_imp.setCellWidget(r, len(vals), btn)
        fit_columns(self.tbl_imp)
        self.tbl_data.clear()
        self.tbl_data.setRowCount(0)
        self.tbl_data.setColumnCount(0)
        if not imps:
            self.tbl_imp.setRowCount(1)
            self.tbl_imp.setItem(0, 0, QTableWidgetItem("(belum ada data — impor dulu)"))

    def _on_select(self, row, _col):
        if row < 0 or row >= len(self._ids):
            return
        conn = connect()
        df = store.load_staging_df(conn, self._ids[row], limit=200)
        conn.close()
        _fill(self.tbl_data, df)

    def _confirm_delete(self, file_id, filename):
        box = MessageBox(
            "Hapus data impor",
            f"Hapus '{filename}' beserta SELURUH barisnya dari database?\n"
            "Tindakan ini tidak dapat dibatalkan.",
            self.window())
        box.yesButton.setText("Hapus")
        box.cancelButton.setText("Batal")
        if not box.exec():
            return
        conn = connect()
        n = store.delete_import(conn, file_id)
        conn.close()
        self.tbl_data.clear()
        self.tbl_data.setRowCount(0)
        self.tbl_data.setColumnCount(0)
        self._refresh()
        InfoBar.success("Hapus", f"Terhapus: {filename} ({n:,} baris).",
                        duration=5000, position=InfoBarPosition.TOP, parent=self)


class _SelectorPage(QWidget):
    """Basis: pemilih berkas impor + tombol proses."""

    def __init__(self, object_name, title, subtitle, action_text):
        super().__init__()
        self.setObjectName(object_name)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, title))
        lay.addWidget(CaptionLabel(subtitle))
        top = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.setMinimumWidth(420)
        self.btn_ref = PushButton(FluentIcon.SYNC, "Muat ulang")
        self.btn_ref.clicked.connect(self._reload)
        self.btn_go = PrimaryPushButton(FluentIcon.PLAY, action_text)
        self.btn_go.clicked.connect(self._run)
        top.addWidget(self.combo)
        top.addWidget(self.btn_ref)
        top.addWidget(self.btn_go)
        top.addStretch(1)
        lay.addLayout(top)
        self._lay = lay
        self._reload()

    def _reload(self):
        busy(self, self._fetch_imps, self._apply_imps)

    def _fetch_imps(self):
        conn = connect()
        r = store.list_imports(conn)
        conn.close()
        return r

    def _apply_imps(self, imps):
        self._imps = imps
        self.combo.clear()
        for i in self._imps:
            self.combo.addItem(f"[{_reg_label(i['register_type'])}] {i['filename']} "
                               f"({i['n_rows']:,} baris)", i["id"])

    def _current(self):
        if self.combo.currentIndex() < 0:
            return None, None
        fid = self.combo.currentData()
        reg = next((i["register_type"] for i in self._imps if i["id"] == fid), None)
        return fid, reg

    def _run(self):
        raise NotImplementedError


class PembersihanPage(_SelectorPage):
    def __init__(self):
        super().__init__("data_bersih", "Pembersihan & Deduplikasi",
                         "Pratinjau deduplikasi (TIDAK mengubah data). Commit ke data bersih menyusul.",
                         "Jalankan pratinjau dedup")
        self.card = CardWidget()
        cl = QVBoxLayout(self.card)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.addWidget(StrongBodyLabel("Hasil pratinjau"))
        self.out = BodyLabel("Pilih berkas lalu klik 'Jalankan pratinjau dedup'.")
        cl.addWidget(self.out)
        self._lay.addWidget(self.card)
        self._lay.addStretch(1)

    def _run(self):
        fid, reg = self._current()
        if fid is None:
            return
        conn = connect()
        d = store.dedup_preview(conn, fid, reg)
        conn.close()
        nk = "-" if d["n_key"] is None else f"{d['n_key']:,}"
        keys = ", ".join(d["keys"]) if d["keys"] else "(kunci register belum terpetakan)"
        self.out.setText(
            f"Jumlah baris                : {d['n_before']:,}\n"
            f"Setelah buang identik persis: {d['n_exact']:,}  (duplikat persis: {d['n_before']-d['n_exact']:,})\n"
            f"Setelah dedup kunci register: {nk}"
            + (f"  (duplikat kunci: {d['n_before']-d['n_key']:,})" if d["n_key"] is not None else "") +
            f"\nKunci dedup dipakai         : {keys}")


class KualitasDataPage(_SelectorPage):
    def __init__(self):
        super().__init__("data_qc", "Kualitas Data",
                         "Ringkasan kelengkapan (missing) & duplikat per berkas.",
                         "Hitung kualitas")
        self.summary = StrongBodyLabel("Pilih berkas lalu klik 'Hitung kualitas'.")
        self._lay.addWidget(self.summary)
        self.tbl = QTableWidget()
        self.tbl.setEditTriggers(_NOEDIT)
        self._lay.addWidget(self.tbl, 1)

    def _run(self):
        fid, _reg = self._current()
        if fid is None:
            return
        conn = connect()
        q = store.quality_summary(conn, fid)
        conn.close()
        self.summary.setText(f"Baris: {q['n_rows']:,}   |   Kolom: {q['n_cols']}   |   "
                             f"Baris duplikat persis: {q['exact_dup']:,}")
        self.tbl.clear()
        self.tbl.setColumnCount(3)
        self.tbl.setRowCount(len(q["missing"]))
        self.tbl.setHorizontalHeaderLabels(["Kolom", "Missing", "%"])
        for r, m in enumerate(q["missing"]):
            self.tbl.setItem(r, 0, QTableWidgetItem(m["kolom"]))
            self.tbl.setItem(r, 1, QTableWidgetItem(f"{m['missing']:,}"))
            self.tbl.setItem(r, 2, QTableWidgetItem(f"{m['persen']}%"))
        fit_columns(self.tbl)


class PenautanPage(QWidget):
    """Ringkasan penautan antar-register berdasarkan NIK."""

    def __init__(self):
        super().__init__()
        self.setObjectName("data_link")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Penautan Pasien"))
        lay.addWidget(CaptionLabel("Irisan NIK antar-berkas (dasar kaskade). Penautan penuh "
                                   "ke data bersih menyusul setelah normalisasi."))
        top = QHBoxLayout()
        self.btn_ref = PushButton(FluentIcon.SYNC, "Muat ulang")
        self.btn_ref.clicked.connect(self._refresh)
        top.addWidget(self.btn_ref)
        top.addStretch(1)
        lay.addLayout(top)
        self.tbl = QTableWidget()
        self.tbl.setEditTriggers(_NOEDIT)
        lay.addWidget(self.tbl, 1)
        self._refresh()

    def _refresh(self):
        busy(self, self._fetch_link, self._apply_link)

    def _fetch_link(self):
        conn = connect()
        rows = store.linkage_summary(conn)
        conn.close()
        return rows

    def _apply_link(self, rows):
        cols = ["Register", "Berkas", "Baris", "Kolom NIK", "NIK unik", "Irisan NIK dgn register lain"]
        self.tbl.setColumnCount(len(cols))
        self.tbl.setRowCount(len(rows))
        self.tbl.setHorizontalHeaderLabels(cols)
        for r, x in enumerate(rows):
            ov = ", ".join(f"{k}:{v}" for k, v in x["overlap"].items()) or "-"
            vals = [_reg_label(x["register"]), x["filename"], f"{x['n']:,}",
                    str(x["nik_col"] or "-"), f"{x['n_nik']:,}", ov]
            for c, v in enumerate(vals):
                self.tbl.setItem(r, c, QTableWidgetItem(str(v)))
        fit_columns(self.tbl)


class DaftarTabelPage(QWidget):
    """Daftar tabel/register (ala phpMyAdmin) + tanda tahun; klik → isi tabelnya."""

    def __init__(self, object_name="data_tabel"):
        super().__init__()
        self.setObjectName(object_name)
        self._fids = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(10)
        lay.addWidget(page_title(self, "Daftar Tabel"))
        lay.addWidget(CaptionLabel("Data dikelompokkan per register/tabel dengan tahun. "
                                   "Klik satu baris untuk melihat isinya (gabungan semua berkas)."))
        top = QHBoxLayout()
        self.btn_ref = PushButton(FluentIcon.SYNC, "Muat ulang")
        self.btn_ref.clicked.connect(self._refresh)
        top.addWidget(self.btn_ref)
        top.addStretch(1)
        lay.addLayout(top)

        self.tbl = QTableWidget()
        self.tbl.setEditTriggers(_NOEDIT)
        self.tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl.setMaximumHeight(220)
        self.tbl.cellClicked.connect(self._on_select)
        lay.addWidget(self.tbl)

        lay.addWidget(StrongBodyLabel("Isi tabel terpilih (maks 500 baris):"))
        self.tbl_data = QTableWidget()
        self.tbl_data.setEditTriggers(_NOEDIT)
        self.tbl_data.setAlternatingRowColors(True)
        lay.addWidget(self.tbl_data, 1)
        self._refresh()

    def _refresh(self):
        busy(self, self._fetch_tables, self._apply_tables)

    def _fetch_tables(self):
        conn = connect()
        tables = store.register_tables(conn)
        conn.close()
        return tables

    def _apply_tables(self, tables):
        self._fids = [t["file_ids"] for t in tables]
        cols = ["Tabel", "Keterangan", "Jumlah berkas", "Total baris", "Tahun"]
        self.tbl.setColumnCount(len(cols))
        self.tbl.setRowCount(len(tables))
        self.tbl.setHorizontalHeaderLabels(cols)
        for r, t in enumerate(tables):
            vals = [t["register"], _reg_label(t["register"]), t["nfile"],
                    f"{t['nrows']:,}", ", ".join(t["years"]) or "-"]
            for c, v in enumerate(vals):
                self.tbl.setItem(r, c, QTableWidgetItem(str(v)))
        fit_columns(self.tbl)
        self.tbl_data.clear()
        self.tbl_data.setRowCount(0)
        self.tbl_data.setColumnCount(0)
        if not tables:
            self.tbl.setRowCount(1)
            self.tbl.setItem(0, 0, QTableWidgetItem("(belum ada data — impor dulu)"))

    def _on_select(self, row, _col):
        if row < 0 or row >= len(self._fids):
            return
        conn = connect()
        df = store.load_register_df(conn, self._fids[row], limit=500)
        conn.close()
        _fill(self.tbl_data, df)
