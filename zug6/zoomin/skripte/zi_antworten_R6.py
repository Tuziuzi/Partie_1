#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_R6.py — Plotantworten der Spielleitung fuer die Harpoon-Zuege der Befehlsrunde 6 (ab Zug 30, 05:54).
NUR SPIELLEITUNG. Wird von zi_antworten_Tn.py <n> plot fuer n >= 30 gerufen (Automatik Z6-ZI-15).

Kriterien: Z6-ZI-19 (K-L2, K-F4, K-F5, K-K, K-F6, K-GB), fort K-A/K-C/K-H (Z6-ZI-17), K-T/K-D/K-S (Z6-ZI-17);
neu Z6-ZI-21 (Kopf zi_befehle_runde6.py): K-W6, K-F7, K-F8, K-F9, K-AAM1. Plaene der Luftfahrzeuge aus EINER Quelle:
zi_befehle_runde6.plaene() (gleiche Rechnung wie die Feuervorhersage der Befehlsdatei).
  K-TW6 Taiwan nach z6-Befehlen (vault/ki_twn_befehle_z6.json, Lesart work/twn_lesart_T30.json): Abfang = 10 nm vor der
        vorausberechneten Lage des zugewiesenen Ziels (»10 nm Abstand zum Ziel halten«), Grenzen der Befehle (Feld 2320,
        nicht westlich Feld 1920); Haltefelder wie befohlen; Starts nach Alarmstufe (Alarm 5 min = Start 5 min nach dem
        Befehl).
