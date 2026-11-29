"""Visualisasi gaya dashboard web (ECharts), sepenuhnya offline:
Peta choropleth kelurahan, Tren bulanan, Beban faskes, Aliran domisili.
Semua difilter per tahun.
"""
from __future__ import annotations
import json
import re

import pandas as pd

from ..config import RES_DIR, data_dir
from . import store, kpi_engine

WEB = RES_DIR / "web"
GEOJSON = WEB / "bandung_kelurahan.geojson"
KECGEOJSON = WEB / "bandung_kecamatan.geojson"
FASKES = WEB / "faskes_bandung.json"          # master lokasi faskes (dari aplikasi web)
ECHARTS = WEB / "echarts.min.js"

# jenis faskes -> warna (selaras dashboard web/public/index.html)
FASKES_TIPE = [
    ("Puskesmas", "#159e8f"), ("Rumah Sakit", "#1d54a0"), ("Klinik", "#e0710f"),
    ("Lapas/Rutan", "#64748b"), ("Dokter Praktik Mandiri", "#8247bf"),
    ("BP4/ BBKPM/ BKPM", "#c0392b"),
]


FASKES_KATEGORI = ["Semua", "Puskesmas", "Rumah Sakit", "Klinik",
                   "Lapas/Rutan", "Dokter Praktik Mandiri", "BP4/ BBKPM/ BKPM"]


def _faskes_tipe(name):
    """Klasifikasi jenis faskes dari nama (heuristik prefix, 100% kena di data SITB)."""
    s = str(name).upper()
    if "PUSKESMAS" in s:
        return "Puskesmas"
    if "KLINIK" in s:
        return "Klinik"
    if "LAPAS" in s or "RUTAN" in s or "PEMASYARAKATAN" in s:
        return "Lapas/Rutan"
    if "BBKPM" in s or "BKPM" in s or "BP4" in s:
        return "BP4/ BBKPM/ BKPM"
    if s.startswith("RS") or s.startswith("RSU") or "RUMAH SAKIT" in s:
        return "Rumah Sakit"
    if "DOKTER" in s or "PRAKTIK MANDIRI" in s or s.startswith("DPM") or "DR." in s:
        return "Dokter Praktik Mandiri"
    return "Lainnya"


def _faskes_points():
    """Titik faskes utk overlay peta: {name, value:[lon,lat], lv, kec}."""
    try:
        d = json.load(open(FASKES, encoding="utf-8"))
    except Exception:
        return []
    out = []
    for x in d:
        la, lo = x.get("la"), x.get("lo")
        if la is None or lo is None:
            continue
        out.append({"name": x.get("n", ""), "value": [lo, la],
                    "lv": x.get("lv", ""), "kec": x.get("kecName") or x.get("kec", "")})
    return out


def _norm(s):
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())


def _master():
    geo = json.load(open(GEOJSON, encoding="utf-8"))
    m = {}
    for f in geo["features"]:
        p = f["properties"]
        m[_norm(p.get("DESA", ""))] = {"desa": p.get("DESA"), "kec": p.get("KECAMATAN")}
    return geo, m


def _notif_sub(conn, year=None):
    """DataFrame kasus notifikasi (domisili Kota Bandung), terfilter tahun."""
    df = kpi_engine._reg_df(conn, "TB06", year)
    if df.empty:
        return df
    hd = kpi_engine._col(df, "hasil_diagnosis")
    tl = kpi_engine._col(df, "tindak_lanjut")
    kab = kpi_engine._col(df, "alamat_lengkap_terduga_tbc_kabupaten_kota", "kabupaten")
    is_tbc = kpi_engine._isin(df[hd], ["TBC SO", "TBC RO"]) if hd else pd.Series(False, index=df.index)
    excl = kpi_engine._isin(df[tl], kpi_engine.EXCL_TL) if tl else pd.Series(False, index=df.index)
    sub = df[is_tbc & ~excl]
    if kab:
        bdg = kpi_engine._s(sub[kab]).str.upper().str.replace(".", "", regex=False) \
            .str.contains("KOTA BANDUNG", na=False)
        sub = sub[bdg]
    return sub


