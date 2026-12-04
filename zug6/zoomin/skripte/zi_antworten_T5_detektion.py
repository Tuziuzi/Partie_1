#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Antworten der Spielleitung, Phase detektion, Harpoon-Zug 5 (ZI-2031-01). Aufruf ueber zi_antworten_T5.py detektion.

Lesarten (alle [S], Zug 1-4 fortgeschrieben, Journal Z6-ZI-11):
  ES  Reichweite = groesster Tafelwert des Senders (Spalte Large) × ES-Faktor des Beobachters (−1,0 bei LPI; LPI nur
      LJG-346B, wie Zug 1-4); dazu Sichtlinie (Horizont 1,23 × (√ft + √ft)) wie Zug 1-4 »ES-Reichweite und LOS«;
      Suchradar 90 % je taktischem Zug (Wurf im Journal); getauchtes U-Boot ohne Mast empfaengt nichts.
  Hoehen: Schiffe nach detektion.json » hoehen (Klasse A–G); Luftfahrzeug mit altitude_m; sonst MEDIUM 4750 m
      (Bandmitte), LOW Hubschrauber 150 m (L17), LOW Starrfluegler 1000 m.
  Duct: Verdunstungsduct nur fuer VSmall/Small-Schiffe, U-Boot-Mast, Hubschrauber, LOS hoechstens 70 nm
      (detection.md » 3.) — Paare darueber hinaus nicht erfasst.
  Sicht aus der Luft bei Nacht: keine Tafel (RULES-GAP, OF-HPN-01 Nr. 22) -> keine Sichtung (wie Zug 1-4).
