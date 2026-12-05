#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Ausgaben nach dem Block der Befehlsrunde 6 (»schnell auflösen«, Harpoon-Zug 30 ff., ab 05:54).

Angepasst aus zi_ausgaben_R5.py (Halt 0554); Berichte, Lagebilder/Karten t<T>, Formulare Befehlsrunde 7 (R7), Taiwan-Sicht.
Setzungen der Spielleitung werden je Spieler offen genannt (nur Regelersatz, nie Taiwans Befehle oder Feuerregeln).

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


GRUPPE_NAME = {"IND-AIR-MIG29K": "MiG-29K", "CHN-AIR-J10C": "J-10C", "CHN-AIR-J20": "J-20", "CHN-AIR-J16": "J-16"}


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
    for z in [u for u in S["red"]["units"] if u.get("seite") != seite and u.get("type") in ("AIR", "HELO")
              and u.get("status") not in ("DESTROYED", "SUNK", "CRASHED")]:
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
ZUEGE = list(range(30, ZUGN + 1))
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
PUB["halt"] = {"zeit": T, "grund": "Erster aufgelöster Wendepunkt der Befehlsrunde 6: Luftkampf über Nordtaiwan mit Verlusten "
               "Chinas, Unterdrückungsschlag auf die Flugabwehr (Z6-ZI-21)",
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
MELDUNG_CHN = []        # Indiens Meldung an China (TL, ab Zug 26)
for r in SICHT["IND"]:
    m = dict(r)
    m["nr"] = "Indien " + r["nr"]
    m["quelle"] = f"Meldung Indiens (TL, Stand {T_TXT})"
    MELDUNG_CHN.append(m)
for r in MELDUNG_IND:
    r["txt"] = beschreibung(r, "CHN")
for r in MELDUNG_CHN:
    r["txt"] = beschreibung(r, "IND")
MELDUNG = {"IND": (MELDUNG_IND, "Chinas"), "CHN": (MELDUNG_CHN, "Indiens")}


def karte_seite(seite, spieler, staat):
    eigen = SICHT[seite]
    mel, mel_von = MELDUNG[seite]
    gesamt = ns["svg_karte"](seite, -100, 100, -100, 100, 10, 4.2, f"Lagekarte Taiwanstraße {T}")
    detail = ns["svg_karte"](seite, -20, 70, -25, 32, 5, 1.9, f"Ausschnitt TW-N {T}", detail=True)
    gesamt = gesamt.replace("</svg>", treffpunkt_svg() + kontakt_svg(eigen, False) + kontakt_svg(mel, False, "var(--grau)") + "</svg>")
    detail = detail.replace("</svg>", kontakt_svg(eigen, True) + kontakt_svg(mel, True, "var(--grau)") + "</svg>")
    kz = "".join(f'<tr><td>{html.escape(r["nr"])}</td><td>{r["erst"]}</td><td>{html.escape(r["txt"])}</td></tr>' for r in eigen)
    if mel:
        kz += "".join(f'<tr><td>{html.escape(r["nr"])}</td><td>Meldung</td><td>{html.escape(r["txt"])}</td></tr>' for r in mel)
    leg = ns["legende"](seite).replace("</div>", '<span>◇ Kontakt (eigene Ortung) · ··· Peilung ohne Entfernung'
                                       + (f' · grau: Meldung {mel_von}' if mel else '') + '</span></div>')
    unter = f"Eigene Kräfte und eigene Ortung, dazu {mel_von} Kontakte als Meldung (Time Late: Warnung, keine Feuerleitung)."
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


KARTE = True    # Z6-ZI-15/Auftrag: grosser Wendepunkt (Seezielschlag mit Treffern, Verluste)
if KARTE:
    for seite, spieler, staat in (("IND", "Jakob", "Indien"), ("CHN", "Andi", "China")):
        open(os.path.join(ZI, f"karte_{seite}_t{T}.html"), "w").write(karte_seite(seite, spieler, staat))

# ================================================================== Lagebilder
AE = {a["von"]: a for a in EX.get("aeusserungen", [])}
TWN_RUF = next(a for a in EX.get("aeusserungen", []) if a["von"] == "TWN" and a["art"] == "Funkspruch")["inhalt"]


def ZUST(u):
    st_ = u.get("status")
    if st_ in ("DESTROYED", "SUNK"):
        return "verloren"
    vl = {"CHN-AIR-J16-SEAD": 4, "CHN-AIR-J10C-BGS": 8, "CHN-AIR-J16-FPS-HSI": 4}.get(u["id"])
    if vl and int(u.get("anzahl") or 0) < vl:
        return f"{u.get('anzahl')} von {vl} (Verluste)"
    return "unbeschädigt"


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
                      f"<td>{ZUST(u)}</td></tr>")
    return ("<div class='tab'><table><tr><th>Einheit</th><th>Ort</th><th>Kurs · Lage · Sender</th><th>Zustand</th></tr>"
            + "".join(zeilen) + "</table></div>")


