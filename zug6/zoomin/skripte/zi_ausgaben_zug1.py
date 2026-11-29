#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Ausgaben nach Harpoon-Zug 1 (Halt 0430): Protokoll (vault), Verlauf (wertefrei), wertefreier Excon-Stand,
Lagebilder und Karten IND/CHN (nur eigene Ortung), Befehlsformulare Zug 2 (RF-01).

Liest vault/hpn_gamestate_werte.json, vault/zug1_log.md, vault/zug1_rechnung.json, vault/wuerfe_ZI.json.
Außerhalb von vault/ wird keine Harpoon-Zahl geschrieben (Reichweiten, Schadenspunkte, Fahrtgrenzen, Munitionszahlen).

    python3 zug6/zoomin/skripte/zi_ausgaben_zug1.py      (nach zi_harpoon_zug.py)
"""
import copy
import html
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
V = os.path.join(ZI, "vault")
REPO = os.path.abspath(os.path.join(ZI, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "werkzeuge"))
import rueckfrage_formular as RF  # noqa: E402

W = json.load(open(os.path.join(V, "hpn_gamestate_werte.json")))
RE = json.load(open(os.path.join(V, "zug1_rechnung.json")))
WP = json.load(open(os.path.join(V, "wuerfe_ZI.json")))
LOGTXT = open(os.path.join(V, "zug1_log.md")).read()
PUB0 = json.load(open(os.path.join(V, "hpn_gamestate_ZI-2031-01_t0_kopie.json")))
SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
T = "0430"
U = {u["id"]: u for u in W["red"]["units"] + W["blue"]["units"]}


def feld(x, y):
    return f"{int(math.floor((x + 100) / 10)) + 10:02d}{int(math.floor((y + 100) / 10)) + 10:02d}"


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def peil(a, b):
    return (math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360


TREFF = (-45.0, -5.0)


def schwerpunkt(ids):
    p = [(U[i]["position_nmi"]["x"], U[i]["position_nmi"]["y"]) for i in ids]
    return sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)


CHN_S = ["CHN-DDG-1", "CHN-DDG-2", "CHN-DDG-3", "CHN-DDG-4", "CHN-FFG-1", "CHN-FFG-2", "CHN-LHD-1", "CHN-LPD-1", "CHN-LST-GRP"]
IND_S = ["IND-CV-1", "IND-DDG-1", "IND-FFG-1"]
rc = dist(schwerpunkt(CHN_S), TREFF)
ri = dist(schwerpunkt(IND_S), TREFF)
an_c = rc / RE["v_chn"] * 60
an_i = ri / RE["v_ind"] * 60


def uhr(min_ab_0430):
    m = 4 * 60 + 30 + round(min_ab_0430)
    return f"{m // 60:02d}{m % 60:02d}"


ANK_C, ANK_I = uhr(an_c), uhr(an_i)

# ================================================================== 1. wertefreier Excon-Stand
PUB = copy.deepcopy(PUB0)
pu = {u["id"]: u for u in PUB["red"]["units"] + PUB["blue"]["units"]}
FELDER = ["position_nmi", "feld", "course_deg", "speed_kts", "depth", "altitude", "emcon", "radar_on", "sonar_mode", "status"]
for uid, u in U.items():
    if uid in pu:
        for k in FELDER:
            if k in u:
                pu[uid][k] = u[k]
        if "in_der_luft" in u:
            pu[uid]["in_der_luft"] = u["in_der_luft"]
    else:
        blk = "blue" if u["seite"] == "TWN" else "red"
        neu = {k: u[k] for k in ("id", "name", "side", "seite", "type", "anzahl", "gruppe_von", "klasse_real", "beleg", "position_nmi", "feld",
                                  "course_deg", "kurs_deg", "speed_kts", "depth", "altitude", "emcon", "radar_on", "status", "auftrag", "start",
                                  "ziel_nmi", "ladung", "lw01") if k in u}
        if uid == "CHN-LST-GRP":
            neu["notes"] = ("Z6-ZI-02 (a): Zahl nach Bedarf (12 000 Mann abzüglich Type 075/071, 250 Mann je LST, Güte C); übersteigt den "
                            "Klassenbestand → Tischfrage (Journal Z6-ZI-04 Nr. 2). Werte: vault/hpn_gamestate_werte.json")
            neu["_werte"] = "vault/hpn_gamestate_werte.json"
        PUB[blk]["units"].append(neu)
for blk in ("red", "blue"):
    PUB[blk]["contacts"] = []
    for c in W[blk].get("contacts", []):
        PUB[blk]["contacts"].append({k: v for k, v in c.items()})
PUB["environment"] = {k: v for k, v in W["environment"].items()}
PUB["turn_number"], PUB["game_time"], PUB["turn_type"] = W["turn_number"], W["game_time"], W["turn_type"]
PUB["turn_log"] = W["turn_log"]
PUB["dice_log"] = [{"datei": "vault/wuerfe_ZI.json (gitignoriert)", "anzahl": len(WP["wuerfe"])}]
PUB["halt"] = W["halt"]
PUB["master_plot"]["all_units"] = W["master_plot"]["all_units"]
PUB["_blatt"] = (PUB.get("_blatt", "") + " — Stand nach Harpoon-Zug 1 (0430), wertefrei; Werte und Wurfprotokoll nur in vault/.")
json.dump(PUB, open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json"), "w"), ensure_ascii=False, indent=1)

# ================================================================== 2. Protokoll (vault, mit Werten)
wz = "\n".join(f"| {w['nr']} | {w['seed']} | {w['zweck']} | {w['wuerfel']} | {w['ergebnis']} | "
               f"{'—' if w.get('erfolg_bei') is None else ('≤' + str(w['erfolg_bei']) + (' → Erfolg' if w.get('erfolg') else ' → kein Erfolg'))} |"
               for w in WP["wuerfe"])


def kontaktzeilen(seite):
    blk = "blue" if seite == "TWN" else "red"
    z = []
    for c in W[blk]["contacts"]:
        if c["seite"] != seite:
            continue
        z.append(f"| {c['kontakt']} | {c['gm_ref']} | {c['sensor']} | {c.get('feld') or '—'} | {c['klassifikation']} | {c['bericht']} |")
    return "\n".join(z) or "| — | — | — | — | — | keine |"


sonar_tab = "\n".join(f"| {s['beob']} | {s['ziel']} | {s['sonar']} ({s['band']}) | {s['mod']} | {s['mod_reichweite']} | {s['entf']} | {s['chance']} | "
                      f"{s.get('wurf', '—')} |" for s in sorted(RE["sonar"], key=lambda s: -s["chance"])[:12])
pos_tab = "\n".join(f"| {u['id']} | {u.get('feld')} | {u['position_nmi']['x']:.1f} / {u['position_nmi']['y']:.1f} | "
                    f"{u.get('course_deg', u.get('kurs_deg', '—'))} | {u.get('speed_kts', '—')} | {u.get('depth') or u.get('altitude') or '—'} | "
                    f"{u.get('emcon', '—')} |"
                    for u in W["red"]["units"] + W["blue"]["units"] if u.get("position_nmi"))
PROT = f"""# ZI-2031-01 · Gefechtsprotokoll Excon · 0400–0430 (Harpoon-Zug 1, Intermediate)

