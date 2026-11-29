#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Lagekarten (GM, IND, CHN) und Lagebilder t0 (IND, CHN) als selbständige HTML mit Inline-SVG.

Küste: Landmaske aus dem KA-01-Blatt karte_ka01/seekarte_ZI-2031-01.png (Ebene »Küstenlinie — OSM-Standardkacheln,
Rasternäherung« und Höhentönung), je 0,5 nm eine Zelle, Mehrheitsentscheid, Einzelzellen entfernt. Lesart [S]:
»Kuestenlinie aus Rasternaeherung, vom GM gegen das Tiefenbild zu pruefen« (KA-01).
Sichtbarkeit: GM alles; IND/CHN nur eigene Einheiten, die verbündete Startzone (abgesprochen) und öffentliche Orte.
Taiwanische Einheiten erscheinen auf keiner Seitenkarte, solange keine Ortung vorliegt (Zug 0: keine Ortungsphase).

    python3 zug6/zoomin/skripte/zi_karten.py      (nach zi_aufbau.py)
"""
import html
import json
import math
import os

from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
S = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
ST = json.load(open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json")))
KA = json.load(open(os.path.join(ZI, "karte_ka01", "seekarte_ZI-2031-01.json")))["kartenwerk"]
BILD = KA["bild"]
HALB, FELD = 100.0, 10.0
ZELLE = 0.5  # nm

# ------------------------------------------------------------------ Landmaske
im = Image.open(os.path.join(ZI, "karte_ka01", "seekarte_ZI-2031-01.png")).convert("RGB")
px_je_nm = BILD["karte_px"] / (2 * HALB)
n = int(2 * HALB / ZELLE)
blk = px_je_nm * ZELLE
pix = im.load()


def land_px(r, g, b):
    return (g - b) > 30 or (r - b) > 40


maske = [[False] * n for _ in range(n)]
for j in range(n):          # j: Zeile von Nord (0) nach Süd
    for i in range(n):
        u0 = BILD["rand_links"] + i * blk
        v0 = BILD["rand_oben"] + j * blk
        land = tot = 0
        for du in (0.2, 0.5, 0.8):
            for dv in (0.2, 0.5, 0.8):
                p = pix[int(u0 + du * blk), int(v0 + dv * blk)]
                tot += 1
                land += land_px(*p)
        maske[j][i] = land * 2 > tot
# Einzelzellen (Beschriftung im Wasser) entfernen
m2 = [row[:] for row in maske]
for j in range(n):
    for i in range(n):
        if maske[j][i]:
            nb = sum(maske[jj][ii] for jj in range(max(0, j - 1), min(n, j + 2)) for ii in range(max(0, i - 1), min(n, i + 2))) - 1
            if nb == 0:
                m2[j][i] = False
maske = m2


def ist_land(x, y):
    i = int((x + HALB) / ZELLE)
    j = int((HALB - y) / ZELLE)
    if 0 <= i < n and 0 <= j < n:
        return maske[j][i]
    return False


def land_pfad(x0, x1, y0, y1):
    """Lauflängen je Zeile im Ausschnitt (nm), y nach Norden; SVG-Koordinaten: x, -y."""
    teile = []
    for j in range(n):
        ytop = HALB - j * ZELLE
        if ytop <= y0 or ytop - ZELLE >= y1:
            continue
        i = 0
        while i < n:
            if maske[j][i]:
                k = i
                while k < n and maske[j][k]:
                    k += 1
                xa, xb = -HALB + i * ZELLE, -HALB + k * ZELLE
                xa, xb = max(xa, x0), min(xb, x1)
                if xb > xa:
                    teile.append(f"M{xa:g} {-ytop:g}h{xb - xa:g}v{ZELLE:g}h{xa - xb:g}z")
                i = k
            else:
                i += 1
    return "".join(teile)


PRUEF = {u["id"]: ist_land(u["position_nmi"]["x"], u["position_nmi"]["y"])
         for u in ST["red"]["units"] + ST["blue"]["units"] if u["type"] not in ("AIR", "HELO", "LAND") and u["status"] == "OK"}
SCHIFF_AN_LAND = [k for k, v in PRUEF.items() if v]

# ------------------------------------------------------------------ SVG-Bausteine
STRICH = 'stroke-dasharray="4 3"'
FARBE = {"CHN": "var(--chn)", "IND": "var(--ind)", "TWN": "var(--twn)"}


def kreis(z, seite, label, gestrichelt=True, fs=3.4):
    x, y = z["mitte_nm"]
    r = z["radius_nm"]
    return (f'<circle cx="{x}" cy="{-y}" r="{r}" fill="{FARBE[seite]}" fill-opacity=".10" stroke="{FARBE[seite]}" '
            f'stroke-width="1.2" vector-effect="non-scaling-stroke" {STRICH if gestrichelt else ""}/>'
            f'<text x="{x}" y="{-y - r - 1.5}" class="zl" style="font-size:{fs}px" fill="{FARBE[seite]}" text-anchor="middle">{html.escape(label)}</text>')


def symbol(u, gross=1.0):
    x, y = u["position_nmi"]["x"], -u["position_nmi"]["y"]
    seite = u["seite"]
    c = FARBE[seite]
    t = u["type"]
    s = 1.6 * gross
    if t in ("AIR", "HELO"):
        return f'<path d="M{x} {y - s}l{s} {s * 1.6}h{-2 * s}z" fill="{c}" stroke="var(--papier)" stroke-width=".6" vector-effect="non-scaling-stroke"><title>{html.escape(u["name"])}</title></path>'
    if t == "LAND":
        return f'<rect x="{x - s}" y="{y - s * .7}" width="{2 * s}" height="{1.4 * s}" fill="none" stroke="{c}" stroke-width="1.4" vector-effect="non-scaling-stroke"><title>{html.escape(u["name"])}</title></rect>'
    if t.startswith("SS"):
        return f'<path d="M{x - s} {y}a{s} {s * .6} 0 1 0 {2 * s} 0" fill="none" stroke="{c}" stroke-width="1.6" vector-effect="non-scaling-stroke"><title>{html.escape(u["name"])}</title></path>'
    gr = 1.25 if t in ("CV", "LHD", "LPD") else 1.0
    return f'<circle cx="{x}" cy="{y}" r="{s * gr}" fill="{c}" stroke="var(--papier)" stroke-width=".6" vector-effect="non-scaling-stroke"><title>{html.escape(u["name"])}</title></circle>'


def gitter(x0, x1, y0, y1, schritt, beschriftung=True, fs=3.2):
    teile = []
    k = math.ceil((x0 + HALB) / schritt)
    while -HALB + k * schritt <= x1:
        x = -HALB + k * schritt
        teile.append(f'<line x1="{x:g}" y1="{-y1:g}" x2="{x:g}" y2="{-y0:g}" class="gl"/>')
        if beschriftung and x + schritt <= x1 + 0.01 and schritt == FELD:
            teile.append(f'<text x="{x + schritt / 2:g}" y="{-y1 + fs * 1.1:g}" class="gk" style="font-size:{fs}px" text-anchor="middle">{10 + k:02d}</text>')
        k += 1
    k = math.ceil((y0 + HALB) / schritt)
    while -HALB + k * schritt <= y1:
        y = -HALB + k * schritt
        teile.append(f'<line x1="{x0:g}" y1="{-y:g}" x2="{x1:g}" y2="{-y:g}" class="gl"/>')
        if beschriftung and y + schritt <= y1 + 0.01 and schritt == FELD:
            teile.append(f'<text x="{x0 + 0.6:g}" y="{-(y + schritt / 2) + fs * .35:g}" class="gk" style="font-size:{fs}px">{10 + k:02d}</text>')
        k += 1
    return "".join(teile)


def massstab(x0, y0, laenge, fs):
    return (f'<g class="ms"><rect x="{x0}" y="{-y0}" width="{laenge}" height="{fs * .35}" fill="var(--tinte)"/>'
            f'<rect x="{x0 + laenge / 2}" y="{-y0}" width="{laenge / 2}" height="{fs * .35}" fill="var(--papier)" stroke="var(--tinte)" stroke-width=".8" vector-effect="non-scaling-stroke"/>'
            f'<text x="{x0}" y="{-y0 - fs * .4}" style="font-size:{fs}px" class="mt">0</text>'
            f'<text x="{x0 + laenge}" y="{-y0 - fs * .4}" style="font-size:{fs}px" class="mt" text-anchor="end">{laenge:g} nm</text></g>')


def nordpfeil(x, y, fs):
    return f'<g><path d="M{x} {-y}l{fs * .5} {fs * 1.4}l{-fs * .5} {-fs * .4}l{-fs * .5} {fs * .4}z" fill="var(--tinte)"/><text x="{x}" y="{-y + fs * 2.4}" style="font-size:{fs}px" text-anchor="middle" class="mt">N</text></g>'


def orte_svg(fs, auswahl=None):
    teile = []
    for k, o in S["karte"]["orte"].items():
        if auswahl and k not in auswahl:
            continue
        x, y = o["x_nm"], -o["y_nm"]
        art = o["quelle"]
        name = o["name"]
        sym = "hafen" if "Hafen" in name or k in ("SUAO",) else ("flug" if "Flug" in name or "Raum Taichung" in name or "Taoyuan" in name else "ort")
        if sym == "hafen":
            teile.append(f'<path d="M{x - 1.2} {y}h2.4M{x} {y - 1.4}v2.6" stroke="var(--tinte)" stroke-width="1.4" vector-effect="non-scaling-stroke"/>')
        elif sym == "flug":
            teile.append(f'<path d="M{x - 1.3} {y}h2.6M{x} {y - 1.3}v2.6M{x - .8} {y + 1.3}h1.6" stroke="var(--tinte)" stroke-width="1.1" vector-effect="non-scaling-stroke"/>')
        else:
            teile.append(f'<circle cx="{x}" cy="{y}" r=".8" fill="var(--tinte)"/>')
        teile.append(f'<text x="{x + 1.6}" y="{y + fs * .35}" style="font-size:{fs}px" class="ol">{html.escape(name)}</text>')
    return "".join(teile)


def landeabschnitt(fs):
    pts = " ".join(f"{p[0]:g},{-p[1]:g}" for p in [tuple(xy_ll(*q)) for q in S["karte"]["landeabschnitt_TW-N"]["poly_ll"]])
    t = [f'<polygon points="{pts}" fill="var(--ziel)" fill-opacity=".18" stroke="var(--ziel)" stroke-width="1.6" stroke-dasharray="5 3" vector-effect="non-scaling-stroke"/>']
    for name, a, b in S["karte"]["landeabschnitt_TW-N"]["straende"]:
        xa, ya = xy_ll(*a)
        xb, yb = xy_ll(*b)
        t.append(f'<line x1="{xa}" y1="{-ya}" x2="{xb}" y2="{-yb}" stroke="var(--ziel)" stroke-width="4" stroke-linecap="round" vector-effect="non-scaling-stroke"><title>{html.escape(name)}</title></line>')
    return "".join(t)


LAT0, LON0 = KA["georeferenz"]["zentrum"]
_A, _F = 6378137.0, 1 / 298.257223563
_E2 = _F * (2 - _F)
_P0 = math.radians(LAT0)
_M = _A * (1 - _E2) / (1 - _E2 * math.sin(_P0) ** 2) ** 1.5
_N = _A / math.sqrt(1 - _E2 * math.sin(_P0) ** 2)


def xy_ll(lat, lon):
    return (round(math.radians(lon - LON0) * _N * math.cos(_P0) / 1852, 2), round(math.radians(lat - LAT0) * _M / 1852, 2))


def svg_karte(seite, x0, x1, y0, y1, schritt, fs, titel, detail=False):
    w, h = x1 - x0, y1 - y0
    einheiten = [u for u in ST["red"]["units"] + ST["blue"]["units"] if seite == "GM" or u["seite"] == seite]
    zonen = []
    for k, z in S["startzonen"].items():
        zs = "TWN" if k.startswith("TWN") else k
        if seite == "GM" or zs in ("CHN", "IND"):
            zonen.append(kreis(z, zs, z["name"].split(" (")[0], fs=fs * .8))
    sym = "".join(symbol(u, 0.55 if detail else 1.0) for u in einheiten
                  if x0 <= u["position_nmi"]["x"] <= x1 and y0 <= u["position_nmi"]["y"] <= y1)
    auswahl = None if detail else ["KEELUNG", "TAIPEIPORT", "TAOYUAN", "TAIPEI", "HSINCHU", "TAICHUNG", "HUALIEN", "PINGTAN", "FUZHOU", "NANGAN", "MAGONG", "SUAO"]
    if detail:
        auswahl = ["KEELUNG", "TAIPEIPORT", "TAMSUI", "TAOYUAN", "GUANYIN", "TAIPEI", "LINKOU", "FUGUI", "HSINCHU", "SANTIAGO"]
    return (f'<svg viewBox="{x0} {-y1} {w} {h}" role="img" aria-label="{html.escape(titel)}" xmlns="http://www.w3.org/2000/svg">'
            f'<rect x="{x0}" y="{-y1}" width="{w}" height="{h}" fill="var(--see)"/>'
            f'<path d="{land_pfad(x0, x1, y0, y1)}" fill="var(--land)" shape-rendering="crispEdges"/>'
            f'<g>{gitter(x0, x1, y0, y1, schritt, True, fs * .85)}</g>'
            f'{landeabschnitt(fs)}{"".join(zonen)}<g>{orte_svg(fs, auswahl)}</g><g>{sym}</g>'
            f'{massstab(x1 - w * .32, y0 + h * .05, 10 if detail else 50, fs)}{nordpfeil(x1 - w * .06, y1 - h * .04, fs)}'
            f'</svg>')


STIL = """<style>
:root{--papier:#F4F5F2;--karte:#FFFFFF;--tinte:#1A2129;--grau:#5A6570;--linie:#D5DADC;--see:#DCEBF2;--land:#D9D3BF;
--gitter:#9FB4C0;--chn:#C0392B;--ind:#D9822B;--twn:#2363A8;--ziel:#7A3FA0;--akzent:#22456A;
--mono:ui-monospace,"SF Mono",Menlo,monospace;--text:system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--papier:#10151A;--karte:#171E25;--tinte:#E4E8EB;--grau:#9AA6B0;
--linie:#2A333B;--see:#0F2533;--land:#3A372D;--gitter:#3E5A6B;--chn:#F07A6E;--ind:#F2A65A;--twn:#79A9E6;--ziel:#C795E8;--akzent:#8DB3DC;color-scheme:dark}}
:root[data-theme="dark"]{--papier:#10151A;--karte:#171E25;--tinte:#E4E8EB;--grau:#9AA6B0;--linie:#2A333B;--see:#0F2533;--land:#3A372D;
--gitter:#3E5A6B;--chn:#F07A6E;--ind:#F2A65A;--twn:#79A9E6;--ziel:#C795E8;--akzent:#8DB3DC;color-scheme:dark}
*{box-sizing:border-box}html,body{margin:0;overflow-x:hidden}
body{background:var(--papier);color:var(--tinte);font-family:var(--text);font-size:16px;line-height:1.5}
.rahmen{max-width:46rem;margin:0 auto;padding:1rem 16px 3rem;display:flex;flex-direction:column;gap:1.1rem}
.leiste{font-family:var(--mono);font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--grau);border-top:3px solid var(--akzent);padding-top:.45rem;display:flex;flex-wrap:wrap;gap:.2rem 1rem}
.leiste b{color:var(--chn)}
h1{font-size:1.65rem;line-height:1.15;margin:.3rem 0 0}h2{font-size:1.15rem;margin:0 0 .4rem}
.karte{background:var(--karte);border:1px solid var(--linie);border-radius:6px;padding:6px}
svg{display:block;width:100%;height:auto}
.gl{stroke:var(--gitter);stroke-width:.5;vector-effect:non-scaling-stroke;opacity:.7}
.gk{fill:var(--grau);font-family:var(--mono)}.ol{fill:var(--tinte);font-family:var(--text);paint-order:stroke;stroke:var(--see);stroke-width:2px;stroke-linejoin:round}
.zl{font-family:var(--text);font-size:3.4px;font-weight:600;paint-order:stroke;stroke:var(--see);stroke-width:1.5px}
.mt{fill:var(--tinte);font-family:var(--mono)}
.leg{display:flex;flex-wrap:wrap;gap:.3rem .9rem;font-size:.85rem;color:var(--grau);margin:.4rem 2px 0}
.leg span{display:inline-flex;align-items:center;gap:.35rem}.dot{width:.8rem;height:.8rem;border-radius:50%;display:inline-block}
table{border-collapse:collapse;width:100%;font-size:.84rem;table-layout:fixed;overflow-wrap:anywhere}td,th{border-bottom:1px solid var(--linie);padding:.3rem .25rem;text-align:left;vertical-align:top}
th{color:var(--grau);font-weight:600}td.z{font-family:var(--mono);text-align:right;width:5.6rem}
.tab{overflow-x:auto}.hinweis{font-size:.85rem;color:var(--grau)}
.karte-box{background:var(--karte);border:1px solid var(--linie);border-radius:6px;padding:.8rem}
ul{margin:.2rem 0;padding-left:1.2rem}
</style>"""


def legende(seite):
    t = []
    for s, name in (("CHN", "China"), ("IND", "Indien"), ("TWN", "Taiwan")):
        if seite == "GM" or s == seite or (s != "TWN" and seite in ("CHN", "IND")):
            t.append(f'<span><i class="dot" style="background:{FARBE[s]}"></i>{name}</span>')
    t.append('<span>● Schiff · ◗ U-Boot · ▲ Luft · ▭ Heer</span>')
    t.append('<span><i class="dot" style="background:var(--ziel);border-radius:2px"></i>Landeabschnitt TW-N</span>')
    return '<div class="leg">' + "".join(t) + "</div>"


def einheiten_tabelle(seite):
    zeilen = []
    for u in ST["red"]["units"] + ST["blue"]["units"]:
        if seite != "GM" and u["seite"] != seite:
            continue
        menge = u.get("anzahl", "")
        zeilen.append(f'<tr><td>{html.escape(u["id"])}</td><td>{html.escape(u.get("klasse_real") or u["name"])}{" × " + str(menge) if menge else ""}</td>'
                      f'<td class="z">Feld {u["feld"]}</td><td>{html.escape(str(u.get("status", "")))}</td></tr>')
    return '<div class="tab"><table><tr><th>Kennung</th><th>Klasse</th><th>Ort</th><th>Zustand</th></tr>' + "".join(zeilen) + "</table></div>"


def entfernungen(seite):
    z = []
    for e in S["karte"]["entfernungen"]:
        txt = e["von"] + e["nach"]
        if seite == "IND" and "CHN" in e["von"] and "IND" not in txt:
            pass
        if seite != "GM" and ("Hualien" in txt and seite != "GM"):
            continue
        z.append(f'<tr><td>{html.escape(e["von"])} → {html.escape(e["nach"])}</td><td class="z">{e["nm"]:g} nm</td><td class="z">{e["peilung_grad"]:03d}°</td></tr>')
    return '<div class="tab"><table><tr><th>Strecke</th><th>Abstand</th><th>Peilung</th></tr>' + "".join(z) + "</table></div>"


def seite_html(seite, titel, leiste, unter, extra=""):
    gesamt = svg_karte(seite, -100, 100, -100, 100, 10, 4.2, "Lagekarte Taiwanstraße")
    detail = svg_karte(seite, 0, 70, -12, 32, 5, 1.6, "Ausschnitt TW-N", detail=True)
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titel)}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste">{leiste}</div>
<div><h1>{html.escape(titel)}</h1><p class="hinweis" style="margin:.3rem 0 0">{unter}</p></div>
<section><h2>Taiwanstraße · Felder 10 × 10 nm</h2><div class="karte">{gesamt}</div>{legende(seite)}
<p class="hinweis">Raster: Feld dddd = Spalte (West→Ost) + Zeile (Süd→Nord), SW-Feld 1010; Harpoon misst in Seemeilen. Küste aus KA-01 (OSM-Rasternäherung), Tiefen GEBCO 2026 — nicht zur Navigation.</p></section>
<section><h2>Landeabschnitt TW-N · Raster 5 nm</h2><div class="karte">{detail}</div>
<p class="hinweis">Abgrenzung TW-N schematisch [S]. Dicke Striche: Strand Taoyuan (Guanyin–Dayuan), Tamsui-Mündung/Hafen Taipeh, Hafen Keelung.</p></section>
<section class="karte-box"><h2>Entfernungen</h2>{entfernungen(seite)}</section>
{extra}
<section class="karte-box"><h2>Einheiten auf dieser Karte</h2>{einheiten_tabelle(seite)}</section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · Stand t0 (vor Zug 1, keine Ortungsphase gelaufen) · erzeugt mit zug6/zoomin/skripte/zi_karten.py</p>
</div></body></html>"""


GM_EXTRA = f"""<section class="karte-box"><h2>Nur Spielleitung</h2><ul>
<li>Taiwanische Startzonen und Einheiten sind auf keiner Seitenkarte; Ortung erst in Zug 1.</li>
<li>Prüfung Startpositionen gegen Landmaske: {"alle Schiffe auf See" if not SCHIFF_AN_LAND else "AN LAND: " + ", ".join(SCHIFF_AN_LAND)}.</li>
<li>Paketabgleich: {"alle Mengen gleich dem bestätigten Paket" if all(a["gleich"] for a in S["einheiten"]["paketabgleich"]) else "ABWEICHUNG"}.</li></ul></section>"""

DATEIEN = {
    "karte_gm.html": seite_html("GM", "Lagekarte ZI-2031-01 · Spielleitung", '<span><b>Nur Spielleitung</b></span><span>Zoom-in ZI-2031-01</span><span>t0</span>',
                                "Alle Seiten, alle Startpositionen. Nicht weitergeben.", GM_EXTRA),
    "karte_IND.html": seite_html("IND", "Lagekarte ZI-2031-01 · Indien", '<span><b>Vertraulich</b></span><span>Nur Jakob · Indien</span><span>t0</span>',
                                 "Eigene Kräfte, die abgesprochene Startzone Chinas und öffentlich bekannte Orte. Taiwanische Kräfte: noch keine Ortung."),
    "karte_CHN.html": seite_html("CHN", "Lagekarte ZI-2031-01 · China", '<span><b>Vertraulich</b></span><span>Nur Andi · China</span><span>t0</span>',
                                 "Eigene Kräfte, die abgesprochene Startzone Indiens und öffentlich bekannte Orte. Taiwanische Kräfte: noch keine Ortung."),
}
for name, inhalt in DATEIEN.items():
    open(os.path.join(ZI, name), "w").write(inhalt)
    print(name, len(inhalt))
print("Schiffe an Land:", SCHIFF_AN_LAND)
land_anteil = sum(sum(r) for r in maske) / (n * n)
print("Landanteil Maske:", round(land_anteil, 3))
