#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_Tn.py — Antworten der Spielleitung auf die Worksheets der Harpoon-Zuege ab 6 (ZI-2031-01, Befehlsrunde 4,
»schnell auflösen«). NUR SPIELLEITUNG.

Aufruf: python3 zi_antworten_Tn.py <n> <phase>       phase: plot | bewegung | detektion | rest
Schreibt/ergaenzt vault/hpn/work/antworten_T<n>.json. Alle Zahlen aus diesem Skript (CLAUDE.md §3); Lesungen nach
Z6-ZI-07/08/09/11/13 und Z6-ZI-14 (Kriterien), Praezedenzen PV-1..3 (Z6-ZI-10).

Lesarten [S] (fortgeschrieben aus Zug 5, Z6-ZI-11; neu Z6-ZI-14):
  P1  Ziel erreicht = Halten = Kreisen am Haltepunkt (Position bleibt, Reisefahrt), wie Zug 5.
  P2  IND-MiG-Gruppe »nach Feld 2220«: Flug zur Feldmitte 2220 (Z6-ZI-07 B a), dort Halten (P1); Feldmitte liegt ueber
      See (Landmaske KA-01, zi_geo.py), die Kueste wird nicht ueberflogen.
  P3  Begleiten »auf Sichtweite«: Endstellung 2 nm querab der vorausberechneten Lage (TWN-Track: Kurs/Fahrt, im Halten die
      Lage selbst) auf der befohlenen Seite; Sichtweite bei Nacht ohne Tafel (RULES-GAP, keine Kennung durch Sicht).
  P4  Zusatztanks der entschiedenen Ladung zaehlen zur Reichweite (Blatt additional_fuel), Befund B13 (Zug 5 ohne Tanks).
  P5  Landen (Hubschrauber) = Fahrt 0, Hoehe 0 m im Band SSkim/NOE (0-20 m, movement.md » 7), _excon.am_boden; status
      bleibt (Ergebnisfeld, kein Wurf); kein Luftziel in Hoehe (Radar mit Clutter wie SSkim).
"""
import copy
import json
import math
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import zi_geo as G  # noqa: E402

HPN = os.path.normpath(os.path.join(HIER, "..", "vault", "hpn"))
WORK = os.path.join(HPN, "work")
VAULT = os.path.normpath(os.path.join(HIER, "..", "vault"))

N = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 6
ZUG_START_S = 4 * 3600 + 42 * 60 + (N - 6) * 180
ZUG_ENDE_S = ZUG_START_S + 180


def hhmm(s):
    return f"{s // 3600:02d}{s % 3600 // 60:02d}"


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


AS = jl(os.path.join(WORK, f"arbeitsstand_T{N}.json"))
AU = {u["id"]: u for b in ("red", "blue") for u in AS[b]["units"]}
BLK = {u["id"]: b for b in ("red", "blue") for u in AS[b]["units"]}
LZ = {l["id"]: l for l in AS["master_plot"]["landziele"]}
WS = jl(os.path.join(WORK, f"worksheets_T{N}.json"))
r = G.r

MV = "references/movement.md"
RGS = "references/game-state.md » ## 3. Player Orders Format (»Referee validates: orders within capabilities«)"
RGG6 = "gg01-gegenwerk:references/regeln.md » ## §6 Befehlsprüfung"
RGG15 = "gg01-gegenwerk:references/regeln.md » ## §15 Entscheide in der Phase (Fassung 1.2)"
RA = "references/movement.md » ## 11. Aircraft Launching & Landing"
PV3 = ("PV-3 (Praezedenz, bestaetigt vom Gastgeber, Z6-ZI-10): Start = neue Einheit (einheitendaten.art luftfahrzeug, "
       "Werte des Mutterverbands, Lesarten L11-L13), Bestand am Boden um die Zahl gekuerzt; Startzeit nach movement.md » 11.")
MIG = "IND-AIR-MIG29K-ABF"
BAHN9_A = {"x": 9.2416, "y": -1.7432}          # Bahn von #9 (Kurs 067) zu Beginn Zug 6, Lage 0442
BAHN9_K = 67.0
FELD_2220 = {"x": 25, "y": 5}
TAICHUNG = LZ["LZ-TWN-TAICHUNG"]["position_nmi"]
HUALIEN = LZ["LZ-TWN-HUALIEN"]["position_nmi"]


def P(uid, feld):
    return f"{BLK[uid]}.units.{uid}.{feld}"


def ws_typ(typ=None, praefix=None):
    out = []
    for w in WS["worksheets"]:
        if w["status"] != "offen":
            continue
        if typ and w["typ"] != typ:
            continue
        if praefix and not w["id"].startswith(praefix):
            continue
        out.append(w)
    return out


# ------------------------------------------------------------------------------------------------ Lage aus TWN-Sicht
def mig_lage():
    u = AU[MIG]
    ex = u.get("_excon") or {}
    return u["position_nmi"], ex.get("am_ziel"), u["course_deg"], u["speed_kts"]


def mig_vorhersage():
    """TWN-Track #9: vorausberechnete Lage Zugende (Kurs/Fahrt des Tracks; im Halten die Lage selbst, P1/P3)."""
    p, halten, k, v = mig_lage()
    if halten:
        return dict(p), True
    return G.versetzt(p, k, v / 20.0), False


def twn_luft_feindlich_oder_unbekannt():
    """Luftkontakte der Seite TWN ohne eigene/verbuendete Kennung (alle fremden Luftkontakte gelten als unbekannt)."""
    out = []
    for c in AS["blue"]["contacts"]:
        if c.get("klassifikation") == "LUFT" and str(c.get("gm_ref", "")).startswith(("IND-AIR", "CHN-AIR", "IND-AEW",
                                                                                         "CHN-AEW", "IND-HEL", "CHN-HEL")):
            ref = c["gm_ref"]
            if ref in AU:
                out.append((c["kontakt"], ref, AU[ref]["position_nmi"]))
    return out