def liste(zeilen):
    return "<ul>" + "".join(f"<li><b>{html.escape(r['nr'])}</b> (seit {r['erst']}) · {html.escape(r['txt'])}</li>" for r in zeilen) + "</ul>"



# ================================================================== Lagetexte Befehlsrunde 7 (05:54-Halt)
LS = {r["ziel"]: r for r in EX.get("landschlag_handweg") or []}
NAME_TK = {"TWN-TK3-D": "Taoyuan", "TWN-TK3-A": "Linkou", "TWN-TK3-B": "Taipeh", "TWN-TK3-C": "Keelung"}
STUMM = [NAME_TK[k] for k, r in LS.items() if r["treffer"]]
SENDET = [NAME_TK[k] for k, r in LS.items() if not r["treffer"]]
N_YJ91 = sum(r["abgefeuert"] for r in LS.values())
def _anz(g):
    return int(U[g].get("anzahl") or 0) if g in U else 0
VERL_CHN = {"CHN-AIR-J16-SEAD": 4 - _anz("CHN-AIR-J16-SEAD"), "CHN-AIR-J10C-BGS": 8 - _anz("CHN-AIR-J10C-BGS"),
            "CHN-AIR-J16-FPS-HSI": 4 - _anz("CHN-AIR-J16-FPS-HSI")}
N_VERL = sum(VERL_CHN.values())
szs = U["IND-AIR-MIG29K-SZS"]
cv = U["IND-CV-1"]
d_szs_heim = dist(P(szs), P(cv))
n_ind = {r["gm_ref"]: r["nr"] for r in SICHT["IND"]}
n_chn = {r["gm_ref"]: r["nr"] for r in SICHT["CHN"]}
GR = {g: U[g] for g in ("CHN-AIR-J16-SEAD", "CHN-AIR-J16-FPS-HSI", "CHN-AIR-J16-FPS-TAI", "CHN-AIR-J16-FPS-HUA",
                        "CHN-AIR-J10C-BGS", "CHN-AIR-J16-SZS") if g in U}
def _gr(g):
    u = GR[g]
    z = (u.get("_excon") or {}).get("ziel_nmi") or u["position_nmi"]
    return f"Feld {feld(*P(u))}, Kurs {u['course_deg']:03.0f}°, rund {dist(P(u), (z['x'], z['y'])):.0f} nm vor dem Ziel"
SETZ_ALLG = ("Setzungen der Spielleitung (Regelersatz, wo Tafeln fehlen; Kriterien im Journal Z6-ZI-21, Zahlenwerte nur bei "
             "der Spielleitung; sie gelten, bis der Tisch anders entscheidet, dann Neurechnung mit denselben Würfen): "
             "Luft-Luft-Trefferchance linear zwischen den Endpunkten der Tafel; Gegenmittel nach Generationsvergleich Sucher "
             "gegen Störer (mildester, mittlerer oder stärkster Tafelwert); Signatur ohne Zu- oder Abschlag; Manövrierwert mit "
             "Außenlast; Reichweite bei Heckjagd nach der Regel für abfliegende Ziele; ein Treffer = ein Flugzeug verloren "
             "(Grundregel ohne Schadensstufen); geplantes Feuer gleichzeitig. Flugabwehr gegen Flugkörper (K-A), Nahbereichs"
             "waffen (K-C) und Seeziel-Trefferchance (K-H) wie bisher festgelegt. Bodenziele: Anti-Radar-Flugkörper auf eine "
             "sendende Stellung nach der Seeziel-Tafel mit Abschlag für kleine Ziele, ein Treffer legt die Stellung still (K-ARM); "
             "Abwehr der Stellung nach dem 9-Schritt-Verfahren mit Ersatzwerten (K-TK). GB-6 (noch nicht abgeworfen): "
             "Trefferchance nach der Lenkgeneration mit Satellitennavigation auf die Bahn als großes Ziel, Wirkung nach der "
             "Flugplatz-Komponententafel, ein Bahnschnitt sperrt den Platz für Strahlflugzeuge (K-GB).")