"""
import os

import zi_antworten_Tn as Z
import zi_antworten_R5 as R5
import zi_befehle_runde6 as B
import zi_geo as G

N, AU, AS, P, r = Z.N, Z.AU, Z.AS, Z.P, Z.r
LZ = Z.LZ
T0, T1 = Z.ZUG_START_S, Z.ZUG_ENDE_S
hh = Z.hhmm
lebt = R5.lebt
RGS, RA, RGG6, RGG15 = Z.RGS, Z.RA, Z.RGG6, Z.RGG15
PL = B.plaene(AS)


def s_status():
    mf = [m for m in AS["master_plot"].get("missiles_in_flight") or [] if m.get("flugstatus") == "unterwegs"]
    t = {1: "S1: Luftangriff erfasst; TK-III Radar an, Alarmrotten gestartet bzw. bereit.",
         2: f"S2: Flugkoerper im Anflug auf eigene Schiffe {len(mf)}.",
         3: "S3: kein Feuerleitradar auf eigene Luftfahrzeuge erfasst (CHN-Jaeger senden nicht).",
         4: "S4: kein eigenes Schiff mit 25 % Schaden.",
         5: "S5 (Ausloeser A): kein Kontakt als Landungsschiff klassifiziert.",
         6: "S6 (Ausloeser B, 40 nm): kein Kontakt als feindliches Kampfschiff klassifiziert.",
         7: "S7 (Ausloeser C): kein Flugkoerperstart einem Ueberwasserkontakt zugeordnet.",
         8: "S8: Warnruf West an #20-#24 in diesem Zug (K-W6); (e) wird an der Bewegung gemessen (Befehlsdatei, K-F7).",
         9: "S9: Zuweisung #20-#24 nach Befehl 1 (ein Ziel ein Schuetze, zweiter Schuetze erst nach dem ersten).",
         10: "S10: TWN-AEW-E2K-1 in der Luft, Radar an.",
         11: "S11: kein U-Boot-Kontakt nahe einem Verband.",
         12: "S12: nicht identifizierte Kontakte ohne S8 werden nicht bekaempft.",
         13: "S13: Hubschrauber nach Befehlen 14-17.",
         14: "S14: Aufklaerer starten nicht (Luftkontakte naeher als 40 nm an der Kueste).",
         15: "S15: Warnrufe nur im Wortlaut der KI (Warnruf West).",
         16: "S16: Kraftstoffgrenzen je Rotte im Plot gerechnet.",
         17: "S17: Luftkontakte mit Kurs auf Hsinchu/Taichung < 40 nm -> Ausweichstart der startbereiten Maschinen.",
         18: "S18: Rueckkehr in die Dunkelheit nach Lage je Verband.",
         19: "S19: kein Ueberwasserkontakt naeher als 50 nm vor der Kueste oder 25 nm vor einem Verband.",
         20: "S20: neue Luftkontakte mit Kurs auf Taiwan innerhalb 80 nm werden abgefangen (Befehl 1).",
         21: "S21: TWN-SS-1 Mastgang nach SYNCH Zug 38/48.",
         22: f"S22: {'Flugkoerper im Anflug' if mf else 'kein Schlag gegen eigene Schiffe'}."}
    return t


def zug07():
    A = []
    st = s_status()
    for w in Z.ws_typ("dauerauftrag_lesen"):
        fall = w["eingaben"].get("fall", "TWN/0")
        k = int(fall.split("/")[1]) + 1
        A.append({"id": w["id"], "deltas": [],
                  "regel_ref": "references/game-state.md » ## 3. Player Orders Format (STANDING ORDERS); " + RGG15,
                  "rechenweg": ("Quittiert ohne strukturierte Bedingung: die Zeile bleibt Absicht der KI-Seite TWN "
                                "(Nachtrag F, AB-1); geprueft gegen die Lage der Seite TWN, Entscheid nach GG-01 §15. "
                                f"Stand Plot {hh(T0)}: " + st.get(k, f"S{k}: ohne Ausloeser."))})
    return A


def plan_aus(uid):
    z, v, nach, radar, txt = PL[uid]
    return Z.plan(uid, z, v, nach, radar=radar, txt=txt)


def twn_starts():
    d, rw = [], []
    for lz, pool, uid, lad, waffen, ziel, txt in (
            ("LZ-TWN-HSINCHU", "TWN-AIR-M2000", "TWN-AIR-M2K-R3",
             {"ladung": "L2", "text": "1 1300 L drop tank, 4 Mica-RF, 4 R.550 Magic 2", "beleg": "Ladung wie TWN-AIR-M2K-ALARM2"},
             {"W01_Mica_RF": Z.waffen_satz("Mica-RF", 4, 2, ("H4",)),
              "W02_R_550_Magic_2": Z.waffen_satz("R.550 Magic 2", 4, 2, ("H4",))}, G.feld_mitte("2118"),
             "Befehl 8: Abflug landeinwaerts, Feld 2118, Schirm Hsinchu, zweiter Schuetze #21"),
            ("LZ-TWN-TAICHUNG", "TWN-AIR-FCK1", "TWN-AIR-FCK1-R3",
             {"ladung": "L4", "text": "1 Tien Chien II, 2 Tien Chien I (QRA)", "beleg": "TWN Befehl 11 »Ladung QRA«"},
             {"W01_Tien_Chien_II": Z.waffen_satz("Tien Chien II", 1, 2, ("H4",)),
              "W02_Tien_Chien_I": Z.waffen_satz("Tien Chien I", 2, 2, ("H4",))}, G.feld_mitte("2015"),
             "Befehl 11: Abflug nach Osten, Feld 2015, zweiter Schuetze #23")):
        i, lf = Z.pool_index(lz, pool)
        a = lf.get("alarmstart") or {}
        if not a.get("start"):
            continue
        ab = int(a["start"][:2]) * 3600 + int(a["start"][2:]) * 60
        werte = lf["_excon"]["werte"]
        sens = {"es": {"gen": 2 if "M2000" in pool else 1}}
        if "M2000" in pool:
            sens["radars"] = AU["TWN-AIR-M2K-ALARM2"]["sensors"]["radars"]
        dd, t = R5.gruppe(uid, lz, pool, int(a["anzahl"]), ab, ziel, float((werte.get("speeds") or {}).get("med", {}).get(
            "cruise", 490)), txt, lad, waffen, sens["es"]["gen"], "TWN", "BLUE", txt, radar=True, sensoren=sens)
        d += dd
        if t:
            rw.append(t)
    return d, rw


def sst07():
    w = Z.ws_typ("gg01_ki_befehle")
    if not w:
        return []
    w = w[0]
    d, rw = [], ["Befehle Runde 6 (vault/ki_twn_befehle_z6.json, Lesart work/twn_lesart_T30.json); Kriterien K-TW6, K-W6."]
    orders = Z.jl(os.path.join(Z.WORK, f"orders_T{N}.json"))["befehle"]["TWN"]
    for uid in PL:
        if uid.startswith("TWN") and lebt(uid):
            d += plan_aus(uid)
            rw.append(f"{uid}: {PL[uid][4]} -> {PL[uid][0]}, {r(PL[uid][1])} kn, Radar "
                      f"{'an' if PL[uid][3] else 'aus'}.")
    if lebt("TWN-AIR-FCK1-QRA") and G.dist(AU["TWN-AIR-FCK1-QRA"]["position_nmi"], G.feld_mitte("2019")) <= 26.0:
        d.append({"pfad": P("TWN-AIR-FCK1-QRA", "_excon.r6_2019"), "neu": True})
    # Hubschrauber
    if lebt("TWN-HEL-S70-DDG1"):
        u = AU["TWN-HEL-S70-DDG1"]
        wrack = {"x": round((AU["TWN-DDG-1"]["position_nmi"]["x"] + AU["TWN-DDG-2"]["position_nmi"]["x"]) / 2, 2),
                 "y": round((AU["TWN-DDG-1"]["position_nmi"]["y"] + AU["TWN-DDG-2"]["position_nmi"]["y"]) / 2, 2)}
        ex = u.get("_excon") or {}
        if ex.get("r6_suche") or G.dist(u["position_nmi"], wrack) <= 6.0:
            lp = G.feld_mitte("2620")
            if not G.ist_land(lp):
                lp, _ = Z.kueste_naechst(lp)
            d += Z.plan("TWN-HEL-S70-DDG1", lp, 120.0, "landen", radar=False, txt="Befehl 14: Landung ueber Land Feld 2620")
            d.append({"pfad": P("TWN-HEL-S70-DDG1", "_excon.r6_suche"), "neu": True})
            rw.append(f"TWN-HEL-S70-DDG1: Suchdurchgang ueber der Untergangsstelle {wrack} -> Landung Feld 2620 {lp}.")
        else:
            d += Z.plan("TWN-HEL-S70-DDG1", wrack, 120.0, "halten", radar=False,
                        txt="Befehl 14: ueber die Untergangsstelle (Feld 2621) nach Feld 2620, Hoehe LOW")
            rw.append(f"TWN-HEL-S70-DDG1: Befehl 14 Kurs auf die Untergangsstelle {wrack} "
                      f"({r(G.dist(u['position_nmi'], wrack), 1)} nm), 120 kn, LOW, Radar aus (Seenotrettung als "
                      "Optionalregel nicht aufgeloest).")
    if lebt("TWN-HEL-S70-FFG1"):
        u = AU["TWN-HEL-S70-FFG1"]
        lp = G.feld_mitte("2419")
        if not G.ist_land(lp):
            lp, _ = Z.kueste_naechst(lp)
        d += Z.plan("TWN-HEL-S70-FFG1", lp, u["einheitendaten"]["speed_cruise_kts"], "landen", radar=False,
                    txt="Befehl 15 Landung ueber Land Feld 2419, Rotor aus")
        rw.append(f"TWN-HEL-S70-FFG1: Befehl 15 Landung Feld 2419 {lp}.")
    # Schiffe: Radare (Befehl 18 TAMSUI dunkel ausser S2/S20; Befehl 20 GUANYIN Suchradar an bis S18)
    pre = B.ende
    for vb, (a, b) in R5.VERBAENDE.items():
        if vb == "OST":
            continue
        pos = AU[a]["position_nmi"]
        nah = [uid for uid in PL if uid.startswith("CHN-AIR") and G.dist(G.bewegt(AU[uid]["position_nmi"], PL[uid][0],
                                                                                   PL[uid][1])[0], pos) < 30.0]
        an = True if vb == "GUANYIN" else bool(nah)
        for uid in (a, b):
            if bool(AU[uid].get("radar_on")) != an:
                d += [{"pfad": P(uid, "radar_on"), "neu": an}, {"pfad": P(uid, "emcon"), "neu": "ACTIVE" if an else "PASSIVE"}]
        rw.append(f"Verband {vb}: Suchradar {'an' if an else 'aus'} ({'Befehl 20 bis S18' if vb == 'GUANYIN' else 'Befehl 18 dunkel; feindliches Luftziel < 30 nm: ' + str(nah)}).")
    for e in orders.get("bewegung") or []:
        uid = e["einheit"]
        if uid == "TWN-SS-1":
            p = AU[uid]["position_nmi"]
            if -15 <= p["x"] <= -5 and -10 <= p["y"] <= -5:
                d.append({"pfad": P(uid, "_excon.r5_lauer"), "neu": e["kurs_deg"]})
            if AU[uid].get("masten"):
                d.append({"pfad": P(uid, "masten"), "neu": []})
    rw.append("Schiffsbewegung strukturiert: " + orders.get("bewegung_lesart", ""))
    # Alarmstart TWN-AIR-FCK1 (Befehl 11: 2 Maschinen Alarm 5 min, Start sofort -> 5 min nach dem Befehl 0554 = 0559)
    if N == 30:
        i, lf = Z.pool_index("LZ-TWN-TAICHUNG", "TWN-AIR-FCK1")
        if not (lf.get("alarmstart") or {}).get("befohlen") == "0554":
            d.append({"pfad": f"master_plot.landziele.LZ-TWN-TAICHUNG.luftfahrzeuge.{i}.alarmstart",
                      "neu": {"befohlen": "0554", "anzahl": 2, "alarm_min": 5, "start": "0559",
                              "beleg": "TWN Befehl 11 »2 Maschinen Alarm 5 min Start sofort« (K-TW6)"}})
            rw.append("TWN-AIR-FCK1: 2 Maschinen Alarm 5 min, Start befohlen 0554 -> Start 0559 (Zug 31).")
        d.append({"pfad": "_excon.aeusserungen.-", "neu": {
            "zug": 30, "zeit": "0554", "von": "TWN", "an": "Kontakte #20-#24 (Notfrequenz)", "art": "Funkspruch",
            "inhalt": ("Warnruf West im Wortlaut der KI (vault/ki_twn_befehle_z6.json » aeusserung_warnruf.warnruf_west), "
                       "von den abfangenden Jaegern"), "empfangen_von": ["CHN", "IND"],
            "beleg": "TWN Befehle 3, 5, 6, 8-11, S8 (e), S15; K-W6 (Z6-ZI-21)"}})
        rw.append("Warnruf West an #20-#24 in der Plotphase (K-W6), als Aeusserung Taiwans unter _excon.aeusserungen.")
    sd, srw = twn_starts()
    d += sd
    rw += srw
    for uid in R5.NRT_EINHEITEN:
        if uid.startswith("TWN") and uid in AU:
            d += R5.tdl_delta(uid)
    return [{"id": w["id"], "deltas": d,
             "regel_ref": RGG6 + " (Lesart work/twn_lesart_T30.json); " + RGG15 + "; " + RGS + "; " + RA,
             "rechenweg": " ".join(rw)}]


def h1():
    w = Z.ws_typ("handweg", f"WS-T{N}-plotpruefung-H-1")
    if not w:
        return []
    w = w[0]
    d, rw = [], ["Befehlsrunde 6, Lesung Z6-ZI-19/-20; Plaene aus zi_befehle_runde6.plaene()."]
    for uid in PL:
        if uid.startswith(("CHN-A", "IND-A")) and lebt(uid):
            d += plan_aus(uid)
            rw.append(f"{uid}: {PL[uid][4]} -> {PL[uid][0]}, {r(PL[uid][1])} kn.")
    kj = PL.get("CHN-AEW-KJ500-1")
    if kj and "Verlegung" in kj[4]:
        d.append({"pfad": P("CHN-AEW-KJ500-1", "_excon.kk_verlegt"), "neu": kj[0]})
    rw.append("IND-CV-1/DDG-1/FFG-1: Kurs und Fahrt wie bisher, EMCON unveraendert; IND-AIR-MIG29K-ABF an Deck.")
    # CHN Schiffe: Treffpunkt (K-T) wie Runde 5
    lhd = AU["CHN-LHD-1"]
    ex = AS.get("_excon") or {}
    phase = ex.get("chn_marsch") or "treffpunkt"
    cv = AU["IND-CV-1"]
    if phase == "treffpunkt" and G.dist(lhd["position_nmi"], R5.TREFF) <= 0.9:
        phase = "warten"
    if phase == "warten" and G.dist(cv["position_nmi"], R5.TREFF) < 5.0:
        phase = "landezone"
    if phase != ex.get("chn_marsch"):
        d.append({"pfad": "_excon.chn_marsch", "neu": phase})
    if phase == "treffpunkt":
        k, v = G.kurs(lhd["position_nmi"], R5.TREFF), 18.0
    elif phase == "warten":
        k, v = float(lhd["course_deg"]), 0.0
    else:
        k, v = G.kurs(lhd["position_nmi"], R5.LANDEZONE), 18.0
    for u in AS["red"]["units"]:
        if u["id"].startswith("CHN-") and u["type"] not in ("AIR", "HELO", "SSP", "SSN") and lebt(u["id"]):
            d += [{"pfad": P(u["id"], "kurs_soll_deg"), "neu": r(k)}, {"pfad": P(u["id"], "fahrt_soll_kts"), "neu": v}]
    rw.append(f"CHN-Schiffe (K-T): Phase {phase}; Fuehrer CHN-LHD-1 {r(G.dist(lhd['position_nmi'], R5.TREFF), 1)} nm vom "
              f"Treffpunkt, IND-CV-1 {r(G.dist(cv['position_nmi'], R5.TREFF), 1)} nm -> Kurs {r(k)}°, {v:g} kn.")
    rw.append("CHN-U-Boote: leise Richtung Landezone, Feuer nur auf erkannte Kriegsschiffe/Hilfsschiffe (Z6-ZI-20); kein "
              "Kontakt in Waffenreichweite.")
    for uid in R5.NRT_EINHEITEN:
        if uid.startswith("CHN") and uid in AU:
            d += R5.tdl_delta(uid)
    o = Z.jl(os.path.join(Z.WORK, f"orders_T{N}.json"))["befehle"]
    rw.append("Feuer CHN: " + str(o["CHN"].get("feuer_lesart")))
    rw.append("Feuer IND: " + str(o["IND"].get("feuer_lesart")))
    return [{"id": w["id"], "deltas": d,
             "regel_ref": RGS + "; " + RA + "; references/movement.md » ## 12. Aircraft Endurance; SKILL.md » ## "
                          "RULES-FIDELITY PROTOCOL (BINDING — BEFORE EVERYTHING ELSE) Punkt 1 (Lesung Z6-ZI-19/-20)",
             "rechenweg": " ".join(rw)}]


def plot():
    return zug07() + sst07() + h1()
