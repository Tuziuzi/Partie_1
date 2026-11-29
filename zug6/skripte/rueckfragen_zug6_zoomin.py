#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bestätigung Zoom-in ZI-2031-01 für China (Andi) — RF-01-Formular.

Jakob hat am 29.11.2026 für Indien gewählt: Landezone Nord, Kräftevorschlag der Spielleitung, Kriegsziel Einnahme
Taiwans, und Andis gleiche Wahl übermittelt. Nach CLAUDE.md §6 spricht jeder Spieler für seine Fraktion selbst;
das Formular legt Andi die übermittelte Wahl vorbelegt zur eigenen Bestätigung vor (Journal Z6-063).
Kräftevorschlag: stand/zug6/aufloesung/krieg/zoomin_anforderungspaket.json.

    python3 zug6/skripte/rueckfragen_zug6_zoomin.py
"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
W = os.path.abspath(os.path.join(HIER, "..", ".."))
sys.path.insert(0, os.path.join(W, "werkzeuge"))
import rueckfrage_formular as RF  # noqa: E402

LANDEZONEN = ["Nordtaiwan (Taipeh, Keelung, Taoyuan)", "Zentraltaiwan (Taichung)", "Südtaiwan (Tainan, Kaohsiung)",
              "Osttaiwan und Inseln (Kinmen, Matsu, Penghu)"]
KRAEFTE = ("<b>Kräftevorschlag der Spielleitung für China</b> (im Verhältnis der Kräfteanteile, Gesamtgefecht unter "
           "einer Division): 10 000 Soldaten, 150 Schützenpanzer, 36 Geschützrohre, 12 Kampfhubschrauber, "
           "48 Kampfflugzeuge, 24 Drohnen, 8 große Kampfschiffe, 3 U-Boote. Indien stellt 2 000 Soldaten, "
           "16 Trägerflugzeuge, 3 große Kampfschiffe, 1 U-Boot.")

ANDI = {
    "datei": "Bestaetigung_ZI_2031_01_ANDI_CHINA", "titel": "Gefecht Taiwanstraße · Bestätigung",
    "fraktion": "CHN", "staat": "china", "spieler": "Andi", "zug": 6,
    "leiste": ["Vertraulich", "Nur Andi · China", "Zoom-in ZI-2031-01"],
    "unter": "Jakob hat mir als Gastgeber Ihre Wahl übermittelt. Nach Hausregel bestätigt jeder Spieler selbst. Alles "
             "ist so vorbelegt, wie es mir übermittelt wurde — stimmt es, tippen Sie nur »Antworten kopieren«.",
    "abschnitte": [
        {"kopf": "Gemeinsamer Angriff", "fragen": [
            {"frage": "Gemeinsames See- und Luftgefecht in der Taiwanstraße, danach Landung. Indien und China kämpfen "
                      "Seite an Seite in einem Lager; Taiwan führt die KI. Sie kommandieren den chinesischen Verband "
                      "selbst. Ob der Angriff gelingt, würfelt die Regel.", "felder": [
                {"id": "chn_landezone", "typ": "auswahl", "label": "Landezone", "optionen": LANDEZONEN,
                 "vorbelegung": LANDEZONEN[0]},
                {"id": "chn_gefechtsziel", "typ": "auswahl", "label": "Ziel dieses Gefechts",
                 "optionen": ["Landungskopf in der Landezone bilden und halten", "Seeherrschaft in der Taiwanstraße"],
                 "vorbelegung": "Landungskopf in der Landezone bilden und halten"},
                {"id": "chn_kriegsziel", "typ": "auswahl", "label": "Ziel des Krieges",
                 "optionen": ["Einnahme Taiwans", "Begrenzter Gebietsgewinn", "Erzwingen von Verhandlungen"],
                 "vorbelegung": "Einnahme Taiwans"}]},
            {"frage": KRAEFTE, "felder": [
                {"id": "chn_kraefte", "typ": "auswahl", "label": "Kräfte",
                 "optionen": ["Vorschlag der Spielleitung übernehmen", "eigene Zahlen (unten)"],
                 "vorbelegung": "Vorschlag der Spielleitung übernehmen"},
                {"id": "chn_eigene_kraefte", "typ": "langtext", "label": "Nur bei eigenen Zahlen",
                 "platzhalter": "»China setzt ein: … Soldaten, … Schiffe …«"}]},
        ]},
    ],
    "kenntnis": [
        "Auflagen bleiben wie gemeldet: Rückzug ab 30 % Verlust, keine Kernwaffen. Ein Kernwaffeneinsatz bräuchte einen "
        "eigenen Befehl mit Ziel und Stufe.",
        "Gespielt wird nach Zug 6: Karte, Lagebilder je Seite, Befehle als Wunsch, Auflösung nach Harpoon 5. Das "
        "Ergebnis wird auf alle Seiten zurückgebucht.",
    ],
    "fuss": "SCHWARZE SEE · Zoom-in ZI-2031-01 · Formular RF-01 · Journal Z6-063.",
}

if __name__ == "__main__":
    os.makedirs(os.path.join(W, "zug6", "rueckfragen"), exist_ok=True)
    print("geschrieben:", RF.schreibe(ANDI, os.path.join(W, "zug6", "rueckfragen", ANDI["datei"] + ".html")))