**NUR SPIELLEITUNG — enthält Harpoon-Werte (vault/, gitignoriert).** Regelort harpoon5-game-master SKILL.md v2.4 + references
(detection.md, movement.md), GG-01 §7/§15, Szenario ZI-2031-01, Journal Z6-ZI-01, Z6-ZI-02, Z6-ZI-04 (Setzungen dieses Zuges).
Seeds: Start 20310300, Zug 1 = 20310301 (Z6-ZI-02). Würfe: vault/wuerfe_ZI.json ({len(WP['wuerfe'])} Einträge).

**Halt: 0430, Ende der Ortungsphase von Zug 1.** Erster Feindkontakt beider Lager; nach SKILL.md §3.1 Nr. 3 (»if contact → switch
to Tactical Turns«) geht das Gefecht ab 0430 in 3-Minuten-Züge über. Erster echter Entscheidungspunkt der Spieler (Auftrag).

{LOGTXT}

## 5 · Kontakte je Seite um 0430 (Lagerteilung keine)

### China
| Kontakt | wahr | Sensor | Feld | Stufe | Bericht |
|---|---|---|---|---|---|
{kontaktzeilen('CHN')}

### Indien
| Kontakt | wahr | Sensor | Feld | Stufe | Bericht |
|---|---|---|---|---|---|
{kontaktzeilen('IND')}

### Taiwan
| Kontakt | wahr | Sensor | Feld | Stufe | Bericht |
|---|---|---|---|---|---|
{kontaktzeilen('TWN')}

Nicht erfasst: Chinas und Indiens ES (kein taiwanischer Sender in Sichtlinie — Tien Kung III Linkou jenseits des Horizonts,
E-2K noch am Boden, Kampfflugzeuge Radar aus); taiwanische Radare (nur TK-III Linkou an, kein Gegner in Sichtlinie); alle
Sonarpaare (Tafel unten); Sicht (Nacht, > 20 nm). Link-16-Sender der F-16 (PL-01) nicht gerechnet: die Träger sind für China und
Indien bereits per Radar erfasst, das Ergebnis änderte das Lagebild nicht [Vermerk].

