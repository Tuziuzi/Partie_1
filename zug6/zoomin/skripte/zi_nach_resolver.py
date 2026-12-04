#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_nach_resolver.py — ZI-2031-01: Excon-Stand (Handskripte, Zuege 1-4) -> Spielstand fuer resolve_turn.py.

Schritt 2 der Migration (Z6-065, Z6-ZI-08, Journal Z6-ZI-09). Liest vault/hpn_gamestate_werte.json (Stand 0439) und
schreibt den strukturell normalisierten Stand (Zwischenstufe; die Einheitendaten fuellt danach zi_werte_nach_h1b.py).
NICHTS WIRD ERFUNDEN: jede Normalisierung steht im Protokoll `_migration.normalisierungen`; der alte Wortlaut bleibt
je Objekt unter `_excon`. Lage bis 0439 (Positionen, Kurs, Fahrt, Status, Munition, Ortungen) bleibt inhaltlich gleich.

Lesarten [S] der Spielleitung (im Journal Z6-ZI-09 gebucht):
  L1  EMCON-Freitext -> Band nach dem ersten Wort; STANDBY -> PASSIVE (Radar dunkel, kein Sender).
  L2  Groesse eines Luftfahrzeugs -> einheitendaten.signature_radar (einheiten_schema.json » size_class: Luftfahrzeuge
      fuehren keine Groessenklasse).
  L3  Seekarte KA-01 mit Ursprung 0/0 (zi_aufbau.py feld(): Kartenmitte = Harpoon-Ursprung).
  L4  Luftfahrzeug in der Luft: emcon nach radar_on (an -> ACTIVE, aus -> PASSIVE); status »IN DER LUFT« -> »OK«;
      kurs_deg/v_kts -> course_deg/speed_kts.
  L5  Zugart »TACTICAL (3-min-Zuege seit 0430)« -> TACTICAL; Duct »verdunstung« -> EVAPORATIVE; Wind »≤5« -> 5
      (Z6-ZI-04 Nr. 1: »Wind als <=5 kts gelesen«).
  L6  Batterieladung »250 (new)« -> 250 (Zahl vor der Klammer; Wortlaut bleibt).
  L7  Landeinheiten: Kuestenbatterien (TK III, HF) und Taiwans Kuestenbrigade -> master_plot.landziele (art »ziel«);
      Flugzeuge am Boden -> master_plot.landziele (art »flugplatz«, je Basis); Luftgruppen an Deck -> beim Traeger
      unter _excon.luftgruppen_an_bord; eingeschiffte Brigaden -> excon_bodentruppen (BD-01, nicht Harpoon).
      Alle mit gm_only (Verblindung). Groesse/DP der Landziele fehlen -> STR-Worksheet bei Beschuss (E-7).

