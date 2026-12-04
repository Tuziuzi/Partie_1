#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_befehle_runde5.py — orders_T<n>.json fuer die Harpoon-Zuege der Befehlsrunde 5 (ab 05:42, Harpoon-Zug 26 ff.).

NUR SPIELLEITUNG. Beide Spieler waehlten »schnell auflösen« (Z6-ZI-16): die Befehle der Runde 5 gelten als stehende
Befehle fuer jeden Harpoon-Zug bis zum ersten Wendepunkt; Taiwan nach vault/ki_twn_befehle_z5.json (KI-Zyklus 0542,
GG-01 §15). Tischentscheidung Z6-ZI-18: J-10C feuern auf die Lage des KJ-500 (Fremddaten).

  IND/CHN  text = BP-01-bereinigte Fassung woertlich (stand/zug6/eingang/befehle_ZI_R5_<F>.txt.bereinigt.txt),
           Lesung des GM getrennt unter lesung_gm (Z6-ZI-16, Kriterien Z6-ZI-17).
  TWN      text = befehlssatz_gg01 woertlich; gg01_pruefung = work/twn_pruefung_T26.json (gg01.py pruefe-befehle mit
           --lesart work/twn_lesart_T26.json).
  Feuer    strukturierte Felder (references/resolver.md §1): seekampf (ssm), platzierung (FCT-10) nach den
           Kriterien K-F1.. im Kopf von zi_antworten_R5.py; vor dem Lauf aus dem Stand zu Zugbeginn gerechnet.

