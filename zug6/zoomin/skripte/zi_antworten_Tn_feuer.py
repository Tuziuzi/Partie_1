#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_Tn_feuer.py — Luft-Luft-Worksheets der Feuerphasen (ZI-2031-01, Befehlsrunde 6), NUR SPIELLEITUNG.
Gerufen ueber zi_antworten_Tn.py <n> feuer (Phase geplantes_feuer / reaktionsfeuer). Wuerfe ueber resolve_turn.py
nachwurf (Journal des Zuges), wie zi_antworten_kampf.py.

Kriterien Z6-ZI-21 [S] (RULES-GAP OF-HPN-01 Nr. 30, 31, 50; OF-HPN-137), fest fuer alle Seiten gleich:
  K-AAM2 Schritt 6 Gegenmittel (Tafel Sucher-Gen × ECM-Gen fehlt; Wortlaut »Modifiers from −0.5 to −5.5 depending on
         seeker gen vs ECM gen match«): Sucher-Gen > ECM-Gen -> −0,5 (Tafelende); gleich -> −3,0 (Mitte der Spanne);
         Sucher-Gen < ECM-Gen -> −5,5 (Tafelende); Ziel ohne ECM -> 0.
  K-AAM3 Schritt 5 Signatur (Werte fehlen): 0 (wie K-A6 fuer Flugkoerper). Schritt 8 AAM-Tafel (nur Endpunkte):
         linear zwischen den Endpunkten, abgerundet — Einzelschuss −4,5: 1 % bis +5,5: 85 %, Zweiersalve 2 % bis 95 %;
         ausserhalb der Spanne die Endwerte.
  K-AAM4 AAM-Reichweite (OF-HPN-137): Lesart »aspekt« — »Receding target (tail chase)« = Fahrtanteil des Ziels vom
         Schuetzen weg > 0; »Closing … combined« nur bei Annaeherung des Ziels.
  K-AAM5 Treffer: Ziel ist eine Gruppe; ein Treffer der Salve trifft ein Flugzeug der Gruppe (Datensatz an
         master_plot.treffer, Wirkung DMG-17).
