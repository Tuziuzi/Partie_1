#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T1 — Taiwan als eigene Fraktion (Tischentscheidung Z6-052/Z6-057), Handverfahren nach O-23/S-46 sinngemäß.

Kein Werkzeug im Bundle legt eine Fraktion an (Regelprüfung wf_61c11bba-49d, Bereich Taiwan). Dieses Skript bucht
die geprüften Vorschläge (Z6-053 Nr. 4) in BEIDE Stände, mit Beleg je Wert, und zieht genau das von REST ab, was
TWN erhält (Bestand = Buchungssumme, CLAUDE.md §2). Erstbuchung 25.11.2026 ging mit dem Container-Reset verloren
(nicht gepusht); Neubuchung 29.11.2026 mit identischem Skript (Z6-058).

Werte: Bodenpunkte nach SB-1 Variante C (je Zeile α 0,5, RFW 150 → RFW' 130 + TWN 20, Hare-Niemeyer auf REST-100;
hier neu gerechnet mit bodenlage.py). P_raum k = 20/150 der RFW-Zeile. Compute nach BIP-Schlüssel 0,9/35,5 der
REST-Zeile von DW-01 (nennt Taiwan). Start 0, C2 0 (launch_c2-RFW-Zeile nennt Taiwan nicht; ohne Patron kein Zukauf).
ERDE-01: demokratie_reich, K 0,18 (Startwert der Feinstufe; A-6-Block wie die EU, gleicher K und Typ), Parameter
Analog eu [S]; Bevölkerung 23 Mio (Weltvermögen V1.7a). Marken: [C] Kanon/Quelle, [S] Setzung der Spielleitung.

    python3 zug6/skripte/z6_taiwan_aufnahme.py            # Probe: rechnet, prüft, schreibt nichts
    python3 zug6/skripte/z6_taiwan_aufnahme.py --schreiben
