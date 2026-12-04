#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_altjournal.py — ZI-2031-01: Altjournal der Harpoon-Zuege 1-4 ins Journalformat von resolve_turn.py.

NUR NACHRECHNEN, NIE NEU WUERFELN (Z6-ZI-08, Z6-065). Liest das Wurfprotokoll vault/wuerfe_ZI.json (93 Wuerfe,
Muster K13/E46 random.Random(f"{seed}|{zweck}")) und schreibt je Harpoon-Zug n eine Datei
<work>/journal_T<n>_alt.jsonl im Format von harpoon5-game-master:references/resolver.md » 3. (art wurf: mechanik,
cmd, funktion, eingaben, raw, rueckgabe, quelle, seed, zweck, regel_ref).

Nachrechnung je Wurf:
  * 1W100 (87 Wuerfe): h5_dice.gewuerfelt("roll_d100", [zweck], seed=<alter Seed>, zweck=<alter Zweck>) — derselbe
    Generator random.Random(f"{seed}|{zweck}") wie die Handskripte (zi_harpoon_zug.py/zi_harpoon_taktisch.py
    wurf(): randint(1, 100)); damit ist auch `resolve_turn.py replay` auf einer Kopie moeglich.
  * GG-01-Doktrinvarianz (6 Wuerfe): gg01.py doktrin --profil <p> --spiel harpoon --seed <s> --offen, Feld »versatz«.
Abweichung = Befund (Zeile art befund im Journal des Zugs, Ausgabe rc 1). Keine Buchung, kein Spielstand.

Aufruf:
  python3 zi_altjournal.py --wuerfe vault/wuerfe_ZI.json --work vault/hpn/work --bundle <Skillbundle>
