#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Harpoon-V-Auflösung der taktischen Züge ab 0430 (3-Minuten-Züge) durch den Excon.

Fortsetzung von zi_harpoon_zug.py (Intermediate Turn 1). Startstand: vault/hpn_gamestate_werte_t0430.json (Sicherung des Stands
nach Zug 1; wird beim ersten Lauf aus vault/hpn_gamestate_werte.json angelegt), damit ein Neulauf nicht doppelt bucht.
Liest Werte NUR aus vault/ und schreibt Werte NUR nach vault/. Konstanten hier sind Regelwortlaut (harpoon5-game-master
references/*.md) oder Setzungen der Spielleitung [S] (Journal Z6-ZI-04, Z6-ZI-06, Z6-ZI-07).

Würfe: Muster K13/E46 random.Random(f"{seed}|{zweck}"), Seed Harpoon-Zug n = 20310300+n (Z6-ZI-02). Jeder Wurf steht in
vault/wuerfe_ZI.json; ein vorhandener Wurf (gleicher Seed und Zweck) wird gelesen, nie neu gewürfelt.

Halt am ersten echten Entscheidungspunkt eines Spielers (Auftrag Z6-ZI-07), spätestens 0615.

    python3 zug6/zoomin/skripte/zi_harpoon_taktisch.py
"""
import copy
import json
import math
import os
import random
import shutil

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
V = os.path.join(ZI, "vault")
START = os.path.join(V, "hpn_gamestate_werte_t0430.json")
if not os.path.exists(START):
    shutil.copy(os.path.join(V, "hpn_gamestate_werte.json"), START)
W = json.load(open(START))
EW = json.load(open(os.path.join(V, "einheiten_werte.json")))
SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
R1 = json.load(open(os.path.join(V, "zug1_rechnung.json")))
DOKTRIN = json.load(open(os.path.join(V, "gg01", "doktrin_seekrieg_vorsichtig_20310300.json")))
WUERFE_PFAD = os.path.join(V, "wuerfe_ZI.json")
WP = json.load(open(WUERFE_PFAD))
BASIS_SEED = 20310300
ZEIT_MAX = 6 * 60 + 15     # 0615 (Auftrag)
LOG = []


def log(t):
    LOG.append(t)


def wurf(seed, zweck, seiten=100, regel="", ziel=None):
    for w in WP["wuerfe"]:
        if w["seed"] == seed and w["zweck"] == zweck:
            return w["ergebnis"]
    r = random.Random(f"{seed}|{zweck}").randint(1, seiten)
    WP["wuerfe"].append({"nr": len(WP["wuerfe"]) + 1, "seed": seed, "zweck": zweck, "wuerfel": f"1W{seiten}",
                         "ergebnis": r, "regel": regel, "erfolg_bei": ziel,
                         "erfolg": (r <= ziel) if isinstance(ziel, (int, float)) else None})
    return r


# ------------------------------------------------------------------ Systemsätze (wie zi_harpoon_zug.py)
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


def sys_name(name):
    for k, s in SYS.items():
        if k == name or k.startswith(name):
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


# ------------------------------------------------------------------ Regelwortlaut
ES_MULT = {1: 1.1, 2: 1.2, 3: 1.3, 4: 1.4, 5: 1.5, 6: 1.6}                 # detection.md §4
RESISTENZ = {1: 2, 2: 5, 3: 8, 4: 12, 5: 15, 6: 18}                        # detection.md §2
CLUTTER_SS3 = {"ship_ss": 2, "ship_as": 5, "air_as": 2, "air_vlow": 4}      # detection.md §2, Seegang 3
NETTO = {0: 1.0, 1: .85, 2: .70, 3: .60, 4: .50, 5: .40, 6: .35, 7: .30, 8: .25, 9: .20, 10: .15, 11: .10, 12: .05}
SONAR_MULT = [(-10, .05), (-8, .10), (-6, .15), (-4, .20), (-3, .25), (-2, .30), (-1, .40), (0, 1.0), (1, 1.25),
              (2, 1.5), (3, 2.0), (4, 2.5), (6, 4.0), (8, 6.0), (10, 9.0)]  # detection.md §5.3
NOISE = {"Loud": 6, "Noisy": 3, "Quiet": 0, "VQuiet": -3, "EQuiet": -6}     # detection.md §5.2
PASSIV_FAHRT = [[0, -1, -3, -6, -8, None], [1, 0, -2, -4, -6, None], [2, 1, -1, -3, -5, None],
                [3, 2, 0, -2, -4, None], [4, 3, 1, -1, -3, None], [5, 4, 2, 0, -2, None]]
ES_PEILUNG = {2: 15.0, 3: 11.75, 4: 8.5, 5: 5.25, 6: 2.0}  # »Gen 2+ = ±2°–15°« linear [Lesart S, Zug 1]
ES_SUCH_CHANCE = 90                                          # detection.md §4 »Search radars: 90% per Tactical Turn«
ANTENNE_M = {"A": 25.0, "B": 25.0, "C": 20.0, "D": 15.0, "E": 15.0}
HOEHE_M = {"MEDIUM": 5800.0, "LOW": 150.0, "HIGH": 9000.0}
VERDUNSTUNG_LOS = {"VSmall": 35.0, "Small": 35 + 35 / 3, "Medium": 35 + 70 / 3, "Large": 70.0, "Med": 35 + 70 / 3}
SONAR_HAUS = {"SUBTICS-Sonaranlage": [("Bug", 3.5, "LMF-MF"), ("Flanke", 3.5, "LF-LMF")],
              "Hai-Kun-Sonaranlage": [("Bug", 3.5, "LMF-MF"), ("Flanke", 4.0, "LF-LMF"), ("Passive Entfernungsmessung", 3.0, "LMF-MF")]}
FLYOFF_S = 30   # advanced-air-operations »Fly-Off (Non-Catapult) Rate: One aircraft every 30 seconds«


def horizont(h1_m, h2_m):
    return 1.23 * (math.sqrt(h1_m / 0.3048) + math.sqrt(h2_m / 0.3048))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def peilung(a, b):
    return (math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360


def winkel(a, b):
    return abs(((a - b + 180) % 360) - 180)


def feld(x, y):
    return f"{int(math.floor((x + 100) / 10)) + 10:02d}{int(math.floor((y + 100) / 10)) + 10:02d}"


def feldmitte(f):
    return (int(f[:2]) - 10) * 10 - 100 + 5, (int(f[2:]) - 10) * 10 - 100 + 5


def gehe(p, ziel, strecke):
    d = dist(p, ziel)
    if d <= strecke or d == 0:
        return ziel
    return (p[0] + (ziel[0] - p[0]) * strecke / d, p[1] + (ziel[1] - p[1]) * strecke / d)


def kurs_strecke(p, kurs, strecke):
    r = math.radians(kurs)
    return (p[0] + strecke * math.sin(r), p[1] + strecke * math.cos(r))


def uhr(min_ab_0000):
    m = round(min_ab_0000)
    return f"{m // 60:02d}{m % 60:02d}"


ORTE = {k: (o["x_nm"], o["y_nm"]) for k, o in SZ["karte"]["orte"].items()}
U = {u["id"]: u for u in W["red"]["units"] + W["blue"]["units"]}


def P(u):
    return (u["position_nmi"]["x"], u["position_nmi"]["y"])


def setze(u, p):
    u["position_nmi"] = {"x": round(p[0], 2), "y": round(p[1], 2)}
    u["feld"] = feld(*p)


TREFF = feldmitte("1519")

# ================================================================== 0. Berichtigungen und Setzungen vor Zug 2
log("## 0 · Berichtigung des Excon-Stands und Setzungen vor Zug 2 (0430)")
# ---- Transportraum Z6-ZI-06: 15 Type 072 + zivile Ro-Ro-Fähren
lst = U["CHN-LST-GRP"]
RORO_W = json.load(open(os.path.join(V, "roro_werte_S.json")))   # [S] Werte der Fähren nur in vault/
FASSUNG = {"Type 075": 1200, "Type 071": 800, "Type 072A/B": 250, "RoRo": RORO_W["fassung_mann_je_faehre"]}   # Güte C [S]
N_LST = 15
CHN_TRUPPEN, IND_TRUPPEN = 10000, 2000
IND_LST = math.ceil(IND_TRUPPEN / FASSUNG["Type 072A/B"])
chn_lst = (N_LST - IND_LST) * FASSUNG["Type 072A/B"]
chn_roro = CHN_TRUPPEN - FASSUNG["Type 075"] - FASSUNG["Type 071"] - chn_lst
N_RORO = math.ceil(chn_roro / FASSUNG["RoRo"])
lst.update({"anzahl": N_LST, "name": f"{N_LST} × Type 072A/B [Yuting II] (Landungsschiffe, Klassenbestand; Z6-ZI-06)",
            "ladung": {"CHN": chn_lst, "IND": IND_TRUPPEN},
            "beleg": "Z6-ZI-06: 15 Type 072 (Klassenbestand) statt 40 aus Z6-ZI-04 Nr. 2",
            "notes": f"Berichtigt nach Z6-ZI-06: Klassenbestand 9 + 6 = 15. {IND_LST} davon tragen Indiens {IND_TRUPPEN} Mann, "
                     f"{N_LST - IND_LST} tragen {chn_lst} Mann China (250 je LST, Güte C)."})
lp = P(U["CHN-LHD-1"])
roro = {
    "id": "CHN-RORO-GRP", "name": f"{N_RORO} × zivile Ro-Ro-Fähre (requiriert, Z6-ZI-06) [S]", "side": "RED", "seite": "CHN",
    "type": "AK", "klasse_real": "zivile Ro-Ro-Fähre (requiriert)", "anzahl": N_RORO, "size_class": "A",
    "beleg": "Z6-ZI-06 »zivile Ro-Ro-Faehren als langsame, ungepanzerte Transporter fuer den Rest« [S]",
    "position_nmi": {"x": round(lp[0] - 5.0, 2), "y": round(lp[1] + 1.5, 2)}, "depth": "SURFACE", "status": "OK",
    "emcon": "PASSIVE (Hauptschiffe Landungsgruppe)", "radar_on": False, "lw01": "grosskampfschiff",
    "course_deg": lst.get("course_deg"), "speed_kts": lst.get("speed_kts"),
    "ladung": {"CHN": chn_roro},
    "notes": f"Rest der Landungstruppe: {CHN_TRUPPEN} − {FASSUNG['Type 075']} − {FASSUNG['Type 071']} − {chn_lst} = {chn_roro} Mann; "
             f"{FASSUNG['RoRo']} je Fähre (Güte C) → {N_RORO}. Werte [S] nur hier (vault).",
    "werte": RORO_W,
    "sensors": {"blatt": []}, "speed_max_kts": RORO_W["speed_max_kts"],
}
if "CHN-RORO-GRP" not in U:
    W["red"]["units"].append(roro)
    U["CHN-RORO-GRP"] = roro
W["master_plot"]["all_units"] = sorted(set(W["master_plot"]["all_units"]) | {"CHN-RORO-GRP"})
log(f"- Z6-ZI-06 Transportraum (Berichtigung des Stands aus Z6-ZI-04 Nr. 2): CHN-LST-GRP {N_LST} Type 072A/B (Klassenbestand); "
    f"Indiens {IND_TRUPPEN} Mann auf {IND_LST} davon, {N_LST - IND_LST} tragen {chn_lst} Mann China. Rest {chn_roro} Mann auf "
    f"CHN-RORO-GRP: {N_RORO} zivile Ro-Ro-Fähren [S] ({FASSUNG['RoRo']} Mann je Fähre, Güte C), Werte [S]: " + RORO_W["_quelle"] + ". Position seit Zug 1 in der "
    "Landungsgruppe (westlich der LST); in Zug 1 passiv und unentdeckt — die Berichtigung ändert keine Ortung von Zug 1.")

# ---- Küstenbatterien Taiwans als Einheiten (Z6-ZI-02 b, Z6-ZI-03 bestätigt)
TK_FK = next(x for x in EW["systemsaetze"] if x["name"] == "Tien Kung III" and x["annex"] == "D2")
TK_S = {"name": "Chang Shan (Erfassungsradar Tien Kung III) [S]", "range": float(TK_FK["werte"]["range_nmi"]), "gen": 5, "function": "3D",
        "_quelle": "RULES-GAP: Vault-Satz Tien Kung III D2a nennt nur »acquisition_radars=Chang Shan« ohne Reichweite. [S] Excon "
                   "Z6-ZI-07: Reichweite = Höchstreichweite des Flugkörpers Tien Kung III (Vault D2) für alle Signaturen, Gen = "
                   "combat_sys_gen 5, Funktion 3D. Tischfrage."}
BATT = [("TWN-TK3-A", "Tien Kung III Batterie Linkou", "LINKOU", "TK", True),
        ("TWN-TK3-B", "Tien Kung III Batterie Taipeh", "TAIPEI", "TK", False),
        ("TWN-TK3-C", "Tien Kung III Batterie Keelung", "KEELUNG", "TK", False),
        ("TWN-TK3-D", "Tien Kung III Batterie Flughafen Taoyuan", "TAOYUAN", "TK", False),
        ("TWN-HF-A", "Hsiung Feng II Bunkerbatterie Tamsui", "TAMSUI", "HF2", False),
        ("TWN-HF-B", "Hsiung Feng II mobil Linkou-Plateau", "LINKOU", "HF2", False),
        ("TWN-HF-C", "Hsiung Feng II mobil Kap Fugui", "FUGUI", "HF2", False),
        ("TWN-HF-D", "Hsiung Feng III mobil Raum Guanyin", "GUANYIN", "HF3", False)]
for bid, name, ort, art, an in BATT:
    if bid in U:
        continue
    b = {"id": bid, "name": name, "side": "BLUE", "seite": "TWN", "type": "LAND-SAM" if art == "TK" else "LAND-SSM",
         "klasse_real": {"TK": "Tien Kung III", "HF2": "Hsiung Feng II", "HF3": "Hsiung Feng III"}[art],
         "position_nmi": {"x": ORTE[ort][0], "y": ORTE[ort][1]}, "feld": feld(*ORTE[ort]), "status": "OK",
         "radar_on": an, "emcon": "AKTIV (Radar an)" if an else "STANDBY (Radar dunkel)", "unterstellt": "TWN-BDE-1",
         "beleg": "Z6-ZI-02 (b), Vorschlag KI Zug 1 Befehle 12/13 von der Spielleitung bestätigt (Z6-ZI-03)",
         "werte": {"vault": {"TK": "Tien Kung III [D2, D2a]", "HF2": "Hsiung Feng II [D1a] / Hsiung Feng IIB [D1]",
                             "HF3": "Hsiung Feng III [D1a, H2]"}[art],
                   "starter_je_batterie": 8 if art == "TK" else 4, "fk_je_starter": 4,
                   "radar": TK_S if art == "TK" else None}}
    W["blue"]["units"].append(b)
    U[bid] = b
W["master_plot"]["all_units"] = sorted(set(W["master_plot"]["all_units"]) | {b[0] for b in BATT})
log("- Küstenbatterien (Z6-ZI-02 b; Zahl und Stellungen nach Z6-ZI-03 bestätigt) als Einheiten im Master Plot: Tien Kung III "
    "Linkou (Radar AN), Taipeh, Keelung, Flughafen Taoyuan (STANDBY); Hsiung Feng II Tamsui (Bunker), Linkou, Kap Fugui; Hsiung "
    "Feng III Guanyin (alle Radare aus). " + "RULES-GAP Erfassungsradar Tien Kung III: " + TK_S["_quelle"])

# ---- Ersatzwerte für Sensoren ohne Vault-Satz [S]
MIG_RADAR = "Zhuk-MS"
KA31_RADAR = "Z-18F radar"
log(f"- RULES-GAP Radar N-010 Zhuk (MiG-29K) ohne Vault-Satz → [S] Ersatz Vault-Satz »{MIG_RADAR}« (nächste Zhuk-Familie, J3). "
    "Wirkt in diesem Abschnitt nicht: die MiG-29K fliegen mit Radar AUS (s. Plotphase). Tischfrage.")
log(f"- RULES-GAP Radar E-801 Oko (Ka-31) ohne Vault-Satz → [S] Ersatz Vault-Satz »{KA31_RADAR}« (einziger Vault-Satz eines "
    "360°-Hubschrauberradars, J3, Gen 5, Funktion SS). Für die Peilung durch fremde ES gilt der wahre Typ »E-801 Oko«. Tischfrage.")

# ================================================================== Startlage der Kontakte aus Zug 1
SEITE_VON = {u["id"]: u["seite"] for u in W["red"]["units"] + W["blue"]["units"]}
GEGNER = {"CHN": ("TWN",), "IND": ("TWN",), "TWN": ("CHN", "IND")}
LUFT_UNBEKANNT = {"CHN": ("IND",), "IND": ("CHN",)}   # Lagerteilung keine: Luftfahrzeuge des Verbündeten erscheinen unidentifiziert [Lesart S]
GEHALTEN_ES = set()          # (beob, sender_id, radar) — Lesart [S] Z6-ZI-07 Nr. 4
for d in R1["det"]:
    if d["art"] == "es" and d["erfasst"]:
        GEHALTEN_ES.add((d["beob"], d["ziel"], (d.get("emitter_typ") or "").split(" [")[0].strip()))
KNR = {"CHN": {}, "IND": {}, "TWN": {}}    # stabile Kontaktnummern
for blk in ("red", "blue"):
    for c in W[blk].get("contacts", []):
        KNR[c["seite"]][c["gm_ref"]] = int(c["kontakt"][1:])
TRACK = {(c["seite"], c["gm_ref"]): 0 for blk in ("red", "blue") for c in W[blk].get("contacts", [])}
ALTPOS = {}
ERSTKONTAKT = {(c["seite"], c["gm_ref"]): "0430" for blk in ("red", "blue") for c in W[blk].get("contacts", [])}


def knr(seite, ref):
    if ref not in KNR[seite]:
        KNR[seite][ref] = max(list(KNR[seite].values()) + [0]) + 1
    return KNR[seite][ref]


# ================================================================== Befehle Zug 2 (stehend) — Lesung Z6-ZI-06 + Kriterien Z6-ZI-07
CHN_SCHIFFE = ["CHN-DDG-1", "CHN-DDG-2", "CHN-DDG-3", "CHN-DDG-4", "CHN-FFG-1", "CHN-FFG-2", "CHN-LHD-1", "CHN-LPD-1",
               "CHN-LST-GRP", "CHN-RORO-GRP"]
IND_SCHIFFE = ["IND-CV-1", "IND-DDG-1", "IND-FFG-1"]
V_CHN_ZIEL, V_IND = 18, 21
FLUEGE = [u for u in W["red"]["units"] + W["blue"]["units"] if u.get("status") == "IN DER LUFT"]
STARTS = []          # geplante Starts: dict(fid, parent, n, basis, ziel, start_s (Sekunden ab 0000), v, hoehe, radar, auftrag, es_gen, sig)
ENTSCHEIDE = []      # GG-01 §15 und Kriterien je Zug


def startplan(fid, parent, n, basis, ziel, start_min, v, hoehe, radar, auftrag, es_gen, sig, radar_name=None, art="AIR",
              steig_m=None, ziel_folgt=None):
    STARTS.append({"fid": fid, "parent": parent, "n": n, "basis": basis, "ziel": ziel, "start_s": round(start_min * 60), "v": v,
                   "hoehe": hoehe, "radar": radar, "auftrag": auftrag, "es_gen": es_gen, "sig": sig, "radar_name": radar_name,
                   "art": art, "steig_m": steig_m, "ziel_folgt": ziel_folgt, "erledigt": False})


def reise(uid, band="med"):
    w = U[uid].get("werte", {})
    sp = (w.get("params") or {}).get("speeds") or w.get("speeds") or {}
    return float(num((sp.get(band) or sp.get("low") or {}).get("cruise")))


def sig_von(uid):
    w = U[uid].get("werte", {})
    return (w.get("params") or {}).get("signature") or w.get("signature") or "Small"


T_START = 4 * 60 + 30
vik = P(U["IND-CV-1"])
v_mig = reise("IND-AIR-MIG29K")
startplan("IND-AIR-MIG29K-ABF", "IND-AIR-MIG29K", 4, vik, feldmitte("2220"), T_START, v_mig, "MEDIUM", False,
          "Abfangkurs Feld 2220, Feuer nur Selbstverteidigung, Radar aus, Führung über Link II", 2, sig_von("IND-AIR-MIG29K"))
v_ka = reise("IND-AEW-KA31", "low")
startplan("IND-AEW-KA31-1", "IND-AEW-KA31", 1, vik, None, T_START + 4 * FLYOFF_S / 60, v_ka, "LOW", True,
          "Aufklärung 5 nm vor dem Verband, kreisend, Radar an", None, sig_von("IND-AEW-KA31"), radar_name=KA31_RADAR, art="HELO",
          steig_m=400.0, ziel_folgt="IND-VORAUS5")
ENTSCHEIDE.append(("Zug 2 Plot", "IND Luft", "Kriterium Z6-ZI-04 Nr. 6 / Z6-ZI-07 (a)",
                   f"»4 maschinen nach 2220 abfangkurs« = 4 MiG-29K der 8 bewaffneten (leichteste Luft-Luft-Ladung L2: 2 R-27R, 2 R-73), "
                   f"Fly-off ab 0430 je 30 s (Vikrant STOBAR, advanced-air-operations), Reise {v_mig:g} kts, MEDIUM, Ziel Feldmitte 2220. "
                   "Radar AUS, Führung über das Schiffsradar der Visakhapatnam per Link II (geringster Einsatz, der »Abfangkurs« unter "
                   "»nur Selbstverteidigung« erfüllt; Radar AN bei Selbstverteidigung)."))
ENTSCHEIDE.append(("Zug 2 Plot", "IND Hubschrauber", "Kriterium Z6-ZI-04 Nr. 6 / Z6-ZI-07 (b)",
                   f"»mein helikopter … zum aufklären« = 1 Ka-31 (das eigens zur Aufklärung vorhandene Mittel), seit 0400 bereit "
                   f"(Alarmzeit Hubschrauber halb erfüllt), Start nach den vier MiG im Fly-off-Takt (0432:00), {v_ka:g} kts, "
                   "Station 5 nm voraus in Kursrichtung, steigt mit 400 m je Zug (movement.md §9 Helicopter 200 m, doppelt bei Low), "
                   "Radar AN (Aufklären)."))
ENTSCHEIDE.append(("Zug 2 Plot", "IND U-Boot", "Kriterium Z6-ZI-07 (c)",
                   "»decken und dabei etwas daneben bleiben richtung taiwan« = Kalvari läuft auf eine Flankenposition 6 nm querab "
                   "Steuerbord (Taiwanseite) des Verbandsschwerpunkts, Fahrt 8 kn (Obergrenze des leisen Bands 0–8, detection.md §5.2), "
                   "SHALLOW, passiv. Der Verband läuft 21 kn; die Kalvari kann ihn in diesem Band nicht halten und fällt zurück."))
ENTSCHEIDE.append(("Zug 2 Plot", "CHN Fahrt", "Befehl CHN Z2 (Z6-ZI-06)",
                   f"18 kn zum Treffpunkt 1519. Beschleunigung movement.md §1: Kriegsschiffe B 10 kn, C–E 12 kn; Handelsschiffe A "
                   "76–100 %: 3 kn je Zug → alle in Zug 2 auf 18 kn; Weg in Zug 2 mit mittlerer Fahrt 16,5 kn [S, gleichmäßige Beschleunigung]."))
ENTSCHEIDE.append(("Zug 2 Plot", "CHN Luft", "Kriterium Z6-ZI-04 Nr. 6 / Z6-ZI-07 (d)",
                   "»adequate waffen … um die flughäfen auszuschalten«: das eigens für Startbahnen vorhandene Mittel J-16 Ladung L9 "
                   "(4 GB-6 Anti-Startbahn-Munition), je Militärflugplatz der Karte mit Jagdflugzeugen (Hsinchu, Hualien, Taichung) eine "
                   "Viererrotte = 12 J-16. Bewaffnen »Arm Guided« Medium 60 min seit 0400 (Z6-ZI-04 Nr. 3) → Start frühestens 0500. "
                   "Kein Begleitschutz (nicht befohlen)."))
ENTSCHEIDE.append(("Zug 2 Plot", "CHN Frühwarnung", "Befehl CHN Z2",
                   "KJ-500 »aktiv«: Alarmzeit Large 40 min seit 0400 → Start 0440 Fuzhou, Radar AN ab Start. Die Formel »vom fähigsten "
                   "Admiral eingesetzt« ist eine Absichtsfärbung ohne Regelwirkung (kein Würfelmodifikator)."))
ENTSCHEIDE.append(("Zug 2 Plot", "TWN Doktrin", "GG-01 §7, Wurfprotokoll Nr. 2–7",
                   "Die KI schrieb auf Grundwerte (Sicht ohne Varianz). Es gilt die gewürfelte Doktrin: " + json.dumps(DOKTRIN["werte"], ensure_ascii=False)
                   + ". Wirkung hier: Risikobereitschaft 1 und Tempo 1 → bei echter Wahl die vorsichtigere Handlung (§15 Stufe 3)."))
ENTSCHEIDE.append(("Zug 2 Plot", "TWN E-2K", "movement.md §11 Alert Medium 40 min; Z6-ZI-04 Nr. 3",
                   "Befehl 1 »Sofortstart« kann die Bereitzeit nicht unterschreiten: Alarmzustand seit 0400 → Start Hualien 0440 "
                   "(mit 2 F-16 Begleitschutz, Befehl 2c), Radar AN ab Steigflug."))
hualien, hsinchu = ORTE["HUALIEN"], ORTE["HSINCHU"]
v_e2k = reise("TWN-AEW-E2K")
v_f16, v_m2k = reise("TWN-AIR-F16B70"), reise("TWN-AIR-M2000")
startplan("TWN-AEW-E2K-1", "TWN-AEW-E2K", 1, hualien, feldmitte("2520"), 4 * 60 + 40, v_e2k, "MEDIUM", True,
          "Orbit Feld 2520 über Land, APS-145 an, Link 16", 3, sig_von("TWN-AEW-E2K"), radar_name="APS-145", steig_m=1800.0)
startplan("TWN-AIR-F16-ESK", "TWN-AIR-F16B70", 2, hualien, feldmitte("2520"), 4 * 60 + 40 + 0.5, v_f16, "MEDIUM", False,
          "Begleitschutz E-2K, Radar aus", 2, sig_von("TWN-AIR-F16B70"))
v_kj = reise("CHN-AEW-KJ500")
startplan("CHN-AEW-KJ500-1", "CHN-AEW-KJ500", 1, ORTE["FUZHOU"], feldmitte("1423"), 4 * 60 + 40, v_kj, "MEDIUM", True,
          "Frühwarnung, Orbit Feld 1423 über der Straße hinter dem Verband, Radar an", 3, sig_von("CHN-AEW-KJ500"),
          radar_name="APS-145", steig_m=1800.0)
ENTSCHEIDE.append(("Zug 2 Plot", "CHN KJ-500 Station", "Kriterium Z6-ZI-07 (e)",
                   "Ohne befohlene Station: Orbit Feld 1423 (zwischen Festland und eigenem Verband, 25 nm hinter der Spitze), "
                   "geringste Gefährdung bei Sicht über die Straße. RULES-GAP Radar KJ-500 ohne Vault-Satz → [S] Ersatz APS-145 "
                   "(Vault J3, gleiche Rolle). Tischfrage."))

# TWN Bewegungsziele nach KI-Befehlen Zug 2
TWN_HALT = {"TWN-DDG-1": (feldmitte("2621"), 10), "TWN-DDG-2": ((feldmitte("2621")[0] + 0.5, feldmitte("2621")[1] - 3.0), 10),
            "TWN-FFG-1": (kurs_strecke(ORTE["TAMSUI"], 315, 5.0), 8), "TWN-FFG-2": (kurs_strecke(ORTE["TAMSUI"], 300, 5.5), 8),
            "TWN-FF-1": (kurs_strecke(ORTE["GUANYIN"], 300, 5.0), 8), "TWN-FF-2": (kurs_strecke(ORTE["GUANYIN"], 280, 5.0), 8),
            "TWN-SS-2": (feldmitte("2422"), 4)}
TWN_LUFTZIEL = {"TWN-AIR-F16-CAP1": feldmitte("2522"), "TWN-AIR-M2K-CAP": feldmitte("2018"), "TWN-AIR-F16-CAP2": feldmitte("2220")}
ENTSCHEIDE.append(("Zug 2 Plot", "TWN Befehle", "KI-Befehle Zug 2 (vault/ki_twn_befehle_z2.json)",
                   "Wartestellungen [S Lesart]: Verband OST Feldmitte 2621; TAMSUI 5 nm seewärts Tamsui; GUANYIN 5 nm seewärts Guanyin; "
                   "Hai Kun Lauerstellung Kurs 000/180 4 kn; Hai Lung Feld 2422; CAP1 → Feld 2522, M2K → Feld 2018, CAP2 hält 2220; "
                   "Tien Kung Linkou Radar AN; übrige Batterien dunkel; FEUERREGEL der KI wie geschrieben."))

STEHEND_TWN = {"luftangriff": False}
U["CHN-AIR-J16"]["status"] = ("AM BODEN: 12 bewaffnen Ladung L9 (4 GB-6) für den Flugplatzschlag, startbereit 0500 [Kriterium Z6-ZI-07 (d)]; "
                              "12 ohne Auftrag")
for i in ("CHN-AIR-J10C", "CHN-AIR-J20", "CHN-UAV-WL2", "CHN-UAV-CH4B"):
    U[i]["status"] = "AM BODEN, ohne Auftrag"
U["CHN-AEW-KJ500"]["status"] = "AM BODEN, Start 0440 (Alarmzeit), Radar an ab Start, Station Feld 1423"
U["IND-AIR-MIG29K"]["status"] = "AN DECK: 4 bewaffnet (leichte Luft-Luft-Ladung) startbereit, 8 ohne Auftrag"
U["TWN-AEW-E2K"]["status"] = "AM BODEN Hualien, Start 0440 (Alarmzeit Medium 40 min), Befehl 1"

# ================================================================== Funktionen Ortung


def antenne(e):
    if e.get("type") in ("AIR", "HELO"):
        if e.get("hoehe_m"):
            return e["hoehe_m"]
        return HOEHE_M.get(e.get("altitude") or "LOW", 150.0)
    if e.get("type", "").startswith("LAND"):
        return 250.0 if e["id"] in ("TWN-TK3-A", "TWN-HF-B") else 60.0   # Linkou-Plateau 250 m (Zug 1); übrige 60 m [S]
    if e.get("depth") not in (None, "SURFACE"):
        return None
    return ANTENNE_M.get((e.get("size_class") or (e.get("werte") or {}).get("size_class") or "C")[0], 20.0)


def ziel_signatur(e):
    stufen = ["Stealthy", "VSmall", "Small", "Medium", "Large"]
    if e.get("type") in ("AIR", "HELO"):
        s = e.get("signatur") or "Small"
        n = e.get("anzahl") or 1
        if n >= 9:
            s = stufen[min(4, stufen.index(s) + 2)]
        elif n >= 3:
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
    p = ((e.get("werte") or {}).get("params") or {})
    g = p.get("es") or p.get("esm_gen")
    return int(str(g)[0]) if g and str(g)[0].isdigit() else None


def los(a, b):
    ha, hb = antenne(a), antenne(b)
    if ha is None or hb is None:
        return 0.0, "getaucht"
    h = horizont(ha, hb)
    art = "Horizont"
    luft = a.get("type") in ("AIR", "HELO") or b.get("type") in ("AIR", "HELO")
    land = a.get("type", "").startswith("LAND") or b.get("type", "").startswith("LAND")
    if not luft and not land:
        if ziel_signatur(a) in ("VSmall", "Small"):
            dl = VERDUNSTUNG_LOS[ziel_signatur(b)]
            if dl > h:
                h, art = dl, "Verdunstungsduct"
    return h, art


def radare_an(e):
    """(Anzeigename, Systemsatz-artiges dict) der eingeschalteten Radare einer Einheit."""
    if not e.get("radar_on"):
        return []
    if e.get("type") == "LAND-SAM":
        r = TK_S
        return [("Chang Shan", {"annex": "J1", "werte": {"detection_range_small": r["range"], "detection_medium": r["range"],
                                                          "large": r["range"], "range_vsmall": r["range"], "gen": r["gen"],
                                                          "function": r["function"]}})]
    if e.get("radar_name"):
        s = sys_name(e["radar_name"])
        anzeige = {"Z-18F radar": "E-801 Oko", "APS-145": "KJ-500-Radar" if e["seite"] == "CHN" else "APS-145"}.get(e["radar_name"], e["radar_name"])
        return [(anzeige, s)] if s else []
    out = []
    nur = e.get("radare_nur")
    for rn in sensoren(e):
        s = sys_suche(rn)
        if not s or s["annex"] not in ("J1", "J3"):
            continue
        if nur and not any(rn.startswith(x) for x in nur):
            continue
        out.append((rn.split(" [")[0].strip(), s))
    return out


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


def im_spiel(u):
    """Einheit mit Ort auf/über/unter See (keine Bodenreserve, kein Flugzeugbestand am Boden)."""
    if not u.get("position_nmi") or u.get("status") in ("VERSENKT", "ABGESCHOSSEN"):
        return False
    if u["type"] in ("AIR", "HELO"):
        return u.get("status") == "IN DER LUFT"
    if u["type"] == "LAND":
        return False
    return True


# ================================================================== Bewegung


def schiffsgruppe(ids, v_alt, v_neu, ziel, minuten):
    pts = [P(U[i]) for i in ids]
    mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    kurs = peilung((mx, my), ziel)
    s = min((v_alt + v_neu) / 2 * minuten / 60.0, dist((mx, my), ziel))
    dx, dy = s * math.sin(math.radians(kurs)), s * math.cos(math.radians(kurs))
    for i in ids:
        u = U[i]
        setze(u, (u["position_nmi"]["x"] + dx, u["position_nmi"]["y"] + dy))
        u["course_deg"], u["speed_kts"] = round(kurs), v_neu
    return kurs, dist((mx + dx, my + dy), ziel)


def schwerpunkt(ids):
    pts = [P(U[i]) for i in ids]
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def zu_punkt(u, ziel, v, minuten):
    p = P(u)
    if dist(p, ziel) > 0.05:
        u["course_deg"] = round(peilung(p, ziel))
    setze(u, gehe(p, ziel, v * minuten / 60.0))
    u["speed_kts"] = v


def flug_bewegen(f, t0_s, t1_s):
    """Bewegt eine Flugeinheit über [t0_s, t1_s] (Sekunden ab 0000). Gruppen: Ort des zuletzt gestarteten Luftfahrzeugs (wie Zug 1)."""
    start_s = f.get("start_s", 0)
    letzter = start_s + (f.get("anzahl", 1) - 1) * FLYOFF_S if f.get("im_takt") else start_s
    ab = max(t0_s, letzter)
    if ab >= t1_s:
        return
    minuten = (t1_s - ab) / 60.0
    ziel = f.get("_ziel_jetzt") or (f["ziel_nmi"]["x"], f["ziel_nmi"]["y"])
    p = P(f)
    if dist(p, ziel) > 0.5:
        f["kurs_deg"] = round(peilung(p, ziel))
    setze(f, gehe(p, ziel, f["v_kts"] * minuten / 60.0))
    f["am_ziel"] = dist(P(f), ziel) < 0.5
    if f.get("steig_m"):
        f["hoehe_m"] = min(f.get("hoehe_m", 0) + f["steig_m"] * (t1_s - ab) / 180.0, f.get("hoehe_soll_m", 5800.0))
        f["altitude"] = "MEDIUM" if f["hoehe_m"] > 2000 else "LOW"


def starte(st, t0_s, t1_s):
    if st["erledigt"] or st["start_s"] >= t1_s:
        return None
    U_p = U[st["parent"]]
    f = {"id": st["fid"], "name": f"{st['n']} × {U_p['klasse_real']} ({st['auftrag']})", "side": U_p["side"], "seite": U_p["seite"],
         "type": st["art"], "gruppe_von": st["parent"], "anzahl": st["n"], "position_nmi": {"x": st["basis"][0], "y": st["basis"][1]},
         "altitude": st["hoehe"] if not st.get("steig_m") else "LOW", "radar_on": st["radar"], "status": "IN DER LUFT",
         "auftrag": st["auftrag"], "start": uhr(st["start_s"] / 60), "start_s": st["start_s"], "im_takt": True,
         "ziel_nmi": {"x": round((st["ziel"] or st["basis"])[0], 2), "y": round((st["ziel"] or st["basis"])[1], 2)},
         "es_gen": st["es_gen"], "signatur": st["sig"], "v_kts": st["v"], "radar_name": st.get("radar_name"),
         "ziel_folgt": st.get("ziel_folgt")}
    if st.get("steig_m"):
        f["steig_m"], f["hoehe_m"], f["hoehe_soll_m"] = st["steig_m"], 150.0, (3000.0 if st["art"] == "HELO" else 5800.0)
    st["erledigt"] = True
    blk = "blue" if f["seite"] == "TWN" else "red"
    W[blk]["units"].append(f)
    U[f["id"]] = f
    SEITE_VON[f["id"]] = f["seite"]
    FLUEGE.append(f)
    W["master_plot"]["all_units"] = sorted(set(W["master_plot"]["all_units"]) | {f["id"]})
    U_p["in_der_luft"] = (U_p.get("in_der_luft") or 0) + st["n"]
    rest = (U_p.get("anzahl") or 0) - U_p["in_der_luft"]
    U_p["status"] = f"{rest} AM BODEN/AN DECK, {U_p['in_der_luft']} IN DER LUFT"
    return f


# ================================================================== Zugschleife
ALLE_DET = []
ALLE_SONAR = []
HALT = None
ZUG_ZEILEN = {}
n = 2
VERLAUF_ZUG = {}
while True:
    t0 = T_START + (n - 2) * 3
    t1 = t0 + 3
    seed = BASIS_SEED + n
    Z = f"Z{n}/{uhr(t1)}"
    zl = []
    ZUG_ZEILEN[n] = zl
    VZ = []
    VERLAUF_ZUG[n] = VZ

    def zlog(t):
        zl.append(t)

    zlog(f"### Harpoon-Zug {n} · {uhr(t0)}–{uhr(t1)} · Seed {seed}")
    # ---------------- 1 Plotphase
    plot = []
    if STEHEND_TWN.get("luftangriff") == "ausloesen":
        STEHEND_TWN["luftangriff"] = "ausgeloest"
        for i in ("TWN-DDG-1", "TWN-DDG-2"):
            U[i].update({"radar_on": True, "emcon": "AKTIV (Suchradare an, stehender Befehl Luftangriff)",
                         "radare_nur": ["SPS-49", "SPS-48E", "SPS-55"]})
        for b in ("TWN-TK3-A", "TWN-TK3-B", "TWN-TK3-C", "TWN-TK3-D"):
            U[b].update({"radar_on": True, "emcon": "AKTIV (Radar an, stehender Befehl Luftangriff)"})
        startplan("TWN-AIR-F16-ALARM", "TWN-AIR-F16B70", 4, hualien, feldmitte("2220"), t0, v_f16, "MEDIUM", False,
                  "Alarmrotte, Luftschirm über Feld 2220, Radar aus", 2, sig_von("TWN-AIR-F16B70"))
        startplan("TWN-AIR-M2K-ALARM", "TWN-AIR-M2000", 2, hsinchu, feldmitte("2119"), t0, v_m2k, "MEDIUM", False,
                  "Alarmrotte, Luftschirm über Feld 2119, Radar aus", 2, sig_von("TWN-AIR-M2000"))
        plot.append("TWN stehender Befehl »Luftangriff« ausgeführt: Kee Lung 1/2 Suchradare SPS-49, SPS-48E, SPS-55 AN; alle vier "
                    "Tien-Kung-Batterien Radar AN; Alarmrotten starten (4 F-16 Hualien → Feld 2220, 2 Mirage Hsinchu → Feld 2119, "
                    "Radar aus). Bereitzeit erfüllt (Alarm seit 0400, Small 20 min).")
    for p_ in plot:
        zlog("- PLOT: " + p_)
        VZ.append(p_)
    # ---------------- 2 Bewegungsphase
    v_alt = 15 if n == 2 else V_CHN_ZIEL
    kc, rc = schiffsgruppe(CHN_SCHIFFE, v_alt, V_CHN_ZIEL, TREFF, 3)
    ki, ri = schiffsgruppe(IND_SCHIFFE, V_IND, V_IND, TREFF, 3)
    sp_i = schwerpunkt(IND_SCHIFFE)
    ORTE_DYN = {"IND-VORAUS5": kurs_strecke(sp_i, ki, 5.0)}
    flanke = kurs_strecke(sp_i, (ki + 90) % 360, 6.0)
    zu_punkt(U["IND-SS-1"], flanke, 8, 3)
    for i in ("CHN-SS-1", "CHN-SS-2", "CHN-SSN-1"):
        zu_punkt(U[i], (W["ziele"][0]["position_nmi"]["x"], W["ziele"][0]["position_nmi"]["y"]), 5, 3)
    for i, (z_, v_) in TWN_HALT.items():
        zu_punkt(U[i], z_, v_, 3)
    ss1 = U["TWN-SS-1"]
    leg = 0 if ((n - 2) * 0.2) % 12 < 6 else 180
    setze(ss1, kurs_strecke(P(ss1), leg, 4 * 3 / 60))
    ss1["course_deg"], ss1["speed_kts"] = leg, 4
    for fid, z_ in TWN_LUFTZIEL.items():
        U[fid]["ziel_nmi"] = {"x": z_[0], "y": z_[1]}
        U[fid]["v_kts"] = U[fid].get("v_kts") or (v_m2k if "M2K" in fid else v_f16)
    for st in STARTS:
        starte(st, t0 * 60, t1 * 60)
    for f in FLUEGE:
        if f.get("ziel_folgt"):
            f["_ziel_jetzt"] = ORTE_DYN[f["ziel_folgt"]]
        if not f.get("v_kts"):
            try:
                f["v_kts"] = reise(f["gruppe_von"])
            except Exception:
                f["v_kts"] = 125.0   # S-70C(M) Reise (Zug 1)
        flug_bewegen(f, t0 * 60, t1 * 60)
    for bord, schiff in (("IND-AIR-MIG29K", "IND-CV-1"), ("IND-AEW-KA31", "IND-CV-1"), ("CHN-HEL-Z10", "CHN-LHD-1")):
        setze(U[bord], P(U[schiff]))
    U["IND-AMPH-1"]["position_nmi"] = dict(U["CHN-LST-GRP"]["position_nmi"])
    U["CHN-BDE-1"]["position_nmi"] = dict(U["CHN-LHD-1"]["position_nmi"])
    U["CHN-BDE-2"]["position_nmi"] = dict(U["CHN-LPD-1"]["position_nmi"])
    zlog(f"- BEWEGUNG: CHN-Gruppe Kurs {round(kc):03d}, {V_CHN_ZIEL} kn, Rest bis 1519 {rc:.1f} nm; IND-Gruppe Kurs {round(ki):03d}, "
         f"{V_IND} kn, Rest {ri:.1f} nm; Kalvari → Flanke 6 nm Stb, 8 kn (Abstand zum Schwerpunkt {dist(P(U['IND-SS-1']), sp_i):.1f} nm).")
    for f in FLUEGE:
        zlog(f"  - {f['id']}: {f['anzahl']} Lfz, Feld {f['feld']} ({f['position_nmi']['x']:.1f}/{f['position_nmi']['y']:.1f}), "
             f"{f['altitude']}{(' ' + str(round(f['hoehe_m'])) + ' m') if f.get('hoehe_m') else ''}, Kurs {f.get('kurs_deg')}, "
             f"{'am Ziel' if f.get('am_ziel') else 'im Anflug'}, Radar {'AN' if f.get('radar_on') else 'aus'}")
    # ---------------- 3 Geplantes Feuer
    zlog("- GEPLANTES FEUER: keines (kein Feuerbefehl, keine Lösung auf ein freigegebenes Ziel).")
    # ---------------- 4 Ortungsphase
    einheiten = [u for u in W["red"]["units"] + W["blue"]["units"] if im_spiel(u)]
    DET = []
    for b in einheiten:
        for rn, s in radare_an(b):
            fn = radar_funktion(s)
            gen = min(6, radar_gen(s))
            luftgest = b.get("type") in ("AIR", "HELO")
            for z in einheiten:
                sz = SEITE_VON[z["id"]]
                fremd_luft = sz in LUFT_UNBEKANNT.get(b["seite"], ()) and z.get("type") in ("AIR", "HELO")
                if sz not in GEGNER[b["seite"]] and not fremd_luft:
                    continue
                if z.get("type", "").startswith("LAND"):
                    continue
                if z.get("depth") not in (None, "SURFACE") and z.get("type") not in ("AIR", "HELO"):
                    continue
                luft = z.get("type") in ("AIR", "HELO")
                if luft and not any(t in fn for t in ("AS", "3D", "2D", "LAS", "HF", "LD/SD")):
                    continue
                if not luft and not any(t in fn for t in ("SS", "Nav", "LAS", "3D", "AS", "LD/SD")):
                    continue
                rr = radar_reichweite(s, ziel_signatur(z))
                if rr is None:
                    continue
                if luftgest:
                    clutter = CLUTTER_SS3["air_as"]
                else:
                    clutter = CLUTTER_SS3["ship_as"] if luft else CLUTTER_SS3["ship_ss"]
                netto = max(0, clutter - RESISTENZ[gen])
                r_eff = rr * NETTO.get(netto, 0.05)
                d_ = dist(P(b), P(z))
                h, art = los(b, z)
                erfasst = d_ <= r_eff and d_ <= h
                if d_ <= max(r_eff, h) + 30:
                    DET.append({"zug": n, "beob": b["id"], "ziel": z["id"], "sensor": f"Radar {rn} ({fn}, Gen {gen})", "art": "radar",
                                "entf": round(d_, 1), "reichweite": round(r_eff, 1), "los": round(h, 1), "los_art": art,
                                "erfasst": erfasst, "peil": round(peilung(P(b), P(z))), "ziel_sig": ziel_signatur(z)})
    # ES
    for b in einheiten:
        g = es_gen(b)
        if not g:
            continue
        if b.get("depth") not in (None, "SURFACE") and b.get("type") not in ("AIR", "HELO"):
            continue
        for e in einheiten:
            if SEITE_VON[e["id"]] not in GEGNER[b["seite"]]:
                continue
            for rn, s in radare_an(e):
                mult = ES_MULT[min(6, g)] - (1.0 if ist_lpi(s) else 0.0)
                es_r = radar_max(s) * mult
                d_ = dist(P(b), P(e))
                h, art = los(b, e)
                moeglich = d_ <= es_r and d_ <= h
                schluessel = (b["id"], e["id"], rn)
                wurfwert = None
                if moeglich and schluessel in GEHALTEN_ES:
                    erfasst = True
                elif moeglich:
                    wurfwert = wurf(seed, f"{Z}/ES {b['id']}->{e['id']}/{rn}", regel="detection.md §4 »Search radars: 90% per Tactical Turn«",
                                    ziel=ES_SUCH_CHANCE)
                    erfasst = wurfwert <= ES_SUCH_CHANCE
                    if erfasst:
                        GEHALTEN_ES.add(schluessel)
                else:
                    erfasst = False
                    GEHALTEN_ES.discard(schluessel)
                if d_ <= max(es_r, h) + 30:
                    DET.append({"zug": n, "beob": b["id"], "ziel": e["id"], "sensor": f"ES Gen {g} gegen {rn}{' (LPI)' if ist_lpi(s) else ''}",
                                "art": "es", "entf": round(d_, 1), "reichweite": round(es_r, 1), "los": round(h, 1), "los_art": art,
                                "erfasst": erfasst, "peil": round(peilung(P(b), P(e))), "genauigkeit": ES_PEILUNG.get(min(6, g)),
                                "emitter_typ": rn, "wurf": wurfwert, "neu": wurfwert is not None})
    # Sonar passiv
    SONAR = []
    for b in einheiten:
        if b.get("type") in ("AIR", "HELO") or b.get("type", "").startswith("LAND"):
            continue
        for name, base, bnd in passive_sonare(b):
            for z in einheiten:
                if z.get("type") in ("AIR", "HELO") or z.get("type", "").startswith("LAND"):
                    continue
                if SEITE_VON[z["id"]] not in GEGNER[b["seite"]]:
                    continue
                d_ = dist(P(b), P(z))
                best = None
                for band in baender(bnd):
                    m = NOISE.get(rauschen(z), 0)
                    fm = PASSIV_FAHRT[fahrtband(z.get("speed_kts"))][fahrtband(b.get("speed_kts"))]
                    if fm is None:
                        continue
                    m += fm - 6
                    m += -1 if band in ("LMF", "MF", "HF") else 0
                    m += {"VLF": -3, "LF": -3, "LMF": -3, "MF": -2, "HF": -1}[band]
                    mr = base * sonar_mult(m)
                    ch = min(90.0, 50.0 * mr / d_) if d_ > 0 else 90.0
                    if best is None or ch > best[0]:
                        best = (ch, band, m, mr)
                if best:
                    SONAR.append({"zug": n, "beob": b["id"], "ziel": z["id"], "sonar": name, "band": best[1], "mod": best[2],
                                  "mod_reichweite": round(best[3], 3), "entf": round(d_, 1), "chance": round(best[0], 2)})
    for s in SONAR:
        if s["chance"] >= 1.0:
            r = wurf(seed, f"{Z}/Sonar passiv {s['beob']}->{s['ziel']}/{s['sonar']}", regel="detection.md §5.3", ziel=int(s["chance"]))
            s["wurf"] = r
            s["erfasst"] = r <= int(s["chance"])
            DET.append({"zug": n, "beob": s["beob"], "ziel": s["ziel"], "sensor": f"Sonar passiv {s['sonar']}", "art": "sonar",
                        "entf": s["entf"], "erfasst": s["erfasst"], "peil": round(peilung(P(U[s['beob']]), P(U[s['ziel']]))),
                        "chance": s["chance"], "wurf": r})
    ALLE_SONAR += SONAR
    # Sicht (Nacht, Sicht 80 %): größte Tafelreichweite 40 kyds = 20 nm × 0,8
    naechst = min((dist(P(a), P(b)), a["id"], b["id"]) for a in einheiten for b in einheiten
                  if a.get("type") not in ("AIR", "HELO") and b.get("type") not in ("AIR", "HELO")
                  and not a.get("type", "").startswith("LAND") and not b.get("type", "").startswith("LAND")
                  and SEITE_VON[b["id"]] in GEGNER[a["seite"]])
    ALLE_DET += DET
    zlog(f"- ORTUNG: Paare Radar/ES {len([d for d in DET if d['art'] in ('radar', 'es')])}, erfasst "
         f"{len([d for d in DET if d['erfasst']])}; ES-Ersterfassungswürfe {len([d for d in DET if d.get('neu')])}; Sonarwürfe "
         f"{len([s for s in SONAR if 'wurf' in s])} (höchste Chance {max([s['chance'] for s in SONAR] + [0]):.2f} %); Sicht: kürzester "
         f"Abstand Schiff↔Schiff {naechst[0]:.1f} nm ({naechst[1]} ↔ {naechst[2]}) > 16 nm → keine.")
    for d in DET:
        if d["art"] == "es" and d.get("neu"):
            zlog(f"  - ES-Wurf {d['beob']} → {d['ziel']} ({d['emitter_typ']}): RULE detection.md §4 »Search radars: 90% per Tactical "
                 f"Turn«; INPUTS Abstand {d['entf']} nm ≤ ES-Reichweite {d['reichweite']} und LOS {d['los']} ({d['los_art']}); ROLL 1W100 = "
                 f"{d['wurf']}; RESULT {'ERFASST' if d['erfasst'] else 'nicht erfasst'}")
        if d["art"] == "sonar":
            zlog(f"  - Sonar {d['beob']} → {d['ziel']} ({d['sensor']}): RULE detection.md §5.3; Chance {d['chance']} %; ROLL 1W100 = "
                 f"{d['wurf']}; RESULT {'ERFASST' if d['erfasst'] else 'nicht erfasst'}")
    # Kontakte bilden
    KONT = {"CHN": {}, "IND": {}, "TWN": {}}
    for d in DET:
        if not d["erfasst"]:
            continue
        s = SEITE_VON[d["beob"]]
        k = KONT[s].setdefault(d["ziel"], {"beobachter": [], "es": [], "radar": [], "sonar": []})
        k["beobachter"].append(d["beob"])
        k[d["art"]].append(d)
    for seite in KONT:
        for ref in list(TRACK):
            if ref[0] == seite and ref[1] not in KONT[seite]:
                TRACK.pop(ref)
        for zid in KONT[seite]:
            key = (seite, zid)
            TRACK[key] = TRACK[key] + 1 if key in TRACK else 0
            ERSTKONTAKT.setdefault(key, uhr(t1))
    neue_kontakte = []
    for seite in ("CHN", "IND", "TWN"):
        blk = "blue" if seite == "TWN" else "red"
        W[blk]["contacts"] = [c for c in W[blk].get("contacts", []) if c["seite"] != seite]
        for zid, k in sorted(KONT[seite].items(), key=lambda kv: knr(seite, kv[0])):
            z = U[zid]
            zp = P(z)
            nr = knr(seite, zid)
            tt = TRACK[(seite, zid)]
            luft = z.get("type") in ("AIR", "HELO")
            if (seite, zid) not in ALTPOS:
                ALTPOS[(seite, zid)] = zp
            kurs_f = fahrt_f = None
            ortsfest = False
            if tt >= 1 and k["radar"]:
                altp = ALTPOS[(seite, zid)]
                if dist(altp, zp) > 0.05:
                    kurs_f = round(peilung(altp, zp))
                    fahrt_f = round(dist(altp, zp) * 20)
                else:
                    ortsfest = True
            ALTPOS[(seite, zid)] = zp
            if k["radar"]:
                b0 = U[k["radar"][0]["beob"]]
                anz = None
                if luft:
                    sg = ziel_signatur(z)
                    anz = "Gruppe (3 oder mehr Luftfahrzeuge, Signatur vergrößert)" if (z.get("anzahl") or 1) >= 3 else "Einzel- oder Rottenziel"
                kontakt = {"kontakt": f"#{nr}", "seite": seite, "gm_ref": zid, "zug": n, "zeit": uhr(t1), "sensor": "Radar",
                           "peilung_deg": round(peilung(P(b0), zp)), "entfernung_nmi": round(dist(P(b0), zp), 1), "bezug": b0["id"],
                           "feld": feld(*zp), "position_nmi": {"x": round(zp[0], 1), "y": round(zp[1], 1)}, "fc_loesung": "NA",
                           "track_turns": tt, "kurs_deg": kurs_f, "fahrt_kts": fahrt_f, "ortsfest": ortsfest,
                           "klassifikation": "LUFT" if luft else "OBERFLAECHE", "hoehe": z.get("altitude") if luft else None,
                           "anzahl_geschaetzt": anz, "erfasst_von": sorted(set(x["beob"] for x in k["radar"])),
                           "erstkontakt": ERSTKONTAKT[(seite, zid)]}
                typen = sorted({x["emitter_typ"] for x in k["es"]})
                kontakt["emitter"] = typen
                kontakt["bericht"] = (f"Radarkontakt {'Luft, Höhe ' + str(z.get('altitude')) + ', ' + anz if luft else 'Oberfläche'}, Feld {feld(*zp)}"
                                      + (f", Kurs {kurs_f:03d}°, {fahrt_f} kn" if kurs_f is not None else
                                         (", ortsfest (kreisend)" if ortsfest else ", Kurs/Fahrt erst nach Track"))
                                      + (f"; Radarsender {', '.join(typen)} gepeilt (Typ erkannt)" if typen else ", unidentifiziert (keine Kennung)"))
            elif k["es"]:
                es = k["es"]
                typen = sorted({x["emitter_typ"] for x in es})
                peil = {}
                for x in es:
                    peil[x["beob"]] = (x["peil"], x["genauigkeit"])
                pl = list(peil.values())
                kreuz = any(winkel(a[0], b_[0]) > a[1] + b_[1] for ii, a in enumerate(pl) for b_ in pl[ii + 1:])
                fehler = round(max(dist(P(U[bb]), zp) * math.tan(math.radians(gg)) for bb, (pp, gg) in peil.items()), 1) if kreuz else None
                kontakt = {"kontakt": f"#{nr}", "seite": seite, "gm_ref": zid, "zug": n, "zeit": uhr(t1), "sensor": "ES",
                           "peilungen": [{"von": bb, "peilung_deg": pp, "genauigkeit_deg": gg} for bb, (pp, gg) in peil.items()],
                           "emitter": typen, "kreuzpeilung": kreuz, "feld": feld(*zp) if kreuz else None,
                           "position_nmi": {"x": round(zp[0], 1), "y": round(zp[1], 1)} if kreuz else None,
                           "fehlerradius_nmi": fehler, "fc_loesung": "NA", "track_turns": tt,
                           "klassifikation": "LUFT" if luft else ("LAND" if z.get("type", "").startswith("LAND") else "OBERFLAECHE"),
                           "peilung_deg": es[0]["peil"], "bezug": es[0]["beob"], "erstkontakt": ERSTKONTAKT[(seite, zid)],
                           "bericht": ("Radarsender " + ", ".join(typen) + "; Peilungen: "
                                       + "; ".join(f"{pp:03d}° ±{gg:g}° von {bb} (Feld {feld(*P(U[bb]))})" for bb, (pp, gg) in peil.items())
                                       + (f"; Kreuzpeilung Feld {feld(*zp)} ±{fehler} nm" if kreuz else
                                          "; keine Kreuzpeilung (Winkelabstand ≤ Summe der Genauigkeiten), Entfernung unbekannt"))}
            else:
                sd = k["sonar"][0]
                kontakt = {"kontakt": f"#{nr}", "seite": seite, "gm_ref": zid, "zug": n, "zeit": uhr(t1), "sensor": "Sonar passiv",
                           "peilung_deg": sd["peil"], "bezug": sd["beob"], "fc_loesung": "NA", "track_turns": tt,
                           "klassifikation": "UNTERWASSER/OBERFLAECHE (Geräusch)", "erstkontakt": ERSTKONTAKT[(seite, zid)],
                           "bericht": f"Passivsonarkontakt Peilung {sd['peil']:03d}° von {sd['beob']}, Entfernung unbekannt"}
            if ERSTKONTAKT[(seite, zid)] == uhr(t1) and not (seite, zid) in [(c["seite"], c["gm_ref"]) for c in W[blk].get("contacts_alt", [])]:
                neue_kontakte.append(kontakt)
            W[blk]["contacts"].append(kontakt)
    for c in neue_kontakte:
        zlog(f"  - NEU {c['seite']} {c['kontakt']} ({c['gm_ref']}): {c['bericht']}")
    # ---------------- 5 Reaktionsfeuer / Entscheide in der Phase
    rf = []
    # TWN stehender Befehl »Luftangriff« (Stufe 2: Befehle der KI)
    if not STEHEND_TWN.get("luftangriff"):
        eigene_verb = [P(U[i]) for i in ("TWN-DDG-1", "TWN-DDG-2", "TWN-FFG-1", "TWN-FFG-2", "TWN-FF-1", "TWN-FF-2")]
        kueste = [ORTE[k] for k in ("GUANYIN", "TAOYUAN", "TAMSUI", "TAIPEIPORT", "KEELUNG")]
        for c in W["blue"]["contacts"]:
            if c["klassifikation"] != "LUFT" or c["sensor"] != "Radar":
                continue
            z = U[c["gm_ref"]]
            mehrere = (z.get("anzahl") or 1) >= 3
            if not mehrere or c.get("kurs_deg") is None:
                continue
            zp = P(z)
            treffer = [(dist(zp, p), winkel(c["kurs_deg"], peilung(zp, p))) for p in eigene_verb + kueste]
            nah = [t for t in treffer if t[0] <= 80 and t[1] <= 45]
            if nah:
                STEHEND_TWN["luftangriff"] = "ausloesen"
                ENTSCHEIDE.append((f"Zug {n} Reaktion", "TWN stehender Befehl Luftangriff", "GG-01 §15 Stufe 2 (Befehle der KI)",
                                   f"Kontakt {c['kontakt']} (Luft, Gruppe 3+ = »mehrere Luftkontakte«), Kurs {c['kurs_deg']:03d}° nach Track, "
                                   f"{min(t[0] for t in nah):.1f} nm vor eigenem Verband/Küste, Kursabweichung ≤45° [S] → Auslöser erfüllt; "
                                   "Ausführung in der Plotphase des nächsten Zuges (EMCON-Wechsel und Starts sind Plothandlungen, SKILL.md §3.2 Nr. 1)."))
                rf.append(f"TWN: stehender Befehl »Luftangriff« ausgelöst durch {c['kontakt']} — wirkt ab Plotphase Zug {n + 1}.")
                break
    # TWN-Feuer: FEUERREGEL VORRANG nur Schiffe; Luftziele nur klassifiziert → kein Feuer
    rf.append("TWN Feuer: keine klassifizierte feindliche Einheit mit Lösung (FEUERREGEL der KI, Stufe 1) → kein Feuer.")
    rf.append("CHN Feuer: kein als taiwanisches Kriegsschiff/Kampfflugzeug erkannter Kontakt (Feuerregel CHN, Z6-ZI-04 Nr. 11); "
              "kein Angriff auf indische oder chinesische Einheiten (Bedingung Z6-ZI-06) → kein Feuer.")
    rf.append("IND Feuer: nur Selbstverteidigung; kein Angriff auf eigene Einheiten → kein Feuer.")
    for r_ in rf:
        zlog("- REAKTION/ENTSCHEID: " + r_)
    zlog("- AUFLÖSUNG: keine Schäden, keine Brände, keine Verluste. CHN-Rückzugsauflage v = 0,00.")
    # ---------------- Halt prüfen
    grund = []
    for seite in ("IND", "CHN"):
        for c in W["red"]["contacts"]:
            if c["seite"] != seite:
                continue
            z = U[c["gm_ref"]]
            if SEITE_VON[c["gm_ref"]] == "TWN" and z.get("type") in ("DDG", "FFG", "FF", "SS") and c["erstkontakt"] == uhr(t1):
                grund.append(f"{seite}: Ortung/Klassifikation taiwanischer Schiffe — {c['kontakt']} ({c['sensor']}"
                             + (f", Sender {', '.join(c.get('emitter') or [])}" if c.get("emitter") else "") + ")")
    mig = U.get("IND-AIR-MIG29K-ABF")
    if mig:
        r27 = num(sys_name("R-27R")["werte"]["max_rng_nmi"])
        for c in W["red"]["contacts"]:
            if c["seite"] == "IND" and c["klassifikation"] == "LUFT" and SEITE_VON[c["gm_ref"]] == "TWN":
                d_ = dist(P(mig), P(U[c["gm_ref"]]))
                if d_ <= r27:
                    grund.append(f"IND: Abfang — MiG-29K-Flug {d_:.1f} nm vor Kontakt {c['kontakt']} (≤ R-27R-Reichweite {r27:g} nm)")
    if rc < 0.5 or ri < 0.5:
        grund.append("Treffpunkt 1519 erreicht")
    W["turn_log"].append({"zug": n, "zeit": f"{uhr(t0)}-{uhr(t1)}", "art": "TACTICAL", "seed": seed,
                          "ereignis": "; ".join(VZ + [r_ for r_ in rf if "ausgelöst" in r_]) or "Bewegung, Ortung; kein Kampf"})
    if grund or t1 >= ZEIT_MAX:
        HALT = {"zeit": uhr(t1), "zug": n, "gruende": grund or ["Zeitgrenze 0615"]}
        break
    W.setdefault("_contacts_hist", []).append({"zug": n, "zeit": uhr(t1)})
    n += 1

# ================================================================== Stand schreiben
W["turn_number"] = HALT["zug"]
W["game_time"] = HALT["zeit"]
W["turn_type"] = "TACTICAL (3-min-Züge seit 0430)"
W["dice_log"] = [{"datei": "vault/wuerfe_ZI.json", "anzahl": len(WP["wuerfe"])}]
W["halt"] = {"zeit": HALT["zeit"], "grund": "; ".join(HALT["gruende"]),
             "naechster_zug": f"Tactical Turn {HALT['zug'] + 1} ({HALT['zeit']}–{uhr(int(HALT['zeit'][:2]) * 60 + int(HALT['zeit'][2:]) + 3)}), "
                              f"Seed {BASIS_SEED + HALT['zug'] + 1}"}
W["stehende_befehle_status"] = {"TWN_luftangriff": STEHEND_TWN.get("luftangriff") or "nicht ausgelöst",
                                "starts_geplant": [{k: v for k, v in s.items() if k in ("fid", "n", "auftrag", "start_s", "erledigt")} for s in STARTS]}
W.pop("_contacts_hist", None)
json.dump(W, open(os.path.join(V, "hpn_gamestate_werte.json"), "w"), ensure_ascii=False, indent=1)
json.dump(WP, open(WUERFE_PFAD, "w"), ensure_ascii=False, indent=1)
json.dump({"det": ALLE_DET, "sonar": ALLE_SONAR, "halt": HALT, "entscheide": ENTSCHEIDE, "starts": STARTS,
           "n_lst": N_LST, "n_roro": N_RORO, "ind_lst": IND_LST, "chn_lst": chn_lst, "chn_roro": chn_roro,
           "verlauf": VERLAUF_ZUG, "erstkontakt": {f"{k[0]}|{k[1]}": v for k, v in ERSTKONTAKT.items()}},
          open(os.path.join(V, f"taktisch_rechnung_bis_{HALT['zeit']}.json"), "w"), ensure_ascii=False, indent=1)
with open(os.path.join(V, f"taktisch_log_bis_{HALT['zeit']}.md"), "w") as fh:
    fh.write("\n".join(LOG) + "\n\n## Entscheide und Kriterien (GG-01 §15, CLAUDE.md §6 Nr. 7)\n")
    for e in ENTSCHEIDE:
        fh.write(f"- [{e[0]}] {e[1]} — {e[2]}: {e[3]}\n")
    for k in sorted(ZUG_ZEILEN):
        fh.write("\n" + "\n".join(ZUG_ZEILEN[k]) + "\n")
print("\n".join(LOG))
for k in sorted(ZUG_ZEILEN):
    print("\n".join(ZUG_ZEILEN[k]))
print("HALT:", HALT)