# ---------- agregasi ----------
def notif_per_wilayah(conn, year=None) -> dict:
    sub = _notif_sub(conn, year)
    _, master = _master()
    by_desa, by_kec = {}, {}
    kel = kpi_engine._col(sub, "alamat_lengkap_terduga_tbc_kelurahan", "kelurahan") if len(sub) else None
    if kel is not None:
        for k in sub[kel].map(_norm):
            if k in master:
                d = master[k]["desa"]; by_desa[d] = by_desa.get(d, 0) + 1
                c = master[k]["kec"]; by_kec[c] = by_kec.get(c, 0) + 1
    return {"total": int(len(sub)), "by_desa": by_desa, "by_kec": by_kec}


def notif_per_bulan(conn, year=None) -> list:
    sub = _notif_sub(conn, year)
    if sub.empty:
        return []
    col = kpi_engine._col(sub, "tanggal_hasil_diagnosis", "tanggal_didaftar")
    if col is None:
        return []
    m = pd.to_datetime(sub[col], errors="coerce", dayfirst=True).dt.to_period("M").astype(str)
    m = m[m.str.match(r"20\d\d-\d\d", na=False)]
    vc = m.value_counts().sort_index()
    return [(k, int(v)) for k, v in vc.items()]


def notif_per_faskes(conn, year=None, tipe=None) -> list:
    """Semua fasyankes (tanpa 'lainnya'), urut terbanyak. tipe = filter jenis faskes."""
    sub = _notif_sub(conn, year)
    if sub.empty:
        return []
    col = kpi_engine._col(sub, "alamat_lengkap_faskes_nama_fasyankes", "nama_fasyankes")
    if col is None:
        return []
    s = kpi_engine._s(sub[col])
    s = s[~s.str.lower().isin(["", "nan", "none"])]
    if tipe and tipe != "Semua":
        s = s[s.map(_faskes_tipe) == tipe]
    vc = s.value_counts()
    return [(k, int(v)) for k, v in vc.items()]


def aliran_domisili(conn, year=None, topf=12) -> dict:
    """Sankey: Kecamatan domisili (asal) → Faskes (tempat berobat)."""
    sub = _notif_sub(conn, year)
    if sub.empty:
        return {"nodes": [], "links": []}
    kec = kpi_engine._col(sub, "alamat_lengkap_terduga_tbc_kecamatan", "kecamatan")
    fas = kpi_engine._col(sub, "alamat_lengkap_faskes_nama_fasyankes", "nama_fasyankes")
    if kec is None or fas is None:
        return {"nodes": [], "links": []}
    d = sub[[kec, fas]].copy()
    d.columns = ["kec", "fas"]
    d["kec"] = kpi_engine._s(d["kec"]).str.title()
    d["fas"] = kpi_engine._s(d["fas"])
    d = d[(d["kec"].str.lower() != "nan") & (d["fas"].str.lower() != "nan") & (d["fas"] != "")]
    top_fas = d["fas"].value_counts().head(topf).index.tolist()
    d.loc[~d["fas"].isin(top_fas), "fas"] = "(Faskes lainnya)"
    d["fas"] = d["fas"] + "  "            # hindari tabrakan nama node dgn kecamatan
    g = d.groupby(["kec", "fas"]).size().reset_index(name="v")
    nodes = [{"name": n} for n in sorted(set(g["kec"]) | set(g["fas"]))]
    links = [{"source": r["kec"], "target": r["fas"], "value": int(r["v"])}
             for _, r in g.iterrows()]
    return {"nodes": nodes, "links": links}


