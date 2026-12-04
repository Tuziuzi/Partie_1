#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rueckfrage an Andi (China) zur Zeile chn_r6_uboot, Befehlsrunde 6 ZI-2031-01 (BP-01 R/AB-1, Journal Z6-ZI-19)."""
import os
import sys

W = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(W, "werkzeuge"))
import rueckfrage_formular as RF  # noqa: E402

OPT = ["nur Kriegsschiffe (wie Ihre Feuerregel)", "auch Hilfs- und Versorgungsschiffe der Marine",
       "alle taiwanischen Schiffe, auch zivile", "anders (Textfeld)"]
ANDI = {
    "datei": "Rueckfrage_ZI_R6_Uboote_ANDI_CHINA", "titel": "Gefecht Taiwanstraße · Rückfrage U-Boote",
    "fraktion": "CHN", "staat": "china", "spieler": "Andi", "zug": 6,
    "leiste": ["Vertraulich", "Nur Andi · China", "Zoom-in ZI-2031-01 · Befehlsrunde 6"],
    "unter": "Ihr Satz »uboote haben freigabe zur versenkung von schiffen« ist als Feststellung geschrieben, nicht als "
             "Befehl. Nach Hausregel frage ich nach, statt ihn still umzudeuten. Bis zur Antwort gilt für die U-Boote "
             "Ihre Feuerregel: Feuer frei auf erkannte taiwanische Kriegsschiffe.",
    "abschnitte": [{"kopf": "U-Boote", "fragen": [
        {"frage": "Welche Schiffe sollen Ihre U-Boote angreifen dürfen? Ob ein Angriff gelingt, würfelt die Regel.",
         "felder": [
             {"id": "chn_rf_uboot_ziele", "typ": "auswahl", "label": "Freigabe für die U-Boote", "optionen": OPT,
              "vorbelegung": OPT[0]},
             {"id": "chn_rf_uboot_auftrag", "typ": "langtext", "label": "Auftrag der U-Boote (optional)",
              "platzhalter": "»Die U-Boote sollen … angreifen / weiter leise zur Landezone …«"}]}]}],
    "kenntnis": ["Ein Angriff auf zivile Schiffe ist im Spiel möglich, hat aber politische Folgen nach den Regeln der "
                 "Kampagne."],
    "fuss": "SCHWARZE SEE · Zoom-in ZI-2031-01 · Formular RF-01 · Journal Z6-ZI-19.",
}
if __name__ == "__main__":
    print("geschrieben:", RF.schreibe(ANDI, os.path.join(W, "zug6", "rueckfragen", ANDI["datei"] + ".html")))
