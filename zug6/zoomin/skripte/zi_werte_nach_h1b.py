#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_werte_nach_h1b.py — ZI-2031-01: Einheitendaten (Werteblock) strukturiert ueber hpn_import_form1.py einlesen.

Schritt 3 der Migration (Z6-065, Z6-ZI-08, Journal Z6-ZI-09). Eingang:
  * Zwischenstand von zi_nach_resolver.py (vault/hpn/work/stufe2_adapter.json; Lage 0439 unveraendert)
  * vault/einheiten_werte.json (Klassen, Systemsaetze, Hauswerte Z6-ZI-01 Nr. 3; aus vault/zi_2031_01_stats.md)
  * vault/roro_werte_S.json (Setzung Z6-ZI-07 fuer die Ro-Ro-Faehren)
Je Einheit entsteht eine Szenario-Eingabe (harpoon5-game-master:scripts/hpn_import_form1.py » Szenario-Eingabe) mit
quelle je Pfad; `hpn_import_form1.py stapel` prueft und uebernimmt, das Ergebnis ersetzt die Einheit im Spielstand.
Die Lage (Position, Kurs, Fahrt, Status, DP, Munition, Ortungen) kommt unveraendert aus dem Zwischenstand; der
Werteblock fuellt nur, was dort fehlt. Was sich nicht eindeutig zuordnen laesst, bleibt LEER (Befund bedarf ->
Worksheet, E-7) und steht in der Liste `offen` des Laufprotokolls.

Lesarten [S] (zusaetzlich zu zi_nach_resolver.py L1-L7; Journal Z6-ZI-09):
  L8   Signatur »Med« = Medium (Abkuerzung des Blatts; wie zi_harpoon_taktisch.py ziel_signatur).
  L9   Antrieb »Diesel-Electric« / »Diesel-Electric/AIP« = Diesel (Tafel »Sub using diesels«); AIP aus dem Blatt;
       »COGAG/CPP«, »Diesel/CPP« = Antrieb + propulsion.cpp true. Blatt »Hai Kun suite« = Hauswert-Satz
       Hai-Kun-Sonaranlage (wie die Handskripte Zuege 1-4).
  L10  Gruppeneinheit (LST, Ro-Ro): DP und Fahrt je Schiff, Bestand in `anzahl`; Treffer gelten einem Schiff.
  L11  Luftfahrzeugtyp nach Triebwerk: TF/TJ = Jet, TS = Helicopter, TP = Piston/Turboprop.
  L12  Luftfahrzeug: Reise-/Vollfahrt im Hoehenband der Einheit; speed_max_kts = hoechste Fahrt dieses Bands.
  L13  Reichweite »770/635 nmi« -> erste Zahl (intern); Nutzlast als Text.
  L14  Waffenbestand nur, wo das Blatt die Zahl je Munition nennt (»24 SM2MR«, »16 VLS BrahMos«, »ammo=4 Varunastra«);
       gemischte Zellen ohne Aufteilung und Lafetten × Rohre bleiben ohne Bestand (OF-HPN-30).
       Luftgruppe: Ladung je Flugzeug × anzahl (nur wo die Ladung entschieden ist: IND-MiG L2, Z6-ZI-07 B a).
  L15  Generation »3rd Gen« = 3 (ES, EO/IR, Batterie »1970+« nach Indienststellung ab 1970).
  L16  Leitverfahren/Gen »I/M/TARH/4« -> guidance »I/M/TARH«, gen 4.

Aufruf: python3 zi_werte_nach_h1b.py --stand vault/hpn/work/stufe2_adapter.json --werte vault/einheiten_werte.json
        --roro vault/roro_werte_S.json --aus vault/hpn/hpn_gamestate.json --work vault/hpn/work --bundle <Bundle>