IND_LI = (f"<li><b>Luftschutz.</b> Ihre zwölf MiG-29K (je 4 R-73) fliegen nach Ihrem Befehl über den eigenen Verband "
          f"(rund {d_szs_heim:.0f} nm zum Träger, Feld {feld(*P(szs))}, Radar aus); Restreichweite reicht für den Orbit, "
          "Landung bei 20 % Reserve. Kein Feuer (Selbstverteidigung: kein Angriff auf Sie oder China in Ihrer Ortung).</li>"
          "<li>Vier MiG-29K an Deck. Verband 21 kn Kurs 035° auf den Treffpunkt; China ist dort angekommen. Kalvari ohne neuen "
          "Befehl. Kein Angriff auf Ihre Einheiten.</li>"
          "<li>Taiwan sendet auf der Notfrequenz einen Warnruf an »unbekannte Luftfahrzeuge … westlich Hsinchu«: abdrehen, "
          "sonst Bekämpfung ohne weitere Warnung (Äußerung Taiwans).</li>"
          f"<li><b>China meldet</b> (Time Late) seine Kontakte, Stand {T_TXT}, siehe unten.</li>")
IND_DRAN = ("<ul><li><b>MiG-29K in der Luft:</b> Luftschutz über dem Verband fortsetzen, landen oder anderer Auftrag? Die "
            "Feuerregel erlaubt bisher nur Selbstverteidigung.</li>"
            "<li><b>Verband:</b> China wartet am Treffpunkt Feld 1519; danach laufen beide Verbände zur Landezone — Kurs, Fahrt, "
            "EMCON, ob Sie mitlaufen.</li>"
            "<li><b>Bewaffnen an Deck:</b> vier MiG-29K (je 4 R-27R, 2 R-73).</li>"
            "<li><b>Feuerregel</b>, Kalvari, Meldung an China, Funkspruch; wie oft angehalten werden soll.</li></ul>")
CHN_LI = (f"<li><b>Unterdrückung der Flugabwehr.</b> Die vier J-16 der SEAD-Gruppe starteten um 05:57 aus 12–39 nm alle "
          f"{N_YJ91} YJ-91 auf die vier sendenden Tien-Kung-III-Stellungen (je eine Maschine eine Stellung). Danach verstummen "
          f"die Radare der Stellungen {', '.join(STUMM) or '—'}; {', '.join(SENDET) or 'keine'} sendet weiter. Ob die stummen "
          "Stellungen zerstört oder nur abgeschaltet sind, wissen Sie nicht.</li>"
          f"<li><b>Luftkampf.</b> Gleichzeitig griffen taiwanische Jäger mit Radar an: die SEAD-Gruppe ist verloren (alle "
          f"{VERL_CHN['CHN-AIR-J16-SEAD']} J-16), von der Schlaggruppe Hsinchu fielen {VERL_CHN['CHN-AIR-J16-FPS-HSI']} J-16, vom "
          f"Begleitschutz {VERL_CHN['CHN-AIR-J10C-BGS']} J-10C — zusammen {N_VERL} Flugzeuge, Abschüsse durch Luft-Luft-"
          "Flugkörper. Rettung der Besatzungen nicht aufgelöst.</li>"
          "<li><b>Begleitschutz:</b> Ihre J-10C erkannten eine F-16-Rotte (Bordradar, Lösung in der Lage), sie stand aber in "
          "Heckjagd außerhalb der wirksamen PL-15-Reichweite — kein Schuss (Feuerregel und Kriterium K-F9 erfüllt bis auf die "
          "Reichweite).</li>"
          f"<li><b>Lage der Gruppen:</b> Hsinchu ({_anz('CHN-AIR-J16-FPS-HSI')} J-16) {_gr('CHN-AIR-J16-FPS-HSI')}; Taichung "
          f"({_anz('CHN-AIR-J16-FPS-TAI')} J-16) {_gr('CHN-AIR-J16-FPS-TAI')}; Hualien ({_anz('CHN-AIR-J16-FPS-HUA')} J-16) "
          f"{_gr('CHN-AIR-J16-FPS-HUA')}; Begleitschutz ({_anz('CHN-AIR-J10C-BGS')} J-10C) {_gr('CHN-AIR-J10C-BGS')}; acht J-16 "
          f"mit YJ-83K auf die Überwasserkontakte vor Tamsui ({_gr('CHN-AIR-J16-SZS')}).</li>"
          "<li>KJ-500: »etwas näher« geprüft (K-K) — die neue Station läge nicht 20 nm außerhalb der bekannten Flugabwehr-"
          "reichweite; Station gehalten. Verband am Treffpunkt Feld 1519, Radar an; U-Boote leise Richtung Landezone, kein "
          "Ziel in Reichweite.</li>"
          "<li>Taiwan sendet einen Warnruf an »unbekannte Luftfahrzeuge … westlich Hsinchu«: abdrehen, sonst Bekämpfung "
          "(Äußerung Taiwans).</li>")