Aufruf: python3 zi_nach_resolver.py <excon_stand.json> <ziel.json> <zoomin-Ordner (fuer karte.quelle)>
"""
import copy
import json
import os
import re
import sys

sys.dont_write_bytecode = True

EM = {"AKTIV": "ACTIVE", "ACTIVE": "ACTIVE", "PASSIVE": "PASSIVE", "PASSIV": "PASSIVE", "SILENT": "SILENT",
      "STANDBY": "PASSIVE"}
SONAR = {"passiv": "PASSIVE", "aktiv": "ACTIVE", "aus": None}
SIG = {"Large", "Medium", "Small", "VSmall", "Stealthy"}
# Felder, die resolve_turn.py / einheiten_schema.json an der Einheit kennen (references/game-state.md » 2.)
SCHEMA_FELDER = {"id", "side", "seite", "type", "size_class", "position_nmi", "course_deg", "speed_kts", "depth",
                 "altitude", "damage_pts_max", "damage_pts_current", "speed_max_kts", "speed_current_max_kts", "emcon",
                 "radar_on", "sonar_mode", "status", "critical_hits", "fire_flooding", "weapons", "sensors",
                 "fire_control", "battery_charge", "notes", "einheitendaten", "anzahl", "gm_only"}
LAND_TYPEN = {"LAND", "LAND-SAM", "LAND-SSM"}
LUFT_TYPEN = {"AIR", "HELO"}


def main(src, dst, zoomin):
    d = json.load(open(src, encoding="utf-8"))
    log = []

    def n(uid, was, alt, neu, lesart):
        log.append({"objekt": uid, "feld": was, "alt": alt, "neu": neu, "lesart": lesart})

    # --- oberste Ebene -------------------------------------------------------------------------------------------
    ex_top = {}
    tt = d.get("turn_type")
    if isinstance(tt, str) and tt.split()[0] in ("TACTICAL", "INTERMEDIATE") and tt != tt.split()[0]:
        ex_top["turn_type_text"] = tt
        d["turn_type"] = tt.split()[0]
        n("-", "turn_type", tt, d["turn_type"], "L5")
    env = d.get("environment") or {}
    if env.get("duct") == "verdunstung":
        n("-", "environment.duct", env["duct"], "EVAPORATIVE", "L5")
        env["duct"] = "EVAPORATIVE"
    w = env.get("wind_speed_kts")
    if isinstance(w, str):
        m = re.match(r"\s*≤\s*(\d+)", w)
        if m:
            ex_top["wind_speed_text"] = w
            env["wind_speed_kts"] = int(m.group(1))
            n("-", "environment.wind_speed_kts", w, env["wind_speed_kts"], "L5 (Z6-ZI-04 Nr. 1)")
    kq = (d.get("karte") or {}).get("quelle")
    if kq:
        d["seekarte"] = json.load(open(os.path.join(zoomin, kq), encoding="utf-8"))
        d["seekarte_ursprung_nmi"] = {"x": 0.0, "y": 0.0}
        n("-", "seekarte", kq, "seekarte + seekarte_ursprung_nmi 0/0", "L3")

    landziele, bodentruppen, entfernt = [], [], set()
    units = {b: [] for b in ("red", "blue")}
    pools = []

    for b in ("red", "blue"):
        for u in d[b]["units"]:
            uid, typ = u["id"], u.get("type")
            if typ in LAND_TYPEN:
                entfernt.add(uid)
                if str(u.get("status", "")).startswith("eingeschifft"):
                    bodentruppen.append({"id": uid, "seite": u.get("seite"), "side": u.get("side"), "gm_only": True,
                                         "_excon": copy.deepcopy(u)})
                    n(uid, "Einheit", "LAND eingeschifft", "excon_bodentruppen", "L7")
                else:
                    lz = {"id": uid, "seite": u.get("seite"), "side": u.get("side"), "art": "ziel",
                          "bezeichnung": u.get("name"), "position_nmi": u.get("position_nmi"), "gm_only": True,
                          "_excon": copy.deepcopy(u)}
                    if typ in ("LAND-SAM", "LAND-SSM"):
                        e = u.get("emcon")
                        k = e.split()[0].upper() if isinstance(e, str) else None
                        lz["emcon"] = EM.get(k, e)
                        lz["radar_on"] = u.get("radar_on")
                        if e != lz["emcon"]:
                            n(uid, "emcon", e, lz["emcon"], "L1")
                    landziele.append(lz)
                    n(uid, "Einheit", typ, "master_plot.landziele (art ziel)", "L7")
                continue
            if typ in LUFT_TYPEN and not u.get("gruppe_von"):
                entfernt.add(uid)
                pools.append((b, u))
                continue
            # Einheit bleibt: Schiff, U-Boot, Gruppe, Luftfahrzeug in der Luft
            v = copy.deepcopy(u)
            ex = {}
            for k in list(v):
                if k not in SCHEMA_FELDER:
                    ex[k] = v.pop(k)
            for gruppe in ("weapons", "sensors"):
                g = v.get(gruppe)
                if isinstance(g, dict) and ("blatt" in g or "_bezeichnung_real" in g):
                    ex[gruppe + "_excon"] = g
                    v[gruppe] = {}
                    n(uid, gruppe, "blatt (Freitext)", "{} -> zi_werte_nach_h1b.py", "Schritt 3")
            e = v.get("emcon")
            if isinstance(e, str) and e not in ("ACTIVE", "PASSIVE", "SILENT"):
                k = e.split()[0].upper()
                if k in EM:
                    ex["emcon_text"] = e
                    v["emcon"] = EM[k]
                    n(uid, "emcon", e, v["emcon"], "L1")
            sm = v.get("sonar_mode")
            if isinstance(sm, str) and sm.lower() in SONAR:
                ex["sonar_text"] = sm
                v["sonar_mode"] = SONAR[sm.lower()]
                n(uid, "sonar_mode", sm, v["sonar_mode"], "L1 (Sonarzustand)")
            bc = v.get("battery_charge")
            if isinstance(bc, str):
                m = re.match(r"\s*(\d+(?:\.\d+)?)", bc)
                if m:
                    ex["battery_text"] = bc
                    v["battery_charge"] = float(m.group(1))
                    n(uid, "battery_charge", bc, v["battery_charge"], "L6")
            if typ in LUFT_TYPEN:                       # Luftgruppe in der Luft
                ed = v.setdefault("einheitendaten", {})
                ed["art"] = "luftfahrzeug"
                sig = ex.get("signatur")
                if sig in SIG:
                    ed["signature_radar"] = sig
                    n(uid, "signatur", sig, "einheitendaten.signature_radar", "L2")
                if "kurs_deg" in ex and v.get("course_deg") is None:
                    v["course_deg"] = ex["kurs_deg"]
                    n(uid, "course_deg", "kurs_deg", ex["kurs_deg"], "L4")
                if "v_kts" in ex and v.get("speed_kts") is None:
                    v["speed_kts"] = ex["v_kts"]
                    n(uid, "speed_kts", "v_kts", ex["v_kts"], "L4")
                if v.get("emcon") is None and isinstance(v.get("radar_on"), bool):
                    v["emcon"] = "ACTIVE" if v["radar_on"] else "PASSIVE"
                    n(uid, "emcon", None, v["emcon"], "L4 (nach radar_on)")
                if v.get("status") == "IN DER LUFT":
                    ex["status_text"] = v["status"]
                    v["status"] = "OK"
                    n(uid, "status", "IN DER LUFT", "OK", "L4")
                v["depth"] = None
            if ex:
                v["_excon"] = ex
            units[b].append(v)

    # Luftfahrzeuge am Boden bzw. an Deck
    traeger = {u["id"]: u for b in units for u in units[b]}
    basen = {}
    for b, u in pools:
        uid = u["id"]
        basis = u.get("basis") or ""
        am_boden = (u.get("anzahl") or 0) - (u.get("in_der_luft") or 0)
        rec = {"pool": uid, "typ": u.get("klasse_real"), "anzahl": u.get("anzahl"), "in_der_luft": u.get("in_der_luft") or 0,
               "am_boden": am_boden, "status": u.get("status"), "_excon": copy.deepcopy(u)}
        m = re.match(r"an (Deck|Bord) (\S+)", basis)
        if m and m.group(2) in traeger:
            t = traeger[m.group(2)]
            t.setdefault("_excon", {}).setdefault("luftgruppen_an_bord", []).append(rec)
            n(uid, "Einheit", "Luftgruppe an Deck", f"{m.group(2)}._excon.luftgruppen_an_bord", "L7")
            continue
        key = (b, basis)
        if key not in basen:
            slug = re.sub(r"[^A-Z0-9]+", "-", basis.upper().split("(")[0]).strip("-")[:24]
            basen[key] = {"id": f"LZ-{u.get('seite')}-{slug}", "seite": u.get("seite"), "side": u.get("side"),
                          "art": "flugplatz", "bezeichnung": basis, "position_nmi": u.get("position_nmi"),
                          "gm_only": True, "luftfahrzeuge": []}
        basen[key]["luftfahrzeuge"].append(rec)
        n(uid, "Einheit", "Luftfahrzeuge am Boden", f"master_plot.landziele {basen[key]['id']}", "L7")
    landziele.extend(basen.values())

    for b in ("red", "blue"):
        d[b]["units"] = units[b]
    mp = d.setdefault("master_plot", {})
    alt_all = list(mp.get("all_units") or [])
    mp["all_units"] = [x for x in alt_all if x not in entfernt]
    mp["landziele"] = landziele
    mp.setdefault("landtreffer", [])
    d["excon_bodentruppen"] = bodentruppen
    d["_excon"] = ex_top
    d["_blatt"] = ("Spielstand ZI-2031-01 im Format von harpoon5-game-master/resolve_turn.py — NUR SPIELLEITUNG, nur "
                   "unter vault/hpn/ (gitignoriert). Aus vault/hpn_gamestate_werte.json (0439) durch "
                   "skripte/zi_nach_resolver.py; Einheitendaten durch skripte/zi_werte_nach_h1b.py (Z6-ZI-09).")
    d["_migration"] = {"quelle": os.path.relpath(src, zoomin), "journal": "Z6-ZI-09",
                       "lesarten": __doc__.split("Lesarten [S] der Spielleitung (im Journal Z6-ZI-09 gebucht):")[1]
                       .split("Aufruf:")[0].strip(), "normalisierungen": log,
                       "all_units_entfernt": sorted(entfernt)}
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    json.dump(d, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print("Normalisierungen:", len(log), dict(Counter(x["lesart"].split()[0] for x in log)))
    print("Einheiten:", {b: len(units[b]) for b in units}, "Landziele:", len(landziele), "Bodentruppen:",
          len(bodentruppen))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