# ---------- render HTML (ECharts, offline) ----------
_MAP_TPL = """<!doctype html><html><head><meta charset="utf-8">
<style>html,body{{margin:0;background:#ffffff;font-family:'Segoe UI',system-ui,sans-serif;color:#263238}}
.hd{{padding:10px 16px;font-weight:600;font-size:15px}} .sub{{padding:0 16px 6px;color:#607D8B;font-size:12px}}
.wrap{{display:flex;gap:14px;padding:2px 16px 0;align-items:flex-start}}
#map{{flex:1;min-width:0;height:84vh}}
.side{{width:320px;flex:none}}
.side h4{{margin:4px 0 8px;font-size:14px}}
table.t{{width:100%;border-collapse:collapse;font-size:13px}}
table.t th,table.t td{{padding:6px 8px;border-bottom:1px solid #e6eaef;text-align:left}}
table.t th{{color:#607D8B;font-weight:600;font-size:12px}}
table.t td.r{{color:#b0bec5;width:20px}} table.t td.n{{text-align:right;font-weight:700;color:#00695c}}
</style><script>{echarts}</script></head><body>
<div class="hd">{heading}</div>
<div class="sub">Total {total} kasus{ylabel}. Warna makin pekat = makin banyak.</div>
<div class="wrap">
<div id="map"></div>
<div class="side"><h4>Top 8 {area} — notifikasi tertinggi</h4>
<table class="t"><thead><tr><th class="r">#</th><th>{area}</th><th style="text-align:right">Kasus</th></tr></thead>
<tbody>{rows}</tbody></table></div>
</div><script>
var GEO={geo}; var DATA={data}; var MAXV={maxv}; var FSERIES={fseries};
echarts.registerMap('bdg',GEO);
var m=echarts.init(document.getElementById('map'));
m.setOption({{
 tooltip:{{trigger:'item',formatter:function(p){{
   if(p.seriesType==='scatter'){{return '<b>'+p.data.name+'</b><br/>'+p.data.lv+(p.data.kec?' · '+p.data.kec:'');}}
   return p.name+': '+(p.value||0)+' kasus';}}}},
 legend:{{show:true,type:'scroll',orient:'vertical',right:6,top:8,itemWidth:12,itemHeight:12,
   data:{flegend},textStyle:{{fontSize:11}}}},
 visualMap:{{min:0,max:MAXV||1,left:'left',bottom:'8%',calculable:true,seriesIndex:0,
   inRange:{{color:['#e0f2f1','#4db6ac','#00695c','#004d40']}},text:['Banyak','Sedikit']}},
 geo:{{map:'bdg',nameProperty:'{nameprop}',roam:true,
   layoutCenter:['50%','52%'],layoutSize:'94%',aspectScale:0.92,
   itemStyle:{{borderColor:'#90a4ae',areaColor:'#eef2f5'}},
   emphasis:{{label:{{show:false}},itemStyle:{{areaColor:'#ffd54f'}}}}}},
 series:[{{type:'map',map:'bdg',geoIndex:0,data:DATA}}].concat(FSERIES)
}});
window.addEventListener('resize',function(){{m.resize();}});
</script></body></html>"""

_CHART_TPL = """<!doctype html><html><head><meta charset="utf-8">
<style>html,body{{margin:0;background:#ffffff;font-family:'Segoe UI',system-ui,sans-serif;color:#263238}}
.hd{{padding:10px 16px;font-weight:600;font-size:15px}} .sub{{padding:0 16px 6px;color:#607D8B;font-size:12px}}
#c{{width:100%;height:86vh}}</style><script>{echarts}</script></head><body>
<div class="hd">{title}</div><div class="sub">{subtitle}</div><div id="c"></div><script>
var ch=echarts.init(document.getElementById('c'));ch.setOption({option});
window.addEventListener('resize',function(){{ch.resize();}});</script></body></html>"""


def _echarts():
    return ECHARTS.read_text(encoding="utf-8")


def render_map(data: dict, year=None, level="kelurahan") -> str:
    if level == "kecamatan":
        geojson, nameprop, area = KECGEOJSON, "NORMKEC", "Kecamatan"
        agg = {}
        for k, v in data["by_kec"].items():         # samakan nama -> NORMKEC
            agg[_norm(k)] = agg.get(_norm(k), 0) + v
        src, disp = data["by_kec"], str.title                 # tabel pakai nama asli (title-case)
    else:
        geojson, nameprop, area = GEOJSON, "DESA", "Kelurahan"
        agg = data["by_desa"]
        src, disp = data["by_desa"], (lambda s: s)
    heading = f"Peta Notifikasi TBC per {area} — Kota Bandung"
    ddata = [{"name": k, "value": v} for k, v in agg.items()]
    maxv = max(agg.values()) if agg else 1
    top = sorted(src.items(), key=lambda kv: kv[1], reverse=True)[:8]
    rows = "".join(f'<tr><td class="r">{i}</td><td>{disp(n)}</td>'
                   f'<td class="n">{v:,}</td></tr>' for i, (n, v) in enumerate(top, 1))
    # faskes: 1 seri scatter per jenis (warna beda + legend toggle + jumlah)
    pts = _faskes_points()
    groups = {}
    for p in pts:
        groups.setdefault(p["lv"], []).append(p)
    order = [t for t, _ in FASKES_TIPE] + [k for k in groups if k not in dict(FASKES_TIPE)]
    colmap = dict(FASKES_TIPE)
    fseries, flegend = [], []
    for key in order:
        g = groups.get(key)
        if not g:
            continue
        name = f"{key.replace('/ ', '/')} ({len(g)})"
        flegend.append(name)
        fseries.append({"name": name, "type": "scatter", "coordinateSystem": "geo",
                        "data": g, "symbolSize": 7, "z": 5,
                        "itemStyle": {"color": colmap.get(key, "#9e9e9e"),
                                      "borderColor": "#fff", "borderWidth": 0.6},
                        "emphasis": {"scale": 1.8}, "label": {"show": False}})
    html = _MAP_TPL.format(echarts=_echarts(), geo=geojson.read_text(encoding="utf-8"),
                           data=json.dumps(ddata, ensure_ascii=False), maxv=maxv,
                           total=data["total"], ylabel=f" (tahun {year})" if year else "",
                           nameprop=nameprop, heading=heading, area=area, rows=rows,
                           fseries=json.dumps(fseries, ensure_ascii=False),
                           flegend=json.dumps(flegend, ensure_ascii=False))
    out = data_dir() / "viz_map.html"
    out.write_text(html, encoding="utf-8")
    return str(out)