"""
import copy
import math
import os
import re

import zi_antworten_T5 as Z

DET = "references/detection.md"
SCHIFF_M = {"A": 40, "B": 30, "C": 20, "D": 12, "E": 6, "F": 6, "G": 6}
SCHIFF_ZIEL_M = {"A": 50, "B": 35, "C": 25, "D": 15, "E": 6, "F": 6, "G": 6}
FAKTOR = {1: 1.1, 2: 1.2, 3: 1.3, 4: 1.4, 5: 1.5, 6: 1.6}
LPI = {"LJG-346B"}
KA31_M = 1083.3333 + 400.0          # _excon.hoehe_m 0439 + Steigrate 400 m je Zug (Z6-ZI-07 B b)
HELI_M = 150.0


def ws(wid):
    d = Z.jl(os.path.join(Z.WORK, "worksheets_T5.json"))
    return next(w for w in d["worksheets"] if w["id"] == wid)


AS = Z.jl(os.path.join(Z.WORK, "arbeitsstand_T5.json"))
AU = {u["id"]: u for b in ("red", "blue") for u in AS[b]["units"]}


def gen_int(g):
    if isinstance(g, (int, float)):
        return int(g)
    m = re.findall(r"\d+", str(g))
    return int(m[-1]) if m else None


def hoehe(uid, rolle):
    """rolle: 'sensor' (Antenne/Empfaenger) oder 'ziel'. -> Meter oder None (kein Empfang/kein Ziel)."""
    u = AU[uid]
    art = (u.get("einheitendaten") or {}).get("art")
    if uid == "IND-AEW-KA31-1":
        return KA31_M
    if art == "luftfahrzeug" or u.get("type") in ("AIR", "HELO"):
        if u.get("altitude_m") is not None:
            return float(u["altitude_m"])
        band = str(u.get("altitude") or "").upper()
        if band == "MEDIUM":
            return 4750.0
        if band == "LOW":
            return HELI_M if u.get("type") == "HELO" else 1000.0
        return 4750.0
    if str(u.get("depth") or "SURFACE").upper() not in ("SURFACE", ""):
        return None                                   # getaucht ohne Mast
    g = u.get("size_class")
    return float((SCHIFF_M if rolle == "sensor" else SCHIFF_ZIEL_M).get(g, 30))


def horizont(h1, h2):
    return 1.23 * (math.sqrt(h1 * 3.28084) + math.sqrt(h2 * 3.28084))


def radar_von(uid, name):
    for r in (AU[uid].get("sensors") or {}).get("radars") or []:
        if r["name"] == name:
            return r
    return None


def es_option(o, ziel):
    em = re.match(r"ES \((.*)\)$", o["sensor"]).group(1)
    r = radar_von(ziel, em)
    beob = o["beob"]
    h_b, h_z = hoehe(beob, "sensor"), hoehe(ziel, "sensor")
    if h_b is None:
        return False, f"{beob}: getaucht ohne Mast, kein ES-Empfang"
    gen = gen_int(((AU[beob].get("sensors") or {}).get("es") or {}).get("gen"))
    f = FAKTOR.get(gen)
    if r is None or f is None:
        return False, f"{beob}->{em}: Daten fehlen"
    large = max(v for v in r["range_nmi"].values() if isinstance(v, (int, float)))
    fak = f - (1.0 if em in LPI else 0.0)
    rw = large * fak
    los = horizont(h_b, h_z)
    ok_r, ok_l, ok_w = o["dist_nmi"] <= rw, o["dist_nmi"] <= los, o.get("wurf") is not None and o["wurf"] <= 90
    erg = ok_r and ok_l and ok_w
    return erg, (f"{beob} ES Gen {gen} -> {em}: {Z.r(o['dist_nmi'], 1)} nm; Reichweite {large}×{Z.r(fak, 2)}="
                 f"{Z.r(rw, 1)}{' (LPI)' if em in LPI else ''}; LOS {Z.r(los, 1)}; Wurf {o.get('wurf')} (<=90) "
                 f"-> {'ERFASST' if erg else 'nein'}")


def radar_option(o, ziel):
    beob = o["beob"]
    if o["sensor"].startswith("Sicht"):
        return False, f"{beob} Sicht: Nacht aus der Luft ohne Tafel (RULES-GAP) -> keine Sichtung"
    h_b, h_z = hoehe(beob, "sensor"), hoehe(ziel, "ziel")
    if h_b is None or h_z is None:
        return False, f"{beob}: kein Radar-Sensor/-Ziel (getaucht)"
    los = horizont(h_b, h_z)
    best = []
    for r in o.get("radare") or []:
        rng = r.get("reichweite_nmi") or [r.get("eff_min"), r.get("eff_max")]
        hi = max(x for x in rng if x is not None)
        best.append((r["radar"], hi))
    if not best:
        return False, f"{beob}: kein Radarwert"
    name, rng = max(best, key=lambda x: x[1])
    # Luftziel ab LOW ohne Clutterabzug (Clutter nur VLow/SSkim); Ueberwasserziel jenseits Horizont ohnehin nein
    duct_ok = False
    erg = o["dist_nmi"] <= rng and (o["dist_nmi"] <= los or duct_ok)
    return erg, (f"{beob} Radar {name}: {Z.r(o['dist_nmi'], 1)} nm; Reichweite {rng}; LOS {Z.r(los, 1)} "
                 f"(Hoehen {Z.r(h_b)}/{Z.r(h_z)} m; Verdunstungsduct nicht nutzbar fuer diese Groessen bzw. >70 nm) "
                 f"-> {'ERFASST' if erg else 'nein'}")


def blk_von(pfad):
    return pfad.split(".")[0]


def peil(a, b):
    pa, pb = AU[a]["position_nmi"], AU[b]["position_nmi"]
    return Z.r(Z.kurs(pa, pb), 1), Z.r(Z.dist(pa, pb), 3)


def faelle_entscheiden(wid, neu_start):
    """-> (deltas, rechenweg, wurf_beleg, naechste neue Nummer)."""
    w = ws(wid)
    d, rw, wb = [], [], []
    nr = neu_start
    for f in w["entwurf"]["faelle"]:
        blk, ziel = f["fall"].split(":", 1)
        ok_beob, sens, zeilen = [], [], []
        for o in f["optionen"]:
            if o["mechanik"] == "DET-11":
                e, t = es_option(o, ziel)
                s = o["sensor"]
            else:
                e, t = radar_option(o, ziel)
                s = o["sensor"]
            zeilen.append(t)
            if e:
                ok_beob.append(o["beob"])
                sens.append(s)
        wb += f.get("wurf_beleg") or []
        if not ok_beob:
            rw.append(f"{f['fall']} ({f.get('kontakt')}): NICHT ERFASST — " + "; ".join(zeilen))
            continue
        ob = sorted(set(ok_beob))
        sensor = " + ".join(sorted(set(sens)))
        sensoren = sorted({"es" if s.startswith("ES") else "radar" for s in sens})
        pg, en = peil(ob[0], ziel)
        dl = copy.deepcopy(f["deltas_wenn_erfasst"])
        if dl and dl[0]["pfad"].endswith(".-"):            # neuer Kontakt: Nummer in Reihenfolge, Beobachter echt
            c = dl[0]["neu"]
            c["kontakt"] = f"#{nr}"
            nr += 1
            c["erfasst_von"] = ob
            c["sensor"] = sensor
            c["sensoren"] = sensoren
            c["peilung_deg"], c["entfernung_nmi"], c["bezug"] = pg, en, ob[0]
            seiten = sorted({AU[x].get("seite") for x in ob})
            if len(seiten) == 1:
                c["seite"] = seiten[0]
            em = sorted({re.match(r"ES \((.*)\)$", s).group(1) for s in sens if s.startswith("ES")})
            if em:
                c["emitter"] = em
            d += dl
            rw.append(f"{f['fall']} -> neuer Kontakt {c['kontakt']} ERFASST von {ob}: " + "; ".join(zeilen))
        else:
            # bestehender Kontakt: was der Lauf in diesem Zug schon fest gebucht hat (nicht offene Sensoren), bleibt;
            # entfernt werden nur die Bestandteile offener Optionen, die NICHT erfasst haben (auch Sonar aus DET-37-4)
            offen_txt = {o["sensor"] for o in f["optionen"]}
            ok_txt = set(sens)
            idx = int(dl[0]["pfad"].split(".")[2])
            alt_c = AS[blk_von(dl[0]["pfad"])]["contacts"][idx]
            draft_sensor = next(x["neu"] for x in dl if x["pfad"].endswith(".sensor"))
            teile = [t for t in draft_sensor.split(" + ")
                     if (t not in offen_txt or t in ok_txt) and not t.startswith("Sonar passiv ?")]
            sensor_m = " + ".join(teile)
            sensoren_m = sorted({"es" if t.startswith("ES") else ("sonar_passiv" if t.startswith("Sonar") else "radar")
                                 for t in teile})
            draft_bezug = next(x["neu"] for x in dl if x["pfad"].endswith(".bezug"))
            fest = set(alt_c.get("erfasst_von") or []) if alt_c.get("zug") == 5 else set()
            behalten = draft_bezug in ok_beob or draft_bezug in fest
            for x in dl:
                p = x["pfad"]
                if p.endswith(".sensor"):
                    x["neu"] = sensor_m
                elif p.endswith(".sensoren"):
                    x["neu"] = sensoren_m
                elif not behalten and p.endswith(".peilung_deg"):
                    x["neu"] = pg
                elif not behalten and p.endswith(".entfernung_nmi"):
                    x["neu"] = en
                elif not behalten and p.endswith(".bezug"):
                    x["neu"] = ob[0]
            ev = sorted(fest | set(ob))
            dl.append({"pfad": dl[0]["pfad"].rsplit(".", 1)[0] + ".erfasst_von", "neu": ev})
            d += dl
            rw.append(f"{f['fall']} ({f.get('kontakt')}) ERFASST von {ob}: " + "; ".join(zeilen))
    return d, rw, sorted(set(wb)), nr


def antworten():
    A = []
    # neue rote Kontakte beginnen hinter dem hoechsten vorhandenen (#13 im Arbeitsstand)
    rot_max = max(int(c["kontakt"][1:]) for c in AS["red"]["contacts"])
    blau_max = max(int(c["kontakt"][1:]) for c in AS["blue"]["contacts"])
    nr_rot = rot_max + 1
    kopf = ("Lesarten [S] (Zug 1-4 fortgeschrieben, Z6-ZI-11): ES = groesster Tafelwert × ES-Faktor (LPI −1,0 nur "
            "LJG-346B) UND Sichtlinie 1,23×(√ft+√ft), Suchradar 90 %; Hoehen Schiff nach Klasse (detektion.json), "
            "Lfz altitude_m sonst MEDIUM 4750 m / LOW Hubschrauber 150 m (L17) / LOW Starrfluegler 1000 m; Ka-31 "
            f"{Z.r(KA31_M)} m (0439 1083 m + 400 m Steigflug); Verdunstungsduct nur VSmall/Small-Schiffe, U-Boot-Mast, "
            "Hubschrauber bis 70 nm; Luftziel ab LOW ohne Clutterabzug (nur VLow/SSkim); Sicht aus der Luft bei Nacht "
            "ohne Tafel -> keine Sichtung. ")
    extra = [{"pfad": "red.units.IND-AEW-KA31-1.altitude_m", "neu": round(KA31_M, 1)}]
    for h in ("TWN-HEL-S70-DDG1", "TWN-HEL-S70-FFG1", "TWN-HEL-S70-FF1", "TWN-HEL-AH64-VERL"):
        extra.append({"pfad": f"blue.units.{h}.altitude_m", "neu": HELI_M})
    for wid, regel in (("WS-T5-detektion-DET-37-1", f"{DET} » ## 1. Radar Detection; {DET} » ## 3. Radar Ducting; "
                                                   f"{DET} » ## 9. Visual Detection; {DET} » ## 4. Electronic Support (ES)"),
                       ("WS-T5-detektion-DET-37-2", f"{DET} » ## 1. Radar Detection; {DET} » ## 2. Radar Clutter; "
                                                   f"{DET} » ## 3. Radar Ducting"),
                       ("WS-T5-detektion-DET-37-3", f"{DET} » ## 4. Electronic Support (ES); {DET} » ## 1. Radar "
                                                   "Detection (Radar Line of Sight)")):
        d, rw, wb, nr_rot = faelle_entscheiden(wid, nr_rot)
        if wid.endswith("37-1"):
            d = extra + d
        A.append({"id": wid, "deltas": d, "regel_ref": regel + "; SKILL.md » ## 5. DETECTION SUMMARY",
                  "rechenweg": kopf + " | ".join(rw), "wurf_beleg": wb})

    # ---- DET-37-4 Sonar: alle Wuerfe ueber der hoechsten Chance (unbekannte Frequenz senkt nur)
    w = ws("WS-T5-detektion-DET-37-4")
    rw, wb = [], []
    for f in w["entwurf"]["faelle"]:
        for o in f["optionen"]:
            wb.append(o["journal_id"])
            assert o["wurf"] > o["chance_max"], o
            rw.append(f"{o['beob']}->{f['fall'].split(':')[1]} Chance {o['chance_max']} % (ohne die unbekannten "
                      f"Abzuege Biologie/Flachwasser, die nur senken), Wurf {o['wurf']} -> nein")
    A.append({"id": w["id"], "deltas": [],
              "regel_ref": f"{DET} » ### 5.2 Passive Sonar Modifiers; {DET} » ### 5.3 Sonar Detection Procedure",
              "rechenweg": "Kein Fall haengt an der Variante: " + "; ".join(rw), "wurf_beleg": sorted(set(wb))})

    # ---- DET-37-5 Klassifikation: nur nach Zielart (Luft/Oberflaeche), keine Typkennung
    w = ws("WS-T5-detektion-DET-37-5")
    d = []
    for f in w["entwurf"]["faelle"]:
        d += f["deltas_entwurf"]
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": f"{DET} » ## 10. Contact Classification (Sonar); {DET} » ## 4. Electronic Support (ES) "
                           "(Typkennung nur ueber ES)",
              "rechenweg": "Keine Regel fuer Klassifikation ohne Sonar (OF-HPN-01 Nr. 23): Radarkontakte nur nach "
                           "Zielart (LUFT/OBERFLAECHE, aus Hoehe bzw. Fahrt), keine Klasse, kein Typ, keine Kennung "
                           "»Landungsverband« (Lesart wie Zug 1-4: Typ nur ueber ES-Sender)."})

    # ---- DET-37-6 DATEN + PV-1 (Landsender)
    w = ws("WS-T5-detektion-DET-37-6")
    d, rw = [], [Z.PV1]
    mig = AU["IND-AIR-MIG29K-ABF"]
    for c in AS["red"]["contacts"]:
        g = c.get("gm_ref", "")
        if g.startswith("TWN-TK3-") and c.get("seite") == "IND":
            lz = next(l for l in AS["master_plot"]["landziele"] if l["id"] == g)
            rad = lz["_excon"]["werte"]["radar"]
            h_s = 250.0 if g == "TWN-TK3-A" else 60.0
            dist = Z.dist(mig["position_nmi"], lz["position_nmi"])
            los = horizont(hoehe("IND-AIR-MIG29K-ABF", "sensor"), h_s)
            rr = rad["range"] * FAKTOR[2]
            assert lz.get("radar_on") and dist <= rr and dist <= los
            pg = Z.r(Z.kurs(mig["position_nmi"], lz["position_nmi"]), 0)
            i = AS["red"]["contacts"].index(c)
            d += [{"pfad": f"red.contacts.{i}.zug", "neu": 5}, {"pfad": f"red.contacts.{i}.zeit", "neu": "0442"},
                  {"pfad": f"red.contacts.{i}.peilung_deg", "neu": pg},
                  {"pfad": f"red.contacts.{i}.peilungen", "neu": [
                      {"von": "IND-AIR-MIG29K-ABF", "peilung_deg": pg, "genauigkeit_deg": 15.0}]},
                  {"pfad": f"red.contacts.{i}.track_turns", "neu": int(c.get("track_turns") or 0) + 1}]
            rw.append(f"{c['kontakt']} {g}: Paar MiG-29K (ES Gen 2) -> Chang Shan gehalten (Sender an; {Z.r(dist, 1)} nm "
                      f"<= {Z.r(rr, 1)} = 108×1,2 und LOS {Z.r(los, 1)} mit Antenne {h_s:g} m), Peilung {pg}°, kein Wurf.")
    rw.append("Neue Beobachter-Sender-Paare auf TK-III-Radare: keines in Sichtlinie (CHN-/IND-Schiffe Horizont <= 47 nm "
              "zu Linkou, KJ-500 112 nm < 121 nm Abstand) -> kein Nachwurf DET-12 in diesem Zug. Hsiung-Feng-Radare aus.")
    rw.append("DATEN: CHN-LHD-1, CHN-LPD-1, IND-CV-1 ohne Rumpfsonar in den Daten; CHN-LST-GRP ohne ES und Sonar, "
              "CHN-RORO-GRP (zivile Faehren [S]) ohne Radar/ES/Sonar -> keine Erfassung durch diese Sensoren "
              "(quittiert, Nachtrag im Setup bleibt offen).")
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": f"{DET} » ## 4. Electronic Support (ES); references/game-state.md » ## 2. Unit Object "
                           "Schema; PV-1 (Praezedenz des Gastgebers, Z6-ZI-10)",
              "rechenweg": " ".join(rw)})

    # ---- FCT-14-1: nur Daten der Einheitenkarte; ohne Kartenwert bleibt die Loesung offen
    w = ws("WS-T5-detektion-FCT-14-1")
    d, rw = [], []
    for x in w["entwurf"]["daten"]:
        if x["datum"] == "cs_gen" and x.get("einheit") == "CHN-AEW-KJ500-1":
            d += x["optionen"]["Gen 4"]["deltas"]
            rw.append("CHN-AEW-KJ500-1: Karte »Gen 4 Semi-Automatic combat system« (vault, chinas_navy B-14) -> Gen 4.")
        elif x["datum"] == "zig":
            d += x["optionen"]["Zig"]["deltas"]
            rw.append(f"Zig {x.get('ziel')}: im Vorzug am Boden, Start in Zug 5 = Fahrtaenderung >= 5 kts -> Zig (−2).")
        else:
            rw.append(f"{x.get('einheit')}: CS-Gen nicht auf der Karte (vault ohne Angabe, Migration L14/offen) -> keine "
                      "Option gewaehlt, Loesungen bleiben offen (Befund; vor einem Feuer nachzutragen, Tischfrage).")
    A.append({"id": w["id"], "deltas": d,
              "regel_ref": "references/fire-control.md » ## 3. RF Fire Control Solutions; references/fire-control.md "
                           "» ## 2. FC Solution Qualities; references/game-state.md » ## 2. Unit Object Schema",
              "rechenweg": " ".join(rw)})

    # ---- H-1-1 ZUG-04
    w = ws("WS-T5-detektion-H-1-1")
    A.append({"id": w["id"], "deltas": [],
              "regel_ref": "SKILL.md » ### 3.3 Transitioning",
              "rechenweg": "ZUG-04: Kampfhandlung nicht abgeklungen (Abfang von #9 durch zwei Mirage-Rotten mit Radar, "
                           "Warnruf, Radarkontakte auf Landungsgruppe und Traeger) -> weiter taktische Zuege (3 min)."})
    return A
