#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_T5.py — Antworten der Spielleitung auf die Worksheets des echten Harpoon-Zugs 5 (ZI-2031-01).

NUR SPIELLEITUNG. Schreibt vault/hpn/work/antworten_T5.json phasenweise (Argument: plot | bewegung | detektion | ...).
Alle Zahlen kommen aus diesem Skript (CLAUDE.md §3); Lesungen nach Z6-ZI-07/08/09 und den Praezedenzen PV-1..3
(Gastgeber-Entscheid, Z6-ZI-10).
"""
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
HPN = os.path.normpath(os.path.join(HIER, "..", "vault", "hpn"))
WORK = os.path.join(HPN, "work")
VAULT = os.path.normpath(os.path.join(HIER, "..", "vault"))


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def feld_mitte(f):
    """Feld dddd -> Mittelpunkt in nmi (Seekarte KA-01, Ursprung 0/0, 10-nm-Felder; Lesart L3)."""
    return {"x": (int(f[:2]) - 20) * 10 + 5, "y": (int(f[2:]) - 20) * 10 + 5}


def kurs(a, b):
    return (math.degrees(math.atan2(b["x"] - a["x"], b["y"] - a["y"])) + 360) % 360


def dist(a, b):
    return math.hypot(b["x"] - a["x"], b["y"] - a["y"])


def versetzt(p, k, s):
    return {"x": round(p["x"] + s * math.sin(math.radians(k)), 4), "y": round(p["y"] + s * math.cos(math.radians(k)), 4)}


def r(x, n=1):
    return round(x, n)


STAND = jl(os.path.join(HPN, "hpn_gamestate.json"))
U = {u["id"]: u for b in ("red", "blue") for u in STAND[b]["units"]}
LZ = {l["id"]: l for l in STAND["master_plot"]["landziele"]}
EW = jl(os.path.join(VAULT, "einheiten_werte.json"))
SYS = {}
for s in EW["systemsaetze"]:
    SYS.setdefault(s["name"], s)


def radar_aus_vault(name, function=None, name_spiel=None):
    w = SYS[name]["werte"]
    return {"name": name_spiel or name, "function": function or str(w["function"]).rstrip(","), "gen": w["gen"],
            "range_nmi": {"Large": w["lge"], "Medium": w["med"], "Small": w.get("small", w.get("range_small")),
                          "VSmall": w["vsmall"], "Stealthy": w["stealthy"]},
            "_quelle": f"vault/einheiten_werte.json » systemsaetze » {name} ({SYS[name]['buch']}, Annex {SYS[name]['annex']})"}


RA = ("references/movement.md » ## 11. Aircraft Launching & Landing (Ready Times: Alert Small 20, Medium 40; "
      "Helicopters halve alert time)")
RGS = "references/game-state.md » ## 3. Player Orders Format (»Referee validates: orders within capabilities«)"
RGG6 = "gg01-gegenwerk:references/regeln.md » ## §6 Befehlsprüfung"
RGG15 = "gg01-gegenwerk:references/regeln.md » ## §15 Entscheide in der Phase (Fassung 1.2)"
PV3 = ("PV-3 (Praezedenz, bestaetigt vom Gastgeber, Z6-ZI-10): Start aus master_plot.landziele = neue Einheit "
       "(einheitendaten.art luftfahrzeug, Werte des Mutterverbands aus luftfahrzeuge[]._excon.werte, Lesarten L11-L13), "
       "Bestand am Boden um die Zahl gekuerzt; Startzeit nach movement.md » 11 wie in Zug 1-4.")
PV2 = ("PV-2 (Praezedenz, bestaetigt vom Gastgeber, Z6-ZI-10): Feuer einer Landbatterie als Handweg: Start nach "
       "Befehl/Ausloeser, Flugkoerper als master_plot.missiles_in_flight mit Werten des Systemsatzes (D1/D1a bzw. "
       "D2/D2a); Treffer nur mit Wurfbeleg (land-forces-naval-harpoon).")
PV1 = ("PV-1 (Praezedenz, bestaetigt vom Gastgeber, Z6-ZI-10): Sender einer Landstellung wird von ES wie ein "
       "Schiffsradar erfasst: Ersterfassung je Beobachter-Sender-Paar 1W100 <= 90 je taktischem Zug per nachwurf DET-12, "
       "danach gehalten, solange Sender an und in Reichweite/LOS; Reichweite nach DET-11 (Radarreichweite x "
       "ES-Gen-Faktor) mit dem [S]-Erfassungsradar aus _excon.werte.radar; Antennenhoehe Linkou 250 m, sonst 60 m "
       "(Lesart Zug 1).")

ZUG_START_S = 4 * 3600 + 39 * 60          # 04:39:00, Zugbeginn Harpoon-Zug 5
ZUG_ENDE_S = ZUG_START_S + 180


def neue_luft(uid, seite, side, typ, pos, kurs_deg, v_cruise, v_fmp, anzahl, klasse, sig, size, reichweite,
              es_gen, radars, radar_on, hoehe_soll, mutter, auftrag, start_s, ladung=None, heli=False,
              ziel=None, man=None):
    u = {"id": uid, "side": side, "type": "HELO" if heli else "AIR", "position_nmi": dict(pos),
         "course_deg": r(kurs_deg), "speed_kts": 0.0, "depth": None, "altitude": "LOW",
         "speed_max_kts": float(v_fmp), "emcon": "ACTIVE" if radar_on else "PASSIVE", "radar_on": bool(radar_on),
         "status": "OK", "sensors": {}, "seite": seite, "anzahl": anzahl,
         "einheitendaten": {"art": "luftfahrzeug", "signature_radar": sig, "class_name": klasse,
                            "aircraft_type": "Helicopter" if heli else typ, "speed_cruise_kts": float(v_cruise),
                            "speed_fmp_kts": float(v_fmp), "range_nmi": float(reichweite), "aircraft_size": size},
         "kurs_soll_deg": r(kurs_deg), "fahrt_soll_kts": float(v_cruise), "hoehe_soll": hoehe_soll,
         "_excon": {"name": f"{anzahl} × {klasse} ({auftrag})", "gruppe_von": mutter, "auftrag": auftrag,
                    "start_s": start_s, "start": f"{start_s // 3600:02d}{start_s % 3600 // 60:02d}"
                    + (f":{start_s % 60:02d}" if start_s % 60 else ""),
                    "ziel_nmi": ziel, "signatur": sig, "es_gen": es_gen, "v_kts": float(v_cruise),
                    "status_text": "START", "beleg": "PV-3, Z6-ZI-10; WS-T5-plotpruefung-H-1-1"}}
    if man:
        u["einheitendaten"]["man_rtng"] = man
    if es_gen:
        u["sensors"]["es"] = {"gen": es_gen}
    if radars:
        u["sensors"]["radars"] = radars
    if ladung:
        u["_excon"]["ladung_entschieden"] = ladung
    return u


def plot():
    A = []
    # ---- Standing Orders TWN (ZUG-07-1..16): quittiert, Excon prueft je Plot nach GG-01 §15 und Lesart (C)(6)
    ws = jl(os.path.join(WORK, "worksheets_T5.json"))
    for w in ws["worksheets"]:
        if w["typ"] != "dauerauftrag_lesen":
            continue
        zeile = w["eingaben"]["zeile"]
        a = {"id": w["id"], "deltas": [],
             "regel_ref": "references/game-state.md » ## 3. Player Orders Format (STANDING ORDERS); " + RGG15,
             "rechenweg": ("Quittiert ohne strukturierte Bedingung: die Zeile bleibt Absicht der KI-Seite TWN "
                           "(Nachtrag F, AB-1); der Excon prueft sie je Plot gegen die Kontakte der Seite TWN "
                           "(Lesart Z6-ZI-07 (C)(6): ausgeloest wird mit getracktem Kontakt, Ausfuehrung im naechsten "
                           "Plot) und entscheidet in der Phase nach GG-01 §15 (FEUERREGEL, ABSICHT, Doktrin). Stand "
                           "Plot 0439: »Luftangriff« seit 0436 ausgeloest und ausgefuehrt (stehende_befehle_status); "
                           "kein weiterer Ausloeser erfuellt (kein Flugkoerper im Flug, kein Schaden, kein U-Boot-"
                           "Kontakt, kein Kontakt als Landungsverband klassifiziert, keine Feuerleitloesung).")}
        if "Auslöser C" in zeile:
            a["regel_ref"] = ("land-forces-naval-harpoon (Companion, Handweg E-12); references/combat-surface.md » "
                              "## 9. Antiship Missile Attacks; " + RGG15)
            a["rechenweg"] = (PV2 + " Anwendung auf Ausloeser C der Seite TWN (Gegenschlag aus den Hsiung-Feng-"
                              "Batterien TWN-HF-A..D, master_plot.landziele): ausgefuehrt nur, wenn ein Ueberwasser-"
                              "kontakt Flugkoerper gegen TWN einsetzt und Loesung Fair oder besser vorliegt; Stand Plot "
                              "0439: nicht erfuellt (kein Flugkoerper im Flug) — kein Start, kein Wurf.")
        A.append(a)

    # ---- SST-07-1: TWN-KI-Befehle nach der Lesart des Excon (work/twn_lesart_T5.json)
    lesart = jl(os.path.join(WORK, "twn_lesart_T5.json"))
    nr_ok = sorted(x["nr"] for x in lesart["dateien"]["twn_pruefung_T5.json"] if x.get("annehmen"))
    c9 = next(c for c in STAND["blue"]["contacts"] if c["kontakt"] == "#9")
    p9 = c9["position_nmi"]
    p9_ende = versetzt(p9, c9["kurs_deg"], c9["fahrt_kts"] / 20.0)    # Track #9 (TWN): Kurs/Fahrt, 3 min
    tw = []
    rw = [f"Lesart work/twn_lesart_T5.json: angenommen Zeilen {nr_ok} (Kopf normalisiert TURN 5, EMCON PASSIVE, "
          "G1 MS-110/SPS-48E Fehlalarm; KI-Text unveraendert). Bewegungsfelder COURSE/SPEED/DEPTH der Schiffs- und "
          "U-Boot-Zeilen liest MOV selbst aus dem Text. Hier nur die Felder, die der Text nicht strukturiert traegt:",
          f"Track #9 (TWN-Sicht) {p9} Kurs {c9['kurs_deg']} Fahrt {c9['fahrt_kts']} -> vorausberechnet Zugende "
          f"{p9_ende}."]
    rdy = radar_aus_vault("RDY-1", function="LD/SD")
    for uid, seite_deg, wort in (("TWN-AIR-M2K-CAP", 90, "von Sueden auf die Flanke"),
                                 ("TWN-AIR-M2K-ALARM", -90, "von Norden, Zange")):
        u = U[uid]
        k9 = c9["kurs_deg"]
        ziel = versetzt(p9_ende, (k9 + seite_deg) % 360, 5.0)
        k = kurs(u["position_nmi"], ziel)
        s = dist(u["position_nmi"], ziel)
        v = s * 20.0
        vmin = 0.2 * u["einheitendaten"]["speed_fmp_kts"]
        assert v >= vmin and v <= u["einheitendaten"]["speed_cruise_kts"], (uid, v, vmin)
        tw += [{"pfad": f"blue.units.{uid}.radar_on", "neu": True},
               {"pfad": f"blue.units.{uid}.emcon", "neu": "ACTIVE"},
               {"pfad": f"blue.units.{uid}.sensors.radars", "neu": [rdy]},
               {"pfad": f"blue.units.{uid}.kurs_soll_deg", "neu": r(k)},
               {"pfad": f"blue.units.{uid}.fahrt_soll_kts", "neu": r(v)},
               {"pfad": f"blue.units.{uid}._excon.ziel_nmi", "neu": ziel},
               {"pfad": f"blue.units.{uid}._excon.auftrag", "neu": f"Abfangen #9 {wort}, Radar an, Warnruf"}]
        rw.append(f"{uid}: »Abfangen Kontakt #9 sofort … {wort}, Radar an«; Kriterium (geringster Einsatz, der den "
                  f"Wortlaut erfuellt, wie Z6-ZI-07 B): Endstellung 5 nm querab der vorausberechneten Lage von #9 auf "
                  f"der befohlenen Seite = {ziel}; Kurs {r(k)}°, Weg {r(s, 2)} nm in 3 min -> {r(v)} kts (Mindestfahrt "
                  f"20 % FMP = {r(vmin)} kts, movement.md » 8.); Radar RDY-1 aus vault (Annex J3) eingetragen, "
                  "Radar AN, EMCON ACTIVE; Warnruf = Aeusserung Taiwans auf der Notfrequenz.")
    for uid, f in (("TWN-AIR-F16-CAP2", "2220"), ("TWN-AIR-F16-CAP1", "2522")):
        tw.append({"pfad": f"blue.units.{uid}.fahrt_soll_kts", "neu": 0.0})
        rw.append(f"{uid}: »Feld {f} halten«, am Ziel {U[uid]['position_nmi']} -> Haltepunkt (Kreisen auf Station, "
                  "movement.md » 12. CAP time on station); im Lauf als Sollfahrt 0 markiert, aufgeloest im "
                  "Bewegungs-Worksheet: Position bleibt, Fahrt bleibt Reise (Orbit).")
    u = U["TWN-AIR-F16-ALARM"]
    z = feld_mitte("2119")
    k = kurs(u["position_nmi"], z)
    tw += [{"pfad": "blue.units.TWN-AIR-F16-ALARM.kurs_soll_deg", "neu": r(k)},
           {"pfad": "blue.units.TWN-AIR-F16-ALARM.fahrt_soll_kts", "neu": u["einheitendaten"]["speed_fmp_kts"]},
           {"pfad": "blue.units.TWN-AIR-F16-ALARM._excon.ziel_nmi", "neu": z}]
    rw.append(f"TWN-AIR-F16-ALARM: »Fahrt Full, Ziel Feld 2119« -> Kurs {r(k)}° auf {z}, Fahrt FMP "
              f"{u['einheitendaten']['speed_fmp_kts']} kts (Full Medium), Rest {r(dist(u['position_nmi'], z), 2)} nm.")
    u = U["TWN-HEL-S70-FF1"]
    z = feld_mitte("2420")
    k = kurs(u["position_nmi"], z)
    tw += [{"pfad": "blue.units.TWN-HEL-S70-FF1.kurs_soll_deg", "neu": r(k)},
           {"pfad": "blue.units.TWN-HEL-S70-FF1._excon.ziel_nmi", "neu": z}]
    rw.append(f"TWN-HEL-S70-FF1: »U-Jagd abbrechen, LOW ueber Land nach Feld 2420, landen« -> Kurs {r(k)}°, "
              f"125 kts, Rest {r(dist(u['position_nmi'], z), 2)} nm (Landung nach Ankunft).")
    for uid, f in (("TWN-HEL-S70-FFG1", "2321"), ("TWN-HEL-S70-DDG1", "2622")):
        tw.append({"pfad": f"blue.units.{uid}.fahrt_soll_kts", "neu": 0.0})
        rw.append(f"{uid}: »U-Jagd Feld {f} weiter, LOW, Radar aus« -> am Ziel; Hubschrauber schwebt/taucht Sonar "
                  "(Sollfahrt 0, keine Mindestfahrt fuer Hubschrauber).")
    rw.append("Unveraendert: TWN-TK3-A..D Radar an, TWN-HF-A..D Radar aus, Schiffs-EMCON wie Stand (DDG-1/2 aktiv, "
              "FFG/FF passiv; FF-Suchradar erst bei #9 unter 15 nm — Bedingung im Plot 0439 nicht erfuellt: #9 "
              f"{r(dist(p9, U['TWN-FF-1']['position_nmi']), 1)} nm). Starts (E-2K, F-16-Begleitschutz, 2 Mirage, "
              "2 F-CK-1, AH-64) im Worksheet WS-T5-plotpruefung-H-1-1 (PV-3). Warnruf der Mirage und Antwort von "
              "TWN-DDG-1 auf der Notfrequenz = Aeusserungen Taiwans (unter _excon.aeusserungen, H-1-1).")
    A.append({"id": "WS-T5-plotpruefung-SST-07-1", "deltas": tw,
              "regel_ref": RGG6 + " (Lesart des Excon per --lesart, work/twn_lesart_T5.json; Befund B4 Z6-ZI-09); "
              "gg01-gegenwerk:references/regeln.md » ## §2 Ablauf je Zug (sechs Schritte) Schritt 5; " + RGS,
              "rechenweg": " ".join(rw)})

    # ---- H-1-1 (ZUG-06): IND/CHN nach lesung_gm, Starts aus Landzielen (PV-3)
    d, rw = [], [PV3]
    hu = LZ["LZ-TWN-HUALIEN"]["position_nmi"]
    hs = LZ["LZ-TWN-HSINCHU"]["position_nmi"]
    tc = LZ["LZ-TWN-TAICHUNG"]["position_nmi"]
    ty = LZ["LZ-TWN-RAUM-TAOYUAN"]["position_nmi"]
    fj = LZ["LZ-CHN-FLUGPLAETZE-FUJIAN"]["position_nmi"]
    aps = radar_aus_vault("APS-145", function="AS")
    aps_kj = dict(aps, name="KJ-500 radar (APS-145 [S])",
                  _quelle=aps["_quelle"] + "; RULES-GAP [S] Z6-ZI-07 (D): KJ-500-Radar -> APS-145 (Tischfrage)")
    neu = []
    z = feld_mitte("2520")
    neu.append(neue_luft("TWN-AEW-E2K-1", "TWN", "BLUE", "Turboprop", hu, kurs(hu, z), 270, 300, 1, "E-2K Hawkeye",
                         "Medium", "Medium", 1655, 3, [aps], True, "MEDIUM", "TWN-AEW-E2K",
                         "Orbit Feld 2520 ueber Land, APS-145 an, ESM an, Link 16", ZUG_START_S + 60, ziel=z,
                         man="0.5/0.5"))
    neu.append(neue_luft("TWN-AIR-F16-ESK", "TWN", "BLUE", "Jet", hu, kurs(hu, z), 270, 695, 2, "F-16 Block 70",
                         "Small", "Small", 770, 2, None, False, "MEDIUM", "TWN-AIR-F16B70",
                         "Begleitschutz TWN-AEW-E2K-1, Radar aus, Link 16", ZUG_START_S + 90, ziel=z, man="4.5/2.5",
                         ladung={"ladung": "L2+L3", "text": "2 370 USG DT, 1 300 USG DT, 2 AIM-9X-2, 4 AIM-120C-7",
                                 "beleg": "TWN Zug 5 »Ladung Luft-Luft mit Tanks«; Kriterium: Ladezeile mit Tanks und "
                                          "Luft-Luft"}))
    z2 = feld_mitte("2018")
    neu.append(neue_luft("TWN-AIR-M2K-ALARM2", "TWN", "BLUE", "Jet", hs, kurs(hs, z2), 516, 705, 2,
                         "Mirage 2000-5Ei/Di", "Small", "Small", 590, 2, None, False, "MEDIUM", "TWN-AIR-M2000",
                         "Alarmstart, Feld 2018, Radar aus, ESM an", ZUG_START_S + 30, ziel=z2, man="4.5/2.0",
                         ladung={"ladung": "L1", "text": "1 1300 L drop tank, 2 Mica-RF, 2 R.550 Magic 2 (QRA)",
                                 "beleg": "Alarmrotte = QRA-Ladung (wie Zug 2-4)"}))
    z3 = feld_mitte("2118")
    neu.append(neue_luft("TWN-AIR-FCK1-QRA", "TWN", "BLUE", "Jet", tc, kurs(tc, z3), 520, 574, 2,
                         "F-CK-1 Ching-Kuo", "Small", "Small", 550, 1, None, False, "MEDIUM", "TWN-AIR-FCK1",
                         "Alarmstart QRA, Feld 2118, Schirm ueber Hsinchu, Radar aus, ESM an", ZUG_START_S + 30,
                         ziel=z3, man="4.0/1.5",
                         ladung={"ladung": "L1+L4", "text": "2 drop tanks, 1 Tien Chien II, 2 Tien Chien I (QRA)",
                                 "beleg": "TWN Zug 5 »mit Ladung QRA«"}))
    z4 = versetzt(ty, 135, 160 / 20.0)
    neu.append(neue_luft("TWN-HEL-AH64-VERL", "TWN", "BLUE", "Helicopter", ty, 135, 160, 165, 8, "AH-64E Sky Eagle",
                         "Small", "Small", 180, 2, None, False, "LOW", "TWN-HEL-AH64",
                         "Verteilen auf Ausweichplaetze landeinwaerts, LOW ueber Land, Bereitschaft 30 min, kein "
                         "Einsatz ueber See", ZUG_START_S, ziel=z4, heli=True, man="4.0/3.5"))
    zk = feld_mitte("1423")
    neu.append(neue_luft("CHN-AEW-KJ500-1", "CHN", "RED", "Turboprop", fj, kurs(fj, zk), 295, 350, 1, "KJ-500",
                         "Large", "Large", 2565, 3, [aps_kj], True, "MEDIUM", "CHN-AEW-KJ500",
                         "Fruehwarnung, Station Feld 1423 ueber der Strasse hinter dem Verband, Radar an", ZUG_START_S + 60,
                         ziel=zk, man="0.5/0.5"))
    for n in neu:
        blk = "blue" if n["side"] == "BLUE" else "red"
        d.append({"pfad": f"{blk}.units.-", "neu": n})
        d.append({"pfad": "master_plot.all_units.-", "neu": n["id"]})
    # Bestand am Boden gekuerzt (luftfahrzeuge[]-Index je Landziel)
    def pool(lz, poolid):
        for i, p in enumerate(LZ[lz]["luftfahrzeuge"]):
            if p["pool"] == poolid:
                return i, p
        raise KeyError(poolid)
    for lz, pid, n in (("LZ-TWN-HUALIEN", "TWN-AEW-E2K", 1), ("LZ-TWN-HUALIEN", "TWN-AIR-F16B70", 2),
                       ("LZ-TWN-HSINCHU", "TWN-AIR-M2000", 2), ("LZ-TWN-TAICHUNG", "TWN-AIR-FCK1", 2),
                       ("LZ-TWN-RAUM-TAOYUAN", "TWN-HEL-AH64", 8), ("LZ-CHN-FLUGPLAETZE-FUJIAN", "CHN-AEW-KJ500", 1)):
        i, p = pool(lz, pid)
        d.append({"pfad": f"master_plot.landziele.{lz}.luftfahrzeuge.{i}.am_boden", "delta": -n})
        d.append({"pfad": f"master_plot.landziele.{lz}.luftfahrzeuge.{i}.in_der_luft", "delta": n})
    rw.append("Starts: TWN-AEW-E2K-1 Hualien 0440:00 (Alert Medium 40 min seit 0400 erfuellt), TWN-AIR-F16-ESK 2 F-16 "
              "0440:30 (Begleitschutz, mit dem E-2K), TWN-AIR-M2K-ALARM2 2 Mirage Hsinchu 0439:30 und TWN-AIR-FCK1-QRA "
              "2 F-CK-1 Taichung 0439:30 (Alert Small 20 min seit 0400 erfuellt, Start im 30-s-Takt, Gruppenort = "
              "zuletzt gestartetes Lfz, Lesart (C)(4)), TWN-HEL-AH64-VERL 8 AH-64E Taoyuan 0439:00 (Hubschrauber "
              "Alert halbiert 10 min; Ausweichplaetze ohne Ortsangabe -> Kriterium: 8 nm landeinwaerts auf 135°, "
              f"{z4}), CHN-AEW-KJ500-1 Fujian 0440:00 (Alert Large 40 min seit 0400). Jede neue Einheit steht zu "
              "Zugbeginn am Platz (Fahrt 0, LOW) mit Sollkurs/-fahrt; der Weg ab Startzeit wird im Bewegungs-"
              "Worksheet gerechnet. Radare: APS-145 (E-2K; KJ-500 nach Lesart D) aus vault Annex J3; Kampfflugzeuge "
              "Radar aus. Waffen der TWN-Jaeger: Ladung unter _excon.ladung_entschieden, Waffenbestand noch ohne "
              "Systemsatz im Stand (wie CAP-Rotten, Migration L14) — vor einem Feuer nachzutragen.")
    # IND
    d.append({"pfad": "red.units.IND-AEW-KA31-1.fahrt_soll_kts", "neu": 21.0})
    rw.append("IND-AEW-KA31-1 »kreist weiter 5 nm vor dem Verband« (GM-Freigabe G, Z6-ZI-08): Station 5 nm voraus "
              "wandert mit dem Verband (035°, 21 kts) -> Nettoversatz 035°/21 kts (Kreisen abgebildet als Mitwandern).")
    rw.append("IND-AIR-MIG29K-ABF »weiter Abfangkurs Feld 2220, Radar aus, Feuer nur Selbstverteidigung«: Kurs 067 "
              "/460 kts unveraendert (kein Feld). IND-CV-1/DDG-1/FFG-1 21 kts, EMCON unveraendert; DDG-1/FFG-1 ES-Peilung "
              "fortgesetzt (ES laeuft passiv immer). IND-SS-1 (Kalvari) ohne neuen Befehl: Auftrag wie bisher.")
    # CHN
    i, p = pool("LZ-CHN-FLUGPLAETZE-FUJIAN", "CHN-AIR-J10C")
    d.append({"pfad": f"master_plot.landziele.LZ-CHN-FLUGPLAETZE-FUJIAN.luftfahrzeuge.{i}.bereitmachen",
              "neu": {"anzahl": 8, "taetigkeit": "arm_aam_gun", "ab": "0439", "bereit": "0509",
                      "ladung": "L1+L3: 2 DT 1500 L, 1 DT 1100 L, 2 PL-10, 4 PL-15",
                      "auftrag": "Begleitschutz Flugplatzschlag (Start mit dem Schlag, fruehestens 0500)",
                      "beleg": "Z6-ZI-08; movement.md » 11 Arm AAM/Gun Small 30 min"}})
    rw.append("CHN 8 J-10C Begleitschutz: am Boden ohne Auftrag -> Bewaffnen Luft-Luft ab Befehl 0439 (Arm AAM/Gun "
              "Small 30 min) -> startbereit 0509; der Schlag der 12 J-16 ist ab 0500 startbereit (Z6-ZI-07 d) — der "
              "Begleitschutz ist erst 0509 bereit (Entscheid Chinas im Formular Zug 4: Schlag 0500 ohne oder 0509 mit "
              "Begleitschutz). Ladung Kriterium: volle Luft-Luft-Ladung J-10C mit Tanks (L1+L3, nicht QRA). "
              "Flugabwehr-Unterdrueckung: Mittel bei Ansatz des Schlags (lesung_gm, nicht in Zug 5). CHN-Schiffe 18 kts, "
              "EMCON unveraendert; U-Boote Auftrag wie bisher, keine Minensuche.")
    d.append({"pfad": "_excon.meldewege", "neu": [
        {"von": "CHN", "an": "IND", "art": "alle eigenen Kontakte (Lagemeldung)", "ab_zug": 5,
         "form": "Time Late (TL): Warnung, keine Feuerleitung, Stand = Zeit der eigenen Ortung",
         "regel_ref": "references/fire-control.md » ## 6. Tactical Data Links (TDL) »TL (Time Late): Warning only«; "
                      "Lager ANGREIFER teilung keine (Meldung statt Lagerteilung, Z6-ZI-08)"}]})
    d.append({"pfad": "_excon.aeusserungen", "neu": [
        {"zug": 5, "zeit": "0439", "von": "IND", "an": "TWN (Zerstoerer, Notfrequenz)", "art": "Funkspruch",
         "inhalt": "Aufforderung Indiens an die taiwanischen Zerstoerer abzudrehen (Sprechakt Indiens)",
         "empfangen_von": ["TWN"], "beleg": "Z6-ZI-08"},
        {"zug": 5, "zeit": "0439", "von": "TWN", "an": "jede fremde Stelle (Notfrequenz)", "art": "Funkspruch",
         "inhalt": "»Hier Kriegsschiff der Marine der Republik China. Ihr Ruf ist empfangen. Unsere Zerstörer setzen "
                   "ihren Auftrag in den Gewässern Taiwans fort und drehen nicht ab. Wir fordern jedes fremde "
                   "Kriegsschiff und Luftfahrzeug auf, sich auf dieser Frequenz zu identifizieren und Abstand von unserer "
                   "Küste und unseren Verbänden zu halten. Wer Waffen gegen Taiwan oder unsere Einheiten einsetzt, wird "
                   "bekämpft.«", "empfangen_von": ["IND", "CHN"], "beleg": "TWN Zug 5, Zeile TWN-DDG-1"},
        {"zug": 5, "zeit": "0439-0442", "von": "TWN", "an": "Kontakt #9 (Notfrequenz)", "art": "Warnruf",
         "inhalt": "Warnruf der abfangenden Mirage: identifizieren und abdrehen", "empfangen_von": ["IND", "CHN"],
         "beleg": "TWN Zug 5, Zeilen TWN-AIR-M2K-CAP/-ALARM"}]})
    rw.append("Meldeweg CHN->IND (alle eigenen Kontakte, Form TL) und die Aeusserungen (Funkspruch Indiens, Antwort "
              "TWN-DDG-1, Warnruf der Mirage) als Daten des Excon unter _excon; sie wirken nicht als Befehl an die "
              "Gegenseite (CLAUDE.md §6). Die Funkpeilung des indischen Rufs deckt sich mit den bestehenden ES-"
              "Kontakten Taiwans auf das indische Geleit (keine neue Ortung).")
    A.append({"id": "WS-T5-plotpruefung-H-1-1", "deltas": d,
              "regel_ref": RGS + "; " + RA + "; SKILL.md » ## RULES-FIDELITY PROTOCOL (BINDING — BEFORE EVERYTHING "
              "ELSE) Punkt 1 (Spielertext ist Absicht, Lesung Z6-ZI-08)",
              "rechenweg": " ".join(rw)})
    return A


def schreiben(neu_antworten):
    p = os.path.join(WORK, "antworten_T5.json")
    alt = jl(p) if os.path.exists(p) else {"zug": 5, "antworten": []}
    ids = {a["id"] for a in alt["antworten"]}
    for a in neu_antworten:
        if a["id"] in ids:
            raise SystemExit(f"Antwort {a['id']} steht schon (Antworten nach fortsetzen nicht aendern)")
        alt["antworten"].append(a)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(alt, f, ensure_ascii=False, indent=1)
    print(f"{len(neu_antworten)} Antworten -> {p} (gesamt {len(alt['antworten'])})")


if __name__ == "__main__":
    ph = sys.argv[1]
    fn = {"plot": plot}.get(ph)
    if fn is None:
        mod = __import__("zi_antworten_T5_" + ph)
        fn = mod.antworten
    schreiben(fn())
