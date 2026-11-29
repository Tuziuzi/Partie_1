#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — KI-Briefing Taiwan (GG-01) aus der Seitensicht, ohne Excon-Wissen.

Quelle der Lage: gg01/zug_1_TWN_sicht.json (gg01.py sicht, regeln.md §4: Blindung, VP- und Seed-Sperre).
Hinzu kommen nur: öffentliche Information (Kriegsorders als öffentlicher Akt), der eigene Auftrag, die Regelorte.
NICHT enthalten: Angreiferkräfte, Startzonen, Landeabschnitt der Angreifer, Seeds, VP, GM-Notizen.

    python3 zug6/zoomin/skripte/zi_ki_briefing.py
"""
import json
import os

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
SICHT = json.load(open(os.path.join(ZI, "gg01", "zug_1_TWN_sicht.json")))
SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))

orte_twn = {k: v for k, v in SZ["karte"]["orte"].items()}   # Geographie ist öffentlich (Seekarte, Häfen, Flugplätze)

B = {
    "gegenwerk": {"art": "ki_briefing", "modul": "GG-01", "seite": "TWN", "lager": "TAIWAN", "spiel": "harpoon", "zug": 1,
                  "hinweis": "Isolierte KI-Entscheidung nach GG-01 (regeln.md §1–§3): nur dieses Briefing und das Lagepaket; kein Zugriff auf andere Dateien."},
    "auftrag": {
        "absicht": "Nordtaiwan (Taipeh, Keelung, Taoyuan) verteidigen. Eine Landung verhindern oder zerschlagen; die eigenen Kräfte erhalten; die Häfen Keelung und Taipeh offen halten.",
        "rahmen": "Ihr führt den taiwanischen Verband in der Taiwanstraße und vor Nordtaiwan. Es gibt kein Lager mit anderen Seiten.",
        "grenzen": "Befehle beschreiben die Handlung, nie das Ergebnis. Ergebnisse würfelt der Excon nach Harpoon V.",
    },
    "oeffentliche_lage": [
        "Indien und China haben Taiwan den Krieg erklärt (öffentlicher Akt).",
        "Über Stärke, Ort und Ziel der gegnerischen Kräfte liegt zu Beginn keine Ortung vor.",
    ],
    "eigene_kraefte": SICHT["lage"]["eigene_seite"],
    "eigene_kontakte": SICHT["lage"]["kontakte"],
    "eigene_ziele": SICHT["lage"]["ziele"],
    "zeit_und_umwelt": {
        "spielzeit": SICHT["lage"]["game_time"] + " Ortszeit (UTC+8)", "zugart": SICHT["lage"]["turn_type"],
        "environment": SICHT["lage"]["environment"],
        "sonne": SZ["zeit_und_umwelt"]["sonne"],
        "offen": "Seegang, Sicht, Wind, Schicht setzt der Tisch vor Zug 1; Oberflächenduct wird gegebenenfalls beim Start gewürfelt.",
    },
    "karte": {"seekarte": "KA-01 Taiwanstraße, Felder 10 × 10 nm, Bezeichnung »Feld dddd« (Spalte West→Ost, Zeile Süd→Nord, SW 1010)",
              "zentrum_lat_lon": SZ["karte"]["zentrum"], "orte_oeffentlich": orte_twn},
    "anforderungen_zulassung": SICHT["lage"].get("anforderungen_zulassung"),
    "befehlsformat": {"regelort": "harpoon5-game-master references/game-state.md §3; GG-01 Befehlsformat (Zeilen UNIT, FEUERREGEL, SYNCH)",
                      "erster_befehl": ["Kurs/Fahrt/Formation je Einheit", "EMCON je Einheit (Radar an/aus)", "U-Boote: Tiefe, Sonarmodus",
                                        "Luftoperationen (Start, Auftrag, Raum als Feld dddd)", "Heer: Stellung/Bereitschaft (Wirkung erst in Stufe 2)"]},
    "doktrin": {"vorschlag": "seekrieg_vorsichtig", "marke": "[S] Wahl des Excon vor dem ersten Paket; Varianz wird erst mit dem Partieseed gewürfelt (GG-01 §7)"},
    "klassen": "Klassen nach Tischentscheidung Z6-ZI-01 (2 Kee Lung, 2 Cheng Kung, 2 Kang Ding, Hai Kun, Hai Lung; 20 F-16 Block 70, 8 Mirage 2000-5, 8 F-CK-1, 8 AH-64E); Frühwarner E-2K und Bordhubschrauber als Ergänzung [S] (Z6-ZI-01 Nr. 2).",
    "bordhubschrauber": {e["id"]: e.get("bordhubschrauber") for e in SZ["einheiten"]["TWN"]["see"] if e.get("bordhubschrauber")},
    "harpoon_werte": {"datei": "vault/ki_twn_briefing_werte.json",
                      "inhalt": "Größenklasse, DP, Fahrt, Sensor- und Waffenwerte, Ladungen (L-Nummern) NUR der eigenen Einheiten; Beilage zum Lagepaket (lokal, gitignoriert — Werte aus gekauften Büchern)",
                      "spielstand_mit_werten": "vault/gg01/zug_1_TWN_sicht.json (Seitensicht aus vault/hpn_gamestate_werte.json)"},
    "ablauf": "Excon: gg01.py paket (mit Seed, Doktrin, Regelauszug) → Subagent gegenwerk-gegner → gg01.py pruefe-befehle. Dieses Briefing ist die Lagegrundlage des ersten Pakets.",
}
open(os.path.join(ZI, "ki_twn_briefing.json"), "w").write(json.dumps(B, ensure_ascii=False, indent=1))
txt = json.dumps(B, ensure_ascii=False)
for verboten in ("CHN-", "IND-", "Startzone", "TW-N", "Pingtan", "Vikrant", "Type 05", "ANGREIFER", "seed", "vp"):
    print(verboten, verboten in txt)
