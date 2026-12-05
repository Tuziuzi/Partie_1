#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_R6_sead.py — Handweg K-F6 SEAD (YJ-91 auf TK-III) mit Abwehr der Batterien, NUR SPIELLEITUNG.
Gerufen aus zi_antworten_Tn_detektion.py (Handweg-Worksheet H-1 der Phase detektion, erstes Handweg-Worksheet nach dem
geplanten Feuer) fuer n >= 30, wenn orders_T<n>.json » befehle.CHN.sead_handweg Eintraege traegt. Der Resolver hat
keine Landzielmechanik (Luecke, Z6-ZI-19 K-GB); alle Wuerfe ueber resolve_turn.py nachwurf (Journal des Zuges, Seed
des Zuges abgeleitet, offengelegt).

Kriterien Z6-ZI-21 [S] (fest; RULES-GAP an den Tisch):
  K-SIM  Geplantes Feuer ist gleichzeitig: die YJ-91 der SEAD-Gruppe starten im geplanten Feuer desselben Zuges, auch
         wenn die Gruppe im selben geplanten Feuer abgeschossen wird (Verluste bucht DMG-17 erst im Reaktionsfeuer).
  K-TK   Abwehr der TK-III-Batterie gegen die anfliegenden YJ-91 nach dem 9-Schritt-Verfahren (combat-surface.md » 1.)
         im Handweg: (1) Erfassung beim Start (Chang Shan 3D, 108 nm [S Z6-ZI-07], YJ-91 »High Cruise«, kein
         Horizontengpass); (2) Weg je 30-s-Inkrement = 1940/120 = 16,17 nm; (3) Verzug CS Gen 5 Human = 1 Inkrement
         (Code-Gen 5 ohne 2D6-Spanne, H5-INV-2); (4) Engage ab Inkrement 1, solange der Flugkoerper noch nicht am Ziel
         ist; (8) 2 Kanaele je Batterie (Feuerleitradar-Zahl fehlt; wie K-A5 Kee Lung), je Kanal eine Zweiersalve je
         Inkrement; (9) Missile Index = ATA 3,5 (Tien Kung III) − ManRtng YJ-91 0,0 (ohne »Terminal Maneuvers«) + CS
         Gen 5 gegen Flugkoerper +1,0 + Zielfahrt 1940 kn −2 + Peilungsrate closing 0 + Signatur (VSmall, Wert fehlt) 0
         + Gegenmittel 0 = +2,5 -> Zweiersalve linear (K-A6) 67 %. Bestand 8 Starter × 4 = 32 je Batterie.
  K-ARM  Treffer YJ-91 (PRH Gen 3) auf den sendenden Emitter: 80 % (Gen 3, ohne Stoerung, Large, combat-surface.md »
         9.) − 17,5 (»Small targets reduce hit by ~15–20%«, Mitte; Radarstellung als Small) = 62 %.
  K-ARM2 Wirkung: Treffer auf das Erfassungsradar der Batterie -> Batterie »ceases function« (strike-ew-mines.md » 1.,
         DP der Batterie fehlt): Radar aus, kein eigenes Feuer bis zur Instandsetzung (nicht im Zoom-in); weitere
         Treffer werden gezaehlt (Schaden an Startern/Bedienung offen, Tischfrage).
