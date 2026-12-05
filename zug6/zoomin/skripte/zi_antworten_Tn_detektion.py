#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Antworten der Spielleitung, Phase detektion, Harpoon-Zuege ab 6 (ZI-2031-01). Aufruf: zi_antworten_Tn.py <n> detektion.

Lesarten [S] wie Zug 5 (Z6-ZI-11, zi_antworten_T5_detektion.py), unveraendert fortgeschrieben:
  ES  Reichweite = groesster Tafelwert des Senders × ES-Faktor des Beobachters (−1,0 bei LPI; LPI nur LJG-346B) UND
      Sichtlinie 1,23 × (√ft + √ft); Suchradar 90 % je taktischem Zug (Wurf im Journal); getaucht ohne Mast kein Empfang.
  Hoehen: Schiff nach Klasse; Luftfahrzeug altitude_m, sonst MEDIUM 4750 m / LOW Hubschrauber 150 m / LOW Starrfluegler
      1000 m; gelandet 0 m.
  Duct nur VSmall/Small-Schiffe, U-Boot-Mast, Hubschrauber bis 70 nm. Sicht aus der Luft bei Nacht: keine Tafel.
  PV-1 (Z6-ZI-10) fuer Landsender (TK III): gehaltene Paare fortgeschrieben, neue Paare per Nachwurf DET-12 (1W100 <= 90),
      vor der Antwort ueber resolve_turn.py nachwurf geworfen (Beleg im Journal).
