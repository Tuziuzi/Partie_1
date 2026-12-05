#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_datenpflege_T30.py — Datenpflege des Spielstands vor Harpoon-Zug 30 (Z6-ZI-21), NUR SPIELLEITUNG.
Muster B11-Nachtrag (Z6-ZI-14) und T27 (Z6-ZI-17): Aenderung ausserhalb eines Zuges, nur Daten, mit Protokoll und Sicherung.
Anlass: Befehlsrunde 6 bringt den ersten Luft-Luft-Einsatz. mech_luftkampf.py liest nur Zahlenfelder (zahl(): int/float);
die Blattwerte stehen als Zeichenketten »a/b« (Form-1-Import) bzw. fehlen im Feld einheitendaten.

  K-AAM1 [S] (Z6-ZI-21):
   (1) einheitendaten.man_rtng = zweiter Wert des Blatts »a/b« (_excon.man_rtng_blatt bzw. vorhandene Zeichenkette):
       alle Luftfahrzeuge des Zoom-ins fliegen mit Aussenlasten (Zusatztanks bzw. Waffen an Traegern, entschiedene
       Ladungen) -> der zweite, kleinere Wert. Lesart der Spielleitung, Tafelwortlaut fehlt (OF-HPN-01).
   (2) Luft-Luft-Flugkoerper: weapons.<w>.air_range = erster Wert von »a/b« (Hoechstreichweite), weapons.<w>.ata = erster
       Wert von »a/b«; die Blattzeichenkette bleibt unter air_range_blatt / ata_blatt erhalten.
   (3) einheitendaten.combat_system der Jaeger = »Gen <g>« mit g = Generation des Bordradars laut Blatt
       (sensors.radars[0].gen); ohne Radarwert (B11) bleibt das Feld leer.
"""
import hashlib
import json
import os
import re

HPN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vault", "hpn"))
p = os.path.join(HPN, "hpn_gamestate.json")
raw = open(p, "rb").read()
st = json.loads(raw)
assert st["turn_number"] == 29, st["turn_number"]
prot = {"_kopf": "Regelinhalte: Harpoon V, © Admiralty Trilogy Group — privater Gebrauch, nicht veroeffentlichen",
        "journal": "Z6-ZI-21", "kriterium": "K-AAM1 [S]", "sha256_vor": hashlib.sha256(raw).hexdigest(),
        "aenderungen": []}


def zahlen(s):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s))]


AAM = re.compile(r"PL-1[05]|AIM-|Mica|Magic|R-73|R-27|Tien Chien|Python|Derby", re.I)
for b in ("red", "blue"):
    for i, u in enumerate(st[b]["units"]):
        if u.get("type") != "AIR":
            continue
        ed = u.setdefault("einheitendaten", {})
        blatt = (u.get("_excon") or {}).get("man_rtng_blatt") or (ed.get("man_rtng") if isinstance(ed.get("man_rtng"), str) else None)
        if blatt and not isinstance(ed.get("man_rtng"), (int, float)):
            z = zahlen(blatt)
            neu = z[1] if len(z) > 1 else z[0]
            prot["aenderungen"].append({"pfad": f"{b}.units.{u['id']}.einheitendaten.man_rtng", "alt": ed.get("man_rtng"),
                                        "neu": neu, "blatt": blatt, "grund": "K-AAM1 (1) zweiter Wert, Aussenlasten"})
            ed["man_rtng"] = neu
        rad = ((u.get("sensors") or {}).get("radars") or [])
        if rad and rad[0].get("gen") and not ed.get("combat_system"):
            ed["combat_system"] = f"Gen {int(rad[0]['gen'])}"
            prot["aenderungen"].append({"pfad": f"{b}.units.{u['id']}.einheitendaten.combat_system",
                                        "neu": ed["combat_system"], "grund": f"K-AAM1 (3) Bordradar {rad[0].get('name')}"})
        for k, w in (u.get("weapons") or {}).items():
            if not AAM.search(str(w.get("name", ""))):
                continue
            for feld in ("air_range", "ata"):
                v = w.get(feld)
                if isinstance(v, str) and zahlen(v):
                    w[feld + "_blatt"] = v
                    w[feld] = zahlen(v)[0]
                    prot["aenderungen"].append({"pfad": f"{b}.units.{u['id']}.weapons.{k}.{feld}", "alt": v,
                                                "neu": w[feld], "grund": "K-AAM1 (2) erster Wert"})
os.makedirs(os.path.join(HPN, "work", "saves"), exist_ok=True)
open(os.path.join(HPN, "work", "saves", "hpn_gamestate_vor_datenpflege_T30.json"), "wb").write(raw)
out = json.dumps(st, ensure_ascii=False, indent=1)
open(p, "w", encoding="utf-8").write(out)
prot["sha256_nach"] = hashlib.sha256(out.encode()).hexdigest()
json.dump(prot, open(os.path.join(HPN, "work", "datenpflege_T30.json"), "w"), ensure_ascii=False, indent=1)
print(len(prot["aenderungen"]), "Aenderungen")
for a in prot["aenderungen"]:
    print(a["pfad"], a.get("alt"), "->", a["neu"])