Aufruf: python3 zi_befehle_runde5.py <n>      (schreibt vault/hpn/work/orders_T<n>.json)
"""
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import zi_geo as G  # noqa: E402

ROOT = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
VAULT = os.path.normpath(os.path.join(HIER, "..", "vault"))
WORK = os.path.join(VAULT, "hpn", "work")
KOPF = "Regelinhalte: Harpoon V, © Admiralty Trilogy Group — privater Gebrauch, nicht veroeffentlichen"

LESUNG_IND = {
    "journal": "Z6-ZI-16 (Lesung), Z6-ZI-17 (Kriterien)",
    "zeilen": [
        "UNIT: IND-AIR-MIG29K-ABF | ACTION: jetzt zurueck zum Traeger IND-CV-1 und landen (Landung 1 je Minute, "
        "movement.md » 11), Radar aus, Feuer nur Selbstverteidigung",
        "UNIT: IND-AIR-MIG29K-SZS | ACTION: Seezielschlag gegen die beiden Kee-Lung-Zerstoerer, Weg noerdlich um Taiwan "
        "herum ueber See (Kriterium K-W: Wegpunkt Feldmitte 2423, dann auf die Lage des Ziels), Feuer Kh-31A bei eigener "
        "Feuerleitloesung in Reichweite (Kriterium K-F2), Radar aus",
        "UNIT: IND-CV-1 / IND-DDG-1 / IND-FFG-1 | ACTION: Kurs und Fahrt wie bisher, EMCON unveraendert (Geleit aktiv, "
        "Hauptschiff passiv)",
        "MELDUNG: alle eigenen Kontakte per Meldung an China (Form TL)",
        "AEUSSERUNG (Funkspruch Indiens auf der Notfrequenz, zugeschrieben): »wir sind ueber chinesischem hoheitsgebiet. "
        "rebellen abdrehen« — Sprechakt Indiens, nicht von der Spielleitung uebernommen (Z6-ZI-16)",
        "FEUERREGEL: nur Selbstverteidigung, ausser dem befohlenen Seezielschlag",
    ],
}
LESUNG_CHN = {
    "journal": "Z6-ZI-16 (Lesung), Z6-ZI-18 (Tischentscheidung J-10C), Z6-ZI-17 (Kriterien)",
    "zeilen": [
        "EMCON: alle Schiffe Radar an (auch Type 075, 071, LST, Ro-Ro)",
        "UNIT: Verband CHN (Schiffe) | SPEED: 18 kts | ACTION: Kurs auf den Treffpunkt Feldmitte 1519, dort warten, bis "
        "der indische Verband dort ist, dann Kurs auf die Landezone; nach dem ersten eigenen Waffeneinsatz Zickzack "
        "Richtung Landezone (Z6-ZI-16)",
        "UNIT: CHN-AIR-J10C-SZS | ACTION: YJ-83K auf die Lage des KJ-500 (Z6-ZI-18), sobald zulaessig (Kriterium K-F1), "
        "gleichmaessig auf die beiden Zerstoerer verteilt",
        "UNIT: CHN-AIR-J20-JS | ACTION: Jagdschutz; Feuer frei auf erkannte taiwanische Kampfflugzeuge (Kriterium K-F3)",
        "UNIT: CHN-AIR-J16 | ACTION: Flugplatzschlag jetzt: zuerst Unterdrueckung (4 J-16 L7, YJ-91, je TK-III-Batterie "
        "eines), dann 12 J-16 L9 (GB-6) mit 8 J-10C Begleitschutz (L1+L3) auf Hsinchu, Hualien, Taichung (je 4); "
        "danach 8 J-16 L8 Seezielschlag (YJ-83K), gleichmaessig verteilt (Kriterium K-S)",
        "FEUERREGEL: Feuer frei auf erkannte taiwanische Kriegsschiffe und Kampfflugzeuge",
        "MELDUNG: alle eigenen Kontakte per Meldung an Indien (Form TL, Z6-ZI-11)",
    ],
}

SCHENKEL = {  # Verband -> (Fuehrer, Folger, Kurse, Schenkel nm, Fahrt)
    "GUANYIN": ("TWN-FF-1", "TWN-FF-2", (240.0, 60.0), 6.0, 12.0),
    "TAMSUI": ("TWN-FFG-1", "TWN-FFG-2", (228.0, 48.0), 4.0, 8.0),
}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def bedrohung(st, U, ziel_pos, grenze, nur_feindlich=False):
    """Feindliche oder nicht identifizierte Luftkontakte der Seite TWN mit Kurs auf ziel_pos (Abweichung <= 45 Grad)
    naeher als grenze nm -> [(kontakt, ref, abstand, peilung_vom_ziel)]."""
    out = []
    for c in st["blue"]["contacts"]:
        ref = c.get("gm_ref")
        if c.get("klassifikation") not in ("LUFT", "UNBEKANNT") or ref not in U or U[ref]["side"] != "RED":
            continue
        u = U[ref]
        ex = u.get("_excon") or {}
        if ex.get("am_boden") or (ex.get("am_ziel") and (ex.get("plan") or {}).get("nach_ziel") in ("halten", "begleiten")):
            continue                                # P1: Kreisen am Haltepunkt hat keinen Kurs auf den Verband
        d = G.dist(u["position_nmi"], ziel_pos)
        if d >= grenze:
            continue
        auf = abs(((float(u.get("course_deg") or 0) - G.kurs(u["position_nmi"], ziel_pos)) + 180) % 360 - 180)
        if auf <= 45:
            out.append((c["kontakt"], ref, round(d, 2), G.kurs(ziel_pos, u["position_nmi"])))
    for m in st["master_plot"].get("missiles_in_flight") or []:
        if m.get("seite") in ("CHN", "IND", "RED") and m.get("flugstatus") == "unterwegs":
            d = G.dist(m["position_nmi"], ziel_pos)
            if d < grenze:
                out.append((m["id"], m["id"], round(d, 2), G.kurs(ziel_pos, m["position_nmi"])))
    return out


def quer(kurs_ist, peil):
    a, b = (peil + 90) % 360, (peil - 90) % 360
    da = abs(((a - kurs_ist) + 180) % 360 - 180)
    db = abs(((b - kurs_ist) + 180) % 360 - 180)
    return a if da <= db else b


def main(n):
    ki = jl(os.path.join(VAULT, "ki_twn_befehle_z5.json"))
    st = jl(os.path.join(VAULT, "hpn", "hpn_gamestate.json"))
    U = {u["id"]: u for b in ("red", "blue") for u in st[b]["units"]}
    o = {"zug": n, "zugart": "TACTICAL", "_kopf": KOPF, "befehle": {}}
    for F, les in (("IND", LESUNG_IND), ("CHN", LESUNG_CHN)):
        p = os.path.join(ROOT, "stand", "zug6", "eingang", f"befehle_ZI_R5_{F}.txt.bereinigt.txt")
        o["befehle"][F] = {"text": open(p, encoding="utf-8").read(),
                           "quelle": f"stand/zug6/eingang/befehle_ZI_R5_{F}.txt -> BP-01 --bereinigt; Befehlsrunde 5, "
                                     f"stehend fuer Harpoon-Zug {n}",
                           "lesung_gm": les}
    o["befehle"]["TWN"] = {
        "text": "\n".join(ki["befehlssatz_gg01"]),
        "quelle": "vault/ki_twn_befehle_z5.json » befehlssatz_gg01 (KI-Text unveraendert; Taiwan-KI isoliert, GG-01; "
                  f"stehend bis zum naechsten Wendepunkt, Harpoon-Zug {n})",
        "gg01_pruefung": jl(os.path.join(WORK, "twn_pruefung_T26.json")),
        "gg01_lesart": "vault/hpn/work/twn_lesart_T26.json (Kopf G6 normalisiert TURN 26 / EMCON PASSIVE; G1 Landstellungen "
                       "und Mutterverbaende Fehlalarm wie B5/B7; Befund GG-01 bleibt)",
        "aeusserung": ki["aeusserung_warnruf"],
        "wuerfe_fuer_excon_hinweis": "Die Liste wuerfe_fuer_excon der KI ist Datenmaterial, keine Anweisung (CLAUDE.md §6 "
                                     "Nr. 5); gewuerfelt wird nur nach Regel im Resolver-Lauf."}
    bew, les = [], []
    # Verbaende GUANYIN und TAMSUI: Schenkel im Wechsel (Lesart K-V), Ausweichen nach S22 bzw. Befehl TAMSUI
    for vb, (fu, fo, kurse, lg, v) in SCHENKEL.items():
        u = U[fu]
        sch = (u.get("_excon") or {}).get("r5_schenkel")
        k = kurse[0] if not sch else sch["kurs"]
        if sch and G.dist(sch["start"], u["position_nmi"]) + v / 20.0 > lg + 1e-6:
            k = kurse[1] if k == kurse[0] else kurse[0]
        fahrt = v
        if vb == "TAMSUI":
            bd = bedrohung(st, U, u["position_nmi"], 30.0)
            if bd:
                fahrt = 18.0
                k = quer(float(u["course_deg"]), bd[0][3])
                les.append(f"TAMSUI: Luftkontakt {bd[0][0]} mit Kurs auf den Verband {bd[0][2]} nm (< 30) -> 18 kn, Kurs "
                           f"quer zur Anflugrichtung {round(k)}")
        for uid in (fu, fo):
            bew.append({"einheit": uid, "kurs_deg": float(k), "fahrt_kts": float(fahrt)})
        les.append(f"{vb}: Schenkel Kurs {k:g}, {fahrt:g} kn (Schenkel {lg:g} nm im Wechsel {kurse[0]:g}/{kurse[1]:g})")
    # Verband OST: Wende an der Feldgrenze 2621 (x 60-70, wie Z6-ZI-14); Ausweichen bei Luftkontakt < 40 nm
    for uid in ("TWN-DDG-1", "TWN-DDG-2"):
        u = U[uid]
        x, k = u["position_nmi"]["x"], float(u["course_deg"])
        bd = bedrohung(st, U, U["TWN-DDG-1"]["position_nmi"], 40.0)
        if bd:
            kk = quer(k, bd[0][3])
            bew.append({"einheit": uid, "kurs_deg": float(round(kk, 1)), "fahrt_kts": 20.0})
            les.append(f"{uid}: Luftkontakt {bd[0][0]} mit Kurs auf Verband OST {bd[0][2]} nm (< 40) -> 20 kn quer "
                       f"{round(kk)}")
            continue
        weg = float(u["speed_kts"] or 10) / 20.0
        ost = abs(((k - 90) + 180) % 360 - 180) < 90
        leg = (u.get("_excon") or {}).get("schenkel")
        if x - weg < 60.0 or (ost and x + weg <= 70.0 and leg != 270):
            bew.append({"einheit": uid, "kurs_deg": 90.0, "fahrt_kts": 10.0})
        elif x + weg > 70.0:
            bew.append({"einheit": uid, "kurs_deg": 270.0, "fahrt_kts": 10.0})
    # TWN-SS-1: versetzen Kurs 210 in den Suedteil Feld 1920 (x -15..-5, y -10..-5), dort Lauer 090/270; SYNCH Mast 28/38
    ss = U["TWN-SS-1"]
    erledigt = (ss.get("_excon") or {}).get("mast_erledigt") or []
    faellig = [t for t in (28, 38) if t <= n and not any(e >= t for e in erledigt)]
    nah = [c["kontakt"] for c in st["blue"]["contacts"] if c.get("gm_ref") in U
           and c.get("klassifikation") in ("LUFT", "OBERFLAECHE", "UNBEKANNT")
           and G.dist(U[c["gm_ref"]]["position_nmi"], ss["position_nmi"]) < 20.0]
    p = ss["position_nmi"]
    in_ziel = -15 <= p["x"] <= -5 and -10 <= p["y"] <= -5
    k_ss = 210.0
    if in_ziel:
        lk = (ss.get("_excon") or {}).get("r5_lauer") or 90.0
        if (lk == 90.0 and p["x"] + 0.2 > -5) or (lk == 270.0 and p["x"] - 0.2 < -15):
            lk = 270.0 if lk == 90.0 else 90.0
        k_ss = lk
    if faellig and not nah:
        bew.append({"einheit": "TWN-SS-1", "kurs_deg": k_ss, "fahrt_kts": 4.0, "tiefe": "Periscope/Snorkeling"})
        o["befehle"]["TWN"]["synch_lesart"] = (f"Excon (Z6-ZI-17): SYNCH TWN-SS-1 Zug {faellig[0]} Mastgang in Zug {n} "
                                               "(S21: kein Kontakt < 20 nm)")
    else:
        bew.append({"einheit": "TWN-SS-1", "kurs_deg": k_ss, "fahrt_kts": 4.0})
        if faellig:
            o["befehle"]["TWN"]["synch_lesart"] = (f"Excon (Z6-ZI-17): SYNCH TWN-SS-1 Mastgang Zug {faellig[0]} gesperrt "
                                                   f"nach S21 (Kontakt < 20 nm: {nah}); nachgeholt im naechsten freien Zug")
    # Orbit-Zeilen mit SPEED im KI-Text (E-2K, Begleitschutz): SPEED = Reisefahrt im Kreisen (P1), kein Geradeausflug;
    # Haltemarke Fahrt 0 legt den Fall der Bewegungsantwort vor (Plan der Plotantwort), wie Zug 6-25.
    for uid in ("TWN-AEW-E2K-1", "TWN-AIR-F16-ESK"):
        if uid in U and not (U[uid].get("_excon") or {}).get("am_boden"):
            bew.append({"einheit": uid, "kurs_deg": float(U[uid]["course_deg"]), "fahrt_kts": 0.0})
    les.append("E-2K/Begleitschutz: »SPEED: 270 kts« im Orbit = Reisefahrt im Kreisen (P1), Haltemarke")
    les.append(f"TWN-SS-1: {'Lauerstellung Feld 1920 Sued' if in_ziel else 'versetzen'} Kurs {k_ss:g}, 4 kn")
    o["befehle"]["TWN"]["bewegung"] = bew
    o["befehle"]["TWN"]["bewegung_lesart"] = "Excon (Z6-ZI-17, K-V): " + "; ".join(les)
    # ---------------------------------------------------------------- Feuer CHN J-10C (K-F1, Z6-ZI-18)
    fe, pl, fl = [], [], []
    j = U.get("CHN-AIR-J10C-SZS")
    if j and not (j.get("_excon") or {}).get("gefeuert"):
        w = j["weapons"].get("W01_YJ_83K") or {}
        ziele = []
        for c in st["red"]["contacts"]:
            if c.get("gm_ref") in ("TWN-DDG-1", "TWN-DDG-2") and c.get("fc_loesung") not in (None, "NA") \
                    and (c.get("zuege_ohne_erfassung") or 0) == 0:
                ziele.append(c)
        pl_ = (j.get("_excon") or {}).get("plan") or {}
        ziel_p = U["TWN-DDG-1"]["position_nmi"]
        ende = G.versetzt(j["position_nmi"], G.kurs(j["position_nmi"], ziel_p), float(j["speed_kts"]) / 20.0)
        dmax = max([G.dist(ende, U[c["gm_ref"]]["position_nmi"]) for c in ziele] or [999])
        rest = int(w.get("remaining") or 0)
        if len(ziele) == 2 and dmax <= 64.0 and rest >= 2:
            je = rest // 2
            for c in sorted(ziele, key=lambda c: c["kontakt"]):
                fid = f"J10-{c['kontakt'].lstrip('#')}"
                fe.append({"id": fid, "art": "ssm", "einheit": "CHN-AIR-J10C-SZS", "waffe": "W01_YJ_83K",
                           "ziel": c["kontakt"], "anzahl": je, "phase": "geplantes_feuer"})
                pl.append({"id": fid, "einheit": "CHN-AIR-J10C-SZS", "kontakt": c["kontakt"], "waffe": "W01_YJ_83K",
                           "waffenart": "ssm", "fc_art": "rf", "tafel": "rf_aktiv"})
            fl.append(f"K-F1: CHN-AIR-J10C-SZS — Ziele {[c['kontakt'] for c in ziele]} in Chinas Lage (KJ-500, Loesung "
                      f"{[c.get('fc_loesung') for c in ziele]}), vorausberechnete Lage nach der Bewegung {ende}, groesster "
                      f"Abstand {dmax:.1f} nm <= 64 (aktive RF-Platzierung bis 65 nm, fire-control.md » 3) -> {rest} YJ-83K, "
                      f"je {je} auf jedes Ziel (gleichmaessig)")
        else:
            fl.append(f"K-F1: CHN-AIR-J10C-SZS — kein Feuer: Ziele mit Loesung {len(ziele)}, Abstand nach der Bewegung "
                      f"{dmax:.1f} nm (Platzierung RF erst bis 65 nm), Bestand {rest}")
    # ---------------------------------------------------------------- Feuer IND MiG-29K (K-F2)
    m = U.get("IND-AIR-MIG29K-SZS")
    ife, ipl, ifl = [], [], []
    if m and not (m.get("_excon") or {}).get("gefeuert"):
        w = m["weapons"].get("W01_Kh_31A") or {}
        rest = int(w.get("remaining") or 0)
        sol = ((m.get("fire_control") or {}).get("solutions") or {})
        ziele = [c for c in st["red"]["contacts"] if c.get("gm_ref") in ("TWN-DDG-1", "TWN-DDG-2")
                 and (sol.get(c["kontakt"]) or {}).get("loesung") not in (None, "NA")]
        ziele = list({c["gm_ref"]: c for c in ziele}.values())
        wp = G.feld_mitte("2423")
        if (m.get("_excon") or {}).get("wp_2423") or G.dist(m["position_nmi"], wp) <= 23.0:
            ende = G.versetzt(m["position_nmi"], G.kurs(m["position_nmi"], U["TWN-DDG-1"]["position_nmi"]), 23.0)
        else:
            ende = G.versetzt(m["position_nmi"], G.kurs(m["position_nmi"], wp), min(23.0, G.dist(m["position_nmi"], wp)))
        dmax = max([G.dist(ende, U[c["gm_ref"]]["position_nmi"]) for c in ziele] or [999])
        if len(ziele) == 2 and dmax <= 37.0 and rest >= 2:
            je = rest // 2
            for c in sorted(ziele, key=lambda c: c["kontakt"]):
                fid = f"MIG-{c['kontakt'].lstrip('#')}"
                ife.append({"id": fid, "art": "ssm", "einheit": "IND-AIR-MIG29K-SZS", "waffe": "W01_Kh_31A",
                            "ziel": c["kontakt"], "anzahl": je, "phase": "geplantes_feuer"})
                ipl.append({"id": fid, "einheit": "IND-AIR-MIG29K-SZS", "kontakt": c["kontakt"], "waffe": "W01_Kh_31A",
                            "waffenart": "ssm", "fc_art": "rf", "tafel": "rf_passiv"})
            ifl.append(f"K-F2: IND-AIR-MIG29K-SZS — eigene passive Loesung (ES) auf {[c['kontakt'] for c in ziele]}, "
                       f"Lage nach der Bewegung {ende}, groesster Abstand {dmax:.1f} nm <= 37 (Kh-31A 5,4-37,8 nm) -> {rest} "
                       f"Kh-31A, je {je} auf jedes Ziel (gleichmaessig [S])")
        else:
            ifl.append(f"K-F2: IND-AIR-MIG29K-SZS — kein Feuer: Ziele mit eigener Loesung {len(ziele)}, Abstand nach der "
                       f"Bewegung {dmax:.1f} nm, Bestand {rest}")
    if ife:
        o["befehle"]["IND"]["seekampf"] = ife
        o["befehle"]["IND"]["platzierung"] = ipl
    o["befehle"]["IND"]["feuer_lesart"] = "; ".join(ifl) or "kein Feuerfall"
    # ---------------------------------------------------------------- TWN Flugabwehr gegen Flugkoerper (K-A, S2/S9/S22)
    # Flugkoerper im Anflug gelten immer als feindlich (S8); »Je Ziel zwei Flugkoerper« (S9); S22 (2) Fla frei gegen
    # Flugkoerper fuer alle Verbaende. SAM-Befehl je (Schiff, Flugkoerper), wenn die Bahn des Flugkoerpers in diesem Zug
    # in die SAM-Reichweite des Schiffs kommt (naechster Abstand Bahnstueck <= Hoechstreichweite); Phase bewegung (AAW-
    # Verfahren mit dem Weg des Bogey, combat-surface.md » 1.). Ausfuehrung, Kanaele und Treffer im Worksheet.
    tw, twl = [], []
    SAM = {"TWN-DDG-1": ("W05_RIM_66L_SM2MR_Blk_IIIA", 90.0), "TWN-DDG-2": ("W05_RIM_66L_SM2MR_Blk_IIIA", 90.0),
           "TWN-FFG-1": ("W01_RIM_66E_SM1MR_Blk_VI", 25.0), "TWN-FFG-2": ("W01_RIM_66E_SM1MR_Blk_VI", 25.0)}
    for m in st["master_plot"].get("missiles_in_flight") or []:
        if m.get("seite") not in ("CHN", "IND") or m.get("flugstatus") != "unterwegs":
            continue
        zid = (m.get("ziel") or {}).get("einheit")
        if zid not in U:
            continue
        a = m["position_nmi"]
        weg = float(m["fahrt_kts"]) / 20.0
        dz = G.dist(a, U[zid]["position_nmi"])
        b = G.versetzt(a, G.kurs(a, U[zid]["position_nmi"]), min(weg, dz))
        for sid, (wk, rng) in SAM.items():
            if sid != zid:      # S9 »ein Ziel ein Schuetze«: Zuweisung an das angegriffene Schiff (Kriterium K-A)
                continue
            s = U[sid]
            if s.get("status") in ("SUNK",) or int((s["weapons"].get(wk) or {}).get("remaining") or 0) < 2:
                continue
            p = s["position_nmi"]
            # naechster Abstand Punkt-Strecke
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            L2 = dx * dx + dy * dy or 1e-9
            t = max(0.0, min(1.0, ((p["x"] - a["x"]) * dx + (p["y"] - a["y"]) * dy) / L2))
            nah = math.hypot(a["x"] + t * dx - p["x"], a["y"] + t * dy - p["y"])
            if nah <= rng:
                tw.append({"id": f"AAW-{sid[4:]}-{m['id'][3:]}", "art": "sam", "einheit": sid, "waffe": wk,
                           "ziel": m["id"], "salve": 2, "phase": "bewegung"})
        twl.append(f"{m['id']} -> {zid}: Bahnstueck {a} -> {b}")
    if tw:
        o["befehle"]["TWN"]["seekampf"] = tw
        o["befehle"]["TWN"]["feuer_lesart"] = (f"K-A (S2, S8 »Flugkoerper im Anflug gelten immer als feindlich«, S9 »ein Ziel ein Schuetze« = angegriffenes Schiff, »Je Ziel "
                                               f"zwei Flugkoerper«, S22): {len(tw)} SAM-Faelle; " + "; ".join(twl[:4]) + " …")
    if fe:
        o["befehle"]["CHN"]["seekampf"] = fe
        o["befehle"]["CHN"]["platzierung"] = pl
    o["befehle"]["CHN"]["feuer_lesart"] = "; ".join(fl) or "kein Feuerfall"
    pth = os.path.join(WORK, f"orders_T{n}.json")
    json.dump(o, open(pth, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("geschrieben", pth)
    print(o["befehle"]["TWN"]["bewegung_lesart"])
    print(o["befehle"]["CHN"]["feuer_lesart"])
    print(o["befehle"]["IND"]["feuer_lesart"])


if __name__ == "__main__":
    main(int(sys.argv[1]))