# ------------------------------------------------------------------------------------------------ Plot: Dauerauftraege
def s_pruefung():
    """Stand der Dauerauftraege S1..S21 in diesem Plot (Lage der Seite TWN) -> {nr: text}."""
    p9, halten = mig_vorhersage()
    pos9 = AU[MIG]["position_nmi"]
    luft = twn_luft_feindlich_oder_unbekannt()
    nah = [(k, ref, r(G.dist(p, {"x": 45, "y": 5}), 1)) for k, ref, p in luft]
    ff = AU["TWN-FF-1"]["position_nmi"]
    ffg = AU["TWN-FFG-1"]["position_nmi"]
    mf = master_fk = AS["master_plot"].get("missiles_in_flight") or []
    tor = AS["master_plot"].get("torpedoes_in_flight") or []
    t = {}
    d9_guan = r(G.dist(pos9, ff), 1)
    d9_tam = r(G.dist(pos9, ffg), 1)
    land9 = G.ist_land(pos9)
    t[1] = (f"S1: Luftangriff seit 0436 ausgeloest und ausgefuehrt (Radare an, Alarmrotten gestartet); Rueckstufung nicht "
            f"erfuellt: #9 steht {r(G.dist(pos9, {'x': 45, 'y': 5}), 1)} nm vor Nordtaiwan (< 80 nm), unidentifiziert.")
    t[2] = f"S2: kein Flugkoerper im Anflug auf ein eigenes Schiff (missiles_in_flight {len(mf)})."
    fc = [u["id"] for b in ("red",) for u in AS[b]["units"]
          if u.get("radar_on") and (u.get("einheitendaten") or {}).get("art") == "luftfahrzeug"
          and u["id"] != "CHN-AEW-KJ500-1"]
    t[3] = (f"S3: kein Feuerleitradar auf eigene Luftfahrzeuge (fremde Luftfahrzeuge mit Radar an: {fc or 'keine'} ausser "
            "Fruehwarnradar).")
    sch = [u["id"] for u in AS["blue"]["units"] if u.get("damage_pts_current") is not None and u.get("damage_pts_max")
           and u["damage_pts_current"] < u["damage_pts_max"]]
    t[4] = f"S4: kein eigenes Schiff beschaedigt ({sch or 'keines'})."
    lv = [c["kontakt"] for c in AS["blue"]["contacts"] if "LANDUNG" in str(c.get("klassifikation", "")).upper()]
    t[5] = f"S5 (Ausloeser A): kein Kontakt als Landungsverband/-schiff klassifiziert ({lv or 'keiner'})."
    t[6] = ("S6 (Ausloeser B): kein Kontakt als feindliches Kampfschiff klassifiziert; Ueberwasserkontakte #1-#8, #12-#16 "
            "nur OBERFLAECHE.")
    t[7] = "S7 (Ausloeser C): kein Flugkoerper aus einem Ueberwasserkontakt."
    t[8] = (f"S8: #9 nicht feindlich — (a) keine Waffe eingesetzt, (b) kein Feuerleit-/Zielsuchradar von #9 (Radar aus), "
            f"(c) nicht als Militaerluftfahrzeug klassifiziert (Klassifikation ohne Sonar nur Zielart; Sicht bei Nacht ohne "
            f"Tafel), (d) Kueste nicht landeinwaerts ueberflogen (#9 {'im Halten ' if halten else ''}ueber "
            f"{'LAND' if land9 else 'SEE'}, Feld {G.feld(pos9)}; Felder 2320/2420/2520/2620 nicht erreicht).")
    t[9] = "S9: kein feindliches Luftziel -> keine Zuweisung; Raeume gelten."
    t[10] = "S10: TWN-AEW-E2K-1 in der Luft, Radar an -> keine Uebernahme durch TWN-DDG-1."
    sub = [c["kontakt"] for c in AS["blue"]["contacts"] if c.get("klassifikation") in ("U-BOOT", "UBOOT")]
    t[11] = f"S11: kein U-Boot-Kontakt nahe einem Verband ({sub or 'keiner'}); Torpedos im Wasser {len(tor)}."
    t[12] = "S12: nicht identifizierte Kontakte werden nicht bekaempft (gilt)."
    t[13] = (f"S13: Hubschrauber halten 10 nm Abstand zur Bahn von #9 (Ausfuehrung SST-07: TWN-HEL-S70-FFG1/-DDG1 weichen "
             f"aus, TWN-HEL-S70-FF1 landet ueber Land in Feld 2220).")
    d_kueste = min(G.dist(pos9, {"x": x, "y": y}) for x in range(26, 32) for y in range(0, 8)
                   if G.ist_land({"x": x, "y": y})) if True else None
    t[14] = (f"S14: Aufklaerer starten nicht — #9 steht {r(d_kueste, 1)} nm vor der Kueste zwischen Feld 2118 und 2421 "
             "(< 40 nm).")
    t[15] = "S15: kein neuer Ruf einer fremden Stelle auf der Notfrequenz in diesem Zug."
    rot = []
    for uid, basis in (("TWN-AIR-M2K-CAP", TAICHUNG), ("TWN-AIR-M2K-ALARM", TAICHUNG), ("TWN-AIR-F16-CAP1", HUALIEN),
                       ("TWN-AIR-F16-CAP2", HUALIEN), ("TWN-AIR-F16-ALARM", HUALIEN), ("TWN-AIR-F16-ESK", HUALIEN),
                       ("TWN-AIR-M2K-ALARM2", TAICHUNG), ("TWN-AIR-FCK1-QRA", TAICHUNG)):
        u = AU.get(uid)
        if not u or (u.get("_excon") or {}).get("am_boden"):
            continue
        rest = u.get("range_remaining_nmi")
        need = G.dist(u["position_nmi"], basis) + 100
        rot.append(f"{uid} {r(rest or 0, 0)} nm >= {r(need, 0)} nm" if rest is not None and rest >= need
                   else f"{uid} GRENZE ({rest} < {r(need, 0)})")
    t[16] = "S16: Kraftstoffgrenze (Rest >= Weg zum Landeplatz + 100 nm): " + "; ".join(rot) + "."
    t[17] = "S17: kein Angriff auf einen eigenen Flugplatz."
    t[18] = (f"S18: #9 steht {d9_guan} nm von Verband GUANYIN und {d9_tam} nm von Verband TAMSUI -> "
             f"GUANYIN bleibt hell ({'< 25 nm' if d9_guan < 25 else '>= 25 nm: Rueckkehr in die Dunkelheit'}).")
    sk = []
    for c in AS["blue"]["contacts"]:
        if c.get("klassifikation") == "OBERFLAECHE" and c.get("gm_ref") in AU:
            p = AU[c["gm_ref"]]["position_nmi"]
            sk.append(r(min(G.dist(p, {"x": 25, "y": 5}), G.dist(p, ff)), 0))
    t[19] = (f"S19: kein Ueberwasserkontakt naeher als 40 nm vor der Kueste 2120-2521 oder 25 nm vor einem Verband "
             f"(naechster {min(sk) if sk else '-'} nm).")
    neu = [c["kontakt"] for c in AS["blue"]["contacts"] if c.get("klassifikation") == "LUFT"
           and c.get("erstkontakt") == hhmm(ZUG_START_S - 180)]
    t[20] = f"S20: neue nicht identifizierte Luftkontakte mit Kurs auf Taiwan innerhalb 60 nm: {neu or 'keine'}."
    t[21] = ("S21: TWN-SS-1 bleibt tief (Luft- oder Ueberwasserkontakt naeher als 20 nm: #9 "
             f"{r(G.dist(pos9, AU['TWN-SS-1']['position_nmi']), 1)} nm)" if G.dist(pos9, AU['TWN-SS-1']['position_nmi']) < 20
             else "S21: kein Kontakt naeher als 20 nm; Mastgang nach SYNCH.")
    return t


def zug07_antworten():
    A = []
    st = s_pruefung()
    for w in ws_typ("dauerauftrag_lesen"):
        fall = w["eingaben"].get("fall", "TWN/0")
        k = int(fall.split("/")[1]) + 1
        A.append({"id": w["id"], "deltas": [],
                  "regel_ref": "references/game-state.md » ## 3. Player Orders Format (STANDING ORDERS); " + RGG15,
                  "rechenweg": ("Quittiert ohne strukturierte Bedingung: die Zeile bleibt Absicht der KI-Seite TWN "
                                "(Nachtrag F, AB-1); der Excon prueft sie je Plot gegen die Lage der Seite TWN (Lesart "
                                "Z6-ZI-07 (C)(6)) und entscheidet nach GG-01 §15. Stand Plot "
                                f"{hhmm(ZUG_START_S)}: " + st.get(k, f"S{k}: ohne Ausloeser."))})
    return A


S1_NEU = []
ABFANG_BELEGT = []
_KUESTE = None


def kueste_naechst(q):
    """Naechster Landpunkt Taiwans (Landmaske KA-01, Raster 2 nm, x 0..80, y -70..25) -> (punkt, abstand)."""
    global _KUESTE
    if _KUESTE is None:
        _KUESTE = [{"x": float(x), "y": float(y)} for x in range(0, 82, 2) for y in range(-70, 26, 2)
                   if G.ist_land({"x": float(x), "y": float(y)})]
    p = min(_KUESTE, key=lambda a: G.dist(a, q))
    return p, G.dist(p, q)


# ------------------------------------------------------------------------------------------------ Plot: SST-07 (TWN-KI)
def soll_deltas(uid, ziel, v):
    """Sollwerte fuer den Lauf: Ziel in diesem Zug erreicht oder Halten -> Sollfahrt 0 als Haltemarke (wie Zug 5: der Lauf
    legt den Fall als Bewegungs-Worksheet vor, die Antwort bewegt nach Plan und haelt); sonst Kurs aufs Ziel und Fahrt."""
    u = AU[uid]
    s = G.dist(u["position_nmi"], ziel)
    if s > 0.05 and v > 0 and float(u.get("speed_kts") or 0) <= 0:
        return [{"pfad": P(uid, "kurs_soll_deg"), "neu": r(G.kurs(u["position_nmi"], ziel))},
                {"pfad": P(uid, "fahrt_soll_kts"), "neu": r(float(v))}]
    if v <= 0 or s <= float(v) / 20.0 + 1e-6:
        return [{"pfad": P(uid, "kurs_soll_deg"), "neu": None}, {"pfad": P(uid, "fahrt_soll_kts"), "neu": 0.0}]
    return [{"pfad": P(uid, "kurs_soll_deg"), "neu": r(G.kurs(u["position_nmi"], ziel))},
            {"pfad": P(uid, "fahrt_soll_kts"), "neu": r(float(v))}]