"""
import json
import math
import os

import zi_antworten_Tn as Z
import zi_antworten_Tn_feuer as F

AU, AS, N = Z.AU, Z.AS, Z.N
INK = 1940.0 / 120.0
MI = 3.5 - 0.0 + 1.0 - 2.0 + 0.0 + 0.0 + 0.0
P_SAM = int(math.floor(2 + 93 * (MI + 4.5) / 10.0))
P_ARM = 62
CS1 = "references/combat-surface.md » ## 1. AAW — SAM Engagement (9-Step Procedure)"
CS9 = "references/combat-surface.md » ## 9. Antiship Missile Attacks"
SE1 = "references/strike-ew-mines.md » ## 1. Land Target Damage"


def nw(nid, zweck, ws, regel, mech):
    return F.nachwurf({"id": nid, "mechanik": mech, "funktion": "roll_d100", "args": [zweck], "zweck": zweck,
                       "regel_ref": regel}, ws)


def antwort(w):
    o = Z.jl(os.path.join(Z.WORK, f"orders_T{N}.json"))
    auf = o["befehle"]["CHN"].get("sead_handweg") or []
    if not auf:
        return None
    LZ = {l["id"]: l for l in AS["master_plot"]["landziele"]}
    sead = AU["CHN-AIR-J16-SEAD"]
    d, rw, bel = [], [], []
    rw.append(f"K-F6/K-SIM: CHN-AIR-J16-SEAD nach der Bewegung {sead['position_nmi']}: je Flugzeug 4 YJ-91 auf eine "
              f"sendende TK-III-Batterie (passive Loesung ES, <= 64 nm): {[(a['ziel'], a['abstand_nmi']) for a in auf]}. "
              f"K-TK: Missile Index {MI:+.1f} -> Zweiersalve {P_SAM} %; K-ARM {P_ARM} %.")
    REC = list((AS.get("_excon") or {}).get("landschlag_handweg") or [])
    n_fk = sum(a["anzahl"] for a in auf)
    d.append({"pfad": "red.units.CHN-AIR-J16-SEAD.weapons.W01_YJ_91.remaining", "delta": -n_fk})
    d.append({"pfad": "red.units.CHN-AIR-J16-SEAD._excon.gefeuert", "neu": True})
    for a in auf:
        lid = a["ziel"]
        L = LZ[lid]
        ex = L.get("_excon") or {}
        rest = int(ex.get("fk_rest", 32))
        dist = float(a["abstand_nmi"])
        wege = [round(dist - INK * i, 2) for i in range(0, 6)]
        ank = next(i for i, x in enumerate(wege) if x <= 0)
        lebend = [f"{lid[-1]}{k + 1}" for k in range(a["anzahl"])]
        salven = []
        for i in range(1, ank):
            frei = 2
            for fk in list(lebend):
                if frei <= 0 or rest < 2:
                    break
                frei -= 1
                rest -= 2
                k = len([s for s in salven if s["fk"] == fk]) + 1
                jid, wurf, raw = nw(f"SEAD-TK-{lid[4:]}-{fk}-{k}", f"TWN/{lid}/T{N}/YJ-91-{fk}/sam-salve-{k}", w["id"],
                                    CS1, "SFC-10")
                bel.append(jid)
                ab = wurf <= P_SAM
                salven.append({"fk": fk, "ink": i, "abstand": wege[i], "raw": raw, "ab": ab})
                if ab:
                    lebend.remove(fk)
        treffer = []
        for fk in lebend:
            jid, wurf, raw = nw(f"SEAD-ARM-{lid[4:]}-{fk}", f"CHN/CHN-AIR-J16-SEAD/T{N}/YJ-91-{fk}/arm-treffer-{lid}",
                                w["id"], CS9 + "; Kriterium K-ARM", "SFC-22")
            bel.append(jid)
            treffer.append((fk, raw, wurf <= P_ARM))
        n_tr = sum(1 for t in treffer if t[2])
        rw.append(f"{lid} ({L['bezeichnung']}): 4 YJ-91 aus {dist} nm, Abstand je Inkrement {wege} -> Ankunft im Inkrement "
                  f"{ank}; Engage ab Inkrement 1 (Verzug 1): " + ("; ".join(
                      f"Salve auf {s['fk']} Inkrement {s['ink']} ({s['abstand']} nm) {s['raw']} -> "
                      f"{'abgeschossen' if s['ab'] else 'verfehlt'}" for s in salven) or "keine Salve (Ankunft vor der "
                                                                                        "Engage-Marke)")
                  + "; Endanflug: " + ("; ".join(f"{fk} {raw} -> {'TREFFER' if t else 'verfehlt'}" for fk, raw, t in treffer)
                                       or "kein Flugkoerper mehr") + f". Treffer {n_tr}.")
        d.append({"pfad": f"master_plot.landziele.{lid}._excon.fk_rest", "neu": rest})
        if n_tr:
            d += [{"pfad": f"master_plot.landziele.{lid}.radar_on", "neu": False},
                  {"pfad": f"master_plot.landziele.{lid}.emcon", "neu": "PASSIVE"},
                  {"pfad": f"master_plot.landziele.{lid}._excon.status",
                   "neu": f"AUSSER FUNKTION (K-ARM2: Erfassungsradar zerstoert, {n_tr} Treffer YJ-91, Zug {N})"},
                  {"pfad": f"master_plot.landziele.{lid}._excon.radar_on", "neu": False}]
            rw.append(f"K-ARM2: {lid} Erfassungsradar zerstoert -> ausser Funktion, Radar aus; {n_tr} Treffer gezaehlt.")
        REC.append({
            "zug": N, "phase": "geplantes_feuer", "ziel": lid, "waffe": "YJ-91", "angreifer": "CHN-AIR-J16-SEAD",
            "abgefeuert": a["anzahl"], "abgeschossen": sum(1 for s in salven if s["ab"]), "treffer": n_tr,
            "sam_verbraucht": 2 * len(salven), "wirkung": "ausser Funktion (K-ARM2)" if n_tr else "ohne Wirkung",
            "wurf_beleg": [b for b in bel if lid[4:] in b]})
    d.append({"pfad": "_excon.landschlag_handweg", "neu": REC})
    return {"id": w["id"], "deltas": d,
            "regel_ref": "SKILL.md » ### 3.3 Transitioning; " + CS1 + "; " + CS9 + "; " + SE1 +
                         "; Kriterien K-SIM/K-TK/K-ARM/K-ARM2 (Z6-ZI-21) [S]; RULES-GAP Landziel-Mechanik",
            "rechenweg": "ZUG-04: Kampfhandlung nicht abgeklungen -> weiter taktische Zuege. HANDWEG SEAD: " + " ".join(rw),
            "wurf_beleg": bel}