"""
import copy
import json
import os
import re
import subprocess
import sys

import zi_antworten_Tn as Z
import zi_geo as G

DET = "references/detection.md"
SCHIFF_M = {"A": 40, "B": 30, "C": 20, "D": 12, "E": 6, "F": 6, "G": 6}
SCHIFF_ZIEL_M = {"A": 50, "B": 35, "C": 25, "D": 15, "E": 6, "F": 6, "G": 6}
FAKTOR = {1: 1.1, 2: 1.2, 3: 1.3, 4: 1.4, 5: 1.5, 6: 1.6}
LPI = {"LJG-346B"}
HELI_M = 150.0
TDL_GESETZT = set()
AU = Z.AU
AS = Z.AS
BUNDLE = "/root/.claude/skills/synced/2c0e114f-f980-4879-be59-84347099c9f5_db129feb-ec7e-452e-ac0f-412f398c1773"
RT = os.path.join(BUNDLE, "harpoon5-game-master", "scripts", "resolve_turn.py")


def gen_int(g):
    if isinstance(g, (int, float)):
        return int(g)
    m = re.findall(r"\d+", str(g))
    return int(m[-1]) if m else None


def hoehe(uid, rolle):
    u = AU[uid]
    art = (u.get("einheitendaten") or {}).get("art")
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
        return None
    return float((SCHIFF_M if rolle == "sensor" else SCHIFF_ZIEL_M).get(u.get("size_class"), 30))


def horizont(h1, h2):
    return 1.23 * ((max(h1, 0) * 3.28084) ** 0.5 + (max(h2, 0) * 3.28084) ** 0.5)


def radar_von(uid, name):
    for rr in (AU[uid].get("sensors") or {}).get("radars") or []:
        if rr["name"] == name:
            return rr
    return None


def es_option(o, ziel):
    em = re.match(r"ES \((.*)\)$", o["sensor"]).group(1)
    rr = radar_von(ziel, em)
    beob = o["beob"]
    h_b, h_z = hoehe(beob, "sensor"), hoehe(ziel, "sensor")
    if h_b is None:
        return False, f"{beob}: getaucht ohne Mast, kein ES-Empfang"
    gen = gen_int(((AU[beob].get("sensors") or {}).get("es") or {}).get("gen"))
    f = FAKTOR.get(gen)
    if rr is None or f is None:
        return False, f"{beob}->{em}: Daten fehlen"
    large = max(v for v in rr["range_nmi"].values() if isinstance(v, (int, float)))
    fak = f - (1.0 if em in LPI else 0.0)
    rw = large * fak
    los = horizont(h_b, h_z if h_z is not None else 0)
    ok_r, ok_l, ok_w = o["dist_nmi"] <= rw, o["dist_nmi"] <= los, o.get("wurf") is not None and o["wurf"] <= 90
    erg = ok_r and ok_l and ok_w
    return erg, (f"{beob} ES Gen {gen} -> {em}: {Z.r(o['dist_nmi'], 1)} nm; Reichweite {large}×{Z.r(fak, 2)}="
                 f"{Z.r(rw, 1)}{' (LPI)' if em in LPI else ''}; LOS {Z.r(los, 1)}; Wurf {o.get('wurf')} (<=90) "
                 f"-> {'ERFASST' if erg else 'nein'}")


def radar_option(o, ziel):
    beob = o["beob"]
    if str(o["sensor"]).startswith("Sicht"):
        return False, f"{beob} Sicht: Nacht aus der Luft ohne Tafel (RULES-GAP) -> keine Sichtung"
    h_b, h_z = hoehe(beob, "sensor"), hoehe(ziel, "ziel")
    if h_b is None or h_z is None:
        return False, f"{beob}: kein Radar-Sensor/-Ziel (getaucht)"
    los = horizont(h_b, h_z)
    best = []
    for rr in o.get("radare") or []:
        rng = rr.get("reichweite_nmi") or [rr.get("eff_min"), rr.get("eff_max")]
        hi = max(x for x in rng if x is not None)
        best.append((rr["radar"], hi))
    if not best:
        return False, f"{beob}: kein Radarwert"
    name, rng = max(best, key=lambda x: x[1])
    erg = o["dist_nmi"] <= rng and o["dist_nmi"] <= los
    return erg, (f"{beob} Radar {name}: {Z.r(o['dist_nmi'], 1)} nm; Reichweite {rng}; LOS {Z.r(los, 1)} "
                 f"(Hoehen {Z.r(h_b)}/{Z.r(h_z)} m; Duct nicht nutzbar fuer diese Groessen bzw. >70 nm) "
                 f"-> {'ERFASST' if erg else 'nein'}")


def peil(a, b):
    pa, pb = AU[a]["position_nmi"], AU[b]["position_nmi"]
    return Z.r(G.kurs(pa, pb), 1), Z.r(G.dist(pa, pb), 3)


NR = {}


def naechste_nr(blk):
    if blk not in NR:
        NR[blk] = max([int(c["kontakt"][1:]) for c in AS[blk]["contacts"]] + [0]) + 1
    n = NR[blk]
    NR[blk] += 1
    return n


def faelle_entscheiden(w):
    d, rw, wb = [], [], []
    for f in w["entwurf"]["faelle"]:
        blk, ziel = f["fall"].split(":", 1)
        ok_beob, sens, zeilen = [], [], []
        for o in f["optionen"]:
            if o.get("mechanik") == "DET-11":
                e, t = es_option(o, ziel)
            else:
                e, t = radar_option(o, ziel)
            zeilen.append(t)
            if e:
                ok_beob.append(o["beob"])
                sens.append(o["sensor"])
        wb += f.get("wurf_beleg") or []
        if not ok_beob:
            rw.append(f"{f['fall']} ({f.get('kontakt')}): NICHT ERFASST — " + "; ".join(zeilen))
            continue
        ob = sorted(set(ok_beob))
        sensor = " + ".join(sorted(set(sens)))
        sensoren = sorted({"es" if s.startswith("ES") else "radar" for s in sens})
        pg, en = peil(ob[0], ziel)
        dl = copy.deepcopy(f["deltas_wenn_erfasst"])
        if dl and dl[0]["pfad"].endswith(".-"):
            c = dl[0]["neu"]
            c["kontakt"] = f"#{naechste_nr(dl[0]['pfad'].split('.')[0])}"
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
            offen_txt = {o["sensor"] for o in f["optionen"]}
            ok_txt = set(sens)
            seg = dl[0]["pfad"].split(".")
            blkp, idx = seg[0], seg[2]
            alt_c = next((c for i, c in enumerate(AS[blkp]["contacts"]) if str(i) == idx or c["kontakt"] == idx), {})
            draft_sensor = next((x["neu"] for x in dl if x["pfad"].endswith(".sensor")), "")
            teile = [t for t in draft_sensor.split(" + ")
                     if (t not in offen_txt or t in ok_txt) and not t.startswith("Sonar passiv ?")]
            sensor_m = " + ".join(teile)
            sensoren_m = sorted({"es" if t.startswith("ES") else ("sonar_passiv" if t.startswith("Sonar") else "radar")
                                 for t in teile})
            draft_bezug = next((x["neu"] for x in dl if x["pfad"].endswith(".bezug")), None)
            fest = set(alt_c.get("erfasst_von") or []) if alt_c.get("zug") == Z.N else set()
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
            dl.append({"pfad": dl[0]["pfad"].rsplit(".", 1)[0] + ".erfasst_von", "neu": sorted(fest | set(ob))})
            d += dl
            rw.append(f"{f['fall']} ({f.get('kontakt')}) ERFASST von {ob}: " + "; ".join(zeilen))
    return d, rw, sorted(set(wb))


KOPF = ("Lesarten [S] (Zug 1-5 fortgeschrieben, Z6-ZI-11): ES = groesster Tafelwert × ES-Faktor (LPI −1,0 nur LJG-346B) "
        "UND Sichtlinie 1,23×(√ft+√ft), Suchradar 90 %; Hoehen Schiff nach Klasse, Lfz altitude_m sonst MEDIUM 4750 m / "
        "LOW Hubschrauber 150 m / LOW Starrfluegler 1000 m, gelandet 0 m; Duct nur VSmall/Small-Schiffe, U-Boot-Mast, "
        "Hubschrauber bis 70 nm; Luftziel ab LOW ohne Clutterabzug; Sicht aus der Luft bei Nacht ohne Tafel. ")


def nachwurf(wid, nid, zweck):
    """PV-1 Ersterfassung: 1W100 per resolve_turn.py nachwurf (Journal T<n>-NW-<id>), -> (journal_id, wurf)."""
    jp = os.path.join(Z.WORK, f"journal_T{Z.N}.jsonl")
    jid = f"T{Z.N}-NW-{nid}"
    for l in open(jp, encoding="utf-8"):
        e = json.loads(l)
        if e.get("id") == jid:
            return jid, int(e["rueckgabe"])
    rc = subprocess.run([sys.executable, RT, "nachwurf", "--zug", str(Z.N), "--id", nid, "--mechanik", "DET-12",
                         "--funktion", "roll_d100", "--zweck", zweck, "--regel-ref",
                         f"{DET} » ## 4. Electronic Support (ES); PV-1 (Z6-ZI-10)", "--worksheet", wid,
                         os.path.join(Z.HPN, "hpn_gamestate.json")], capture_output=True, text=True, cwd=Z.HPN)
    if rc.returncode != 0:
        raise SystemExit(rc.stdout + rc.stderr)
    for l in open(jp, encoding="utf-8"):
        e = json.loads(l)
        if e.get("id") == jid:
            return jid, int(e["rueckgabe"])
    raise SystemExit("Nachwurf nicht im Journal: " + jid)


def pv1(wid):
    """Landsender TK III (PV-1): gehaltene Paare fortschreiben, neue Paare per Nachwurf. -> (deltas, rw, beleg)."""
    d, rw, wb = [], [], []
    rw.append("PV-1 (Praezedenz des Gastgebers, Z6-ZI-10): Sender einer Landstellung wird von ES wie ein Schiffsradar "
              "erfasst; Ersterfassung je Beobachter-Sender-Paar 1W100 <= 90 je taktischem Zug per Nachwurf DET-12, danach "
              "gehalten, solange Sender an und in Reichweite/LOS; Reichweite = [S]-Erfassungsradar × ES-Gen-Faktor; "
              "Antenne Linkou 250 m, sonst 60 m.")
    neu_c = []
    for lzid in ("TWN-TK3-A", "TWN-TK3-B", "TWN-TK3-C", "TWN-TK3-D"):
        lz = Z.LZ[lzid]
        if not lz.get("radar_on", True):
            continue
        rad = lz["_excon"]["werte"]["radar"]
        h_s = 250.0 if lzid == "TWN-TK3-A" else 60.0
        for beob, u in AU.items():
            if u["side"] != "RED" or (u.get("_excon") or {}).get("am_boden"):
                continue
            g = gen_int(((u.get("sensors") or {}).get("es") or {}).get("gen"))
            hb = hoehe(beob, "sensor")
            if not g or hb is None:
                continue
            dist = G.dist(u["position_nmi"], lz["position_nmi"])
            rr = rad["range"] * FAKTOR[g]
            los = horizont(hb, h_s)
            if dist > rr or dist > los:
                continue
            ci = next((i for i, c in enumerate(AS["red"]["contacts"]) if c.get("gm_ref") == lzid
                       and c.get("seite") == u.get("seite")), None)
            gehalten = ci is not None and beob in [p.get("von") for p in AS["red"]["contacts"][ci].get("peilungen") or []]
            pg = Z.r(G.kurs(u["position_nmi"], lz["position_nmi"]), 0)
            if not gehalten:
                jid, wv = nachwurf(wid, f"pv1-{beob}-{lzid}", f"{u.get('seite')}/T{Z.N}/PV-1 Ersterfassung {beob}->{lzid}")
                wb.append(jid)
                if wv > 90:
                    rw.append(f"{beob} -> {lzid}: neues Paar, {Z.r(dist, 1)} nm <= {Z.r(rr, 1)} und LOS {Z.r(los, 1)}; "
                              f"Nachwurf {jid} = {wv} > 90 -> nicht erfasst.")
                    continue
                rw.append(f"{beob} -> {lzid}: neues Paar, {Z.r(dist, 1)} nm <= {Z.r(rr, 1)} ({rad['range']}×{FAKTOR[g]}) "
                          f"und LOS {Z.r(los, 1)} (Antenne {h_s:g} m); Nachwurf {jid} = {wv} <= 90 -> ERFASST, Peilung {pg}°.")
            else:
                rw.append(f"{beob} -> {lzid}: gehalten (Sender an, {Z.r(dist, 1)} nm <= {Z.r(rr, 1)}, LOS {Z.r(los, 1)}), "
                          f"Peilung {pg}°, kein Wurf.")
            if ci is not None:
                c = AS["red"]["contacts"][ci]
                peil = [p for p in (c.get("peilungen") or []) if p.get("von") != beob] + [
                    {"von": beob, "peilung_deg": pg, "genauigkeit_deg": 15.0}]
                d += [{"pfad": f"red.contacts.{ci}.zug", "neu": Z.N}, {"pfad": f"red.contacts.{ci}.zeit", "neu": Z.hhmm(Z.ZUG_ENDE_S)},
                      {"pfad": f"red.contacts.{ci}.peilung_deg", "neu": pg},
                      {"pfad": f"red.contacts.{ci}.peilungen", "neu": peil},
                      {"pfad": f"red.contacts.{ci}.track_turns", "neu": int(c.get("track_turns") or 0) + 1}]
                AS["red"]["contacts"][ci]["peilungen"] = peil
            else:
                nn = next((x for x in neu_c if x["gm_ref"] == lzid and x["seite"] == u.get("seite")), None)
                if nn:
                    nn["peilungen"].append({"von": beob, "peilung_deg": pg, "genauigkeit_deg": 15.0})
                    nn["erfasst_von"].append(beob)
                    continue
                nn = {"kontakt": f"#{naechste_nr('red')}", "seite": u.get("seite"), "gm_ref": lzid, "zug": Z.N,
                      "zeit": Z.hhmm(Z.ZUG_ENDE_S), "sensor": f"ES ({rad.get('name', 'Erfassungsradar TK III [S]')})",
                      "sensoren": ["es"], "klassifikation": "LAND", "erfasst_von": [beob], "bezug": beob,
                      "peilung_deg": pg, "peilungen": [{"von": beob, "peilung_deg": pg, "genauigkeit_deg": 15.0}],
                      "track_turns": 0, "erstkontakt": Z.hhmm(Z.ZUG_ENDE_S), "fc_loesung": None,
                      "bericht": f"Radarsender (Landstellung) Peilung {pg}° ±15° von {beob}"}
                neu_c.append(nn)
    for nn in neu_c:
        d.append({"pfad": "red.contacts.-", "neu": nn})
    return d, rw, wb


MULT = {-10: 0.05, -8: 0.10, -6: 0.15, -4: 0.20, -3: 0.25, -2: 0.30, -1: 0.40, 0: 1.00, 1: 1.25, 2: 1.50, 3: 2.00,
        4: 2.50, 6: 4.00, 8: 6.00, 10: 9.00}


def mult_ob(m):
    """Obergrenze des Reichweitenfaktors (detection.md » 5.3; fehlende Zeile -> naechsthoehere Zeile)."""
    if m > 10:
        return 9.0 + (m - 10)
    return MULT[min(k for k in MULT if k >= m)]


def sonar_obergrenze(o):
    """Obergrenze der Chance, wenn die offenen Frequenzabzuege mindestens −2 betragen (Biologie LIGHT + Flachwasser)."""
    if not all(x.startswith("Frequenz fehlt") for x in o.get("unbekannt") or []):
        return 999.0
    m = o["mod_max"]
    pen = 2
    if "Hai Kun" in o.get("sensor", "") and ("Entfernungsmessung" in o["sensor"] or "Flanke" in o["sensor"]):
        pen = 4          # Lesart S-HK (Z6-ZI-14): LMF = gemeinsames Band der Vault-Flanken-/Entfernungsanlagen
                         # SQG-204, SQG-204A/B (LMF-MF) und SQG-207 (LF-LMF): Biologie LIGHT −1 + Flachwasser −3
    return min(90.0, o["chance_max"] * mult_ob(m - pen) / MULT.get(m, mult_ob(m)))


def zig_text():
    """Zig des Vorzugs: Kurs >= 20° oder Fahrt >= 5 kn im Vorzug (fire-control.md » 2.)."""
    vor = Z.jl(os.path.join(Z.WORK, "saves", f"hpn_gamestate_T{Z.N - 1}_vor.json"))
    nach = Z.jl(os.path.join(Z.WORK, "saves", f"hpn_gamestate_T{Z.N - 1}_nach.json"))
    V = {u["id"]: u for b in ("red", "blue") for u in vor[b]["units"]}
    Nn = {u["id"]: u for b in ("red", "blue") for u in nach[b]["units"]}
    return V, Nn


_SEAD = {}


def antworten():
    A = []
    for w in Z.ws_typ(praefix=f"WS-T{Z.N}-detektion-"):
        typ = w["typ"]
        if w["id"].startswith(f"WS-T{Z.N}-detektion-DET-37") and ("DET-06" in typ or "DET-01" in typ or "DET-11" in typ
                                                                  or "DET-03" in typ or "DET-05" in typ):
            d, rw, wb = faelle_entscheiden(w)
            A.append({"id": w["id"], "deltas": d,
                      "regel_ref": f"{DET} » ## 1. Radar Detection; {DET} » ## 3. Radar Ducting; {DET} » ## 4. Electronic "
                                   f"Support (ES); {DET} » ## 9. Visual Detection; SKILL.md » ## 5. DETECTION SUMMARY",
                      "rechenweg": KOPF + " | ".join(rw), "wurf_beleg": wb})
        elif "DET-33" in typ:
            rw = []
            for f in w["entwurf"]["faelle"]:
                for o in f["optionen"]:
                    if "Nacht" not in str(o.get("grund")):
                        raise SystemExit(f"Sichtfall ohne Nachtgrund: {f['fall']} {o}")
                    rw.append(f"{o['beob']} Sicht -> {f['ziel']} {Z.r(o['dist_nmi'], 1)} nm: Nacht, Tafel fehlt (OF-HPN-01 "
                              "Nr. 22) -> keine Erfassung durch Sicht (Lesart wie Zug 5-28, Z6-ZI-11/-14)")
            A.append({"id": w["id"], "deltas": [], "regel_ref": f"{DET} » ## 9. Visual Detection",
                      "rechenweg": "; ".join(rw)})
        elif "DET-29" in typ:
            rw, wb = [], []
            for f in w["entwurf"]["faelle"]:
                for o in f["optionen"]:
                    g = gen_int(re.search(r"Gen (\d)", o["sensor"]).group(1))
                    klein = {1: 3, 2: 5, 3: 8, 4: 10, 5: 15}[g]
                    if "Unterschall fehlt" in str(o.get("grund")) and o["dist_nmi"] > klein:
                        rw.append(f"{o['beob']} {o['sensor']} -> {f['ziel']}: {Z.r(o['dist_nmi'], 1)} nm; Luftziel im "
                                  f"Unterschall (Spalte »Supersonic« gilt nicht; RULES-GAP OF-HPN-01 Nr. 20): unter jeder "
                                  f"anderen Spalte (Stealthy, Small/Med) hoechstens {klein} nm -> nein")
                        continue
                    raise SystemExit(f"EO/IR-Fall haengt an der Spalte: {f['fall']} {o}")
            A.append({"id": w["id"], "deltas": [],
                      "regel_ref": f"{DET} » ## 7. EO/IR Sensors (IR Sensor Ranges)",
                      "rechenweg": "; ".join(rw)})
        elif "DET-20" in typ:
            rw, wb, d = [], [], []
            for f in w["entwurf"]["faelle"]:
                for o in f["optionen"]:
                    wb.append(o["journal_id"])
                    if o.get("mechanik") == "DET-02":
                        thr = 50 if any(rr.get("isar") for rr in o.get("radare") or []) else 25
                        hor = max(max(rr.get("horizont_nmi") or [0]) for rr in o.get("radare") or [{}])
                        if o["wurf"] > thr or o["dist_nmi"] > hor:
                            rw.append(f"{o['beob']}->Sehrohr/Mast {f['fall'].split(':')[1]}: {Z.r(o['dist_nmi'], 1)} nm, "
                                      f"Horizont {Z.r(hor, 1)} nm, Wurf {o['wurf']} gegen {thr} % (Sehrohr 25 %, ISAR 50 %) "
                                      "-> nein unter jeder Reichweitenspalte")
                            continue
                        st_max = max(float(rr.get("stealthy") or 0) for rr in o.get("radare") or [{}])
                        if o["dist_nmi"] > st_max:
                            rw.append(f"{o['beob']}->Sehrohr/Mast {f['fall'].split(':')[1]}: {Z.r(o['dist_nmi'], 1)} nm > "
                                      f"Spalte Stealthy {st_max:g} nm; Spalte fuer Sehrohre nicht genannt -> Kriterium K-SR "
                                      "(Z6-ZI-17) [S]: sicher nur in der Spalte Stealthy (OF-HPN-65) -> nein")
                            continue
                        raise SystemExit(f"Sehrohrfall haengt an der Reichweitenspalte: {f['fall']} {o}")
                    if o["wurf"] <= o["chance_max"]:
                        ob = sonar_obergrenze(o)
                        if o["wurf"] <= ob:
                            raise SystemExit(f"Sonarfall haengt an der Variante: {f['fall']} {o}")
                        hk = "Hai Kun" in o.get("sensor", "") and ("Entfernungsmessung" in o["sensor"] or "Flanke" in o["sensor"])
                        rw.append(f"{o['beob']}->{f['fall'].split(':')[1]}: Chance ohne die offenen Abzuege "
                                  f"{o['chance_max']} %, aber " + (
                                      "Hai-Kun-Flanken-/Entfernungsanlage (Hauswert ohne Band, Luecke) nach Lesart S-HK im "
                                      "Band LMF, dem gemeinsamen Band der Vault-Flankenanlagen SQG-204, SQG-204A/B (LMF-MF) "
                                      "und SQG-207 (LF-LMF): Biologie LIGHT −1 + Flachwasser −3 = −4" if hk else
                                      "jede Frequenz traegt Biologie (LIGHT) + Flachwasser mindestens −2 (HF: −1/−1; "
                                      "VLF/LF 0/−3; LMF −1/−3; MF −1/−2)") +
                                  f" -> Chance hoechstens {Z.r(ob, 2)} %; Wurf {o['wurf']} -> nein")
                        continue
                    rw.append(f"{o['beob']}->{f['fall'].split(':')[1]} Chance hoechstens {o['chance_max']} % (die "
                              f"offenen Abzuege senken nur), Wurf {o['wurf']} -> nein")
            A.append({"id": w["id"], "deltas": d,
                      "regel_ref": f"{DET} » ### 5.2 Passive Sonar Modifiers; {DET} » ### 5.3 Sonar Detection Procedure; "
                                   f"{DET} » ## 1. Radar Detection (»Periscopes: 25% chance (50% with ISAR); cannot detect >SS4«)",
                      "rechenweg": "Kein Fall haengt an der Variante: " + "; ".join(rw), "wurf_beleg": sorted(set(wb))})
        elif "DET-35" in typ:
            d = []
            for f in w["entwurf"]["faelle"]:
                d += f.get("deltas_entwurf") or []
            A.append({"id": w["id"], "deltas": d,
                      "regel_ref": f"{DET} » ## 10. Contact Classification (Sonar); {DET} » ## 4. Electronic Support (ES)",
                      "rechenweg": "Keine Regel fuer Klassifikation ohne Sonar (OF-HPN-01 Nr. 23): Radarkontakte nur nach "
                                   "Zielart (LUFT/OBERFLAECHE), keine Klasse, kein Typ (Lesart wie Zug 1-5; Typ nur ueber "
                                   "ES-Sender)."})
        elif "DATEN" in typ:
            d, rw, wb = pv1(w["id"])
            fehl = "; ".join(f"{e['beob']} ohne {', '.join(e['fehlt'])}" for e in w["eingaben"].get("einheiten") or [])
            rw.append(f"DATEN: {fehl} -> keine Erfassung durch diese Sensoren (quittiert wie Zug 5, Nachtrag im Setup offen).")
            a = {"id": w["id"], "deltas": d,
                 "regel_ref": f"{DET} » ## 4. Electronic Support (ES); references/game-state.md » ## 2. Unit Object "
                              "Schema; PV-1 (Praezedenz des Gastgebers, Z6-ZI-10)", "rechenweg": " ".join(rw)}
            if wb:
                a["wurf_beleg"] = wb
            A.append(a)
        elif typ.startswith("FCT-01"):
            d, rw = [], []
            for f in w["entwurf"]["faelle"]:
                d += f["deltas"]
                rw.append(f"{f['seite']} {f['kontakt']}: Spur fortgesetzt, Track {f['entwurf_track']} (Verlust < 4 Zuege)")
            A.append({"id": w["id"], "deltas": d,
                      "regel_ref": "references/fire-control.md » ## 2. FC Solution Qualities (»Contact tracking begins "
                                   "turn AFTER first detection«; »If contact lost ≥4 Tactical Turns, FCS restarts«)",
                      "rechenweg": "; ".join(rw)})
        elif typ.startswith("FCT-06"):
            d, rw = [], []
            for z in w["entwurf"]["zellen"]:
                if len(set(z["kandidaten"])) != 1:
                    raise SystemExit(f"FCT-06 mehrdeutig: {z}")
                wert = z["kandidaten"][0]
                for k in ("deltas_je_loesung",):
                    if k in z:
                        d += z[k][wert]
                if "deltas_je_loesung" not in z:
                    d += (z.get("deltas") or {}).get(wert, []) if isinstance(z.get("deltas"), dict) else []
                if wert == "Good":     # Fremddaten (FCT-12 lief vor dieser Antwort): NRT/RT +1/+2 auf Good bleibt Good
                    for fa in z.get("faelle") or []:
                        blk = fa["seite"]
                        for ci, c in enumerate(AS[blk]["contacts"]):
                            if c.get("kontakt") != fa["kontakt"] or fa["einheit"] not in (c.get("erfasst_von") or []):
                                continue
                            for kl, e in (c.get("fc_tdl") or {}).items():
                                pf = f"{blk}.contacts.{ci}.fc_tdl.{kl}.loesung"
                                if kl in ("NRT", "RT") and e.get("loesung") is None and pf not in TDL_GESETZT:
                                    TDL_GESETZT.add(pf)
                                    d += [{"pfad": f"{blk}.contacts.{ci}.fc_tdl.{kl}.loesung", "neu": "Good"},
                                          {"pfad": f"{blk}.contacts.{ci}.fc_tdl.{kl}.von", "neu": fa["einheit"]}]
                                    rw.append(f"{blk} {fa['kontakt']}: Fremddaten {kl} von {fa['einheit']} = Good (Traeger "
                                              "Good, Zuschlag aendert die letzte Tafelzeile nicht; FCT-12 lief vor FCT-06)")
                rw.append(f"Zelle {z['zelle']['tafel']} Zeile {z['zelle']['zeile_wert']} Spalte {z['zelle']['spalte']}: "
                          f"Tafel endet bei Zeile 4 = {wert}; ein laengerer Track verschlechtert die Loesung nicht "
                          f"(Tafel monoton) -> {wert} ({z['faelle_zahl']} Faelle)")
            A.append({"id": w["id"], "deltas": d,
                      "regel_ref": "references/fire-control.md » ## 3. RF Fire Control Solutions (Active RF FCS Table)",
                      "rechenweg": "; ".join(rw)})
        elif typ.startswith("FCT-04/09"):
            V, Nn = zig_text()
            d, rw = [], []
            for x in w["entwurf"]["daten"]:
                if x["datum"] == "zig":
                    zid = x.get("ziel")
                    a, b = V.get(zid), Nn.get(zid)
                    if a is None or b is None:
                        opt = "Zig"
                        why = "im Vorzug neu gestartet (Fahrtaenderung >= 5 kn)"
                    else:
                        dk = abs(((b["course_deg"] or 0) - (a["course_deg"] or 0) + 180) % 360 - 180)
                        dv = abs((b["speed_kts"] or 0) - (a["speed_kts"] or 0))
                        opt = "Zig" if (dk >= 20 or dv >= 5) else "kein Zig"
                        why = f"Vorzug Kurs {a['course_deg']}->{b['course_deg']} ({Z.r(dk)}°), Fahrt {a['speed_kts']}->{b['speed_kts']} ({Z.r(dv)} kn)"
                    d += x["optionen"][opt]["deltas"]
                    rw.append(f"Zig {zid}: {why} -> {opt}.")
                elif x["datum"] == "cs_gen":
                    rw.append(f"{x.get('einheit')}: CS-Gen nicht auf der Karte (Werteblock ohne »combat system«, Luecke "
                              "B11) -> keine Option, Loesungen bleiben offen.")
                else:
                    rw.append(f"{x.get('einheit') or x.get('ziel')}: {x['datum']} ohne Kartenwert -> offen.")
            A.append({"id": w["id"], "deltas": d,
                      "regel_ref": "references/fire-control.md » ## 3. RF Fire Control Solutions; references/fire-control.md "
                                   "» ## 2. FC Solution Qualities; references/game-state.md » ## 2. Unit Object Schema",
                      "rechenweg": " ".join(rw)})
        elif typ == "seekarte_land":
            uid = w["aufgabe"].split(" ")[0]
            p = AU[uid]["position_nmi"]
            if G.ist_land(p):
                raise SystemExit(f"{uid} steht nach der Landmaske ueber Land: {p}")
            A.append({"id": w["id"], "deltas": [],
                      "regel_ref": "ka01-kartenwerk:references/regeln.md » ## §5 Seekarte für Harpoon; SKILL.md » ## 11. "
                                   "SCENARIO QUICK-START",
                      "rechenweg": f"Lage geprueft: {uid} bei {p} (Feld {G.feld(p)}) liegt nach der Landmaske der Seekarte "
                                   "(Bildpunkte der OSM-Rasternaeherung, zi_geo.py) ueber Wasser; das Feld traegt den Code "
                                   "LAND nur nach dem Landanteil (KA-01-Marke »[S] Feldwerte aus Proben; der GM "
                                   "entscheidet«). Lage bleibt, keine Aenderung."})
        elif w["typ"] == "handweg" and Z.N >= 30 and _SEAD.setdefault(w["id"], __import__("zi_antworten_R6_sead").antwort(w)):
            A.append(_SEAD[w["id"]])
        elif w["typ"] == "handweg":
            A.append({"id": w["id"], "deltas": [], "regel_ref": "SKILL.md » ### 3.3 Transitioning",
                      "rechenweg": "ZUG-04: Kampfhandlung nicht abgeklungen (#9 unidentifiziert vor der Kueste, von zwei "
                                   "Mirage-Rotten mit Radar begleitet, Fla-Radare und Jaeger aufgeschaltet bzw. in "
                                   "Stellung) -> weiter taktische Zuege (3 min)."})
        else:
            raise SystemExit(f"Worksheet-Typ ohne Antwort: {w['id']} {typ}")
    return A