Ausgabe: Zaehlung »gleich x von 93«; rc 0 alles gleich, 1 Abweichung, 2 Aufruf-/Lesefehler.
Die Datei enthaelt keine Regelwerte; Wurfwerte stehen nur unter vault/ (gitignoriert).
"""
import argparse
import contextlib
import io
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True

# Zuordnung Handskript -> Registratur (harpoon5-game-master:scripts/data/registratur.json) und Phase
def einordnen(w):
    z = w["zweck"]
    if "Oberflaechenduct" in z:
        return "DET-09", "setup", "references/detection.md » ## 3. Radar Ducting (Z. 98)"
    if z.startswith("Doktrinvarianz|"):
        return "SST-07", "setup", "gg01-gegenwerk:references/regeln.md » §7 Doktrinvarianz"
    if "/ES " in z:
        return "DET-12", "detektion", "references/detection.md » ## 4. Electronic Support (ES) (Z. 116–117)"
    if "/Sonar passiv " in z:
        return "DET-20", "detektion", "references/detection.md » ### 5.3 Sonar Detection Procedure (Z. 192–218)"
    return None, "detektion", w.get("regel") or ""


def zug_von(w):
    # Seeds Z6-ZI-02: Start 20310300 (Zug 1), Harpoon-Zug n = 20310300 + n
    return 1 if w["seed"] == 20310300 else w["seed"] - 20310300


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--wuerfe", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--bundle", required=True)
    a = ap.parse_args(argv)
    scripts = os.path.join(a.bundle, "harpoon5-game-master", "scripts")
    gg01 = os.path.join(a.bundle, "gg01-gegenwerk", "scripts", "gg01.py")
    sys.path.insert(0, scripts)
    import h5_dice  # noqa: E402

    try:
        wuerfe = json.load(open(a.wuerfe, encoding="utf-8"))["wuerfe"]
    except (OSError, ValueError, KeyError) as e:
        print(f"Lesefehler: {e}")
        return 2
    os.makedirs(a.work, exist_ok=True)

    doktrin_cache = {}

    def doktrin(seed, profil):
        k = (seed, profil)
        if k not in doktrin_cache:
            out = subprocess.run([sys.executable, "-I", gg01, "doktrin", "--profil", profil, "--spiel", "harpoon",
                                  "--seed", str(seed), "--offen"], capture_output=True, text=True, cwd=a.work)
            doktrin_cache[k] = (json.loads(out.stdout), out.stdout)
        return doktrin_cache[k]

    je_zug, gleich, befunde = {}, 0, []
    for w in wuerfe:
        n = zug_von(w)
        mech, phase, regel_ref = einordnen(w)
        eid = f"T{n}-alt-{w['nr']:03d}"
        e = {"zug": n, "id": eid, "art": "wurf", "phase": phase, "mechanik": mech}
        if w["wuerfel"] == "1W100":
            with h5_dice.wache():
                rueck, raw = h5_dice.gewuerfelt("roll_d100", [w["zweck"]], {}, seed=w["seed"], zweck=w["zweck"])
            e.update({"cmd": f"h5_dice.roll_d100(*{json.dumps([w['zweck']], ensure_ascii=False)}, **{{}})",
                      "funktion": "roll_d100", "eingaben": {"args": [w["zweck"]], "kwargs": {},
                                                            "erfolg_bei": w.get("erfolg_bei")},
                      "raw": raw, "rueckgabe": rueck})
            ok = rueck == w["ergebnis"]
        else:
            profil = w["zweck"].split("|")[1]
            feld = w["zweck"].split("|")[2]
            d, roh = doktrin(w["seed"], profil)
            v = next((x for x in d["varianz"] if x["feld"] == feld), None)
            rueck = v["versatz"] if v else None
            e.update({"cmd": w.get("werkzeug"), "funktion": "extern:gg01.py doktrin",
                      "eingaben": {"profil": profil, "feld": feld, "spiel": "harpoon"},
                      "raw": json.dumps(v, ensure_ascii=False), "rueckgabe": rueck, "extern": True})
            ok = rueck == w["ergebnis"]
        e.update({"quelle": f"vault/wuerfe_ZI.json Nr. {w['nr']} · Handskript Muster K13/E46",
                  "regel_ref": regel_ref, "regel_alt": w.get("regel"), "seed": w["seed"], "zweck": w["zweck"],
                  "alt": {"ergebnis": w["ergebnis"], "erfolg": w.get("erfolg"), "erfolg_bei": w.get("erfolg_bei")},
                  "nachgerechnet": {"gleich": ok, "rueckgabe": rueck},
                  "herkunft": "Altjournal ZI-2031-01 Zuege 1-4 (29.11.2026, Handskripte); nachgerechnet, nicht neu "
                              "gewuerfelt (Z6-ZI-08)"})
        if ok:
            gleich += 1
        else:
            befunde.append((n, w["nr"], w["ergebnis"], rueck))
        je_zug.setdefault(n, []).append(e)

    for n, zeilen in sorted(je_zug.items()):
        for k, (bn, nr, alt, neu) in enumerate([b for b in befunde if b[0] == n], 1):
            zeilen.append({"zug": n, "id": f"T{n}-alt-befund-{k}", "art": "befund", "phase": "nachrechnung",
                           "mechanik": None, "text": f"Nachrechnung weicht ab: Nr. {nr}",
                           "wert": {"alt": alt, "nachgerechnet": neu}, "quelle": "zi_altjournal.py"})
        zeilen.append({"zug": n, "id": f"T{n}-alt-verwaltung", "art": "verwaltung", "phase": "nachrechnung",
                       "text": f"Altjournal Zug {n}: {len([z for z in zeilen if z['art'] == 'wurf'])} Wuerfe "
                               f"nachgerechnet, {sum(1 for z in zeilen if z['art'] == 'wurf' and z['nachgerechnet']['gleich'])} gleich",
                       "quelle": "zi_altjournal.py"})
        p = os.path.join(a.work, f"journal_T{n}_alt.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for z in zeilen:
                f.write(json.dumps(z, ensure_ascii=False) + "\n")
        print(f"{p}: {len([z for z in zeilen if z['art'] == 'wurf'])} Wuerfe")
    print(f"Altjournal: gleich {gleich} von {len(wuerfe)}; Befunde {len(befunde)}")
    for b in befunde:
        print("  BEFUND Zug %s Nr. %s: alt %r, nachgerechnet %r" % b)
    return 0 if not befunde else 1


if __name__ == "__main__":
    sys.exit(main())