def plan(uid, ziel, v, nach="halten", radar=None, extra=None, txt=""):
    d = [{"pfad": P(uid, "_excon.plan"), "neu": {"zug": N, "ziel_nmi": ziel, "v_kts": round(float(v), 1),
                                                   "nach_ziel": nach, "text": txt}}]
    d += soll_deltas(uid, ziel, v)
    extra = [x for x in (extra or []) if not x["pfad"].endswith((".kurs_soll_deg", ".fahrt_soll_kts"))]
    if radar is not None:
        d += [{"pfad": P(uid, "radar_on"), "neu": bool(radar)}, {"pfad": P(uid, "emcon"), "neu": "ACTIVE" if radar else "PASSIVE"}]
    return d + (extra or [])


def fahrt_fuer(u, ziel):
    """Fahrt, um das Ziel in 3 min zu erreichen (Reise bis FMP; mindestens 20 % FMP, movement.md » 8.)."""
    ed = u["einheitendaten"]
    s = G.dist(u["position_nmi"], ziel)
    v = s * 20.0
    vmin = 0.2 * ed["speed_fmp_kts"]
    if v <= ed["speed_cruise_kts"]:
        return max(ed["speed_cruise_kts"], vmin) if s > 0.05 else ed["speed_cruise_kts"]
    return min(v, ed["speed_fmp_kts"])


