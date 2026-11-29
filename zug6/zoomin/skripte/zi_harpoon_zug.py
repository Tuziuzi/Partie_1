#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Harpoon-V-Auflösung Intermediate Turn 1 (0400–0430) durch den Excon.

Liest NUR die Werte unter vault/ (gitignoriert) und schreibt die Werte-Ergebnisse NUR nach vault/.
Dieses Skript enthält keine Buchwerte: Radar-, Sonar-, ES-Werte, Fahrten und Größenklassen kommen zur Laufzeit aus
vault/einheiten_werte.json und vault/hpn_gamestate_werte.json. Konstanten hier sind Regelwortlaut
(harpoon5-game-master references/*.md) oder Setzungen der Spielleitung [S] (Journal Z6-ZI-04).

Würfe: Muster K13/E46 random.Random(f"{seed}|{zweck}"), Seed nach Z6-ZI-02 (Start 20310300, Zug n 20310300+n).
Jeder Wurf wird in vault/wuerfe_ZI.json protokolliert; ein vorhandener Wurf mit gleichem Zweck wird gelesen, nie neu
gewürfelt (gleiches Ergebnis, weil seedtreu — die Datei ist trotzdem die Quelle).

    python3 zug6/zoomin/skripte/zi_harpoon_zug.py
"""
import copy
import json
import math
import os
import random

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
V = os.path.join(ZI, "vault")
W = json.load(open(os.path.join(V, "hpn_gamestate_werte_t0.json")))  # Stand t0 (Sicherung), damit ein Neulauf nicht doppelt bucht
EW = json.load(open(os.path.join(V, "einheiten_werte.json")))
SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
WUERFE_PFAD = os.path.join(V, "wuerfe_ZI.json")

BASIS_SEED = 20310300
ZUG = 1
SEED = BASIS_SEED + ZUG
T0, T1 = 0, 30            # Minuten ab 0400
ZEIT_ENDE = "0430"

# ------------------------------------------------------------------ Würfelprotokoll
if os.path.exists(WUERFE_PFAD):
    WP = json.load(open(WUERFE_PFAD))
else:
    WP = {"_blatt": "Wurfprotokoll ZI-2031-01 — NUR SPIELLEITUNG (vault/). Muster K13/E46: random.Random(f'{seed}|{zweck}'); "
                    "Seeds Z6-ZI-02 (Basis 20310300, Harpoon-Zug n = 20310300+n). Nie neu würfeln.", "wuerfe": []}


def wurf(seed, zweck, seiten=100, regel="", ziel=None):
    for w in WP["wuerfe"]:
        if w["seed"] == seed and w["zweck"] == zweck:
            return w["ergebnis"]
    r = random.Random(f"{seed}|{zweck}").randint(1, seiten)
    WP["wuerfe"].append({"nr": len(WP["wuerfe"]) + 1, "seed": seed, "zweck": zweck, "wuerfel": f"1W{seiten}",
                         "ergebnis": r, "regel": regel, "erfolg_bei": ziel,
                         "erfolg": (r <= ziel) if isinstance(ziel, (int, float)) else None})
    return r


def wurf_extern(seed, zweck, ergebnis, regel, werkzeug):
    for w in WP["wuerfe"]:
        if w["zweck"] == zweck:
            return
    WP["wuerfe"].append({"nr": len(WP["wuerfe"]) + 1, "seed": seed, "zweck": zweck, "wuerfel": "GG-01 Doktrinvarianz",
                         "ergebnis": ergebnis, "regel": regel, "werkzeug": werkzeug})


# ------------------------------------------------------------------ Systemsätze
SYS = {}
for s in EW["systemsaetze"]:
    SYS.setdefault(s["name"].strip(" ]"), s)


def sys_suche(name):
    n = name.split("[")[0].split("(")[0].strip(" ]").replace("F/A 2 ", "")
    for k, s in SYS.items():
        if k == n or k.startswith(n) or n.startswith(k.split(" /")[0].split(",")[0]):
            if s["annex"] in ("J1", "J3", "K1"):
                return s
    return None


def num(v):
    try:
        return float(str(v).split("/")[0].split("-")[0].strip())
    except Exception:
        return None


SIG_KEYS = {"Large": ["large", "lge"], "Medium": ["detection_medium", "detection_med", "med", "medium"],
            "Small": ["detection_range_small", "range_small", "small"], "VSmall": ["range_vsmall", "vsmall"],
            "Stealthy": ["stealthy"]}


def radar_reichweite(s, sig):
    w = s["werte"]
    for k in SIG_KEYS[sig]:
        if k in w and num(w[k]) is not None:
            return num(w[k])
    return None


def radar_max(s):
    w = s["werte"]
    vals = [num(w[k]) for ks in SIG_KEYS.values() for k in ks if k in w and num(w[k]) is not None]
    return max(vals) if vals else None


def radar_funktion(s):
    w = s["werte"]
    return str(w.get("function") or w.get("function_2") or "")


def radar_gen(s):
    return int(num(s["werte"].get("gen")) or 3)


def ist_lpi(s):
    return "LPI" in str(s["werte"].get("remarks", "")) or "LPI" in radar_funktion(s)


# ------------------------------------------------------------------ Regelwortlaut (Zitate im Protokoll)
ES_MULT = {1: 1.1, 2: 1.2, 3: 1.3, 4: 1.4, 5: 1.5, 6: 1.6}                 # detection.md §4
RESISTENZ = {1: 2, 2: 5, 3: 8, 4: 12, 5: 15, 6: 18}                        # detection.md §2
CLUTTER_SS3 = {"ship_ss": 2, "ship_as": 5, "air_as": 2, "air_vlow": 4}      # detection.md §2, Seegang 3
NETTO = {0: 1.0, 1: .85, 2: .70, 3: .60, 4: .50, 5: .40, 6: .35, 7: .30, 8: .25, 9: .20, 10: .15, 11: .10, 12: .05}
SONAR_MULT = [(-10, .05), (-8, .10), (-6, .15), (-4, .20), (-3, .25), (-2, .30), (-1, .40), (0, 1.0), (1, 1.25),
              (2, 1.5), (3, 2.0), (4, 2.5), (6, 4.0), (8, 6.0), (10, 9.0)]  # detection.md §5.3
NOISE = {"Loud": 6, "Noisy": 3, "Quiet": 0, "VQuiet": -3, "EQuiet": -6}     # detection.md §5.2
PASSIV_FAHRT = [  # Kontakt (Zeile) gegen Sucher (Spalte 0–8, 9–15, 16–20, 21–25, 26–30, 30+) — detection.md §5.2
    [0, -1, -3, -6, -8, None], [1, 0, -2, -4, -6, None], [2, 1, -1, -3, -5, None],
    [3, 2, 0, -2, -4, None], [4, 3, 1, -1, -3, None], [5, 4, 2, 0, -2, None]]
ES_PEILUNG = {2: 15.0, 3: 11.75, 4: 8.5, 5: 5.25, 6: 2.0}  # »Gen 2+ = ±2°–15°« linear verteilt [Lesart S]

# ------------------------------------------------------------------ Setzungen [S] (Journal Z6-ZI-04)
ANTENNE_M = {"A": 25.0, "B": 25.0, "C": 20.0, "D": 15.0, "E": 15.0}
HOEHE_M = {"MEDIUM": 5800.0, "LOW": 150.0, "HIGH": 9000.0}  # Medium: Regelbeispiel »aircraft at Medium ≈ 170 nmi«
LINKOU_M = 250.0
VERDUNSTUNG_LOS = {"VSmall": 35.0, "Small": 35 + 35 / 3, "Medium": 35 + 70 / 3, "Large": 70.0, "Med": 35 + 70 / 3}


def horizont(h1_m, h2_m):
    """detection.md §1: Horizon (nmi) ≈ 1.23 × √(height in feet), je Ende."""
    return 1.23 * (math.sqrt(h1_m / 0.3048) + math.sqrt(h2_m / 0.3048))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def peilung(a, b):
    return (math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360


def feld(x, y):
    return f"{int(math.floor((x + 100) / 10)) + 10:02d}{int(math.floor((y + 100) / 10)) + 10:02d}"


def feldmitte(f):
    return (int(f[:2]) - 10) * 10 - 100 + 5, (int(f[2:]) - 10) * 10 - 100 + 5


def gehe(p, ziel, strecke):
    d = dist(p, ziel)
    if d <= strecke or d == 0:
        return ziel, d
    return (p[0] + (ziel[0] - p[0]) * strecke / d, p[1] + (ziel[1] - p[1]) * strecke / d), d


def kurs_strecke(p, kurs, strecke):
    r = math.radians(kurs)
    return (p[0] + strecke * math.sin(r), p[1] + strecke * math.cos(r))


ORTE = {k: (o["x_nm"], o["y_nm"]) for k, o in SZ["karte"]["orte"].items()}
U = {u["id"]: u for u in W["red"]["units"] + W["blue"]["units"]}
ALT = copy.deepcopy(W)
LOG = []          # Protokollzeilen (Excon, mit Werten)
OEFFENTLICH = []  # wertefreie Zeilen


def log(t):
    LOG.append(t)


# ================================================================== 0. Startwürfe und Setzungen
log("## 0 · Startwürfe (Seed 20310300) und Setzungen vor dem Plotten")
d = wurf(BASIS_SEED, "ZI-2031-01/Start/Oberflaechenduct D100<=25",
         regel="detection.md §3 Surface Duct: »Spring 15% … (+10% near land …)« → 25 % (szenario zeit_und_umwelt.duct)", ziel=25)
log(f"- RULE: detection.md §3 »Surface Duct … Probability: Summer 20%, Spring/Fall 15%, Winter 5% (+10% near land, +10% hot climate)«. "
    f"INPUTS: Frühjahr 15 % + Landnähe 10 % = 25 % (heißes Klima nicht gelesen, Szenario). ROLL: 1W100 = {d} (Seed 20310300, Zweck "
    f"»ZI-2031-01/Start/Oberflaechenduct D100<=25«). RESULT: {'Oberflächenduct' if d <= 25 else 'KEIN Oberflächenduct'}.")
DUCT_OBERFL = d <= 25

DOKTRIN = json.load(open(os.path.join(V, "gg01", "doktrin_seekrieg_vorsichtig_20310300.json")))
for v in DOKTRIN["varianz"]:
    wurf_extern(BASIS_SEED, v["zweck"], v["versatz"], "GG-01 regeln.md §7 Doktrinvarianz (Stufen ±1, Prozent ±10/±5)",
                "gg01.py doktrin --profil seekrieg_vorsichtig --spiel harpoon --seed 20310300 --offen")
log("- RULE: GG-01 §7 »Je Partie und Feld ein Wurf aus random.Random('<Partieseed>|Doktrinvarianz|<Profil>|<Feld>')«. "
    "ROLL (gg01.py doktrin --seed 20310300 --offen): " + "; ".join(f"{v['feld']} {v['basis']}→{v['wert']} ({v['versatz']:+d})" for v in DOKTRIN["varianz"])
    + ". RESULT: Taiwan führt mit " + json.dumps(DOKTRIN["werte"], ensure_ascii=False) + ".")

W["environment"].update({
    "sea_state": 3, "time_of_day": "NIGHT", "duct": "verdunstung" if not DUCT_OBERFL else "oberflaeche+verdunstung",
    "visibility_pct": 80, "layer_depth": "NONE", "rain": "NONE", "biologics": "LIGHT", "shipping_traffic": "HEAVY",
    "wind_speed_kts": "≤5 [Lesart: Z6-ZI-02 (c) ordnet den Ductwurf an, dessen Vorbedingung Wind ≤5 kts ist]",
    "_quelle": "Z6-ZI-02 (c) Seegang 3, Nacht, Ductwurf; (d) übrige Vorschläge des Szenarios [S]; Wurf Start: 1W100=%d" % d})
log("- Umwelt nach Z6-ZI-02 (c)/(d): Seegang 3, Nacht (Mond Viertel), Sicht 80 % [S], Schicht NONE [S], Regen NONE [S], "
    "Biologics LIGHT [S], Schiffsverkehr HEAVY [S]; Verdunstungsduct vorhanden (Wind ≤30 kts, Lesart Szenario), Oberflächenduct "
    + ("JA" if DUCT_OBERFL else "NEIN") + ".")

# ---------- Transportraum: Type-072-LST nach Bedarf (Z6-ZI-02 a)
lst_blatt = EW["klassen"].get("Type 072A, Type 072B") or next(v for k, v in EW["klassen"].items() if k.startswith("Type 072"))
TRUPPEN_GESAMT = 10000 + 2000
FASSUNG = {"Type 075": 1200, "Type 071": 800, "Type 072A/B": 250}  # Güte C, öffentliche Angaben [S]
rest = TRUPPEN_GESAMT - FASSUNG["Type 075"] - FASSUNG["Type 071"]
N_LST = math.ceil(rest / FASSUNG["Type 072A/B"])
lhd = U["CHN-LHD-1"]
lst = {
    "id": "CHN-LST-GRP", "name": f"{N_LST} × Type 072A/B [Yuting II] (Landungsschiffe, Z6-ZI-02 a)", "side": "RED", "seite": "CHN",
    "type": "LST", "klasse_real": "Type 072A/072B [Yuting II]", "werteblock": "Type 072A, Type 072B", "anzahl": N_LST,
    "beleg": "Z6-ZI-02 (a) »China erhaelt zusaetzliche Type-072-LST nach Bedarf«", "size_class": "C",
    "position_nmi": {"x": round(lhd["position_nmi"]["x"] - 2.5, 2), "y": round(lhd["position_nmi"]["y"] + 1.0, 2)},
    "feld": None, "depth": "SURFACE", "status": "OK", "emcon": "PASSIVE", "radar_on": False, "lw01": "grosskampfschiff",
    "verluste": 0, "ladung": {"CHN": rest - 2000, "IND": 2000},
    "notes": f"Bedarf: {TRUPPEN_GESAMT} Mann − Type 075 ({FASSUNG['Type 075']}) − Type 071 ({FASSUNG['Type 071']}) = {rest}; je LST "
             f"{FASSUNG['Type 072A/B']} Mann (Güte C) → {N_LST}. Klassenbestand laut Blatt in_class 9 + 6 = 15 — die Zahl übersteigt den "
             "Bestand; Tischfrage (Z6-ZI-04 Nr. 2). LW-01-Gewicht als grosskampfschiff je Schiff [S].",
    "werte": {"size_class": "C", "damage_pts_max_je_schiff": lst_blatt.get("dp"), "params": lst_blatt.get("params"),
              "schaden": lst_blatt.get("schaden"), "sensors_blatt": lst_blatt.get("sensoren")},
    "sensors": {"blatt": lst_blatt.get("sensoren")},
}
if "CHN-LST-GRP" not in U:
    W["red"]["units"].append(lst)
    U["CHN-LST-GRP"] = lst
U["IND-AMPH-1"]["status"] = "eingeschifft auf CHN-LST-GRP (8 Schiffe, Z6-ZI-02 a)"
log(f"- Transportraum (Z6-ZI-02 a): {N_LST} Type 072A/B in der chinesischen Landungsgruppe; Indiens 2 000 Mann auf 8 davon. "
    f"Rechnung: {TRUPPEN_GESAMT} − {FASSUNG['Type 075']} − {FASSUNG['Type 071']} = {rest}; {rest}/{FASSUNG['Type 072A/B']} → {N_LST}. "
    "Klassenbestand 15 überschritten → Tischfrage.")

# ================================================================== 1. Plotten (stehende Befehle)
log("\n## 1 · Plotphase Zug 1 (0400) — Befehle als stehende Befehle")


def max_fahrt(uid):
    u = U[uid]
    return float(u.get("speed_max_kts") or (u.get("werte") or {}).get("speed_max_kts") or 20)


lst_max = float((lst_blatt.get("schaden") or {}).get("surf_speed", [20])[0]) if isinstance(lst_blatt.get("schaden"), dict) else None
if not lst_max:
    for k in ("surf_speed_table", "speed_table"):
        if lst_blatt.get(k):
            lst_max = float(lst_blatt[k][0])
    lst_max = lst_max or float(num(lst_blatt.get("fahrt_kn")) or num(lst_blatt.get("speed_kts")) or 20)
CHN_SCHIFFE = ["CHN-DDG-1", "CHN-DDG-2", "CHN-DDG-3", "CHN-DDG-4", "CHN-FFG-1", "CHN-FFG-2", "CHN-LHD-1", "CHN-LPD-1", "CHN-LST-GRP"]
IND_SCHIFFE = ["IND-CV-1", "IND-DDG-1", "IND-FFG-1"]
v_chn = 0.75 * min([max_fahrt(i) for i in CHN_SCHIFFE if i != "CHN-LST-GRP"] + [lst_max])
v_ind = 0.75 * min(max_fahrt(i) for i in IND_SCHIFFE)
v_chn, v_ind = round(v_chn), round(v_ind)
TREFF = feldmitte("1519")
log(f"- Kriterium Marschfahrt (Befehle ohne Fahrt, CLAUDE.md §6.7 Delegation): 75 % der Höchstfahrt des langsamsten Schiffs der Gruppe "
    f"(Grenze der Stufe 0–75 %, movement.md §1). CHN: min = {min([max_fahrt(i) for i in CHN_SCHIFFE if i != 'CHN-LST-GRP'] + [lst_max]):g} kn → {v_chn} kn; "
    f"IND: min = {min(max_fahrt(i) for i in IND_SCHIFFE):g} kn → {v_ind} kn.")
log(f"- Treffpunkt »15/19« = Feld 1519, Mitte x={TREFF[0]}, y={TREFF[1]} nm (Wassertiefe 69 m, See).")


def gruppe_bewegen(ids, v, ziel, minuten):
    pts = [(U[i]["position_nmi"]["x"], U[i]["position_nmi"]["y"]) for i in ids]
    mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    kurs = peilung((mx, my), ziel)
    s = v * minuten / 60.0
    rest_d = dist((mx, my), ziel)
    s = min(s, rest_d)
    dx, dy = s * math.sin(math.radians(kurs)), s * math.cos(math.radians(kurs))
    for i in ids:
        u = U[i]
        u["position_nmi"] = {"x": round(u["position_nmi"]["x"] + dx, 2), "y": round(u["position_nmi"]["y"] + dy, 2)}
        u["course_deg"], u["speed_kts"] = round(kurs), v
    return kurs, (mx, my), rest_d


# EMCON
for i in ["CHN-DDG-1", "CHN-DDG-2", "CHN-DDG-3", "CHN-DDG-4", "CHN-FFG-1", "CHN-FFG-2"]:
    U[i]["emcon"], U[i]["radar_on"] = "ACTIVE (Geleit)", True
for i in ["CHN-LHD-1", "CHN-LPD-1", "CHN-LST-GRP"]:
    U[i]["emcon"], U[i]["radar_on"] = "PASSIVE (Hauptschiffe Landungsgruppe)", False
for i in ["IND-DDG-1", "IND-FFG-1"]:
    U[i]["emcon"], U[i]["radar_on"] = "ACTIVE (Geleit)", True
U["IND-CV-1"]["emcon"], U["IND-CV-1"]["radar_on"] = "PASSIVE (Hauptschiff)", False
for i in ["CHN-SS-1", "CHN-SS-2", "CHN-SSN-1", "IND-SS-1", "TWN-SS-1", "TWN-SS-2"]:
    U[i]["emcon"], U[i]["radar_on"], U[i]["sonar_mode"] = "SILENT", False, "passiv"
for i in ["TWN-DDG-1", "TWN-DDG-2", "TWN-FFG-1", "TWN-FFG-2", "TWN-FF-1", "TWN-FF-2"]:
    U[i]["emcon"], U[i]["radar_on"], U[i]["sonar_mode"] = "PASSIVE (ESM an, Link empfangen)", False, "passiv"
log("- EMCON CHN »gemischt: Geleit aktiv, Hauptschiff passiv« [Lesart Z6-ZI-04 Nr. 4]: Geleit = Type 055, 3× Type 052D, 2× Type 054A "
    "(Suchradare AN, Feuerleitradare aus); Hauptschiffe = Type 075, Type 071, LST (passiv). Ausnahme »Radar an sobald Luftangriff« stehend.")
log("- EMCON IND: Geleit Visakhapatnam + Nilgiri AN, Vikrant passiv. TWN: EMCON PASSIVE (Befehlssatz), Ausnahme Tien Kung III Linkou "
    "(Befehl 13: Radar AN im ersten Zug).")

# ================================================================== 2. Bewegungsphase
log("\n## 2 · Bewegungsphase 0400–0430 (30 min = Fahrt/2 nm, SKILL.md §1)")
kurs_c, mc, rc = gruppe_bewegen(CHN_SCHIFFE, v_chn, TREFF, 30)
kurs_i, mi, ri = gruppe_bewegen(IND_SCHIFFE, v_ind, TREFF, 30)
log(f"- CHN-Kampf- und Landungsgruppe (Schwerpunkt {mc[0]:.1f}/{mc[1]:.1f}): Kurs {round(kurs_c):03d}, {v_chn} kn, {v_chn / 2:g} nm; Rest bis Treffpunkt "
    f"{rc - v_chn / 2:.1f} nm (Ankunft rechnerisch {rc / v_chn * 60:.0f} min nach 0400). Landungsgruppe bleibt westlich/achteraus der Kampfschiffe.")
log(f"- IND-Gruppe (Schwerpunkt {mi[0]:.1f}/{mi[1]:.1f}): Kurs {round(kurs_i):03d}, {v_ind} kn, {v_ind / 2:g} nm; Rest {ri - v_ind / 2:.1f} nm "
    f"(Ankunft rechnerisch {ri / v_ind * 60:.0f} min nach 0400).")
U["IND-AMPH-1"]["position_nmi"] = dict(U["CHN-LST-GRP"]["position_nmi"])
U["CHN-BDE-1"]["position_nmi"] = dict(U["CHN-LHD-1"]["position_nmi"])
U["CHN-BDE-1"]["status"] = "eingeschifft CHN-LHD-1 und CHN-LST-GRP (Z6-ZI-02 a)"
U["CHN-BDE-2"]["status"] = "eingeschifft CHN-LPD-1 und CHN-LST-GRP (Z6-ZI-02 a)"
for bord, schiff in (("IND-AIR-MIG29K", "IND-CV-1"), ("IND-AEW-KA31", "IND-CV-1"), ("CHN-HEL-Z10", "CHN-LHD-1")):
    U[bord]["position_nmi"] = dict(U[schiff]["position_nmi"])
U["IND-AIR-MIG29K"]["status"] = "AN DECK: 8 bewaffnet (leichte Luft-Luft-Ladung) startbereit ab 0430 für Aufklärung, 8 bereit ohne Auftrag"
for i in ("CHN-AIR-J16", "CHN-AIR-J10C", "CHN-AIR-J20", "CHN-UAV-WL2", "CHN-UAV-CH4B"):
    U[i]["status"] = "AM BODEN, Bewaffnen seit 0400 (Zahl und Ladung im Befehl offen)"
U["CHN-AEW-KJ500"]["status"] = "AM BODEN, Start frühestens 0440 (Aufklärung)"
U["CHN-BDE-2"]["position_nmi"] = dict(U["CHN-LPD-1"]["position_nmi"])

# U-Boote
ZIEL_TWN_N = (W["ziele"][0]["position_nmi"]["x"], W["ziele"][0]["position_nmi"]["y"])
for i in ["CHN-SS-1", "CHN-SS-2", "CHN-SSN-1"]:
    u = U[i]
    p = (u["position_nmi"]["x"], u["position_nmi"]["y"])
    k = peilung(p, ZIEL_TWN_N)
    np_ = kurs_strecke(p, k, 2.5)
    u["position_nmi"] = {"x": round(np_[0], 2), "y": round(np_[1], 2)}
    u["course_deg"], u["speed_kts"], u["depth"] = round(k), 5, "SHALLOW"
log("- CHN-U-Boote »ausschalten verteidigung« [Kriterium Z6-ZI-04 Nr. 5]: Marsch auf den Landeabschnitt TW-N (Zielpunkt des Szenarios), "
    "leise Fahrt 5 kn (AIP-Grenze ≤5 kts, movement.md §4; Passivband 0–8), Tiefe SHALLOW (Wassertiefe 36–60 m), Sonar passiv.")
U["IND-SS-1"].update({"course_deg": None, "speed_kts": 3, "depth": "SHALLOW"})
log("- IND-SS-1 Kalvari: kein Befehl → Vorgabe des Formulars »Halten in der Startzone« (Kreisen 3 kn, Ort unverändert), SHALLOW, passiv.")

TWN_ZUEGE = {"TWN-DDG-1": (250, 12), "TWN-DDG-2": (250, 12), "TWN-FFG-1": (135, 10), "TWN-FFG-2": (135, 10),
             "TWN-FF-1": (55, 15), "TWN-FF-2": (55, 15), "TWN-SS-1": (45, 4), "TWN-SS-2": (90, 4)}
for i, (k, v) in TWN_ZUEGE.items():
    u = U[i]
    np_ = kurs_strecke((u["position_nmi"]["x"], u["position_nmi"]["y"]), k, v / 2)
    u["position_nmi"] = {"x": round(np_[0], 2), "y": round(np_[1], 2)}
    u["course_deg"], u["speed_kts"] = k, v
    if i.startswith("TWN-SS"):
        u["depth"] = "SHALLOW"
log("- TWN nach KI-Befehlen 1–5 (GG-01): Verband OST 250/12 kn, Verband TAMSUI 135/10 kn, Verband GUANYIN 055/15 kn, Hai Kun 045/4 kn, "
    "Hai Lung 090/4 kn (alle SHALLOW bzw. Oberfläche).")

# ---------- Luft: Bereitschaft [S] Z6-ZI-04 Nr. 3
log("- Bereitschaft der Luftfahrzeuge [S, Z6-ZI-04 Nr. 3]: um 0400 betankt, Besatzungen in Alarmbereitschaft; Bewaffnung liegt, wenn der "
    "Befehl die Ladung nennt — dann gilt die Alarmzeit (movement.md §11 »Alert«: Small 20, Medium/Large 40 min, Hubschrauber halb). "
    "Ohne genannte Ladung beginnt das Bewaffnen um 0400 (»Arm AAM/Gun« Small 30, »Arm Guided« Medium 60 min). Startrate von Land: "
    "RULES-GAP, gesetzt 1 Maschine je 30 s (Fly-off-Rate, advanced-air-operations) [S].")
FLUEGE = []


def flug(fid, parent, n, basis, ziel, start_min, v, hoehe, radar, auftrag, sensor_es_gen, signatur):
    p0 = basis
    flugzeit = max(0, T1 - start_min - (n - 1) * 0.5)
    if start_min >= T1:
        return None
    pos, d0 = gehe(p0, ziel, v * flugzeit / 60.0)
    f = {"id": fid, "name": f"{n} × {U[parent]['klasse_real']} ({auftrag})", "side": U[parent]["side"], "seite": U[parent]["seite"],
         "type": "HELO" if "HEL" in fid or "S70" in fid else "AIR", "gruppe_von": parent, "anzahl": n,
         "position_nmi": {"x": round(pos[0], 2), "y": round(pos[1], 2)}, "altitude": hoehe, "radar_on": radar,
         "status": "IN DER LUFT", "auftrag": auftrag, "start": f"04{start_min:02d}", "ziel_nmi": {"x": round(ziel[0], 2), "y": round(ziel[1], 2)},
         "am_ziel": dist(pos, ziel) < 0.5, "es_gen": sensor_es_gen, "signatur": signatur, "kurs_deg": round(peilung(p0, ziel))}
    FLUEGE.append(f)
    return f


HUALIEN, HSINCHU = ORTE["HUALIEN"], ORTE["HSINCHU"]
f16 = U["TWN-AIR-F16B70"]["werte"] if "werte" in U["TWN-AIR-F16B70"] else {}
f16_cruise = float(U["TWN-AIR-F16B70"]["werte"]["params"]["speeds"]["med"]["cruise"]) if U["TWN-AIR-F16B70"].get("werte", {}).get("params") else None


def reise(uid, band="med"):
    w = U[uid].get("werte", {})
    sp = (w.get("params") or {}).get("speeds") or w.get("speeds") or {}
    return float(num((sp.get(band) or sp.get("low") or {}).get("cruise")))


def sig(uid):
    w = U[uid].get("werte", {})
    return (w.get("params") or {}).get("signature") or w.get("signature") or "Small"


v_f16, v_m2k = reise("TWN-AIR-F16B70"), reise("TWN-AIR-M2000")
flug("TWN-AIR-F16-CAP1", "TWN-AIR-F16B70", 2, HUALIEN, feldmitte("2421"), 20, v_f16, "MEDIUM", False, "CAP Rotte 1 über Feld 2421", 2, sig("TWN-AIR-F16B70"))
flug("TWN-AIR-F16-CAP2", "TWN-AIR-F16B70", 2, HUALIEN, feldmitte("2220"), 20, v_f16, "MEDIUM", False, "CAP Rotte 2 über Feld 2220", 2, sig("TWN-AIR-F16B70"))
flug("TWN-AIR-M2K-CAP", "TWN-AIR-M2000", 2, HSINCHU, (20.0, 0.0), 20, v_m2k, "MEDIUM", False, "QRA-CAP über Feld 2119/2220", 2, sig("TWN-AIR-M2000"))
# Bordhubschrauber S-70C (Alarmzeit Small 20 → Hubschrauber halb = 10 min)
s70 = next(s for s in [EW["klassen"].get("S-70C(M) Sheng Ying")] if s)
s70_v = float(num(((s70.get("params") or {}).get("speeds") or {}).get("low", {}).get("cruise")) or 0) if isinstance(s70, dict) else 0
if not s70_v:
    s70_v = float(json.dumps(s70).split('"cruise": "')[1].split('"')[0])
for hid, schiff, zf in (("TWN-HEL-S70-DDG1", "TWN-DDG-1", "2622"), ("TWN-HEL-S70-FFG1", "TWN-FFG-1", "2321"), ("TWN-HEL-S70-FF1", "TWN-FF-1", "2120")):
    u = ALT["blue"]["units"][[x["id"] for x in ALT["blue"]["units"]].index(schiff)]
    p0 = (u["position_nmi"]["x"], u["position_nmi"]["y"])
    f = flug(hid, schiff, 1, p0, feldmitte(zf), 10, s70_v, "LOW", False, f"U-Jagd-Sicherung Feld {zf}, Suchradar aus", 2, "Small")
    f["name"] = f"1 × S-70C(M) von {schiff} (U-Jagd-Sicherung Feld {zf})"
    f["type"] = "HELO"
log(f"- TWN-Starts: F-16 CAP 2 Rotten ab 0420 (Hualien → Feld 2421 / 2220, MEDIUM, Radar aus, {v_f16:g} kts Reise), Mirage 2000-5 QRA-CAP "
    f"2 Maschinen ab 0420 (Hsinchu → Eckpunkt Feld 2119/2220), S-70C(M) ab 0410 von Kee Lung, Cheng Kung, Kang Ding ({s70_v:g} kts, LOW). "
    "E-2K und Begleitschutz: Alarmzeit Medium 40 min → Start 0440 (Zug 2). F-16 Alarm, Seeziel-Alarm, F-CK-1, Mirage-Alarm: am Boden. "
    "F-16-Aufklärung: Start 0442 befohlen (Zug 2). AH-64E: Verlegung über Land (ohne Wirkung auf See).")
log("- CHN-Luft: Befehl ohne Zahl und Ladung (Aufklärung »sinnvoll«, Flugplätze, Luftabwehr). Kriterium Z6-ZI-04 Nr. 6: Aufklärung = das "
    "eigens dafür vorhandene Mittel KJ-500 (Large, Alarmzeit 40 min → frühestens 0440); Schläge ohne Ladung → Bewaffnen ab 0400 "
    "(»Arm Guided« Medium 60 min → frühestens 0500). Kein chinesisches Luftfahrzeug vor 0430 in der Luft.")
log("- IND-Luft: »4 Aufklärung Richtung Treffpunkt, 4 nach 2121« ohne Ladung → Kriterium Z6-ZI-04 Nr. 6: Kampfflugzeuge fliegen nicht "
    "unbewaffnet in den Kampfraum; leichteste Luft-Luft-Ladung, »Arm AAM/Gun« Small 30 min → Start ab 0430 (Zug 2). Ka-31, MH-60R: "
    "nicht befohlen → an Deck.")
for f in FLUEGE:
    log(f"  - {f['id']}: {f['anzahl']} Lfz, Start {f['start']}, Ort 0430 x={f['position_nmi']['x']}, y={f['position_nmi']['y']} (Feld "
        f"{feld(f['position_nmi']['x'], f['position_nmi']['y'])}), {f['altitude']}, {'am Ziel' if f['am_ziel'] else 'im Anflug'}.")

for u in list(U.values()):
    if "position_nmi" in u and u["position_nmi"]:
        u["feld"] = feld(u["position_nmi"]["x"], u["position_nmi"]["y"])
for f in FLUEGE:
    f["feld"] = feld(f["position_nmi"]["x"], f["position_nmi"]["y"])

# ================================================================== 3. Ortungsphase 0430
log("\n## 3 · Ortungsphase 0430 (detection.md)")


def pos(e):
    return (e["position_nmi"]["x"], e["position_nmi"]["y"])


def antenne(e):
    if e.get("type") in ("AIR", "HELO"):
        return HOEHE_M[e["altitude"]]
    if e.get("id") == "TWN-TK3-LINKOU":
        return LINKOU_M
    if e.get("depth") not in (None, "SURFACE"):
        return None
    return ANTENNE_M.get((e.get("size_class") or e.get("werte", {}).get("size_class") or "C")[0], 20.0)


def ziel_signatur(e):
    if e.get("type") in ("AIR", "HELO"):
        s = e.get("signatur") or "Small"
        if (e.get("anzahl") or 1) >= 9:
            stufen = ["Stealthy", "VSmall", "Small", "Medium", "Large"]
            s = stufen[min(4, stufen.index(s) + 2)]
        elif (e.get("anzahl") or 1) >= 3:
            stufen = ["Stealthy", "VSmall", "Small", "Medium", "Large"]
            s = stufen[min(4, stufen.index(s) + 1)]
        return s
    p = (e.get("werte") or {}).get("params") or {}
    s = p.get("signature_size") or "Small"
    return {"Med": "Medium"}.get(s, s)


def sensoren(e):
    return [x.split("|")[0].strip() for x in ((e.get("sensors") or {}).get("blatt") or [])]


def es_gen(e):
    if e.get("es_gen"):
        return e["es_gen"]
    g = ((e.get("werte") or {}).get("params") or {}).get("es")
    return int(str(g)[0]) if g and str(g)[0].isdigit() else None


def los(a, b):
    ha, hb = antenne(a), antenne(b)
    if ha is None or hb is None:
        return 0.0, "getaucht"
    h = horizont(ha, hb)
    art = "Horizont"
    luft = a.get("type") in ("AIR", "HELO") or b.get("type") in ("AIR", "HELO")
    if not luft:
        sa = ziel_signatur(a)
        if sa in ("VSmall", "Small"):
            dl = VERDUNSTUNG_LOS[ziel_signatur(b)]
            if dl > h:
                h, art = dl, "Verdunstungsduct"
    return h, art


SEITE_VON = {}
for u in W["red"]["units"] + W["blue"]["units"]:
    SEITE_VON[u["id"]] = u["seite"]
for f in FLUEGE:
    SEITE_VON[f["id"]] = f["seite"]
GEGNER = {"CHN": "TWN", "IND": "TWN", "TWN": ("CHN", "IND")}

TK = {"id": "TWN-TK3-LINKOU", "name": "Tien Kung III Batterie Linkou (Radar AN, Befehl 13)", "seite": "TWN", "side": "BLUE",
      "position_nmi": {"x": ORTE["LINKOU"][0], "y": ORTE["LINKOU"][1]}, "type": "LAND-SAM", "radar_on": True}

beobachter = [u for u in W["red"]["units"] + W["blue"]["units"] if u.get("position_nmi") and u["type"] not in ("AIR", "HELO", "LAND")] + FLUEGE
ziele = [u for u in W["red"]["units"] + W["blue"]["units"] if u.get("position_nmi") and u["type"] not in ("AIR", "HELO", "LAND")] + FLUEGE

DET = []   # (beobachter, ziel, sensor, art, details)

# --- 3a Radar
log("### 3a Radar — RULE detection.md §1 »Surface contacts within range: 100% automatic«; Luft: Suchradar im Bereich (combat-surface.md §1 "
    "Schritt 1 »Find detection range (air search/3D radar vs horizon)«); §2 Clutter »Net Clutter = Largest Clutter − Resistance«; "
    "§1 »Horizon (nmi) ≈ 1.23 × √(height in feet)«")
for b in beobachter:
    if not b.get("radar_on"):
        continue
    if b.get("type") in ("AIR", "HELO"):
        continue
    for rn in sensoren(b):
        s = sys_suche(rn)
        if not s or s["annex"] not in ("J1", "J3"):
            continue
        fn = radar_funktion(s)
        gen = radar_gen(s)
        for z in ziele:
            if SEITE_VON[z["id"]] not in (GEGNER[b["seite"]] if isinstance(GEGNER[b["seite"]], tuple) else (GEGNER[b["seite"]],)):
                continue
            if z.get("depth") not in (None, "SURFACE") and z.get("type") not in ("AIR", "HELO"):
                continue
            luft = z.get("type") in ("AIR", "HELO")
            if luft and not any(t in fn for t in ("AS", "3D", "2D", "LAS", "HF")):
                continue
            if not luft and not any(t in fn for t in ("SS", "Nav", "LAS", "3D", "AS")):
                continue
            rr = radar_reichweite(s, ziel_signatur(z))
            if rr is None:
                continue
            clutter = CLUTTER_SS3["ship_as"] if luft else CLUTTER_SS3["ship_ss"]
            netto = max(0, clutter - RESISTENZ[min(6, gen)])
            r_eff = rr * NETTO.get(netto, 0.05)
            d_ = dist(pos(b), pos(z))
            h, art = los(b, z)
            erfasst = d_ <= r_eff and d_ <= h
            if d_ <= max(r_eff, h) + 40:
                DET.append({"beob": b["id"], "ziel": z["id"], "sensor": f"Radar {rn} ({fn}, Gen {gen})", "art": "radar",
                            "entf": round(d_, 1), "reichweite": round(r_eff, 1), "los": round(h, 1), "los_art": art,
                            "erfasst": erfasst, "peil": round(peilung(pos(b), pos(z))), "netto_clutter": netto,
                            "ziel_sig": ziel_signatur(z)})

# --- 3b ES
log("### 3b ES — RULE detection.md §4 »Detection Range = Radar's own range × ES Gen Multiplier … LPI radar penalty: subtract 1.0 … "
    "Search radars: 90% per Tactical Turn; automatic in Intermediate Turns … Bearing accuracy: … Gen 2+ = ±2°–15° with type ID«. "
    "RWR der Kampfflugzeuge als ES ihrer Generation [Lesart S, Z6-ZI-04 Nr. 7].")
emitter = [u for u in W["red"]["units"] + W["blue"]["units"] if u.get("radar_on")] + [TK]
for b in beobachter:
    g = es_gen(b)
    if not g:
        continue
    if b.get("depth") not in (None, "SURFACE") and b.get("type") not in ("AIR", "HELO"):
        continue
    for e in emitter:
        if SEITE_VON.get(e["id"], e.get("seite")) not in (GEGNER[b["seite"]] if isinstance(GEGNER[b["seite"]], tuple) else (GEGNER[b["seite"]],)):
            continue
        rads = [sys_suche(x) for x in sensoren(e)] if e["id"] != "TWN-TK3-LINKOU" else []
        if e["id"] == "TWN-TK3-LINKOU":
            h = horizont(antenne(b), LINKOU_M)
            d_ = dist(pos(b), pos(e))
            DET.append({"beob": b["id"], "ziel": e["id"], "sensor": f"ES Gen {g}", "art": "es", "entf": round(d_, 1),
                        "reichweite": None, "los": round(h, 1), "los_art": "Horizont", "erfasst": False,
                        "peil": round(peilung(pos(b), pos(e))), "hinweis": "Reichweite des TK-III-Radars ohne Satz (RULES-GAP); entscheidet nicht, weil außerhalb LOS"
                        if d_ > h else "RULES-GAP Radarwert TK-III"})
            continue
        for rn, s in zip(sensoren(e), rads):
            if not s or s["annex"] not in ("J1", "J3"):
                continue
            mult = ES_MULT[min(6, g)] - (1.0 if ist_lpi(s) else 0.0)
            es_r = radar_max(s) * mult
            d_ = dist(pos(b), pos(e))
            h, art = los(b, e)
            erfasst = d_ <= es_r and d_ <= h
            if d_ <= max(es_r, h) + 40:
                DET.append({"beob": b["id"], "ziel": e["id"], "sensor": f"ES Gen {g} gegen {rn}{' (LPI)' if ist_lpi(s) else ''}", "art": "es",
                            "entf": round(d_, 1), "reichweite": round(es_r, 1), "los": round(h, 1), "los_art": art, "erfasst": erfasst,
                            "peil": round(peilung(pos(b), pos(e))), "genauigkeit": ES_PEILUNG.get(min(6, g)), "emitter_typ": rn})

# --- 3c Sonar passiv
log("### 3c Sonar passiv — RULE detection.md §5.3 »Detection chance ≈ 50% × (Modified Range / Actual Range). Cap at 90%. Roll D100: "
    "success if ≤ chance«; Modifikatoren §5.2 (Geräusch, Fahrt, Seegang 3 = 0, Schiffsverkehr HEAVY −6, Biologics LIGHT −1 bei LMF–HF, "
    "Flachwasser VLF/LF/LMF −3, MF −2, HF −1). Gewürfelt wird nur, wo die Chance ≥ 1 % ist (bei 1W100 ist <1 % nicht erreichbar).")


def sonar_mult(m):
    if m <= -10:
        return .05
    if m >= 10:
        return 9.0 + (m - 10)
    for (a, ra), (b2, rb) in zip(SONAR_MULT, SONAR_MULT[1:]):
        if a <= m <= b2:
            return ra + (rb - ra) * (m - a) / (b2 - a)


def fahrtband(v):
    v = v or 0
    for i, g in enumerate((8, 15, 20, 25, 30)):
        if v <= g:
            return i
    return 5


def baender(text):
    t = text.replace("a", "")
    order = ["VLF", "LF", "LMF", "MF", "HF"]
    teile = t.split("-")
    if len(teile) == 2 and teile[0] in order and teile[1] in order:
        return order[order.index(teile[0]):order.index(teile[1]) + 1]
    return [x for x in teile if x in order] or ["MF"]


SONAR_HAUS = {"SUBTICS-Sonaranlage": [("Bug", 3.5, "LMF-MF"), ("Flanke", 3.5, "LF-LMF")],
              "Hai-Kun-Sonaranlage": [("Bug", 3.5, "LMF-MF"), ("Flanke", 4.0, "LF-LMF"), ("Passive Entfernungsmessung", 3.0, "LMF-MF")]}


def passive_sonare(e):
    out = []
    for rn in sensoren(e):
        if "SUBTICS" in rn:
            out += [(f"SUBTICS {a}", r, bnd) for a, r, bnd in SONAR_HAUS["SUBTICS-Sonaranlage"]]
            continue
        if "Hai Kun suite" in rn:
            out += [(f"Hai-Kun {a}", r, bnd) for a, r, bnd in SONAR_HAUS["Hai-Kun-Sonaranlage"]]
            continue
        s = sys_suche(rn)
        if s and s["annex"] == "K1":
            w = s["werte"]
            r = num(w.get("base_passive_range"))
            bnd = w.get("freq_banda") or w.get("banda") or "MF"
            if r:
                out.append((rn, r, bnd))
    return out


def rauschen(z):
    p = (z.get("werte") or {}).get("params") or {}
    return p.get("signature_noise") or "Quiet"


SONAR = []
for b in beobachter:
    if b.get("type") in ("AIR", "HELO") or b["seite"] == "TWN" and False:
        continue
    for name, base, bnd in passive_sonare(b):
        for z in ziele:
            if z.get("type") in ("AIR", "HELO"):
                continue
            if SEITE_VON[z["id"]] not in (GEGNER[b["seite"]] if isinstance(GEGNER[b["seite"]], tuple) else (GEGNER[b["seite"]],)):
                continue
            d_ = dist(pos(b), pos(z))
            best = None
            for band in baender(bnd):
                m = NOISE.get(rauschen(z), 0)
                zeile, spalte = fahrtband(z.get("speed_kts")), fahrtband(b.get("speed_kts"))
                fm = PASSIV_FAHRT[zeile][spalte]
                if fm is None:
                    continue
                m += fm + 0 - 6
                m += -1 if band in ("LMF", "MF", "HF") else 0
                m += {"VLF": -3, "LF": -3, "LMF": -3, "MF": -2, "HF": -1}[band]
                mr = base * sonar_mult(m)
                ch = min(90.0, 50.0 * mr / d_) if d_ > 0 else 90.0
                if best is None or ch > best[0]:
                    best = (ch, band, m, mr)
            if best:
                SONAR.append({"beob": b["id"], "ziel": z["id"], "sonar": name, "band": best[1], "mod": best[2],
                              "mod_reichweite": round(best[3], 3), "entf": round(d_, 1), "chance": round(best[0], 2)})
roll_sonar = [s for s in SONAR if s["chance"] >= 1.0]
for s in roll_sonar:
    r = wurf(SEED, f"Z1/0430/Sonar passiv {s['beob']}->{s['ziel']}/{s['sonar']}", regel="detection.md §5.3", ziel=int(s["chance"]))
    s["wurf"] = r
    s["erfasst"] = r <= int(s["chance"])
    DET.append({"beob": s["beob"], "ziel": s["ziel"], "sensor": f"Sonar passiv {s['sonar']}", "art": "sonar", "entf": s["entf"],
                "erfasst": s["erfasst"], "peil": None, "chance": s["chance"], "wurf": r})
log(f"- Sonarpaare gerechnet: {len(SONAR)}; höchste Chance {max([s['chance'] for s in SONAR] + [0]):.2f} % "
    f"({max(SONAR, key=lambda s: s['chance'])['beob'] + ' → ' + max(SONAR, key=lambda s: s['chance'])['ziel'] if SONAR else '-'}); "
    f"Würfe nötig: {len(roll_sonar)}.")

# --- 3d Sicht
log("### 3d Sicht — RULE detection.md §9 Tafel (kyds bei 100 % Sicht, skaliert, durch Horizont begrenzt); Nacht, Sicht 80 % [S]. "
    "Größte Tafelreichweite 40 kyds = 20 nm.")
naechst = min((dist(pos(a), pos(b)), a["id"], b["id"]) for a in beobachter for b in ziele
              if a.get("type") not in ("AIR", "HELO") and b.get("type") not in ("AIR", "HELO")
              and SEITE_VON[b["id"]] in (GEGNER[a["seite"]] if isinstance(GEGNER[a["seite"]], tuple) else (GEGNER[a["seite"]],)))
log(f"- Kürzester Abstand Schiff/Boot zu gegnerischem Schiff/Boot: {naechst[0]:.1f} nm ({naechst[1]} ↔ {naechst[2]}) > 20 nm → keine Sichtung.")

# ================================================================== 4. Kontakte je Seite
log(f"- Geprüfte Sensorpaare Radar/ES: {len([x for x in DET if x['art'] in ('radar', 'es')])}, davon erfasst "
    f"{len([x for x in DET if x['art'] in ('radar', 'es') and x['erfasst']])}; vollständige Tafel in vault/zug1_rechnung.json. Erfasst:")
for d_ in DET:
    if d_["art"] in ("radar", "es") and d_["erfasst"]:
        log(f"- {d_['beob']} → {d_['ziel']}: {d_['sensor']}; Abstand {d_['entf']} nm, Reichweite {d_['reichweite']}, LOS {d_['los']} "
            f"({d_['los_art']}) → {'ERFASST' if d_['erfasst'] else 'nein'}")

ziel_obj = {u["id"]: u for u in W["red"]["units"] + W["blue"]["units"]}
ziel_obj.update({f["id"]: f for f in FLUEGE})
ziel_obj["TWN-TK3-LINKOU"] = TK
KONT = {"CHN": {}, "IND": {}, "TWN": {}}
for d_ in DET:
    if not d_["erfasst"]:
        continue
    s = SEITE_VON.get(d_["beob"])
    k = KONT[s].setdefault(d_["ziel"], {"sensoren": [], "beobachter": [], "es": []})
    k["sensoren"].append(d_["sensor"])
    k["beobachter"].append(d_["beob"])
    if d_["art"] == "es":
        k["es"].append(d_)
    if d_["art"] == "radar":
        k["radar"] = True

ZEITSTEMPEL = "0430"
for seite in ("CHN", "IND", "TWN"):
    blk = "blue" if seite == "TWN" else "red"
    nr = len([c for c in W[blk].get("contacts", []) if c.get("seite") == seite])
    for zid, k in sorted(KONT[seite].items()):
        nr += 1
        z = ziel_obj[zid]
        zp = pos(z)
        radar = k.get("radar")
        if radar:
            b0 = ziel_obj[k["beobachter"][0]]
            luft = z.get("type") in ("AIR", "HELO")
            kontakt = {"kontakt": f"#{nr}", "seite": seite, "gm_ref": zid, "zug": 1, "zeit": ZEITSTEMPEL, "sensor": "Radar",
                       "peilung_deg": round(peilung(pos(b0), zp)), "entfernung_nmi": round(dist(pos(b0), zp), 1),
                       "bezug": b0["id"], "feld": feld(*zp), "position_nmi": {"x": round(zp[0], 1), "y": round(zp[1], 1)},
                       "fc_loesung": "NA", "track_turns": 0, "kurs_deg": None, "fahrt_kts": None,
                       "klassifikation": "LUFT" if luft else "OBERFLAECHE",
                       "hoehe": z.get("altitude") if luft else None, "anzahl_geschaetzt": "Einzel- oder Rottenziel" if luft else None,
                       "erfasst_von": sorted(set(k["beobachter"])),
                       "bericht": f"Radarkontakt {'Luft, Höhe MEDIUM (3D-Radar), Einzel- oder Rottenziel' if luft else 'Oberfläche'}, Feld {feld(*zp)}, unidentifiziert (keine Kennung, Kurs/Fahrt erst nach Track)"}
        else:
            es = k["es"]
            typen = sorted({x["emitter_typ"].split(" [")[0].strip() for x in es})
            peil = {x["beob"]: (x["peil"], x["genauigkeit"]) for x in es}
            # Kreuzpeilung [Lesart S, Z6-ZI-04 Nr. 7]: zwei Peilungen schneiden sich in einem begrenzten Gebiet, wenn ihr
            # Winkelabstand größer ist als die Summe ihrer Genauigkeiten (±a1 + ±a2).
            pl = list(peil.values())
            kreuz = any(abs(((a[0] - b[0] + 180) % 360) - 180) > a[1] + b[1] for ii, a in enumerate(pl) for b in pl[ii + 1:])
            fehler = None
            if kreuz:
                fehler = round(max(dist(pos(ziel_obj[bb]), zp) * math.tan(math.radians(gg)) for bb, (pp, gg) in peil.items()), 1)
            kontakt = {"kontakt": f"#{nr}", "seite": seite, "gm_ref": zid, "zug": 1, "zeit": ZEITSTEMPEL, "sensor": "ES",
                       "peilungen": [{"von": bb, "peilung_deg": pp, "genauigkeit_deg": gg} for bb, (pp, gg) in peil.items()],
                       "emitter": typen, "kreuzpeilung": kreuz,
                       "feld": feld(*zp) if kreuz else None, "fehlerradius_nmi": fehler,
                       "fc_loesung": "NA", "track_turns": 0, "klassifikation": "OBERFLAECHE",
                       "peilung_deg": es[0]["peil"], "bezug": es[0]["beob"],
                       "bericht": ("Radarsender " + ", ".join(typen) + "; Peilungen: "
                                   + "; ".join(f"{pp:03d}° ±{gg:g}° von {bb} (Feld {feld(*pos(ziel_obj[bb]))})" for bb, (pp, gg) in peil.items())
                                   + (f"; Kreuzpeilung Feld {feld(*zp)} ±{fehler} nm" if kreuz else "; keine Kreuzpeilung (Winkelabstand ≤ Summe der Genauigkeiten), Entfernung unbekannt"))}
        W[blk].setdefault("contacts", []).append(kontakt)

# ================================================================== 5. Auflösungsphase / Prüfungen
v_chn_verlust = 0.0
log("\n## 4 · Waffen, Schaden, Auflösung")
log("- Intermediate Turn: »Movement and detection only. No combat.« (SKILL.md §1) — kein Waffeneinsatz, kein Schaden, keine Verluste.")
log(f"- CHN-Rückzugsauflage (Szenario siegbedingungen.rueckzug_chn, Schwelle 0,30): v = {v_chn_verlust:.2f} → greift nicht.")
log("- Kernwaffen: keine (Auflage). GG-01 §15: in der Phase fiel kein Entscheid Taiwans an (keine Lage, die eine stehende Weisung "
    "auslöst: kein Luftangriff, kein Flugkörper, kein klassifizierter Landungsverband).")

# ================================================================== 6. Stand schreiben
for u in W["red"]["units"] + W["blue"]["units"]:
    if u["id"] in ("TWN-AIR-F16B70", "TWN-AIR-M2000"):
        n_luft = sum(f["anzahl"] for f in FLUEGE if f["gruppe_von"] == u["id"])
        u["in_der_luft"] = n_luft
        u["status"] = f"{u['anzahl'] - n_luft} AM BODEN (Alarm/Bereitschaft), {n_luft} IN DER LUFT"
for f in FLUEGE:
    blk = "blue" if f["seite"] == "TWN" else "red"
    W[blk]["units"] = [x for x in W[blk]["units"] if x["id"] != f["id"]] + [f]
W["master_plot"]["all_units"] = sorted(set(W["master_plot"]["all_units"]) | {"CHN-LST-GRP"} | {f["id"] for f in FLUEGE})
W["turn_number"] = 1
W["game_time"] = ZEIT_ENDE
W["turn_type"] = "TACTICAL (ab 0430, Kontakt in der Ortungsphase Zug 1 — SKILL.md §3.1 Nr. 3, §3.3)"
W["turn_log"].append({"zug": 1, "zeit": "0400-0430", "art": "INTERMEDIATE", "ereignis": "Bewegung, Starts, Ortung; erster Kontakt beider "
                      "Lager um 0430; Halt am ersten Entscheidungspunkt", "seed": SEED})
W["dice_log"] = [{"datei": "vault/wuerfe_ZI.json", "anzahl": len(WP["wuerfe"])}]
W["halt"] = {"zeit": "0430", "grund": "erster Feindkontakt beider Lager (Ortungsphase Zug 1)", "naechster_zug": "Tactical Turn 2 (0430–0433), Seed 20310302"}
json.dump(W, open(os.path.join(V, "hpn_gamestate_werte.json"), "w"), ensure_ascii=False, indent=1)
json.dump(WP, open(WUERFE_PFAD, "w"), ensure_ascii=False, indent=1)
json.dump({"det": DET, "sonar": SONAR, "fluege": FLUEGE, "kontakte": {s: list(k.keys()) for s, k in KONT.items()},
           "v_chn": v_chn, "v_ind": v_ind, "kurs_chn": kurs_c, "kurs_ind": kurs_i, "n_lst": N_LST},
          open(os.path.join(V, "zug1_rechnung.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(V, "zug1_log.md"), "w").write("\n".join(LOG) + "\n")
print("\n".join(LOG))
print("\nKONTAKTE:", {s: sorted(k.keys()) for s, k in KONT.items()})
