#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Ausgaben nach dem Block der Befehlsrunde 4 (»schnell auflösen«, Harpoon-Zuege 6-25, 04:42-05:42).

Angepasst aus zi_ausgaben_resolver.py (Halt 0442); Lagebilder/Karten t<T>, Formulare Befehlsrunde 5 (R5), Taiwan-Sicht.

Liest den Resolver-Stand vault/hpn/hpn_gamestate.json (NUR SPIELLEITUNG) und schreibt:
  vault/gefecht_protokoll_bis_<T>.md (Excon), vault/wuerfe_ZI.json (ab Nr. 94 nur Verweise auf das Resolver-Journal),
  vault/twn_sicht_t<T>.json (Taiwan-Sicht, ohne fremde Ungeortete), gefecht_verlauf.md (wertefrei, fortgeschrieben),
  hpn_gamestate_ZI-2031-01.json (wertefrei), lagebild_/karte_{IND,CHN}_t<T>.html (nur eigene Ortung plus per Meldung
  Geteiltes), Formulare zug6/rueckfragen/Befehle_ZI_2031_01_Z4_{JAKOB_INDIEN,ANDI_CHINA}.html.

Sichtregel je Spieler (Lager ANGREIFER, Teilung keine; Z6-ZI-08): Indien = eigene Ortung + Meldung Chinas (alle
chinesischen Kontakte, Form TL); China = eigene Ortung (Indien meldet nichts). Der Resolver fuehrt Kontakte je Block
(red = CHN + IND, Befund B8): getrennt wird ueber erfasst_von (Beobachter der Seite) und den Zug der Erfassung.
Verbuendete Luftfahrzeuge im eigenen Radar erscheinen als unidentifizierte Luftkontakte (Lesart Z6-ZI-07 C 5), gerechnet
wie DET-03 (Suchradar an, Reichweite gegen Signatur, Sichtlinie; kein Wurf) — nur Anzeige, nicht im Stand (Befund B9).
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
HPN = os.path.join(V, "hpn")
REPO = os.path.abspath(os.path.join(ZI, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "werkzeuge"))
import rueckfrage_formular as RF  # noqa: E402