def sst07_twn():
    w = ws_typ("gg01_ki_befehle")
    if not w:
        return []
    w = w[0]
    p9, halten = mig_vorhersage()
    d, rw = [], [f"Lesart work/twn_lesart_T6.json (Befehle Runde 4, KI-Text unveraendert; G6 Kopf normalisiert, G1 "
                 f"Landstellungen Fehlalarm). Bewegungsfelder COURSE/SPEED/DEPTH der Schiffs-/U-Boot-Zeilen liest MOV "
                 f"selbst. Track #9 (TWN-Sicht): Lage {AU[MIG]['position_nmi']}, "
                 f"{'im Halten (Kreisen) -> Lage' if halten else 'Kurs 067/460 kn -> vorausberechnet'} {p9}."]
    # Mirage-Rotten an #9 (P3), Grenze Feld 2320
    for uid, seite, txt in (("TWN-AIR-M2K-CAP", 90, "von Sueden"), ("TWN-AIR-M2K-ALARM", -90, "von Norden, Zange")):
        u = AU[uid]
        if (u.get("_excon") or {}).get("am_boden"):
            continue
        q = dict(p9)
        grenze = ""
        if q["x"] >= 30.0:
            q["x"] = 29.5
            grenze = " (vorausberechnete Lage jenseits der Grenze Feld 2320 -> Abdrehen an der Grenze, x 29,5)"
        z = G.versetzt(q, (BAHN9_K + seite) % 360, 2.0)
        if z["x"] > 29.5:
            z = {"x": 29.5, "y": round(q["y"] - 2.0, 4)} if seite > 0 else G.versetzt(q, 315, 2.0)
            grenze += (" -> Endstellung diesseits der Grenze: " + ("2 nm suedlich (Abdrehen nach Sueden)" if seite > 0
                       else "2 nm nordwestlich (Abdrehen nach Nordwesten)"))
        v = fahrt_fuer(u, z)
        d += plan(uid, z, v, "begleiten", radar=True, extra=[
            {"pfad": P(uid, "kurs_soll_deg"), "neu": r(G.kurs(u["position_nmi"], z))},
            {"pfad": P(uid, "fahrt_soll_kts"), "neu": r(v)},
            {"pfad": P(uid, "_excon.auftrag"), "neu": f"#9 begleiten {txt}, Radar an, Kennung, Feuer nur nach S8"}],
            txt=f"#9 {txt}, 2 nm querab")
        rw.append(f"{uid}: »#9 weiter begleiten {txt} ... Annaeherung auf Sichtweite« -> Endstellung 2 nm querab "
                  f"{'rechts' if seite > 0 else 'links'} der Bahn{grenze} = {z}; {r(G.dist(u['position_nmi'], z), 2)} nm "
                  f"-> {r(v)} kn; Radar RDY-1 an.")
    # F-16-CAP2: aus der Bahn 8 nm querab NW, Radar an (APG-83, B11)
    u = AU["TWN-AIR-F16-CAP2"]
    if not (u.get("_excon") or {}).get("am_boden"):
        z = G.versetzt(FELD_2220, (BAHN9_K - 90) % 360, 8.0)
        if G.abstand_linie(u["position_nmi"], BAHN9_A, BAHN9_K) >= 7.9 and G.dist(u["position_nmi"], z) < 0.1:
            z = dict(u["position_nmi"])
        v = fahrt_fuer(u, z)
        uid = "TWN-AIR-F16-CAP2"
        d += plan(uid, z, v, "halten", radar=True, extra=[
            {"pfad": P(uid, "kurs_soll_deg"), "neu": r(G.kurs(u["position_nmi"], z)) if G.dist(u["position_nmi"], z) > 0.05
             else u["course_deg"]},
            {"pfad": P(uid, "fahrt_soll_kts"), "neu": r(v)},
            {"pfad": P(uid, "_excon.auftrag"), "neu": "8-10 nm querab NW der Bahn #9, Radar an, Kennung, erster Schuetze nach S8"}],
            txt="querab NW 8 nm, Radar an")
        rw.append(f"TWN-AIR-F16-CAP2: »aus der Bahn von #9 querab nach Nordwesten 8 bis 10 nm versetzen ... Radar an« -> "
                  f"8 nm auf {r((BAHN9_K - 90) % 360)}° von der Feldmitte 2220 = {z}, Radar APG-83 an.")
    # S20/S1: neue nicht identifizierte Luftkontakte (ausser #9) mit Kurs auf Taiwan
    abfang = {}
    for c in AS["blue"]["contacts"]:
        ref = c.get("gm_ref")
        if c.get("klassifikation") != "LUFT" or ref not in AU or ref == MIG or AU[ref]["side"] != "RED":
            continue
        if ref in ("CHN-AEW-KJ500-1", "IND-AEW-KA31-1"):
            continue
        q = AU[ref]["position_nmi"]
        lp, dk = kueste_naechst(q)
        kurs_q = AU[ref]["course_deg"]
        abw = abs(((kurs_q - G.kurs(q, lp)) + 180) % 360 - 180)
        tr, tr_s = G.erster_landpunkt(q, kurs_q, 150.0, 0.5)
        if tr is not None and tr["x"] >= 0:
            abw, lp_kurs = 0.0, tr          # Bahn trifft die Kueste Taiwans: Kurs auf einen Kuestenpunkt (Z6-ZI-07 (C)(6))
        nah_verband = min(G.dist(q, AU[v]["position_nmi"]) for v in ("TWN-FF-1", "TWN-FFG-1", "TWN-DDG-1"))
        rw.append(f"Neuer Luftkontakt {c['kontakt']}: {r(dk, 1)} nm vor der Kueste Taiwans (naechster Landpunkt {lp}), "
                  f"Kurs {r(kurs_q)}° (Abweichung zur Peilung Kueste {r(abw)}°), {r(nah_verband, 1)} nm zum naechsten "
                  f"Verband.")
        if abw <= 45 and dk <= 60:
            abfang[c["kontakt"]] = (ref, q)
        if abw <= 45 and (dk <= 80 or nah_verband <= 80):
            rw.append(f"S1: Gruppe {c['kontakt']} (3+ Luftfahrzeuge = mehrere Luftkontakte, Lesart Z6-ZI-07 (C)(6)) mit Kurs "
                      "auf Taiwan innerhalb 80 nm -> Luftangriff erfasst: Radare an (stehen an), Alarmrotten starten.")
            S1_NEU.append(c["kontakt"])
    frei = [x for x in ("TWN-AIR-M2K-ALARM2", "TWN-AIR-FCK1-QRA") if x in AU
            and not (AU[x].get("_excon") or {}).get("am_boden")]
    for k, (ref, q) in sorted(abfang.items()):
        if not frei:
            rw.append(f"S20: {k} — keine freie Mirage-/F-CK-1-Rotte; TWN-AIR-F16-ALARM bleibt Riegel.")
            continue
        uid = min(frei, key=lambda x: G.dist(AU[x]["position_nmi"], q))
        frei.remove(uid)
        ABFANG_BELEGT.append(uid)
        u = AU[uid]
        qv = G.versetzt(q, AU[ref]["course_deg"], AU[ref]["speed_kts"] / 20.0)
        z = G.versetzt(qv, (AU[ref]["course_deg"] + 90) % 360, 2.0)
        v = fahrt_fuer(u, z)
        d += plan(uid, z, v, "begleiten", radar=True, extra=[
            {"pfad": P(uid, "_excon.auftrag"), "neu": f"S20: {k} abfangen, Radar an, Warnruf S15, Kennung S8"}],
            txt=f"S20 Abfang {k}, 2 nm querab")
        if "RDY-1" not in str((u.get("sensors") or {}).get("radars")) and "M2K" in uid:
            pass
        rw.append(f"S20: {k} (neu, unidentifiziert, Kurs auf Taiwan, {r(kueste_naechst(q)[1], 1)} nm vor der Kueste) -> "
                  f"naechste freie Rotte {uid} ({r(G.dist(u['position_nmi'], q), 1)} nm) faengt ab: Endstellung 2 nm querab "
                  f"der vorausberechneten Lage {qv} = {z}, {r(v)} kn, Radar an"
                  + (" (F-CK-1: APG-67 ohne Systemsatz, Luecke B11 — Radar an ohne Erfassungswerte)" if "FCK1" in uid else "")
                  + "; Warnruf nach S15 im Wortlaut des zweiten Warnrufs, angepasst in Kurs, Hoehe, Ort.")
        d.append({"pfad": "_excon.aeusserungen.-", "neu": {
            "zug": N, "zeit": hhmm(ZUG_START_S), "von": "TWN", "an": f"Kontakt {k} (Notfrequenz)", "art": "Warnruf",
            "inhalt": (f"»Unbekannte Luftfahrzeuge, Kurs {int(round(AU[ref]['course_deg'])):03d}, Hoehe mittel, "
                       f"{'westlich Hsinchu' if q['y'] < 0 else 'westlich Taoyuan'}: hier Luftwaffe der Republik China. Sie "
                       "fliegen ohne Genehmigung auf den Luftraum der Republik China zu. Drehen Sie sofort nach Westen ab und "
                       "identifizieren Sie sich auf dieser Frequenz. Ueberfliegen Sie unsere Kueste, behandeln wir Sie als "
                       "feindlich und bekaempfen Sie ohne weitere Warnung.«"),
            "empfangen_von": ["IND", "CHN"], "beleg": f"S15/S20, abfangende Rotte {uid}"}})
    if S1_NEU:
        for lzid, pid, n_, alarm, txt in (("LZ-TWN-TAICHUNG", "TWN-AIR-FCK1", 2, 5, "QRA"),
                                          ("LZ-TWN-HSINCHU", "TWN-AIR-M2000", 2, 15, "Ablösung")):
            i, pl = pool_index(lzid, pid)
            if (pl.get("alarmstart") or {}).get("befohlen"):
                continue
            ab = ZUG_START_S
            d.append({"pfad": f"master_plot.landziele.{lzid}.luftfahrzeuge.{i}.alarmstart", "neu": {
                "befohlen": hhmm(ab), "anzahl": n_, "alarm_min": alarm, "start": hhmm(ab + alarm * 60),
                "beleg": f"S1 (neuer Luftangriff {', '.join(S1_NEU)}), Alarm {alarm} min (TWN Befehl 11/12)"}})
            rw.append(f"S1 Alarmrotten: {n_} × {pid} ({txt}) Alarm {alarm} min ab {hhmm(ab)} -> Start {hhmm(ab + alarm * 60)} "
                      "(nach dem Ende dieses Blocks).")
    # Halten auf Feldern / Stellungen
    ziele = [("TWN-AIR-F16-ALARM", G.feld_mitte("2119"), False, "Feld 2119 anfliegen, dann Cruise, Radar aus, Riegel"),
             ("TWN-AIR-F16-CAP1", {"x": 55.0, "y": 29.0}, False,
              "Feld 2522 Nordteil, 10 nm von der Bahn #9 (Abstand der Linie Kurs 067 bei x 55: "
              f"{r(G.abstand_linie({'x': 55.0, 'y': 29.0}, BAHN9_A, BAHN9_K), 1)} nm), Radar aus"),
             ("TWN-AEW-E2K-1", G.feld_mitte("2515"), True, "Steigflug Medium, Orbit Feld 2515 ueber Land, Radar an"),
             ("TWN-AIR-F16-ESK", G.versetzt(G.feld_mitte("2515"), 270, 5.0), False,
              "Begleitschutz zwischen E-2K und Strasse (5 nm westlich der Orbitmitte), Radar aus"),
             ("TWN-AIR-M2K-ALARM2", G.feld_mitte("2018"), False, "Feld 2018 halten, Radar aus, ESM an"),
             ("TWN-AIR-FCK1-QRA", G.feld_mitte("2118"), False, "Feld 2118 halten, Radar aus, ESM an")]
    for uid, z, radar, txt in ziele:
        u = AU.get(uid)
        if not u or (u.get("_excon") or {}).get("am_boden") or uid in [x for x in ABFANG_BELEGT]:
            continue
        ed = u["einheitendaten"]
        s = G.dist(u["position_nmi"], z)
        v = ed["speed_fmp_kts"] if (uid == "TWN-AIR-F16-ALARM" and s > ed["speed_cruise_kts"] / 20.0) else ed["speed_cruise_kts"]
        extra = [{"pfad": P(uid, "kurs_soll_deg"), "neu": r(G.kurs(u["position_nmi"], z)) if s > 0.05 else u["course_deg"]},
                 {"pfad": P(uid, "fahrt_soll_kts"), "neu": float(v)}]
        if uid == "TWN-AEW-E2K-1" and str(u.get("altitude")).upper() == "LOW":
            extra.append({"pfad": P(uid, "hoehe_soll"), "neu": "MEDIUM"})
        d += plan(uid, z, v, "halten", radar=radar, extra=extra, txt=txt)
        rw.append(f"{uid}: {txt} -> Haltepunkt {z} ({r(s, 2)} nm, {v} kn).")
    # Hubschrauber (S13, Befehle 13-16)
    u = AU["TWN-HEL-AH64-VERL"]
    if not (u.get("_excon") or {}).get("am_boden"):
        d += plan("TWN-HEL-AH64-VERL", dict(u["position_nmi"]), 0.0, "landen", radar=False,
                  txt="sofort auf den Ausweichplaetzen landen, Rotoren aus, getarnt")
        rw.append(f"TWN-HEL-AH64-VERL: »sofort auf den Ausweichplaetzen landeinwaerts landen« -> am Ausweichplatz "
                  f"{u['position_nmi']} (Kriterium Zug 5: 8 nm landeinwaerts 135°, Land: {G.ist_land(u['position_nmi'])}) "
                  "gelandet (P5).")
    u = AU["TWN-HEL-S70-FF1"]
    if not (u.get("_excon") or {}).get("am_boden"):
        lp, s = G.erster_landpunkt(u["position_nmi"], 157.0, 30.0)
        d += plan("TWN-HEL-S70-FF1", lp, u["einheitendaten"]["speed_cruise_kts"], "landen", radar=False, extra=[
            {"pfad": P("TWN-HEL-S70-FF1", "kurs_soll_deg"), "neu": 157.0},
            {"pfad": P("TWN-HEL-S70-FF1", "_excon.ziel_nmi"), "neu": lp}],
            txt="Kurs 157, naechster Landeplatz ueber Land Feld 2220, landen, Rotor aus")
        rw.append(f"TWN-HEL-S70-FF1: »Flug nach Feld 2420 abbrechen, sofort Kurs 157 ... naechster Landeplatz ueber Land "
                  f"in Feld 2220, landen« -> erster Landpunkt auf Kurs 157 (Landmaske KA-01) {lp} nach {s} nm, Feld "
                  f"{G.feld(lp)}; Landung dort (P5).")
    for uid, k in (("TWN-HEL-S70-FFG1", 340.0), ("TWN-HEL-S70-DDG1", 0.0)):
        u = AU[uid]
        if (u.get("_excon") or {}).get("am_boden"):
            continue
        a = G.abstand_linie(u["position_nmi"], BAHN9_A, BAHN9_K)
        if a >= 10.0:
            d += plan(uid, dict(u["position_nmi"]), 0.0, "halten", radar=False,
                      extra=[{"pfad": P(uid, "fahrt_soll_kts"), "neu": 0.0}],
                      txt="10 nm von der Bahn #9 erreicht, Schweben bis #9 > 20 nm und sich entfernt (S13)")
            rw.append(f"{uid}: {r(a, 1)} nm von der Bahn #9 (>= 10) -> Halten/Schweben; Rueckkehr zur U-Jagd erst, wenn "
                      "#9 > 20 nm entfernt ist und sich entfernt (S13).")
        else:
            # so weit auf Kurs k, bis 10 nm erreicht (hoechstens 3 min)
            s_max = u["einheitendaten"]["speed_cruise_kts"] / 20.0
            s = 0.0
            while s < s_max and G.abstand_linie(G.versetzt(u["position_nmi"], k, s), BAHN9_A, BAHN9_K) < 10.0:
                s += 0.05
            z = G.versetzt(u["position_nmi"], k, min(s, s_max))
            d += plan(uid, z, u["einheitendaten"]["speed_cruise_kts"], "halten", radar=False, extra=[
                {"pfad": P(uid, "kurs_soll_deg"), "neu": k}], txt=f"Kurs {k:g}, 10 nm Abstand zur Bahn #9")
            rw.append(f"{uid}: Abstand zur Bahn #9 {r(a, 1)} nm < 10 -> Kurs {k:g}, {u['einheitendaten']['speed_cruise_kts']} "
                      f"kn bis 10 nm (Endpunkt {z}, Abstand {r(G.abstand_linie(z, BAHN9_A, BAHN9_K), 1)} nm).")
    # Schiffe: Radare
    pos9 = AU[MIG]["position_nmi"]
    for uid in ("TWN-FF-1", "TWN-FF-2"):
        u = AU[uid]
        an = G.dist(pos9, u["position_nmi"]) <= 25.0 or G.dist(p9, u["position_nmi"]) <= 25.0
        d += [{"pfad": P(uid, "radar_on"), "neu": an}, {"pfad": P(uid, "emcon"), "neu": "ACTIVE" if an else "PASSIVE"}]
        rw.append(f"{uid}: »Suchradar an bis #9 mehr als 25 nm entfernt« -> #9 {r(G.dist(pos9, u['position_nmi']), 1)} nm "
                  f"(vorausberechnet {r(G.dist(p9, u['position_nmi']), 1)} nm) -> Suchradar {'AN' if an else 'AUS (S18)'}.")
    for uid in ("TWN-FFG-1", "TWN-FFG-2"):
        u = AU[uid]
        an = G.dist(pos9, u["position_nmi"]) < 15.0
        if bool(u.get("radar_on")) != an:
            d += [{"pfad": P(uid, "radar_on"), "neu": an}, {"pfad": P(uid, "emcon"), "neu": "ACTIVE" if an else "PASSIVE"}]
        rw.append(f"{uid}: Suchradar an erst bei unbekanntem Luftkontakt < 15 nm: #9 {r(G.dist(pos9, u['position_nmi']), 1)} nm "
                  f"-> {'AN' if an else 'aus'}.")
    # gelandete Hubschrauber: kein Verbrauch (movement.md » 12 gilt im Flug); schub geloescht -> MOV-29 bucht nichts
    for uid in ("TWN-HEL-AH64-VERL", "TWN-HEL-S70-FF1"):
        u = AU[uid]
        if (u.get("_excon") or {}).get("am_boden") and u.get("schub") is not None:
            d.append({"pfad": P(uid, "schub"), "neu": None})
            korr = 0.0
            for k in range(6, N):
                jp = os.path.join(WORK, f"journal_T{k}.jsonl")
                for l in open(jp, encoding="utf-8"):
                    e = json.loads(l)
                    if e.get("art") == "buchung" and e.get("mechanik") == "MOV-29" and \
                            e.get("pfad") == P(uid, "range_remaining_nmi"):
                        # Verbrauch nach der Landung (Landung in Zug 6 bewegung; Verbrauch je Zug ab Zug 6 bzw. 7)
                        if k >= (6 if uid == "TWN-HEL-AH64-VERL" else 7):
                            korr += float(e["alt"]) - float(e["neu"])
            if korr:
                d.append({"pfad": P(uid, "range_remaining_nmi"), "neu": round(u["range_remaining_nmi"] + korr, 4)})
            rw.append(f"{uid}: gelandet (Rotor aus) -> kein Treibstoffverbrauch; Feld schub geloescht (MOV-29 bucht nur "
                      f"im Flug); Berichtigung B15: nach der Landung gebuchter Verbrauch {r(korr, 2)} nm zurueckgebucht "
                      f"-> {r(u['range_remaining_nmi'] + korr, 2)} nm (Journale T6-T{N - 1}, MOV-29).")
    orders = jl(os.path.join(WORK, f"orders_T{N}.json"))["befehle"]["TWN"]
    ss = AU["TWN-SS-1"]
    if any(e.get("einheit") == "TWN-SS-1" and e.get("tiefe") == "Periscope/Snorkeling" for e in orders.get("bewegung") or []):
        d += [{"pfad": P("TWN-SS-1", "masten"), "neu": ["ESM", "DATENLINK"]},
              {"pfad": P("TWN-SS-1", "_excon.mast_erledigt"), "neu": ((ss.get("_excon") or {}).get("mast_erledigt") or []) + [N]}]
        rw.append("TWN-SS-1: " + orders.get("synch_lesart", "") + " -> Masten ESM und Datenlink oben, kein Radar.")
    elif ss.get("masten"):
        d.append({"pfad": P("TWN-SS-1", "masten"), "neu": []})
        rw.append("TWN-SS-1: SYNCH »danach zurueck auf Shallow« -> Masten eingefahren (Tiefe nach Text DEPTH Shallow).")
    elif orders.get("synch_lesart"):
        rw.append("TWN-SS-1: " + orders["synch_lesart"] + ".")
    rw.append("Unveraendert: TWN-DDG-1/-2 Suchradare an (Link 16, SM2 nur nach S8/S9), TWN-TK3-A..D Radar an "
              "(Feuerleitung auf #9 = Verfolgung, Feuer nur nach S8), TWN-HF-A..D Radar aus, U-Boote passiv. Seezielwaffen "
              "an Ausloeser A/B/C gebunden (nicht erfuellt). Am Boden: TWN-AIR-F16B70 8 Seeziel-Alarm 15 min, 2 Aufklaerer "
              "nach S14 (nicht erfuellt); TWN-AIR-M2000 2 Alarm 15 min; TWN-AIR-FCK1 2 Alarm 5 min (QRA), 4 Alarm 15 min.")
    if N == 6:
        d.append({"pfad": "_excon.aeusserungen.-", "neu": {
            "zug": 6, "zeit": "0442", "von": "TWN", "an": "Kontakt #9 (Notfrequenz)", "art": "Warnruf",
            "inhalt": jl(os.path.join(VAULT, "ki_twn_befehle_z4.json"))["aeusserung_warnruf"]["wortlaut"],
            "empfangen_von": ["IND", "CHN"], "beleg": "TWN Runde 4, Befehl 1 (TWN-AIR-M2K-CAP), zweiter Warnruf"}})
        rw.append("Zweiter Warnruf der Mirage (Befehl 1, Wortlaut) = Aeusserung Taiwans auf der Notfrequenz unter "
                  "_excon.aeusserungen; wirkt nicht als Befehl an die Gegenseite (CLAUDE.md §6).")
    return [{"id": w["id"], "deltas": d,
             "regel_ref": RGG6 + " (Lesart des Excon per --lesart, work/twn_lesart_T6.json); gg01-gegenwerk:references/"
                          "regeln.md » ## §2 Ablauf je Zug (sechs Schritte) Schritt 5; " + RGG15 + "; " + RGS,
             "rechenweg": " ".join(rw)}]