"""
import json
import math
import os
import subprocess
import sys

import zi_antworten_Tn as Z

AU, AS, N = Z.AU, Z.AS, Z.N
RT = os.path.join("/root/.claude/skills/synced/2c0e114f-f980-4879-be59-84347099c9f5_db129feb-ec7e-452e-ac0f-412f398c1773",
                  "harpoon5-game-master", "scripts", "resolve_turn.py")
AAMR = "references/movement.md » ### AAM Range Modifiers (outside dogfight)"
AAMT = ("references/combat-air.md » ## 2. AAM Attacks (8-Step); references/combat-surface.md » ### AAM Attack Table; "
        "references/combat-surface.md » ### AAM Countermeasures")


def gen(s):
    import re
    m = re.search(r"(\d)", str(s or ""))
    return int(m.group(1)) if m else None


def nachwurf(nw, ws):
    args = [sys.executable, RT, "nachwurf", "--zug", str(N), "--id", nw["id"], "--mechanik", nw["mechanik"],
            "--funktion", nw["funktion"], "--args", json.dumps(nw.get("args") or []), "--zweck", nw["zweck"],
            "--regel-ref", nw["regel_ref"], "--worksheet", ws, "hpn_gamestate.json"]
    r = subprocess.run(args, capture_output=True, text=True, cwd=Z.HPN)
    if r.returncode != 0:
        raise SystemExit(f"nachwurf {nw['id']}: rc {r.returncode} {r.stdout[-600:]} {r.stderr[-600:]}")
    jid = f"T{N}-NW-{nw['id']}"
    for l in open(os.path.join(Z.WORK, f"journal_T{N}.jsonl"), encoding="utf-8"):
        e = json.loads(l)
        if e.get("id") == jid and e.get("art") == "wurf":
            rv = e["rueckgabe"]
            return jid, int(rv[0] if isinstance(rv, list) else rv), e["raw"]
    raise SystemExit(f"kein Journaleintrag {jid}")


def chance(mi, salve):
    lo, hi = (2, 95) if salve == 2 else (1, 85)
    mi = max(-4.5, min(5.5, mi))
    return int(math.floor(lo + (hi - lo) * (mi + 4.5) / 10.0))


def reichweite(w):
    pr = w["entwurf"]["pruefung"]
    rw, inn = [], True
    for ziel, p in pr.items():
        v = next(x for x in p["varianten"] if x["lesart"] == "aspekt")
        inn = inn and v["innerhalb"]
        rw.append(f"{ziel}: Abstand {p['abstand_nmi']} nm, Fahrtanteil des Ziels vom Schuetzen weg "
                  f"{p['relativ']['ziel_weg']} kn (> 0 = Heckjagd) -> Lesart aspekt: Faktoren {v['faktoren']}, wirksam "
                  f"{v['reichweite_nmi']} nm -> {'in Reichweite' if v['innerhalb'] else 'ausser Reichweite'}")
    rid = w["eingaben"]["angriff"]
    if inn:
        raise SystemExit(f"{w['id']}: Lesart aspekt ergibt in Reichweite — Statuswechsel braucht Handweg")
    return {"id": w["id"], "deltas": [{"pfad": f"master_plot.luftangriffe.{rid}.lesart_excon",
                                       "neu": "ausser Reichweite nach K-AAM4 (Lesart aspekt), kein Schuss, kein Verbrauch"}],
            "regel_ref": AAMR + "; OF-HPN-137; Kriterium K-AAM4 (Z6-ZI-21) [S]",
            "rechenweg": "K-AAM4: " + "; ".join(rw) + ". Kein Abschuss, Bestand unveraendert (Verbrauch erst bei im_ziel, AIR-11)."}


def angriff(w):
    e = w["entwurf"]
    rid, ziel = w["eingaben"]["angriff"], w["eingaben"]["ziel"]
    rec = next(r for r in AS["master_plot"]["luftangriffe"] if r["id"] == rid)
    su, zu = AU[rec["einheit"]], AU[ziel]
    wv = su["weapons"][rec["waffe"]]
    mi0 = e["missile_index"]
    if mi0["min"] != mi0["max"]:
        raise SystemExit(f"{w['id']}: Missile Index mit Varianten {mi0} — Handweg")
    sg = gen(wv.get("gen")) or e["schritt6_gegenmittel"].get("sucher_gen")
    eg = gen(e["schritt6_gegenmittel"].get("ecm_ziel"))
    if eg is None:
        gm = 0.0
    elif sg > eg:
        gm = -0.5
    elif sg == eg:
        gm = -3.0
    else:
        gm = -5.5
    mi = float(mi0["min"]) + 0.0 + gm
    p = chance(mi, int(e["salve"]))
    nw = e["nachwuerfe"][0]
    jid, wurf, raw = nachwurf(nw, w["id"])
    treffer = wurf <= p
    teile = mi0["varianten"][0]["teile"]
    rw = (f"{rec['einheit']} -> {ziel} ({wv.get('name')}, Salve {e['salve']}): Schritte 1-4, 7 (Resolver) {teile} = "
          f"{mi0['min']}; K-AAM3 Schritt 5 Signatur ({e['schritt5_signatur']['signature_radar']}, Gruppe "
          f"{e['schritt5_signatur']['anzahl']}) 0; K-AAM2 Schritt 6 Sucher Gen {sg} gegen ECM "
          f"»{e['schritt6_gegenmittel'].get('ecm_ziel')}« -> {gm:+.1f}; Missile Index {mi:+.1f}; K-AAM3 Schritt 8 "
          f"{'Zweiersalve 2-95' if e['salve'] == 2 else 'Einzelschuss 1-85'} % linear -> {p} %. Wurf {raw} "
          f"-> {'TREFFER' if treffer else 'kein Treffer'} (<= {p}).")
    d = []
    if treffer:
        tv = e["treffer_vorlage"]
        d.append({"pfad": tv["pfad"], "neu": tv["neu"]})
        rw += " K-AAM5: ein Flugzeug der Gruppe getroffen -> Datensatz master_plot.treffer (Wirkung DMG-17)."
    return {"id": w["id"], "deltas": d, "regel_ref": AAMT + "; Kriterien K-AAM2/K-AAM3/K-AAM5 (Z6-ZI-21) [S], "
                                                         "RULES-GAP OF-HPN-01 Nr. 30, 31, 50",
            "rechenweg": rw, "wurf_beleg": [jid], "ergebnis": f"{rid}: {'Treffer' if treffer else 'verfehlt'}"}


DMG = ("advanced-air-operations:SKILL.md » ## Aircraft Damage Resolution (Optional Rule) » ### Default vs. Optional System "
       "»Default: Any solid hit removes aircraft from play« (Optionalregel nicht aktiv); SKILL.md » ## 9. DAMAGE RESOLUTION "
       "SUMMARY")
_VERLUST = {}


def schaden(w):
    """DMG-17 Luftfahrzeug: Grundregel »any solid hit removes aircraft from play« -> ein Flugzeug der Gruppe verloren;
    die Waffen dieses Flugzeugs (Bestand je Flugzeug = Bestand / Zahl zu Zugbeginn) gehen mit verloren."""
    t = w["eingaben"]["treffer"]
    uid = w["eingaben"]["einheit"]
    u = AU[uid]
    blk = "red" if u["side"] == "RED" else "blue"
    n0 = int(u.get("anzahl") or 1)
    weg = _VERLUST.get(uid, 0)
    rest = n0 - weg - 1
    _VERLUST[uid] = weg + 1
    d = [{"pfad": f"{blk}.units.{uid}.anzahl", "delta": -1}]
    rw = [f"Treffer {t['id']} ({t['waffe']}, Wurf {t['wurf_beleg'][0]}) auf {uid}: Grundregel ohne Optionalregel -> ein "
          f"Flugzeug abgeschossen; Gruppe {n0 - weg} -> {rest}."]
    for k, wv in (u.get("weapons") or {}).items():
        r0 = wv.get("remaining")
        if isinstance(r0, int) and r0 > 0 and n0 > 0:
            je = r0 // n0
            if je:
                d.append({"pfad": f"{blk}.units.{uid}.weapons.{k}.remaining", "delta": -je})
                rw.append(f"{k}: {je} mit dem Flugzeug verloren (Bestand {r0} / {n0} Flugzeuge zu Zugbeginn).")
    if rest <= 0:
        d.append({"pfad": f"{blk}.units.{uid}.status", "neu": "DESTROYED"})
        rw.append(f"{uid}: letzte Maschine abgeschossen -> Status DESTROYED.")
    return {"id": w["id"], "deltas": d, "regel_ref": DMG, "rechenweg": " ".join(rw), "wurf_beleg": list(t["wurf_beleg"]),
            "ergebnis": f"{uid}: 1 Flugzeug abgeschossen (Rest {rest})"}


def antworten():
    fertig = set()
    p = os.path.join(Z.WORK, f"antworten_T{N}.json")
    if os.path.exists(p):
        fertig = {a["id"] for a in Z.jl(p)["antworten"]}
    A = []
    for w in Z.WS["worksheets"]:
        if w["status"] != "offen" or w["id"] in fertig:
            continue
        if w["typ"] == "aam_reichweite":
            A.append(reichweite(w))
        elif w["typ"] == "aam_angriff":
            A.append(angriff(w))
        elif w["typ"] == "schaden_luftfahrzeug":
            A.append(schaden(w))
    return A