def _render_option(option, title, subtitle, fname) -> str:
    html = _CHART_TPL.format(echarts=_echarts(), title=title, subtitle=subtitle,
                             option=json.dumps(option, ensure_ascii=False))
    out = data_dir() / fname
    out.write_text(html, encoding="utf-8")
    return str(out)


def render_tren(series, year=None) -> str:
    opt = {
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 55, "right": 24, "top": 20, "bottom": 70},
        "xAxis": {"type": "category", "data": [m for m, _ in series],
                  "axisLabel": {"rotate": 55, "fontSize": 10}},
        "yAxis": {"type": "value"},
        "series": [{"type": "line", "smooth": True, "symbolSize": 6,
                    "areaStyle": {"opacity": 0.15}, "itemStyle": {"color": "#00897b"},
                    "data": [v for _, v in series]}],
    }
    return _render_option(opt, "Tren Bulanan Notifikasi TBC",
                          f"Jumlah kasus per bulan{f' (tahun {year})' if year else ''}.",
                          "viz_tren.html")


def render_faskes(rows, year=None, tipe=None) -> str:
    rows = rows[::-1]            # bar horizontal: terbesar di atas
    n = len(rows)
    h = max(360, n * 22)        # tinggi dinamis → semua faskes terbaca (area scroll)
    opt = {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "grid": {"left": 280, "right": 40, "top": 8, "bottom": 30},
        "xAxis": {"type": "value"},
        "yAxis": {"type": "category", "data": [k for k, _ in rows],
                  "axisLabel": {"fontSize": 10}},
        "series": [{"type": "bar", "data": [v for _, v in rows],
                    "itemStyle": {"color": "#00897b"}}],
    }
    styp = f" · jenis: {tipe}" if tipe and tipe != "Semua" else ""
    sub = (f"Jumlah kasus per fasyankes{f' (tahun {year})' if year else ''}{styp}. "
           f"Total {n} fasyankes.")
    tpl = """<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;background:#ffffff;font-family:'Segoe UI',system-ui,sans-serif;color:#263238}
.hd{padding:10px 16px 2px;font-weight:600;font-size:15px}
.sub{padding:0 16px 8px;color:#607D8B;font-size:12px}
#c{width:100%;height:__H__px}</style><script>__ECHARTS__</script></head><body>
<div class="hd">Beban Faskes — Notifikasi per Fasyankes</div><div class="sub">__SUB__</div>
<div id="c"></div><script>
var ch=echarts.init(document.getElementById('c'));ch.setOption(__OPT__);
window.addEventListener('resize',function(){ch.resize();});</script></body></html>"""
    html = (tpl.replace("__ECHARTS__", _echarts()).replace("__H__", str(h))
            .replace("__SUB__", sub).replace("__OPT__", json.dumps(opt, ensure_ascii=False)))
    out = data_dir() / "viz_faskes.html"
    out.write_text(html, encoding="utf-8")
    return str(out)


def render_aliran(graph, year=None) -> str:
    opt = {
        "tooltip": {"trigger": "item", "triggerOn": "mousemove"},
        "series": [{"type": "sankey", "data": graph["nodes"], "links": graph["links"],
                    "emphasis": {"focus": "adjacency"},
                    "label": {"fontSize": 10},
                    "lineStyle": {"color": "gradient", "opacity": 0.5},
                    "left": 10, "right": 160, "top": 10, "bottom": 10}],
    }
    return _render_option(opt, "Aliran Domisili → Faskes",
                          f"Alur kasus dari kecamatan domisili ke fasyankes"
                          f"{f' (tahun {year})' if year else ''}.",
                          "viz_aliran.html")