S = json.load(open(os.path.join(HPN, "hpn_gamestate.json")))
T = S["game_time"]
ZUGN = S["turn_number"]
T_TXT = f"{T[:2]}:{T[2:]}"
U = {u["id"]: u for b in ("red", "blue") for u in S[b]["units"]}
LZ = {l["id"]: l for l in S["master_plot"]["landziele"]}
SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
PUB = json.load(open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json")))
EX = S.get("_excon", {})
JOURNAL = os.path.join(HPN, "work", f"journal_T{ZUGN}.jsonl")
SCHIFF_M = {"A": 40, "B": 30, "C": 20, "D": 12, "E": 6, "F": 6, "G": 6}
SCHIFF_Z = {"A": 50, "B": 35, "C": 25, "D": 15, "E": 6, "F": 6, "G": 6}
TREFF = (-45.0, -5.0)


def feld(x, y):
    return f"{int(math.floor((x + 100) / 10)) + 10:02d}{int(math.floor((y + 100) / 10)) + 10:02d}"


def P(u):
    return (u["position_nmi"]["x"], u["position_nmi"]["y"])


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def peil(a, b):
    return (math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360


def hoehe_m(u, rolle):
    if u.get("type") in ("AIR", "HELO"):
        if u.get("altitude_m") is not None:
            return float(u["altitude_m"])
        return 4750.0 if u.get("altitude") == "MEDIUM" else (150.0 if u["type"] == "HELO" else 1000.0)
    if str(u.get("depth") or "SURFACE").upper() != "SURFACE":
        return None
    return float((SCHIFF_M if rolle == "s" else SCHIFF_Z).get(u.get("size_class"), 30))


def los(h1, h2):
    return 1.23 * (math.sqrt(h1 * 3.28084) + math.sqrt(h2 * 3.28084))


def seite_von(uid):
    u = U.get(uid)
    return u.get("seite") if u else None


GRUPPE_NAME = {"IND-AIR-MIG29K": "MiG-29K", "CHN-AIR-J10C": "J-10C", "CHN-AIR-J20": "J-20"}


def kurzname(uid):
    u = U[uid]
    n = (u.get("_excon", {}).get("name") or u.get("einheitendaten", {}).get("class_name") or uid).split(" (")[0]
    for k, v in GRUPPE_NAME.items():
        n = n.replace(k, v)
    return n


EMITTER_KLASSE = {"SPS-48E": "Zerstörer Kee-Lung-Klasse (ex-US Kidd)", "SPS-49(v)5": "Zerstörer Kee-Lung-Klasse (ex-US Kidd)",
                  "RDY-1": "Bordradar Mirage 2000-5", "APS-145": "Frühwarnflugzeug E-2 Hawkeye",
                  "Chang Shan": "Flugabwehrsystem Tien Kung III"}


# ================================================================== Sicht je Spieler
def sicht(seite):
    """-> Liste Kontaktzeilen der Seite (eigene Ortung), Kennungen der Seite."""
    eigen_nr = {c["gm_ref"]: c["kontakt"] for c in S["red"]["contacts"] if c.get("seite") == seite}
    zeilen = {}
    for c in S["red"]["contacts"]:
        if c.get("zug") != ZUGN:
            continue
        ev = [x for x in (c.get("erfasst_von") or []) if seite_von(x) == seite]
        if not ev and c.get("seite") == seite:          # Peilkontakte alter Form (PV-1): Beobachter aus den Peilungen
            ev = sorted({p["von"] for p in c.get("peilungen") or [] if seite_von(p["von"]) == seite})
        if not ev:
            continue
        g = c["gm_ref"]
        if g in zeilen:
            zeilen[g]["beob"] = sorted(set(zeilen[g]["beob"]) | set(ev))
            zeilen[g]["emitter"] = sorted(set(zeilen[g]["emitter"]) | set(c.get("emitter") or []))
            continue
        zeilen[g] = {"nr": eigen_nr.get(g, c["kontakt"]), "gm_ref": g, "beob": ev, "emitter": list(c.get("emitter") or []),
                     "klass": c.get("klassifikation"), "erst": c.get("erstkontakt") or T,
                     "track": c.get("track_turns") or 0, "quelle": "eigene Ortung"}
    # Lesart C5: verbuendete Luftfahrzeuge im eigenen Suchradar
    n = 0
    for z in [u for u in S["red"]["units"] if u.get("seite") != seite and u.get("type") in ("AIR", "HELO")]:
        if z["id"] in zeilen:
            continue
        beob = []
        for b in [u for u in S["red"]["units"] if u.get("seite") == seite and u.get("radar_on")]:
            hb, hz = hoehe_m(b, "s"), hoehe_m(z, "z")
            if hb is None:
                continue
            sig = z["einheitendaten"].get("signature_radar")
            rr = max([r["range_nmi"].get(sig) or 0 for r in (b.get("sensors") or {}).get("radars", [])
                      if "Nav" not in str(r.get("function"))] or [0])
            d = dist(P(b), P(z))
            if d <= rr and d <= los(hb, hz):
                beob.append(b["id"])
        if beob:
            n += 1
            nr = eigen_nr.get(z["id"]) or f"#L{n}"
            alt_r = next((c for c in S["red"]["contacts"] if c.get("seite") == seite and c["gm_ref"] == z["id"]), {})
            zeilen[z["id"]] = {"nr": nr, "gm_ref": z["id"], "beob": beob, "emitter": [], "klass": "LUFT",
                               "erst": alt_r.get("erstkontakt") or T, "track": 1 if alt_r else 0, "quelle": "eigene Ortung"}
    rows = sorted(zeilen.values(), key=lambda r: (r["gm_ref"] not in eigen_nr, len(r["nr"]), r["nr"]))
    # Befund B8: der Block red fuehrt CHN- und IND-Kontakte mit gemeinsamer Nummernfolge -> fuer die Anzeige der Seite
    # eindeutig machen (Kontakte unter fremder Nummer erhalten die naechste freie Nummer der Seite)
    used, nmax = set(), max([int(x[1:]) for x in eigen_nr.values() if x[1:].isdigit()] + [0])
    for r_ in rows:
        if r_["nr"] in used:
            nmax += 1
            r_["nr"] = f"#{nmax}"
        used.add(r_["nr"])
    return sorted(rows, key=lambda r: (len(r["nr"]), r["nr"]))


def beschreibung(r, bezugseite):
    z = U.get(r["gm_ref"])
    radar_beob = [b for b in r["beob"] if U[b].get("radar_on")]
    pz = P(z) if z else None
    teile = []
    if radar_beob and z:
        teile.append(f"Feld {feld(*pz)}")
        b0 = min(radar_beob, key=lambda b: dist(P(U[b]), pz))
        teile.append(f"{peil(P(U[b0]), pz):03.0f}°, {dist(P(U[b0]), pz):.0f} nm von {kurzname(b0)}")
        if z["type"] in ("AIR", "HELO"):
            teile.append("Luft, " + {"MEDIUM": "mittlere Höhe", "LOW": "niedrig"}.get(z.get("altitude"), "Höhe unbekannt"))
            teile.append("Gruppe (3 oder mehr)" if (z.get("anzahl") or 1) >= 3 else "Einzel- oder Rottenziel")
            ex = z.get("_excon") or {}
            kreist = z["speed_kts"] < 40 or (((ex.get("plan") or {}).get("nach_ziel") in ("halten", "begleiten") or "Abfang" not in str(ex.get("auftrag"))) and ex.get("am_ziel") and z.get("fahrt_soll_kts") in (None, 0, 0.0) and ex.get("ziel_nmi")
                                              and dist(pz, (ex["ziel_nmi"]["x"], ex["ziel_nmi"]["y"])) < 0.5)
            if r["track"] >= 1:
                teile.append("kreist ortsfest" if kreist else
                             f"Kurs {z['course_deg']:03.0f}°, rund {int(round(z['speed_kts'] / 50.0) * 50)} kn")
            else:
                teile.append("Kurs/Fahrt ab dem nächsten Zug")
        else:
            teile.append("Überwasser")
    elif z or r["gm_ref"] in LZ:
        pos = pz or P(LZ[r["gm_ref"]])
        pl = [f"{peil(P(U[b]), pos):03.0f}° von {kurzname(b)} (Feld {feld(*P(U[b]))})" for b in r["beob"]]
        teile.append("Peilung " + "; ".join(pl[:3]) + (f" und {len(pl) - 3} weitere" if len(pl) > 3 else ""))
        ws = sorted({round(peil(P(U[b]), pos)) for b in r["beob"]})
        if len(ws) >= 2 and max(ws) - min(ws) >= 30:
            teile.append(f"Kreuzpeilung Feld {feld(*pos)}")
        else:
            teile.append("keine Entfernung (nur eine Peilbasis)")
    if r["emitter"]:
        teile.append("Radarsender " + ", ".join(r["emitter"]) + " gepeilt" +
                     "".join(f" ({EMITTER_KLASSE[e]})" for e in r["emitter"][:1] if e in EMITTER_KLASSE))
    else:
        teile.append("unidentifiziert")
    return " · ".join(teile)


SICHT = {"IND": sicht("IND"), "CHN": sicht("CHN")}


# ================================================================== Wurfprotokoll: Block Zuege 6-25, nur Verweise
ZUEGE = list(range(6, ZUGN + 1))
WP = json.load(open(os.path.join(V, "wuerfe_ZI.json")))
WP["wuerfe"] = [w for w in WP["wuerfe"] if w.get("zug") not in ZUEGE]
nr = max(w["nr"] for w in WP["wuerfe"]) + 1
W_VON = nr
mech_zahl = {}
N_W = 0
for zn in ZUEGE:
    for z in open(os.path.join(HPN, "work", f"journal_T{zn}.jsonl"), encoding="utf-8"):
        e = json.loads(z)
        if e.get("art") == "wurf":
            WP["wuerfe"].append({"nr": nr, "zug": zn, "verweis": f"vault/hpn/work/journal_T{zn}.jsonl#{e['id']}",
                                 "mechanik": e.get("mechanik"), "zweck": e.get("zweck")})
            mech_zahl[e["mechanik"]] = mech_zahl.get(e["mechanik"], 0) + 1
            nr += 1
            N_W += 1
W_BIS = nr - 1
json.dump(WP, open(os.path.join(V, "wuerfe_ZI.json"), "w"), ensure_ascii=False, indent=1)


# ================================================================== wertefreier Excon-Stand
pu = {u["id"]: u for u in PUB["red"]["units"] + PUB["blue"]["units"]}
for uid, u in U.items():
    p = {"position_nmi": {"x": round(u["position_nmi"]["x"], 2), "y": round(u["position_nmi"]["y"], 2)},
         "feld": feld(*P(u)), "course_deg": u.get("course_deg"), "speed_kts": u.get("speed_kts"), "depth": u.get("depth"),
         "altitude": u.get("altitude"), "emcon": u.get("emcon"), "radar_on": u.get("radar_on")}
    if uid in pu:
        pu[uid].update(p)
    else:
        blk = "blue" if u["side"] == "BLUE" else "red"
        neu = {"id": uid, "name": u["_excon"]["name"], "side": u["side"], "seite": u["seite"], "type": u["type"],
               "anzahl": u.get("anzahl"), "gruppe_von": u["_excon"].get("gruppe_von"), "status": "IN DER LUFT",
               "start": u["_excon"].get("start"), "auftrag": u["_excon"].get("auftrag"), "_werte": "vault/hpn/hpn_gamestate.json"}
        neu.update(p)
        PUB[blk]["units"].append(neu)
        pu[uid] = neu
PUB["turn_number"], PUB["game_time"], PUB["turn_type"] = ZUGN, T, S["turn_type"]
PUB["dice_log"] = [{"datei": "vault/wuerfe_ZI.json und vault/hpn/work/journal_T*.jsonl (gitignoriert)", "anzahl": len(WP["wuerfe"])}]
PUB["halt"] = {"zeit": T, "grund": "Ende des 60-Minuten-Blocks (Z6-ZI-12) ohne Schusswechsel; Seezielschläge Indiens und Chinas "
               "in der Luft, noch außerhalb der Waffenreichweite; RULES-GAP Zielübergabe/Feuerleitung der J-10C (Tisch)",
               "naechster_zug": f"Harpoon-Zug {ZUGN + 1} ({T}–{T[:2]}{int(T[2:]) + 3:02d}), Seed {20310300 + ZUGN + 1}"}
PUB["_blatt"] = PUB.get("_blatt", "").split(" — Stand nach")[0] + (f" — Stand nach Harpoon-Zug {ZUGN} ({T}), wertefrei; Werte, "
                                                                     "Journal und Würfe nur in vault/.")
json.dump(PUB, open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json"), "w"), ensure_ascii=False, indent=1)

# ================================================================== Karten
src = open(os.path.join(HIER, "zi_karten.py")).read().split("GM_EXTRA = ")[0]
ns = {"__file__": os.path.join(HIER, "zi_karten.py"), "__name__": "zi_karten_lib"}
exec(compile(src, "zi_karten_lib", "exec"), ns)
ST = copy.deepcopy(PUB)
for blk in ("red", "blue"):
    ST[blk]["units"] = [u for u in ST[blk]["units"] if u.get("position_nmi") and u["id"] in U]
ns["ST"] = ST
STIL = ns["STIL"]


def kontakt_svg(zeilen, detail, farbe="var(--twn)"):
    t = []
    s = 1.3 if detail else 2.4
    fs = 1.5 if detail else 3.6
    for r in zeilen:
        z = U.get(r["gm_ref"])
        radar = any(U[b].get("radar_on") for b in r["beob"])
        titel = html.escape(f"Kontakt {r['nr']} · {r['txt']}")
        if radar and z:
            x, y = z["position_nmi"]["x"], -z["position_nmi"]["y"]
            t.append(f'<g><path d="M{x} {y - s}l{s} {s}l{-s} {s}l{-s} {-s}z" fill="none" stroke="{farbe}" stroke-width="1.6" '
                     f'vector-effect="non-scaling-stroke"><title>{titel}</title></path>'
                     f'<text x="{x + s * 1.2}" y="{y - s * .6}" style="font-size:{fs}px" class="zl" fill="{farbe}">{r["nr"]}</text></g>')
        elif not detail:
            pos = P(z) if z else P(LZ[r["gm_ref"]])
            for b in r["beob"][:3]:
                x0, y0 = P(U[b])
                w = math.radians(peil((x0, y0), pos))
                x1, y1 = x0 + 70 * math.sin(w), y0 + 70 * math.cos(w)
                t.append(f'<line x1="{x0}" y1="{-y0}" x2="{x1:.1f}" y2="{-y1:.1f}" stroke="{farbe}" stroke-width=".9" '
                         f'stroke-dasharray="1 2" vector-effect="non-scaling-stroke" opacity=".8"><title>{titel}</title></line>'
                         f'<text x="{x1:.1f}" y="{-y1:.1f}" style="font-size:{fs * .8}px" class="zl" fill="{farbe}">{r["nr"]}</text>')
    return "".join(t)


def treffpunkt_svg():
    x, y = TREFF
    return (f'<rect x="{x - 5}" y="{-y - 5}" width="10" height="10" fill="none" stroke="var(--ziel)" stroke-width="1.6" '
            f'stroke-dasharray="3 2" vector-effect="non-scaling-stroke"/><text x="{x}" y="{-y + 9}" class="zl" '
            f'style="font-size:3.4px" fill="var(--ziel)" text-anchor="middle">Treffpunkt 1519</text>')


MELDUNG_IND = []        # Chinas Meldung an Indien (TL)
for r in SICHT["CHN"]:
    m = dict(r)
    m["nr"] = "China " + r["nr"]
    m["quelle"] = f"Meldung Chinas (TL, Stand {T_TXT})"
    MELDUNG_IND.append(m)
for s_, liste in (("IND", SICHT["IND"]), ("CHN", SICHT["CHN"])):
    for r in liste:
        r["txt"] = beschreibung(r, s_)
for r in MELDUNG_IND:
    r["txt"] = beschreibung(r, "CHN")


def karte_seite(seite, spieler, staat):
    eigen = SICHT[seite]
    mel = MELDUNG_IND if seite == "IND" else []
    gesamt = ns["svg_karte"](seite, -100, 100, -100, 100, 10, 4.2, f"Lagekarte Taiwanstraße {T}")
    detail = ns["svg_karte"](seite, -20, 70, -25, 32, 5, 1.9, f"Ausschnitt TW-N {T}", detail=True)
    gesamt = gesamt.replace("</svg>", treffpunkt_svg() + kontakt_svg(eigen, False) + kontakt_svg(mel, False, "var(--grau)") + "</svg>")
    detail = detail.replace("</svg>", kontakt_svg(eigen, True) + kontakt_svg(mel, True, "var(--grau)") + "</svg>")
    kz = "".join(f'<tr><td>{html.escape(r["nr"])}</td><td>{r["erst"]}</td><td>{html.escape(r["txt"])}</td></tr>' for r in eigen)
    if mel:
        kz += "".join(f'<tr><td>{html.escape(r["nr"])}</td><td>Meldung</td><td>{html.escape(r["txt"])}</td></tr>' for r in mel)
    leg = ns["legende"](seite).replace("</div>", '<span>◇ Kontakt (eigene Ortung) · ··· Peilung ohne Entfernung'
                                       + (' · grau: Meldung Chinas' if mel else '') + '</span></div>')
    unter = ("Eigene Kräfte und eigene Ortung" + (", dazu Chinas Kontakte als Meldung (Time Late: Warnung, keine Feuerleitung)."
                                                  if mel else ". Indien hat bisher nichts gemeldet."))
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lagekarte {staat} {T}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>{T}</span></div>
<div><h1>Lagekarte ZI-2031-01 · {staat} · {T_TXT}</h1><p class="hinweis" style="margin:.3rem 0 0">{unter}</p></div>
<section><h2>Taiwanstraße · {T_TXT} · Felder 10 × 10 nm</h2><div class="karte">{gesamt}</div>{leg}
<p class="hinweis">Punktlinie: Peilung eines Radarsenders, Entfernung unbekannt. Raster Feld dddd = Spalte + Zeile, SW 1010.</p></section>
<section><h2>Ausschnitt TW-N · Raster 5 nm</h2><div class="karte">{detail}</div></section>
<section class="karte-box"><h2>Kontakte {T_TXT}</h2><div class="tab"><table><tr><th>Nr.</th><th>seit</th><th>Ortung</th></tr>{kz}</table></div></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · Stand {T_TXT} nach Harpoon-Zug {ZUGN} · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_block.py</p>
</div></body></html>"""


KARTE = False   # Z6-ZI-15: Karte nur bei grossen Wendepunkten (Schlag mit Treffern, Verluste, Landung) — hier keiner
if KARTE:
    for seite, spieler, staat in (("IND", "Jakob", "Indien"), ("CHN", "Andi", "China")):
        open(os.path.join(ZI, f"karte_{seite}_t{T}.html"), "w").write(karte_seite(seite, spieler, staat))

# ================================================================== Lagebilder
AE = {a["von"]: a for a in EX.get("aeusserungen", [])}
TWN_RUF = next(a for a in EX.get("aeusserungen", []) if a["von"] == "TWN" and a["art"] == "Funkspruch")["inhalt"]


def eigene(seite):
    zeilen = []
    for u in S["red"]["units"]:
        if u.get("seite") != seite:
            continue
        name = (u.get("_excon", {}).get("name") or u["einheitendaten"].get("class_name") or u["id"]).split(" (")[0]
        for k_, v_ in GRUPPE_NAME.items():
            name = name.replace(k_, v_)
        if u["type"] in ("AIR", "HELO"):
            kf = f"{u['course_deg']:03.0f}° · " + {"MEDIUM": "mittlere Höhe", "LOW": "niedrig"}.get(u.get("altitude"), "")
        elif str(u.get("depth") or "SURFACE") != "SURFACE":
            kf = f"{u['course_deg']:03.0f}° / {u['speed_kts']:g} kn · getaucht"
        else:
            kf = f"{u['course_deg']:03.0f}° / {u['speed_kts']:g} kn"
        sender = " · Radar an" if u.get("radar_on") else " · passiv"
        zeilen.append(f"<tr><td>{html.escape(name)}</td><td class='z'>Feld {feld(*P(u))}</td><td>{html.escape(kf)}{sender}</td>"
                      f"<td>unbeschädigt</td></tr>")
    return ("<div class='tab'><table><tr><th>Einheit</th><th>Ort</th><th>Kurs · Lage · Sender</th><th>Zustand</th></tr>"
            + "".join(zeilen) + "</table></div>")


def liste(zeilen):
    return "<ul>" + "".join(f"<li><b>{html.escape(r['nr'])}</b> (seit {r['erst']}) · {html.escape(r['txt'])}</li>" for r in zeilen) + "</ul>"



# ================================================================== Lagetexte Block 04:42-05:42
mig = U["IND-AIR-MIG29K-ABF"]
pm = P(mig)
cv = U["IND-CV-1"]
d_heim = dist(pm, P(cv))
rest = mig.get("range_remaining_nmi") or 0
spiel = rest - d_heim
zuege_spiel = max(0, int(spiel // 23))
spaet = 5 * 60 + 42 + 3 * zuege_spiel
spaet_txt = f"{spaet // 60:02d}:{spaet % 60:02d}"
szs = U["IND-AIR-MIG29K-SZS"]
j10 = U["CHN-AIR-J10C-SZS"]
ddg = U["TWN-DDG-1"]
d_szs = dist(P(szs), P(ddg))
d_j10 = dist(P(j10), P(ddg))
n_ind = {r["gm_ref"]: r["nr"] for r in SICHT["IND"]}
n_chn = {r["gm_ref"]: r["nr"] for r in SICHT["CHN"]}
d_m2 = dist(P(U["TWN-AIR-M2K-ALARM2"]), P(szs))
WARN_19 = next((a["inhalt"] for a in reversed(EX.get("aeusserungen", [])) if a.get("zug") == ZUGN and a["von"] == "TWN"), "")
WARN_9 = next((a["inhalt"] for a in EX.get("aeusserungen", []) if a.get("zug") == 6 and a["von"] == "TWN"), "")
IND_LI = (f"<li><b>MiG-29K über Feld 2220.</b> Ihre vier MiG-29K erreichten 04:44 die Feldmitte 2220 (über See, rund 3 nm vor "
          "der Küste bei Guanyin) und kreisen dort, Radar aus, nur Selbstverteidigung. Zwei Mirage-Rotten begleiten sie seit 04:48 "
          f"in rund 2 nm Abstand mit Bordradar im Suchbetrieb (Kontakte {n_ind.get('TWN-AIR-M2K-CAP', '—')}, "
          f"{n_ind.get('TWN-AIR-M2K-ALARM', '—')}); keine Feuerleitaufschaltung, kein Flugkörper. Um 04:42 empfingen die MiG-29K "
          f"einen zweiten Warnruf; Taiwan lässt erklären: {html.escape(WARN_9)}</li>"
          f"<li><b>Treibstoff MiG-29K:</b> der Rückflug zum Träger (rund {d_heim:.0f} nm) muss spätestens gegen {spaet_txt} beginnen "
          "(ohne Reserve).</li>"
          "<li><b>Seezielschlag.</b> Die zwölf MiG-29K an Deck wurden ab 04:42 mit 4 Kh-31A und 4 R-73 je Flugzeug bewaffnet und "
          f"starteten 05:32 bis 05:37:30 (je 30 s). Die Gruppe fliegt auf die von China gemeldete Lage der beiden Kee-Lung-Zerstörer "
          f"(Kurs {szs['course_deg']:03.0f}°, mittlere Höhe, Radar aus) und steht um {T_TXT} rund {d_szs:.0f} nm vor ihnen — noch "
          "außerhalb der Reichweite der Kh-31A. Der direkte Weg führt über Nordtaiwan.</li>"
          + (f"<li><b>Abfang des Seezielschlags:</b> eine Rotte über Taiwan dreht auf Ihre Gruppe ein, Bordradar an (Kontakt "
             f"{n_ind['TWN-AIR-M2K-ALARM2']}). " if 'TWN-AIR-M2K-ALARM2' in n_ind else "<li><b>Warnruf an den Seezielschlag:</b> ")
          + f"Auf der Notfrequenz ein Warnruf an Ihre Gruppe; Taiwan lässt erklären: {html.escape(WARN_19)}</li>"
          "<li>Die Flugabwehrradare Tien Kung III senden weiter; die beiden Kee-Lung-Zerstörer bleiben gepeilt. Verband 21 kn, "
          "Ka-31 kreist voraus. Kalvari ohne neuen Befehl.</li>"
          f"<li><b>China meldet</b> (Time Late) seine Kontakte, Stand {T_TXT}, siehe unten — darunter die beiden Zerstörer mit "
          "Radarlage seines Frühwarners und die vier Tien-Kung-III-Stellungen (gepeilt).</li>")
IND_DRAN = ("<ul><li><b>MiG-29K über 2220:</b> Rückflug zum Träger (Treibstoff) oder weiter halten bis zum spätesten Abflug?</li>"
            "<li><b>Seezielschlag:</b> Weg zu den Zerstörern — direkt über Nordtaiwan (Flugabwehr Tien Kung III; Taiwan erklärt, "
            "wer die Küste überfliegt, werde ohne weitere Warnung bekämpft) oder um Taiwan herum über See? Kh-31A auf beide "
            "Zerstörer, sobald in Reichweite? Verhalten gegenüber der abfangenden Rotte und dem Warnruf.</li>"
            "<li><b>Feuerregel</b> der beiden Gruppen; Antwort an Taiwan auf der Notfrequenz (optional); Meldung an China.</li>"
            "<li>Verband, Ka-31, Kalvari; wie oft angehalten werden soll.</li></ul>")
CHN_LI = (f"<li><b>KJ-500</b> steht seit 04:48 auf Station Feld 1423, Radar an. Er erfasst die beiden taiwanischen Zerstörer "
          f"(Kontakte {n_chn.get('TWN-DDG-1', '—')}, {n_chn.get('TWN-DDG-2', '—')}) auf Radar und peilt ihre Radare SPS-48E/SPS-49 "
          "(Zerstörer Kee-Lung-Klasse); dazu peilt er die vier Flugabwehrradare Tien Kung III (Linkou, Taipeh, Keelung, Taoyuan).</li>"
          "<li><b>Seezielschlag gestartet:</b> acht J-10C (je 2 YJ-83K, 2 PL-10, Zusatztanks) und acht J-20 (Jagdschutz) starteten "
          f"05:32 bis 05:35:30 aus Fuzhou und fliegen auf die Lage der Zerstörer (Kurs {j10['course_deg']:03.0f}°, mittlere Höhe, "
          f"Radar aus); um {T_TXT} rund {d_j10:.0f} nm vor den Zerstörern. Die J-10C haben die Zerstörer selbst noch nicht geortet; "
          "kein Flugkörper gestartet.</li>"
          "<li><b>Flugplatzschlag:</b> zwölf J-16 (GB-6) und acht J-10C Begleitschutz warten weiter auf die Unterdrückung der "
          "Flugabwehr. Dafür wurden nach festem Kriterium vier J-16 mit Anti-Radar-Flugkörpern YJ-91 ausgerüstet (je eine Tien-Kung-"
          "Stellung), bereit 05:42; acht weitere J-16 mit je 4 YJ-83K für den Seezielschlag ebenfalls bereit 05:42.</li>"
          "<li><b>Luftlage über Taiwan:</b> die beiden Rotten neben der unidentifizierten Gruppe über Feld 2220 begleiten sie mit "
          "Bordradar; eine weitere Rotte schaltet ihr Bordradar ein und dreht nach Westen. Auf der Notfrequenz Warnrufe einer "
          "taiwanischen Stelle an unbekannte Luftfahrzeuge.</li>"
          "<li>Verband 18 kn; U-Boote leise Richtung Landezone, keine Ortung. Ihre Kontakte gehen als Meldung an Indien. "
          "Indien meldet nichts.</li>")
CHN_DRAN = ("<ul><li><b>Seezielschlag (RULES-GAP, Tisch):</b> Die J-10C orten die Zerstörer nicht selbst. Ob sie auf die Radarlage "
            "des KJ-500 feuern dürfen, hängt an der Datenlinkstufe (das Datenblatt nennt den Link nur geschätzt) und am Kampfsystem "
            "der J-10C (im Datenblatt nicht angegeben) — beides entscheidet der Tisch. Ihre Absicht: Start nur auf Peilung (geringe "
            "Lösungsgüte), weiter anfliegen bis zur eigenen Ortung, oder zurückhalten?</li>"
            "<li><b>Flugplatzschlag:</b> Die Flugabwehr-Unterdrückung ist ab 05:42 startbereit — jetzt ansetzen, mit welchen Zielen, "
            "oder zurückstellen? Die acht J-16 mit YJ-83K ebenfalls einsetzen?</li>"
            "<li><b>Feuerregel</b> für J-20 und J-10C; KJ-500, Verband, U-Boote, Meldung an Indien; wie oft angehalten werden soll.</li></ul>")


def lagebild(seite, spieler, staat, formular, li, dran):
    eigen = SICHT[seite]
    mel = MELDUNG_IND if seite == "IND" else []
    feuer = ("Ihre Feuerregel: »nur Selbstverteidigung« (außer dem befohlenen Flugplatzschlag). Niemand griff an; Ihre Einheiten "
             "schossen nicht." if seite == "CHN" else
             "Ihre Feuerregel: »nur Selbstverteidigung«. Niemand griff an; Ihre Einheiten schossen nicht.")
    mel_html = ("<section class='karte-box'><h2>Meldung Chinas · " + str(len(mel)) + " Kontakte (Stand " + T_TXT + ", Time Late)</h2>"
                + liste(mel) + "<p class='hinweis'>Chinesische Kontaktnummern. Warnung, keine Feuerleitung; als Meldung Chinas "
                "weitergegeben, nicht von der Spielleitung geprüft dargestellt.</p></section>") if mel else ""
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lagebild {staat} {T}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>ZI-2031-01 · {T}</span></div>
<div><h1>Lagebild {staat} · {T_TXT}</h1><p class="hinweis" style="margin:.3rem 0 0">15.04.2031, Morgen (Sonnenaufgang 05:32). Seegang 3. 3-Minuten-Züge; nach 60 Minuten »schnell auflösen« hält das Gefecht
um {T_TXT} für die Befehlsrunde 5.</p></div>
<section class="karte-box"><h2>Was geschah 04:42–{T_TXT}</h2><ul>{li}
<li>Keine Schäden, keine Verluste, keine Munition verbraucht. Keine Kernwaffen.</li></ul></section>
<section class="karte-box"><h2>Eigene Ortung · {len(eigen)} Kontakt{'e' if len(eigen) != 1 else ''}</h2>{liste(eigen)}
<p class="hinweis">{feuer}</p></section>
{mel_html}
<section class="karte-box"><h2>Was Sie jetzt entscheiden</h2>{dran}</section>
<section class="karte-box"><h2>Eigene Kräfte</h2>{eigene(seite)}
<p class="hinweis">Munition: voll, kein Verbrauch.</p></section>
<section class="karte-box"><h2>Befehlsrunde 5 · ab {T_TXT}</h2>
<p><a href="../rueckfragen/{formular}.html">{formular}.html</a> · Karte: <a href="karte_{seite}_t{T}.html">karte_{seite}_t{T}.html</a></p>
<p class="hinweis">Bis Ihr Block eintrifft, gelten Ihre bisherigen Befehle weiter. Als Wunsch schreiben; das Ergebnis würfelt die Regel.</p></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_block.py</p>
</div></body></html>"""



# ================================================================== Formulare Befehlsrunde 5 (RF-01)
FORM_C = "Befehle_ZI_2031_01_R5_ANDI_CHINA"
FORM_I = "Befehle_ZI_2031_01_R5_JAKOB_INDIEN"
import re as _re


def _txt(h):
    h = _re.sub(r"</li>", "\n", h)
    h = _re.sub(r"<li>", "- ", h)
    h = _re.sub(r"<[^>]+>", "", h)
    return html.unescape(h).strip()


def bericht(seite, spieler, staat, formular, li, dran):
    """Knapper Textbericht je Spieler (Gastgeber-Entscheid Z6-ZI-15; ersetzt Lagebild-HTML und Karte ohne grossen Wendepunkt)."""
    mel = MELDUNG_IND if seite == "IND" else []
    z = [f"# Bericht {staat} · ZI-2031-01 · Spielzeit {T_TXT}", "",
         f"Vertraulich — nur {spieler} ({staat}). Befehlsrunde 5. 15.04.2031, Morgen, Seegang 3, 3-Minuten-Züge; nach 60 Minuten "
         f"»schnell auflösen« hält das Gefecht um {T_TXT}.", "", "## Ereignisse 04:42–" + T_TXT, _txt(li), "",
         "## Verluste", "Keine Schäden, keine Verluste, keine Munition verbraucht, kein Schuss gefallen. Keine Kernwaffen.", "",
         f"## Eigene Ortung ({len(SICHT[seite])} Kontakte)"]
    z += [f"- {r['nr']} (seit {r['erst']}): {r['txt']}" for r in SICHT[seite]]
    if mel:
        z += ["", f"## Meldung Chinas (Time Late, Stand {T_TXT}; Warnung, keine Feuerleitung, zugeschrieben)"]
        z += [f"- {r['nr']}: {r['txt']}" for r in mel]
    z += ["", "## Eigene Kräfte"]
    for u in S["red"]["units"]:
        if u.get("seite") != seite:
            continue
        n = kurzname(u["id"])
        lage = "getaucht" if str(u.get("depth") or "SURFACE") not in ("SURFACE", "None") and u["type"] not in ("AIR", "HELO") else ""
        z.append(f"- {n}: Feld {feld(*P(u))}, Kurs {u['course_deg']:03.0f}°" + (f", {lage}" if lage else "")
                 + (", Radar an" if u.get("radar_on") else ", passiv") + ", unbeschädigt")
    z += ["", "## Was Sie entscheiden", _txt(dran), "",
          f"Formular: zug6/rueckfragen/{formular}.html — als Wunsch schreiben; das Ergebnis würfelt die Regel. Bis Ihr Block "
          "eintrifft, gelten Ihre bisherigen Befehle weiter.", "",
          "_SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_block.py_"]
    return "\n".join(z) + "\n"


open(os.path.join(ZI, f"bericht_CHN_t{T}.md"), "w").write(bericht("CHN", "Andi", "China", FORM_C, CHN_LI, CHN_DRAN))
open(os.path.join(ZI, f"bericht_IND_t{T}.md"), "w").write(bericht("IND", "Jakob", "Indien", FORM_I, IND_LI, IND_DRAN))
TEMPO_OPT = ["schnell auflösen — nur an Wendepunkten anhalten", "bei jedem neuen Kontakt anhalten"]
TEMPO_HILFE = ("Wendepunkte: erster Schusswechsel mit eigenen Einheiten, Luft- oder Seezielschlag (erst wenn aufgelöst), eigene "
               "Verluste, Landungsentscheidung, Rückzugsbedingung, Ende einer Phase. Dazwischen laufen Ihre stehenden Befehle und "
               "Feuerregeln automatisch weiter, in Blöcken bis 60 Minuten.")


def tempo(pre, beispiel):
    return {"kopf": "0 · Ablauf und stehende Befehle", "fragen": [{"frage": "Wie oft soll das Gefecht für Ihre Befehle anhalten?",
            "felder": [
        {"id": f"{pre}_r5_tempo", "typ": "auswahl", "label": "Wie oft soll angehalten werden?", "optionen": TEMPO_OPT,
         "vorbelegung": TEMPO_OPT[0], "hilfe": TEMPO_HILFE},
        {"id": f"{pre}_r5_stehend", "typ": "langtext", "label": "Stehende Befehle bis zum nächsten Halt (gelten für alle folgenden "
                                                                 "Züge)", "platzhalter": beispiel}]}]}


FEUER_I = ["Feuerregel unverändert (nur Selbstverteidigung, außer dem befohlenen Seezielschlag)",
           "Feuer frei auf Luftfahrzeuge, die eigene Einheiten mit Feuerleitradar erfassen",
           "Feuer frei auf erkannte taiwanische Kampfflugzeuge", "Feuer nur auf Befehl"]
FEUER_C = ["Feuerregel unverändert (nur Selbstverteidigung, außer Flugplatz- und Seezielschlag)",
           "Feuer frei auf erkannte taiwanische Kampfflugzeuge",
           "Feuer frei auf erkannte taiwanische Kriegsschiffe und Kampfflugzeuge", "Feuer nur auf Befehl"]
EMCON = ["unverändert (Geleit aktiv, Hauptschiff passiv)", "Radar AUS – nur passiv (schweigen)", "Radar AN – alle Schiffe aktiv"]
GEM = [f"Spielzeit {T_TXT}. Befehlsrunde 5. Taktische Züge zu 3 Minuten; Ihre Befehle gelten als stehende Befehle, bis Sie neue "
       "schicken.",
       "Ohne Zahl, Ladung oder Weg wählt die Spielleitung nach festem Kriterium und schreibt es ins Journal.",
       "Indien und China kämpfen in einem Lager; Beschuss untereinander ist ausgeschlossen. Keine Kernwaffen."]
IND_F = {
    "datei": FORM_I, "titel": f"Gefecht Taiwanstraße · Befehlsrunde 5 · ab {T_TXT}", "fraktion": "IND", "staat": "indien",
    "spieler": "Jakob", "zug": 6, "leiste": ["Vertraulich", "Nur Jakob · Indien", f"Zoom-in ZI-2031-01 · Befehlsrunde 5 · {T_TXT}"],
    "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl. Was dabei herauskommt, würfelt die Regel. Leere "
             "Felder heißen: die bisherigen Befehle gelten weiter.",
    "abschnitte": [
        tempo("ind", "»Die MiG-29K über 2220 sollen …; der Seezielschlag soll …, solange …«"),
        {"kopf": "1 · MiG-29K über Feld 2220", "fragen": [
            {"frage": f"Ihre vier MiG-29K kreisen über Feld 2220, begleitet von zwei Mirage-Rotten. Der Rückflug zum Träger "
                      f"(rund {d_heim:.0f} nm) muss spätestens gegen {spaet_txt} beginnen.", "felder": [
                {"id": "ind_r5_mig", "typ": "auswahl", "label": "Auftrag der vier MiG-29K",
                 "optionen": ["jetzt zurück zum Träger und landen", "halten bis zum spätesten Abflug, dann zurück",
                              "den Seezielschlag begleiten (Treibstoff beachten)", "anderer Auftrag (Textfeld)"]},
                {"id": "ind_r5_mig_text", "typ": "langtext", "label": "Einzelheiten (optional)", "platzhalter": "»Ich möchte …«"}]}]},
        {"kopf": "2 · Seezielschlag auf die Kee-Lung-Zerstörer", "fragen": [
            {"frage": f"Zwölf MiG-29K mit Kh-31A sind in der Luft, rund {d_szs:.0f} nm vor den Zerstörern, noch außerhalb der "
                      "Reichweite. Der direkte Weg führt über Nordtaiwan; Taiwan hat die Gruppe angerufen und eine Rotte auf sie "
                      "angesetzt.", "felder": [
                {"id": "ind_r5_weg", "typ": "auswahl", "label": "Weg zu den Zerstörern",
                 "optionen": ["direkt über Nordtaiwan", "nördlich um Taiwan herum über See", "südlich um Taiwan herum über See",
                              "Angriff abbrechen und zurück", "anders (Textfeld)"]},
                {"id": "ind_r5_angriff", "typ": "langtext", "label": "Angriff: Ziele, Zahl der Kh-31A je Ziel, Höhe, Radar (optional)",
                 "platzhalter": "»Ich möchte je sechs Flugzeuge auf jeden Zerstörer …«"},
                {"id": "ind_r5_warnruf", "typ": "langtext", "label": "Antwort auf den Warnruf / Verhalten gegenüber der abfangenden Rotte "
                                                                     "(optional)", "platzhalter": "»Die Gruppe soll …«"},
                {"id": "ind_r5_feuerregel", "typ": "auswahl", "label": "Feuerregel ab jetzt", "optionen": FEUER_I}]}]},
        {"kopf": "3 · Verband, U-Boot, Hubschrauber", "fragen": [
            {"frage": "Verband 21 kn, Kurs 035°; Ka-31 kreist 5 nm voraus, Radar an; Kalvari ohne neuen Befehl; an Deck noch keine "
                      "einsatzbereiten Kampfflugzeuge.", "felder": [
                {"id": "ind_r5_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld (optional)", "platzhalter": "»Weiter mit 21 kn …«"},
                {"id": "ind_r5_emcon", "typ": "auswahl", "label": "Radar der Schiffe (EMCON)", "optionen": EMCON},
                {"id": "ind_r5_uboot", "typ": "langtext", "label": "Kalvari (optional)", "platzhalter": "»Die Kalvari soll …«"}]}]},
        {"kopf": "4 · Verbündeter", "fragen": [
            {"frage": "China meldet Ihnen seine Kontakte. Was Sie China melden, gibt die Spielleitung als Ihre Meldung weiter — zugeschrieben.",
             "felder": [{"id": "ind_r5_meldung", "typ": "langtext", "label": "Meldung an China (optional)", "platzhalter": "»Wir melden: …«"}]}]},
    ],
    "kenntnis": GEM,
    "fuss": f"SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehlsrunde 5 ab {T_TXT} · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
}
CHN_F = {
    "datei": FORM_C, "titel": f"Gefecht Taiwanstraße · Befehlsrunde 5 · ab {T_TXT}", "fraktion": "CHN", "staat": "china",
    "spieler": "Andi", "zug": 6, "leiste": ["Vertraulich", "Nur Andi · China", f"Zoom-in ZI-2031-01 · Befehlsrunde 5 · {T_TXT}"],
    "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl. Was dabei herauskommt, würfelt die Regel. Leere "
             "Felder heißen: die bisherigen Befehle gelten weiter.",
    "abschnitte": [
        tempo("chn", "»Der Seezielschlag soll …; der Flugplatzschlag startet, sobald …«"),
        {"kopf": "1 · Seezielschlag (J-10C mit YJ-83K, J-20 Jagdschutz)", "fragen": [
            {"frage": f"Die Gruppe steht rund {d_j10:.0f} nm vor den beiden Zerstörern, die nur Ihr KJ-500 auf Radar hat. Ob die "
                      "J-10C auf diese Lage feuern dürfen, entscheidet der Tisch (Datenlinkstufe, Kampfsystem — im Datenblatt nicht "
                      "angegeben). Was ist Ihre Absicht?", "felder": [
                {"id": "chn_r5_seeziel", "typ": "auswahl", "label": "Feuer der J-10C",
                 "optionen": ["auf die Lage des KJ-500 feuern, sobald zulässig", "nur auf Peilung feuern (geringe Lösungsgüte)",
                              "weiter anfliegen, bis die J-10C selbst orten", "zurückhalten / abbrechen", "anders (Textfeld)"]},
                {"id": "chn_r5_seeziel_text", "typ": "langtext", "label": "Ziele, Aufteilung der YJ-83K, Weg, Höhe (optional)",
                 "platzhalter": "»Ich möchte je acht YJ-83K auf jeden Zerstörer …«"},
                {"id": "chn_r5_feuerregel", "typ": "auswahl", "label": "Feuerregel ab jetzt (J-20, J-10C, Verband)", "optionen": FEUER_C}]}]},
        {"kopf": "2 · Flugplatzschlag", "fragen": [
            {"frage": "Zwölf J-16 (GB-6) und acht J-10C Begleitschutz warten auf die Unterdrückung der Flugabwehr; vier J-16 mit "
                      "YJ-91 dafür sind ab 05:42 startbereit, ebenso acht J-16 mit je 4 YJ-83K.", "felder": [
                {"id": "chn_r5_schlag", "typ": "auswahl", "label": "Flugplatzschlag",
                 "optionen": ["jetzt ansetzen: Unterdrückung, dann Schlag mit Begleitschutz", "zurückstellen", "anders (Textfeld)"]},
                {"id": "chn_r5_schlag_text", "typ": "langtext", "label": "Ziele, Zahl, Einsatz der J-16 mit YJ-83K (optional)",
                 "platzhalter": "»Ich möchte …«"}]}]},
        {"kopf": "3 · Verband, U-Boote, Frühwarner", "fragen": [
            {"frage": "Verband 18 kn; KJ-500 auf Station Feld 1423; U-Boote leise Richtung Landezone.", "felder": [
                {"id": "chn_r5_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld (optional)", "platzhalter": "»Weiter mit 18 kn …«"},
                {"id": "chn_r5_emcon", "typ": "auswahl", "label": "Radar (EMCON)", "optionen": EMCON},
                {"id": "chn_r5_uboot", "typ": "langtext", "label": "U-Boote (optional)", "platzhalter": "»Die U-Boote sollen …«"},
                {"id": "chn_r5_fruehwarnung", "typ": "langtext", "label": "Frühwarner und weitere Starts (optional)",
                 "platzhalter": "»Der KJ-500 soll …«"}]}]},
        {"kopf": "4 · Verbündeter", "fragen": [
            {"frage": "Ihre Kontakte gehen als Meldung an Indien. Von Indien liegt keine Meldung vor.", "felder": [
                {"id": "chn_r5_meldung", "typ": "langtext", "label": "Meldung an Indien (optional)", "platzhalter": "»Wir melden: …«"}]}]},
    ],
    "kenntnis": GEM + ["Auflage: Rückzug ab 30 % Verlust (nach Gewicht der Einheiten). Stand: kein Verlust."],
    "fuss": f"SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehlsrunde 5 ab {T_TXT} · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
}
for b in (IND_F, CHN_F):
    print("Formular:", RF.schreibe(b, os.path.join(REPO, "zug6", "rueckfragen", b["datei"] + ".html")))


# ================================================================== Taiwan-Sicht (vault)
FREMD = [u["id"] for u in S["red"]["units"]]
eigene_tw = []
for u in S["blue"]["units"]:
    x = {k: v for k, v in u.items() if k not in ("quellen",)}
    x["feld"] = feld(*P(u))
    eigene_tw.append(x)
landziele_tw = [{k: v for k, v in l.items() if k not in ("gm_only",)} for l in S["master_plot"]["landziele"] if l.get("seite") == "TWN"]
SANITAER = {"KJ-500 radar (APS-145 [S])": "KJ-500 radar", "Z-18F radar": "E-801 Oko"}   # Excon-Ersatz [S] nicht zeigen
kontakte_tw = []
for c in S["blue"]["contacts"]:
    k = {kk: vv for kk, vv in c.items() if kk not in ("gm_ref", "seite", "erfasst_von", "position_nmi", "feld", "peilungen",
                                                      "kreuzpeilung", "fehlerradius_nmi", "bericht", "fc_traeger")}
    z = U[c["gm_ref"]]
    ev = [b for b in (c.get("erfasst_von") or []) if b in U and U[b].get("seite") == "TWN"]
    radar = c.get("zug") == ZUGN and "radar" in (c.get("sensoren") or [])
    if radar:
        k["feld"] = feld(*P(z))
        k["position_nmi"] = {"x": round(P(z)[0], 1), "y": round(P(z)[1], 1)}
        if (c.get("track_turns") or 0) >= 1 and z["type"] in ("AIR", "HELO"):
            k["kurs_deg"], k["fahrt_kts"] = round(z["course_deg"]), int(round(z["speed_kts"] / 10.0) * 10)
    elif ev:
        k["peilungen"] = [{"von": b, "peilung_deg": round(peil(P(U[b]), P(z))), "genauigkeit_deg": 15.0} for b in ev[:6]]
        ws = sorted(p["peilung_deg"] for p in k["peilungen"])
        if len(ws) >= 2 and ws[-1] - ws[0] >= 30:
            k["kreuzpeilung"] = True
            k["feld"] = feld(*P(z))
    k["erfasst_von"] = ev
    for feld_ in ("sensor", "emitter"):
        if feld_ in k:
            t_ = json.dumps(k[feld_], ensure_ascii=False)
            for alt_, neu_ in SANITAER.items():
                t_ = t_.replace(alt_, neu_)
            k[feld_] = json.loads(t_)
    kontakte_tw.append(k)
TWN_STAND = [
    "Plot 0442 bis 0539 ausgeführt (Befehle Runde 4, Daueraufträge S1-S21). #9 erreichte 0444 die Mitte von Feld 2220 über See "
    "(rund 3 nm vor der Küste bei Guanyin) und kreist dort; sie hat nicht abgedreht, die Küste nicht überflogen und ist nicht als "
    "Militärluftfahrzeug klassifiziert (Sicht bei Nacht ohne Kennung) — nach S8 weiter nicht feindlich.",
    "TWN-AIR-M2K-CAP und TWN-AIR-M2K-ALARM begleiten #9 in 2 nm von Süden und Norden, Radar an; zweiter Warnruf 0442 im "
    "Wortlaut gesendet. TWN-AIR-F16-CAP2 steht 8 nm nordwestlich der Bahn, Radar an. F-16-Alarmrotte als Riegel in Feld 2119, "
    "TWN-AIR-M2K-ALARM2 bis 0539 in Feld 2018, TWN-AIR-FCK1-QRA in Feld 2118, TWN-AIR-F16-CAP1 im Nordteil von Feld 2522, "
    "alle Radar aus. E-2K seit 0445 im Orbit Feld 2515 in mittlerer Höhe, Begleitschutz 5 nm westlich.",
    "Hubschrauber: AH-64E 0442 auf den Ausweichplätzen gelandet (Rotor aus); S-70 von Kang Ding 0442-0445 in Feld 2220 über Land "
    "gelandet; S-70 von Cheng Kung und Kee Lung halten 10 nm Abstand zur Bahn von #9 (schwebend).",
    "Verband GUANYIN 12 kn unter Land, Suchradare an (#9 unter 25 nm); TAMSUI passiv; OST 10 kn, Wende an der Feldgrenze "
    "von Feld 2621, Suchradare an. TWN-SS-1 Mastgang (ESM, Datenlink) 0445-0448 und 0512-0515 nach SYNCH, sonst tief.",
    "Neu 0536-0539: drei Luftgruppen aus Westen — #17 und #18 aus Richtung Fuzhou (Kurs 110, rund 86 nm vor der Küste), #19 "
    "aus Südwesten mit Kurs 075 auf die Küste bei Hsinchu/Taoyuan (rund 47 nm vor der Küste). S1 (neuer Luftangriff innerhalb "
    "80 nm): Alarmrotten befohlen 0539 — 2 F-CK-1 (QRA, Start 0544), 2 Mirage (Start 0554). S20: TWN-AIR-M2K-ALARM2 fängt #19 "
    "ab, Radar an, Warnruf nach S15 gesendet.",
    "Keine Feuerleitaufschaltung von #9, kein Flugkörper, kein Schaden; Auslöser A/B/C nicht erfüllt. Stand 0542 = Ende des "
    "60-Minuten-Blocks (Wendepunkt nach Hausregel; Taiwans Wunsch »spätestens 0542« und »neuer Luftangriff aus mehreren Gruppen«).",
]
SICHT_TW = {
    "gegenwerk": {"art": "sicht", "modul": "GG-01", "fassung": "1.5", "spiel": "harpoon", "seite": "TWN", "zug": ZUGN + 1,
                  "lager": "TAIWAN", "verbuendete": [], "gegner": ["CHN", "IND"],
                  "hinweis": "Seitensicht: nur, was Taiwan weiß (references/regeln.md §4, §14). Fremde Einheiten nur als eigene "
                             "Kontakte; fremde Ungeortete fehlen. Excon-Journal getrennt in vault/hpn/work/."},
    "lage": {
        "scenario": "ZI-2031-01 Taiwanstraße", "turn_type": "TACTICAL (3-min-Züge seit 0430)", "turn_number": ZUGN, "game_time": T,
        "naechster_zug": f"Harpoon-Zug {ZUGN + 1} ({T}–{T[:2]}{int(T[2:]) + 3:02d})",
        "environment": {k: v for k, v in S["environment"].items() if not k.startswith("_")},
        "eigene_seite": {"units": eigene_tw, "landziele": landziele_tw},
        "befehlsstand": TWN_STAND,
        "kontakte": kontakte_tw,
        "marker": {"missiles_in_flight": [], "torpedoes_in_flight": []},
        "verluste": {"eigene": "keine", "gegner_bekannt": "keine"},
        "ziele": [z for z in S.get("ziele", []) if "TWN" in (z.get("bekannt_fuer") or [])],
        "karte": {"quelle": "karte_ka01/seekarte_ZI-2031-01.json"},
        "anforderungen_zulassung": {"zugelassen": False},
    },
}
txt = json.dumps(SICHT_TW, ensure_ascii=False, indent=1)
lecks = [f for f in FREMD if f in txt]
assert not lecks, f"Isolationsbruch: {lecks}"
for wort in ("Ro-Ro", "RORO", "Type 075", "Type 071", "Type 072", "Vikrant", "Kalvari", "MiG", "Ka-31", "Type 039", "Type 093",
             "APS-145 [", "Z-18F", "IND-", "CHN-", "J-10", "J-20", "J-16", "YJ-", "Kh-31", "KJ-500 radar (APS"):
    assert wort not in txt, f"Isolationsbruch: {wort}"
assert "[S]" not in json.dumps(kontakte_tw, ensure_ascii=False), "Excon-Ersatz in Kontakten"
open(os.path.join(V, f"twn_sicht_t{T}.json"), "w").write(txt)
json.dump({"T": T, "zuege": ZUEGE, "wuerfe": N_W, "w_von": W_VON, "w_bis": W_BIS, "mechaniken": mech_zahl,
           "sicht_ind": [(r["nr"], r["gm_ref"], r["beob"]) for r in SICHT["IND"]],
           "sicht_chn": [(r["nr"], r["gm_ref"], r["beob"]) for r in SICHT["CHN"]]},
          open(os.path.join(V, f"ausgaben_resolver_t{T}.json"), "w"), ensure_ascii=False, indent=1)
print("geschrieben:", T, "Würfe", N_W, W_VON, W_BIS, mech_zahl)
print("IND:", [(r["nr"], r["gm_ref"]) for r in SICHT["IND"]])
print("CHN:", [(r["nr"], r["gm_ref"]) for r in SICHT["CHN"]])
