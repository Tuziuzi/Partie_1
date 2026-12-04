#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Antworten der Spielleitung, Phase bewegung, Harpoon-Zug 5 (ZI-2031-01). Aufruf ueber zi_antworten_T5.py bewegung."""
import math
import os

import zi_antworten_T5 as Z

MV = "references/movement.md"


def ws(wid):
    d = Z.jl(os.path.join(Z.WORK, "worksheets_T5.json"))
    return next(w for w in d["worksheets"] if w["id"] == wid)


def arbeitsstand():
    return Z.jl(os.path.join(Z.WORK, "arbeitsstand_T5.json"))


ZULADUNG = {
    "F16": ((2 * 1135 + 920 + 2 * 85 + 4 * 162) / 7575.0, "L2+L3 2x1135+920+2x85+4x162 kg / 7575 kg"),
    "M2K": ((1055 + 2 * 110 + 2 * 90) / 6000.0, "L1 QRA 1055+2x110+2x90 kg / 6000 kg"),
    "FCK1": ((2 * 820 + 183 + 2 * 90) / 4082.0, "L1+L4 2x820+183+2x90 kg / 4082 kg"),
    "MIG": ((2 * 253 + 2 * 105) / 4500.0, "L2 2x253+2x105 kg / 4500 kg"),
}


def zuladung(uid):
    for k, (v, t) in ZULADUNG.items():
        if k in uid.replace("-", "").replace("MIG29K", "MIG"):
            return round(v, 4), f"{round(v, 3)} ({t})"
    if "AEW" in uid:
        return 0.0, "0 (Fruehwarner, keine Aussenlast)"
    return 0.5, "0,5 [S] (Hubschrauber, Ladung nicht entschieden)"


