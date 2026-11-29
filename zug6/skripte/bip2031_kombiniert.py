#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BIP 2031 (Zug 6) KOMBINIERT — Entscheid der Spielleitung Z6-062 Nr. 7.

Grundlage ist die Termtabelle aus stand/zug6/aufloesung/wirtschaft_nach/ergebnis_nach.json
(Wirtschaftsjahresschritt + Nachtrag C-9 CHN, C-7, WK-1c). Zwei Terme werden ersetzt, beide
ZUSAMMEN in derselben Summe (nicht getrennt addiert):

  (1) Zivilkonto: WK-3.2 (+0,2207) faellt weg, es gilt die DW-01-Pauschale (Stand ohne SC-01,
      denkwerk-compute 02_zuteilung.md §2.4, entschieden 25.10.2026). Der Wert kommt aus dem
      Lauf von dw01.py zuteilung (Zeile »Z: Stufe n → BIP +x %/a«), dessen Aufruf in der
      Termzeile des Vorschlags steht.
  (2) Ersatzhandels-Erosion (WK-2 / C-4): Restwirkung des Massnahmenjahres 5 aus
      wk01_calc.py ersatzhandel (Beleg wirtschaft_nach/belege/wk01_ersatzhandel.txt) auf die
      laufende Sanktionszeile: CHN »EU-Strafzoelle« und EU »Indiens Sanktionen«.

Rechenweg wie ergebnis_nach.json (wirtschaft_nach.py):
  rate_pp   = Summe der Terme art rate/niveau-impuls (auf 4 Stellen)
  niveau_pp = Summe der Terme art niveau
  delta_rate   = round(BIP_2030 * rate_pp / 100, 4)
  delta_niveau = round(BIP_2030 * niveau_pp / 100, 4)
  BIP_2031     = BIP_2030 + delta_rate + delta_niveau
Erhaltungssatz: BIP_2030 = Buchungssumme vorher; BIP_2031 = BIP_2030 + neue Buchungen.

    python3 zug6/skripte/bip2031_kombiniert.py --stand <stand>     Tabelle + Beleg-JSON