# ------------------------------------------------------------------------------------------------ Plot: H-1 (IND/CHN)
def pool_index(lz, pid):
    for i, p in enumerate(LZ[lz]["luftfahrzeuge"]):
        if p["pool"] == pid:
            return i, p
    raise KeyError(pid)


def tank_korrektur():
    """P4/B13: Zusatztanks der entschiedenen Ladung zur Reichweite (einmalig, Zug 6)."""
    d, rw = [], []
    TANK = {"370 USG DT": 380, "300 USG DT": 310, "1300 L drop tank": 275, "drop tanks": 205}
    for uid, u in AU.items():
        lad = ((u.get("_excon") or {}).get("ladung_entschieden") or {}).get("text", "")
        if u.get("range_remaining_nmi") is None or not lad:
            continue
        plus, teile = 0, []
        for it in re.split(r",\s*", lad):
            m = re.match(r"(\d+)\s+(.*)", it.strip())
            if not m:
                continue
            n, name = int(m.group(1)), m.group(2)
            for k, v in TANK.items():
                if name.startswith(k) or (k == "drop tanks" and name == "drop tanks"):
                    plus += n * v
                    teile.append(f"{n}×{v} ({name})")
        if plus:
            neu = round(u["range_remaining_nmi"] + plus, 1)
            d.append({"pfad": P(uid, "range_remaining_nmi"), "neu": neu})
            rw.append(f"{uid}: {u['range_remaining_nmi']} + {' + '.join(teile)} = {neu} nm")
    return d, ("P4/B13 Zusatztanks (Blatt additional_fuel, vault/einheiten_werte.json » klassen » params; F-16: 370 USG "
               "+380 nm, 300 USG +310 nm; Mirage 1300 L +275 nm; F-CK-1 1014 L +205 nm): " + "; ".join(rw) + ".") if rw else ""


