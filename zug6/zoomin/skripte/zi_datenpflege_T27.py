#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_datenpflege_T27.py — Datenpflege des Spielstands zwischen Harpoon-Zug 26 und 27 (Z6-ZI-17), NUR SPIELLEITUNG.
Muster B11-Nachtrag (Z6-ZI-14): Aenderung ausserhalb eines Zuges, nur Daten, mit Protokoll und Sicherung.
  (1) red.contacts: doppelte Kontaktnummern aus der Migration (CHN #1-#7 Luftkontakte neben IND #1-#7); die Lesung nach
      Nummer (ZUG-05, FCT-10 Platzierung) trifft den ersten Eintrag. Die doppelt nummerierten Luftkontakte ans Ende;
      Inhalt unveraendert, ohne Spielwirkung ausser der eindeutigen Lesung von #6/#7 (Zerstoerer).
  (2) fc_tdl der Seezielkontakte: FCT-12 rechnete in Zug 26 vor der FCT-06-Antwort (Zelle des Traegers KJ-500 Good);
      NRT +1 auf der letzten Tafelzeile bleibt Good -> fc_tdl.NRT.loesung Good (Entscheid WS-T26-detektion-FCT-06-1).
"""
import copy, hashlib, json, os
HPN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vault", "hpn"))
p = os.path.join(HPN, "hpn_gamestate.json")
raw = open(p, "rb").read()
st = json.loads(raw)
assert st["turn_number"] == 26
prot = {"_kopf": "Regelinhalte: Harpoon V, © Admiralty Trilogy Group — privater Gebrauch, nicht veroeffentlichen",
        "journal": "Z6-ZI-17", "sha256_vor": hashlib.sha256(raw).hexdigest(), "aenderungen": []}
L = st["red"]["contacts"]
z = {}
for c in L:
    z[c["kontakt"]] = z.get(c["kontakt"], 0) + 1
hinten = [c for c in L if z[c["kontakt"]] > 1 and str(c.get("gm_ref", "")).startswith(("TWN-AIR", "IND-A"))]
neu = [c for c in L if c not in hinten] + hinten
prot["aenderungen"].append({"pfad": "red.contacts", "art": "Reihenfolge", "ans_ende": [(c["kontakt"], c.get("seite"), c["gm_ref"]) for c in hinten]})
st["red"]["contacts"] = neu
for i, c in enumerate(neu):
    if c.get("gm_ref") in ("TWN-DDG-1", "TWN-DDG-2") and c.get("fc_loesung") == "Good":
        e = (c.get("fc_tdl") or {}).get("NRT")
        if e and e.get("loesung") is None:
            e["loesung"], e["von"] = "Good", c.get("fc_traeger")
            prot["aenderungen"].append({"pfad": f"red.contacts.{i}.fc_tdl.NRT", "kontakt": c["kontakt"], "neu": "Good",
                                        "von": c.get("fc_traeger"), "beleg": "WS-T26-detektion-FCT-06-1 (Zelle Good)"})
os.makedirs(os.path.join(HPN, "work", "saves"), exist_ok=True)
open(os.path.join(HPN, "work", "saves", "hpn_gamestate_vor_datenpflege_T27.json"), "wb").write(raw)
out = json.dumps(st, ensure_ascii=False, indent=1)
open(p, "w", encoding="utf-8").write(out)
prot["sha256_nach"] = hashlib.sha256(out.encode()).hexdigest()
json.dump(prot, open(os.path.join(HPN, "work", "datenpflege_T27.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(prot["aenderungen"], ensure_ascii=False))