CHN_DRAN = ("<ul><li><b>Flugplatzschlag:</b> Die Flugabwehr vor Hsinchu und Taoyuan ist zum Teil verstummt, die Jäger Taiwans "
            "sind in der Luft und schießen. Weiter wie angesetzt, Ziele ändern, Begleitschutz verstärken (J-20 sind auf dem "
            "Rückflug) oder abbrechen?</li>"
            "<li><b>Begleitschutz J-10C:</b> Feuerregel und Auftrag (enger Schutz der Schlaggruppe oder Jagd auf erkannte "
            "Jäger)?</li>"
            "<li><b>J-16 mit YJ-83K</b> auf Tamsui, <b>KJ-500</b>, <b>Verband</b> (Indien erreicht den Treffpunkt; danach "
            "Landezone mit Zickzack), U-Boote.</li>"
            "<li>Wie oft angehalten werden soll.</li></ul>")


def lagebild(seite, spieler, staat, formular, li, dran):
    eigen = SICHT[seite]
    mel, mel_von = MELDUNG[seite]
    feuer = ("Ihre Feuerregel: »Feuer frei auf erkannte taiwanische Kriegsschiffe und Kampfflugzeuge«. Eingesetzt in diesem "
             f"Abschnitt: {N_YJ91} YJ-91." if seite == "CHN" else
             "Ihre Feuerregel: »nur Selbstverteidigung«. Kein Waffeneinsatz, kein Angriff auf Ihre Einheiten.")
    mel_html = ("<section class='karte-box'><h2>Meldung " + mel_von + " · " + str(len(mel)) + " Kontakte (Stand " + T_TXT + ", Time Late)</h2>"
                + liste(mel) + "<p class='hinweis'>Chinesische Kontaktnummern. Warnung, keine Feuerleitung; als Meldung Chinas "
                "weitergegeben, nicht von der Spielleitung geprüft dargestellt.</p></section>") if mel else ""
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lagebild {staat} {T}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>ZI-2031-01 · {T}</span></div>
<div><h1>Lagebild {staat} · {T_TXT}</h1><p class="hinweis" style="margin:.3rem 0 0">15.04.2031, Morgen (Sonnenaufgang 05:32). Seegang 3. 3-Minuten-Züge; nach 60 Minuten »schnell auflösen« hält das Gefecht
um {T_TXT} am ersten Wendepunkt der Befehlsrunde 6 (Luftkampf, Verluste).</p></div>
<section class="karte-box"><h2>Was geschah 05:54–{T_TXT}</h2><ul>{li}
<li>{VERL[seite]} Keine Kernwaffen.</li></ul></section>
<section class="karte-box"><h2>Setzungen der Spielleitung</h2><p class="hinweis">{html.escape(SETZ[seite])}</p></section>
<section class="karte-box"><h2>Eigene Ortung · {len(eigen)} Kontakt{'e' if len(eigen) != 1 else ''}</h2>{liste(eigen)}
<p class="hinweis">{feuer}</p></section>
{mel_html}
<section class="karte-box"><h2>Was Sie jetzt entscheiden</h2>{dran}</section>
<section class="karte-box"><h2>Eigene Kräfte</h2>{eigene(seite)}
<p class="hinweis">{MUNI[seite]}</p></section>
<section class="karte-box"><h2>Befehlsrunde 7 · ab {T_TXT}</h2>
<p><a href="../rueckfragen/{formular}.html">{formular}.html</a> · Karte: <a href="karte_{seite}_t{T}.html">karte_{seite}_t{T}.html</a></p>
<p class="hinweis">Bis Ihr Block eintrifft, gelten Ihre bisherigen Befehle weiter. Als Wunsch schreiben; das Ergebnis würfelt die Regel.</p></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_R6.py</p>
</div></body></html>"""


MUNI = {"IND": "Munition: kein Verbrauch in diesem Abschnitt (MiG-29K in der Luft je 4 R-73).",
        "CHN": f"Munition: {N_YJ91} YJ-91 verschossen; mit den verlorenen Flugzeugen verloren: deren Waffen (J-10C je 4 PL-15, 2 PL-10)."}
VERL = {"IND": "Eigene Verluste: keine. Eigene Schäden: keine.",
        "CHN": f"Eigene Verluste: {N_VERL} Flugzeuge ({VERL_CHN['CHN-AIR-J16-SEAD']} J-16 SEAD, {VERL_CHN['CHN-AIR-J16-FPS-HSI']} J-16 "
               f"Schlaggruppe Hsinchu, {VERL_CHN['CHN-AIR-J10C-BGS']} J-10C Begleitschutz). Schiffe unversehrt. Rückzugsauflage "
               "(30 % nach Gewicht) nicht berührt: nur Luftfahrzeuge verloren."}
SETZ = {"IND": SETZ_ALLG + " Für Sie: Luftschutz-Orbit über dem Träger mit Landung bei 20 % Reserve (K-L2); Selbstverteidigung "
               "nur gegen Flugkörper im Anflug und Luftfahrzeuge mit feindlicher Handlung (K-F4).",
        "CHN": SETZ_ALLG + " Für Sie: Begleitschutz feuert je Zielflugzeug einer erkannten Rotte eine Zweiersalve PL-15 (K-F9); "
               "SEAD je Flugzeug 4 YJ-91 auf eine sendende Stellung (K-F6); KJ-500 rückt nur 20 nm vor, wenn kein Jäger näher "
               "als 80 nm und 20 nm Abstand zur Flugabwehr bleiben (K-K); YJ-83K auf Tamsui bei Lösung und <= 64 nm (K-F5)."}


# ================================================================== Formulare Befehlsrunde 7 (RF-01)
FORM_C = "Befehle_ZI_2031_01_R7_ANDI_CHINA"
FORM_I = "Befehle_ZI_2031_01_R7_JAKOB_INDIEN"
import re as _re


def _txt(h):
    h = _re.sub(r"</li>", "\n", h)
    h = _re.sub(r"<li>", "- ", h)
    h = _re.sub(r"<[^>]+>", "", h)
    return html.unescape(h).strip()


def bericht(seite, spieler, staat, formular, li, dran):
    """Knapper Textbericht je Spieler (Gastgeber-Entscheid Z6-ZI-15; ersetzt Lagebild-HTML und Karte ohne grossen Wendepunkt)."""
    mel, mel_von = MELDUNG[seite]
    z = [f"# Bericht {staat} · ZI-2031-01 · Spielzeit {T_TXT}", "",
         f"Vertraulich — nur {spieler} ({staat}). Befehlsrunde 6 »schnell auflösen«: Halt {T_TXT} am ersten Wendepunkt "
         "(Luftkampf über Nordtaiwan, Verluste). 15.04.2031, Morgen, Seegang 3, 3-Minuten-Züge.", "", "## Ereignisse 05:54–" + T_TXT,
         _txt(li), "", "## Verluste und Verbrauch", VERL[seite] + " " + MUNI[seite] + " Keine Kernwaffen.", "",
         "## Setzungen der Spielleitung", SETZ[seite], "",
         f"## Eigene Ortung ({len(SICHT[seite])} Kontakte)"]
    z += [f"- {r['nr']} (seit {r['erst']}): {r['txt']}" for r in SICHT[seite]]
    if mel:
        z += ["", f"## Meldung {mel_von} (Time Late, Stand {T_TXT}; Warnung, keine Feuerleitung, zugeschrieben)"]
        z += [f"- {r['nr']}: {r['txt']}" for r in mel]
    z += ["", "## Eigene Kräfte"]
    for u in S["red"]["units"]:
        if u.get("seite") != seite:
            continue
        n = kurzname(u["id"])
        lage = "getaucht" if str(u.get("depth") or "SURFACE") not in ("SURFACE", "None") and u["type"] not in ("AIR", "HELO") else ""
        if (u.get("_excon") or {}).get("am_boden"):
            z.append(f"- {n}: an Deck gelandet")
            continue
        if u.get("status") in ("DESTROYED", "SUNK"):
            z.append(f"- {n}: verloren (Zug {ZUGN})")
            continue
        z.append(f"- {n}: Feld {feld(*P(u))}, Kurs {u['course_deg']:03.0f}°" + (f", {lage}" if lage else "")
                 + (", Radar an" if u.get("radar_on") else ", passiv") + ", " + ZUST(u))
    z += ["", "## Was Sie entscheiden", _txt(dran), "",
          f"Formular: zug6/rueckfragen/{formular}.html — als Wunsch schreiben; das Ergebnis würfelt die Regel. Bis Ihr Block "
          "eintrifft, gelten Ihre bisherigen Befehle weiter.", "",
          "_SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_R6.py_"]
    return "\n".join(z) + "\n"


open(os.path.join(ZI, f"bericht_CHN_t{T}.md"), "w").write(bericht("CHN", "Andi", "China", FORM_C, CHN_LI, CHN_DRAN))
open(os.path.join(ZI, f"bericht_IND_t{T}.md"), "w").write(bericht("IND", "Jakob", "Indien", FORM_I, IND_LI, IND_DRAN))
open(os.path.join(ZI, f"lagebild_CHN_t{T}.html"), "w").write(lagebild("CHN", "Andi", "China", FORM_C, CHN_LI, CHN_DRAN))
open(os.path.join(ZI, f"lagebild_IND_t{T}.html"), "w").write(lagebild("IND", "Jakob", "Indien", FORM_I, IND_LI, IND_DRAN))
TEMPO_OPT = ["schnell auflösen — nur an Wendepunkten anhalten", "bei jedem neuen Kontakt anhalten"]
TEMPO_HILFE = ("Wendepunkte: erster Schusswechsel mit eigenen Einheiten, Luft- oder Seezielschlag (erst wenn aufgelöst), eigene "
               "Verluste, Landungsentscheidung, Rückzugsbedingung, Ende einer Phase. Dazwischen laufen Ihre stehenden Befehle und "
               "Feuerregeln automatisch weiter, in Blöcken bis 60 Minuten.")


def tempo(pre, beispiel):
    return {"kopf": "0 · Ablauf und stehende Befehle", "fragen": [{"frage": "Wie oft soll das Gefecht für Ihre Befehle anhalten?",
            "felder": [
        {"id": f"{pre}_r7_tempo", "typ": "auswahl", "label": "Wie oft soll angehalten werden?", "optionen": TEMPO_OPT,
         "vorbelegung": TEMPO_OPT[0], "hilfe": TEMPO_HILFE},
        {"id": f"{pre}_r7_stehend", "typ": "langtext", "label": "Stehende Befehle bis zum nächsten Halt (gelten für alle folgenden "
                                                                 "Züge)", "platzhalter": beispiel}]}]}


FEUER_I = ["Feuerregel unverändert (nur Selbstverteidigung)",
           "Feuer frei auf Luftfahrzeuge, die eigene oder chinesische Einheiten angreifen",
           "Feuer frei auf erkannte taiwanische Kampfflugzeuge", "Feuer nur auf Befehl"]
FEUER_C = ["Feuerregel unverändert (Feuer frei auf erkannte taiwanische Kriegsschiffe und Kampfflugzeuge)",
           "Feuer frei auf erkannte taiwanische Kampfflugzeuge, Schiffe nur auf Befehl",
           "nur Selbstverteidigung", "Feuer nur auf Befehl"]
EMCON = ["unverändert", "Radar AUS – nur passiv (schweigen)", "Radar AN – alle Schiffe aktiv"]
GEM = [f"Spielzeit {T_TXT}. Befehlsrunde 7. Taktische Züge zu 3 Minuten; Ihre Befehle gelten als stehende Befehle, bis Sie neue "
       "schicken.",
       "Ohne Zahl, Ladung oder Weg wählt die Spielleitung nach festem Kriterium und schreibt es ins Journal.",
       "Indien und China kämpfen in einem Lager; Beschuss untereinander ist ausgeschlossen. Keine Kernwaffen."]
IND_F = {
    "datei": FORM_I, "titel": f"Gefecht Taiwanstraße · Befehlsrunde 7 · ab {T_TXT}", "fraktion": "IND", "staat": "indien",
    "spieler": "Jakob", "zug": 6, "leiste": ["Vertraulich", "Nur Jakob · Indien", f"Zoom-in ZI-2031-01 · Befehlsrunde 7 · {T_TXT}"],
    "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl. Was dabei herauskommt, würfelt die Regel. Leere "
             "Felder heißen: die bisherigen Befehle gelten weiter.",
    "abschnitte": [
        tempo("ind", "»Die MiG-29K sollen …; der Verband soll …, solange …«"),
        {"kopf": "1 · MiG-29K", "fragen": [
            {"frage": f"Zwölf MiG-29K (je 4 R-73) im Luftschutz über dem Verband (rund {d_szs_heim:.0f} nm zum Träger); vier "
                      "MiG-29K an Deck. Über Nordtaiwan sind taiwanische Jäger mit Radar aktiv.", "felder": [
                {"id": "ind_r7_mig", "typ": "auswahl", "label": "Auftrag der MiG-29K in der Luft",
                 "optionen": ["Luftschutz über dem eigenen Verband fortsetzen (Treibstoff beachten)", "landen",
                              "Begleitschutz für den chinesischen Flugplatzschlag", "anderer Auftrag (Textfeld)"]},
                {"id": "ind_r7_mig_text", "typ": "langtext", "label": "Einzelheiten (optional)", "platzhalter": "»Ich möchte …«"},
                {"id": "ind_r7_deck", "typ": "langtext", "label": "MiG-29K an Deck: starten, bewaffnen, wofür (optional)",
                 "platzhalter": "»Die vier MiG-29K an Deck sollen …«"},
                {"id": "ind_r7_feuerregel", "typ": "auswahl", "label": "Feuerregel ab jetzt", "optionen": FEUER_I}]}]},
        {"kopf": "2 · Verband, U-Boot", "fragen": [
            {"frage": "Verband 21 kn, Kurs 035° auf den Treffpunkt Feld 1519; China wartet dort, danach geht es zur Landezone. "
                      "Ka-31 voraus; Kalvari ohne neuen Befehl.", "felder": [
                {"id": "ind_r7_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld nach dem Treffpunkt (optional)",
                 "platzhalter": "»Nach dem Treffpunkt soll der Verband …«"},
                {"id": "ind_r7_emcon", "typ": "auswahl", "label": "Radar der Schiffe (EMCON)", "optionen": EMCON},
                {"id": "ind_r7_uboot", "typ": "langtext", "label": "Kalvari (optional)", "platzhalter": "»Die Kalvari soll …«"}]}]},
        {"kopf": "3 · Verbündeter und Notfrequenz", "fragen": [
            {"frage": "Ihre Kontakte gehen als Meldung an China, Chinas Kontakte an Sie (Time Late). Taiwan hat einen Warnruf "
                      "gesendet.", "felder": [
                {"id": "ind_r7_meldung", "typ": "langtext", "label": "Meldung an China (optional)", "platzhalter": "»Wir melden: …«"},
                {"id": "ind_r7_funk", "typ": "langtext", "label": "Funkspruch auf der Notfrequenz (optional)",
                 "platzhalter": "»Wir erklären: …«"}]}]},
    ],
    "kenntnis": GEM,
    "fuss": f"SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehlsrunde 7 ab {T_TXT} · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
}
CHN_F = {
    "datei": FORM_C, "titel": f"Gefecht Taiwanstraße · Befehlsrunde 7 · ab {T_TXT}", "fraktion": "CHN", "staat": "china",
    "spieler": "Andi", "zug": 6, "leiste": ["Vertraulich", "Nur Andi · China", f"Zoom-in ZI-2031-01 · Befehlsrunde 7 · {T_TXT}"],
    "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl. Was dabei herauskommt, würfelt die Regel. Leere "
             "Felder heißen: die bisherigen Befehle gelten weiter.",
    "abschnitte": [
        tempo("chn", "»Der Flugplatzschlag soll …; der Begleitschutz soll …«"),
        {"kopf": "1 · Flugplatzschlag (läuft)", "fragen": [
            {"frage": f"SEAD-Gruppe verloren; Radare {', '.join(STUMM)} verstummt, {', '.join(SENDET) or 'keine'} sendet. "
                      f"Schlaggruppen mit GB-6: Hsinchu {_anz('CHN-AIR-J16-FPS-HSI')} J-16, Taichung {_anz('CHN-AIR-J16-FPS-TAI')}, "
                      f"Hualien {_anz('CHN-AIR-J16-FPS-HUA')}; Begleitschutz {_anz('CHN-AIR-J10C-BGS')} J-10C. Taiwanische Jäger "
                      "schießen bereits.", "felder": [
                {"id": "chn_r7_schlag", "typ": "auswahl", "label": "Flugplatzschlag",
                 "optionen": ["weiter wie angesetzt", "Ziele ändern (Textfeld)", "alle Schlaggruppen auf einen Platz (Textfeld)",
                              "abbrechen, alle zurück"]},
                {"id": "chn_r7_schlag_text", "typ": "langtext", "label": "Einzelheiten (optional)", "platzhalter": "»Ich möchte …«"},
                {"id": "chn_r7_bgs", "typ": "auswahl", "label": "Begleitschutz J-10C",
                 "optionen": ["wie bisher: Feuer auf erkannte Jäger in Reichweite", "enger Schutz der Schlaggruppe Hsinchu",
                              "Jagd auf die angreifenden Jäger", "Rückkehr"]},
                {"id": "chn_r7_feuerregel", "typ": "auswahl", "label": "Feuerregel ab jetzt", "optionen": FEUER_C}]}]},
        {"kopf": "2 · J-16 mit YJ-83K, J-20, Frühwarner", "fragen": [
            {"frage": "Acht J-16 mit YJ-83K auf die Überwasserkontakte vor Tamsui (Feuer bei Lösung und <= 64 nm); acht J-20 und acht "
                      "J-10C (ohne Seezielwaffen) auf dem Rückflug nach Fuzhou; KJ-500 auf Station Feld 1423.", "felder": [
                {"id": "chn_r7_szs", "typ": "auswahl", "label": "J-16 mit YJ-83K",
                 "optionen": ["weiter auf Tamsui", "anderes Ziel (Textfeld)", "halten über See", "Rückkehr"]},
                {"id": "chn_r7_luft_text", "typ": "langtext", "label": "J-20, KJ-500, weitere Starts (optional)",
                 "platzhalter": "»Die J-20 sollen …«"}]}]},
        {"kopf": "3 · Verband, U-Boote", "fragen": [
            {"frage": "Verband am Treffpunkt Feld 1519, alle Schiffe Radar an; Indien ist fast dort. Danach: Landezone mit "
                      "Zickzack (Ihre Lesung). U-Boote leise Richtung Landezone, Feuer frei auf Kriegs- und Hilfsschiffe.", "felder": [
                {"id": "chn_r7_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Landung (optional)", "platzhalter": "»Ich möchte …«"},
                {"id": "chn_r7_emcon", "typ": "auswahl", "label": "Radar (EMCON)", "optionen": EMCON},
                {"id": "chn_r7_uboot", "typ": "langtext", "label": "U-Boote (optional)", "platzhalter": "»Die U-Boote sollen …«"}]}]},
        {"kopf": "4 · Verbündeter", "fragen": [
            {"frage": "Ihre Kontakte gehen als Meldung an Indien, Indiens Kontakte an Sie (Time Late).", "felder": [
                {"id": "chn_r7_meldung", "typ": "langtext", "label": "Meldung an Indien (optional)", "platzhalter": "»Wir melden: …«"}]}]},
    ],
    "kenntnis": GEM + [f"Auflage: Rückzug ab 30 % Verlust (nach Gewicht der Einheiten). Stand: {N_VERL} Flugzeuge verloren, "
                       "Schiffe unversehrt — nicht berührt."],
    "fuss": f"SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehlsrunde 7 ab {T_TXT} · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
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
import re as _re2
for _l in landziele_tw:
    _ex = _l.get("_excon") or {}
    if isinstance(_ex.get("status"), str) and "K-ARM2" in _ex["status"]:
        _l["_excon"] = dict(_ex, status=f"AUSSER FUNKTION (Erfassungsradar zerstört durch Flugkörpertreffer, Zug {ZUGN})")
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
    "Plot 0554 nach den Befehlen von 0554 (Daueraufträge S1-S22): Warnruf West an #20-#24; #20 bis #24 hielten nach dem Warnruf "
    "Kurs auf Taiwan (S8 (e)).",
    "0557 Luftkampf: TWN-AIR-F16-ALARM schoss auf #20, TWN-AIR-F16-CAP2 auf #21, TWN-AIR-M2K-ALARM2 auf #22 (AMRAAM bzw. "
    "Mica). #20 verschwand aus dem Radarbild; #21 und #22 fliegen mit kleinerem Radarbild weiter.",
    f"0557: #20 startete {N_YJ91} Flugkörper auf die vier Tien-Kung-Stellungen; die Batterien bekämpften sie (Tien Kung "
    f"verbraucht: {sum(r['sam_verbraucht'] for r in LS.values())}). Getroffen und außer Funktion (Erfassungsradar zerstört): "
    f"{', '.join(k for k, r in LS.items() if r['treffer'])}; {', '.join(k for k, r in LS.items() if not r['treffer'])} ohne "
    "Treffer, Radar an.",
    "TWN-AIR-M2000 (2 Maschinen) 0554 in Hsinchu gestartet als TWN-AIR-M2K-R3; Alarmstart TWN-AIR-FCK1 (2) befohlen, Start 0559.",
    "Seeseite: #1 bis #16 westlich unverändert; Auslöser A/B/C nicht erfüllt.",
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
        "verluste": {"eigene": "TWN-DDG-1 und TWN-DDG-2 gesunken (0551-0554); 0557 Tien-Kung-Stellungen " + ", ".join(k for k, r in LS.items() if r["treffer"]) + " außer Funktion",
                     "gegner_bekannt": f"#20 aus dem Radarbild verschwunden nach AMRAAM-Beschuss; #21/#22 nach Beschuss mit kleinerem Bild; {sum(r['abgeschossen'] for r in LS.values())} anfliegende Flugkörper abgeschossen"},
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