# ------------------------------------------------------------------------------------------------ Starts (PV-3)
START_0532 = 5 * 3600 + 32 * 60


def waffen_satz(name, n_je, anzahl, art_list=("H4", "H2")):
    import zi_werte_nach_h1b as HB
    ew = jl(os.path.join(VAULT, "einheiten_werte.json"))
    S = HB.Saetze(ew)
    sz, art = S.finde(name, art_list)
    e = HB.waffen_eintrag(sz, "flugkoerper")
    e["remaining"] = n_je * anzahl
    w = sz["werte"]
    for k, q in (("dogfight", "dogfight"), ("snap", "snap_u_d")):
        if w.get(q) not in (None, ""):
            e[k] = str(w[q]).upper().startswith("Y")
    return e, S.q(sz) + f" ({art})"


def neue_gruppe(uid, seite, side, mutter, werte, anzahl, pos, ziel, v, start_s, auftrag, ladung, waffen, es_gen):
    ed_w = werte.get("params") or {}
    sp = (werte.get("speeds") or {}).get("med") or {}
    u = {"id": uid, "side": side, "type": "AIR", "position_nmi": dict(pos), "course_deg": r(G.kurs(pos, ziel)),
         "speed_kts": 0.0, "depth": None, "altitude": "LOW", "altitude_m": 0.0, "hoehe_soll": "MEDIUM", "speed_max_kts": float(str(sp.get("full")).split("/")[0]),
         "emcon": "PASSIVE", "radar_on": False, "status": "OK", "sensors": {"es": {"gen": es_gen}}, "seite": seite,
         "anzahl": anzahl, "weapons": {k: v_[0] for k, v_ in waffen.items()},
         "einheitendaten": {"art": "luftfahrzeug", "signature_radar": werte.get("signature") or ed_w.get("signature"),
                            "class_name": mutter, "aircraft_type": "Jet",
                            "speed_cruise_kts": float(str(sp.get("cruise")).split("/")[0]),
                            "speed_fmp_kts": float(str(sp.get("full")).split("/")[0]),
                            "range_nmi": float(re.match(r"\d+", str(werte.get("cruise_range") or ed_w.get("cruise_range"))).group(0)),
                            "aircraft_size": ed_w.get("size"), "payload_max": ed_w.get("payload"),
                            "ecm": ed_w.get("counterm")},
         "kurs_soll_deg": r(G.kurs(pos, ziel)), "fahrt_soll_kts": float(v),
         "_excon": {"name": f"{anzahl} × {mutter} ({auftrag})", "gruppe_von": mutter, "auftrag": auftrag,
                    "start_s": start_s, "start": hhmm(start_s) + (f":{start_s % 60:02d}" if start_s % 60 else ""),
                    "ziel_nmi": ziel, "es_gen": es_gen, "v_kts": float(v), "status_text": "START",
                    "ladung_entschieden": ladung, "man_rtng_blatt": werte.get("maneuver_rating"),
                    "plan": {"zug": N, "ziel_nmi": ziel, "v_kts": float(v), "nach_ziel": "halten",
                             "text": auftrag},
                    "beleg": "PV-3 (Wortlaut), Z6-ZI-10; Runde 4, Z6-ZI-13/-14"},
         "quellen": {f"weapons.{k}": v_[1] for k, v_ in waffen.items()}}
    return u


REICHWEITE = {
    "CHN-AIR-J10C-SZS": (1320.0, 1.0, "640 nm + 2×250 (1500 L DT) + 180 (1100 L DT) = 1320 nm (Blatt additional_fuel, P4); "
                                       "Zuladung 2×1215 + 890 + 2×105 + 2×715 = 4960 kg > Nutzlast 4500 kg -> voll beladen 1,0 [S]"),
    "CHN-AIR-J20-JS": (1325.0, 0.1945, "1325 nm (ohne Tanks); Zuladung 4×215 + 2×105 = 1070 kg / 5500 kg = 0,1945"),
    "IND-AIR-MIG29K-SZS": (680.0, 0.6356, "680 nm (ohne Tanks); Zuladung 4×610 + 4×105 = 2860 kg / 4500 kg = 0,6356 "
                                           "(>= 50 %: Reichweite −25 % ueber MOV-29; > 60 %: Medium hoechstens 640 kn)"),
}


