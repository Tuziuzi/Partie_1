#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""annaeherungssprung.py — Ruhe-Nachweis fuer Harpoon 5: ab wann kann im Gefecht fruehestens etwas passieren?

NUR SPIELLEITUNG. Die Ausgabe nennt wahre Lagen aller Seiten; sie gehoert in den Arbeitsordner (work/, gm_only) und in
keinen SITREP.

Zweck
-----
Zwischen zwei Ereignissen bewegen sich die Einheiten nur. Harpoon spielt dann Zwischenzuege zu 30 Minuten statt
taktischer Zuege zu 3 Minuten (harpoon5-game-master SKILL.md » 3.1 Intermediate Turn, 3.3 Transitioning: »Return to
Intermediate when action subsides«). Ob die Aktion abgeklungen ist, entscheidet der GM im Worksheet ZUG-04/ZUG-06.
Dieses Skript liefert dafuer den Nachweis: Es rechnet die Bahnen aller Einheiten voraus und meldet den fruehesten
Zeitpunkt, zu dem eine Wechselwirkung moeglich wird. Daraus folgen die Zahl der Zwischenzuege und der ruhigen taktischen
Zuege bis dorthin. Nach jedem gespielten Zug wird es neu gerechnet, denn Ortungen und Befehle aendern die Lage.

Es wuerfelt nicht (Wache h5_dice.wache), schreibt nichts in den Spielstand und rechnet Ortung, Reichweiten und
Treibstoff mit den Modulen des Resolvers (mech_detektion, mech_bewegung, mech_beschleunigung). Was es nicht sicher
weiss, rechnet es zur sicheren Seite: lieber zu frueh halten als ein Gefecht ueberspringen.

Lesarten (--lesart; die Wahl ist eine Tischentscheidung und gehoert ins Journal)
  ortung   Vorgabe, wortnah an SKILL.md 3.1 »Detection Phase — Sensor checks; if contact → switch to Tactical Turns«:
           Jede moegliche Ortung eines Gegners haelt, ebenso alles aus »wirkung«.
  wirkung  Hausregel-Vorschlag (»erst halten, wenn etwas wirken kann«): Ortung darf geschehen. Es haelt, was wirken
           kann: Waffenreichweite, Stoerreichweite, Landung, Ausloeser eines Dauerauftrags, Termine, Treibstoff.
           Reaktive Seiten (KI) werden ab der ersten moeglichen Kenntnis eines Gegners mit Hoechstfahrt in jede
           Richtung gerechnet; Luftfahrzeuge am Boden einer reaktiven Seite mit ihrer Alarmzeit.

Ausloeser (HART haelt den Sprung, WEICH wird nur gemeldet)
  A  Laufende Lage, sofort:     Flugkoerper/Torpedos im Flug · offene Vorgaenge im Master Plot (Luftangriff,
                                Luftkampf, Seekampf, Stoerung, Minendurchfahrt, NGFS, Simulator, offene Platzierung) ·
                                Feuer/Wassereinbruch an Bord (Schadenskontrolle je Zug) · Dueppelwolken · offene
                                Anforderung (KE-01) · offener Resolver-Lauf.
  B  Ortung (nur Lesart ortung): Radar, ES, Sonar mit Konvergenzzone und Bodenreflexion, EO/IR, MAD, Sicht, Periskop
                                (Paarrechnung des Resolvers, analyse()) · Landradare · Bojenfelder · Alarmpaare
                                (Sonar nach frueherer Erfassung in jeder Entfernung, OF-HPN-71).
  C  Wirkung:                   jede Waffe gegen die Zielart (Luft, Oberflaeche, U-Boot, Land) in Reichweite und die
                                Seite kennt das Ziel (Kontakt, moegliche Ortung oder ortsfestes Landziel) · Landziele
                                als Schuetzen (Flugabwehr, Kuestenbatterie) · Luftfahrzeuge am Boden reaktiver Seiten.
  D  Stoerreichweite:           eigens benannte Stoerer (Begleit-/Abstandsstoerer, Bodenstoerer) im Bereich eines
                                sendenden Gegnerradars. Selbstschutzstoerer wirken erst im Gefecht (siehe C).
  E  Dauerauftraege:            Schwellen aus den Dauerauftraegen reaktiver Seiten (Textsuche: »naeher als / innerhalb /
                                bei / unter … nm«; Kraftstoff-, Formations- und Lageangaben zaehlen nicht; der groesste
                                Wert ist der Reaktionsradius um Einheiten, Landziele und Kueste der Seite) · Einflug in
                                dort genannte Felder (»Feld dddd«) · Planwechsel-Schwellen der Spielleitung
                                (schwellen.json, z. B. Treffpunkt erreicht, »keine Gefahr naeher als …«).
  F  Termine:                   Alarmstarts, geplante Starts, SYNCH-Zeilen (nur wo sich der Befehl aendert), Zugnummern
                                und Uhrzeiten in Befehlstexten, Termine aus schwellen.json (Wetterwurf,
                                Satellitenueberflug, Verstaerkung, Umweltwechsel), Tag/Nacht nach Sonnenstand (--datum;
                                NOAA-Naeherung, DAY ab Sonnenaufgang [S]; ein veraltetes time_of_day haelt sofort),
                                Ende des Blocks (--horizont, --bis-zeit).
  G  Treibstoff:                Restreichweite <= Weg zur naechsten eigenen Basis (Traeger, Flugplatz; Hubschrauber auch
                                eigene Schiffe und eigene Kueste) · Schwellen aus schwellen.json · Restreichweite 0
                                (Verbrauch nach mech_bewegung.verbrauch_nmi, MOV-29, je Minute).
  H  Raum:                      Landezone erreicht (Landungsverband) · Minenfeld · Kartenrand · Land unter dem Kiel
                                (mit --landmodul hart, sonst KA-01-Feld weich).
  W  WEICH:                     Ankunft am Planziel, Landung an der Basis, neue moegliche Kontakte (Lesart wirkung),
                                grobe Landpruefung, Datenhinweise.

Bahnen
  Plan (_excon.plan: ziel_nmi, v_kts, nach_ziel halten/landen/begleiten) · Kurs und Fahrt (kurs_soll/fahrt_soll) ·
  folgt (Luftfahrzeug am Boden auf dem Traeger, _excon.ziel_folgt) · unsicher (Schiffe reaktiver Seiten ohne Plan:
  Kreis mit ihrer Fahrt; Orbit: Radius einer 3-Minuten-Schleife [S]; »begleiten« nach Ankunft: Kreis mit Planfahrt).
  Dazu ein Sicherheitszuschlag --puffer (Knoten) auf jeden Abstand [S]. --modus sicher rechnet alle Einheiten als
  Kreis mit Hoechstfahrt (staerkste Absicherung).

Aufruf
  python3 werkzeuge/annaeherungssprung.py hpn_gamestate.json [--lesart ortung|wirkung] [--horizont 60] [--schritt 0.5]
         [--bis-zeit HHMM] [--puffer 20] [--modus plan|sicher] [--schwellen schwellen.json]
         [--befehle [SEITE=]datei.json ...] [--landmodul pfad.py] [--reaktiv TWN,...] [--unbekannt halt|warnen]
         [--datum YYYY-MM-DD] [--utc-versatz 8] [--neuer-kontakt-halt] [--alle] [--json aus.json] [--voll] [--still]
  python3 werkzeuge/annaeherungssprung.py --selbsttest

schwellen.json (Spielleitung; Buchwerte darin gehoeren in den gitignorierten vault/):
  {"ersatz_reichweiten": [{"einheit": "GLOB", "gegen": ["luft"|"see"|"uboot"|"land"], "nm": 20, "quelle": "…"}
                          | {… "keine": true}],                     # Waffe ohne Datensatz / wirkt nicht gegen diese Art
   "treibstoff": [{"einheit": "GLOB", "rest_nm": 136, "text": "…", "quelle": "…"}],
   "planwechsel": [{"a": AUSWAHL, "b": AUSWAHL, "bedingung": "kleiner"|"groesser", "nm": 5, "text": "…"}],
   "stoerer": [{"einheit": "GLOB", "nm": 80}], "termine": [{"zeit": "HHMM", "text": "…", "hart": true,
   "umwelt": {"time_of_day": "DAY"}}], "ki_radius_nm": 80, "landezone_radius_nm": 10, "datum": "YYYY-MM-DD",
   "utc_versatz": 8}
  AUSWAHL: Einheitenkennung oder Glob (»CHN-AIR-J16-*«), »seite=TWN,typ=AIR«, »feld:2320«, {"x": .., "y": ..}.

Rueckgabe: 0 = mindestens ein Zwischenzug (30 min) moeglich · 1 = kein Zwischenzug, taktisch weiter (ruhige taktische
Zuege werden genannt) · 3 = Eingabefehler.

Ablauf am Tisch (Vorschlag): nach jedem gespielten Zug rechnen. Rueckgabe 0 -> der GM beantwortet ZUG-04/ZUG-06 mit
»Zwischenzug« (orders_T<n>.json zugart INTERMEDIATE) und nennt Datei und fruehesten Ausloeser im rechenweg; Rueckgabe 1 ->
taktisch weiter, ruhige taktische Zuege mit run --aktivitaetsfilter phase.

Grenzen (ehrlich)
  * Die Bahnen folgen den stehenden Plaenen. Eine Antwort der Spielleitung, die einen Plan aendert, ohne dass eine
    hier bekannte Schwelle sie ausloest, sieht das Skript nicht: solche Kriterien gehoeren in schwellen.json
    (Planwechsel). Zahlenangaben aus Befehlstexten, die es nicht strukturiert, listet es als Warnung.
  * Waffen ohne Reichweite rechnet es als unbegrenzt (--unbekannt halt), bis schwellen.json einen Ersatzwert nennt.
  * Landziele: Radar- und Waffenreichweiten nur aus _excon.werte; ohne Horizont (sicherer).
  * Weltraum: ausserhalb (Delta V); Satellitenueberfluege gehen als Termine ein.
  * Feuerregeln und Ausloeser A/B/C der Dauerauftraege werden nicht als Schranke gelesen: »kann wirken« heisst
    Waffe in Reichweite und Ziel bekannt, gleich ob der Befehl das Feuer schon freigibt (sichere Seite).
  * Gegenprobe ZI-2031-01 (Staende 04:42, 05:09, 05:39): in der Taiwanstrasse lagen beide Flotten die ganze Zeit in
    gegenseitiger Waffenreichweite mit Kontakt — kein Zwischenzug zulaessig; der Gewinn liegt in Anmarsch-, Rueckzugs-
    und Ozeanlagen.