## 6 · Sonar passiv — höchste Chancen (vollständig in zug1_rechnung.json)
| Sucher | Ziel | Sonar | Mod | 50 %-Reichweite nm | Abstand nm | Chance % | Wurf |
|---|---|---|---|---|---|---|---|
{sonar_tab}

## 7 · Würfe
| Nr | Seed | Zweck | Würfel | Ergebnis | Bewertung |
|---|---|---|---|---|---|
{wz}

## 8 · Positionen 0430 (Master Plot)
| Einheit | Feld | x / y nm | Kurs | Fahrt kn | Tiefe/Höhe | EMCON |
|---|---|---|---|---|---|---|
{pos_tab}

## 9 · Verluste, Auflagen, nächste Schritte
- Verluste: keine (Intermediate Turn ohne Kampf). CHN v = 0,00 < 0,30. Keine Kernwaffen.
- Treffpunkt Feld 1519 rechnerisch: CHN-Gruppe {rc:.1f} nm → {ANK_C}, IND-Gruppe {ri:.1f} nm → {ANK_I} (bei gleicher Fahrt).
- Nächster Zug: Tactical Turn 2 (0430–0433), Seed 20310302. Taiwan-KI erhält NUR vault/twn_sicht_t0430.json (gg01.py sicht, Zug 2);
  Excon-Protokoll und Filterliste liegen getrennt in vault/gg01_z2/.
- Bis zur Rückkehr der Formulare laufen die stehenden Befehle weiter; China feuert nach seiner Feuerregel nur auf **erkannte**
  Kampfflugzeuge — die drei Luftkontakte sind unidentifiziert (keine Kennung), deshalb kein Feuer ohne neuen Befehl.
"""
open(os.path.join(V, f"gefecht_protokoll_bis_{T}.md"), "w").write(PROT)

# ================================================================== 3. Verlauf (wertefrei)
VERL = f"""# ZI-2031-01 · Gefechtsverlauf (Kurzfassung, wertefrei)

*Nur Spielleitung (enthält beide Seiten). Harpoon-Werte, Würfe und Rechnung: `vault/gefecht_protokoll_bis_{T}.md` (lokal).*

## Harpoon-Zug 1 · 0400–0430 · Intermediate (Annäherung)

**Start (Seed 20310300).** Oberflächenduct gewürfelt: keiner. Verdunstungsduct liegt an (Lesart Szenario). Doktrinvarianz Taiwans
(GG-01 §7) mit dem Partieseed gewürfelt: Tempo und Risikobereitschaft je eine Stufe vorsichtiger, Aufklärungsschwerpunkt Luft
etwas höher. Umwelt nach Z6-ZI-02: Seegang 3, Nacht; übrige Umweltwerte nach den Vorschlägen des Szenarios [S].

**Setzungen der Spielleitung (Journal Z6-ZI-04):** {RE['n_lst']} Landungsschiffe Type 072A/B ergänzen die chinesische Landungsgruppe
(Bedarf für 12 000 Mann; übersteigt den Klassenbestand → Tischfrage), Indiens 2 000 Mann fahren auf acht davon. Marschfahrt beider
Verbände nach festem Kriterium, weil die Befehle keine Fahrt nennen. Luftfahrzeuge starten nach den Bereitzeiten der Regel;
Befehle ohne Ladung lösen erst das Bewaffnen aus.

**Bewegung.** China: Kampf- und Landungsgruppe geschlossen auf Kurs {round(RE['kurs_chn']):03d} zum Treffpunkt Feld 1519, {RE['v_chn']} kn;
Landungsgruppe westlich der Kampfschiffe. U-Boote leise Richtung TW-N. Indien: Verband auf Kurs {round(RE['kurs_ind']):03d} zum Treffpunkt,
{RE['v_ind']} kn; Kalvari hält in der Startzone. Rechnerische Ankunft am Treffpunkt: China {ANK_C}, Indien {ANK_I}.
Taiwan: Kidd-Verband Richtung Keelung, Cheng-Kung-Verband vor die Tamsui-Mündung, Kang-Ding-Verband vor Guanyin, U-Boote in ihre
Sperrräume; ab 0410 drei U-Jagd-Hubschrauber, ab 0420 zwei F-16-Rotten und eine Mirage-Rotte als Luftschirm über der Küste.
Frühwarner E-2K startet nach Regel erst 0440. Chinesische und indische Flugzeuge: noch am Boden bzw. an Deck (Bewaffnen läuft).