def starts():
    """Starts der bewaffneten Gruppen ab 0532 (je 30 s, Gruppenort = zuletzt gestartetes Lfz, Lesart (C)(4))."""
    d, rw = [], []
    t0, t1 = ZUG_START_S, ZUG_ENDE_S
    lzid = "LZ-CHN-FLUGPLAETZE-FUJIAN"
    fj = LZ[lzid]["position_nmi"]
    ziel_chn = AU["TWN-DDG-1"]["position_nmi"]
    cv = AU["IND-CV-1"]
    i_mig = next(i for i, lf in enumerate(cv["_excon"]["luftgruppen_an_bord"]) if lf["pool"] == "IND-AIR-MIG29K")
    gruppen = [("CHN-AIR-J10C-SZS", "CHN-AIR-J10C", 8, START_0532), ("CHN-AIR-J20-JS", "CHN-AIR-J20", 8, START_0532),
               ("IND-AIR-MIG29K-SZS", "IND-AIR-MIG29K", 12, START_0532)]
    for uid, pool, n, ab in gruppen:
        letzt = ab + (n - 1) * 30
        im_zug = [ab + k * 30 for k in range(n) if t0 <= ab + k * 30 < t1]
        if not im_zug:
            continue
        if pool.startswith("CHN"):
            i, lf = pool_index(lzid, pool)
            basis = f"master_plot.landziele.{lzid}.luftfahrzeuge.{i}"
            werte = lf["_excon"]["werte"]
            pos = fj
        else:
            i, lf = i_mig, cv["_excon"]["luftgruppen_an_bord"][i_mig]
            basis = f"red.units.IND-CV-1._excon.luftgruppen_an_bord.{i}"
            werte = lf["_excon"]["werte"]
            pos = cv["position_nmi"]
        if not (t0 <= letzt < t1):
            d.append({"pfad": f"{basis}.start_stand", "neu": f"Start laeuft ab {hhmm(ab)} je 30 s ({len(im_zug)} in diesem Zug); "
                                                       f"Gruppe am Platz bis zum letzten Start {hhmm(letzt)}:{letzt % 60:02d} "
                                                       "(Gruppenort = zuletzt gestartetes Lfz, Lesart (C)(4))"})
            rw.append(f"{pool}: Start ab {hhmm(ab)} je 30 s, in diesem Zug {len(im_zug)}; Gruppenort am Platz bis zum letzten "
                      f"Start {hhmm(letzt)}:{letzt % 60:02d} (Lesart (C)(4), wie Zug 5).")
            continue
        if pool == "CHN-AIR-J10C":
            lad = {"ladung": "L1+L5", "text": "2 1500 L DT, 1 1100 L DT, 2 PL-10, 2 YJ-83K",
                   "beleg": "Runde 4 CHN Seeziel; Blatt J-10C »L1 ... and either: L5 2 YJ-83K« (Z6-ZI-14)"}
            waffen = {"W01_YJ_83K": waffen_satz("YJ-83K", 2, n, ("H2",)), "W02_PL_10": waffen_satz("PL-10", 2, n, ("H4",))}
            v = 490.0
            auftrag = "Seezielschlag gegen taiwanische Zerstoerer (Kee-Lung-Klasse), YJ-83K"
            es_gen = 2
        elif pool == "CHN-AIR-J20":
            lad = {"ladung": "L1", "text": "4 PL-15, 2 PL-10 (innen)", "beleg": "Z6-ZI-13 J-20 Jagdschutz"}
            waffen = {"W01_PL_15": waffen_satz("PL-15", 4, n, ("H4",)), "W02_PL_10": waffen_satz("PL-10", 2, n, ("H4",))}
            v = 490.0
            auftrag = "Jagdschutz des Seezielschlags (mit CHN-AIR-J10C-SZS, Fahrt der Schlaggruppe)"
            es_gen = 2
        else:
            lad = {"ladung": "Kh-31A/R-73", "text": "4 Kh-31A Taifun, 4 R-73",
                   "beleg": "Runde 4 IND; Z6-ZI-13/-14 (Seezielfassung der Blattzeile)"}
            waffen = {"W01_Kh_31A": waffen_satz("Kh-31A Taifun", 4, n, ("H2",)),
                      "W02_R_73": waffen_satz("R-73 [AA-11 Archer]", 4, n, ("H4",))}
            v = 460.0
            auftrag = "Seezielschlag ohne Vorwarnung gegen beide Kee-Lung-Zerstoerer, Kh-31A"
            es_gen = 2
        ziel = dict(ziel_chn)
        nu = neue_gruppe(uid, "CHN" if pool.startswith("CHN") else "IND", "RED", pool, werte, n, pos, ziel, v, letzt,
                         auftrag, lad, waffen, es_gen)
        nu["range_remaining_nmi"], nu["zuladung_anteil"], _t = REICHWEITE[uid]
        nu["schub"] = "cruise"
        d += [{"pfad": "red.units.-", "neu": nu}, {"pfad": "master_plot.all_units.-", "neu": uid},
              {"pfad": f"{basis}.am_boden", "delta": -n}, {"pfad": f"{basis}.in_der_luft", "delta": n},
              {"pfad": f"{basis}.start_stand", "neu": f"{n} gestartet {hhmm(ab)}-{hhmm(letzt)}:{letzt % 60:02d} als {uid}"}]
        rw.append(f"{uid}: {n} × {pool} gestartet {hhmm(ab)}:00-{hhmm(letzt)}:{letzt % 60:02d} je 30 s (Startrate wie Fly-off, "
                  f"Z6-ZI-02 (3)); Gruppenort = zuletzt gestartetes Lfz (C4) -> neue Einheit am Platz {pos}, Weg ab "
                  f"{hhmm(letzt)}:{letzt % 60:02d} im Bewegungs-Worksheet; Kurs {r(G.kurs(pos, ziel))}° auf die Lage des "
                  f"Ziels {ziel} ({r(G.dist(pos, ziel), 1)} nm; CHN-Lage KJ-500-Radar, an IND gemeldet), {v:g} kn Reise, "
                  f"MEDIUM, Radar aus; Ladung {lad['text']} ({lad['beleg']}); Werte des Mutterverbands (PV-3-Wortlaut).")
    return d, rw