"""
import argparse
import copy
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True

WAHL_PROP = ["COGAG", "CODAG", "CODLAG", "CODAD", "CODOG", "COGOG", "COSAG", "Diesel", "Nuclear", "Steam",
             "GasTurbine", "COGAS", "CODLOG", "Combined", "Other"]
SIG = {"Large", "Medium", "Small", "VSmall", "Stealthy"}
NOISE = {"Loud", "Noisy", "Quiet", "VQuiet", "EQuiet"}
CS = ["Gen 1 Manual", "Gen 2 Semi-Automatic", "Gen 3 Semi-Automatic", "Gen 4 Automatic", "Gen 5 Automatic",
      "Gen 6 Automatic"]
ECM = ["1st Gen D", "2nd Gen D", "3rd Gen D", "3rd Gen J&D", "4th Gen D", "4th Gen J&D", "5th Gen J&D"]
ACM = ["1st Gen T", "2nd Gen T", "3rd Gen T", "4th Gen T"]
ART_WAFFE = {"D1": "flugkoerper", "D2": "flugkoerper", "H4": "flugkoerper", "H2": "flugkoerper", "C": "geschuetz",
             "C1": "geschuetz", "F": "torpedo", "E3": "asw", "E4": "asw"}
RADAR_KEYS = {"Large": ["large", "lge"], "Medium": ["detection_medium", "detection_med", "medium", "med"],
              "Small": ["detection_range_small", "range_small", "small"], "VSmall": ["range_vsmall", "vsmall"],
              "Stealthy": ["stealthy"]}
WERTE_Q = "vault/einheiten_werte.json"
# Blattbezeichnung -> Hauswert-Satz, wie die Handskripte Zuege 1-4 (zi_harpoon_taktisch.py passive_sonare)
ALIAS = {"Hai Kun suite": "Hai-Kun-Sonaranlage"}


def gen_zahl(t):
    m = re.match(r"\s*(\d)", str(t or ""))
    return int(m.group(1)) if m else None


def erste_zahl(t):
    m = re.match(r"\s*(\d+(?:\.\d+)?)", str(t or ""))
    return float(m.group(1)) if m else None


class Saetze:
    def __init__(self, ew):
        self.alle = ew["systemsaetze"]

    def q(self, s):
        hw = " (HAUSWERT, Z6-ZI-01 Nr. 3)" if s.get("hauswert") else ""
        return f"{WERTE_Q} » systemsaetze » {s['annex']} » {s['name'].strip(' ]')} [{s['buch']}]{hw}"

    def finde(self, name, annexe):
        n = norm(name)
        if not n:
            return None, None
        kand = [s for s in self.alle if s["annex"] in annexe]
        for s in kand:
            if norm(s["name"]) == n:
                return s, "exakt"
        for s in kand:
            if norm(s["name"]).endswith(n) or norm(s["name"]).startswith(n + " "):
                return s, "Name enthaelt"
        vorn = sorted([s for s in kand if len(norm(s["name"])) >= 6 and n.startswith(norm(s["name"]) + " ")],
                      key=lambda s: -len(norm(s["name"])))
        if vorn:
            return vorn[0], "Satzname ist Anfang der Blattbezeichnung"
        treffer = [s for s in kand if n in norm(s["name"])]
        if len(treffer) == 1:
            return treffer[0], "Name enthaelt"
        basis = re.sub(r"[A-Z]$", "", n.split()[0]) if n else ""
        treffer = [s for s in kand if basis and norm(s["name"]).split(" ")[0].startswith(basis)
                   and len(basis) >= 4]
        if len(treffer) == 1:
            return treffer[0], f"Praefix »{basis}«"
        return None, None


def norm(t):
    t = str(t or "").split("[")[0].strip(" ]").replace(",", " ")
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------------------------------------- Sensoren
def radar_eintrag(s, anzeige):
    w = s["werte"]
    e = {"name": anzeige}
    f = w.get("function") or w.get("function_2")
    if f:
        e["function"] = f
    if w.get("gen") is not None:
        e["gen"] = w["gen"]
    rn = {}
    for sig, ks in RADAR_KEYS.items():
        for k in ks:
            if w.get(k) is not None:
                rn[sig] = w[k]
                break
    if rn:
        e["range_nmi"] = rn
    return e


def sonar_eintraege(s, anzeige):
    w = s["werte"]
    if "base_passive_range" in w or "base_active_range" in w:
        e = {"name": anzeige}
        for k_s, ks in (("type", ["mounting_type", "type"]), ("active", ["base_active_range"]),
                        ("passive", ["base_passive_range"]), ("gen", ["gen"]), ("freq", ["freq_banda", "banda"])):
            for k in ks:
                if w.get(k) is not None:
                    e[k_s] = w[k]
                    break
        return [e]
    # Hauswert-Saetze mit Teilanlagen (Wortlaut »Bug …; Flanke …; Passive Entfernungsmessung …«)
    out = []
    for teil in re.split(r";\s*", s["roh"]):
        m = re.match(r"\s*(Bug|Flanke|Passive Entfernungsmessung)\s+(.*)", teil)
        if not m:
            continue
        e = {"name": f"{anzeige} {m.group(1)}", "type": m.group(1)}
        a = re.search(r"base_active_range=([\d.]+)", m.group(2))
        p = re.search(r"base_passive_range=([\d.]+)", m.group(2))
        g = re.search(r"gen (\d)", m.group(2)) or re.search(r"gen (\d)", s["roh"])
        fq = re.search(r"\(([A-Z]+a?-[A-Z]+a?)", m.group(2))
        if a:
            e["active"] = float(a.group(1))
        if p:
            e["passive"] = float(p.group(1))
        if g:
            e["gen"] = int(g.group(1))
        if fq:
            e["freq"] = fq.group(1)
        out.append(e)
    return out


def sensoren(blatt, S, quellen, praefix, offen, uid):
    sens = {"radars": [], "sonars": []}
    for zeile in blatt:
        kopf = zeile.split("|")[0].strip()
        anzeige = kopf.split(" [")[0].strip()
        if re.search(r"\bLink\b|JSTIDS|TJN-|DTS-|Integrated Data", kopf):
            continue                                     # Datenlinks: kein Feld im Einheitenschema
        g = re.search(r"(\d)(?:st|nd|rd|th) Gen", kopf)
        if "EO/IR" in kopf:
            if g:
                i = len(sens.setdefault("eo_ir", []))
                sens["eo_ir"].append({"name": anzeige, "gen": int(g.group(1))})
                quellen[f"{praefix}sensors.eo_ir.{i}"] = f"Blattzeile »{kopf}« (L15)"
            else:
                offen.append((uid, "sensors.eo_ir", kopf, "Generation fehlt"))
            continue
        ziel = zeile.split("->")[1].strip() if "->" in zeile else ALIAS.get(anzeige.split(" (")[0], anzeige)
        zname = ziel.split(" [")[0].strip()
        s, art = S.finde(zname, ("J1", "J3"))
        if s is None:
            s, art = S.finde(anzeige, ("J1", "J3"))
        if s is not None:
            i = len(sens["radars"])
            sens["radars"].append(radar_eintrag(s, anzeige))
            quellen[f"{praefix}sensors.radars.{i}"] = S.q(s) + f" ({art})"
            continue
        s, art = S.finde(zname, ("K1",))
        if s is None:
            s, art = S.finde(anzeige, ("K1",))
        if s is not None:
            for e in sonar_eintraege(s, anzeige):
                i = len(sens["sonars"])
                sens["sonars"].append(e)
                quellen[f"{praefix}sensors.sonars.{i}"] = S.q(s) + f" ({art})"
            continue
        offen.append((uid, "sensors", kopf, "kein Systemsatz J1/J3/K1"))
    return {k: v for k, v in sens.items() if v}


# ---------------------------------------------------------------------------------------------- Waffen
def gl_gen(t):
    t = str(t or "")
    m = re.match(r"(.*)/\s*(\d)\s*(.*)$", t)
    if m:
        return m.group(1).strip(), int(m.group(2)), m.group(3).strip()
    return t or None, None, ""


def waffen_eintrag(s, art):
    w = s["werte"]
    e = {"art": art, "name": s["name"].strip(" ]")}

    def setz(feld, *ks):
        for k in ks:
            if w.get(k) not in (None, ""):
                e[feld] = w[k]
                return

    if art == "flugkoerper":
        gg = w.get("guidance_gen") or w.get("guidance")
        if gg:
            g, n, rest = gl_gen(gg)
            e["guidance"] = g + (f" {rest}" if rest else "")
            if n is not None:
                e["gen"] = n
        setz("air_range", "air_range_nmi", *([] if s["annex"] in ("D1", "H2") else ["range_nmi", "max_rng_nmi"]))
        setz("ata", "ata_rating", "ata_rtng")
        setz("surface_range", "surf_range_nmi", *(["range_nmi"] if s["annex"] == "H2" else []))
        setz("damage", "damage")
        setz("pen", "pen_cm")
        setz("envelope", "envelope_flight_path", "altitude_envelope", "min_max_altitude", "flight_path")
        setz("speed", "speed_kts")
        setz("signature", "signature")
    elif art == "geschuetz":
        setz("shell", "shell_type")
        for band, (r, p, d) in {"short": ("shortkyds", "short_range_b_pen", "range_dam"),
                                "medium": ("medkyds", "med_range_b_pen", "range_dam_2"),
                                "long": ("longkyds", "long_range_b_d_pen", "range_dam_3"),
                                "extreme": ("extremekyds", "extreme_range_b_d_pen", "range_dam_4")}.items():
            b = {k: w[q] for k, q in (("range", r), ("pen", p), ("damage", d)) if w.get(q) not in (None, "")}
            if b:
                e.setdefault("bands", {})[band] = b
        setz("max_alt", "max_alt")
        setz("air_range", "air_rng_kyd")
        setz("aa", "aa_rating1")
    elif art == "torpedo":
        gg = w.get("guidance_gen")
        if gg:
            g, n, rest = gl_gen(gg)
            e["guidance"] = g
            if n is not None:
                e["gen"] = n
        setz("range", "range_nmi", "range_kyds")
        setz("speed", "speed_kts")
        setz("diameter", "diam_mm")
        setz("fuzing", "warhead_fuzing", "fuzing")
        setz("damage_ship", "warhead_damvs_ship", "damage_vs_ship_sub")
        setz("damage_sub", "damvs_sub")
        setz("max_depth", "max_depth")
    elif art == "asw":
        setz("range", "max_rng_nmi", "range_nmi")
        setz("damage", "dam_pts")
    return e


def schluessel(i, name):
    return f"W{i:02d}_" + re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")[:28]


def munitionsliste(zeile):
    """[(name, bestand|None, herkunft)] aus einer Blattzeile (L14)."""
    teile = [t.strip() for t in zeile.split("|")]
    kopf, rest = teile[0], " | ".join(teile[2:]) if len(teile) > 2 else ""
    pfeil = rest.split("->")[1].strip() if "->" in rest else None
    out = []
    am = re.search(r'ammo=\[(.*?)\]', rest)
    if am:
        items = [x.strip().strip('"') for x in re.findall(r'"([^"]*)"', am.group(1))]
        for it in items:
            m = re.match(r"(\d+)\s+(total\s+)?(.*)", it)
            if not m:
                continue
            n, gemischt, namen = int(m.group(1)), m.group(2), m.group(3)
            namen_l = [x.strip() for x in re.split(r",|\band\b", namen) if x.strip()]
            if namen_l == ["msls"] and pfeil:
                out.append((pfeil.split(" [")[0].strip(), n, "ammo »%s« -> %s" % (it, pfeil)))
                continue
            if gemischt or len(namen_l) > 1:
                out += [(x, None, f"ammo »{it}« (gemischt, ohne Aufteilung)") for x in namen_l]
            else:
                out.append((namen_l[0], n, f"ammo »{it}«"))
        return out
    am2 = re.search(r"ammo=(\d+) Waffen: (.*)", rest)
    if am2:
        for it in re.split(r",\s*(?=\d)", am2.group(2)):
            m = re.match(r"(\d+)\s+(.*?)\s*\[", it + " [")
            if m:
                out.append((m.group(2).strip(), int(m.group(1)), f"ammo »{it.strip()}«"))
        return out
    am3 = re.search(r"ammo=(\d+)\s+([^;>-]+?)\s*(->|;|$)", rest)
    if am3 and pfeil:
        out.append((pfeil.split(" [")[0].strip(), int(am3.group(1)), f"ammo={am3.group(1)} {am3.group(2)} -> {pfeil}"))
        return out
    m = re.match(r"(\d+)\s+VLS\s+(.+)", kopf)
    if m and pfeil:
        out.append((pfeil.split(" [")[0].strip(), int(m.group(1)), f"»{kopf}« -> {pfeil}"))
        return out
    salv = re.search(r"(\d+) salvoes", rest)
    if pfeil:
        an = re.search(r"\[(?:Vault |Hauswert )?([A-Z]\d?a?)", pfeil)
        out.append((pfeil.split(" [")[0].strip(), int(salv.group(1)) if salv else None,
                    f"-> {pfeil}" + (" (Salven)" if salv else "") + (f" [Annex {an.group(1)}]" if an else "")))
        return out
    name = re.sub(r"^(\d+|R)\s+", "", kopf)
    out.append((name, None, f"»{kopf}« (Lafette ohne Satzverweis)"))
    return out


def waffen(blatt, S, quellen, praefix, offen, uid):
    out = {}
    i = 0
    for zeile in blatt:
        kopf = zeile.split("|")[0].strip()
        if re.search(r"Aft Pad|LCMA|helicopters|MLR \(ground", zeile):
            continue                               # Bordhubschrauber, Landungsboote, Raketenwerfer gegen Land
        for name, n, herkunft in munitionsliste(zeile):
            if "Annex G" in herkunft or "Annex H7" in herkunft or re.search(r"\[(G|H7)\b", herkunft):
                offen.append((uid, "weapons", kopf, f"Handskript-Zuordnung {herkunft} ist kein Waffensatz"))
                s, art = S.finde(name, tuple(ART_WAFFE)) if False else (None, None)
            else:
                s, art = S.finde(name, tuple(ART_WAFFE))
            if s is None and name.startswith(("Mk15", "Mk 15")):
                s, art = None, None
            i += 1
            if s is None:
                offen.append((uid, "weapons", f"{kopf} :: {name}", "kein eindeutiger Waffensatz (Werte offen)"))
                continue
            e = waffen_eintrag(s, ART_WAFFE[s["annex"]])
            if n is not None:
                e["remaining"] = n
            k = schluessel(i, e["name"])
            out[k] = e
            quellen[f"{praefix}weapons.{k}"] = S.q(s) + f" ({art})"
            if n is not None:
                quellen[f"{praefix}weapons.{k}.remaining"] = f"Blattzeile »{kopf}«: {herkunft} (L14)"
    return out


# ---------------------------------------------------------------------------------------------- Einheiten
def schiff(u, S, offen):
    ex = u.get("_excon") or {}
    w = ex.get("werte") or {}
    p = w.get("params") or {}
    uid = u["id"]
    ein, q = {}, {}
    uboot = u.get("depth") not in (None, "SURFACE") or str(u.get("type", "")).startswith("SS")
    ed = {"art": "uboot" if uboot else "schiff"}
    q["einheitendaten.art"] = f"Typ {u.get('type')}, Tiefe {u.get('depth')} (Excon-Stand)"
    if ex.get("klasse_real"):
        ed["class_name"] = ex["klasse_real"]
    sig = {"Med": "Medium"}.get(p.get("signature_size"), p.get("signature_size"))
    if sig in SIG:
        ed["signature_radar"] = sig
        q["einheitendaten.signature_radar"] = f"{WERTE_Q} » Blatt {ex.get('werteblock')} » signature_size " \
                                              f"»{p.get('signature_size')}« (L8)"
    if p.get("signature_noise") in NOISE:
        ed["signature_acoustic"] = p["signature_noise"]
    pr = p.get("propulsion")
    if isinstance(pr, str) and pr.endswith("/CPP") and pr[:-4] in WAHL_PROP:
        ed.setdefault("propulsion", {})["cpp"] = True
        q["einheitendaten.propulsion"] = f"Blatt »{pr}« (L9: »/CPP« = Verstellpropeller)"
        pr = pr[:-4]
    if pr in WAHL_PROP:
        ed.setdefault("propulsion", {})["type"] = pr
    elif isinstance(pr, str) and pr.startswith("Diesel-Electric"):
        ed.setdefault("propulsion", {})["type"] = "Diesel"
        q["einheitendaten.propulsion.type"] = f"Blatt »{pr}« (L9)"
        if uboot:
            ed["aip"] = "AIP" in pr
            q["einheitendaten.aip"] = f"Blatt »{pr}« (L9)"
    elif pr:
        offen.append((uid, "einheitendaten.propulsion.type", pr, "nicht in der Wahlliste"))
    if p.get("merchant") or w.get("merchant"):
        ed.setdefault("propulsion", {})["merchant"] = True
    for feld, liste, k in (("combat_system", CS, "cbt_sys"), ("ecm", ECM, "ecm"), ("acm", ACM, "acoustic_cm")):
        v = p.get(k)
        if v in liste:
            ed[feld] = v
        elif v not in (None, "None"):
            offen.append((uid, f"einheitendaten.{feld}", v, "nicht in der Wahlliste (Wortlaut unter _excon)"))
    arm = p.get("armor") if p.get("armor") is not None else w.get("armor")
    if isinstance(arm, list) and arm:
        ed["armor_cm"] = arm[0]
    dt = w.get("damage_thresholds")
    st = w.get("speed_table") if not uboot else w.get("speed_table")
    if isinstance(dt, list) and len(dt) == 6:
        for k, v in zip(("dp_0", "dp_25", "dp_50", "dp_75", "dp_90", "dp_sinks"), dt):
            ed.setdefault("damage_table", {})[k] = v
        q["einheitendaten.damage_table"] = f"Excon-Stand werte.damage_thresholds/speed_table (Blatt {ex.get('werteblock')})"
    if isinstance(st, list) and len(st) == 5:
        for k, v in zip(("speed_0", "speed_25", "speed_50", "speed_75", "speed_90"), st):
            ed.setdefault("damage_table", {})[k] = v
    if uboot:
        bt = p.get("btry_rtng")
        if bt:
            ed["battery_capacity"] = erste_zahl(bt)
            q["einheitendaten.battery_capacity"] = f"Blatt btry_rtng »{bt}« (L6)"
            ed["battery_table"] = "1970+"
            q["einheitendaten.battery_table"] = "Indienststellung nach 1970 (Blatt/Hauswert; L15)"
    # Gruppen (L10)
    if w.get("damage_pts_max_je_schiff") is not None and u.get("damage_pts_max") is None:
        ein["damage_pts_max"] = ein["damage_pts_current"] = w["damage_pts_max_je_schiff"]
        q["damage_pts_max"] = q["damage_pts_current"] = f"werte.damage_pts_max_je_schiff (L10; Verluste " \
                                                        f"{ex.get('verluste', 0)})"
        ein["critical_hits"], ein["fire_flooding"] = [], []
    if u.get("speed_max_kts") is None:
        sch = (w.get("schaden") or {}).get("surf_speed")
        if sch:
            ein["speed_max_kts"] = ein["speed_current_max_kts"] = sch[0]
            q["speed_max_kts"] = q["speed_current_max_kts"] = f"werte.schaden.surf_speed[0] (Blatt {ex.get('werteblock')}; L10)"
    elif u.get("speed_current_max_kts") is None:
        ein["speed_current_max_kts"] = u["speed_max_kts"]
        q["speed_current_max_kts"] = "speed_max_kts (keine Schaeden bis 0439)"
    if ex.get("size_class") is None and u.get("size_class") is None and w.get("size_class"):
        ein["size_class"] = w["size_class"]
    es = gen_zahl(p.get("es") or p.get("esm_gen"))
    sens = sensoren(((ex.get("sensors_excon") or {}).get("blatt") or []), S, q, "", offen, uid)
    if es:
        sens["es"] = {"gen": es}
        q["sensors.es"] = f"Blatt es/esm_gen »{p.get('es') or p.get('esm_gen')}« (L15)"
    waf = waffen(((ex.get("weapons_excon") or {}).get("blatt") or []), S, q, "", offen, uid)
    ein["einheitendaten"] = ed
    ein["sensors"] = sens
    ein["weapons"] = waf
    return ein, q


def luft(u, pools, S, offen):
    ex = u.get("_excon") or {}
    uid = u["id"]
    pool = pools.get(ex.get("gruppe_von"))
    ein, q = {"einheitendaten": {}}, {}
    ed = ein["einheitendaten"]
    if pool is None:
        offen.append((uid, "einheitendaten", ex.get("gruppe_von"), "Werte des Mutterverbands fehlen"))
        return ein, q
    w, herkunft = pool
    p = w.get("params") or {}
    ed["class_name"] = w.get("_klasse") or ex.get("gruppe_von")
    et = p.get("engine_type")
    typ = {"TF": "Jet", "TJ": "Jet", "TP": "Piston/Turboprop"}.get(et, "Helicopter" if et == "TS" else None)
    if typ:
        ed["aircraft_type"] = typ
        q["einheitendaten.aircraft_type"] = f"{herkunft} » engine_type »{et}« (L11)"
    band = {"MEDIUM": "med", "LOW": "low", "HIGH": "high", "VERY HIGH": "vhigh"}.get(str(u.get("altitude")).upper())
    sp = (w.get("speeds") or {}).get(band) or {}
    if sp.get("cruise"):
        ed["speed_cruise_kts"] = float(sp["cruise"])
    if sp.get("full"):
        ed["speed_fmp_kts"] = float(sp["full"])
    werte = [float(v) for v in sp.values() if erste_zahl(v) is not None]
    if werte and u.get("speed_max_kts") is None:
        ein["speed_max_kts"] = max(werte)
        q["speed_max_kts"] = f"{herkunft} » speeds » {band} (hoechste Fahrt des Bands; L12)"
    if sp:
        q["einheitendaten.speed_cruise_kts"] = q["einheitendaten.speed_fmp_kts"] = f"{herkunft} » speeds » {band} (L12)"
    cr = w.get("cruise_range") or p.get("cruise_range")
    if erste_zahl(cr) is not None:
        ed["range_nmi"] = erste_zahl(cr)
        q["einheitendaten.range_nmi"] = f"{herkunft} » cruise_range »{cr}« (L13)"
    if p.get("payload"):
        ed["payload_max"] = p["payload"]
    if p.get("size") in ("VSmall", "Small", "Medium", "Large"):
        ed["aircraft_size"] = p["size"]
    hm = re.search(r"\b(HMS|HMD|HMV)\b", str(w.get("sensors") or p.get("sensors") or ""))
    if hm:
        ed["helmet_sight"] = hm.group(1)
    sens = {}
    if ex.get("es_gen"):
        sens["es"] = {"gen": ex["es_gen"]}
        q["sensors.es"] = "Excon-Stand es_gen (Zug 1-4)"
    if ex.get("radar_name"):
        s, art = S.finde(ex["radar_name"], ("J1", "J3"))
        if s:
            sens["radars"] = [radar_eintrag(s, ex["radar_name"])]
            q["sensors.radars.0"] = S.q(s) + f" ({art})"
    if sens:
        ein["sensors"] = sens
    lad = ex.get("ladung_entschieden")
    if lad:
        waf, i = {}, 0
        for it in re.split(r",\s*", lad["text"]):
            m = re.match(r"(\d+)\s+(.*)", it.strip())
            if not m:
                continue
            s, art = S.finde(m.group(2), ("H4", "H2"))
            i += 1
            if s is None:
                offen.append((uid, "weapons", it, "kein Waffensatz H2/H4"))
                continue
            e = waffen_eintrag(s, "flugkoerper")
            e["remaining"] = int(m.group(1)) * int(u.get("anzahl") or 1)
            k = schluessel(i, e["name"])
            waf[k] = e
            q[f"weapons.{k}"] = S.q(s) + f" ({art})"
            q[f"weapons.{k}.remaining"] = f"Ladung {lad['ladung']} »{lad['text']}« je Flugzeug × anzahl " \
                                          f"{u.get('anzahl')} ({lad['beleg']}; L14)"
        ein["weapons"] = waf
    return ein, q


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("stand", "werte", "roro", "aus", "work", "bundle"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args(argv)
    imp = os.path.join(a.bundle, "harpoon5-game-master", "scripts", "hpn_import_form1.py")
    st = json.load(open(a.stand, encoding="utf-8"))
    ew = json.load(open(a.werte, encoding="utf-8"))
    S = Saetze(ew)
    offen = []
    # Mutterverbaende der Luftgruppen (Werte des Blatts)
    pools = {}
    for lz in st["master_plot"].get("landziele") or []:
        for lf in lz.get("luftfahrzeuge") or []:
            x = lf["_excon"]
            pools[lf["pool"]] = (dict(x.get("werte") or {}, _klasse=x.get("klasse_real")),
                                 f"Excon-Stand {lf['pool']}.werte (Blatt {x.get('werteblock')})")
    for b in ("red", "blue"):
        for u in st[b]["units"]:
            ex = u.get("_excon") or {}
            for lf in ex.get("luftgruppen_an_bord") or []:
                x = lf["_excon"]
                pools[lf["pool"]] = (dict(x.get("werte") or {}, _klasse=x.get("klasse_real")),
                                     f"Excon-Stand {lf['pool']}.werte (Blatt {x.get('werteblock')})")
            if ex.get("bordhubschrauber_werte"):
                pools[u["id"]] = (dict(ex["bordhubschrauber_werte"], _klasse=(ex.get("bordhubschrauber") or {}).get("klasse")),
                                  f"Excon-Stand {u['id']}.bordhubschrauber_werte "
                                  f"(Blatt {(ex.get('bordhubschrauber') or {}).get('werteblock')})")
    roro = json.load(open(a.roro, encoding="utf-8"))
    faelle = []
    glob = f"{os.path.relpath(a.stand)} (Excon-Stand 0439 nach zi_nach_resolver.py) « vault/hpn_gamestate_werte.json"
    for b in ("red", "blue"):
        for u in st[b]["units"]:
            ein = copy.deepcopy(u)
            ex = ein.get("_excon") or {}
            if u["id"] == "IND-AIR-MIG29K-ABF":
                lad = (pools.get("IND-AIR-MIG29K") or ({}, ""))[0].get("ladungen", {}).get("L2")
                if lad:
                    ex["ladung_entschieden"] = {"ladung": "L2", "text": lad, "beleg": "Z6-ZI-07 (B) a"}
            if u["id"] == "CHN-RORO-GRP":
                ex["werte"] = dict(roro, params=roro["params"])
            art = (u.get("einheitendaten") or {}).get("art")
            if art == "luftfahrzeug":
                zus, q = luft(ein, pools, S, offen)
            else:
                zus, q = schiff(ein, S, offen)
            for k, v in zus.items():
                if k == "einheitendaten":
                    ein.setdefault("einheitendaten", {}).update(v)
                else:
                    ein[k] = v
            if "ladung_entschieden" in ex:
                ein["_excon"]["ladung_entschieden"] = ex["ladung_entschieden"]
            if u["id"] == "CHN-RORO-GRP":
                ein["_excon"]["werte"] = ex["werte"]
                q["_excon.werte"] = "vault/roro_werte_S.json (Setzung Z6-ZI-07)"
            faelle.append({"fall": u["id"], "szenario": {"quelle": glob, "einheit": ein, "quellen": q}})
    os.makedirs(a.work, exist_ok=True)
    sp = os.path.join(a.work, "h1b_stapel.json")
    json.dump({"faelle": faelle}, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ep = os.path.join(a.work, "h1b_ergebnis.json")
    r = subprocess.run([sys.executable, imp, "stapel", sp, "--aus", ep], capture_output=True, text=True)
    print("stapel:", r.stdout.strip()[-300:], r.stderr.strip()[-500:])
    erg = json.load(open(ep, encoding="utf-8"))
    neu = {f["fall"]: f["einheit"] for f in erg["faelle"]}
    for b in ("red", "blue"):
        st[b]["units"] = [neu[u["id"]] for u in st[b]["units"]]
    st["_migration"]["h1b"] = {"werkzeug": "skripte/zi_werte_nach_h1b.py", "stapel": os.path.relpath(sp),
                               "ergebnis": os.path.relpath(ep), "zaehlung_stapel": erg["zaehlung"],
                               "lesarten": __doc__.split("Lesarten [S]")[1].split("Aufruf:")[0].strip(),
                               "offen": [{"einheit": o[0], "pfad": o[1], "eingang": o[2], "grund": o[3]} for o in offen]}
    os.makedirs(os.path.dirname(os.path.abspath(a.aus)), exist_ok=True)
    json.dump(st, open(a.aus, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    pp = os.path.join(a.work, "pruefe_hpn_gamestate.json")
    r = subprocess.run([sys.executable, imp, "pruefe", a.aus, "--aus", pp], capture_output=True, text=True)
    print("pruefe:", r.stdout.strip()[-300:])
    print("offen (nicht zugeordnet):", len(offen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