def antworten():
    A = []
    AS = arbeitsstand()
    AU = {u["id"]: u for b in ("red", "blue") for u in AS[b]["units"]}

    # ---- MOV-01-1: Daten (Kriegsschiffe TWN, kein Handelsschiff, kein Wasserstrahl) + F-16-ALARM Aussenlast
    w = ws("WS-T5-bewegung-MOV-01-1")
    d, rw = [], []
    for f in w["eingaben"]["faelle"]:
        uid, blk = f["fall"], f["block"]
        if "kandidaten" in (f.get("entwurf") or {}):
            k = next(k for k in f["entwurf"]["kandidaten"]
                     if k["annahme"] == {"propulsion.merchant": False, "propulsion.waterjet": False})
            d += k["deltas"]
            d += [{"pfad": f"{blk}.units.{uid}.einheitendaten.propulsion", "neu": {
                "merchant": False, "waterjet": False,
                "_quelle": "Kriegsschiff (Kidd/Perry/Knox-Klasse, Schraubenantrieb): kein Handelsschiff, kein "
                           "Wasserstrahl; vault/einheiten_werte.json » klassen (Antrieb ohne Wasserstrahl)"}}]
            rw.append(f"{uid}: Kriegsschiff ohne Wasserstrahl -> Kandidat merchant=false, waterjet=false: Fahrt "
                      f"{k['fahrt_kts']} kts, Kurs {k['kurs_deg']}°, Versatz {k['versatz_nmi']}; Daten nachgetragen.")
        elif uid == "TWN-AIR-F16-ALARM":
            u = AU[uid]
            last = 2 * 1135 + 920 + 2 * 85 + 4 * 162          # L2+L3 (Kriterium wie Begleitschutz)
            anteil = last / 7575.0
            v = u["fahrt_soll_kts"]
            k = u["kurs_soll_deg"]
            p = Z.versetzt(u["position_nmi"], k, v / 20.0)
            ziel = u["_excon"]["ziel_nmi"]
            d += [{"pfad": f"blue.units.{uid}.aussenlast_anteil", "neu": round(anteil, 4)},
                  {"pfad": f"blue.units.{uid}.position_nmi", "neu": p},
                  {"pfad": f"blue.units.{uid}.course_deg", "neu": k},
                  {"pfad": f"blue.units.{uid}.speed_kts", "neu": v},
                  {"pfad": f"blue.units.{uid}._excon.ladung_entschieden", "neu": {
                      "ladung": "L2+L3", "text": "2 370 USG DT, 1 300 USG DT, 2 AIM-9X-2, 4 AIM-120C-7",
                      "beleg": "Alarmrotte Luft-Luft; Kriterium geringster Einsatz wie TWN-AIR-F16-ESK"}}]
            rw.append(f"{uid}: Aussenlast L2+L3 = 2×1135 + 920 + 2×85 + 4×162 = {last} kg von Nutzlast 7575 kg = "
                      f"{round(anteil * 100, 1)} % <= 60 % -> keine Fahrtgrenze (movement.md » 8.); Full {v} kts, Kurs "
                      f"{k}° -> {p} (Rest zu Feld 2119 {Z.r(Z.dist(p, ziel), 2)} nm, Sollwerte bleiben).")
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": f"{MV} » ## 1. Ship Speed Change (per Tactical Turn); {MV} » ## 2. Ship Turning; "
                           f"{MV} » ## 8. Air Throttle & Speed",
              "rechenweg": " ".join(rw)})

    # ---- MOV-01-2: Urteile Luftfahrzeuge (Orbit, Abfang, Starts PV-3) und Groesse A ohne Fahrtaenderung
    w = ws("WS-T5-bewegung-MOV-01-2")
    d, rw = [], []
    ende = Z.ZUG_ENDE_S
    for f in w["eingaben"]["faelle"]:
        uid, blk = f["fall"], f["block"]
        u = AU[uid]
        P = f"{blk}.units.{uid}"
        e = f.get("entwurf") or {}
        if uid in ("TWN-AIR-F16-CAP1", "TWN-AIR-F16-CAP2"):
            d.append({"pfad": f"{P}.fahrt_soll_kts", "neu": None})
            rw.append(f"{uid}: Haltepunkt = Kreisen auf Station (Kreis mit Reisefahrt {u['speed_kts']} kts, Umfang "
                      f"{Z.r(u['speed_kts'] / 20.0, 2)} nm je Zug) -> Position {u['position_nmi']} bleibt, Fahrt Reise, "
                      "Sollfahrt geloescht (movement.md » 12. CAP time on station).")
        elif uid in ("TWN-AIR-M2K-CAP", "TWN-AIR-M2K-ALARM", "TWN-HEL-S70-DDG1", "TWN-HEL-S70-FFG1",
                     "TWN-HEL-S70-FF1", "IND-AEW-KA31-1"):
            d += e["deltas"]
            d += [{"pfad": f"{P}.kurs_soll_deg", "neu": None}, {"pfad": f"{P}.fahrt_soll_kts", "neu": None}]
            rw.append(f"{uid}: Entwurf uebernommen (Kurs {e['kurs_deg']}°, Fahrt {e['fahrt_kts']} kts ab Zugbeginn, "
                      f"Ende {e['position_nmi']}); Luftfahrzeuge wenden und aendern die Fahrt innerhalb des Zuges "
                      "(Regel fehlt fuer eine Verzoegerung, OF-HPN-01 Nr. 9); Sollwerte erreicht.")
        elif uid in ("CHN-LHD-1", "IND-CV-1"):
            p = Z.versetzt(u["position_nmi"], u["course_deg"], u["speed_kts"] / 20.0)
            d.append({"pfad": f"{P}.position_nmi", "neu": p})
            rw.append(f"{uid}: keine Fahrt- oder Kursaenderung befohlen ({u['speed_kts']} kts, {u['course_deg']}°) -> "
                      f"die Fahrttafel (Slow/Fast A) wird nicht gebraucht; Weg {u['speed_kts'] / 20.0} nm -> {p}.")
        else:                                       # Starts aus Landzielen (PV-3)
            ex = u["_excon"]
            t = ende - ex["start_s"]
            v = u["fahrt_soll_kts"]
            k = u["kurs_soll_deg"]
            ziel = ex["ziel_nmi"]
            if uid == "TWN-AIR-F16-ESK":           # Begleitschutz: mit dem E-2K
                e2 = AU["TWN-AEW-E2K-1"]
                t2 = ende - e2["_excon"]["start_s"]
                p = Z.versetzt(e2["position_nmi"], e2["kurs_soll_deg"], e2["fahrt_soll_kts"] * t2 / 3600.0)
                weg = f"Begleitschutz am E-2K (Start 30 s spaeter, schneller, schliesst auf) -> {p}"
                v = e2["fahrt_soll_kts"]
                k = e2["kurs_soll_deg"]
            else:
                s = v * t / 3600.0
                rest = Z.dist(u["position_nmi"], ziel)
                if s >= rest:
                    p = {"x": float(ziel["x"]), "y": float(ziel["y"])}
                    weg = f"{Z.r(s, 2)} nm in {t} s >= Rest {Z.r(rest, 2)} nm -> am Ziel {p} (dann auf Station)"
                else:
                    p = Z.versetzt(u["position_nmi"], k, s)
                    weg = f"{Z.r(s, 2)} nm in {t} s ab Start {ex['start']} -> {p}"
            typ = u["einheitendaten"]["aircraft_type"]
            if typ == "Turboprop":
                steig = 900 * 2 * t / 180.0         # Piston/Turboprop 900 m, doppelt bei Low
                hoehe, hm = "LOW", round(steig)
                h_txt = f"Steigflug Turboprop 900 m/Zug, doppelt bei Low -> {hm} m nach {t} s (Low 61-2000 m)"
                hsoll = "MEDIUM"
            elif typ == "Helicopter":
                hoehe, hm, hsoll = "LOW", None, None
                h_txt = "LOW ueber Land (befohlen)"
            else:
                hoehe, hm, hsoll = "MEDIUM", None, None
                h_txt = ("Jet Man Rtng >= 2.5: 3000 m/Zug, doppelt bei Low -> Medium (ab 2001 m) innerhalb des Zuges "
                         f"erreicht ({MV} » ## 9.)")
            d += [{"pfad": f"{P}.position_nmi", "neu": p}, {"pfad": f"{P}.course_deg", "neu": Z.r(k)},
                  {"pfad": f"{P}.speed_kts", "neu": float(v)}, {"pfad": f"{P}.altitude", "neu": hoehe},
                  {"pfad": f"{P}.kurs_soll_deg", "neu": None}, {"pfad": f"{P}.fahrt_soll_kts", "neu": None},
                  {"pfad": f"{P}.hoehe_soll", "neu": hsoll}, {"pfad": f"{P}._excon.status_text", "neu": "IN DER LUFT"}]
            if hm is not None:
                d.append({"pfad": f"{P}.altitude_m", "neu": hm})
            if p == ziel or (isinstance(ziel, dict) and Z.dist(p, ziel) < 1e-6):
                d.append({"pfad": f"{P}._excon.am_ziel", "neu": True})
            rw.append(f"{uid} (PV-3, Start {ex['start']}): Kurs {Z.r(k)}°, {v} kts; {weg}; {h_txt}.")
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": f"{MV} » ## 8. Air Throttle & Speed; {MV} » ## 9. Air Altitude Change Rates (per 3-min "
                           f"Tactical Turn); {MV} » ## 11. Aircraft Launching & Landing; {MV} » ## 12. Aircraft "
                           "Endurance; SKILL.md » ## 1. GAME SCALES & TIME (Knots ÷ 20 = nmi per Tactical Turn)",
              "rechenweg": Z.PV3 + " " + " ".join(rw)})

    # ---- MOV-13-1 Batterie TWN-SS-2 (3 kts, kleinste Zeile 4 kts)
    w = ws("WS-T5-bewegung-MOV-13-1")
    f = w["eingaben"]["faelle"][0]
    alt = f["battery_charge"]
    verbrauch = 2 * 0.1
    A.append({"id": w["id"], "deltas": [{"pfad": f["pfad"], "neu": round(alt - verbrauch, 4)}],
              "regel_ref": f"{MV} » ## 4. Diesel Battery Endurance (### Battery Discharge, Zeile »| 4 kts | 2 | 2 |«)",
              "rechenweg": f"TWN-SS-2 faehrt 3 kts; die Tafel beginnt bei 4 kts (keine Zwischenwerte) -> kleinste Zeile "
                           f"4 kts, Spalte 1970+: 2 Einheiten je Zwischenzug; taktischer Zug = 0,1 -> {verbrauch}; "
                           f"{alt} - {verbrauch} = {round(alt - verbrauch, 4)}."})

    # ---- MOV-15-1 AIP CHN-SS-1/-2
    w = ws("WS-T5-bewegung-MOV-15-1")
    d = []
    wert = 2000 - 3 * (42 / 30.0)
    for f in w["eingaben"]["faelle"]:
        d.append({"pfad": f["pfad"], "neu": round(wert, 4)})
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": f"{MV} » ## 4. Diesel Battery Endurance (»AIP: 3 units/IT at ≤5 kts; 2,000 total units "
                           "before port replenishment needed«); references/game-state.md » ## 2. Unit Object Schema",
              "rechenweg": f"[S] Datum fehlt im Szenario: voller AIP-Vorrat 2000 bei Szenariobeginn 0400 (Auslaufen "
                           f"vor der Partie nicht beziffert). Verbrauch 3 je Zwischenzug bei 5 kts, 0400-0442 = 42 min = "
                           f"1,4 Zwischenzuege -> 4,2; Stand Ende Zug 5 = {round(wert, 4)}."})

    # ---- MOV-29-1 Reichweite der Luftfahrzeuge
    w = ws("WS-T5-bewegung-MOV-29-1")
    d, rw = [], []
    t_now = Z.ZUG_ENDE_S
    for f in w["eingaben"]["faelle"]:
        uid = f["fall"]
        u = AU[uid]
        blk = "blue" if u["side"] == "BLUE" else "red"
        R = float(u["einheitendaten"]["range_nmi"])
        ex = u.get("_excon") or {}
        if "start_s" in ex and ex["start_s"] >= Z.ZUG_START_S:
            geflogen = 0.0
            txt = "Start in diesem Zug"
        else:
            st = ex.get("start_s")
            if st is None:
                st = int(ex["start"][:2]) * 3600 + int(ex["start"][2:4]) * 60
            geflogen = u["einheitendaten"]["speed_cruise_kts"] * (Z.ZUG_START_S - st) / 3600.0
            txt = f"seit {ex.get('start')} mit Reisefahrt {u['einheitendaten']['speed_cruise_kts']} kts"
        rem = R - geflogen
        za, za_txt = zuladung(uid)
        d += [{"pfad": f"{blk}.units.{uid}.range_remaining_nmi", "neu": round(rem, 1)},
              {"pfad": f"{blk}.units.{uid}.schub", "neu": "cruise"},
              {"pfad": f"{blk}.units.{uid}.zuladung_anteil", "neu": za}]
        rw.append(f"{uid}: Reichweite {R} nm (erste Zahl, L13) - {Z.r(geflogen, 1)} nm ({txt}) = {Z.r(rem, 1)} nm zu "
                  f"Zugbeginn; Zuladung {za_txt}")
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": f"{MV} » ## 12. Aircraft Endurance; {MV} » ## 8. Air Throttle & Speed; "
                           "references/game-state.md » ## 2. Unit Object Schema",
              "rechenweg": ("Stand zu Zugbeginn; den Verbrauch dieses Zugs bucht MOV-29 im Folgezug selbst. Schub "
                            "cruise (Vorgabe der Lesart L12); zuladung_anteil = Aussenlast der entschiedenen Ladung / "
                            "Nutzlast der Karte (Gewichte vault, Annex-Saetze); ohne Waffenlast (AEW) 0; Hubschrauber "
                            "ohne entschiedene Ladung 0,5 [S] (bewaffnet, Tischfrage). " + "; ".join(rw))})
    return A