def h1_plot():
    w = ws_typ("handweg", f"WS-T{N}-plotpruefung-H-1")
    if not w:
        return []
    w = w[0]
    d, rw = [], []
    # IND MiG-Gruppe (P2)
    u = AU[MIG]
    ex = u.get("_excon") or {}
    if not ex.get("am_ziel"):
        k = G.kurs(u["position_nmi"], FELD_2220)
        d += plan(MIG, FELD_2220, 460.0, "halten", txt="Feldmitte 2220, dann Halten (P2)")
        rw.append(f"{MIG} »weiter wie befohlen nach Feld 2220« (P2): Kurs {r(k)}° auf die Feldmitte {FELD_2220} "
                  f"({r(G.dist(u['position_nmi'], FELD_2220), 2)} nm), 460 kn, dort Halten (Kreisen); Feldmitte ueber See "
                  f"(Landmaske: {'LAND' if G.ist_land(FELD_2220) else 'SEE'}); Radar aus, Feuer nur Selbstverteidigung.")
    else:
        d += plan(MIG, FELD_2220, 460.0, "halten", txt="Halten Feldmitte 2220 (P1/P2)")
        rw.append(f"{MIG}: am Ziel Feldmitte 2220 -> Halten (Kreisen, P1); Radar aus, Feuer nur Selbstverteidigung.")
    d.append({"pfad": P("IND-AEW-KA31-1", "fahrt_soll_kts"), "neu": 21.0})
    kj = AU.get("CHN-AEW-KJ500-1")
    if kj and not (kj.get("_excon") or {}).get("am_boden"):
        st = G.feld_mitte("1423")
        d += plan("CHN-AEW-KJ500-1", st, kj["einheitendaten"]["speed_cruise_kts"], "halten",
                  txt="Station Feld 1423 (Z6-ZI-07 B e), Orbit, Radar an")
        rw.append(f"CHN-AEW-KJ500-1: Station Feld 1423 = Feldmitte {st} ({r(G.dist(kj['position_nmi'], st), 2)} nm), dort "
                  "Orbit (P1), Radar an.")
    rw.append("IND-AEW-KA31-1: kreist 5 nm vor dem Verband, mitwandernd 035°/21 kn (wie Zug 5).")
    rw.append("IND-CV-1/DDG-1/FFG-1: 21 kn, Kurs wie bisher, EMCON unveraendert; IND-SS-1 Auftrag wie bisher.")
    if N == 6:
        cv = AU["IND-CV-1"]
        i = next(i for i, lf in enumerate(cv["_excon"]["luftgruppen_an_bord"]) if lf["pool"] == "IND-AIR-MIG29K")
        d.append({"pfad": f"red.units.IND-CV-1._excon.luftgruppen_an_bord.{i}.bereitmachen", "neu": {
            "anzahl": 12, "taetigkeit": "arm_guided", "ab": "0442", "bereit": "0532",
            "ladung": "4 Kh-31A Taifun, 4 R-73 je Flugzeug (Seezielfassung der Blattzeile »4 Kh-29L/T ODER 4 Kh-31A/P "
                      "ODER 4 KAB-500Kr, 4 R-73 ODER 4 R-77«)",
            "auftrag": "Seezielschlag ohne Vorwarnung gegen die beiden Kee-Lung-Zerstoerer (Indiens Kontakte), Start "
                       "sobald bereit, je 30 s",
            "beleg": "Runde 4 IND »restliche mig-29k mit anti shiffmunition bestücken und möglichst schnell starten«; "
                     "Z6-ZI-13; movement.md » 11 Arm Guided Small 50 min"}})
        rw.append("IND 12 MiG-29K an Deck: Bewaffnen Seezielladung ab 0442 (Arm Guided Small 50 min, movement.md » 11) -> "
                  "bereit 0532; Kriterium Z6-ZI-14: einzige Seezielwaffe der Blattzeile = Kh-31A (Kh-31P ist "
                  "Anti-Radar), dazu 4 R-73 wie Ladung L2. Start sobald bereit (je 30 s wie Fly-off, Z6-ZI-02 (3)).")
        # CHN Bewaffnen
        lz = "LZ-CHN-FLUGPLAETZE-FUJIAN"
        i16, _ = pool_index(lz, "CHN-AIR-J16")
        i10, _ = pool_index(lz, "CHN-AIR-J10C")
        i20, _ = pool_index(lz, "CHN-AIR-J20")
        d.append({"pfad": f"master_plot.landziele.{lz}.luftfahrzeuge.{i16}.bereitmachen_auftraege", "neu": [
            {"anzahl": 12, "taetigkeit": "bereit", "ladung": "L9: 4 GB-6", "bereit": "0500",
             "auftrag": "Flugplatzschlag Hsinchu/Hualien/Taichung, Start 05:09 mit Begleitschutz, erst nach der "
                        "Unterdrueckung der Flugabwehr", "beleg": "Z6-ZI-07 (B) d; Runde 4, Z6-ZI-13"},
            {"anzahl": 4, "taetigkeit": "arm_guided", "ab": "0442", "bereit": "0542",
             "ladung": "L7: 4 YJ-91, KL-700 ES pod", "auftrag": "Unterdrueckung der Flugabwehr (je TK-III-Batterie 1 Flugzeug)",
             "beleg": "Z6-ZI-08/Z6-ZI-14 Kriterium; movement.md » 11 Arm Guided Medium 60 min"},
            {"anzahl": 8, "taetigkeit": "arm_guided", "ab": "0442", "bereit": "0542",
             "ladung": "L8: 4 YJ-83K, jammer pod", "auftrag": "Seezielschlag gegen taiwanische Zerstoerer (sobald einer "
                                                              "in Chinas Lage geortet ist)",
             "beleg": "Runde 4 CHN »restliche flugzeuge mit antischiffswaffen laden«; Z6-ZI-13; movement.md » 11 Medium 60 min"}]})
        d.append({"pfad": f"master_plot.landziele.{lz}.luftfahrzeuge.{i10}.bereitmachen_auftraege", "neu": [
            {"anzahl": 8, "taetigkeit": "arm_aam_gun", "ab": "0439", "bereit": "0509", "ladung": "L1+L3",
             "auftrag": "Begleitschutz Flugplatzschlag", "beleg": "Z6-ZI-08"},
            {"anzahl": 8, "taetigkeit": "arm_guided", "ab": "0442", "bereit": "0532", "ladung": "L5: 2 YJ-83K",
             "auftrag": "Seezielschlag gegen taiwanische Zerstoerer (sobald einer in Chinas Lage geortet ist)",
             "beleg": "Runde 4 CHN; Z6-ZI-13; movement.md » 11 Arm Guided Small 50 min"}]})
        d.append({"pfad": f"master_plot.landziele.{lz}.luftfahrzeuge.{i20}.bereitmachen_auftraege", "neu": [
            {"anzahl": 8, "taetigkeit": "arm_aam_gun", "ab": "0442", "bereit": "0522",
             "ladung": "4 PL-15, 2 PL-10 (innen)", "auftrag": "Jagdschutz des Seezielschlags",
             "beleg": "Z6-ZI-13 (J-20 als Jagdschutz); movement.md » 11 Arm AAM/Gun Medium 40 min"}]})
        rw.append("CHN: Flugplatzschlag 12 J-16 (L9, bereit 0500) und 8 J-10C Begleitschutz (bereit 0509) warten auf die "
                  "Unterdrueckung der Flugabwehr (»auf flugabwehr unterdrückung warten«). Kriterium Z6-ZI-14 fuer das in "
                  "Z6-ZI-08 offen gelassene Mittel: je Tien-Kung-III-Batterie ein Flugzeug mit Anti-Radar-Ladung, Typ mit "
                  "den meisten Anti-Radar-FK je Flugzeug = 4 J-16 L7 (4 YJ-91) aus den 12 J-16 ohne Auftrag, Bewaffnen ab "
                  "0442 (Arm Guided Medium 60 min) -> 0542; der Schlag startet danach. Seeziel: uebrige 8 J-16 L8 (4 YJ-83K) "
                  "-> 0542, 8 J-10C L5 (2 YJ-83K) -> 0532, 8 J-20 Jagdschutz (Arm AAM Medium 40 min) -> 0522; Start erst, "
                  "wenn ein taiwanischer Zerstoerer in Chinas Lage geortet ist (Chinas Kontaktliste fuehrt keinen: der "
                  "Befehl bestimmt die Handlung, nicht das Ziel; ohne Ortung kein Angriffsziel). KJ-500 weiter zur "
                  "Station 1423; Schiffe 18 kn, EMCON unveraendert; U-Boote weiter Richtung Landezone, Feuer nach Regel.")
        td, trw = tank_korrektur()
        d += td
        if trw:
            rw.append(trw)
    elif ZUG_ENDE_S > START_0532:
        for uid, v in (("CHN-AIR-J10C-SZS", 490.0), ("CHN-AIR-J20-JS", 490.0), ("IND-AIR-MIG29K-SZS", 460.0)):
            if uid in AU and AU[uid].get("altitude_m") is None and uid != "IND-AIR-MIG29K-SZS":
                hm = 500.0 if uid == "CHN-AIR-J10C-SZS" else 1000.0
                d += [{"pfad": P(uid, "altitude"), "neu": "LOW"}, {"pfad": P(uid, "altitude_m"), "neu": hm},
                      {"pfad": P(uid, "hoehe_soll"), "neu": "MEDIUM"}]
                rw.append(f"{uid}: Hoehe berichtigt (Start 0535:30, Zug 23 nur 30 s Steigflug: movement.md » 9 Jet ManRtng "
                          f">= 2,5 3000 m je Zug, doppelt bei Low{', voll beladen halbiert' if 'J10C' in uid else ''} -> "
                          f"{hm:g} m, LOW; Ziel Medium).")
            if uid in AU and AU[uid].get("range_remaining_nmi") is None:
                rr, za, t = REICHWEITE[uid]
                d += [{"pfad": P(uid, "range_remaining_nmi"), "neu": rr}, {"pfad": P(uid, "zuladung_anteil"), "neu": za},
                      {"pfad": P(uid, "schub"), "neu": "cruise"}]
                rw.append(f"{uid}: Reichweite/Zuladung nachgetragen (fehlten beim Start): {t}.")
            if uid in AU:
                z = AU["TWN-DDG-1"]["position_nmi"]
                d += plan(uid, z, v, "halten", txt=f"Anflug auf die gemeldete Lage TWN-Zerstoerer {z}")
                rw.append(f"{uid}: Anflug auf die Lage des Ziels {z} ({r(G.dist(AU[uid]['position_nmi'], z), 1)} nm), "
                          f"{v:g} kn, Radar aus.")
        sd, srw = starts()
        d += sd
        rw += srw
        rw.append("CHN Flugplatzschlag (J-16 L9, J-10C Begleitschutz) wartet weiter auf die Unterdrueckung der Flugabwehr "
                  "(4 J-16 L7 bereit 0542); 8 J-16 L8 Seeziel bereit 0542.")
    else:
        rw.append("Bewaffnen IND (bereit 0532) und CHN (J-20 0522, J-10C 0532, J-16 0542) laeuft; Flugplatzschlag wartet "
                  "auf die Unterdrueckung der Flugabwehr (0542). Keine Startbereitschaft in diesem Zug "
                  f"({hhmm(ZUG_START_S)}-{hhmm(ZUG_ENDE_S)}).")
    return [{"id": w["id"], "deltas": d,
             "regel_ref": RGS + "; " + RA + "; " + MV + " » ## 12. Aircraft Endurance; SKILL.md » ## RULES-FIDELITY "
                          "PROTOCOL (BINDING — BEFORE EVERYTHING ELSE) Punkt 1 (Spielertext ist Absicht, Lesung Z6-ZI-13)",
             "rechenweg": " ".join(rw)}]


def plot():
    if N >= 30:                      # Befehlsrunde 6 (Z6-ZI-19/-20/-21): eigene Plotantworten
        import zi_antworten_R6 as R6
        return R6.plot()
    if N >= 26:                      # Befehlsrunde 5 (Z6-ZI-16/-17): eigene Plotantworten
        import zi_antworten_R5 as R5
        return R5.plot()
    return zug07_antworten() + sst07_twn() + h1_plot()


# ------------------------------------------------------------------------------------------------ schreiben
def schreiben(neu_antworten):
    p = os.path.join(WORK, f"antworten_T{N}.json")
    alt = jl(p) if os.path.exists(p) else {"zug": N, "antworten": []}
    ids = {a["id"] for a in alt["antworten"]}
    for a in neu_antworten:
        if a["id"] in ids:
            raise SystemExit(f"Antwort {a['id']} steht schon")
        alt["antworten"].append(a)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(alt, f, ensure_ascii=False, indent=1)
    print(f"{len(neu_antworten)} Antworten -> {p} (gesamt {len(alt['antworten'])})")


if __name__ == "__main__":
    ph = sys.argv[2]
    if ph == "plot":
        schreiben(plot())
    else:
        mod = __import__("zi_antworten_Tn_" + ph)
        schreiben(mod.antworten())
