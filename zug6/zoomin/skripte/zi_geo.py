#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_geo.py — Geometrie und Landmaske der Seekarte KA-01 (ZI-2031-01) fuer die Antworten der Spielleitung.

Seekarte karte_ka01/seekarte_ZI-2031-01.png (KA-01, Lesart L3: Ursprung 0/0 = Kartenmitte, 10-nm-Felder, 6 px je nm,
Rand links 56 px, oben 58 px). Land/See nach der Bildfarbe der OSM-Rasternaeherung (KA-01 »Land = nicht Wasserfarbe der
OSM-Kacheln« [S], QKA-112): je Punkt ein 5x5-Feld Bildpunkte, Wasserfarbe (r 195-235, g >= 250, b >= 230) gegen
Landfarben (b < 195, g - b >= 25); Gitter, Schrift und Tiefenlinien zaehlen nicht.
"""
import math
import os

from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.normpath(os.path.join(HIER, "..", "karte_ka01", "seekarte_ZI-2031-01.png"))
_IM = None


def _bild():
    global _IM
    if _IM is None:
        _IM = Image.open(PNG).convert("RGB")
    return _IM


def px(x, y):
    return (round(56 + (x + 100) * 6), round(58 + (100 - y) * 6))


def ist_land(p):
    im = _bild()
    u, v = px(p["x"], p["y"])
    see = land = 0
    for du in range(-2, 3):
        for dv in range(-2, 3):
            r, g, b = im.getpixel((u + du, v + dv))
            if 195 <= r <= 235 and g >= 250 and b >= 230:
                see += 1
            elif b < 195 and g - b >= 25:
                land += 1
    return land > see


def feld(p):
    return f"{int(math.floor(p['x'] / 10)) + 20:02d}{int(math.floor(p['y'] / 10)) + 20:02d}"


def feld_mitte(f):
    return {"x": (int(f[:2]) - 20) * 10 + 5, "y": (int(f[2:]) - 20) * 10 + 5}


def kurs(a, b):
    return (math.degrees(math.atan2(b["x"] - a["x"], b["y"] - a["y"])) + 360) % 360


def dist(a, b):
    return math.hypot(b["x"] - a["x"], b["y"] - a["y"])


def versetzt(p, k, s):
    return {"x": round(p["x"] + s * math.sin(math.radians(k)), 4), "y": round(p["y"] + s * math.cos(math.radians(k)), 4)}


def r(x, n=1):
    return round(x, n)


def abstand_linie(p, a, k):
    """Senkrechter Abstand von p zur Linie durch a mit Kurs k (nm)."""
    dx, dy = p["x"] - a["x"], p["y"] - a["y"]
    s, c = math.sin(math.radians(k)), math.cos(math.radians(k))
    return abs(dx * c - dy * s)


def erster_landpunkt(a, k, s_max, schritt=0.25):
    """Erster Punkt ueber Land auf der Bahn ab a mit Kurs k bis s_max nm (oder None)."""
    s = 0.0
    while s <= s_max + 1e-9:
        p = versetzt(a, k, s)
        if ist_land(p):
            return p, s
        s += schritt
    return None, None


def bewegt(a, ziel, v_kts, sek=180):
    """Bewegung mit Fahrt v ab a auf ziel fuer sek Sekunden; Halt am Ziel. -> (pos, kurs, weg, am_ziel)."""
    s = v_kts * sek / 3600.0
    rest = dist(a, ziel)
    k = kurs(a, ziel) if rest > 1e-9 else None
    if s >= rest:
        return {"x": round(float(ziel["x"]), 4), "y": round(float(ziel["y"]), 4)}, k, rest, True
    return versetzt(a, k, s), k, s, False
