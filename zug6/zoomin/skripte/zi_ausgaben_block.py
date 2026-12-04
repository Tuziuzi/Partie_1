#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Ausgaben nach einem Block von Harpoon-Zuegen (»schnell auflösen«, Befehlsrunde 4: Zuege 6-25, 04:42-05:42).

Angepasst aus zi_ausgaben_resolver.py (Halt 0442); Formulare Befehlsrunde 5 (R5).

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


def kurzname(uid):
    u = U[uid]
    return (u.get("_excon", {}).get("name") or u.get("einheitendaten", {}).get("class_name") or uid).split(" (")[0]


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
    return sorted(zeilen.values(), key=lambda r: (len(r["nr"]), r["nr"]))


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
            kreist = z["speed_kts"] < 40 or ("Abfang" not in str(ex.get("auftrag")) and ex.get("am_ziel") and z.get("fahrt_soll_kts") is None and ex.get("ziel_nmi")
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