"""
import argparse
import copy
import fnmatch
import glob
import importlib.util
import json
import math
import os
import re
import sys

KOPF = ("annaeherungssprung.py — Ruhe-Nachweis (nur Spielleitung, gm_only); kein Wurf, keine Aenderung am Spielstand; "
        "Regeln: harpoon5-game-master SKILL.md » 3.1/3.3, references/resolver.md » 5 (H.3b), mech_detektion.analyse")
INF = float("inf")
EPS = 1e-9
ZWISCHENZUG_MIN = 30.0
TAKTISCH_MIN = 3.0
OFFEN_STATUS = {"offen", "laufend", "aktiv", "unterwegs", "wartet", "open", "active", "pending"}
LAUFENDE_LISTEN = ("seekampf_faelle", "luftkaempfe", "luftangriffe", "landtreffer", "ngfs_missionen", "stoerungen",
                   "simulatoren", "minen_transite")
AMPHIBISCH = ("LHD", "LHA", "LPD", "LSD", "LST", "LSM", "LCU", "AK", "AKR", "RORO", "AP")
TRAEGER = ("CV", "CVN", "CVL", "CVH", "LHD", "LHA")
HOEHENSATZ = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:nm|sm|nmi)\b", re.I)
# Ein Abstand ist eine Reaktionsschwelle, wenn davor ein Schwellenwort steht (»naeher als 80 nm«, »innerhalb 80 nm«,
# »bei 40 nm«, »unter 30 nm«); Kraftstoff-, Formations- und Lageangaben (»Restreichweite 336 nm«, »Schenkel 6 nm«,
# »Kiellinie 1 nm«, »liegt 21,8 nm entfernt«) sind keine.
SCHWELLENWORT = re.compile(r"(n(?:ä|ae)her als|innerhalb(?: von)?|unter|weniger als|bei|ab|bis auf|im umkreis(?: von)?|"
                           r"radius(?: von)?|sp(?:ä|ae)testens|binnen|within|closer than|inside|less than)\s*$", re.I)
KEINE_SCHWELLE = re.compile(r"(rest)?reichweite|kraftstoff|treibstoff|plus|nutzbar|fuel|schenkel|kiellinie|entfernt|"
                            r"je feld|raster", re.I)
FELDSATZ = re.compile(r"\bFeld(?:er)?\s+((?:\d{4}(?:\s*(?:,|und|/|bis)\s*)?)+)", re.I)
UHRSATZ = re.compile(r"\b(?:ab|um|bis|zum|gegen|Start)\s+(\d{1,2})[:.]?(\d{2})(?:\s*Uhr)?\b", re.I)
ZUGSATZ = re.compile(r"\bZ(?:ug|\.)\s*(\d{1,3}(?:\s*/\s*\d{1,3})*)", re.I)


# ======================================================================================================================
# Resolver-Module
# ======================================================================================================================

def skripte_finden(pfad=None):
    """Ordner scripts/ des Skills harpoon5-game-master: --skripte, $HPN_SKRIPTE oder Suche unter ~/.claude/skills."""
    kandidaten = [pfad, os.environ.get("HPN_SKRIPTE")]
    kandidaten += sorted(glob.glob(os.path.expanduser("~/.claude/skills/**/harpoon5-game-master/scripts"), recursive=True))
    for k in kandidaten:
        if k and os.path.isfile(os.path.join(k, "mech_detektion.py")):
            return os.path.abspath(k)
    raise SystemExit("harpoon5-game-master/scripts nicht gefunden (--skripte oder HPN_SKRIPTE setzen)")


class Resolver:
    def __init__(self, pfad=None):
        self.pfad = skripte_finden(pfad)
        if self.pfad not in sys.path:
            sys.path.insert(0, self.pfad)
        import h5_dice
        import mech_beschleunigung
        import mech_bewegung
        import mech_detektion
        self.dice, self.MD, self.MB, self.MBe = h5_dice, mech_detektion, mech_bewegung, mech_beschleunigung
        self.TD = mech_detektion.tafel_laden()
        self.TB = mech_bewegung.tafel_laden()
        self.TBe = mech_beschleunigung.tafel()


# ======================================================================================================================
# Hilfen
# ======================================================================================================================

def zahl(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)", str(x))
    return float(m.group(1).replace(",", ".")) if m else None


def obergrenze(x):
    """»3 - 90« -> 90; »8.1 - 64.8« -> 64,8; 37.8 -> 37,8; »--« oder leer -> None."""
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    w = [float(t.replace(",", ".")) for t in re.findall(r"\d+(?:[.,]\d+)?", str(x))]
    return max(w) if w else None


def uhr_min(t):
    """Spielzeit »0557«, »05:57«, »0557:30« -> Minuten seit Mitternacht."""
    s = str(t or "").strip()
    m = re.match(r"^(\d{1,2}):?(\d{2})(?::(\d{2}))?$", s)
    if not m:
        raise ValueError(f"Spielzeit {t!r} unlesbar")
    return int(m.group(1)) * 60 + int(m.group(2)) + (int(m.group(3)) / 60.0 if m.group(3) else 0.0)


def uhr_text(minuten):
    s = int(round(minuten * 60)) % (24 * 3600)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def sonnenzeiten(datum, lat, lon, utc_versatz_h):
    """Buergerliche Daemmerung, Sonnenauf- und -untergang in lokalen Minuten seit Mitternacht (NOAA-Naeherung,
    gemeinfrei: Gleichung der Zeit und Deklination nach Spencer). -> dict oder None (Polartag/-nacht)."""
    import datetime
    d = datetime.date.fromisoformat(str(datum))
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365.0 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                    - 0.040849 * math.sin(2 * g))
    dek = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    phi = math.radians(lat)
    out = {}
    for name, zenit in (("daemmerung_morgen", 96.0), ("aufgang", 90.833)):
        c = math.cos(math.radians(zenit)) / (math.cos(phi) * math.cos(dek)) - math.tan(phi) * math.tan(dek)
        if abs(c) > 1:
            return None
        ha = math.degrees(math.acos(c))
        auf = 720 - 4 * (lon + ha) - eqt + utc_versatz_h * 60
        ab = 720 - 4 * (lon - ha) - eqt + utc_versatz_h * 60
        out[name] = auf % 1440
        out["untergang" if name == "aufgang" else "daemmerung_abend"] = ab % 1440
    return out


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def pos_von(p):
    if not isinstance(p, dict):
        return None
    x, y = zahl(p.get("x")), zahl(p.get("y"))
    return (x, y) if x is not None and y is not None else None


def gross(s):
    return str(s or "").strip().upper()


# ======================================================================================================================
# Seiten, Einheiten, Ziele
# ======================================================================================================================

def seiten_lesen(stand):
    s = [x for x in (stand.get("seiten") or []) if isinstance(x, dict) and x.get("id")]
    if not s:
        s = [{"id": "BLUE", "block": "blue", "art": "mensch"}, {"id": "RED", "block": "red", "art": "mensch"}]
    return s


def seite_der_einheit(u, block, seiten):
    if u.get("seite"):
        return u["seite"]
    for s in seiten:
        if s.get("block") == block:
            return s["id"]
    return block.upper()


def art_der_einheit(u):
    ed = u.get("einheitendaten") or {}
    a = ed.get("art")
    if a in ("schiff", "uboot", "luftfahrzeug"):
        return a
    t = gross(u.get("type"))
    if t in ("AIR", "HELO", "UAV") or u.get("altitude") is not None:
        return "luftfahrzeug"
    if t.startswith("SS") or (u.get("depth") not in (None, "SURFACE", "Surface")):
        return "uboot"
    return "schiff"


def zielart(u, art):
    """Zielarten, gegen die eine Waffe wirken muss: luft / see / uboot / land."""
    if art == "luftfahrzeug":
        return ("luft",)
    if art == "uboot":
        d = str(u.get("depth") or "")
        if d.upper() == "SURFACE":
            return ("see",)
        if d.startswith("Periscope"):
            return ("see", "uboot")
        return ("uboot",)
    return ("see",)


def ausser_funktion(objekt):
    st = gross(objekt.get("status")) + " " + gross((objekt.get("_excon") or {}).get("status"))
    return any(k in st for k in ("AUSSER FUNKTION", "ZERSTOERT", "DESTROYED", "VERSENKT", "SUNK"))


# ======================================================================================================================
# Waffenreichweiten
# ======================================================================================================================

def reichweiten(u, ersatz, art):
    """Groesste Waffenreichweite je Zielart (luft/see/uboot/land) -> ({art: (nm, waffe)}, unbekannt[(art, waffe)])."""
    rw, unbekannt = {}, []

    def setze(z, nm, name):
        if nm is None:
            return
        if nm > rw.get(z, (-1, None))[0]:
            rw[z] = (nm, name)

    hat = {"luft": False, "see": False, "uboot": False, "land": False}
    for k, w in (u.get("weapons") or {}).items():
        if not isinstance(w, dict):
            continue
        rest = w.get("remaining")
        if rest is not None and zahl(rest) is not None and zahl(rest) <= 0:
            continue
        name = w.get("name") or k
        a = str(w.get("art") or "").lower()
        luft = obergrenze(w.get("air_range_nmi")) or obergrenze(w.get("air_range"))
        see = obergrenze(w.get("surface_range_nmi")) or obergrenze(w.get("surface_range"))
        rng = obergrenze(w.get("range"))
        baender = w.get("bands") if isinstance(w.get("bands"), dict) else {}
        gesch = max([obergrenze((b or {}).get("range")) or 0.0 for b in baender.values()] or [0.0]) or None
        if luft:
            setze("luft", luft, name)
            hat["luft"] = True
        if see:
            setze("see", see, name)
            setze("land", see, name)
            hat["see"] = hat["land"] = True
        if gesch:
            setze("see", gesch, name)
            setze("land", gesch, name)
            hat["see"] = hat["land"] = True
        if a == "torpedo" and rng:
            setze("see", rng, name)
            setze("uboot", rng, name)
            hat["see"] = hat["uboot"] = True
        elif a == "asw" and rng:
            setze("uboot", rng, name)
            hat["uboot"] = True
        elif (w.get("damage_sub") is not None or w.get("max_depth") is not None) and rng:
            setze("uboot", rng, name)
            hat["uboot"] = True
        if not (luft or see or gesch or rng):
            if a == "bordkanone":
                unbekannt.append(("luft", name, "bordkanone"))
            else:
                unbekannt.append(("?", name, a or "waffe"))
    # Bordkanone ohne Reichweite: kuerzer als jeder Luft-Luft-Flugkoerper derselben Einheit [S] -> nur ohne Alternative
    unbekannt = [x for x in unbekannt if not (x[2] == "bordkanone" and hat["luft"])]
    # Ladung ohne Waffensatz (z. B. Gleitbomben ohne Datensatz): gilt gegen Land und See als unbekannt
    lad = (u.get("_excon") or {}).get("ladung_entschieden") or {}
    if not u.get("weapons") and lad.get("text") and art == "luftfahrzeug":
        unbekannt.append(("land", lad.get("text"), "ladung ohne Waffensatz"))
        unbekannt.append(("see", lad.get("text"), "ladung ohne Waffensatz"))
    # Ersatzwerte der Spielleitung (schwellen.json » ersatz_reichweiten)
    for e in ersatz:
        if fnmatch.fnmatch(u.get("id", ""), e.get("einheit", "")):
            for z in (e.get("gegen") if isinstance(e.get("gegen"), list) else [e.get("gegen")]):
                if not e.get("keine"):           # »keine«: diese Ladung wirkt gegen z nicht (z. B. Startbahnbombe/See)
                    setze(z, float(e["nm"]), f"{e.get('waffe') or 'Ersatz'} [S] {e.get('quelle', '')}".strip())
                unbekannt = [x for x in unbekannt if x[0] not in (z, "?")]
    return rw, unbekannt


# ======================================================================================================================
# Bahnen
# ======================================================================================================================

class Bahn:
    """Lage einer Einheit ueber die Zeit: Mitte, Unsicherheitsradius, in der Luft/aktiv. t in Minuten ab jetzt."""

    def __init__(self, uid, block, seite, art, u):
        self.id, self.block, self.seite, self.art, self.u = uid, block, seite, art, u
        self.p0 = pos_von(u.get("position_nmi"))
        self.modell = "fest"
        self.k = (u.get("kurs_soll_deg") if u.get("kurs_soll_deg") is not None else u.get("course_deg")) or 0.0
        v = u.get("fahrt_soll_kts") if u.get("fahrt_soll_kts") is not None else u.get("speed_kts")
        self.v = float(zahl(v) or 0.0)
        self.vmax = float(zahl(u.get("speed_max_kts")) or self.v)
        self.plan = None
        self.leiter, self.versatz = None, (0.0, 0.0)
        self.ereignisse = []           # (t, art, text) — Ankunft, Landung
        self.aktiv_bis = INF            # danach gelandet (nicht mehr in der Luft)
        self.boden = False
        self.r_orbit = 0.0
        self.unsicher_v = 0.0
        self.t_ankunft = None
        self.basis_nach_landung = None
        self.annahmen = []

    def lage(self, t, B=None):
        """-> (x, y, unsicherheit_nm, aktiv)."""
        if self.p0 is None:
            return None
        if self.modell == "sicher":
            return self.p0[0], self.p0[1], self.vmax * t / 60.0, True
        if self.modell in ("boden", "folgt"):
            if self.leiter and B and self.leiter in B:
                L = B[self.leiter].lage(t, B)
                if L:
                    return L[0] + self.versatz[0], L[1] + self.versatz[1], L[2], self.modell == "folgt"
            return self.p0[0], self.p0[1], 0.0, self.modell == "folgt"
        if self.modell == "fest":
            return self.p0[0], self.p0[1], 0.0, True
        if self.modell == "linear":
            s = self.v * t / 60.0
            return (self.p0[0] + s * math.sin(math.radians(self.k)), self.p0[1] + s * math.cos(math.radians(self.k)),
                    0.0, True)
        if self.modell == "unsicher":
            return self.p0[0], self.p0[1], self.unsicher_v * t / 60.0, True
        if self.modell == "plan":
            z, v, nach = self.plan
            ta = self.t_ankunft
            if t < ta:
                f = t / ta if ta > 0 else 1.0
                return self.p0[0] + (z[0] - self.p0[0]) * f, self.p0[1] + (z[1] - self.p0[1]) * f, 0.0, True
            if nach == "landen":
                if self.basis_nach_landung and B and self.basis_nach_landung in B:
                    L = B[self.basis_nach_landung].lage(t, B)
                    if L:
                        return L[0], L[1], L[2], False
                return z[0], z[1], 0.0, False
            if nach == "begleiten":
                return z[0], z[1], self.r_orbit + v * (t - ta) / 60.0, True
            return z[0], z[1], self.r_orbit, True
        return self.p0[0], self.p0[1], 0.0, True


def bahnen_bauen(stand, seiten, reaktiv, modus):
    B, warn = {}, []
    schiffe = []
    for block in ("blue", "red"):
        for u in (stand.get(block) or {}).get("units") or []:
            if not isinstance(u, dict) or not u.get("id"):
                continue
            if gross(u.get("status")) in ("SUNK", "DESTROYED", "VERSENKT", "ZERSTOERT", "CRASHED", "ABGESTUERZT"):
                continue
            art = art_der_einheit(u)
            b = Bahn(u["id"], block, seite_der_einheit(u, block, seiten), art, u)
            if b.p0 is None:
                warn.append(f"{u['id']}: position_nmi fehlt — ohne Bahn, kein Sprung moeglich")
            B[u["id"]] = b
            if art != "luftfahrzeug":
                schiffe.append(b)
    for b in B.values():
        u, ex = b.u, (b.u.get("_excon") or {})
        if modus == "sicher":
            b.modell = "sicher"
            continue
        plan = ex.get("plan") if isinstance(ex.get("plan"), dict) else None
        if ex.get("am_boden"):
            b.modell, b.boden = "boden", True
            naechst = min((s for s in schiffe if s.block == b.block and s.p0 and b.p0 and dist(s.p0, b.p0) <= 1.0),
                          key=lambda s: dist(s.p0, b.p0), default=None)
            if naechst:
                b.leiter, b.versatz = naechst.id, (b.p0[0] - naechst.p0[0], b.p0[1] - naechst.p0[1])
            continue
        if ex.get("ziel_folgt"):
            naechst = min((s for s in schiffe if s.block == b.block and s.id != b.id and s.p0 and b.p0
                           and dist(s.p0, b.p0) <= 15.0), key=lambda s: dist(s.p0, b.p0), default=None)
            if naechst:
                b.modell, b.leiter = "folgt", naechst.id
                b.versatz = (b.p0[0] - naechst.p0[0], b.p0[1] - naechst.p0[1])
                b.annahmen.append(f"folgt {naechst.id} mit festem Versatz (ziel_folgt {ex.get('ziel_folgt')!r})")
                continue
        if plan and pos_von(plan.get("ziel_nmi")) and zahl(plan.get("v_kts")) is not None:
            z, v = pos_von(plan["ziel_nmi"]), float(zahl(plan["v_kts"]))
            nach = str(plan.get("nach_ziel") or "halten")
            d0 = dist(b.p0, z) if b.p0 else 0.0
            b.modell, b.plan = "plan", (z, v, nach)
            b.t_ankunft = 0.0 if (ex.get("am_ziel") or d0 < 0.05) else (d0 / v * 60.0 if v > 0 else INF)
            if b.art == "luftfahrzeug" and nach in ("halten", "begleiten"):
                b.r_orbit = (v or b.v) * (TAKTISCH_MIN / 60.0) / (2 * math.pi)        # eine 3-Minuten-Schleife [S]
            if nach == "landen":
                b.aktiv_bis = b.t_ankunft
                naechst = min((s for s in schiffe if s.block == b.block and s.p0 and dist(s.p0, z) <= 5.0),
                              key=lambda s: dist(s.p0, z), default=None)
                b.basis_nach_landung = naechst.id if naechst else None
            if b.t_ankunft < INF and b.t_ankunft > 0:
                b.ereignisse.append((b.t_ankunft, "landung" if nach == "landen" else "ankunft",
                                     f"{b.id}: {'Landung' if nach == 'landen' else 'Ankunft am Planziel'} "
                                     f"({nach}; {plan.get('text') or ''})".strip()))
            continue
        if b.seite in reaktiv and b.art != "luftfahrzeug" and b.v > 0:
            b.modell, b.unsicher_v = "unsicher", b.v
            b.annahmen.append(f"reaktive Seite ohne Plan: Kreis mit {b.v:g} kn (Schenkel/Lauer nicht vorhersagbar)")
            continue
        b.modell = "linear" if b.v > 0 else "fest"
    return B, warn


# ======================================================================================================================
# Zeitachse und Abstandsrechnung
# ======================================================================================================================

class Achse:
    """Zeitachse: Stuetzstellen fuer Landpruefung und Bericht; die Ausloeser selbst sucht abtasten() adaptiv."""

    def __init__(self, horizont, schritt):
        n = max(1, int(math.ceil(horizont / schritt - EPS)))
        self.t = [min(horizont, i * schritt) for i in range(n + 1)]


def abtasten(f, t_ab, t_bis, L, mindest=0.02, tol=0.005):
    """Fruehester Zeitpunkt t in [t_ab, t_bis] mit f(t) <= 0.

    f ist ein Abstand in nm (positiv = noch nicht erreicht) und aendert sich hoechstens mit L nm je Minute
    (Lipschitz-Schranke aus der hoechsten Fahrt im Spiel). Ist f(t) = v > 0, kann f fruehestens bei t + v/L null
    werden: so weit wird gesprungen (mindestens `mindest` Minuten). f = INF heisst »nie mehr« (z. B. gelandet).
    Gefunden wird der Uebergang zwischen letztem positivem und erstem nicht positivem Wert, dann Bisektion bis `tol`.
    Ein Eintauchen kuerzer als `mindest` und flacher als L·mindest nm kann entgehen (Toleranz, im Bericht genannt)."""
    t, vorher = t_ab, None
    while t <= t_bis + EPS:
        v = f(t)
        if v == INF:
            return None
        if v <= 0:
            if vorher is None:
                return t
            lo, hi = vorher, t
            while hi - lo > tol:
                m = (lo + hi) / 2
                if f(m) <= 0:
                    hi = m
                else:
                    lo = m
            return hi
        vorher = t
        if t >= t_bis - EPS:
            return None
        t = min(t_bis, t + max(mindest, v / L))
    return None


# ======================================================================================================================
# Kern
# ======================================================================================================================

class Nachweis:
    def __init__(self, R, stand, args, gamestate_pfad=None):
        self.R, self.stand, self.a = R, stand, args
        self.pfad = gamestate_pfad
        self.jetzt = uhr_min(stand.get("game_time"))
        self.zug_naechst = int(stand.get("turn_number") or 0) + 1
        self.seiten = seiten_lesen(stand)
        self.seite_block = {s["id"]: s.get("block") for s in self.seiten}
        if args.reaktiv is not None:
            self.reaktiv = {x.strip() for x in args.reaktiv.split(",") if x.strip()}
        else:
            self.reaktiv = {s["id"] for s in self.seiten if s.get("art") == "ki"}
        self.horizont = float(args.horizont)
        if args.bis_zeit:
            h = uhr_min(args.bis_zeit) - self.jetzt
            if h < 0:
                h += 24 * 60
            self.horizont = min(self.horizont, h)
        self.cfg = {}
        if args.schwellen:
            with open(args.schwellen, encoding="utf-8") as f:
                self.cfg = json.load(f)
        self.hart, self.weich, self.warn, self.annahmen = [], [], [], []
        self.B, w = bahnen_bauen(stand, self.seiten, self.reaktiv, args.modus)
        self.warn += w
        self.achse = Achse(max(self.horizont, args.schritt), args.schritt)
        self.landmodul = None
        if args.landmodul:
            spec = importlib.util.spec_from_file_location("landmodul", args.landmodul)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            self.landmodul = m
        self.kenntnis = {}          # (block, ziel) -> (Zeitpunkt der Kenntnis, wie): Kontakt 0, sonst moegliche Ortung
        self.ortung_paare = {}      # (beobachter, ziel) -> (t, wie, block des Beobachters)
        self.termine_umwelt = []
        vfast = 0.0
        for b in self.B.values():
            pv = b.plan[1] if b.plan else 0.0
            vfast = max(vfast, b.vmax, b.v, b.unsicher_v, pv)
        self.vfast = vfast
        self.L = (2 * vfast + float(args.puffer)) / 60.0 + 1e-6      # nm je Minute (Lipschitz-Schranke)

    # ------------------------------------------------------------------ Hilfen
    def ereignis(self, hart, t, kat, text, **mehr):
        e = {"t_min": round(t, 3), "zeit": uhr_text(self.jetzt + t), "kategorie": kat, "text": text}
        e.update({k: v for k, v in mehr.items() if v is not None})
        liste = self.hart if hart else self.weich
        if not any(x["t_min"] == e["t_min"] and x["text"] == text for x in liste):
            liste.append(e)

    def puffer(self, t):
        return float(self.a.puffer) * t / 60.0

    def _abtasten(self, f, t_ab=0.0, L=None):
        return abtasten(f, max(0.0, t_ab), self.horizont, L or self.L)

    def _lage(self, b, t):
        """Lage einer Bahn; None/INF-tauglich: (x, y, unsicherheit, aktiv) oder None."""
        return b.lage(t, self.B)

    def _paar_f(self, a, b, r):
        """Abstandsfunktion zweier Bahnen gegen Reichweite r (INF, sobald eine nicht mehr aktiv ist)."""
        def f(t):
            La, Lb = self._lage(a, t), self._lage(b, t)
            if La is None or Lb is None or not La[3] or not Lb[3]:
                return INF
            return dist(La, Lb) - La[2] - Lb[2] - self.puffer(t) - r
        return f

    def _punkt_f(self, b, p, r):
        def f(t):
            L = self._lage(b, t)
            if L is None or not L[3]:
                return INF
            return dist(L, p) - L[2] - self.puffer(t) - r
        return f

    # ------------------------------------------------------------------ A laufende Lage
    def laufende_lage(self):
        st, mp = self.stand, self.stand.get("master_plot") or {}
        for k in ("missiles_in_flight", "torpedoes_in_flight"):
            for o in mp.get(k) or []:
                if isinstance(o, dict) and o.get("flugstatus") in (None, "unterwegs"):
                    self.ereignis(True, 0.0, "A laufend", f"{k}: {o.get('id')} im Flug", regel="SKILL.md » 3.2 Nr. 2")
        for k in LAUFENDE_LISTEN:
            for o in mp.get(k) or []:
                if not isinstance(o, dict):
                    continue
                s = str(o.get("status") or "").lower()
                if s in OFFEN_STATUS or o.get("offen") is True:
                    self.ereignis(True, 0.0, "A laufend", f"master_plot.{k}: {o.get('id')} Status {o.get('status')!r}",
                                  regel="references/resolver.md » 5 (laufende Vorgaenge)")
        for o in mp.get("platzierungen") or []:
            if isinstance(o, dict) and o.get("offen") is True:
                self.ereignis(True, 0.0, "A laufend", f"Platzierung {o.get('id')} offen")
        if mp.get("chaff_clouds"):
            self.ereignis(True, 0.0, "A laufend", f"Dueppelwolken in der Luft: {len(mp['chaff_clouds'])}",
                          regel="references/strike-ew-mines.md » 7. Chaff (faellt ein Band je 3 taktische Zuege)")
        for b in self.B.values():
            ff = b.u.get("fire_flooding")
            if ff:
                self.ereignis(True, 0.0, "A laufend", f"{b.id}: Feuer/Wassereinbruch {ff} — Schadenskontrolle je Zug",
                              regel="SKILL.md » 3.2 Nr. 6 Resolution Phase")
        for block in ("blue", "red"):
            for a in (st.get(block) or {}).get("anforderungen") or []:
                if isinstance(a, dict) and a.get("status") == "offen":
                    self.ereignis(True, 0.0, "A laufend", f"Anforderung {a.get('id')} offen ({block})")
        for m in mp.get("anforderungen_ke01") or []:
            if isinstance(m, dict) and m.get("entscheid") == "genehmigt" and m.get("eintritt_zug") is None:
                self.ereignis(True, 0.0, "A laufend", f"Anforderung {m.get('id')} genehmigt, Eintritt offen")
        if self.pfad:
            lp = os.path.join(os.path.dirname(os.path.abspath(self.pfad)), "work", f"lauf_T{self.zug_naechst}.json")
            if os.path.exists(lp):
                try:
                    s = json.load(open(lp, encoding="utf-8")).get("status")
                except (OSError, ValueError):
                    s = "unlesbar"
                if s != "gebucht":
                    self.ereignis(True, 0.0, "A laufend", f"Resolver-Lauf Zug {self.zug_naechst} offen (Status {s!r})")

    # ------------------------------------------------------------------ B Ortung
    def _umwelt_zu(self, t):
        env = dict(self.stand.get("environment") or {})
        for tr in self.termine_umwelt:
            if tr[0] <= t + EPS:
                env.update(tr[1])
        return env

    def paar_ortet(self, b, z, t):
        """Kann b das Ziel z zur Zeit t orten (ein Fall der Detektionsphase des Resolvers)? -> [(Kennung, Sensor)].
        Unsicherheit und Puffer ruecken z auf b zu (sichere Seite)."""
        Lb, Lz = self._lage(b, t), self._lage(z, t)
        if not Lb or not Lz or not Lb[3] or not Lz[3]:
            return []
        st = {"environment": self._umwelt_zu(t), "turn_type": self.stand.get("turn_type"),
              "blue": {"units": [], "contacts": (self.stand.get("blue") or {}).get("contacts") or []},
              "red": {"units": [], "contacts": (self.stand.get("red") or {}).get("contacts") or []},
              "master_plot": {"missiles_in_flight": [], "torpedoes_in_flight": [], "sonobuoy_fields": []}}
        d = dist(Lb, Lz)
        ru = Lb[2] + Lz[2] + self.puffer(t)
        f = max(0.0, d - ru) / d if d > 0 else 0.0
        pz = (Lb[0] + (Lz[0] - Lb[0]) * f, Lb[1] + (Lz[1] - Lb[1]) * f)
        for bahn, p in ((b, (Lb[0], Lb[1])), (z, pz)):
            u = dict(bahn.u)
            u["position_nmi"] = {"x": p[0], "y": p[1]}
            st[bahn.block]["units"].append(u)
        A = self.R.MD.analyse(st, self.zug_naechst, "TACTICAL", self.R.TD, vorfilter=False)
        return [(k, fa.get("sensor") or fa.get("typ")) for k, fl in A["faelle"].items() for fa in fl
                if fa.get("beob") == b.id and fa.get("ziel") == z.id]

    def ortung(self):
        """Fruehester moeglicher Ortungszeitpunkt je Paar (Lesart ortung: der frueheste haelt) und Kenntnis je
        (Block, Ziel) fuer die Wirkung. Grobe Grenze je Beobachter: _beob_reichweite des Resolvers (Vorfilter, gleich
        der Vollpaarung); fein: analyse() auf einem Zwei-Einheiten-Stand."""
        MD, T = self.R.MD, self.R.TD
        env = MD.umwelt(self.stand)
        E = {uid: MD.einheit_lesen(T, b.block, b.u) for uid, b in self.B.items() if b.p0 is not None}
        es_max = MD.groesste_es_reichweite(T, list(E.values()))
        ht = [MD.ziel_hoehe(T, e)[1] for e in E.values()]
        ht_max = None if any(h is None or h == MD.INF for h in ht) else max(ht + [0.0])
        rmax = {uid: MD._beob_reichweite(T, e, env, es_max, ht_max) for uid, e in E.items()}
        alarm = set()
        for block in ("blue", "red"):
            for c in (self.stand.get(block) or {}).get("contacts") or []:
                if isinstance(c, dict) and c.get("gm_ref"):
                    self.kenntnis[(block, c["gm_ref"])] = (0.0, f"Kontakt {c.get('kontakt')}")
                    for o in c.get("erfasst_von") or []:
                        alarm.add((o, c["gm_ref"]))
        kandidaten = []
        aktive = [b for b in self.B.values() if b.p0 is not None]
        for b in aktive:
            for z in aktive:
                if z.block == b.block:
                    continue
                r = rmax.get(b.id)
                if (b.id, z.id) in alarm and (E[b.id]["sensors"].get("sonars")) and z.art in ("schiff", "uboot"):
                    r = None                     # alarmierter Bediener: Sonar in jeder Entfernung (OF-HPN-71)
                if r is None:
                    t_in = 0.0 if self._lage(b, 0)[3] and self._lage(z, 0)[3] else None
                else:
                    t_in = self._abtasten(self._paar_f(b, z, r))
                if t_in is not None:
                    kandidaten.append((t_in, b, z, r))
        kandidaten.sort(key=lambda k: (k[0], k[1].id, k[2].id))
        bestes = INF
        for t_in, b, z, r in kandidaten:
            if self.a.lesart == "ortung" and not self.a.alle and t_in > bestes:
                break
            kz = self.kenntnis.get((b.block, z.id))
            if self.a.lesart == "wirkung" and kz and kz[0] <= t_in and not self.a.alle:
                continue
            treffer = self._erste_ortung(b, z, t_in, r)
            if treffer is None:
                continue
            t, wie = treffer
            self.ortung_paare[(b.id, z.id)] = (t, wie, b.block)
            bestes = min(bestes, t)
            if t < (kz or (INF,))[0]:
                self.kenntnis[(b.block, z.id)] = (t, f"Ortung durch {b.id} ({wie})")
        # Landradare (Landziele mit sendendem Radar, Reichweite aus _excon.werte.radar.range; ohne Horizont)
        fmax = max(v for k2, v in T["es"]["faktor"].items() if k2 != "quelle") + T["es"]["ss_t"]["spanne"][1]
        for lz in (self.stand.get("master_plot") or {}).get("landziele") or []:
            p = pos_von(lz.get("position_nmi"))
            ex = lz.get("_excon") or {}
            radar = (ex.get("werte") or {}).get("radar") or {}
            rr = zahl(radar.get("range")) if isinstance(radar, dict) else None
            if not p or ausser_funktion(lz) or not lz.get("radar_on") or not rr:
                continue
            blk = str(lz.get("side") or "").lower()
            for z in aktive:
                if z.block == blk:
                    continue
                t = self._abtasten(self._punkt_f(z, p, rr))
                if t is not None:
                    self.ortung_paare[(lz["id"], z.id)] = (t, f"Landradar {radar.get('name')} {rr:g} nm", blk)
                    if t < self.kenntnis.get((blk, z.id), (INF,))[0]:
                        self.kenntnis[(blk, z.id)] = (t, f"Landradar {lz['id']}")
                es = (z.u.get("sensors") or {}).get("es") or {}
                if es and es.get("gen") not in (None, "--", "", 0):
                    t2 = self._abtasten(self._punkt_f(z, p, rr * fmax))
                    if t2 is not None:
                        self.ortung_paare[(z.id, lz["id"])] = (t2, f"ES auf Landsender {radar.get('name')} "
                                                                    f"({rr:g} nm × {fmax:g})", z.block)
        # Bojenfelder (Sonar der Bojen; Reichweite: Feldradius + groesste Pfadreichweite, sichere Seite)
        for f in (self.stand.get("master_plot") or {}).get("sonobuoy_fields") or []:
            p = pos_von((f or {}).get("position_nmi"))
            if not p:
                continue
            blk = str(f.get("side") or self.seite_block.get(f.get("seite"), "")).lower()
            r = (zahl(f.get("radius_nmi")) or 0.0) + MD.pfad_reichweite_max(T)
            for z in aktive:
                if z.block != blk and z.art in ("schiff", "uboot"):
                    t = self._abtasten(self._punkt_f(z, p, r))
                    if t is not None:
                        self.ortung_paare[(f.get("id"), z.id)] = (t, "Bojenfeld", blk)
                        if t < self.kenntnis.get((blk, z.id), (INF,))[0]:
                            self.kenntnis[(blk, z.id)] = (t, f"Bojenfeld {f.get('id')}")

    def _erste_ortung(self, b, z, t_in, r):
        """Ab t_in (grobe Grenze erreicht) die erste Zeit mit Ortungsfall; Pruefung je Stuetzschritt, dann Bisektion
        (Annahme: die Chance waechst mit sinkendem Abstand; Konvergenzzonen liegen an der groben Grenze)."""
        grob = self._paar_f(b, z, INF if r is None else r)
        t, vorher = t_in, None
        while t <= self.horizont + EPS:
            if r is not None and grob(t) > 0:
                if grob(t) == INF:
                    return None
                n = self._abtasten(grob, t)
                if n is None:
                    return None
                t, vorher = n, None
                continue
            tr = self.paar_ortet(b, z, t)
            if tr:
                if vorher is not None:
                    lo, hi = vorher, t
                    while hi - lo > 0.01:
                        m = (lo + hi) / 2
                        if self.paar_ortet(b, z, m):
                            hi = m
                        else:
                            lo = m
                    t, tr = hi, self.paar_ortet(b, z, hi) or tr
                return t, ", ".join(sorted({f"{k} {s}" for k, s in tr}))
            if r is None:
                return None
            vorher = t
            if t >= self.horizont - EPS:
                return None
            t = min(self.horizont, t + float(self.a.schritt))
        return None

    # ------------------------------------------------------------------ C Wirkung
    def _pool_reichweiten(self, pid, seite, ersatz):
        prw = {}
        for block in ("blue", "red"):
            for u in (self.stand.get(block) or {}).get("units") or []:
                if (u.get("_excon") or {}).get("gruppe_von") != pid:
                    continue
                r2, _ = reichweiten(u, ersatz, art_der_einheit(u))
                for za, v in r2.items():
                    if v[0] > prw.get(za, (-1,))[0]:
                        prw[za] = (v[0], f"{v[1]} (Bewaffnung wie {u['id']})")
        for e in ersatz:
            if fnmatch.fnmatch(pid or "", e.get("einheit", "")):
                for z in (e.get("gegen") if isinstance(e.get("gegen"), list) else [e.get("gegen")]):
                    prw[z] = (float(e["nm"]), f"{e.get('waffe') or 'Ersatz'} [S] {e.get('quelle', '')}".strip())
        return prw

    def wirkung(self):
        ersatz = self.cfg.get("ersatz_reichweiten") or []
        mp = self.stand.get("master_plot") or {}
        schuetzen = []        # (id, block, seite, bahn|None, fester Punkt|None, {zielart: (nm, waffe)}, alarm_min|None, vmax)
        for b in self.B.values():
            if b.p0 is None:
                continue
            rw, unb = reichweiten(b.u, ersatz, b.art)
            for (za, name, grund) in unb:
                self._unbekannt(b.id, za, name, grund)
                if self.a.unbekannt == "halt":
                    for z in (["luft", "see", "uboot", "land"] if za == "?" else [za]):
                        rw[z] = (INF, f"{name} ({grund}, Reichweite unbekannt)")
            if not rw:
                continue
            if b.boden:
                if b.seite not in self.reaktiv:
                    continue                          # Spielerseite: Start nur auf Befehl
                schuetzen.append((b.id, b.block, b.seite, b, None, rw, 0.0, b.vmax))
            else:
                schuetzen.append((b.id, b.block, b.seite, b, None, rw, None, b.vmax))
        for lz in mp.get("landziele") or []:
            p = pos_von(lz.get("position_nmi"))
            if not p:
                continue
            ex = lz.get("_excon") or {}
            w = ex.get("werte") or {}
            typ = gross(ex.get("type"))
            blk = str(lz.get("side") or "").lower()
            if not ausser_funktion(lz):
                rw = {}
                for k_, za in (("reichweite_luft_nmi", "luft"), ("reichweite_see_nmi", "see"),
                               ("reichweite_land_nmi", "land")):
                    if zahl(w.get(k_)):
                        rw[za] = (zahl(w[k_]), f"{lz['id']} {k_}")
                for e in ersatz:
                    if fnmatch.fnmatch(lz["id"], e.get("einheit", "")):
                        for z in (e.get("gegen") if isinstance(e.get("gegen"), list) else [e.get("gegen")]):
                            rw[z] = (float(e["nm"]), f"{e.get('waffe') or 'Ersatz'} [S] {e.get('quelle', '')}".strip())
                radar = w.get("radar") if isinstance(w.get("radar"), dict) else {}
                if "SAM" in typ and "luft" not in rw and zahl(radar.get("range")):
                    r = zahl(radar.get("range"))
                    rw["luft"] = (r, f"{lz['id']} Flugabwehr (Reichweite = Erfassungsradar, _excon.werte) [S]")
                    self.annahmen.append(f"{lz['id']}: Flugabwehr-Reichweite = Radarreichweite {r:g} nm [S]")
                if "SSM" in typ and "see" not in rw:
                    self._unbekannt(lz["id"], "see", ex.get("klasse_real") or typ, "Kuestenbatterie ohne Reichweite")
                    if self.a.unbekannt == "halt":
                        rw["see"] = (INF, f"{lz['id']} Kuestenbatterie (Reichweite unbekannt)")
                if rw:
                    schuetzen.append((lz["id"], blk, lz.get("seite"), None, p, rw, None, 0.0))
            for pool in lz.get("luftfahrzeuge") or []:
                if lz.get("seite") not in self.reaktiv or not int(zahl(pool.get("am_boden")) or 0):
                    continue
                pid = pool.get("pool")
                prw = self._pool_reichweiten(pid, lz.get("seite"), ersatz)
                werte = ((pool.get("_excon") or {}).get("werte") or {})
                sp = [zahl(x) for row in (werte.get("speeds") or {}).values() if isinstance(row, dict)
                      for x in row.values()]
                vmax = max([x for x in sp if x] or [0.0])
                if not prw:
                    self._unbekannt(pid, "?", pool.get("typ"), "Bewaffnung am Boden unbekannt")
                    if self.a.unbekannt == "halt":
                        prw = {z: (INF, f"{pid} am Boden (Bewaffnung unbekannt)") for z in ("luft", "see", "land")}
                if not vmax:
                    self.warn.append(f"{pid}: Hoechstfahrt am Boden unbekannt — als 0 kn gerechnet (nur Platzradius)")
                al = zahl((pool.get("alarmstart") or {}).get("alarm_min")) or 0.0
                if prw:
                    schuetzen.append((pid, blk, lz.get("seite"), None, p, prw, al, vmax))
        self.schuetzen = schuetzen
        L = (2 * max([self.vfast] + [s[7] for s in schuetzen]) + float(self.a.puffer)) / 60.0 + 1e-6
        ziele = [(b.id, b.block, b, None, zielart(b.u, b.art)) for b in self.B.values() if b.p0 is not None]
        for lz in mp.get("landziele") or []:
            p = pos_von(lz.get("position_nmi"))
            if p:
                ziele.append((lz["id"], str(lz.get("side") or "").lower(), None, p, ("land",)))
        for (sid, sblk, sseite, sb, sp, rw, alarm_min, vmax) in schuetzen:
            for (zid, zblk, zb, zp, zarten) in ziele:
                if zblk == sblk:
                    continue
                for za in zarten:
                    if za not in rw:
                        continue
                    R, waffe = rw[za]
                    t = self._wirkung_paar(sid, sblk, sseite, sb, sp, zid, zb, zp, R, alarm_min, vmax, L)
                    if t is not None:
                        self.ereignis(True, t[0], "C Wirkung",
                                      f"{sid} kann {zid} wirken ({za}: {waffe}, "
                                      f"{'unbegrenzt' if R == INF else f'{R:g} nm'}); {t[1]}",
                                      schuetze=sid, ziel=zid, reichweite_nm=None if R == INF else R)
                        break

    def _wirkung_paar(self, sid, sblk, sseite, sb, sp, zid, zb, zp, R, alarm_min, vmax, L):
        if zb is None:
            tk, wie = 0.0, "ortsfestes Landziel (Lage bekannt)"
        else:
            k = self.kenntnis.get((sblk, zid))
            if not k:
                return None
            tk, wie = k
        reaktiv = sseite in self.reaktiv and self.a.lesart == "wirkung"
        am_boden = alarm_min is not None                    # Pool oder gelandete Gruppe: Start erst nach Alarm
        if am_boden and not reaktiv:
            return None
        t_start = tk + (alarm_min or 0.0)

        def lz(t):
            return (zp[0], zp[1], 0.0, True) if zb is None else self._lage(zb, t)

        def ls(t):
            return (sp[0], sp[1], 0.0, True) if sb is None else self._lage(sb, t)

        def f(t):
            Lz = lz(t)
            if Lz is None or not Lz[3]:
                return INF
            if reaktiv and t >= t_start - EPS:
                P = ls(tk)
                if P is None:
                    return INF
                if R == INF:
                    return -1.0
                reich = vmax * (t - t_start) / 60.0
                return dist(P, Lz) - P[2] - Lz[2] - reich - self.puffer(t) - R
            if am_boden:
                return max(t_start - t, 0.0) * L + EPS        # vor dem Start keine Wirkung; Sprung bis t_start
            Ls = ls(t)
            if Ls is None or not Ls[3]:
                return INF
            if R == INF:
                return -1.0
            return dist(Ls, Lz) - Ls[2] - Lz[2] - self.puffer(t) - R
        t = abtasten(f, tk, self.horizont, L)
        if t is None:
            return None
        return t, f"Kenntnis ab {uhr_text(self.jetzt + tk)} ({wie})" + (
            f"; reaktiv: {vmax:g} kn ab {uhr_text(self.jetzt + t_start)}" if reaktiv else "")

    def _unbekannt(self, uid, za, name, grund):
        self.warn.append(f"{uid}: Reichweite fehlt ({grund}: {name}) gegen {za} — "
                         + ("gerechnet als unbegrenzt (--unbekannt halt)" if self.a.unbekannt == "halt"
                            else "nicht gerechnet (--unbekannt warnen)") + "; Ersatzwert in schwellen.json eintragen")

    # ------------------------------------------------------------------ D Stoerer
    def stoerer(self):
        liste = list(self.cfg.get("stoerer") or [])
        for b in self.B.values():
            lad = str(((b.u.get("_excon") or {}).get("ladung_entschieden") or {}).get("text") or "")
            if re.search(r"escort jammer|begleitst|abstandsst|stand-?off jam|KG-800", lad, re.I):
                liste.append({"einheit": b.id, "nm": None, "quelle": f"Ladung »{lad}«"})
        for e in liste:
            for b in [x for x in self.B.values() if fnmatch.fnmatch(x.id, e.get("einheit", ""))]:
                beste = None
                for o in self.B.values():
                    if o.block == b.block or not o.u.get("radar_on"):
                        continue
                    rmax = max([zahl(v) or 0.0 for r in ((o.u.get("sensors") or {}).get("radars") or [])
                                for v in (r.get("range_nmi") or {}).values()] or [0.0])
                    R = zahl(e.get("nm")) or rmax
                    if not R:
                        continue
                    t = self._abtasten(self._paar_f(b, o, R))
                    if t is not None and (beste is None or t < beste[0]):
                        beste = (t, o, R)
                if beste:
                    self.ereignis(True, beste[0], "D Stoerreichweite", f"Stoerer {b.id} im Bereich des Radars von "
                                  f"{beste[1].id} ({beste[2]:g} nm; {e.get('quelle', '')})", schuetze=b.id,
                                  ziel=beste[1].id)

    # ------------------------------------------------------------------ E Dauerauftraege und Planwechsel
    def texte(self):
        """[(quelle, zeile, seite)]: Dauerauftraege im Stand und Befehlsdateien (--befehle [SEITE=]pfad)."""
        out = []
        for block in ("blue", "red"):
            so = (self.stand.get(block) or {}).get("standing_orders") or {}
            if isinstance(so, dict):
                for seite, e in so.items():
                    for z in (e or {}).get("zeilen") or []:
                        out.append((f"{block}.standing_orders.{seite}", str(z), seite))
        for arg in self.a.befehle or []:
            seite, pfad = (arg.split("=", 1) if "=" in arg and not os.path.exists(arg) else (None, arg))
            try:
                d = json.load(open(pfad, encoding="utf-8"))
            except (OSError, ValueError) as x:
                self.warn.append(f"--befehle {pfad}: unlesbar ({x})")
                continue
            for z in _strings(d):
                out.append((os.path.basename(pfad), z, seite))
        return out

    def dauerauftraege(self):
        texte = self.texte()
        werte, felder, uhren, zuege = [], set(), [], []
        for q, z, seite in texte:
            reakt = seite in self.reaktiv
            for m in HOEHENSATZ.finditer(z):
                vor = z[max(0, m.start() - 40): m.start()]
                schwelle = bool(SCHWELLENWORT.search(vor[-22:])) and not KEINE_SCHWELLE.search(vor)
                werte.append((float(m.group(1).replace(",", ".")), q, z[max(0, m.start() - 50): m.end() + 30],
                              reakt and schwelle, schwelle))
            if reakt:
                for m in FELDSATZ.finditer(z):
                    for f in re.findall(r"\d{4}", m.group(1)):
                        felder.add(f)
            for m in UHRSATZ.finditer(z):
                h, mi = int(m.group(1)), int(m.group(2))
                if h < 24 and mi < 60:
                    uhren.append((h * 60 + mi, q, z[max(0, m.start() - 40): m.end() + 30]))
            segmente = re.findall(r"\bZUG\s+(\d{1,3})\s*:\s*(.*?)(?=\s*\|\s*ZUG\s+\d|$)", z, re.I)
            if len(segmente) >= 1 and re.match(r"\s*SYNCH", z, re.I):
                # SYNCH-Zeile: ein Termin nur, wo sich der Befehl gegenueber dem Vorzug aendert
                vorher = None
                for n, text in sorted(((int(a), b.strip()) for a, b in segmente)):
                    if vorher is not None and text != vorher and n >= self.zug_naechst:
                        zuege.append((n, q, f"{z.split('|')[0].strip()} | ZUG {n}: {text[:60]}"))
                    vorher = text
                continue
            for m in ZUGSATZ.finditer(z):
                for n in re.findall(r"\d+", m.group(1)):
                    zuege.append((int(n), q, z[max(0, m.start() - 40): m.end() + 30]))
        self.textschwellen = {"abstaende_nm": sorted({w[0] for w in werte}),
                              "schwellen_reaktiv_nm": sorted({w[0] for w in werte if w[3]}),
                              "keine_schwelle_nm": sorted({w[0] for w in werte if not w[4]}),
                              "felder_reaktiv": sorted(felder), "uhrzeiten": sorted({uhr_text(u[0])[:5] for u in uhren}),
                              "zuege": sorted({x[0] for x in zuege})}
        radius = self.cfg.get("ki_radius_nm")
        rw = [w[0] for w in werte if w[3]]
        if radius is None and rw:
            radius = max(rw)
        if radius and self.reaktiv:
            self.annahmen.append(f"Reaktionsradius der Dauerauftraege {radius:g} nm ("
                                 + ("schwellen.json » ki_radius_nm" if self.cfg.get("ki_radius_nm") is not None
                                    else "groesster Abstand in den Texten reaktiver Seiten") + ")")
            ref_p = [(pos_von(lz["position_nmi"]), lz["id"]) for lz in
                     (self.stand.get("master_plot") or {}).get("landziele") or []
                     if lz.get("seite") in self.reaktiv and pos_von(lz.get("position_nmi"))]
            ref_p += [(p, "Kueste") for p in self.kueste_reaktiv()]
            ref_b = [b for b in self.B.values() if b.seite in self.reaktiv and b.p0 is not None]
            fein = self.reaktiv_bloecke()
            beste = None
            for z in self.B.values():
                if z.p0 is None or z.block in fein:
                    continue

                def f(t, z=z):
                    Lz = self._lage(z, t)
                    if Lz is None or not Lz[3]:
                        return INF
                    m = INF
                    for p, _ in ref_p:
                        m = min(m, dist(Lz, p) - Lz[2])
                    for b in ref_b:
                        Lb = self._lage(b, t)
                        if Lb and Lb[3]:
                            m = min(m, dist(Lz, Lb) - Lz[2] - Lb[2])
                    return m - self.puffer(t) - radius if m < INF else INF
                t = self._abtasten(f)
                if t is not None:
                    self.ereignis(True, t, "E Dauerauftrag", f"{z.id} im Reaktionsradius {radius:g} nm einer reaktiven "
                                  "Seite (Einheit, Landziel oder Kueste)", ziel=z.id)
                    if not self.a.alle:
                        break
        fn = float(((self.stand.get("karte") or {}).get("feld_nm")) or 10.0)
        rechtecke = [(f, (int(f[:2]) - 20) * fn, (int(f[2:]) - 20) * fn) for f in sorted(felder)]
        for z in self.B.values():
            if not rechtecke or z.p0 is None or z.block in self.reaktiv_bloecke():
                continue

            def f(t, z=z):
                L = self._lage(z, t)
                if L is None or not L[3]:
                    return INF
                m = INF
                for _, x0, y0 in rechtecke:
                    dx = max(x0 - L[0], 0.0, L[0] - (x0 + fn))
                    dy = max(y0 - L[1], 0.0, L[1] - (y0 + fn))
                    m = min(m, math.hypot(dx, dy))
                return m - L[2] - self.puffer(t)
            t = self._abtasten(f)
            if t is not None:
                L = self._lage(z, t)
                fc = min(rechtecke, key=lambda r: math.hypot(max(r[1] - L[0], 0, L[0] - r[1] - fn),
                                                          max(r[2] - L[1], 0, L[1] - r[2] - fn)))[0]
                self.ereignis(True, t, "E Dauerauftrag", f"{z.id} erreicht Feld {fc} (in Dauerauftraegen einer reaktiven "
                              "Seite genannt)", ziel=z.id)
        for (m_, q, ctx) in uhren:
            t = (m_ - self.jetzt) % (24 * 60)
            if 0 < t <= self.horizont + EPS:
                self.ereignis(True, t, "F Termin", f"Uhrzeit im Befehlstext ({q}): »{ctx.strip()}«")
        for (n, q, ctx) in zuege:
            if n >= self.zug_naechst:
                t = (n - self.zug_naechst) * TAKTISCH_MIN
                if t <= self.horizont + EPS:
                    self.ereignis(True, t, "F Termin", f"Zug {n} im Befehlstext ({q}): »{ctx.strip()}«")
        for e in self.cfg.get("planwechsel") or []:
            self._planwechsel(e)
        fremd = sorted({w[0] for w in werte if w[4] and not w[3]})
        if fremd and not self.cfg.get("planwechsel"):
            self.warn.append(f"Schwellen in Befehlstexten nicht reaktiver Seiten {fremd} nm: nicht gerechnet; Kriterien "
                             "der Spielleitung als Planwechsel in schwellen.json eintragen")

    def reaktiv_bloecke(self):
        return {self.seite_block.get(s) for s in self.reaktiv if self.seite_block.get(s)}

    def kueste_reaktiv(self):
        return self.kueste(self.reaktiv)

    def kueste(self, seiten):
        """Landfelder (KA-01, land_pct >= 50), die naeher an Landzielen der genannten Seiten liegen als an anderen."""
        felder = (((self.stand.get("seekarte") or {}).get("kartenwerk") or {}).get("felder")) or []
        lz = [(pos_von(x.get("position_nmi")), x.get("seite")) for x in
              (self.stand.get("master_plot") or {}).get("landziele") or [] if pos_von(x.get("position_nmi"))]
        out = []
        for f in felder:
            see = f.get("see") or {}
            if (zahl(see.get("land_pct")) or 0.0) < 50 or not lz:
                continue
            lm = f.get("lokal_m") or {}
            try:
                p = ((lm["x0"] + lm["x1"]) / 2 / 1852.0, (lm["y0"] + lm["y1"]) / 2 / 1852.0)
            except (KeyError, TypeError):
                continue
            if min(lz, key=lambda t: dist(t[0], p))[1] in seiten:
                out.append(p)
        return out

    def _waehle(self, sel):
        if isinstance(sel, dict) and pos_von(sel):
            return [("punkt", pos_von(sel))]
        s = str(sel)
        if s.lower().startswith("feld:"):
            fn = float(((self.stand.get("karte") or {}).get("feld_nm")) or 10.0)
            c = s.split(":", 1)[1]
            return [("punkt", ((int(c[:2]) - 20) * fn + fn / 2, (int(c[2:]) - 20) * fn + fn / 2))]
        if "=" in s:
            bed = dict(kv.split("=", 1) for kv in s.split(","))
            out = []
            for b in self.B.values():
                if all((k == "seite" and b.seite == v) or (k == "block" and b.block == v)
                       or (k == "typ" and gross(b.u.get("type")) == gross(v)) or (k == "art" and b.art == v)
                       for k, v in bed.items()):
                    out.append(("einheit", b))
            return out
        return [("einheit", b) for b in self.B.values() if fnmatch.fnmatch(b.id, s)]

    def _planwechsel(self, e):
        A, Bs = self._waehle(e.get("a")), self._waehle(e.get("b"))
        nm = float(e["nm"])
        groesser = str(e.get("bedingung", "kleiner")).lower().startswith("gr")
        if not A or not Bs:
            self.warn.append(f"Planwechsel {e.get('text')}: Auswahl leer (a={e.get('a')!r}, b={e.get('b')!r})")
            return

        def lage(o, t):
            return (o[1][0], o[1][1], 0.0, True) if o[0] == "punkt" else self._lage(o[1], t)

        def mind(t, mit_unsicherheit):
            m = INF
            for a in A:
                for b in Bs:
                    if a is b or (a[0] == "einheit" and b[0] == "einheit" and a[1] is b[1]):
                        continue
                    La, Lb = lage(a, t), lage(b, t)
                    if La and Lb and La[3] and Lb[3]:
                        d = dist(La, Lb)
                        m = min(m, d - La[2] - Lb[2] if mit_unsicherheit else d + La[2] + Lb[2])
            return m
        if groesser:
            # »keine Gefahr naeher als nm«: wird wahr, sobald der groesstmoegliche Abstand ueber nm liegt -> sicher:
            # frueheste Zeit, zu der der kleinstmoegliche Abstand ueber nm liegt, ist ZU SPAET; also mit Unsicherheit
            # nach aussen (d + u) pruefen: haelt, sobald die Bedingung moeglicherweise wahr wird.
            def g(t):
                m = mind(t, False)
                return INF if m == INF else nm - (m + self.puffer(t))
            t = self._abtasten(g)
        else:
            def g(t):
                m = mind(t, True)
                return INF if m == INF else m - self.puffer(t) - nm
            t = self._abtasten(g)
        if t is not None:
            self.ereignis(True, t, "E Planwechsel", f"{e.get('text') or 'Schwelle'}: Abstand "
                          f"{'>' if groesser else '<='} {nm:g} nm ({e.get('quelle', 'schwellen.json')})")

    # ------------------------------------------------------------------ F Termine
    def sonne(self):
        """Tag/Nacht (environment.time_of_day DAY|NIGHT) wechselt bei Sonnenauf- und -untergang [S]; Sicht- und
        EO-Ortung haengen daran. Ohne Datum nur ein Hinweis."""
        datum = self.a.datum or self.cfg.get("datum")
        kopf = ((self.stand.get("seekarte") or {}).get("kartenwerk") or {}).get("kopf") or {}
        par = kopf.get("parameter") or {}
        lat, lon = zahl(par.get("lat")), zahl(par.get("lon"))
        if not datum or lat is None or lon is None:
            self.warn.append("Tag/Nacht nicht geprueft: --datum (und Kartenmitte lat/lon) fehlt")
            return
        versatz = self.a.utc_versatz if self.a.utc_versatz is not None else (
            zahl(self.cfg.get("utc_versatz")) if self.cfg.get("utc_versatz") is not None else round(lon / 15.0))
        z = sonnenzeiten(datum, lat, lon, float(versatz))
        if not z:
            self.warn.append("Sonnenstand: Polartag oder Polarnacht — Tag/Nacht nicht geprueft")
            return
        self.sonnenzeiten = {k: uhr_text(v)[:5] for k, v in z.items()}
        jetzt = self.jetzt % 1440
        tag = z["aufgang"] <= jetzt < z["untergang"]
        soll = "DAY" if tag else "NIGHT"
        ist = str((self.stand.get("environment") or {}).get("time_of_day") or "").upper()
        self.annahmen.append(f"Sonnenstand {datum}, {lat:g}/{lon:g}, UTC{versatz:+g}: Daemmerung {self.sonnenzeiten['daemmerung_morgen']}, "
                             f"Aufgang {self.sonnenzeiten['aufgang']}, Untergang {self.sonnenzeiten['untergang']}, "
                             f"Daemmerung {self.sonnenzeiten['daemmerung_abend']} (NOAA-Naeherung); DAY ab Aufgang [S]")
        if ist and ist != soll:
            self.warn.append(f"environment.time_of_day {ist}, nach Sonnenstand {soll} (seit "
                             f"{self.sonnenzeiten['aufgang' if tag else 'untergang']}) — Umwelt nachfuehren")
            self.ereignis(True, 0.0, "F Tageszeit", f"time_of_day {ist} passt nicht zum Sonnenstand ({soll}); "
                          "Umwelt vor dem Sprung nachfuehren", regel="references/game-state.md » environment.time_of_day")
        for name, neu in (("aufgang", "DAY"), ("untergang", "NIGHT")):
            t = (z[name] - jetzt) % 1440
            if 0 < t <= self.horizont + EPS:
                self.termine_umwelt.append((t, {"time_of_day": neu}))
                self.ereignis(True, t, "F Tageszeit", f"Sonnen{name} {uhr_text(z[name])[:5]}: time_of_day -> {neu} "
                              "(Sicht/EO aendern sich)")

    def termine(self):
        st, mp = self.stand, self.stand.get("master_plot") or {}
        vorhanden = set(self.B)
        for lz in mp.get("landziele") or []:
            for pool in lz.get("luftfahrzeuge") or []:
                a = pool.get("alarmstart") or {}
                if a.get("start"):
                    try:
                        t = (uhr_min(a["start"]) - self.jetzt) % (24 * 60)
                    except ValueError:
                        continue
                    erledigt = str(pool.get("start_stand") or "").startswith(f"{a.get('anzahl')} gestartet")
                    if t <= self.horizont + EPS and not erledigt:
                        self.ereignis(True, t, "F Termin", f"Alarmstart {pool.get('pool')} ({a.get('anzahl')}) um "
                                      f"{a['start']} ({a.get('beleg', '')})")
        for s in (st.get("stehende_befehle_status") or {}).get("starts_geplant") or []:
            if not isinstance(s, dict) or s.get("fid") in vorhanden or zahl(s.get("start_s")) is None:
                continue
            t = zahl(s["start_s"]) / 60.0 - self.jetzt
            if 0 <= t <= self.horizont + EPS:
                self.ereignis(True, t, "F Termin", f"geplanter Start {s.get('fid')} ({s.get('auftrag', '')})")
        try:
            for block in ("blue", "red"):
                d = self.R.MBe._dauer(st, block, self.R.TBe)
                for seite, plaene in (d.get("synch") or {}).items():
                    for name, e in (plaene or {}).items():
                        vorher = None
                        for zn, bef in sorted(((int(k), v) for k, v in ((e or {}).get("plan") or {}).items()
                                               if str(k).isdigit())):
                            if vorher is not None and bef != vorher and zn >= self.zug_naechst:
                                t = (zn - self.zug_naechst) * TAKTISCH_MIN
                                if t <= self.horizont + EPS:
                                    self.ereignis(True, t, "F Termin", f"SYNCH {seite} {name} Zug {zn}: {bef}")
                            vorher = bef
        except Exception as x:          # fremde Ablage der Dauerauftraege: nur melden
            self.warn.append(f"SYNCH-Plaene nicht lesbar ({x})")
        for e in (self.cfg.get("termine") or []):
            try:
                t = (uhr_min(e["zeit"]) - self.jetzt) % (24 * 60)
            except (KeyError, ValueError):
                self.warn.append(f"Termin ohne lesbare Zeit: {e}")
                continue
            if e.get("umwelt"):
                self.termine_umwelt.append((t, e["umwelt"]))
            if t <= self.horizont + EPS:
                self.ereignis(e.get("hart", True), t, "F Termin", f"{e.get('text', 'Termin')} ({e.get('quelle', '')})")
        self.ereignis(True, self.horizont, "F Blockende", f"Ende des betrachteten Zeitraums ({self.horizont:g} min"
                      + (f", --bis-zeit {self.a.bis_zeit}" if self.a.bis_zeit else "") + ")")

    # ------------------------------------------------------------------ G Treibstoff
    def treibstoff(self):
        MB, TB = self.R.MB, self.R.TB
        schw = list(self.cfg.get("treibstoff") or [])
        basen = self._basen()
        heli, schiffe = {}, {}
        for x in self.B.values():
            if x.art == "schiff" and x.p0 is not None:
                schiffe.setdefault(x.block, []).append(x)
        for blk in ("blue", "red"):
            heli[blk] = self.kueste({s["id"] for s in self.seiten if s.get("block") == blk})
        for b in self.B.values():
            u = b.u
            if b.art != "luftfahrzeug" or b.boden or zahl(u.get("range_remaining_nmi")) is None:
                continue
            e = u.get("einheitendaten") or {}
            try:
                schub = u.get("schub") or "cruise"
                band = MB.band_norm(TB, "hoehe", u.get("altitude"))
                beladen = MB.ab(float(u.get("zuladung_anteil") or 0.0), TB["ausdauer"]["beladen_ab_anteil"])
                je_min = MB.verbrauch_nmi(TB, schub, e["aircraft_type"], float(e["speed_cruise_kts"]), band, 1,
                                          beladen)["nmi"]
            except Exception as x:
                self.warn.append(f"{b.id}: Verbrauch nicht rechenbar ({x}) — Treibstoff nicht geprueft")
                continue
            rest0 = float(zahl(u["range_remaining_nmi"]))
            hub = gross(u.get("type")) in ("HELO", "HELI", "HUBSCHRAUBER") or gross(e.get("aircraft_type")) == "HELICOPTER"
            eintrag = next((x for x in schw if fnmatch.fnmatch(b.id, x.get("einheit", ""))), None)
            grenze = zahl((eintrag or {}).get("rest_nm"))
            Lb = (je_min + self.vfast / 60.0) + 1e-6

            def rest(t, b=b, rest0=rest0, je_min=je_min):
                return INF if t >= b.aktiv_bis - EPS else rest0 - je_min * t

            def bingo(t, b=b, rest=rest, hub=hub):
                L = self._lage(b, t)
                if L is None or not L[3]:
                    return INF
                r = rest(t)
                if r == INF:
                    return INF
                ziele = basen.get(b.block, []) + (heli.get(b.block, []) if hub else [])
                ziele = ziele + ([(Ls[0], Ls[1]) for Ls in (self._lage(s_, t) for s_ in schiffe.get(b.block, []))
                                  if Ls] if hub else [])
                d = min([dist(L, p) for p in ziele] or [0.0])
                return r - d
            t = self._abtasten(bingo, L=Lb)
            if t is not None:
                self.ereignis(True, t, "G Treibstoff", f"{b.id}: Restreichweite erreicht den Weg zur naechsten eigenen "
                              f"Basis (Rest {rest0:g} nm, Verbrauch {je_min:g} nm/min; MOV-29)", ziel=b.id)
            if grenze is not None:
                t = self._abtasten(lambda t, rest=rest: rest(t) - grenze, L=Lb)
                if t is not None:
                    self.ereignis(True, t, "G Treibstoff", f"{b.id}: Restreichweite {grenze:g} nm "
                                  f"({eintrag.get('text', '')} {eintrag.get('quelle', 'schwellen.json')})".strip(),
                                  ziel=b.id)
            t = self._abtasten(lambda t, rest=rest: rest(t), L=Lb)
            if t is not None:
                self.ereignis(True, t, "G Treibstoff", f"{b.id}: Treibstoff erschoepft (MOV-29 »Folge ohne Regel«)",
                              ziel=b.id)

    def _basen(self):
        out = {}
        for b in self.B.values():
            if b.art == "schiff" and b.p0 is not None and (gross(b.u.get("type")) in TRAEGER
                                                          or (b.u.get("_excon") or {}).get("luftgruppen_an_bord")):
                out.setdefault(b.block, []).append(b.lage(0, self.B)[:2])
        for lz in (self.stand.get("master_plot") or {}).get("landziele") or []:
            if lz.get("art") == "flugplatz" and pos_von(lz.get("position_nmi")):
                out.setdefault(str(lz.get("side") or "").lower(), []).append(pos_von(lz["position_nmi"]))
        return out

    # ------------------------------------------------------------------ H Raum
    def raum(self):
        st = self.stand
        kw = ((st.get("seekarte") or {}).get("kartenwerk") or {}).get("kopf") or {}
        nm = zahl((kw.get("parameter") or {}).get("nm"))
        halb = nm / 2.0 if nm else None
        felder = {f.get("gs"): zahl((f.get("see") or {}).get("land_pct")) or 0.0
                  for f in (((st.get("seekarte") or {}).get("kartenwerk") or {}).get("felder")) or []}
        fn = float(((st.get("karte") or {}).get("feld_nm")) or 10.0)
        lz_r = float(self.cfg.get("landezone_radius_nm") or fn)
        lzs = [pos_von(z.get("position_nmi")) for z in st.get("ziele") or []
               if "lande" in str(z.get("art") or "").lower() and pos_von(z.get("position_nmi"))]
        minen = [(pos_von(m.get("position_nmi")), zahl(m.get("radius_nmi")) or fn / 2.0, m)
                 for m in (st.get("master_plot") or {}).get("minefields") or [] if pos_von((m or {}).get("position_nmi"))]
        for b in self.B.values():
            if b.p0 is None:
                continue
            if halb is not None:
                def rand(t, b=b):
                    L = self._lage(b, t)
                    if L is None or not L[3]:
                        return INF
                    return halb - max(abs(L[0]), abs(L[1])) - L[2]
                t = self._abtasten(rand)
                if t is not None:
                    self.ereignis(True, t, "H Raum", f"{b.id} erreicht den Kartenrand (±{halb:g} nm)", ziel=b.id)
            if b.art == "schiff" and lzs and gross(b.u.get("type")).startswith(AMPHIBISCH):
                for p in lzs:
                    t = self._abtasten(self._punkt_f(b, p, lz_r))
                    if t is not None:
                        self.ereignis(True, t, "H Landung", f"{b.id} erreicht die Landezone ({lz_r:g} nm um "
                                      f"{p[0]:.1f}/{p[1]:.1f})", ziel=b.id)
                        break
            for p, r, m in minen:
                if str(m.get("side") or "").lower() == b.block or b.art == "luftfahrzeug":
                    continue
                t = self._abtasten(self._punkt_f(b, p, r))
                if t is not None:
                    self.ereignis(True, t, "H Minen", f"{b.id} erreicht Minenfeld {m.get('id')} ({r:g} nm)", ziel=b.id)
            if b.art == "schiff" and b.modell in ("linear", "plan"):
                anfang_land = None
                for t in self.achse.t:
                    L = self._lage(b, t)
                    if L is None:
                        break
                    p = {"x": L[0], "y": L[1]}
                    if self.landmodul is not None:
                        land = bool(self.landmodul.ist_land(p))
                        if anfang_land is None:
                            anfang_land = land
                            if land:
                                self.warn.append(f"{b.id}: Startlage {L[0]:.1f}/{L[1]:.1f} liegt laut Landmaske ueber "
                                                 "Land (Maske grob) — Landpruefung fuer diese Bahn ausgesetzt")
                                break
                        elif land:
                            self.ereignis(True, t, "H Land", f"{b.id}: Bahn ueber Land (Strandung) bei "
                                          f"{L[0]:.1f}/{L[1]:.1f}", ziel=b.id)
                            break
                    else:
                        g = f"{int(math.floor(L[0] / fn)) + 20:02d}{int(math.floor(L[1] / fn)) + 20:02d}"
                        if felder.get(g, 0.0) >= 75:
                            self.ereignis(False, t, "W Land grob", f"{b.id}: Feld {g} zu {felder[g]:g} % Land "
                                          "(KA-01; ohne --landmodul nur Hinweis)", ziel=b.id)
                            break

    # ------------------------------------------------------------------ Lauf
    def rechnen(self):
        with self.R.dice.wache():
            self.laufende_lage()
            self.termine()
            self.sonne()
            self.termine_umwelt.sort(key=lambda x: x[0])
            self.ortung()
            gesehen = set()
            for (bid, zid), (t, wie, blk) in sorted(self.ortung_paare.items(), key=lambda kv: kv[1][0]):
                if self.a.lesart == "ortung":
                    self.ereignis(True, t, "B Ortung", f"{bid} kann {zid} orten ({wie})", schuetze=bid, ziel=zid)
                    if not self.a.alle:
                        break
                    continue
                k0 = self.kenntnis.get((blk, zid))
                if (k0 and k0[0] == 0.0 and str(k0[1]).startswith("Kontakt")) or (blk, zid) in gesehen:
                    continue
                gesehen.add((blk, zid))
                self.ereignis(bool(self.a.neuer_kontakt_halt), t, "B neuer Kontakt moeglich",
                              f"{bid} kann {zid} erstmals orten ({wie})", schuetze=bid, ziel=zid)
            self.wirkung()
            self.stoerer()
            self.dauerauftraege()
            self.treibstoff()
            self.raum()
            for b in self.B.values():
                for (t, art, text) in b.ereignisse:
                    if t <= self.horizont + EPS:
                        self.ereignis(False, t, f"W {art}", text, ziel=b.id)
                for a_ in b.annahmen:
                    self.annahmen.append(f"{b.id}: {a_}")
        self.hart.sort(key=lambda e: (e["t_min"], e["kategorie"]))
        self.weich.sort(key=lambda e: (e["t_min"], e["kategorie"]))
        t_stern = min([e["t_min"] for e in self.hart] or [self.horizont])
        zz = int(math.floor((t_stern + 1e-6) / ZWISCHENZUG_MIN))
        tz = int(math.floor((t_stern + 1e-6) / TAKTISCH_MIN))
        if self.a.lesart == "wirkung":
            self.annahmen.append("Lesart wirkung ist eine Hausregel (Tischentscheidung): Ortung haelt nicht; reaktive "
                                 "Seiten mit Hoechstfahrt ab Kenntnis")
        self.annahmen.append(f"Sicherheitszuschlag {float(self.a.puffer):g} kn auf jeden Abstand [S]")
        self.annahmen.append(f"Suchtoleranz: Eintauchen kuerzer als 1,2 s und flacher als {self.L * 0.02:.2f} nm kann "
                             "entgehen (Lipschitz-Schranke aus der hoechsten Fahrt)")
        ende = uhr_text(self.jetzt + t_stern)
        if t_stern <= EPS:
            empf = "Kein Sprung: taktisch weiter (Ausloeser sofort)."
        elif zz >= 1 and t_stern < self.horizont - EPS:
            empf = (f"{zz} Zwischenzug{'e' if zz > 1 else ''} (30 min) moeglich bis {uhr_text(self.jetzt + zz * 30)}; "
                    f"danach taktisch. Fruehester Ausloeser {ende}.")
        elif zz >= 1:
            empf = (f"Im betrachteten Zeitraum kein Ausloeser: {zz} Zwischenzug{'e' if zz > 1 else ''} (30 min) "
                    "moeglich; danach neu rechnen.")
        else:
            empf = (f"Kein Zwischenzug (Ausloeser in {t_stern:.1f} min um {ende}); {tz} ruhige taktische "
                    f"Zug{'' if tz == 1 else 'e'} vor dem Zug mit dem Ausloeser.")
        self.ergebnis = {
            "_kopf": KOPF, "gm_only": True, "stand_zeit": self.stand.get("game_time"), "naechster_zug": self.zug_naechst,
            "lesart": self.a.lesart, "modus": self.a.modus, "horizont_min": self.horizont, "schritt_min": self.a.schritt,
            "puffer_kts": float(self.a.puffer), "reaktiv": sorted(self.reaktiv),
            "fruehester_ausloeser_min": round(t_stern, 3), "fruehester_ausloeser_zeit": ende,
            "zwischenzuege": zz, "taktische_ruhezuege": tz, "empfehlung": empf,
            "hart": self.hart, "weich": self.weich, "warnungen": sorted(set(self.warn)),
            "annahmen": sorted(set(self.annahmen)), "textschwellen": getattr(self, "textschwellen", {}),
            "sonnenzeiten": getattr(self, "sonnenzeiten", None),
            "bahnen": {uid: {"modell": b.modell, "block": b.block, "seite": b.seite} for uid, b in self.B.items()},
            "regeln": ["harpoon5-game-master SKILL.md » 3.1 Intermediate Turn (30 min) »if contact → switch to Tactical "
                       "Turns«", "SKILL.md » 3.3 Transitioning »Return to Intermediate when action subsides«",
                       "references/resolver.md » 5. Beschleunigung (H.3b) — ZUG-04/ZUG-06 bleiben Worksheets",
                       "mech_detektion.analyse (Paarrechnung), mech_bewegung.verbrauch_nmi (MOV-29)"]}
        return self.ergebnis


def _strings(d):
    if isinstance(d, str):
        yield d
    elif isinstance(d, dict):
        for k, v in d.items():
            if str(k).startswith("_") or k in ("wuerfe_fuer_excon", "gg01_pruefung"):
                continue
            yield from _strings(v)
    elif isinstance(d, list):
        for v in d:
            yield from _strings(v)


def bericht_text(E, voll=False):
    z = [f"ANNAEHERUNGSSPRUNG — Stand {E['stand_zeit']}, naechster Zug {E['naechster_zug']} · Lesart {E['lesart']} · "
         f"Modus {E['modus']} · Horizont {E['horizont_min']:g} min · Puffer {E['puffer_kts']:g} kn · reaktiv "
         f"{', '.join(E['reaktiv']) or '—'}", "",
         f"EMPFEHLUNG: {E['empfehlung']}", ""]
    z.append("HART (haelt den Sprung):")
    for e in (E["hart"] if voll else E["hart"][:12]):
        z.append(f"  {e['zeit']} (+{e['t_min']:6.2f} min)  {e['kategorie']:<18} {e['text']}")
    if not voll and len(E["hart"]) > 12:
        z.append(f"  … {len(E['hart']) - 12} weitere (--voll)")
    if E["weich"]:
        z.append("WEICH (nur gemeldet):")
        for e in (E["weich"] if voll else E["weich"][:8]):
            z.append(f"  {e['zeit']} (+{e['t_min']:6.2f} min)  {e['kategorie']:<18} {e['text']}")
        if not voll and len(E["weich"]) > 8:
            z.append(f"  … {len(E['weich']) - 8} weitere (--voll)")
    if E["warnungen"]:
        z.append("WARNUNGEN:")
        z += [f"  - {w}" for w in E["warnungen"]]
    if E["annahmen"]:
        z.append("ANNAHMEN [S]:")
        z += [f"  - {a}" for a in E["annahmen"]]
    return "\n".join(z)


# ======================================================================================================================
# Selbsttest (Pflicht-Scheiterfaelle eingeschlossen; erfundene Testwerte, keine Buchwerte)
# ======================================================================================================================

def _lfz(MD, uid, side, x, y, kurs, fahrt, **kw):
    u = MD._schiff(uid, side, x, y, art="luftfahrzeug", signature_radar="Medium")
    u.update({"type": "AIR", "course_deg": kurs, "speed_kts": fahrt, "speed_max_kts": max(fahrt, 600),
              "altitude": "Medium", "altitude_m": 5000.0, "depth": None, "emcon": "PASSIVE", "radar_on": False,
              "sensors": {"radars": [], "es": {}, "sonars": []}})
    u["einheitendaten"].update({"aircraft_type": "Jet", "speed_cruise_kts": 480.0, "aircraft_size": "Small"})
    for k, v in kw.items():
        if k in ("radars", "es", "sonars", "eo_ir"):
            u["sensors"][k] = v
        else:
            u[k] = v
    return u


RADAR_T = {"name": "Test-Radar", "function": "3D", "gen": 5, "antenna_height_m": 30,
           "range_nmi": {"Large": 120, "Medium": 100, "Small": 80, "VSmall": 40, "Stealthy": 10}}


def selbsttest(skripte=None):
    R = Resolver(skripte)
    MD = R.MD
    ok = []

    def chk(name, bed):
        if not bed:
            raise AssertionError("annaeherungssprung: " + name)
        ok.append(name)

    def lauf(stand, **kw):
        a = argparse.Namespace(lesart=kw.get("lesart", "ortung"), horizont=kw.get("horizont", 60), schritt=0.5,
                               bis_zeit=None, puffer=kw.get("puffer", 0), modus=kw.get("modus", "plan"),
                               schwellen=kw.get("schwellen"), befehle=kw.get("befehle"), landmodul=None,
                               reaktiv=kw.get("reaktiv", ""), unbekannt=kw.get("unbekannt", "halt"), alle=True,
                               neuer_kontakt_halt=False, datum=kw.get("datum"), utc_versatz=kw.get("utc_versatz"))
        return Nachweis(R, stand, a).rechnen()

    def leer():
        st = MD._leer({"sea_state": 2, "visibility_pct": 100, "time_of_day": "DAY", "rain": "NONE",
                       "layer_depth": "NONE", "water_depth_m": 2000, "biologics": "LIGHT", "shipping_traffic": "LIGHT",
                       "duct": "NONE"})
        st["game_time"] = "1000"
        st["turn_number"] = 4
        return st

    # 1 Ruhe: zwei Schiffe 400 nm auseinander, parallele Kurse -> kein Ausloeser, 2 Zwischenzuege
    st = leer()
    MD._setze(st, MD._schiff("B1", "BLUE", 0, 0, radars=[RADAR_T], es={"gen": 3}),
              MD._schiff("R1", "RED", 400, 0, radars=[RADAR_T], es={"gen": 3}))
    E = lauf(st)
    chk("1 Ruhe: kein Ausloeser im Horizont, 2 Zwischenzuege",
        E["zwischenzuege"] == 2 and all(e["kategorie"] == "F Blockende" for e in E["hart"]))
    # 2 Flugkoerper im Flug -> sofort (Pflicht-Scheiterfall: darf nie springen)
    st2 = copy.deepcopy(st)
    st2["master_plot"]["missiles_in_flight"] = [{"id": "FK-1", "seite": "red", "flugstatus": "unterwegs",
                                                "position_nmi": {"x": 300, "y": 0}}]
    E = lauf(st2)
    chk("2 Pflicht-Scheiterfall: Flugkoerper im Flug haelt sofort", E["fruehester_ausloeser_min"] == 0
        and E["zwischenzuege"] == 0 and any(e["kategorie"] == "A laufend" for e in E["hart"]))
    # 3 Anflug: RED-Schiff 20 kn auf BLUE zu; Radar 100/120 nm -> Ortung vor der Zeit, die reine Geometrie nennt
    st3 = leer()
    MD._setze(st3, MD._schiff("B1", "BLUE", 0, 0, radars=[RADAR_T], speed_kts=0),
              _lfz(MD, "R1", "RED", 0, 160, 180, 600))
    E = lauf(st3, lesart="ortung")
    t = [e for e in E["hart"] if e["kategorie"] == "B Ortung"]
    chk("3 Anflug Luftziel: Ortung vor 60 min, nicht vor Erreichen der groessten Radarreichweite (120 nm)",
        t and 0 < t[0]["t_min"] < 60 and t[0]["t_min"] >= (160 - 120) / 600 * 60 - 0.05)
    # 3b Schiff gegen Schiff: Radarhorizont des Resolvers begrenzt (Ortung erst weit unter 100 nm)
    st3b = leer()
    MD._setze(st3b, MD._schiff("B1", "BLUE", 0, 0, radars=[RADAR_T], speed_kts=0),
              MD._schiff("R1", "RED", 0, 160, course_deg=180, speed_kts=600, radars=[], es={}))
    E = lauf(st3b, lesart="ortung")
    t = [e for e in E["hart"] if e["kategorie"] == "B Ortung"]
    chk("3b Horizont: Oberflaechenziel erst innerhalb des Radarhorizonts geortet (< 40 nm)",
        t and 160 - 600 * t[0]["t_min"] / 60 < 40)
    # 4 Lesart wirkung: Ortung nur WEICH; Waffe 30 nm gegen das Luftziel haelt spaeter als die Ortung
    st4 = copy.deepcopy(st3)
    st4["blue"]["units"][0]["weapons"] = {"W1": {"art": "flugkoerper", "name": "Test-SAM", "air_range": "1 - 30",
                                                 "remaining": 4}}
    Eo = lauf(st4, lesart="ortung")
    Ew = lauf(st4, lesart="wirkung")
    tw = [e for e in Ew["hart"] if e["kategorie"] == "C Wirkung"]
    chk("4 Lesart wirkung: Ortung nur WEICH, Wirkung bei 30 nm spaeter als die Ortung",
        tw and tw[0]["t_min"] > Eo["fruehester_ausloeser_min"] and any(
            e["kategorie"].startswith("B") for e in Ew["weich"]) and abs(tw[0]["t_min"] - (160 - 30) / 600 * 60) < 0.2)
    # 5 Vorbeiflug zwischen zwei Stuetzstellen: Abstand faellt nur kurz unter die Waffenreichweite
    st5 = leer()
    ziel = MD._schiff("B1", "BLUE", 0, 0, speed_kts=0, radars=[], es={})
    flug = _lfz(MD, "R1", "RED", -100, 3, 90, 1200)
    flug["weapons"] = {"W1": {"art": "flugkoerper", "name": "Test-AShM", "surface_range": "0 - 4", "remaining": 2}}
    MD._setze(st5, ziel, flug)
    st5["red"]["contacts"] = [{"kontakt": "#1", "gm_ref": "B1", "erfasst_von": []}]
    E = lauf(st5, lesart="wirkung")
    tw = [e for e in E["hart"] if e["kategorie"] == "C Wirkung"]
    chk("5 Vorbeiflug: kurzes Fenster zwischen Stuetzstellen gefunden", tw and 4.5 < tw[0]["t_min"] < 5.1)
    # 6 Treibstoff: Restreichweite 40 nm, Basis 200 nm entfernt -> sofort Bingo
    st6 = leer()
    cv = MD._schiff("B-CV", "BLUE", 0, 0, speed_kts=0)
    cv["type"] = "CV"
    lfz = _lfz(MD, "B-LFZ", "BLUE", 0, 200, 0, 480, range_remaining_nmi=400.0, schub="cruise", zuladung_anteil=0.1)
    MD._setze(st6, cv, lfz, MD._schiff("R1", "RED", 900, 900))
    E = lauf(st6)
    tg = [e for e in E["hart"] if e["kategorie"] == "G Treibstoff"]
    chk("6 Treibstoff: Bingo vor Treibstoffende gemeldet", tg and tg[0]["t_min"] < 25)
    # 7 Termin: Alarmstart in 7 Minuten
    st7 = copy.deepcopy(st)
    st7["master_plot"]["landziele"] = [{"id": "LZ-B", "seite": "BLUE", "side": "BLUE", "art": "flugplatz",
                                        "position_nmi": {"x": -300, "y": 0},
                                        "luftfahrzeuge": [{"pool": "P", "am_boden": 2,
                                                           "alarmstart": {"start": "1007", "anzahl": 2}}]}]
    E = lauf(st7, unbekannt="warnen")
    tt = [e for e in E["hart"] if e["kategorie"] == "F Termin"]
    chk("7 Termin: Alarmstart haelt zur Startzeit", tt and abs(tt[0]["t_min"] - 7) < 1e-6 and E["zwischenzuege"] == 0)
    # 8 Unbekannte Reichweite (Pflicht-Scheiterfall): Ladung ohne Waffensatz gegen Landziel -> haelt bei Kenntnis
    st8 = copy.deepcopy(st)
    st8["master_plot"]["landziele"] = [{"id": "LZ-R", "seite": "RED", "side": "RED", "art": "flugplatz",
                                        "position_nmi": {"x": 600, "y": 0}}]
    bomber = _lfz(MD, "B-STK", "BLUE", 0, 0, 90, 480)
    bomber["weapons"] = {}
    bomber["_excon"] = {"ladung_entschieden": {"text": "4 Gleitbomben (ohne Datensatz)"}}
    st8["blue"]["units"].append(bomber)
    E = lauf(st8, lesart="wirkung")
    chk("8 Pflicht-Scheiterfall: Ladung ohne Reichweite gegen Landziel haelt sofort (unbekannt = unbegrenzt)",
        any(e["kategorie"] == "C Wirkung" and e["t_min"] == 0 for e in E["hart"]) and E["warnungen"])
    sch = {"ersatz_reichweiten": [{"einheit": "B-STK", "gegen": ["land"], "nm": 20, "quelle": "Test-Ersatz"}]}
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(sch, fh)
    E = lauf(st8, lesart="wirkung", schwellen=fh.name)
    tw = [e for e in E["hart"] if e["kategorie"] == "C Wirkung"]
    chk("8b Ersatzreichweite 20 nm gegen Land: keine Wirkung auf LZ-R im Horizont (erst nach 72,5 min); die "
        "unbekannte Seezielreichweite haelt erst bei Kenntnis (Sicht), 1 Zwischenzug",
        not [e for e in tw if e.get("ziel") == "LZ-R"] and E["zwischenzuege"] == 1
        and any(e.get("ziel") == "R1" for e in tw))
    os.unlink(fh.name)
    # 9 Reaktive Seite: KI-Jaeger am Boden mit Alarmzeit, Gegner bekannt -> Wirkung nach Alarm + Flugzeit
    st9 = leer()
    st9["seiten"] = [{"id": "BLAU", "art": "ki", "block": "blue"}, {"id": "ROT", "art": "mensch", "block": "red"}]
    zielschiff = MD._schiff("R1", "RED", 200, 0, speed_kts=0, radars=[], es={})
    jaeger = _lfz(MD, "B-J", "BLUE", 0, 0, 0, 0)
    jaeger["_excon"] = {"gruppe_von": "POOL", "am_boden": False}
    jaeger["weapons"] = {"W1": {"art": "flugkoerper", "name": "Test-AShM", "surface_range": "0 - 50", "remaining": 2}}
    jaeger["status"] = "SUNK"            # nur als Waffenvorlage des Pools
    st9["master_plot"]["landziele"] = [{"id": "LZ-B", "seite": "BLAU", "side": "BLUE", "art": "flugplatz",
                                        "position_nmi": {"x": 0, "y": 0},
                                        "luftfahrzeuge": [{"pool": "POOL", "am_boden": 4,
                                                           "alarmstart": {"alarm_min": 5},
                                                           "_excon": {"werte": {"speeds": {"med": {"full": "600"}}}}}]}]
    MD._setze(st9, zielschiff, jaeger)
    st9["blue"]["contacts"] = [{"kontakt": "#1", "gm_ref": "R1", "erfasst_von": []}]
    E = lauf(st9, lesart="wirkung", reaktiv=None, unbekannt="warnen")
    tw = [e for e in E["hart"] if e["kategorie"] == "C Wirkung" and e.get("schuetze") == "POOL"]
    chk("9 Reaktiver Pool: Wirkung nach Alarm 5 min + (200−50)/600 h", tw and abs(tw[0]["t_min"] - (5 + 15)) < 0.2)
    # 10 Modus sicher: Kreise mit Hoechstfahrt -> nie spaeter als Modus plan
    E1 = lauf(st4, lesart="wirkung")
    E2 = lauf(st4, lesart="wirkung", modus="sicher")
    chk("10 Modus sicher haelt nie spaeter als Modus plan", E2["fruehester_ausloeser_min"] <= E1["fruehester_ausloeser_min"])
    # 11 Puffer verkuerzt die Ruhe (Monotonie)
    E3 = lauf(st4, lesart="wirkung", puffer=60)
    chk("11 Puffer: Ausloeser nie spaeter als ohne Puffer", E3["fruehester_ausloeser_min"] <= E1["fruehester_ausloeser_min"])
    # 12 Dauerauftrag-Text: »80 nm« und »Feld 2120« einer reaktiven Seite
    st12 = leer()
    st12["seiten"] = [{"id": "BLAU", "art": "ki", "block": "blue"}, {"id": "ROT", "art": "mensch", "block": "red"}]
    MD._setze(st12, MD._schiff("B1", "BLUE", 0, 0, speed_kts=0, radars=[], es={}),
              MD._schiff("R1", "RED", 0, 150, course_deg=180, speed_kts=60, radars=[], es={}))
    st12["blue"]["standing_orders"] = {"BLAU": {"zeilen": ["Kommt ein Gegner naeher als 80 nm an einen Verband: "
                                                         "Radar an."]}}
    E = lauf(st12, lesart="wirkung", reaktiv=None)
    te = [e for e in E["hart"] if e["kategorie"] == "E Dauerauftrag"]
    chk("12 Dauerauftrag »80 nm«: Ausloeser bei 70 nm Annaeherung (70 min > Horizont -> keiner) bzw. mit 120 min",
        not te and lauf(st12, lesart="wirkung", reaktiv=None, horizont=120)["hart"][0]["kategorie"] == "E Dauerauftrag")
    # 13 Wache: kein Wurf moeglich waehrend der Rechnung
    try:
        with R.dice.wache():
            R.dice.d6() if hasattr(R.dice, "d6") else R.dice.roll(6)
        wache_ok = False
    except Exception:
        wache_ok = True
    chk("13 Wache: Wuerfeln in der Rechnung scheitert", wache_ok)
    # 14 Stand unveraendert
    vor = json.dumps(st4, sort_keys=True)
    lauf(st4, lesart="wirkung")
    chk("14 Stand unveraendert nach der Rechnung", json.dumps(st4, sort_keys=True) == vor)
    # 15 Sonnenstand: Taipeh 15.04. (UTC+8) — Aufgang zwischen 05:20 und 05:40, Untergang zwischen 18:10 und 18:30
    z = sonnenzeiten("2031-04-15", 25.0, 121.5, 8)
    chk("15 Sonnenstand (NOAA-Naeherung) plausibel fuer Taipeh im April",
        z and 5 * 60 + 20 <= z["aufgang"] <= 5 * 60 + 40 and 18 * 60 + 10 <= z["untergang"] <= 18 * 60 + 30
        and z["daemmerung_morgen"] < z["aufgang"])
    st15 = copy.deepcopy(st)
    st15["game_time"] = "0500"
    st15["environment"]["time_of_day"] = "NIGHT"
    st15["seekarte"] = {"kartenwerk": {"kopf": {"parameter": {"lat": 25.0, "lon": 121.5, "nm": 1000}}}}
    E = lauf(st15, datum="2031-04-15", utc_versatz=8)
    tz = [e for e in E["hart"] if e["kategorie"] == "F Tageszeit"]
    chk("15b Tageszeitwechsel haelt beim Sonnenaufgang (Sicht/EO aendern sich)", tz and 20 <= tz[0]["t_min"] <= 40)
    return ok


# ======================================================================================================================
# CLI
# ======================================================================================================================

def main(argv=None):
    ap = argparse.ArgumentParser(description="Ruhe-Nachweis vor dem Vorspulen (Harpoon 5)")
    ap.add_argument("gamestate", nargs="?")
    ap.add_argument("--lesart", choices=("ortung", "wirkung"), default="ortung")
    ap.add_argument("--horizont", type=float, default=60.0, help="Minuten (Vorgabe 60 = Block »schnell auflösen«)")
    ap.add_argument("--schritt", type=float, default=0.5, help="Stuetzstellen in Minuten (Vorgabe 0,5)")
    ap.add_argument("--bis-zeit", dest="bis_zeit")
    ap.add_argument("--puffer", type=float, default=20.0, help="Sicherheitszuschlag in Knoten [S] (Vorgabe 20)")
    ap.add_argument("--modus", choices=("plan", "sicher"), default="plan")
    ap.add_argument("--schwellen")
    ap.add_argument("--befehle", nargs="*")
    ap.add_argument("--landmodul")
    ap.add_argument("--reaktiv", help="Seiten mit Reaktion nach Kenntnis (Vorgabe: seiten[].art = ki)")
    ap.add_argument("--unbekannt", choices=("halt", "warnen"), default="halt")
    ap.add_argument("--datum", help="Datum der Spielzeit YYYY-MM-DD (Tag/Nacht nach Sonnenstand)")
    ap.add_argument("--utc-versatz", dest="utc_versatz", type=float, help="Stunden zu UTC (Vorgabe: Laenge/15)")
    ap.add_argument("--neuer-kontakt-halt", dest="neuer_kontakt_halt", action="store_true",
                    help="Lesart wirkung: jede neue moegliche Ortung haelt (Tempo »bei jedem neuen Kontakt«)")
    ap.add_argument("--alle", action="store_true", help="alle Ortungspaare melden (sonst nur das frueheste)")
    ap.add_argument("--json")
    ap.add_argument("--voll", action="store_true")
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--skripte")
    ap.add_argument("--selbsttest", action="store_true")
    a = ap.parse_args(argv)
    if a.selbsttest:
        ok = selbsttest(a.skripte)
        for n in ok:
            print("OK  ", n)
        print(f"SELBSTTEST BESTANDEN ({len(ok)} Pruefungen)")
        return 0
    if not a.gamestate:
        ap.error("hpn_gamestate.json fehlt")
    try:
        stand = json.load(open(a.gamestate, encoding="utf-8"))
    except (OSError, ValueError) as x:
        print(f"FEHLER: Spielstand unlesbar: {x}")
        return 3
    R = Resolver(a.skripte)
    E = Nachweis(R, stand, a, a.gamestate).rechnen()
    ziel = a.json or os.path.join(os.path.dirname(os.path.abspath(a.gamestate)), "work",
                                  f"annaeherung_T{E['naechster_zug']}.json")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, "w", encoding="utf-8") as f:
        json.dump(E, f, ensure_ascii=False, indent=1)
    if not a.still:
        print(bericht_text(E, a.voll))
        print(f"\nAblage: {ziel} (gm_only)")
    return 0 if E["zwischenzuege"] >= 1 else 1


if __name__ == "__main__":
    sys.exit(main())
