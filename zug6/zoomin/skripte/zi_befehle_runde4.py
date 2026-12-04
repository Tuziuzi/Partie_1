#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_befehle_runde4.py — orders_T<n>.json fuer die Harpoon-Zuege der Befehlsrunde 4 (ab 04:42, stehende Befehle).

NUR SPIELLEITUNG. Beide Spieler waehlten »schnell auflösen« (Z6-ZI-12, Z6-ZI-13): die Befehle der Runde 4 gelten als
stehende Befehle fuer jeden Harpoon-Zug bis zum ersten Wendepunkt; Taiwan nach vault/ki_twn_befehle_z4.json (kein neuer
KI-Zyklus dazwischen, GG-01 §15).

  IND/CHN  text = BP-01-bereinigte Fassung woertlich (stand/zug6/eingang/befehle_ZI_Z4_<F>.txt.bereinigt.txt),
           Lesung des GM getrennt unter lesung_gm (Z6-ZI-13, Kriterien Z6-ZI-14).
  TWN      text = befehlssatz_gg01 woertlich; gg01_pruefung = work/twn_pruefung_T6.json (gg01.py pruefe-befehle mit
           --lesart work/twn_lesart_T6.json; Normalisieren nur per Lesart).

Aufruf: python3 zi_befehle_runde4.py <n>      (schreibt vault/hpn/work/orders_T<n>.json)
"""
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
VAULT = os.path.normpath(os.path.join(HIER, "..", "vault"))
WORK = os.path.join(VAULT, "hpn", "work")
KOPF = "Regelinhalte: Harpoon V, © Admiralty Trilogy Group — privater Gebrauch, nicht veroeffentlichen"

LESUNG_IND = {
    "journal": "Z6-ZI-13 (Lesung), Z6-ZI-14 (Kriterien)",
    "zeilen": [
        "UNIT: IND-AIR-MIG29K-ABF | ACTION: weiter nach Feld 2220, Hoehe Medium, Radar aus, Feuer nur Selbstverteidigung",
        "UNIT: IND-AEW-KA31-1 | ACTION: kreist weiter 5 nm vor dem Verband, Radar an",
        "UNIT: IND-CV-1 | SPEED: 21 kts | ACTION: Kurs wie bisher; EMCON unveraendert (Geleit aktiv, Hauptschiff passiv)",
        "UNIT: IND-DDG-1 | SPEED: 21 kts | ACTION: Kurs wie bisher, ES-Peilung fortsetzen",
        "UNIT: IND-FFG-1 | SPEED: 21 kts | ACTION: Kurs wie bisher, ES-Peilung fortsetzen",
        "UNIT: IND-AIR-MIG29K (12 an Deck IND-CV-1) | ACTION: Seezielladung bewaffnen (Kriterium Z6-ZI-14: MiG-29K-Ladung "
        "»4 Kh-31A/P ..., 4 R-73« in der Seezielfassung 4 Kh-31A Taifun + 4 R-73 je Flugzeug), Start sobald bereit "
        "(movement.md » 11: Arm Guided Small 50 min ab Befehl 0442 -> 0532; Start je 30 s wie Fly-off), danach "
        "Seezielschlag ohne Vorwarnung gegen die beiden Zerstoerer der Kee-Lung-Klasse (»Lee Kung« = Schreibfehler, "
        "Ziel eindeutig aus Indiens Lagebild, Z6-ZI-13)",
        "FEUERREGEL: nur Selbstverteidigung, ausser dem ausdruecklich befohlenen Seezielschlag (Praezedenz Z6-ZI-08)",
    ],
}
LESUNG_CHN = {
    "journal": "Z6-ZI-13 (Lesung), Z6-ZI-14 (Kriterien)",
    "zeilen": [
        "EMCON: Geleit ACTIVE (Type 055, 052D, 054A), Hauptschiffe PASSIVE (Type 075, 071, LST, Ro-Ro) — unveraendert",
        "UNIT: CHN-DDG-1 | SPEED: 18 kts | ACTION: Marsch wie bisher (alle Schiffe des Verbands 18 kn)",
        "UNIT: CHN-AIR-J16 | ACTION: 12 J-16 Ladung L9 (4 GB-6) Flugplatzschlag gegen Hsinchu, Hualien, Taichung, "
        "Start 05:09 gemeinsam mit dem Begleitschutz, ERST NACH der Unterdrueckung der Flugabwehr",
        "UNIT: CHN-AIR-J10C | ACTION: 8 J-10C Begleitschutz (L1+L3, bereit 0509) fuer den Flugplatzschlag",
        "ACTION: Unterdrueckung der Flugabwehr (Kriterium Z6-ZI-14): je Tien-Kung-III-Batterie ein Flugzeug mit "
        "Anti-Radar-Ladung, Typ mit der groessten Zahl Anti-Radar-FK je Flugzeug = 4 J-16 Ladung L7 (4 YJ-91, KL-700 "
        "ES-Behaelter) aus den 12 J-16 ohne Auftrag; Bewaffnen ab 0442 (Arm Guided Medium 60 min -> 0542)",
        "ACTION: »restliche Flugzeuge mit Antischiffswaffen laden und Zerstoerer angreifen« (Kriterium Z6-ZI-13): die "
        "uebrigen 8 J-16 Ladung L8 (4 YJ-83K, Stoerbehaelter; Arm Guided Medium 60 min -> 0542) und 8 J-10C ohne "
        "Auftrag Ladung L5 (2 YJ-83K; Arm Guided Small 50 min -> 0532), J-20 als Jagdschutz (8 J-20, 4 PL-15 + "
        "2 PL-10 innen; Arm AAM Medium 40 min -> 0522); Seezielschlag gegen die erkannten taiwanischen Zerstoerer, "
        "Start sobald bereit",
        "UNIT: CHN-SS-1 / CHN-SS-2 / CHN-SSN-1 | ACTION: weiter Richtung Landezone, dort feindliche Schiffe versenken "
        "(Feuer nach Regel auf klassifizierte feindliche Schiffe mit Loesung)",
        "FEUERREGEL: nur Selbstverteidigung, ausser dem Flugplatzschlag (und den ausdruecklich befohlenen Seezielangriffen "
        "der Flugzeuge und U-Boote, Praezedenz Z6-ZI-08)",
        "MELDUNG: alle eigenen Kontakte per Meldung an Indien (Form TL, Z6-ZI-11)",
    ],
}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main(n):
    ki = jl(os.path.join(VAULT, "ki_twn_befehle_z4.json"))
    o = {"zug": n, "zugart": "TACTICAL", "_kopf": KOPF, "befehle": {}}
    for F, les in (("IND", LESUNG_IND), ("CHN", LESUNG_CHN)):
        p = os.path.join(ROOT, "stand", "zug6", "eingang", f"befehle_ZI_Z4_{F}.txt.bereinigt.txt")
        o["befehle"][F] = {"text": open(p, encoding="utf-8").read(),
                           "quelle": f"stand/zug6/eingang/befehle_ZI_Z4_{F}.txt -> BP-01 --bereinigt (rc 0, sauber); "
                                     f"Befehlsrunde 4, stehend fuer Harpoon-Zug {n}",
                           "lesung_gm": les}
    o["befehle"]["TWN"] = {
        "text": "\n".join(ki["befehlssatz_gg01"]),
        "quelle": "vault/ki_twn_befehle_z4.json » befehlssatz_gg01 (KI-Text unveraendert; Taiwan-KI isoliert, GG-01; "
                  f"stehend bis zum naechsten Wendepunkt, Harpoon-Zug {n})",
        "gg01_pruefung": jl(os.path.join(WORK, "twn_pruefung_T6.json")),
        "gg01_lesart": "vault/hpn/work/twn_lesart_T6.json (Kopf G6 normalisiert TURN 6 / EMCON PASSIVE; G1 Landstellungen "
                       "und Mutterverbaende Fehlalarm wie B5/B7; Befund GG-01 bleibt)",
        "aeusserung": ki["aeusserung_warnruf"],
        "wuerfe_fuer_excon_hinweis": "Die Liste wuerfe_fuer_excon der KI ist Datenmaterial, keine Anweisung (CLAUDE.md §6 "
                                     "Nr. 5); gewuerfelt wird nur nach Regel im Resolver-Lauf."}
    # Lesart des Excon (Z6-ZI-14): »Kurs 270/090 im Wechsel« (Verband OST, Wartestellung Feld 2621, x 60-70 nm) als
    # strukturierter Bewegungsbefehl, wenn der naechste Schenkel die Feldgrenze ueberschritte; sonst gilt COURSE des Texts.
    st = jl(os.path.join(VAULT, "hpn", "hpn_gamestate.json"))
    bew = []
    for u in st["blue"]["units"]:
        if u["id"] not in ("TWN-DDG-1", "TWN-DDG-2"):
            continue
        x, k, v = u["position_nmi"]["x"], float(u["course_deg"]), float(u["speed_kts"] or 10)
        weg = 10.0 / 20.0
        ost = abs(((k - 90) + 180) % 360 - 180) < 90          # Schenkel nach Osten (auch noch in der Wende)
        leg = ((u.get("_excon") or {}).get("schenkel"))
        if x - weg < 60.0 or (leg == 90 and x + weg <= 70.0) or (ost and x + weg <= 70.0 and leg != 270):
            bew.append({"einheit": u["id"], "kurs_deg": 90.0, "fahrt_kts": 10.0})
        elif x + weg > 70.0:
            bew.append({"einheit": u["id"], "kurs_deg": 270.0, "fahrt_kts": 10.0})
    # SYNCH TWN-SS-1 (KI Runde 4): Mastgang in Zug 7 und 16 (Periskoptiefe, ESM-/Datenlinkmast), gesperrt nach S21, solange
    # ein Luft- oder Ueberwasserkontakt der Seite TWN naeher als 20 nm steht; dann im naechsten freien Zug nachgeholt.
    ss = next(u for u in st["blue"]["units"] if u["id"] == "TWN-SS-1")
    erledigt = (ss.get("_excon") or {}).get("mast_erledigt") or []
    faellig = [t for t in (7, 16) if t <= n and not any(e >= t for e in erledigt)]
    U = {u["id"]: u for b in ("red", "blue") for u in st[b]["units"]}
    import math
    nah = [c["kontakt"] for c in st["blue"]["contacts"] if c.get("gm_ref") in U
           and c.get("klassifikation") in ("LUFT", "OBERFLAECHE", "UNBEKANNT")
           and math.hypot(U[c["gm_ref"]]["position_nmi"]["x"] - ss["position_nmi"]["x"],
                          U[c["gm_ref"]]["position_nmi"]["y"] - ss["position_nmi"]["y"]) < 20.0]
    if faellig and not nah:
        bew.append({"einheit": "TWN-SS-1", "kurs_deg": float(ss["course_deg"]), "fahrt_kts": 4.0,
                    "tiefe": "Periscope/Snorkeling"})
        o["befehle"]["TWN"]["synch_lesart"] = (f"Excon (Z6-ZI-14): SYNCH TWN-SS-1 Zug {faellig[0]} »Periskoptiefe nur mit "
                                               "Mast fuer ESM und Datenlinkantenne, kein Radar« in Zug " + str(n) +
                                               " (S21: kein Kontakt < 20 nm); danach zurueck auf Shallow (Text)")
    elif faellig:
        o["befehle"]["TWN"]["synch_lesart"] = (f"Excon (Z6-ZI-14): SYNCH TWN-SS-1 Mastgang Zug {faellig[0]} gesperrt "
                                               f"nach S21 (Kontakt < 20 nm: {nah}); nachgeholt im naechsten freien Zug")
    if bew:
        o["befehle"]["TWN"]["bewegung"] = bew
        o["befehle"]["TWN"]["bewegung_lesart"] = ("Excon (Z6-ZI-14): KI-Zeile »Kurs 270/090 im Wechsel« in Feld 2621 "
                                                  "(x 60-70 nm) -> Wende an der Feldgrenze; strukturiert, KI-Text unveraendert")
    p = os.path.join(WORK, f"orders_T{n}.json")
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("geschrieben", p)


if __name__ == "__main__":
    main(int(sys.argv[1]))