"""
import copy
import datetime
import importlib.util
import json
import os
import shutil
import sys

W = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = "/root/.claude/skills/synced/2c0e114f-f980-4879-be59-84347099c9f5_db129feb-ec7e-452e-ac0f-412f398c1773"
GS = os.path.join(W, "stand", "gamestate.json")
ES = os.path.join(W, "stand", "erde01_state_schwarzesee.json")
T1 = "T1 (Z6-052, Z6-057)"


def bodenpunkte():
    spec = importlib.util.spec_from_file_location("bl", B + "/deltav-game-master/scripts/bodenlage.py")
    bl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bl)
    D = bl.DATEN
    mit = {"USA", "CHN", "EU", "IND", "RUS"}
    rest = [k for k in D if k not in mit]
    rfw, A = D["RFW"], 20.0
    out = {"REST": {}, "TWN": {}}
    for i, t in enumerate(["heer", "luft", "sam", "see"]):
        g = {k: (D[k]["ausgaben"] * D[k]["k"] * D[k]["schluessel"][i]) ** 0.5 for k in rest if k != "RFW"}
        g["RFW_ohne"] = ((rfw["ausgaben"] - A) * rfw["k"] * rfw["schluessel"][i]) ** 0.5
        twn = (A * rfw["k"] * rfw["schluessel"][i]) ** 0.5
        hn = bl.hare_niemeyer({"REST": sum(g.values()), "TWN": twn}, 100)
        out["REST"][t], out["TWN"][t] = hn["REST"], hn["TWN"]
    return out


def main():
    schreiben = "--schreiben" in sys.argv
    g = json.load(open(GS, encoding="utf-8"))
    e = json.load(open(ES, encoding="utf-8"))
    F = g["factions"]
    if "TWN" in F or "taiwan" in e["module"]["erde01"]["daten"]["staaten"]:
        sys.exit("TWN/taiwan steht schon im Stand — nichts getan.")
    bp = bodenpunkte()
    assert bp["TWN"] == {"heer": 6, "luft": 6, "sam": 5, "see": 6}, bp
    R = F["REST"]
    for t in ("heer", "luft", "sam", "see"):
        assert R["groundForces"][t] == 100, "REST nicht im Ausgangsstand"

    T = copy.deepcopy(R)
    T.update({
        "id": "TWN", "name": "TWN", "template": "euLike", "originalTemplate": "euLike", "isHuman": False,
        "hasNukes": False, "dependsOn": None, "regime": "democracy", "initialRegime": "democracy",
        "regimeFlipMultiplier": 0.1, "attitude": -2, "personality": "statusQuo", "daredNukes": False,
        "nukeUsesTotal": 0, "forbiddenBreaksTotal": 0, "convertedFromDemToAuto": False,
        "notes": [f"AUFNAHME Zug 6: aus REST herausgeloest nach {T1}; Handverfahren O-23/S-46 sinngemaess, "
                  "Merkmale der RFW-Zeile (diplomacy.md: euLike, ohne Abhaengigkeit, 0,1x) [C]; attitude -2 und "
                  "personality statusQuo Erbe REST [S]."],
        "fleet": {}, "swarms": {}, "designs": {}, "intel": {"detected": {"gruppen": [], "einzeln": {}}},
        "realsatelliten": {},
    })
    T["research"]["ration"] = {"jahr": None, "stufe": None, "verbraucht_durch": None,
                               "_hinweis": R["research"]["ration"].get("_hinweis")}
    T["research"]["_aufnahme"] = ("keine nachgeholte Ration 2030 (gehoert REST, Z6-029, Z6-053 Nr. 4); 2031-2034 keine; "
                                  "erste Ration 2035")
    T["groundForces"] = {**bp["TWN"], "asat": 0,
                         "_beleg": "SB-1 (diplomacy.md) x BL-01 §2 je Zeile, RFW 150 -> RFW' 130 + TWN 20, k 1,00, "
                                   "RFW-Schluessel, Hare-Niemeyer auf REST-100 (bodenlage.py); ASAT 0 = Stufe 0 "
                                   f"(bodenlage.md ASAT-Tafel); {T1}"}
    T["omega"]["p_raum_startbestand_W"] = 200000.0
    T["omega"]["p_raum_watt"] = 200000.0
    T["omega"]["p_raum_beleg"] = ("AUFNAHME Zug 6: RFW-Zeile leistungsbuch.md §6.1 (1,500e6 W) x k 20/150 [S]; "
                                  f"wn02 verlangt > 0 (SB-1); {T1}")
    T["omega"]["leistungsposten"] = []
    T["omega"]["schluesseltechs"] = {"SK-1": "offen", "SK-2": "offen", "SK-3": "offen"}
    ec = T["economy"]
    ec["kriegswirtschaft"].update({"steps_max": 2, "steps_bound": 0, "steps_used": 0, "steps_herkunft": [],
                                   "rolle": "ungebunden", "patron": None, "c2_stufe": "NORMATIV"})
    res = ec["resources"]
    res["launch"].update({"capacity_t_year": 0, "committed_t": 0.0, "restraum_vortrag_t": 0.0})
    res["launch"]["_vortrag_beleg"] = {"gilt_fuer_jahr": 2030, "herkunftsjahr": 2029, "gestartet_gewichtet_t_2029": 0.0,
                                       "regelref": "AUFNAHME Zug 6: launch_c2-RFW-Zeile nennt Taiwan nicht, keine "
                                                   "E-5-Startanlage; ohne Patron kein Zukauf (launch_c2.md) [S]"}
    if isinstance(res.get("c2"), dict):
        res["c2"]["slots_total"] = 0
        res["c2"]["_aufnahme"] = "AUFNAHME Zug 6: 2 x k = 0,27 Slot -> Hare-Niemeyer 0 [S]"
    T["computeConfig"] = {
        "stock_rp": 0.33, "standorte": 1, "ck_rp_year": 0.139, "haertung": {"H0": 1, "H1": 0, "H2": 0, "H3": 0},
        "generation": 1, "zuteilung": {"T": 0, "F": 0, "O": 0, "Z": 0, "D": 0}, "kumuliert_T_rp_jahre": 0,
        "karten_bezahlt": [], "ausfall": [],
        "_beleg": "AUFNAHME Zug 6: DW-01 REST-Zeile nennt Taiwan [C]; BIP-Schluessel 0,9/35,5 = 0,0254 auf 13,0 RP / "
                  "5,5 RP/a [S]; Mindesteinheit 1 Standort H0 (TE-2) [S]"}
    T["private"] = {"modul": "PW-01", "rev": "A", "fraktion": "TWN", "zug": 6, "capacity_t_year": 0.0,
                    "hoechststand_t_year": 0.0, "stockpile_t": 0.0, "linien": [],
                    "_beleg": "AUFNAHME Zug 6: PW-01-Zeile nennt Taiwan nicht -> bleibt bei REST (TE-2) [S]"}

    alt = {"p": R["omega"]["p_raum_watt"], "cc": dict(R["computeConfig"])}
    for t in ("heer", "luft", "sam", "see"):
        R["groundForces"][t] = bp["REST"][t]
    R["groundForces"]["_beleg"] = (R["groundForces"].get("_beleg", "") +
                                   f"; Zug 6: TWN herausgeloest ({T1}), REST 100 -> {bp['REST']} nach SB-1 Variante C")
    R["omega"]["p_raum_watt"] = round(alt["p"] - 200000.0, 1)
    R["omega"]["p_raum_startbestand_W"] = round(R["omega"]["p_raum_startbestand_W"] - 200000.0, 1)
    R["omega"]["p_raum_beleg"] += f" | Zug 6: -200000 W an TWN ({T1})"
    R["computeConfig"]["stock_rp"] = round(alt["cc"]["stock_rp"] - 0.33, 2)
    R["computeConfig"]["standorte"] = alt["cc"]["standorte"] - 1
    R["computeConfig"]["ck_rp_year"] = round(alt["cc"]["ck_rp_year"] - 0.139, 3)
    R["computeConfig"]["haertung"]["H0"] = R["computeConfig"]["haertung"]["H0"] - 1
    R["computeConfig"]["_beleg"] += f" | Zug 6: 0,33 RP / 1 Standort / 0,139 RP/a an TWN ({T1})"
    R.setdefault("notes", []).append(f"Zug 6: Taiwan als TWN herausgeloest ({T1}); Abzuege siehe _beleg-Felder.")
    F["TWN"] = T

    g["zeughaus"]["fraktionen"]["TWN"] = {"_hinweis": "nicht im ZH-01-Datenblatt — GM setzt latenz/lw01 von Hand",
                                          "latenz": "L1", "sprengkoepfe": {"lager": 0},
                                          "_beleg": f"Z-4.1 RFW-Zeile L1 [C]; {T1}"}
    g["eichwerk"]["doktrin"]["TWN"] = "LAUT"
    g["forschung"]["fraktionen"]["TWN"] = copy.deepcopy(g["forschung"]["fraktionen"]["REST"])
    g["bz01"]["serienzaehler"]["TWN"] = {}
    g["bz01"]["klassen_erstbau"]["TWN"] = []
    g["scoring"]["streaks"]["TWN"] = 0
    g["scoring"]["warsWon"]["TWN"] = 0
    g["stellwerkConfig"]["fraktionen"]["TWN"] = {
        "autonomie": "A2", "doktrin": "status-quo", "profil": [5, 5, 5, 5, 5, 5], "verzerrung": 5,
        "zielkarte": "Eigenstaendigkeit und Status quo wahren, Abschreckung durch Verteidigung, Reaktion nach Lage",
        "hinweis": f"{T1}: KI-Fraktion A2 (SV-01 §1); Kaltstartprofil, Verzerrung Vorgabe 5; Kriegsverbot gilt als "
                   "Regel des euLike-Templates, nicht als Setzung der Zielkarte; Zugprotokoll: TWN neu -> A2"}

    d = e["module"]["erde01"]["daten"]
    eu = d["staaten"]["eu"]
    tw = {
        "name": "TAIWAN", "regimetyp": "demokratie_reich",
        "regimetyp_herkunft": f"{T1}; Feinstufe Pflicht (A-6.1/Q7); Parameter Analogzeile eu [S]",
        "bevoelkerung_mio": 23.0, "_bevoelkerung_beleg": "Weltvermoegen V1.7a TW pop 23 [C]",
        "wohlstandsindex": None, "bip_index": None,
        "_offen": "wohlstandsindex, bip_index, terrorlage, Vorschauen nicht gebucht: anteil_p_pl offen (TE-3); "
                  "Nachholung bei der Vollaufstellung zwischen Zug 6 und 7",
        "repression": {"wert": 0.08, "beleg": "Analog eu Startwert 2026 (regler_2026) [S]"},
        "ausschluss": {"wert": 0.0, "beleg": "Motorvorgabe 0,0"},
        "korruption": copy.deepcopy(eu["korruption"]),
        "terrorlage": None, "coup_track_vorschau": None, "kaskade_b2_vorschau": None,
    }
    tw["korruption"]["_beleg"] = ("K 0,18 Startwert der Feinstufe demokratie_reich (kein V-Dem-Beleg im Bundle) [S]; "
                                  "A-6-Werte gleich der eu-Zeile (gleicher K und Typ, nachgerechnet twn_a6.py); "
                                  "A-6.7-Einmalbuchung -1,44 Pp ohne Zielfeld, offen bis Vollaufstellung")
    d["staaten"]["taiwan"] = tw
    d.setdefault("wohlstand_typ", {})["taiwan"] = {"typ": "reich", "beleg": "Weltvermoegen V1.7a TW inc H; demokratie_reich"}
    d.setdefault("wk1_block", {})["taiwan"] = {"block": "REST", "guete": "S",
                                               "beleg": f"{T1}; bisher Teil von rest; Partie ohne WK-01-Index"}
    d["staaten"]["rest"]["bevoelkerung_mio"] = round(d["staaten"]["rest"]["bevoelkerung_mio"] - 23.0, 1)
    e["postfach"]["taiwan"] = {"orders": [], "befunde": [], "archiv": []}
    e["kopf"]["aenderungslog"].append({
        "zug": 6, "hausentscheidung": True,
        "eintrag": f"{T1}: Taiwan als eigener Staat aufgenommen (demokratie_reich, 23 Mio, K 0,18 [S]); rest "
                   "4396 -> 4373 Mio. Kein truth-Block bis zur Vollaufstellung. A-6.7 fuer taiwan offen."})

    print("Bodenpunkte TWN", bp["TWN"], "REST", bp["REST"])
    for t in ("heer", "luft", "sam", "see"):
        s = sum(f["groundForces"][t] for f in F.values())
        print(f"  Summe {t}: {s}")
        assert s == 600, f"BL1 verletzt bei {t}: {s}"
    print("P_raum REST", alt["p"], "->", R["omega"]["p_raum_watt"], "| TWN 200000.0")
    print("Compute REST", alt["cc"]["stock_rp"], "->", R["computeConfig"]["stock_rp"],
          "| Standorte", alt["cc"]["standorte"], "->", R["computeConfig"]["standorte"])
    print("rest Bevoelkerung ->", d["staaten"]["rest"]["bevoelkerung_mio"])

    probe_g = os.path.join(W, "stand", "work", "probe_twn_gamestate.json")
    probe_e = os.path.join(W, "stand", "work", "probe_twn_erde01.json")
    if not schreiben:
        json.dump(g, open(probe_g, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(e, open(probe_e, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("PROBE geschrieben:", probe_g, probe_e, "— Stand unveraendert")
        return
    stempel = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap = os.path.join(W, "stand", "snapshots")
    os.makedirs(snap, exist_ok=True)
    shutil.copy(GS, os.path.join(snap, f"gamestate_vor_z6_taiwan_{stempel}.json"))
    shutil.copy(ES, os.path.join(snap, f"erde01_vor_z6_taiwan_{stempel}.json"))
    json.dump(g, open(GS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(e, open(ES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("GEBUCHT. Sicherungen:", stempel)


if __name__ == "__main__":
    main()