# ---------- Kaskade (kohort = TAHUN REGISTRASI, dari prefik nomor register) ----------
def _load_full(conn, register):
    for t in store.register_tables(conn):
        if t["register"] == register:
            return store.load_register_df(conn, t["file_ids"], limit=None)
    return pd.DataFrame()


def _yfilter_reg(df, col, year):
    """Filter per tahun REGISTRASI = 4 digit pertama nomor register."""
    if df.empty or not year or col not in df.columns:
        return df
    return df[df[col].astype(str).str.strip().str[:4] == str(year)]


def _sumcols(df, *subs):
    cs = [c for c in df.columns if any(s in c for s in subs)]
    if not cs:
        return 0
    return int(pd.to_numeric(df[cs].stack(), errors="coerce").sum())


def cascade_data(conn, year=None) -> dict:
    """Angka kaskade pengobatan + investigasi kontak, kohort tahun registrasi."""
    d06 = _yfilter_reg(_load_full(conn, "TB06"), "no_register_sitb", year)
    terduga = len(d06)
    terdiagnosis = mulai = 0
    if terduga:
        hd = kpi_engine._col(d06, "hasil_diagnosis")
        mcol = kpi_engine._col(d06, "tanggal_mulai_pengobatan_tbc_tgl_bln_thn",
                               "tanggal_mulai_pengobatan")
        dx = kpi_engine._isin(d06[hd], ["TBC SO", "TBC RO"]) if hd else pd.Series(False, index=d06.index)
        terdiagnosis = int(dx.sum())
        if mcol:
            mulai = int((dx & ~kpi_engine._blank(d06[mcol])).sum())
    sembuh = 0
    for reg in ("TB03_SO", "TB03_RO"):
        d = _yfilter_reg(_load_full(conn, reg), "nomor_register_sitb", year)
        hc = kpi_engine._col(d, "hasil_akhir_pengobatan_hasil", "hasil_akhir_pengobatan")
        if hc is not None and len(d):
            sembuh += int(kpi_engine._isin(d[hc], ["Sembuh", "Pengobatan Lengkap"]).sum())
    d16 = _yfilter_reg(_load_full(conn, "TB16RK"), "no_register_sitb", year)
    reg16 = kpi_engine._col(d16, "no_register_sitb")
    return {
        "terduga": terduga, "terdiagnosis": terdiagnosis, "mulai": mulai, "sembuh": sembuh,
        "ik_indeks": int(d16[reg16].nunique()) if reg16 is not None and len(d16) else 0,
        "total_kontak": _sumcols(d16, "total_kontak"),
        "diinvestigasi": _sumcols(d16, "diinvestigasi"),
        "diperiksa": _sumcols(d16, "yang_diperiksa"),
        "sakit": _sumcols(d16, "sakit_tbc"),
        "penerima_tpt": _sumcols(d16, "penerima_tpt_5"),
        "selesai_tpt": _sumcols(d16, "menyelesaikan_tpt"),
    }


def _fmt(n):
    return f"{n:,}".replace(",", ".")


def _box(x, y, title, num, sub, stroke, numcol, fill="#ffffff"):
    cx = x + 105
    return (f'<rect x="{x}" y="{y}" width="210" height="92" rx="12" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.8"/>'
            f'<text x="{cx}" y="{y+26}" text-anchor="middle" font-size="13" font-weight="600" fill="#37474f">{title}</text>'
            f'<text x="{cx}" y="{y+58}" text-anchor="middle" font-size="26" font-weight="800" fill="{numcol}">{num}</text>'
            f'<text x="{cx}" y="{y+80}" text-anchor="middle" font-size="10" fill="#90a4ae">{sub}</text>')


