#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Lagebilder t0 (IND, CHN) und Befehlsformulare Zug 1, Fassung v2 nach Z6-ZI-01 (RF-01, werkzeuge/rueckfrage_formular.py).

Fassung v2 (29.11.2026): Klassenliste der Tischentscheidung Z6-ZI-01; die Formulare heißen Befehle_ZI_2031_01_Z1v2_*,
die Fassung Z1_* bleibt liegen und ist überholt. Harpoon-Werte stehen hier nie — nur ein Verweis auf das lokale Werteblatt
vault/lagebild_<SEITE>_werte.html (skripte/zi_vault_werte.py).

Felder in Wunschform (CLAUDE.md §6: »Ich möchte …«, »Wir befehlen …«); die Antwort kommt als ZH01-ANTWORT zurück und läuft
durch pruefer/befehlspruefer.py. Lagebilder tragen nur, was die Seite weiß (CLAUDE.md §5).

    python3 zug6/zoomin/skripte/zi_lagebild_formulare.py
"""
import html
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
W = os.path.abspath(os.path.join(ZI, "..", ".."))
sys.path.insert(0, os.path.join(W, "werkzeuge"))
import rueckfrage_formular as RF  # noqa: E402

SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
ST = json.load(open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json")))
FORMATION = ["Geschlossen (Schiffe 3–5 nm Abstand)", "Aufgelockert (8–12 nm)", "Gruppen getrennt (Kampfgruppe vorn, Landungsgruppe/Träger zurück)", "Halten in der Startzone"]
EMCON = ["Radar AUS – nur passiv (schweigen)", "Radar AN – aktiv", "gemischt: Geleit aktiv, Hauptschiff passiv"]


def formular(fr, spieler, staat, kurz, schiffe, luft, extra_fragen, kenntnis):
    return {
        "datei": f"Befehle_ZI_2031_01_Z1v2_{spieler.upper()}_{staat.upper()}", "titel": "Gefecht Taiwanstraße · erste Befehle",
        "fraktion": fr, "staat": staat.lower(), "spieler": spieler, "zug": 6,
        "leiste": ["Vertraulich", f"Nur {spieler} · {staat}", "Zoom-in ZI-2031-01 · Zug 1 · Fassung 2"],
        "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl (»Ich möchte …«, »Wir befehlen …«). "
                 "Was dabei herauskommt, würfelt die Regel. Leere Felder bedeuten: weiter wie bisher (Halten in der Startzone, Radar aus).",
        "abschnitte": [
            {"kopf": "1 · Kurs und Formation", "fragen": [
                {"frage": f"Ihre Schiffe: {schiffe}. Orte als »Feld dddd« der Lagekarte, Kurs in Grad, Fahrt in Knoten.", "felder": [
                    {"id": f"{kurz}_formation", "typ": "auswahl", "label": "Formation", "optionen": FORMATION},
                    {"id": f"{kurz}_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld je Gruppe oder Schiff",
                     "platzhalter": "»Ich möchte, dass die Kampfgruppe mit Kurs 110, 18 kn Richtung Feld 2020 läuft …«"},
                    {"id": f"{kurz}_uboot", "typ": "langtext", "label": "U-Boot(e): Raum, Tiefe, Verhalten",
                     "platzhalter": "»Das U-Boot soll in Feld … auf Lauer gehen, nur passiv horchen …«"}]}]},
            {"kopf": "2 · Radar an oder aus (EMCON)", "fragen": [
                {"frage": "Aktives Radar sieht weit, wird aber selbst auf größere Entfernung gepeilt. Passiv bleibt verborgen, sieht aber weniger.", "felder": [
                    {"id": f"{kurz}_emcon", "typ": "auswahl", "label": "Grundhaltung", "optionen": EMCON},
                    {"id": f"{kurz}_emcon_ausnahme", "typ": "text", "label": "Ausnahmen (optional)",
                     "platzhalter": "»Radar an, sobald wir aus der Luft angegriffen werden«"}]}]},
            {"kopf": "3 · Luftoperationen", "fragen": [
                {"frage": f"Ihre Luftmittel: {luft}. Alle stehen zu Beginn am Boden bzw. an Deck. Die Bewaffnung wählen Sie als Ladung »L-Nummer« aus Ihrem Werteblatt.", "felder": [
                    {"id": f"{kurz}_luft", "typ": "langtext", "label": "Starts, Auftrag, Raum, Zahl der Maschinen, Ladung (L-Nummer)",
                     "platzhalter": "»Ich möchte 4 Maschinen mit Ladung L2 als Luftschirm über Feld … und 4 zur Aufklärung Richtung Feld …«"},
                    {"id": f"{kurz}_bordhubschrauber", "typ": "langtext", "label": "Bordhubschrauber und Frühwarnung (optional)",
                     "platzhalter": "»Der Frühwarner soll über Feld … kreisen …«"}]}]},
            {"kopf": "4 · Ziele und Feuer", "fragen": [
                {"frage": "Zu Beginn liegt keine Ortung des Gegners vor. Sie können Regeln festlegen, wann und worauf gefeuert wird.", "felder": [
                    {"id": f"{kurz}_feuerregel", "typ": "auswahl", "label": "Feuerregel",
                     "optionen": ["Feuer nur auf Befehl", "Feuer frei auf erkannte Kriegsschiffe und Kampfflugzeuge Taiwans", "nur Selbstverteidigung"]},
                    {"id": f"{kurz}_ziele", "typ": "langtext", "label": "Vorrangige Ziele (optional)",
                     "platzhalter": "»Vorrang haben gegnerische Zerstörer, dann Fregatten …«"}]}]},
            {"kopf": "5 · Landungsvorbereitung", "fragen": extra_fragen},
        ],
        "kenntnis": kenntnis,
        "fuss": "SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehle Zug 1 · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
    }


GEMEINSAM = [
    "Indien und China kämpfen in einem Lager; Beschuss untereinander ist ausgeschlossen. Keine Kernwaffen.",
    "Die Startpositionen in der Lagekarte sind ein Vorschlag der Spielleitung innerhalb Ihrer Startzone; Ihr erster Befehl darf sie ordnen.",
    "Die Klassen gelten nach Tischentscheidung Z6-ZI-01. Die Harpoon-Spielwerte Ihrer eigenen Einheiten stehen in Ihrem Werteblatt, das Ihnen lokal zugestellt wird (nicht weitergeben).",
    "Frühwarnung und Bordhubschrauber sind eine Ergänzung der Spielleitung [S] (Z6-ZI-01 Nr. 2).",
]
CHN = formular("CHN", "Andi", "China", "chn",
               "1 Type 055, 3 Type 052D, 2 Type 054A, 1 Type 075 (Hubschrauberträger), 1 Type 071 (Docklandungsschiff), 2 U-Boote Type 039A/B, 1 Atom-U-Boot Type 093A",
               "24 J-16, 16 J-10C, 8 J-20, 12 Wing Loong II und 12 CH-4B (Drohnen, Fujian), 1 Frühwarner KJ-500 (Fujian), 12 Kampfhubschrauber Z-10 (auf dem Type 075), Bordhubschrauber Z-9 auf Type 055/052D/054A",
               [{"frage": "Zwei amphibische Brigaden (10 000 Mann, 150 Schützenpanzer ZBD-05, 36 Rohre). Type 075 und Type 071 fassen nur einen Teil; "
                          "der übrige Transportraum ist eine offene Tischfrage.", "felder": [
                   {"id": "chn_landung_vorbereitung", "typ": "langtext", "label": "Vorbereitung der Landung",
                    "platzhalter": "»Ich möchte, dass die Landungsgruppe hinter der Kampfgruppe bleibt, bis …«"},
                   {"id": "chn_landestrand", "typ": "auswahl", "label": "Bevorzugter Abschnitt in TW-N",
                    "optionen": ["Strand Taoyuan (Guanyin–Dayuan)", "Tamsui-Mündung / Hafen Taipeh", "Hafen Keelung", "noch offen"]},
                   {"id": "chn_yuan_ausfuehrung", "typ": "auswahl", "label": "Ausführung der zwei Yuan-Boote (Tischentscheidung nennt 039A/B)",
                    "optionen": ["beide 039B (Vorschlag der Spielleitung)", "ein 039A und ein 039B", "beide 039A"]},
                   {"id": "chn_hauswerte_anmerkung", "typ": "langtext", "label": "Anmerkung an den Tisch zu den indischen Hauswerten (optional)",
                    "platzhalter": "»Ich möchte, dass der Tisch … prüft« — Einwände gehen an den Tisch, nicht an Indien"}]}],
               GEMEINSAM + ["Auflage: Rückzug ab 30 % Verlust (gemessen nach Gewicht der Einheiten).",
                            "Indiens Schiffe laufen mit Hauswerten der Spielleitung, weil die Harpoon-Datenbank die heutige indische Marine nicht kennt (Tischentscheidung Z6-ZI-01 Nr. 3). Sie wurden dazu nicht gefragt; Ihr Einwand geht an den Tisch."])
IND = formular("IND", "Jakob", "Indien", "ind",
               "Träger Vikrant, Zerstörer Visakhapatnam-Klasse, Fregatte Nilgiri-Klasse (P-17A), 1 U-Boot Kalvari-Klasse",
               "16 MiG-29K und 2 Frühwarnhubschrauber Ka-31 an Deck der Vikrant, Bordhubschrauber MH-60R auf Vikrant, Visakhapatnam und Nilgiri",
               [{"frage": "Ihr amphibischer Verband (2 000 Mann) hat im Paket kein eigenes Landungsschiff; wie er übersetzt, ist eine offene Tischfrage.", "felder": [
                   {"id": "ind_landung_vorbereitung", "typ": "langtext", "label": "Vorbereitung der Landung",
                    "platzhalter": "»Ich möchte, dass der Träger die Landung Chinas aus der Luft deckt …«"},
                   {"id": "ind_landestrand", "typ": "auswahl", "label": "Bevorzugter Abschnitt in TW-N",
                    "optionen": ["Strand Taoyuan (Guanyin–Dayuan)", "Tamsui-Mündung / Hafen Taipeh", "Hafen Keelung", "noch offen"]}]}],
               GEMEINSAM)

for b in (CHN, IND):
    print("geschrieben:", RF.schreibe(b, os.path.join(W, "zug6", "rueckfragen", b["datei"] + ".html")))

# ------------------------------------------------------------------ Lagebilder
STIL = open(os.path.join(ZI, "karte_IND.html")).read().split("<style>")[1].split("</style>")[0]


def bh_text(u):
    bh = u.get("bordhubschrauber") or {}
    return f' · an Bord {bh["anzahl"]} {bh["klasse"]}' if bh.get("anzahl") else ""


def lagebild(seite, spieler, staat, partner, partner_name, formular_datei, karte):
    eig = [u for u in ST["red"]["units"] if u["seite"] == seite]
    zeilen = "".join(f'<tr><td>{html.escape((u.get("klasse_real") or u["name"]) + (" × " + str(u["anzahl"]) if u.get("anzahl") else "") + bh_text(u))}</td>'
                     f'<td class="z">Feld {u["feld"]}</td></tr>' for u in eig)
    pz = SZ["startzonen"][partner]
    eigz = SZ["startzonen"][seite]
    entf = [e for e in SZ["karte"]["entfernungen"] if ("Startzone " + seite) in e["von"]]
    ez = "".join(f'<li>{html.escape(e["nach"])}: {e["nm"]:g} nm, Peilung {e["peilung_grad"]:03d}°</li>' for e in entf)
    u = SZ["zeit_und_umwelt"]
    auflage = "Rückzug ab 30 % Verlust; keine Kernwaffen." if seite == "CHN" else "Keine Kernwaffen."
    partner_pak = ("China: 8 große Kampfschiffe (Type 055, 3 Type 052D, 2 Type 054A, Type 075, Type 071), 3 U-Boote, 48 Kampfflugzeuge, 24 Drohnen, 12 Kampfhubschrauber, 10 000 Mann"
                   if partner == "CHN" else "Indien: Träger Vikrant mit Visakhapatnam und Nilgiri, 1 U-Boot Kalvari, 16 MiG-29K, 2 000 Mann")
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lagebild {staat} t0</title><style>{STIL}</style></head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>ZI-2031-01 · t0</span></div>
<div><h1>Lagebild {staat} · Gefechtsbeginn</h1><p class="hinweis" style="margin:.3rem 0 0">{u["datum"]["wert"]} (Vorschlag), {u["startzeit_lokal"]["wert"]} Uhr Ortszeit, Nacht. Sonnenaufgang {u["sonne"]["sonnenaufgang"]}. Mond: {dict(NEW="Neumond", QUARTER="Viertel", GIBBOUS="Dreiviertel", FULL="Vollmond")[u["moon_phase"]["wert"]]}.</p></div>
<section class="karte-box"><h2>Lage</h2><ul>
<li>Indien und China greifen Taiwan gemeinsam an. Ziel dieses Gefechts: <b>Landungskopf in Nordtaiwan (TW-N: Taipeh, Keelung, Taoyuan) bilden und halten.</b></li>
<li>Erst das See- und Luftgefecht in der Straße; wer durchkommt, landet.</li>
<li><b>Feind:</b> Ihr Verband hat noch nichts geortet. Über Taiwans Schiffe, U-Boote und Flugzeuge wissen Sie zu Beginn nur, was öffentlich ist: Häfen und Flugplätze der Insel (Karte).</li>
<li><b>Verbündeter:</b> {partner_name} sammelt in der {html.escape(pz["name"])} (Feld {pz["feld"]}). {partner_pak}. Einen gemeinsamen Datenlink gibt es vorerst nicht (Tischfrage).</li>
<li><b>Auflagen:</b> {auflage} Kein Beschuss des Verbündeten.</li></ul></section>
<section class="karte-box"><h2>Eigene Kräfte · {html.escape(eigz["name"])}</h2><div class="tab"><table>{zeilen}</table></div></section>
<section class="karte-box"><h2>Entfernungen ab eigener Startzone</h2><ul>{ez}</ul></section>
<section class="karte-box"><h2>Werte Ihrer Einheiten</h2><p>Die Harpoon-Werte Ihrer eigenen Klassen (Schaden, Fahrt, Sensoren, Waffen, Ladungen L1 …) stehen in Ihrem Werteblatt
<b>lagebild_{seite}_werte.html</b>, das Sie lokal erhalten. Es bleibt bei Ihnen und kommt nicht ins Repo.</p>
<p class="hinweis">Klassen nach Tischentscheidung Z6-ZI-01.{" Indiens Schiffe: Hauswerte der Spielleitung (Z6-ZI-01 Nr. 3)." if seite == "IND" else ""}</p></section>
<section class="karte-box"><h2>Umwelt</h2><ul><li>Straße vor TW-N flach: {SZ["zeit_und_umwelt"]["water_depth_m"]["kampfraum"]["min"]}–{SZ["zeit_und_umwelt"]["water_depth_m"]["kampfraum"]["max"]} m — schlecht für U-Boote, Sonar eingeschränkt.</li>
<li>Seegang, Sicht und Wind legt der Tisch vor Zug 1 fest.</li></ul></section>
<section class="karte-box"><h2>Ihre ersten Befehle</h2><p>Bitte füllen Sie das Formular aus und senden Sie den kopierten Block zurück:</p>
<p><a href="../rueckfragen/{formular_datei}.html">{formular_datei}.html</a> · Lagekarte: <a href="{karte}">{karte}</a></p>
<p class="hinweis">Felder: Kurs und Formation · Radar an/aus · Luftoperationen · Ziele und Feuer · Landungsvorbereitung. Als Wunsch schreiben; das Ergebnis würfelt die Regel. Das frühere Formular (ohne »v2«) ist überholt.</p></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_lagebild_formulare.py</p>
</div></body></html>"""


open(os.path.join(ZI, "lagebild_IND_t0.html"), "w").write(lagebild("IND", "Jakob", "Indien", "CHN", "China", IND["datei"], "karte_IND.html"))
open(os.path.join(ZI, "lagebild_CHN_t0.html"), "w").write(lagebild("CHN", "Andi", "China", "IND", "Indien", CHN["datei"], "karte_CHN.html"))
print("Lagebilder geschrieben")