"""
import argparse, glob, json, os, re, subprocess, sys

DW01 = sorted(glob.glob("/root/.claude/skills/synced/*/denkwerk-compute/scripts/dw01.py"))[0]
ZIVIL_ALT = "Zivilkonto Z-Stufe 2 (WK-3.2"
EROSION = {"china": "EU-Strafzoelle E-Autos", "eu": "Indiens Sanktionen (C-4 unilateral"}
MASSNAHMENJAHR = 5     # alle Sanktionszeilen seit BIP 2027 -> 2031 = Massnahmenjahr 5 (empfehlung_sens.py)


def _dw01_pauschale(notiz, stand_dir):
    """Fuehrt den dw01-Aufruf aus der Termnotiz gegen den Stand aus und liest die Z-Zeile."""
    m = re.search(r"dw01\.py zuteilung (.*?) --gamestate=\S+", notiz)
    if not m:
        raise SystemExit("dw01-Aufruf in der Termnotiz nicht gefunden: " + notiz)
    argv = [sys.executable, DW01, "zuteilung"] + m.group(1).split() + [
        "--gamestate=" + os.path.join(stand_dir, "gamestate.json")]
    out = subprocess.run(argv, capture_output=True, text=True, check=True).stdout
    z = re.search(r"Z: Stufe (\d+) → BIP \+([0-9.]+) %/a", out)
    if not z or "ohne SC-01" not in out:
        raise SystemExit("dw01 zuteilung: Z-Zeile ohne Pauschale oder Stand mit SC-01:\n" + out)
    return float(z.group(2)), int(z.group(1)), " ".join(os.path.basename(a) if a == DW01 else a for a in argv[1:]), \
        [l for l in out.splitlines() if l.startswith("RESULT")][0]


def rechne(stand_dir):
    wn = os.path.join(stand_dir, "zug6", "aufloesung", "wirtschaft_nach")
    E = json.load(open(os.path.join(wn, "ergebnis_nach.json"), encoding="utf-8"))["ergebnis"]
    eh = json.loads(open(os.path.join(wn, "belege", "wk01_ersatzhandel.txt"), encoding="utf-8").read())
    rest = {p["zug"]: p["restwirkung"] for p in eh["pfad"]}[MASSNAHMENJAHR]
    es = json.load(open(os.path.join(stand_dir, "erde01_state_schwarzesee.json"), encoding="utf-8"))
    summe = {}
    for b in es["truth"]["buchungen"]:
        if b["konto"] == "bip_bio_usd":
            summe[b["fraktion"]] = round(summe.get(b["fraktion"], 0.0) + b["delta"], 6)
    out = {"schema": "bip2031_kombiniert/1", "zug": 6, "jahr": 2031,
           "entscheid": "Z6-062 Nr. 7 — Glaettung ab 2031 weiter (nicht rueckbuchen); Zivilkonto-Pauschale "
                        "(ohne SC-01) UND Ersatzhandels-Erosion (Restwirkung ab 2031) zusammen",
           "quelle": "stand/zug6/aufloesung/wirtschaft_nach/ergebnis_nach.json",
           "erosion": {"mechanik": eh["mechanik"], "massnahmenjahr": MASSNAHMENJAHR, "restwirkung": rest,
                       "beleg": "wirtschaft_nach/belege/wk01_ersatzhandel.txt (wk01_calc.py ersatzhandel)"},
           "bloecke": {}}
    for blk in ("china", "eu", "indien"):
        e = E[blk]
        alt = e["bip_2030"]
        bestand = es["truth"]["ressourcen"][blk]["bip_bio_usd"]
        if abs(bestand - alt) > 1e-9 or abs(summe[blk] - bestand) > 1e-6:
            raise SystemExit(f"{blk}: Stand {bestand} / Buchungssumme {summe[blk]} passt nicht zu BIP 2030 {alt}")
        terme, geaendert = [], []
        for t in e["terme"]:
            t = dict(t)
            if t["term"].startswith(ZIVIL_ALT):
                pp, stufe, aufruf, zeile = _dw01_pauschale(t.get("notiz", ""), stand_dir)
                geaendert.append({"term": t["term"], "pp_alt": t["pp"], "pp_neu": pp})
                t.update(term=f"Zivilkonto Z-Stufe {stufe} — DW-01-Pauschale (ohne SC-01, ersetzt WK-3.2 +{t['pp']})",
                         pp=pp, aufruf=aufruf, regel="denkwerk-compute 02_zuteilung.md §2.4 (entschieden 25.10.2026); Z6-062 Nr. 7",
                         notiz=zeile)
            elif blk in EROSION and t["term"].startswith(EROSION[blk]):
                pp = round(t["pp"] * rest, 4)
                geaendert.append({"term": t["term"], "pp_alt": t["pp"], "pp_neu": pp})
                t.update(term=t["term"] + f" × Restwirkung {rest} (Ersatzhandels-Erosion, Massnahmenjahr {MASSNAHMENJAHR})",
                         pp=pp, regel=t["regel"] + "; WK-2 Ersatzhandel (C-4-Erosion) wk01_calc.py ersatzhandel; Z6-062 Nr. 7",
                         notiz=f"Rohwert {t['pp']} × {rest} = {pp}")
            terme.append(t)
        rate = round(sum(t["pp"] for t in terme if t["art"] in ("rate", "niveau-impuls")), 4)
        niveau = round(sum(t["pp"] for t in terme if t["art"] == "niveau"), 4)
        d_rate = round(alt * rate / 100, 4)
        d_niv = round(alt * niveau / 100, 4)
        neu = round(alt + d_rate + d_niv, 4)
        out["bloecke"][blk] = {
            "bip_2030": alt, "buchungssumme_2030": summe[blk], "rate_pp": rate, "niveau_pp": niveau,
            "summe_pp": round(rate + niveau, 4), "delta_rate": d_rate, "delta_niveau": d_niv, "bip_2031": neu,
            "vorschlag_nach": {"summe_pp": e["summe_pp"], "bip_2031": e["bip_2031"]},
            "geaendert": geaendert, "terme": terme,
            "erhaltungssatz": {"bestand_2030_gleich_buchungssumme": True,
                               "summe_neue_buchungen": round(d_rate + d_niv, 4),
                               "bip_2031_gleich_2030_plus_buchungen": abs(alt + d_rate + d_niv - neu) < 1e-9}}
    return out


def tabelle(r):
    z = []
    for blk, b in r["bloecke"].items():
        z.append(f"\n{blk}: BIP 2030 {b['bip_2030']} (= Buchungssumme {b['buchungssumme_2030']})")
        for t in b["terme"]:
            z.append(f"  {t['pp']:+9.4f}  [{t['art']}] {t['term']}")
        z.append(f"  Summe Rate {b['rate_pp']:+.4f} Pp · Niveau {b['niveau_pp']:+.4f} Pp -> "
                 f"Δ {b['delta_rate']:+.4f} {b['delta_niveau']:+.4f} -> BIP 2031 {b['bip_2031']} "
                 f"(Vorschlag nach: {b['vorschlag_nach']['bip_2031']})")
    return "\n".join(z)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stand", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "stand"))
    a = ap.parse_args()
    r = rechne(os.path.abspath(a.stand))
    ziel = os.path.join(os.path.abspath(a.stand), "zug6", "aufloesung", "wirtschaft_kombiniert")
    os.makedirs(ziel, exist_ok=True)
    json.dump(r, open(os.path.join(ziel, "bip2031_kombiniert.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(tabelle(r))
    print("\nBeleg:", os.path.join(ziel, "bip2031_kombiniert.json"))


if __name__ == "__main__":
    main()