**Ortung 0430 — erster Kontakt.**
- China: die Suchradare des Geleits erfassen drei Luftkontakte über der Nordwestküste Taiwans (vor Tamsui, über Guanyin und
  zwischen Guanyin und Hsinchu), mittlere Höhe, unidentifiziert.
- Indien: das Radar der Visakhapatnam erfasst zwei dieser Luftkontakte (Raum Guanyin/Hsinchu), unidentifiziert.
- Taiwan: Luftschirm und Kang-Ding-Verband peilen die Radarsender des chinesischen Geleits (Typen erkannt) und des indischen
  Geleits; nur Peilungen nach Westen bzw. Westsüdwesten, keine Kreuzpeilung, keine Entfernung. Der chinesische Zerstörer Type 055
  wurde nur über sein Navigationsradar gepeilt (Hauptradar LPI). Landungsgruppe und Vikrant (passiv) sind nicht geortet.
- Sonar: zwei Wurfchancen (taiwanisches U-Boot gegen chinesischen Zerstörer, je etwa 1 %), beide ohne Erfolg. Keine Sichtung.

**Kampf und Verluste:** keine (Intermediate Turn). China-Rückzugsauflage: nicht berührt.

**Halt 0430** am ersten Entscheidungspunkt. Ab 0430 taktische Züge (3 min). Würfe bis hier: {len(WP['wuerfe'])}
(1 Duct, 6 Doktrinvarianz, 2 Sonar).

**Jetzt zu entscheiden.** China: Umgang mit drei unidentifizierten Luftkontakten (Feuerregel gilt nur für erkannte
Kampfflugzeuge), Zahl und Ladung der Luftmittel, Fahrt zum Treffpunkt, Meldung an Indien. Indien: dasselbe für zwei Kontakte
unter »nur Selbstverteidigung«, Start und Ladung der Aufklärer, Meldung an China. Taiwan (KI, Zug 2): nach Sichtdatei.
"""
open(os.path.join(ZI, "gefecht_verlauf.md"), "w").write(VERL)

# ================================================================== 4. Karten (Seitenkarten mit eigener Ortung)
src = open(os.path.join(HIER, "zi_karten.py")).read().split("GM_EXTRA = ")[0]
ns = {"__file__": os.path.join(HIER, "zi_karten.py"), "__name__": "zi_karten_lib"}
exec(compile(src, "zi_karten_lib", "exec"), ns)
SEITENSTAND = copy.deepcopy(PUB)
SEITENSTAND["red"]["units"] = [u for u in SEITENSTAND["red"]["units"] if u["id"] != "IND-AMPH-1"]  # Ort = chinesische Landungsgruppe, für Indien nicht sichtbar
ns["ST"] = SEITENSTAND


def kontakt_svg(seite, detail):
    blk = "blue" if seite == "TWN" else "red"
    t = []
    s = 1.3 if detail else 2.4
    fs = 1.5 if detail else 3.6
    for c in W[blk]["contacts"]:
        if c["seite"] != seite or not c.get("position_nmi"):
            continue
        x, y = c["position_nmi"]["x"], -c["position_nmi"]["y"]
        t.append(f'<g><path d="M{x} {y - s}l{s} {s}l{-s} {s}l{-s} {-s}z" fill="none" stroke="var(--twn)" stroke-width="1.6" '
                 f'vector-effect="non-scaling-stroke"><title>Kontakt {c["kontakt"]} · {html.escape(c["bericht"])}</title></path>'
                 f'<text x="{x + s * 1.2}" y="{y - s * .6}" style="font-size:{fs}px" class="zl" fill="var(--twn)">{c["kontakt"]}</text></g>')
        bez = U[c["bezug"]]["position_nmi"] if c.get("bezug") in U else None
        if bez and not detail:
            t.append(f'<line x1="{bez["x"]}" y1="{-bez["y"]}" x2="{x}" y2="{y}" stroke="var(--twn)" stroke-width=".7" stroke-dasharray="2 2" '
                     f'vector-effect="non-scaling-stroke" opacity=".6"/>')
    return "".join(t)


def treffpunkt_svg(detail):
    if detail:
        return ""
    x, y = TREFF
    return (f'<rect x="{x - 5}" y="{-y - 5}" width="10" height="10" fill="none" stroke="var(--ziel)" stroke-width="1.6" stroke-dasharray="3 2" '
            f'vector-effect="non-scaling-stroke"/><text x="{x}" y="{-y + 9}" class="zl" style="font-size:3.4px" fill="var(--ziel)" '
            f'text-anchor="middle">Treffpunkt 1519</text>')


def karte_seite(seite, titel, leiste, unter):
    gesamt = ns["svg_karte"](seite, -100, 100, -100, 100, 10, 4.2, "Lagekarte Taiwanstraße 0430")
    detail = ns["svg_karte"](seite, 0, 70, -12, 32, 5, 1.6, "Ausschnitt TW-N 0430", detail=True)
    gesamt = gesamt.replace("</svg>", treffpunkt_svg(False) + kontakt_svg(seite, False) + "</svg>")
    detail = detail.replace("</svg>", kontakt_svg(seite, True) + "</svg>")
    blk = "red"
    kz = "".join(f'<tr><td>{c["kontakt"]}</td><td>Feld {c["feld"]}</td><td>{c["peilung_deg"]:03d}° / {c["entfernung_nmi"]:g} nm von '
                 f'{html.escape(U[c["bezug"]]["klasse_real"])}</td><td>{html.escape(c["bericht"])}</td></tr>'
                 for c in W[blk]["contacts"] if c["seite"] == seite)
    leg = ns["legende"](seite).replace("</div>", '<span>◇ Kontakt (eigene Ortung)</span></div>')
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titel)}</title>{ns['STIL']}</head><body><div class="rahmen">
<div class="leiste">{leiste}</div>
<div><h1>{html.escape(titel)}</h1><p class="hinweis" style="margin:.3rem 0 0">{unter}</p></div>
<section><h2>Taiwanstraße · 0430 · Felder 10 × 10 nm</h2><div class="karte">{gesamt}</div>{leg}
<p class="hinweis">Eigene Einheiten und eigene Ortung. Gestrichelte Linie: Radarpeilung vom erfassenden Schiff. Raster Feld dddd = Spalte + Zeile, SW 1010.</p></section>
<section><h2>Ausschnitt TW-N · Raster 5 nm</h2><div class="karte">{detail}</div></section>
<section class="karte-box"><h2>Kontakte 0430</h2><div class="tab"><table><tr><th>Nr.</th><th>Ort</th><th>Peilung / Abstand</th><th>Bericht</th></tr>{kz}</table></div></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · Stand 0430 nach Harpoon-Zug 1 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_zug1.py</p>
</div></body></html>"""