def _ln(d, color="#9e9e9e", dash=False):
    da = ' stroke-dasharray="5 4"' if dash else ''
    mk = "arr" if dash else "ar"
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" marker-end="url(#{mk})"{da}/>'


def render_cascade(data: dict, year=None) -> str:
    f = _fmt
    BL, PU, OR = "#90caf9", "#b39ddb", "#ffcc80"
    BLN, PUN, ORN = "#1565c0", "#5e35b1", "#ef6c00"
    # koordinat (box 210x92)
    LX, RX = 65, 555          # x kiri boxes
    SX, TX = 435, 690         # x Sakit / TPT (branch)
    y0, y1, y2, y3 = 70, 210, 350, 490
    yb, ytpt2 = 660, 800
    boxes = [
        _box(LX, y0, "Terduga TBC", f(data["terduga"]), "TB.06", BL, BLN),
        _box(LX, y1, "Terdiagnosis TBC", f(data["terdiagnosis"]), "kasus indeks · TB.06", BL, BLN),
        _box(LX, y2, "Mulai pengobatan", f(data["mulai"]), "TB.03", BL, BLN),
        _box(LX, y3, "Sembuh", f(data["sembuh"]), "Sembuh + Peng. lengkap", BL, BLN),
        _box(RX, y0, "Investigasi Kontak", f(data["ik_indeks"]), "kasus indeks ber-IK", PU, PUN),
        _box(RX, y1, "Total kontak", f(data["total_kontak"]), "serumah + erat", PU, PUN),
        _box(RX, y2, "Diinvestigasi", f(data["diinvestigasi"]), "dikunjungi", PU, PUN),
        _box(RX, y3, "Diperiksa", f(data["diperiksa"]), "skrining kontak", PU, PUN),
        _box(SX, yb, "Sakit TBC", f(data["sakit"]), "kontak jadi kasus", OR, ORN, "#fff8e1"),
        _box(TX, yb, "Penerima TPT", f(data["penerima_tpt"]), "mulai profilaksis", PU, PUN),
        _box(TX, ytpt2, "Selesai TPT", f(data["selesai_tpt"]), "tuntas profilaksis", PU, PUN),
    ]
    lcx, rcx = LX + 105, RX + 105     # pusat kolom
    scx, tcx = SX + 105, TX + 105
    lines = [
        _ln(f"M{lcx},162 V210"), _ln(f"M{lcx},302 V350"), _ln(f"M{lcx},442 V490"),
        _ln(f"M{rcx},162 V210"), _ln(f"M{rcx},302 V350"), _ln(f"M{rcx},442 V490"),
        # memicu IK (elbow dari Terdiagnosis ke IK)
        _ln(f"M275,256 H415 V116 H{RX}"),
        # cabang dari Diperiksa ke Sakit + Penerima
        _ln(f"M{rcx},582 V625"), f'<path d="M{scx},625 H{tcx}" stroke="#9e9e9e" stroke-width="2" fill="none"/>',
        _ln(f"M{scx},625 V{yb}"), _ln(f"M{tcx},625 V{yb}"),
        _ln(f"M{tcx},752 V{ytpt2}"),
        # umpan balik: kontak sakit -> kasus baru (dashed merah)
        _ln(f"M{SX},706 H40 V256 H{LX}", "#d32f2f", True),
    ]
    yr = str(year) if year else "Semua tahun"
    svg = (f'<svg viewBox="0 0 1000 920" width="100%" style="max-width:1020px">'
           '<defs>'
           '<marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
           '<path d="M0,0 L6,3 L0,6 z" fill="#9e9e9e"/></marker>'
           '<marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
           '<path d="M0,0 L6,3 L0,6 z" fill="#d32f2f"/></marker></defs>'
           + "".join(lines)
           + f'<text x="345" y="248" text-anchor="middle" font-size="11" fill="#607d8b">memicu IK &#8594;</text>'
           + f'<text x="26" y="480" font-size="10" fill="#d32f2f" transform="rotate(-90 26 480)">kontak sakit &#8594; kasus baru</text>'
           + "".join(boxes) + '</svg>')
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>'
            f'html,body{{margin:0;background:#ffffff;font-family:\'Segoe UI\',system-ui,sans-serif;color:#263238}}'
            f'.hd{{padding:14px 20px 2px;font-weight:700;font-size:17px}}'
            f'.sub{{padding:0 20px 10px;color:#607D8B;font-size:12px}} .box{{padding:0 20px}}</style></head><body>'
            f'<div class="hd">Kaskade Proses &amp; Investigasi Kontak</div>'
            f'<div class="sub">{yr} · Kota Bandung · kohort menurut tahun registrasi</div>'
            f'<div class="box">{svg}</div></body></html>')
    out = data_dir() / "viz_cascade.html"
    out.write_text(html, encoding="utf-8")
    return str(out)
