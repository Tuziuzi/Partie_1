#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Aufbau des Zoom-in (Stufe 1 Harpoon, Stufe 2 Landung TW-N). KEIN WURF.

Erzeugt nach zug6/zoomin/:
  hpn_gamestate_ZI-2031-01.json   Spielstand des Excon (Harpoon game-state.md §1/§2 + GG-01-Felder §5) — NUR GM
  szenario_ZI-2031-01.json        Szenario (Umwelt, Einheiten, Startpositionen, Sieg, Phasen, BD-01)
  karte_gm.html, karte_IND.html, karte_CHN.html
  lagebild_IND_t0.html, lagebild_CHN_t0.html
  rechnung_aufbau.json            jede Zahl dieses Aufbaus mit Rechenweg (CLAUDE.md §3)

Eingaben: karte_ka01/seekarte_ZI-2031-01.{json,png} (KA-01 `karte see`, GEBCO/OSM, 29.11.2026),
geo_nominatim.json (Nominatim-Abfrage 29.11.2026), skripte/zi_einheiten.py, Anforderungspaket (nur gelesen).
Schreibt NICHT in stand/gamestate.json oder stand/erde01_state_schwarzesee.json.

    python3 zug6/zoomin/skripte/zi_aufbau.py
"""
import datetime as dt
import html
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
W = os.path.abspath(os.path.join(ZI, "..", ".."))
sys.path.insert(0, HIER)
import zi_einheiten as E  # noqa: E402

KA = json.load(open(os.path.join(ZI, "karte_ka01", "seekarte_ZI-2031-01.json")))["kartenwerk"]
GEO = json.load(open(os.path.join(ZI, "geo_nominatim.json")))
PAKET = json.load(open(os.path.join(W, "stand", "zug6", "aufloesung", "krieg", "zoomin_anforderungspaket.json")))
R = {"_zweck": "Rechenprotokoll des Aufbaus ZI-2031-01 (CLAUDE.md §3: jede Zahl aus Skript)", "posten": {}}

# ------------------------------------------------------------------ Geometrie (KA-01 datenmodell.md §2, QKA-01/02)
LAT0, LON0 = KA["georeferenz"]["zentrum"]
A_WGS, F_WGS = 6378137.0, 1 / 298.257223563
E2 = F_WGS * (2 - F_WGS)
P0 = math.radians(LAT0)
M_R = A_WGS * (1 - E2) / (1 - E2 * math.sin(P0) ** 2) ** 1.5
N_R = A_WGS / math.sqrt(1 - E2 * math.sin(P0) ** 2)
NM = 1852.0
HALB = KA["georeferenz"]["kante_m"] / 2 / NM          # 100 nm
FELD = KA["georeferenz"]["feld_m"] / NM               # 10 nm


def xy(lat, lon):
    """lat/lon -> lokale nm (x Ost, y Nord) wie KA-01 (Umkehrung von lat = φ0 + y/M, lon = λ0 + x/(N cos φ0))."""
    y = math.radians(lat - LAT0) * M_R / NM
    x = math.radians(lon - LON0) * N_R * math.cos(P0) / NM
    return round(x, 2), round(y, 2)


def feld(x, y):
    """Feld dddd (Spalte West->Ost, Zeile Sued->Nord, SW = 1010; KA-01 datenmodell.md §2)."""
    c = 10 + int(math.floor((x + HALB) / FELD))
    r = 10 + int(math.floor((y + HALB) / FELD))
    return f"{c:02d}{r:02d}"


def dist(a, b):
    return round(math.hypot(a[0] - b[0], a[1] - b[1]), 1)


def peil(a, b):
    return round((math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360)


FELDER = {f["gs"]: f for f in KA["felder"]}

# ------------------------------------------------------------------ Orte (Nominatim 29.11.2026; Nahtstellen [S] markiert)
def g(q):
    v = GEO[q]
    return v[0], v[1]


ORTE = {
    "KEELUNG": {"name": "Hafen Keelung", "ll": g("Keelung Port, Taiwan"), "art": "hafen", "q": "Nominatim »Keelung Port«"},
    "TAIPEIPORT": {"name": "Hafen Taipeh (Bali, Tamsui-Mündung)", "ll": g("Port of Taipei, Bali, New Taipei"), "art": "hafen", "q": "Nominatim »Port of Taipei«"},
    "TAMSUI": {"name": "Tamsui", "ll": g("Tamsui, New Taipei"), "art": "ort", "q": "Nominatim"},
    "TAOYUAN": {"name": "Taoyuan (Flughafen)", "ll": g("Taoyuan International Airport"), "art": "flugplatz", "q": "Nominatim; Luftwaffenteil Taoyuan liegt benachbart [Näherung]"},
    "GUANYIN": {"name": "Küste Guanyin (Taoyuan)", "ll": g("Guanyin District, Taoyuan"), "art": "strand", "q": "Nominatim (Bezirksmitte)"},
    "TAIPEI": {"name": "Taipeh", "ll": g("Taipei 101"), "art": "stadt", "q": "Nominatim »Taipei 101«"},
    "LINKOU": {"name": "Linkou-Plateau", "ll": g("Linkou, New Taipei"), "art": "ort", "q": "Nominatim"},
    "FUGUI": {"name": "Kap Fugui", "ll": g("Fugui Cape"), "art": "kap", "q": "Nominatim"},
    "SANTIAGO": {"name": "Kap Santiago (Sandiao)", "ll": g("Cape Santiago Taiwan"), "art": "kap", "q": "Nominatim"},
    "HSINCHU": {"name": "Flugplatz Hsinchu", "ll": g("Hsinchu Air Base"), "art": "flugplatz", "q": "Nominatim"},
    "TAICHUNG": {"name": "Raum Taichung (Ching Chuan Kang)", "ll": g("Taichung, Taiwan"), "art": "flugplatz", "q": "Nominatim Stadtmitte [Näherung]"},
    "HUALIEN": {"name": "Flugplatz Hualien", "ll": g("Hualien Airport"), "art": "flugplatz", "q": "Nominatim"},
    "SUAO": {"name": "Su-ao", "ll": g("Su-ao, Yilan"), "art": "hafen", "q": "Nominatim"},
    "PINGTAN": {"name": "Pingtan", "ll": g("Pingtan, Fujian"), "art": "ort", "q": "Nominatim"},
    "FUZHOU": {"name": "Raum Fuzhou (Flugplätze Fujian)", "ll": g("Fuzhou, Fujian"), "art": "flugplatz", "q": "Nominatim Stadtmitte [Näherung]"},
    "NANGAN": {"name": "Matsu (Nangan, TWN)", "ll": g("Nangan, Lienchiang"), "art": "insel", "q": "Nominatim"},
    "MAGONG": {"name": "Penghu (Magong, TWN)", "ll": g("Magong, Penghu"), "art": "insel", "q": "Nominatim"},
}
for k, o in ORTE.items():
    o["xy"] = xy(*o["ll"])
    o["feld"] = feld(*o["xy"])

# ------------------------------------------------------------------ Startzonen [S] (Setzung der Spielleitung, Tisch bestätigt)
ZONEN = {
    "CHN": {"name": "Startzone China (östlich Pingtan)", "mitte_ll": (25.45, 120.05), "radius_nm": 15,
            "begruendung": "Sammelraum vor Pingtan, kürzester Seeweg nach TW-N; westlich der Mittellinie der Straße [S]"},
    "IND": {"name": "Startzone Indien (SW, Seeraum vor Quanzhou)", "mitte_ll": (24.30, 119.30), "radius_nm": 15,
            "begruendung": "Anmarsch aus dem Südchinesischen Meer, Anschluss an den chinesischen Verband an der Südwestecke [S]"},
    "TWN_N": {"name": "Seeraum Nord Taiwan (Taiwan)", "mitte_ll": (25.30, 121.45), "radius_nm": 20,
              "begruendung": "Seeraum vor Keelung/Tamsui [S]"},
    "TWN_W": {"name": "Seeraum West Taoyuan/Hsinchu (Taiwan)", "mitte_ll": (24.95, 120.80), "radius_nm": 15,
              "begruendung": "Küstenvorfeld der Landeabschnitte [S]"},
}
for z in ZONEN.values():
    z["mitte"] = xy(*z["mitte_ll"])
    z["feld"] = feld(*z["mitte"])

# Landeabschnitt TW-N: schematische Abgrenzung [S] (Taoyuan-Küste bis Keelung), Eckpunkte lat/lon
TWN_N_POLY_LL = [(24.97, 121.02), (25.05, 121.10), (25.13, 121.33), (25.18, 121.42), (25.30, 121.53),
                 (25.21, 121.68), (25.15, 121.78), (25.08, 121.80), (24.98, 121.62), (24.93, 121.38), (24.90, 121.10)]
TWN_N_POLY = [xy(*p) for p in TWN_N_POLY_LL]
STRAENDE = [("Strand Taoyuan (Guanyin–Dayuan)", (25.06, 121.10), (25.10, 121.20)),
            ("Tamsui-Mündung / Hafen Taipeh", (25.14, 121.37), (25.19, 121.42)),
            ("Hafen Keelung", (25.14, 121.73), (25.16, 121.77))]


# ------------------------------------------------------------------ Einheiten und Startpositionen [S]
def ring(mitte_ll, n, r_nm, start_deg=0):
    """n Punkte auf einem Ring (Formation, Vorschlag) um mitte_ll."""
    mx, my = xy(*mitte_ll)
    out = []
    for i in range(n):
        a = math.radians(start_deg + 360 * i / max(n, 1))
        out.append((round(mx + r_nm * math.sin(a), 2), round(my + r_nm * math.cos(a), 2)))
    return out


POS = {}
# China: SAG (055 Mitte, 052D x2 Ring 4 nm), Landungsgruppe 10 nm westlich (075, 071, Geleit 052D, 054A x2), U-Boote Vorderrand
cz = ZONEN["CHN"]["mitte_ll"]
POS["CHN-DDG-1"] = xy(*cz)
for uid, p in zip(["CHN-DDG-2", "CHN-DDG-3"], ring(cz, 2, 4, 60)):
    POS[uid] = p
lz = (cz[0], cz[1] - 0.18)
POS["CHN-LHD-1"] = xy(lz[0] + 0.02, lz[1])
POS["CHN-LPD-1"] = xy(lz[0] - 0.02, lz[1])
for uid, p in zip(["CHN-DDG-4", "CHN-FFG-1", "CHN-FFG-2"], ring(lz, 3, 4, 90)):
    POS[uid] = p
for uid, p in zip(["CHN-SS-1", "CHN-SS-2", "CHN-SSN-1"], ring(cz, 3, 13, 75)):
    POS[uid] = p
iz = ZONEN["IND"]["mitte_ll"]
POS["IND-CV-1"] = xy(*iz)
for uid, p in zip(["IND-DDG-1", "IND-FFG-1"], ring(iz, 2, 5, 30)):
    POS[uid] = p
POS["IND-SS-1"] = ring(iz, 1, 13, 45)[0]
POS["TWN-DDG-1"], POS["TWN-DDG-2"] = xy(25.28, 121.92), xy(25.22, 121.98)
POS["TWN-FFG-1"], POS["TWN-FFG-2"] = xy(25.28, 121.30), xy(25.24, 121.22)
POS["TWN-FF-1"], POS["TWN-FF-2"] = xy(24.98, 120.82), xy(24.92, 120.78)
POS["TWN-SS-1"], POS["TWN-SS-2"] = xy(25.10, 120.55), xy(25.48, 121.35)

BASIS = {"Flugplaetze Fujian (Raum Fuzhou)": "FUZHOU", "an Bord CHN-LHD-1": None, "an Deck IND-CV-1": None,
         "Hualien": "HUALIEN", "Hsinchu": "HSINCHU", "Taichung (Ching Chuan Kang)": "TAICHUNG",
         "Raum Taoyuan (Heeresflieger)": "TAOYUAN"}


def schiff_unit(e, seite, block):
    x, y = POS[e["id"]]
    sub = e["typ"].startswith("SS")
    return {
        "id": e["id"], "name": f'{e["klasse"]} ({e["id"]})', "side": block.upper(), "seite": seite,
        "type": e["typ"], "klasse_real": e["klasse"], "werteblock": e["werteblock"], "beleg": e.get("beleg"),
        "wertequelle": e.get("wertequelle", "Werteblock (Vault) nach Z6-ZI-01"), "bordhubschrauber": e.get("bordhubschrauber"),
        "ausfuehrung": e.get("ausfuehrung"),
        "size_class": None, "position_nmi": {"x": x, "y": y}, "feld": feld(x, y),
        "course_deg": None, "speed_kts": 0 if False else None,
        "depth": "PERISCOPE" if False else ("SHALLOW (Band nach Befehl)" if sub else "SURFACE"),
        "altitude": None, "damage_pts_max": None, "damage_pts_current": None,
        "speed_max_kts": None, "speed_current_max_kts": None,
        "emcon": "nach erstem Befehl", "radar_on": None, "sonar_mode": None,
        "status": "OK", "critical_hits": [], "fire_flooding": [],
        "weapons": {"_bezeichnung_real": e["bewaffnung_real"], "_werte": E.OFFEN},
        "sensors": {"_werte": E.OFFEN}, "fire_control": {"contacts_held": [], "solutions": {}},
        "battery_charge": None if not sub else E.OFFEN,
        "lw01": e["lw01"], "herkunft": e["herkunft"], "rolle": e.get("rolle"),
        "notes": "; ".join(x for x in [e.get("lesart"), e.get("warnung")] if x) or "",
        "_werte": "size_class, damage_pts, speed_max, sensors, weapons: vault/hpn_gamestate_werte.json (gitignoriert, skripte/zi_vault_werte.py); Kurs/Fahrt/EMCON/Tiefe aus dem ersten Befehl",
    }


def luft_unit(e, seite, block):
    bk = BASIS.get(e["basis"])
    if bk:
        x, y = ORTE[bk]["xy"]
    else:
        host = "CHN-LHD-1" if "CHN-LHD-1" in e["basis"] else "IND-CV-1"
        x, y = POS[host]
    return {"id": e["id"], "name": f'{e["anzahl"]} × {e["klasse"]}', "side": block.upper(), "seite": seite,
            "type": "AIR" if "hubschrauber" not in e["typ"].lower() else "HELO", "rolle": e["typ"], "klasse_real": e["klasse"],
            "anzahl": e["anzahl"], "werteblock": e["werteblock"], "beleg": e.get("beleg"), "size_class": None,
            "position_nmi": {"x": x, "y": y}, "feld": feld(x, y), "altitude": None, "status": "AM BODEN/AN DECK, BEREIT",
            "basis": e["basis"], "lw01": e["lw01"], "herkunft": e["herkunft"], "notes": e.get("vorschlag", ""),
            "_werte": "Damage Value, ManRtng, Fahrt, Reichweite, Ladungen: vault/hpn_gamestate_werte.json; Starts nach Befehl (Luftoperationen)"}


def land_unit(e, seite, block, host_or_ll):
    if isinstance(host_or_ll, str):
        x, y = POS[host_or_ll]
        lage = f"eingeschifft {host_or_ll} (Transportraum offen)"
    else:
        x, y = xy(*host_or_ll)
        lage = "in Stellung Nordtaiwan [S]"
    u = {"id": e["id"], "name": e["typ"], "side": block.upper(), "seite": seite, "type": "LAND",
         "position_nmi": {"x": x, "y": y}, "feld": feld(x, y), "status": lage, "herkunft": e["herkunft"],
         "gerät_real": e["gerät_real"], "notes": "Stufe 2 (Landung) nach Camberley; in Stufe 1 nur Ziel/Ladung bzw. Küstenfeuer nach land-forces-naval-harpoon"}
    for k in ("personal", "schuetzenpanzer", "artillerie_rohr", "kampfpanzer", "artillerie_raketen"):
        if k in e:
            u[k] = e[k]
    return u


RED = [schiff_unit(e, "CHN", "red") for e in E.CHN] + [luft_unit(e, "CHN", "red") for e in E.CHN_LUFT] \
    + [land_unit(E.CHN_LAND[0], "CHN", "red", "CHN-LHD-1"), land_unit(E.CHN_LAND[1], "CHN", "red", "CHN-LPD-1")] \
    + [schiff_unit(e, "IND", "red") for e in E.IND] + [luft_unit(e, "IND", "red") for e in E.IND_LUFT] \
    + [land_unit(E.IND_LAND[0], "IND", "red", "IND-CV-1")]
BLUE = [schiff_unit(e, "TWN", "blue") for e in E.TWN] + [luft_unit(e, "TWN", "blue") for e in E.TWN_LUFT] \
    + [land_unit(E.TWN_LAND[0], "TWN", "blue", (25.04, 121.30))]


# ------------------------------------------------------------------ Paketabgleich (melden, nicht ändern)
def summe(liste, feldname, filt=lambda e: True):
    return sum(e.get("anzahl", 1) for e in liste if e.get("lw01") == feldname and filt(e))


ABGLEICH = []
for fr, schiffe, luft, land in (("CHN", E.CHN, E.CHN_LUFT, E.CHN_LAND), ("IND", E.IND, E.IND_LUFT, E.IND_LAND),
                                ("TWN", E.TWN, E.TWN_LUFT, E.TWN_LAND)):
    p = PAKET["kraefte_vorschlag"]["pakete"][fr]
    ist = {"grosskampfschiff": summe(schiffe, "grosskampfschiff"), "u_boot": summe(schiffe, "u_boot"),
           "kampfflugzeug": summe(luft, "kampfflugzeug"), "kampfdrohne": summe(luft, "kampfdrohne"),
           "kampfhubschrauber": summe(luft, "kampfhubschrauber"),
           "personal_aktiv": sum(x.get("personal", 0) for x in land),
           "schuetzenpanzer": sum(x.get("schuetzenpanzer", 0) for x in land),
           "artillerie_rohr": sum(x.get("artillerie_rohr", 0) for x in land),
           "kampfpanzer": sum(x.get("kampfpanzer", 0) for x in land),
           "artillerie_raketen": sum(x.get("artillerie_raketen", 0) for x in land)}
    soll = {}
    for tsk in ("heer", "luft", "see"):
        soll.update(p.get(tsk, {}))
    for k in sorted(set(ist) | set(soll)):
        s, i = soll.get(k, 0), ist.get(k, 0)
        if s or i:
            ABGLEICH.append({"fraktion": fr, "feld": k, "paket": s, "konkretisiert": i, "gleich": s == i})
R["posten"]["paketabgleich"] = ABGLEICH

# ------------------------------------------------------------------ Entfernungen (nm, Großkreis-Näherung im lokalen Gitter)
PAARE = [("Startzone CHN", ZONEN["CHN"]["mitte"], "Hafen Taipeh", ORTE["TAIPEIPORT"]["xy"]),
         ("Startzone CHN", ZONEN["CHN"]["mitte"], "Hafen Keelung", ORTE["KEELUNG"]["xy"]),
         ("Startzone CHN", ZONEN["CHN"]["mitte"], "Küste Guanyin", ORTE["GUANYIN"]["xy"]),
         ("Startzone IND", ZONEN["IND"]["mitte"], "Hafen Taipeh", ORTE["TAIPEIPORT"]["xy"]),
         ("Startzone IND", ZONEN["IND"]["mitte"], "Küste Guanyin", ORTE["GUANYIN"]["xy"]),
         ("Startzone IND", ZONEN["IND"]["mitte"], "Startzone CHN", ZONEN["CHN"]["mitte"]),
         ("Startzone IND", ZONEN["IND"]["mitte"], "Penghu (Magong)", ORTE["MAGONG"]["xy"]),
         ("Pingtan", ORTE["PINGTAN"]["xy"], "Flugplatz Hsinchu", ORTE["HSINCHU"]["xy"]),
         ("Raum Fuzhou", ORTE["FUZHOU"]["xy"], "Taipeh", ORTE["TAIPEI"]["xy"]),
         ("Startzone CHN", ZONEN["CHN"]["mitte"], "Matsu (Nangan)", ORTE["NANGAN"]["xy"]),
         ("Hafen Taipeh", ORTE["TAIPEIPORT"]["xy"], "Hafen Keelung", ORTE["KEELUNG"]["xy"]),
         ("Flugplatz Hualien", ORTE["HUALIEN"]["xy"], "Startzone CHN", ZONEN["CHN"]["mitte"])]
ENTF = [{"von": a, "nach": c, "nm": dist(b, d), "peilung_grad": peil(b, d)} for a, b, c, d in PAARE]
R["posten"]["entfernungen"] = {"methode": "euklidisch im lokalen KA-01-Gitter (nm), Fehler am Rand < 0,1 % (randfehler_pct)", "werte": ENTF}


# ------------------------------------------------------------------ Umwelt: Sonne/Mond (Rechnung), Rest Setzung oder Wurf beim Start
def sonnenzeiten(datum, lat, lon, tz=8):
    """NOAA-Näherung (Sonnenaufgang/-untergang, Zenit 90,833°). Ergebnis Ortszeit UTC+8."""
    n = datum.timetuple().tm_yday
    gam = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(gam) - 0.032077 * math.sin(gam) - 0.014615 * math.cos(2 * gam) - 0.040849 * math.sin(2 * gam))
    dec = 0.006918 - 0.399912 * math.cos(gam) + 0.070257 * math.sin(gam) - 0.006758 * math.cos(2 * gam) + 0.000907 * math.sin(2 * gam) \
        - 0.002697 * math.cos(3 * gam) + 0.00148 * math.sin(3 * gam)
    def t(zen):
        ha = math.degrees(math.acos(math.cos(math.radians(zen)) / (math.cos(math.radians(lat)) * math.cos(dec)) - math.tan(math.radians(lat)) * math.tan(dec)))
        auf = 720 - 4 * (lon + ha) - eqt + tz * 60
        unter = 720 - 4 * (lon - ha) - eqt + tz * 60
        return auf, unter
    fmt = lambda m: f"{int(m // 60):02d}{int(round(m % 60)) % 60:02d}"
    a, u = t(90.833)
    na, nu = t(102)   # nautische Dämmerung
    return {"sonnenaufgang": fmt(a), "sonnenuntergang": fmt(u), "nautische_daemmerung_beginn": fmt(na), "nautische_daemmerung_ende": fmt(nu)}


def mondphase(datum_utc):
    """Alter des Mondes in Tagen seit Neumond 2000-01-06 18:14 UTC, synodischer Monat 29,530588 d."""
    ref = dt.datetime(2000, 1, 6, 18, 14)
    alter = ((datum_utc - ref).total_seconds() / 86400) % 29.530588
    if alter < 1.85 or alter > 27.68:
        p = "NEW"
    elif 5.54 < alter < 9.23 or 20.30 < alter < 23.99:
        p = "QUARTER"
    elif 12.92 < alter < 16.61:
        p = "FULL"
    elif 1.85 <= alter <= 5.54 or 23.99 <= alter <= 27.68:
        p = "NEW"   # schmale Sichel: Harpoon kennt nur vier Stufen; Lesart Sichel -> NEW [S]
    else:
        p = "GIBBOUS"
    return round(alter, 2), p


DATUM = dt.date(2031, 4, 15)          # Vorschlag [S] (Tischbestätigung offen)
START_LOKAL = "0400"
SONNE = sonnenzeiten(DATUM, ORTE["TAIPEI"]["ll"][0], ORTE["TAIPEI"]["ll"][1])
MOND = mondphase(dt.datetime(2031, 4, 14, 20, 0))   # 0400 Ortszeit = 2000 UTC Vortag
R["posten"]["sonne_mond"] = {"datum": str(DATUM), "ort": "Taipeh", "sonne": SONNE, "mondalter_tage": MOND[0], "harpoon_mond": MOND[1],
                             "methode": "NOAA-Näherung; Mondalter aus Referenzneumond 2000-01-06 18:14 UTC"}

TIEFEN_TWN = [FELDER[f]["see"]["water_depth_m"] for f in FELDER if FELDER[f]["see"]["code"] == "SEA"
              and 17 <= int(f[:2]) <= 24 and 18 <= int(f[2:]) <= 23]
R["posten"]["wassertiefe_kampfraum"] = {"felder": "Spalten 17–24, Zeilen 18–23 (Straße vor TW-N), nur SEA",
                                       "min": min(TIEFEN_TWN), "max": max(TIEFEN_TWN),
                                       "median": sorted(TIEFEN_TWN)[len(TIEFEN_TWN) // 2], "n": len(TIEFEN_TWN)}

DUCT_P = {"frühjahr": 15, "landnaehe": 10, "heisses_klima": 10}
UMWELT = {
    "datum": {"wert": str(DATUM), "marke": "[S] Vorschlag der Spielleitung — Tischbestätigung offen",
              "begruendung": "Jahr 2031 = Zug 6; Monat ohne Regelort. April als Vorschlag (übliches Landungsfenster der Straße, Güte C)."},
    "startzeit_lokal": {"wert": START_LOKAL, "zeitzone": "UTC+8", "marke": "[S] Vorschlag",
                        "begruendung": "Annäherung bei Nacht, Landung im ersten Licht"},
    "sonne": SONNE, "time_of_day_start": "NIGHT",
    "moon_phase": {"wert": MOND[1], "mondalter_tage": MOND[0], "marke": "gerechnet (Skript)"},
    "sea_state": {"wert": None, "status": "RULES-GAP — Harpoon setzt die Umwelt im Szenario (SKILL.md §11 ENVIRONMENT), kein Wurf. Vorschlag [S]: 3; Tisch entscheidet",
                  "wirkung": "movement.md §6 (≤5 ohne Wirkung für A–C), weapons-employment-harpoon (SS3 Geschütz −2 für C–G), detection.md Clutter"},
    "visibility_pct": {"wert": None, "status": "RULES-GAP wie oben; Vorschlag [S] 80 % (Nacht: Sichtung nach detection.md §9 skaliert)"},
    "wind_speed_kts": {"wert": None, "status": "RULES-GAP; Vorschlag [S] 12 kts NO (Monsunlage); entscheidet mit, ob ein Oberflächenduct überhaupt möglich ist (≤5 kts)"},
    "duct": {"verdunstungsduct": "Regel nennt keine Wahrscheinlichkeit (detection.md §3: »Height 10–40m … Wind >30 kts prevents«) → vorhanden, solange Wind ≤30 kts [Lesart S]",
             "oberflaechenduct": {"status": "WIRD BEIM START GEWÜRFELT, falls Wind ≤5 kts und Bewölkung ≤25 % (sonst entfällt der Wurf)",
                                  "wahrscheinlichkeit_pct": DUCT_P["frühjahr"] + DUCT_P["landnaehe"],
                                  "rechnung": "Spring 15 % + near land 10 % (detection.md §3); +10 % hot climate nur, wenn der Tisch Taiwan im April als heißes Klima liest (dann 35 %)",
                                  "zeitfenster": f'»~3 hrs before sunset to 3 hrs after sunrise« → gilt beim Start {START_LOKAL} (Sonnenaufgang {SONNE["sonnenaufgang"]})'}},
    "layer_depth": {"wert": None, "status": "RULES-GAP — keine Regel zur Schichtbildung; bei Wassertiefen von "
                    f'{R["posten"]["wassertiefe_kampfraum"]["min"]}–{R["posten"]["wassertiefe_kampfraum"]["max"]} m Vorschlag [S] NONE'},
    "water_depth_m": {"wert": "je Feld aus KA-01 (GEBCO)", "kampfraum": R["posten"]["wassertiefe_kampfraum"],
                      "folge": "Flachwasser (≤Int II) fast überall: detection.md »Shallow Water: VLF/LF/LMF −3; MF −2; HF −1«; Bottom Bounce/CZ nur östlich Taiwans"},
    "rain": {"wert": None, "status": "RULES-GAP; Vorschlag [S] NONE"},
    "biologics": {"wert": None, "status": "RULES-GAP; Vorschlag [S] LIGHT"},
    "shipping_traffic": {"wert": None, "status": "RULES-GAP; Vorschlag [S] HEAVY (Straße von Taiwan, Kriegslage: Tisch)"},
}
R["posten"]["duct_wahrscheinlichkeit"] = {"rechnung": "15 + 10", "ergebnis_pct": DUCT_P["frühjahr"] + DUCT_P["landnaehe"]}

# ------------------------------------------------------------------ Seiten, Lager, Ziele (GG-01 / game-state.md §5)
SEITEN = [{"id": "CHN", "art": "mensch", "lager": "ANGREIFER", "block": "red", "name": "China (Andi)"},
          {"id": "IND", "art": "mensch", "lager": "ANGREIFER", "block": "red", "name": "Indien (Jakob)"},
          {"id": "TWN", "art": "ki", "lager": "TAIWAN", "block": "blue", "name": "Taiwan (KI A2, GG-01)"}]
LAGER = [{"id": "ANGREIFER", "name": "Indien und China", "teilung": {"regel": "keine"},
          "_lesart": "[S] kein gemeinsamer Datenlink belegt; Startzonen und Kräftepakete beider sind aus den Bestätigungen bekannt. Tischfrage: Verbindungsoffiziere/Link → 'teilweise' mit Klasse 'einheit'"},
         {"id": "TAIWAN", "name": "Taiwan", "teilung": {"regel": "keine"}}]
ZIELE = [{"id": "ZIEL-TWN-N", "bezeichnung": "Landungskopf TW-N bilden und halten (Taipeh, Keelung, Taoyuan)", "art": "Landeabschnitt",
          "position_nmi": {"x": round(sum(p[0] for p in TWN_N_POLY) / len(TWN_N_POLY), 2), "y": round(sum(p[1] for p in TWN_N_POLY) / len(TWN_N_POLY), 2)},
          "bekannt_fuer": ["CHN", "IND"]},
         {"id": "ZIEL-TWN-VERT", "bezeichnung": "Nordtaiwan verteidigen, Landung verhindern", "art": "Verteidigung",
          "position_nmi": {"x": ORTE["TAIPEI"]["xy"][0], "y": ORTE["TAIPEI"]["xy"][1]}, "bekannt_fuer": ["TWN"]}]

UMWELT_STATE = {"sea_state": None, "visibility_pct": None, "time_of_day": "NIGHT", "moon_phase": MOND[1],
                "layer_depth": None, "duct": None, "rain": None,
                "water_depth_m": R["posten"]["wassertiefe_kampfraum"]["median"], "wind_speed_kts": None, "wind_dir_deg": None,
                "biologics": None, "shipping_traffic": None,
                "_offen": "None = RULES-GAP/Tisch (szenario.umwelt); duct = Wurf beim Start"}

STATE = {
    "_blatt": "Spielstand des Excon ZI-2031-01 — NUR SPIELLEITUNG. Format harpoon5-game-master:references/game-state.md §1/§2, Zusatzfelder §5 (GG-01). Keine Würfe bis zum ersten Befehl.",
    "scenario": "ZI-2031-01 Taiwanstraße", "turn_type": "INTERMEDIATE", "turn_number": 0,
    "game_time": START_LOKAL, "environment": UMWELT_STATE,
    "seiten": SEITEN, "lager": LAGER, "ziele": ZIELE,
    "red": {"units": RED, "contacts": [], "anforderungen": []},
    "blue": {"units": BLUE, "contacts": [], "anforderungen": []},
    "master_plot": {"all_units": [u["id"] for u in RED + BLUE], "missiles_in_flight": [], "torpedoes_in_flight": [],
                    "chaff_clouds": [], "minefields": [], "sonobuoy_fields": []},
    "karte": {"quelle": "karte_ka01/seekarte_ZI-2031-01.json", "feld_nm": FELD, "start": "1010"},
    "dice_log": [], "turn_log": [{"zug": 0, "ereignis": "Aufstellung t0 (kein Wurf); Ortungsphase erst in Zug 1"}],
}

json.dump(STATE, open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json"), "w"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ Offene Punkte (Übergabe §6a), Stand nach Z6-ZI-01
OFFEN_6A = [
    {"nr": 1, "punkt": "Vault Indien", "stand": "BEANTWORTET durch Z6-ZI-01 Nr. 3 (HAUSWERTE)", "rest": "China (Andi) wurde nicht gefragt — Einwand im Formular Z1v2 möglich; Abweichungen der Hauswerte vom realen Gerät (z. B. Geschütz Visakhapatnam) dem Tisch vorlegen"},
    {"nr": 2, "punkt": "Transportraum", "stand": "OFFEN", "rest": "Werteblock beantwortet die Fassung nicht (kein Truppenfeld für Type 075; Transporthubschrauber ohne Blatt); Blatt Type 072A/B LST liegt vor — Tisch: LST außerhalb a_Z ja/nein, Zahl; Indien ohne Landungsschiff"},
    {"nr": 3, "punkt": "Nicht im Paket", "stand": "TEILWEISE", "rest": "AEW und Bordhubschrauber durch Z6-ZI-01 Nr. 2 [S] gesetzt; Küstenbatterien, bodengebundene Flugabwehr, feste Radare, Tanker weiter Tischfrage"},
    {"nr": 4, "punkt": "Umwelt", "stand": "OFFEN", "rest": "Seegang, Sicht, Wind, Regen ohne Regelort (Tisch setzt); Datum/Uhrzeit Vorschlag; Oberflächenduct-Wurf beim Start (Seed vorher im Journal)"},
    {"nr": 5, "punkt": "Setzungen [S]", "stand": "OFFEN, teils prüfbar", "rest": "Lagerteilung »keine« (Werteblock: indischer Link ohne Verbund mit China — stützt »keine«); v = DP-Verlust/DP-max jetzt rechenbar, Lesart bleibt Tisch; 30-%-Messung, Durchkommen, Startzonen, Grenze TW-N, Doktrin seekrieg_vorsichtig"},
    {"nr": 6, "punkt": "Stufe 2", "stand": "OFFEN", "rest": "Camberley-SSR und Landkarte TW-N fehlen"},
    {"nr": 7, "punkt": "Anfangskontakte / vps", "stand": "OFFEN", "rest": "Satellitenkontakte zu t0; Vorzeichen vps-Differenz (OF-HK-106)"},
    {"nr": 8, "punkt": "Neu aus dem Werteblock", "stand": "OFFEN", "rest": "Type 052D: Blatt führt zwei DP-Reihen (Bau 1–2 / Bau 3), Zuordnung der drei Rümpfe [S]; Ausführung der zwei Yuan-Boote (039A/039B); Kidd-Bordhubschrauber nur auf Kee Lung [S]; Systeme ohne Satz (u. a. Sea Chaparral, Mk141/Harpoon-Annex, SUT Mod 1 der Hai Lung) — Liste in vault/einheiten_werte.json »offen«"},
]

# ------------------------------------------------------------------ Szenario
QUICKSTART = "\n".join([
    "SCENARIO: ZI-2031-01 Taiwanstraße — Stufe 1 See-/Luftgefecht, Stufe 2 Landung TW-N",
    "FORCES:",
    "  RED (Lager ANGREIFER, kein Beschuss untereinander): CHN 1 Type 055, 3 Type 052D, 2 Type 054A, Type 075, Type 071, 2 Type 039A/B, 1 Type 093A; "
    "24 J-16, 16 J-10C, 8 J-20, 12 Wing Loong II, 12 CH-4B, 12 Z-10, 1 KJ-500 [S]; 10 000 Mann; "
    "IND Vikrant, Visakhapatnam, Nilgiri, 1 Kalvari; 16 MiG-29K, 2 Ka-31 [S]; 2 000 Mann",
    "  BLUE (TWN, KI nach GG-01): 2 Kee Lung, 2 Cheng Kung, 2 Kang Ding, Hai Kun, Hai Lung; 20 F-16 Block 70, 8 Mirage 2000-5, 8 F-CK-1, 8 AH-64E, 1 E-2K [S]; "
    "5 000 Mann, 40 KPz, 12 Raketenwerfer",
    "  Klassen: Tischentscheidung Z6-ZI-01; Werte nur in vault/ (gitignoriert)",
    "  REQUESTS: not allowed",
    "SETUP: siehe startpositionen (Feld dddd, KA-01, 10 nm)",
    "ENVIRONMENT: Sea State [Tisch], Visibility [Tisch], Night (Start 0400 UTC+8), Layer [Tisch, Vorschlag None], Water Depth je Feld (Kampfraum Median "
    f'{R["posten"]["wassertiefe_kampfraum"]["median"]} m)',
    "VICTORY: siehe siegbedingungen",
    "EMCON at start: je Seite im ersten Befehl (Vorgabe ohne Befehl: PASSIVE)",
])

SZENARIO = {
    "gefecht_id": "ZI-2031-01",
    "stand": "t0 — Aufstellung, vor dem ersten Befehl. Kein Wurf (Auftrag 29.11.2026).",
    "grundlagen": {"journal": ["Z6-053 Nr. 3", "Z6-060", "Z6-063", "Z6-064", "Z6-ZI-01"],
                   "paket": "stand/zug6/aufloesung/krieg/zoomin_anforderungspaket.json",
                   "regelorte": {"stufe_1": "harpoon5-game-master SKILL.md v2.4 + references/*; advanced-air-operations; weapons-employment-harpoon",
                                 "stufe_2": "camberley-kriegsspiel-game-master (Land nur nach Camberley, harpoon SKILL.md »Sea and air belong to this skill; land means only by Camberley«); land-forces-naval-harpoon für Land gegen See",
                                 "gegner_ki": "gg01-gegenwerk references/regeln.md §2 (sechs Schritte), §11 (Lager)",
                                 "karte": "ka01-kartenwerk references/regeln.md §5 (Seekarte)",
                                 "rueckbuchung": "bodenbruecke-gm referenz/01_rueckbuchung.md §1"}},
    "quickstart": QUICKSTART,
    "auflagen": {"alle": "kein Beschuss zwischen IND und CHN (ein Lager); keine Kernwaffen (Z6-060 Nr. 2)",
                 "CHN": "Rückzug ab 30 % Verlust (Messung siehe siegbedingungen.rueckzug_chn)", "IND": "keine Kernwaffen"},
    "karte": {"seekarte": "karte_ka01/seekarte_ZI-2031-01.{png,svg,json}", "befehl": KA["kopf"].get("befehl"),
              "raster": "quadratische Felder 10 × 10 nm, Bezeichnung Feld dddd (Spalte, Zeile; SW 1010) — Harpoon misst in nm (SKILL.md §1), ein Hexraster führt der Skill nicht; »Feld dddd« nach GG-01 QGG-79",
              "zentrum": [LAT0, LON0], "kante_nm": 2 * HALB, "orte": {k: {"name": o["name"], "lat": o["ll"][0], "lon": o["ll"][1],
                                                                          "x_nm": o["xy"][0], "y_nm": o["xy"][1], "feld": o["feld"], "quelle": o["q"]} for k, o in ORTE.items()},
              "landeabschnitt_TW-N": {"poly_ll": TWN_N_POLY_LL, "marke": "[S] schematische Abgrenzung", "straende": STRAENDE},
              "entfernungen": ENTF},
    "zeit_und_umwelt": UMWELT,
    "zeitskala": {"intermediate_turn_min": 30, "tactical_turn_min": 3, "beginn": "Intermediate Turns bis zum ersten Kontakt (SKILL.md §3.3)"},
    "startzonen": {k: {"name": z["name"], "mitte_ll": z["mitte_ll"], "mitte_nm": z["mitte"], "feld": z["feld"], "radius_nm": z["radius_nm"],
                       "begruendung": z["begruendung"], "marke": "[S]"} for k, z in ZONEN.items()},
    "einheiten": {"CHN": {"see": E.CHN, "luft": E.CHN_LUFT, "land": E.CHN_LAND},
                  "IND": {"see": E.IND, "luft": E.IND_LUFT, "land": E.IND_LAND},
                  "TWN": {"see": E.TWN, "luft": E.TWN_LUFT, "land": E.TWN_LAND},
                  "nicht_im_paket": E.NICHT_IM_PAKET, "paketabgleich": ABGLEICH,
                  "harpoon_werte": {"quelle": "vault/zi_2031_01_stats.md (Werteblock aus der harpoon-vault, 29.11.2026; Indien HAUSWERTE nach Z6-ZI-01 Nr. 3)",
                                    "auszug": "vault/einheiten_werte.json, vault/hpn_gamestate_werte.json (skripte/zi_vault_werte.py)",
                                    "regel": "Buchwerte stehen nur unter vault/ (gitignoriert, gekaufte Bücher); diese Datei nennt Klassen, Stückzahlen, Positionen"},
                  "klassenliste": "Z6-ZI-01 Nr. 1; Frühwarnung/Bordhubschrauber Nr. 2 [S]"},
    "startpositionen": {u["id"]: {"x_nm": u["position_nmi"]["x"], "y_nm": u["position_nmi"]["y"], "feld": u["feld"],
                                  "status": u.get("status"), "marke": "[S] Vorschlag innerhalb der Startzone; erster Befehl darf Formation ändern"}
                        for u in RED + BLUE},
    "ortung_t0": {"regel": "detection.md — Ortung erst in der Ortungsphase (Detection Phase) des ersten Zugs (SKILL.md §3.1 Nr. 3)",
                  "ergebnis": "keine Kontakte für keine Seite zu t0; öffentlich bekannt: Kriegsorders IND und CHN gegen TWN (E-2.2 öffentlicher Akt, krieg_zug6.md §6)",
                  "offen": "strategische Aufklärung (Satelliten, Küstenradar) ist nicht im Paket → Tischfrage, ob sie Anfangskontakte liefert (satellite-reconnaissance/OB-01 nicht gekoppelt)"},
    "siegbedingungen": {
        "gefechtsziel": "Landungskopf TW-N bilden und halten (beide Angreifer, Z6-063/Z6-064)",
        "stufe_1_durchkommen": {"bedingung": "Mindestens ein Landungsschiff mit eingeschifften Truppen erreicht unversenkt ein Seefeld, das an den Landeabschnitt TW-N grenzt (Ausladeraum), und die Seite führt den Befehl 'ausladen' aus.",
                                "folge": "Stufe 2 mit den Truppen der Schiffe, die den Ausladeraum erreichen; Truppen auf versenkten Schiffen gelten als verloren (v = 1,0, BD-01 §1.1)",
                                "marke": "[S] Tischbestätigung offen"},
        "stufe_1_abbruch": ["CHN: Rückzugsauflage greift (≥30 % Verlust)", "beide Angreifer brechen ab (Befehl)", "kein Landungsschiff mehr schwimmfähig"],
        "stufe_2": {"regelort": "Camberley (SSR folgt beim Übergang)", "bedingung": "Angreifer halten am Ende von Stufe 2 mindestens einen Strand- oder Hafenabschnitt in TW-N mit gefechtsfähigen Kräften",
                    "dauer": "offen [S] — Tisch", "karte": "KA-01 karte topo/befestigung für TW-N (beim Übergang)"},
        "rueckzug_chn": {"messung": "Verlust v der CHN-Kräfte im Zoom-in stärkegewichtet nach BD-01 §1.1 über alle drei TSK, Gewichte LW-01 (grosskampfschiff 25, u_boot 20, kampfflugzeug 6, kampfhubschrauber 2,5, kampfdrohne 0,3, Personal 2 je 1000, SPz 0,5, Rohr 0,8)",
                         "schwelle": 0.30, "marke": "[S] Lesart der Auflage, Tischbestätigung offen"},
        "taiwan": "Taiwan erreicht sein Ziel, wenn Stufe 1 abbricht oder Stufe 2 ohne gehaltenen Abschnitt endet",
        "vp": "keine VP-Tafel — Ergebnis ist das Gefechtsziel und die Verluste (BD-01)"},
    "phasen": [
        {"nr": 0, "name": "Aufstellung t0", "inhalt": "dieser Stand; Lagebilder IND/CHN, KI-Briefing TWN; Befehlsformulare Zug 1"},
        {"nr": 1, "name": "Annäherung", "inhalt": "Intermediate Turns (30 min): Plotting, Movement, Detection; bei Kontakt Wechsel in Tactical Turns (SKILL.md §3.3)"},
        {"nr": 2, "name": "Stufe 1 See-/Luftgefecht", "inhalt": "Tactical Turns (3 min) nach SKILL.md §3.2; je Zug: Befehle IND/CHN (Formular, BP-01), TWN nach GG-01 sechs Schritte (Sicht, Paket, Subagent, Prüfung)"},
        {"nr": 3, "name": "Übergang", "inhalt": "Ausladen im Ausladeraum; Zählung der angelandeten Kräfte; Camberley-SSR und Karte TW-N"},
        {"nr": 4, "name": "Stufe 2 Landung TW-N", "inhalt": "Camberley; See-/Luftunterstützung weiter nach Harpoon"},
        {"nr": 5, "name": "Rückbuchung", "inhalt": "BD-01, Kriegslage Zug 6 (OF-HK-107 F)"}],
    "befehle": {"menschen": "RF-01-Formular je Spieler (zug6/rueckfragen/Befehle_ZI_2031_01_Z1v2_*.html; Z1_* überholt), Antwortblock ZH01-ANTWORT durch pruefer/befehlspruefer.py (CLAUDE.md §6)",
                "ki": "GG-01: gg01.py sicht → paket (Seed, Doktrin) → Subagent gegenwerk-gegner → pruefe-befehle",
                "gleichzeitig": "beide Lager plotten gleichzeitig (SKILL.md §10 Nr. 6)"},
    "rueckuebersetzung_bd01": {
        "pflicht7": PAKET["rueckuebersetzung_pflicht7"],
        "a_Z": PAKET["a_Z"],
        "formel": "ΔSP_t = SP_t · a_Z,t · v_t je TSK (BD-01 §1)",
        "v_aus_harpoon": "v_t = Σ(Anfangsstärke·Verlust)/Σ Anfangsstärke (§1.1); Anfangsstärke = LW-01-Gewicht der Einheit × Anzahl; Verlust: versenkt/zerstört/ELIMINATED = 1,0; beschädigt = DP-Verlust/DP-max [Lesart S, Tisch]; Flugzeuge je Maschine 0 oder 1",
        "tsk_zuordnung": {"see": ["grosskampfschiff", "u_boot"], "luft": ["kampfflugzeug", "kampfdrohne"], "heer": ["personal_aktiv", "schuetzenpanzer", "artillerie_rohr", "kampfhubschrauber", "kampfpanzer", "artillerie_raketen"]},
        "sperren": PAKET["D_sperren"], "vps_differenz": "R-Z6-LEG-<staat> REGELLÜCKE OF-HK-106 — Vorzeichen vor dem Gefecht festzulegen (offen)"},
    "geheimhaltung": "Lagebilder asymmetrisch (CLAUDE.md §5); Excon-Stand und karte_gm.html nur Spielleitung",
    "offen_vor_erstem_wurf": OFFEN_6A,
}
json.dump(SZENARIO, open(os.path.join(ZI, "szenario_ZI-2031-01.json"), "w"), ensure_ascii=False, indent=1)
json.dump(R, open(os.path.join(ZI, "rechnung_aufbau.json"), "w"), ensure_ascii=False, indent=1)
print("Paketabgleich:", [a for a in ABGLEICH if not a["gleich"]] or "alle gleich")
print("Entfernungen:", json.dumps(ENTF, ensure_ascii=False))
print("Sonne/Mond:", SONNE, MOND)
print("Tiefe:", R["posten"]["wassertiefe_kampfraum"])
print("Zonen:", {k: (z["feld"], z["mitte"]) for k, z in ZONEN.items()})
print("Orte:", {k: o["feld"] for k, o in ORTE.items()})
