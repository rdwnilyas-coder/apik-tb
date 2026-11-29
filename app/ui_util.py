"""Utilitas tabel + header berikon + overlay loading bersama."""
from PySide6.QtWidgets import QHeaderView, QAbstractItemView, QWidget, QHBoxLayout, QVBoxLayout
from PySide6.QtGui import QFontMetrics
from PySide6.QtCore import Qt, QThread, Signal
from qfluentwidgets import (IconWidget, TitleLabel, FluentIcon,
                            IndeterminateProgressRing, StrongBodyLabel)

from .menu import MENU

# peta key halaman -> nama ikon menu (induk + anak)
_ICON = {}
for _k, _t, _ic, _pos, _ch in MENU:
    _ICON[_k] = _ic
    for _ck, _ct, _cic in _ch:
        _ICON[_ck] = _cic


def _fi(name):
    for n in (name, "DOCUMENT", "TAG", "INFO"):
        if n and hasattr(FluentIcon, n):
            return getattr(FluentIcon, n)
    return list(FluentIcon)[0]


def page_title(owner, text):
    """Header halaman: ikon menu (seukuran teks judul) + judul. `owner` dipakai
    untuk ambil ikon lewat objectName-nya (= key menu)."""
    lbl = TitleLabel(text)
    sz = QFontMetrics(lbl.font()).height()
    iw = IconWidget(_fi(_ICON.get(owner.objectName())))
    iw.setFixedSize(sz, sz)
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(10)
    h.addWidget(iw)
    h.addWidget(lbl)
    h.addStretch(1)
    return w


class _Bg(QThread):
    done = Signal(object)
    fail = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            self.done.emit(self._fn())
        except Exception as e:                       # noqa: BLE001
            self.fail.emit(str(e))


def busy(page, work, done, text="Memuat…"):
    """Overlay spinner menutupi `page`, jalankan work() di thread, panggil
    done(hasil) di main thread, sembunyikan overlay. Anti-freeze & anti-tumpang."""
    if getattr(page, "_bg", None) is not None and page._bg.isRunning():
        return
    ov = getattr(page, "_ovl", None)
    if ov is None:
        ov = QWidget(page)
        ov.setStyleSheet("background: rgba(247,249,252,0.9);")
        v = QVBoxLayout(ov)
        v.setAlignment(Qt.AlignCenter)
        sp = IndeterminateProgressRing()
        sp.setFixedSize(52, 52)
        v.addWidget(sp, 0, Qt.AlignCenter)
        v.addSpacing(8)
        v.addWidget(StrongBodyLabel(text), 0, Qt.AlignCenter)
        page._ovl, page._ovl_sp = ov, sp
    ov.setGeometry(page.rect())
    ov.show()
    ov.raise_()
    try:
        page._ovl_sp.start()
    except Exception:
        pass

    def _fin():
        try:
            page._ovl_sp.stop()
        except Exception:
            pass
        page._ovl.hide()

    t = _Bg(work, page)
    t.done.connect(lambda r: (_fin(), done(r)))
    t.fail.connect(lambda m: _fin())
    page._bg = t
    t.start()


def fit_columns(table, pad=30):
    """Lebarkan tiap kolom = max(lebar isi, lebar teks HEADER) + padding, agar
    nama kolom TIDAK pernah terpotong (ResizeToContents saja tak menjamin header).
    Scroll per-piksel → vertikal + horizontal bisa bersamaan (gerak diagonal)."""
    table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    hdr = table.horizontalHeader()
    hdr.setSectionResizeMode(QHeaderView.Interactive)
    table.resizeColumnsToContents()
    fm = QFontMetrics(hdr.font())
    for c in range(table.columnCount()):
        it = table.horizontalHeaderItem(c)
        need = fm.horizontalAdvance(it.text() if it else "") + pad
        if table.columnWidth(c) < need:
            table.setColumnWidth(c, need)