for seite, spieler, staat in (("IND", "Jakob", "Indien"), ("CHN", "Andi", "China")):
    open(os.path.join(ZI, f"karte_{seite}_t{T}.html"), "w").write(karte_seite(
        seite, f"Lagekarte ZI-2031-01 · {staat} · 0430", f'<span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>0430</span>',
        "Eigene Kräfte und eigene Ortung. Der Verbündete erscheint nicht (kein gemeinsamer Datenlink); Treffpunkt wie befohlen."))

# ================================================================== 5. Lagebilder
STIL = ns["STIL"]


def eigene(seite):
    zeilen = []
    for u in W["red"]["units"]:
        if u["seite"] != seite:
            continue
        name = u.get("klasse_real") or u["name"]
        if u.get("gruppe_von"):
            name = u["name"]
        menge = f" × {u['anzahl']}" if u.get("anzahl") and not u.get("gruppe_von") and u["type"] != "LST" else ""
        if u["type"] == "LST":
            menge = f" × {u['anzahl']}"
        lage = f"Feld {u.get('feld')}"
        if u["id"] == "IND-AMPH-1":
            zeilen.append(f"<tr><td>{html.escape(name)} (2 000 Mann)</td><td class='z'>—</td><td>auf chinesischem Transportraum</td>"
                          f"<td>eingeschifft (Z6-ZI-02 a)</td></tr>")
            continue
        kf = ""
        if u.get("course_deg") is not None and u.get("speed_kts"):
            kf = f" · {u['course_deg']:03d}° / {u['speed_kts']} kn"
        elif u.get("speed_kts"):
            kf = f" · {u['speed_kts']} kn"
        tiefe = f" · {u['depth'].lower()}" if u.get("depth") not in (None, "SURFACE") else ""
        emc = u.get("emcon", "")
        emc = "Radar an" if u.get("radar_on") else ("passiv" if emc and "nach erstem" not in emc else "")
        zustand = u.get("status", "OK")
        if zustand == "OK":
            zustand = "unbeschädigt"
        zeilen.append(f"<tr><td>{html.escape(name + menge)}</td><td class='z'>{lage}</td><td>{html.escape((kf + tiefe).strip(' ·'))}"
                      f"{(' · ' + emc) if emc else ''}</td><td>{html.escape(zustand)}</td></tr>")
    return "<div class='tab'><table><tr><th>Einheit</th><th>Ort</th><th>Kurs · Fahrt · Sender</th><th>Zustand</th></tr>" + "".join(zeilen) + "</table></div>"


def kontakte(seite):
    z = []
    for c in W["red"]["contacts"]:
        if c["seite"] != seite:
            continue
        z.append(f"<li><b>{c['kontakt']}</b> · Feld {c['feld']} · Peilung {c['peilung_deg']:03d}°, {c['entfernung_nmi']:g} nm von "
                 f"{html.escape(U[c['bezug']]['klasse_real'])} · Luft, mittlere Höhe · <b>unidentifiziert</b> (keine Kennung; Kurs und Fahrt "
                 f"erst, wenn der Track steht)</li>")
    return "<ul>" + "".join(z) + "</ul>"


def lagebild(seite, spieler, staat, partner_name, formular, extra_li):
    anz = len([c for c in W["red"]["contacts"] if c["seite"] == seite])
    ank = ANK_C if seite == "CHN" else ANK_I
    feuer = ("Ihre Feuerregel: »Feuer frei auf erkannte Kriegsschiffe und Kampfflugzeuge Taiwans«. Diese Kontakte sind nicht erkannt — "
             "ohne neuen Befehl schießt Ihr Verband nicht auf sie." if seite == "CHN" else
             "Ihre Feuerregel: »nur Selbstverteidigung«. Keiner der Kontakte greift an — Ihr Verband schießt nicht.")
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lagebild {staat} 0430</title>{STIL}</head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>ZI-2031-01 · 0430</span></div>
<div><h1>Lagebild {staat} · 0430</h1><p class="hinweis" style="margin:.3rem 0 0">15.04.2031, 04:30 Uhr Ortszeit, Nacht (Dämmerung ab 04:42, Sonnenaufgang 05:32).
Seegang 3. Ab jetzt laufen 3-Minuten-Züge: Ihr Verband hat <b>Feindberührung</b>.</p></div>
<section class="karte-box"><h2>Was geschah 04:00–04:30</h2><ul>
<li>Ihr Verband lief wie befohlen geschlossen zum Treffpunkt Feld 1519 (Ankunft bei gleicher Fahrt etwa {ank}).</li>
{extra_li}
<li>Keine Schäden, keine Verluste, keine Munition verbraucht.</li></ul></section>
<section class="karte-box"><h2>Ortung · {anz} Kontakt{'e' if anz != 1 else ''}</h2>{kontakte(seite)}
<p class="hinweis">{feuer}</p>
<p class="hinweis">Nur Ihre eigene Ortung. Was {partner_name} sieht, wissen Sie nur, wenn es Ihnen gemeldet wird (kein gemeinsamer Datenlink).</p></section>
<section class="karte-box"><h2>Eigene Kräfte</h2>{eigene(seite)}
<p class="hinweis">Munition: voll, kein Verbrauch. Bestände und Ladungen L1 … in Ihrem lokalen Werteblatt <b>lagebild_{seite}_werte.html</b>.</p></section>
<section class="karte-box"><h2>Ihre Befehle für die nächsten Züge</h2>
<p><a href="../rueckfragen/{formular}.html">{formular}.html</a> · Karte: <a href="karte_{seite}_t{T}.html">karte_{seite}_t{T}.html</a></p>
<p class="hinweis">Bis Ihr Block eintrifft, gelten Ihre bisherigen Befehle weiter. Als Wunsch schreiben; das Ergebnis würfelt die Regel.</p></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_zug1.py</p>
</div></body></html>"""


CHN_LI = ("<li>Geleit (Type 055, Type 052D, Type 054A) mit Suchradar an, Landungsgruppe passiv. Dazu ergänzt die Spielleitung "
          f"{RE['n_lst']} Landungsschiffe Type 072A/B (Bedarf für Ihre 10 000 Mann und Indiens 2 000 Mann, Tischentscheid Z6-ZI-02; die Zahl "
          "übersteigt den heutigen Klassenbestand und geht an den Tisch). Sie laufen in Ihrer Landungsgruppe.</li>"
          f"<li>Marschfahrt {RE['v_chn']} kn — Ihr Befehl nannte keine Fahrt; die Spielleitung wählte nach festem Kriterium (Journal Z6-ZI-04).</li>"
          "<li>U-Boote: leise Richtung Nordtaiwan, wie befohlen (»Verteidigung ausschalten«); Feuer nur nach Ihrer Feuerregel.</li>"
          "<li>Luft: Ihr Befehl nannte weder Zahl noch Ladung. Bewaffnen läuft seit 04:00; Frühwarner KJ-500 frühestens 04:40, "
          "Schläge mit Lenkwaffen frühestens 05:00. Noch kein Flugzeug in der Luft — Zahl und Ladung bitte im Formular.</li>")
IND_LI = ("<li>Visakhapatnam und Nilgiri mit Radar an, Vikrant passiv. Kalvari hält in der Startzone (kein Befehl).</li>"
          f"<li>Marschfahrt {RE['v_ind']} kn — Ihr Befehl nannte keine Fahrt; die Spielleitung wählte nach festem Kriterium (Journal Z6-ZI-04).</li>"
          "<li>Ihre 2 000 Mann fahren auf chinesischen Landungsschiffen (Tischentscheid Z6-ZI-02), nicht auf der Vikrant.</li>"
          "<li>Aufklärer: »4 zum Treffpunkt, 4 nach Feld 2121« ohne Ladung. Kampfflugzeuge fliegen nicht unbewaffnet in den Kampfraum: "
          "leichte Luft-Luft-Ladung, Bewaffnen bis 04:30 — die acht MiG-29K stehen <b>ab jetzt startbereit</b> an Deck. Ka-31 und MH-60R: "
          "nicht befohlen, an Deck.</li>")
FORM_C = "Befehle_ZI_2031_01_Z2_ANDI_CHINA"
FORM_I = "Befehle_ZI_2031_01_Z2_JAKOB_INDIEN"
open(os.path.join(ZI, f"lagebild_CHN_t{T}.html"), "w").write(lagebild("CHN", "Andi", "China", "Indien", FORM_C, CHN_LI))
open(os.path.join(ZI, f"lagebild_IND_t{T}.html"), "w").write(lagebild("IND", "Jakob", "Indien", "China", FORM_I, IND_LI))

# ================================================================== 6. Formulare Zug 2 (RF-01)
FEUER = ["Feuerregel unverändert", "nur Selbstverteidigung", "Feuer nur auf Befehl",
         "Feuer frei auf erkannte Kriegsschiffe und Kampfflugzeuge Taiwans",
         "Feuer frei auf alle Luftkontakte im Raum TW-N, die nicht als eigen oder verbündet erkannt sind"]
EMCON = ["unverändert (Geleit aktiv, Hauptschiff passiv)", "Radar AUS – nur passiv (schweigen)", "Radar AN – alle Schiffe aktiv"]
KONTAKT_FRAGE = ("Um 04:30 hat Ihr Verband {n} Luftkontakte (unidentifiziert, mittlere Höhe) über der Nordwestküste Taiwans. "
                 "Ab jetzt laufen 3-Minuten-Züge. Was soll Ihr Verband gegenüber diesen Kontakten tun?")


def formular(kurz, fr, spieler, staat, datei, n_k, luft_text, extra, kenntnis):
    return {
        "datei": datei, "titel": "Gefecht Taiwanstraße · Befehle ab 04:30", "fraktion": fr, "staat": staat.lower(), "spieler": spieler,
        "zug": 6, "leiste": ["Vertraulich", f"Nur {spieler} · {staat}", "Zoom-in ZI-2031-01 · Harpoon-Zug 2 ff."],
        "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl (»Ich möchte …«, »Wir befehlen …«). Was dabei "
                 "herauskommt, würfelt die Regel. Leere Felder heißen: die bisherigen Befehle gelten weiter.",
        "abschnitte": [
            {"kopf": "1 · Die Luftkontakte", "fragen": [
                {"frage": KONTAKT_FRAGE.format(n=n_k), "felder": [
                    {"id": f"{kurz}_z2_feuerregel", "typ": "auswahl", "label": "Feuerregel ab 04:30", "optionen": FEUER},
                    {"id": f"{kurz}_z2_kontakte", "typ": "langtext", "label": "Verhalten gegenüber den Kontakten (optional)",
                     "platzhalter": "»Ich möchte die Kontakte weiter beobachten und erst bekämpfen, wenn …«"}]}]},
            {"kopf": "2 · Kurs, Fahrt, Sender", "fragen": [
                {"frage": "Ihr Verband läuft zum Treffpunkt Feld 1519. Fahrt nannte Ihr Befehl nicht; die Spielleitung hat nach festem "
                          "Kriterium gewählt (siehe Lagebild).", "felder": [
                    {"id": f"{kurz}_z2_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld je Gruppe (optional)",
                     "platzhalter": "»Ich möchte mit 18 kn weiter zum Feld 1519 …«"},
                    {"id": f"{kurz}_z2_emcon", "typ": "auswahl", "label": "Radar (EMCON)", "optionen": EMCON},
                    {"id": f"{kurz}_z2_uboot", "typ": "langtext", "label": "U-Boot(e) (optional)",
                     "platzhalter": "»Das U-Boot soll …«"}]}]},
            {"kopf": "3 · Luftoperationen", "fragen": [
                {"frage": luft_text, "felder": [
                    {"id": f"{kurz}_z2_luft", "typ": "langtext", "label": "Starts: Auftrag, Raum (Feld), Zahl, Ladung (L-Nummer aus Ihrem Werteblatt)",
                     "platzhalter": "»Ich möchte 4 Maschinen mit Ladung L2 als Luftschirm über Feld … «"},
                    {"id": f"{kurz}_z2_fruehwarnung", "typ": "langtext", "label": "Frühwarnung und Bordhubschrauber (optional)",
                     "platzhalter": "»Der Frühwarner soll über Feld … kreisen, Radar an …«"}]}]},
            {"kopf": "4 · Verbündeter", "fragen": [
                {"frage": "Sie haben keinen gemeinsamen Datenlink. Was Sie dem Verbündeten per Funk melden, gibt die Spielleitung als "
                          "Ihre Meldung weiter — zugeschrieben, nicht als Tatsache.", "felder": [
                    {"id": f"{kurz}_z2_meldung", "typ": "langtext", "label": "Meldung an den Verbündeten (optional)",
                     "platzhalter": "»Wir melden: …«"}]}]},
        ] + extra,
        "kenntnis": kenntnis,
        "fuss": "SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehle ab Harpoon-Zug 2 · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
    }


GEM = ["Ab 04:30 laufen taktische Züge zu 3 Minuten. Ihre Befehle gelten als stehende Befehle, bis Sie neue schicken.",
       "Ein Befehl ohne Ladung löst erst das Bewaffnen aus (Bereitzeit nach Regel); ohne Zahl wählt die Spielleitung nach festem Kriterium und schreibt es ins Journal.",
       "Indien und China kämpfen in einem Lager; Beschuss untereinander ist ausgeschlossen. Keine Kernwaffen."]
CHN_F = formular("chn", "CHN", "Andi", "China", FORM_C, len([c for c in W["red"]["contacts"] if c["seite"] == "CHN"]),
                 "Noch kein chinesisches Flugzeug in der Luft. KJ-500 frühestens 04:40; Lenkwaffenschläge frühestens 05:00, sobald Zahl und "
                 "Ladung feststehen. Mittel: 24 J-16, 16 J-10C, 8 J-20, 12 Wing Loong II, 12 CH-4B, 1 KJ-500, 12 Z-10, Bordhubschrauber Z-9.",
                 [{"kopf": "5 · Angriff auf Taipeh", "fragen": [
                     {"frage": "Ihr Befehl: nach dem Treffen mit Indien Angriff Richtung Hafen Taipeh, wenn Indien mitzieht. Der Treffpunkt "
                               f"ist bei gleicher Fahrt etwa {ANK_C} erreicht.", "felder": [
                         {"id": "chn_z2_angriff", "typ": "langtext", "label": "Bedingung oder Zeitpunkt für den Angriff (optional)",
                          "platzhalter": "»Ich möchte den Angriff beginnen, sobald …«"}]}]}],
                 GEM + ["Auflage: Rückzug ab 30 % Verlust (gemessen nach Gewicht der Einheiten). Stand 04:30: kein Verlust."])
IND_F = formular("ind", "IND", "Jakob", "Indien", FORM_I, len([c for c in W["red"]["contacts"] if c["seite"] == "IND"]),
                 "Acht MiG-29K stehen ab 04:30 bewaffnet (leichte Luft-Luft-Ladung) für Ihre Aufklärung bereit; die übrigen acht, zwei Ka-31 "
                 "und die MH-60R an Deck. Bitte Zahl, Raum und Ladung nennen.",
                 [{"kopf": "5 · Mitziehen", "fragen": [
                     {"frage": "China will nach dem Treffen Richtung Hafen Taipeh angreifen, wenn Indien mitzieht. Der Treffpunkt ist bei gleicher "
                               f"Fahrt etwa {ANK_I} erreicht. Sie können Ihre Absicht schon jetzt festlegen.", "felder": [
                         {"id": "ind_z2_mitziehen", "typ": "auswahl", "label": "Absicht nach dem Treffen",
                          "optionen": ["noch offen", "Indien zieht mit (Angriff Richtung Hafen Taipeh)", "Indien zieht nicht mit", "Indien zieht nur mit Luftdeckung mit"]},
                         {"id": "ind_z2_mitziehen_text", "typ": "langtext", "label": "Bedingungen (optional)",
                          "platzhalter": "»Ich möchte mitziehen, wenn …«"}]}]}],
                 GEM)
for b in (CHN_F, IND_F):
    print("Formular:", RF.schreibe(b, os.path.join(REPO, "zug6", "rueckfragen", b["datei"] + ".html")))
print("geschrieben: Protokoll, Verlauf, Stand, Karten, Lagebilder", ANK_C, ANK_I)
