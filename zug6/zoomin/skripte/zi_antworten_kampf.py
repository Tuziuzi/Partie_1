#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_kampf.py — Kampf-Worksheets der Befehlsrunde 5 (ZI-2031-01), NUR SPIELLEITUNG. Gerufen aus
zi_antworten_Tn_bewegung.py (Phase bewegung). Alle Wuerfe ueber resolve_turn.py nachwurf (Journal des Zuges).

AAW SAM gegen Flugkoerper (aaw_bekaempfung, SFC-01..10), Kriterien K-A2..K-A7 (Z6-ZI-17) [S] — die Tafeln SFC-05..07,
SFC-09 und das Innere der AAM-Angriffstafel fehlen (OF-HPN-01 Nr. 27-31); RULES-GAP an den Tisch, bis dahin:
  K-A2 Schritt 1: Erfassung = Radarhorizont 1,23 × (√ft Antenne + √ft Ziel); Antenne Klasse B 30 m (detektion.json »
       hoehen«); Flugkoerper »VLow Cruise« ohne Hoehenwert -> Bandmitte Very Low 40,5 m (wie Medium = Bandmitte 4750 m).
  K-A3 Schritt 2/4: Bogey in 30-s-Inkrementen (Weg linear zwischen Abstand zu Beginn und Ende der Bewegung, Entwurf);
       Engage-Marke = Inkrement der Erfassung + Verzug aus dem Wurf SFC-02 dieses Falls.
  K-A4 Schritt 6: Flugkoerper mit Kurs auf das Schiff = Closing (0,0).
  K-A5 Schritt 8: Kanaele = Feuerleitradare des Blatts (Kee Lung »fire_control=2 F/A SPG-51D«), je Inkrement eine
       Salve je Kanal; Ziel achteraus/voraus (relative Peilung < 45 Grad bzw. > 135 Grad) -> nur ein Radar traegt.
  K-A6 Schritt 9: Missile Index = ATA − ManRtng(Flugkoerper; Wert fehlt, ohne Merkmal »Terminal Maneuvers« 0,0) + CS
       (Gen 5 gegen Flugkoerper +1,0) + Zielfahrt (594 kn: 0) + Peilungsrate (0) + Signatur (Wert fehlt, 0) +
       Gegenmittel (Flugkoerper ohne ECM: 0); Zweiersalve linear zwischen den Endpunkten der Tafel (−4,5 -> 2 %,
       +5,5 -> 95 %), gerundet ab.
  K-A7 Salve 2 SM (S9 »Je Ziel zwei Flugkoerper, dann beobachten, dann erneut«), Mindestreichweite 3 nm; Verbrauch aus
       dem Starter mit dem Bogen zum Ziel (achteraus Mk26 achtern W05, sonst W04 zuerst).
"""
import json
import math
import os
import subprocess
import sys

import zi_antworten_Tn as Z
import zi_geo as G

AU, AS, N = Z.AU, Z.AS, Z.N
RT = os.path.join("/root/.claude/skills/synced/2c0e114f-f980-4879-be59-84347099c9f5_db129feb-ec7e-452e-ac0f-412f398c1773",
                  "harpoon5-game-master", "scripts", "resolve_turn.py")
CS1 = "references/combat-surface.md » ## 1. AAW — SAM Engagement (9-Step Procedure)"
VLOW_MITTE_M = 40.5
ANTENNE_M = {"A": 40, "B": 30, "C": 20, "D": 12, "E": 6, "F": 6, "G": 6}
KANAELE = {"TWN-DDG-1": 2, "TWN-DDG-2": 2, "TWN-FFG-1": 1, "TWN-FFG-2": 1}
_CACHE = {}


def horizont_nmi(h1_m, h2_m):
    return 1.23 * (math.sqrt(h1_m * 3.28084) + math.sqrt(h2_m * 3.28084))


def nachwurf(nid, zweck, ws, regel, mechanik="SFC-10", funktion="roll_d100", args_=None):
    args = [sys.executable, RT, "nachwurf", "--zug", str(N), "--id", nid, "--mechanik", mechanik, "--funktion",
            funktion, "--args", json.dumps(args_ if args_ is not None else [zweck]), "--zweck", zweck, "--regel-ref", regel,
            "--worksheet", ws,
            "hpn_gamestate.json"]
    r = subprocess.run(args, capture_output=True, text=True, cwd=Z.HPN)
    if r.returncode != 0:
        raise SystemExit(f"nachwurf {nid}: rc {r.returncode} {r.stdout[-800:]} {r.stderr[-800:]}")
    jid = f"T{N}-NW-{nid}"
    for l in open(os.path.join(Z.WORK, f"journal_T{N}.jsonl"), encoding="utf-8"):
        e = json.loads(l)
        if e.get("id") == jid and e.get("art") == "wurf":
            rv = e["rueckgabe"]
            return jid, int(rv[0] if isinstance(rv, list) else rv), e["raw"]
    raise SystemExit(f"nachwurf {nid}: kein Journaleintrag {jid}")


def p_salve2(mi):
    return int(math.floor(2 + (95 - 2) * (mi + 4.5) / 10.0))


def aaw_plan(ws_alle):
    """Alle AAW-Faelle des Zuges je Schiff ordnen, Salven planen und wuerfeln -> {ws_id: antwort}."""
    faelle = {}
    for w in ws_alle:
        e = w["entwurf"]
        bef = w["aufgabe"].split("(")[1].split(")")[0]          # »TWN-DDG-1 → FK-…«
        sid, fk = [x.strip() for x in bef.split("→")]
        faelle.setdefault(sid, []).append((fk, w))
    antworten = {}
    for sid, liste in faelle.items():
        s = AU[sid]
        ant = ANTENNE_M.get(str(s.get("size_class") or "B")[0], 30)
        H = horizont_nmi(ant, VLOW_MITTE_M)
        liste.sort(key=lambda x: x[0])
        fk0 = next(m for m in AS["master_plot"]["missiles_in_flight"] if m["id"] == liste[0][0])
        peil = G.kurs(s["position_nmi"], fk0["position_nmi"])
        rel = abs(((peil - float(s.get("course_deg") or 0)) + 180) % 360 - 180)
        kan = KANAELE.get(sid, 1) if 45 <= rel <= 135 else 1
        st = {}
        for fk, w in liste:
            e = w["entwurf"]
            a0, a1 = float(e["abstand_nmi"]), float(e["abstand_ende_nmi"])
            inc = float(e["schritte"]["2"]["inkrement_nmi"])
            # Weg je 30-s-Inkrement = Fahrt/120 (Schritt 2); der Flugkoerper endet am Ziel (Ankunft), sonst linear zum Ende
            if a1 <= 0.5:
                d = [max(0.0, a0 - inc * i) for i in range(7)]
            else:
                d = [a0 + (a1 - a0) * i / 6.0 for i in range(7)]
            erf = next((i for i in range(1, 7) if d[i] <= H), None)
            verzug = int(e["schritte"]["3"]["verzug"] or 0)
            st[fk] = {"w": w, "d": d, "erf": erf, "engage": None if erf is None else erf + verzug, "verzug": verzug,
                      "wurf_verzug": e["schritte"]["3"]["wurf"], "salven": [], "tot": False}
        mi = 3.0 - 0.0 + 1.0 + 0.0 + 0.0 + 0.0 + 0.0
        p = p_salve2(mi)
        wk_folge = ["W05_RIM_66L_SM2MR_Blk_IIIA", "W04_RIM_66L_SM2MR_Blk_IIIA"] if rel > 90 else \
            ["W04_RIM_66L_SM2MR_Blk_IIIA", "W05_RIM_66L_SM2MR_Blk_IIIA"]
        if sid.startswith("TWN-FFG"):
            wk_folge = ["W01_RIM_66E_SM1MR_Blk_VI"]
        bestand = {k: int((s["weapons"].get(k) or {}).get("remaining") or 0) for k in wk_folge}
        for i in range(1, 7):
            frei = kan
            for fk, x in sorted(st.items()):
                if frei <= 0:
                    break
                if x["tot"] or x["engage"] is None or i < x["engage"] or x["d"][i] < 3.0 or x["d"][i] <= 0.0:
                    continue
                wk = next((k for k in wk_folge if bestand[k] >= 2), None)
                if wk is None:
                    break
                bestand[wk] -= 2
                frei -= 1
                k = len(x["salven"]) + 1
                nid = f"T{N}-bewegung-TWN-AAW-{sid[4:]}-{fk[3:]}-salve-{k}"
                zweck = f"TWN/AAW-{sid[4:]}-{fk[3:]}/T{N}/bewegung/sam-salve-{k}"
                jid, wurf, raw = nachwurf(nid, zweck, x["w"]["id"], CS1)
                treffer = wurf <= p
                x["salven"].append({"inkrement": i, "abstand_nmi": round(x["d"][i], 2), "waffe": wk, "wurf": wurf,
                                    "jid": jid, "raw": raw, "abschuss": treffer})
                if treffer:
                    x["tot"] = True
        for fk, x in st.items():
            w = x["w"]
            dl, belege, rw = [], [], []
            rw.append(f"K-A2: Erfassung {sid} gegen {fk}: Horizont 1,23 × (√{ant} m + √{VLOW_MITTE_M} m in ft) = "
                      f"{H:.2f} nmi; Abstand je Inkrement {[round(v, 2) for v in x['d']]} -> erfasst im Inkrement "
                      f"{x['erf']}. K-A3: Verzug {x['verzug']} (Wurf {x['wurf_verzug']}) -> Engage-Marke Inkrement "
                      f"{x['engage']}. K-A5: relative Peilung {rel:.0f} Grad -> {kan} Kanal/Kanaele. K-A6: Missile Index "
                      f"3,0 − 0,0 + 1,0 + 0 + 0 + 0 + 0 = {mi:.1f} -> Zweiersalve {p} % (linear zwischen 2 % bei −4,5 "
                      f"und 95 % bei +5,5).")
            for sv in x["salven"]:
                dl.append({"pfad": f"blue.units.{sid}.weapons.{sv['waffe']}.remaining", "delta": -2})
                belege.append(sv["jid"])
                rw.append(f"Salve im Inkrement {sv['inkrement']} ({sv['abstand_nmi']} nmi, {sv['waffe']}): "
                          f"{sv['raw']} -> {'ABSCHUSS' if sv['abschuss'] else 'kein Treffer'} (<= {p}).")
                if sv["abschuss"]:
                    band = "Short" if sv["abstand_nmi"] <= 15 else ("Medium 1" if sv["abstand_nmi"] <= 30 else "Medium 2")
                    dl += [{"pfad": f"master_plot.missiles_in_flight.{fk}.flugstatus", "neu": "abgeschossen"},
                           {"pfad": f"master_plot.missiles_in_flight.{fk}.abschuss",
                            "neu": {"zug": N, "phase": "bewegung", "band": band, "waffe_art": "sam", "einheit": sid,
                                    "inkrement": sv["inkrement"], "wurf": sv["jid"]}}]
            if not x["salven"]:
                rw.append("Keine Salve in diesem Zug (Engage-Marke nicht erreicht oder Kanaele belegt).")
            a = {"id": w["id"], "deltas": dl,
                 "regel_ref": CS1 + "; references/combat-surface.md » ### AAM Attack Table; references/combat-surface.md "
                              "» ### Combat System Modifier (for Missile Index); references/combat-surface.md » ### Target "
                              "Speed Modifier; references/combat-surface.md » ### Bearing Rate; Kriterien K-A2..K-A7 "
                              "(zi_antworten_kampf.py, Z6-ZI-17) [S], RULES-GAP OF-HPN-01 Nr. 27-31",
                 "rechenweg": " ".join(rw)}
            if belege:
                a["wurf_beleg"] = belege
                a["ergebnis"] = "; ".join(f"{fk}: {'abgeschossen' if sv['abschuss'] else 'verfehlt'} (Inkrement "
                                          f"{sv['inkrement']})" for sv in x["salven"])
            antworten[w["id"]] = a
    return antworten


CS2 = "references/combat-surface.md » ## 2. CIWS (Close-In Weapons Systems)"
CS5 = "references/combat-surface.md » ## 5. Air Defense Gunnery"
CS9 = "references/combat-surface.md » ## 9. Antiship Missile Attacks"


def fk(fid):
    return next(m for m in AS["master_plot"]["missiles_in_flight"] if m["id"] == fid)


def aa_staerke(m):
    """K-C1 [S]: CIWS-Treffer nach der AA-Strength-Tafel (combat-surface.md » 5.), Tafel CIWS fehlt (OF-HPN-01 Nr. 32)."""
    kts = float(m.get("fahrt_kts") or 0)
    sp = +1 if kts < 660 else (0 if kts < 760 else (-1 if kts < 1320 else (-2 if kts < 1980 else -4)))
    sig = {"Large": 1, "Medium": 0, "Small": 0, "VSmall": -1, "VSm": -1, "Stealthy": -2}.get(str(m.get("signatur") or
                                                                                                    "VSmall"), -1)
    man = -1 if "endmanoever" in (m.get("merkmale") or []) else +1
    return sp, sig, man


SAM_TOT = set()


def ciws_plan(ws_alle):
    out = {}
    je_schiff = {}
    for w in ws_alle:
        f = w["eingaben"]["fall"]
        sid = next(u for u in ("TWN-DDG-1", "TWN-DDG-2", "TWN-FFG-1", "TWN-FFG-2") if u in f)
        fid = "FK-" + f.split("FK-")[1].split()[0].split("/")[0] if "FK-" in f else None
        je_schiff.setdefault(sid, []).append((fid, w))
    for sid, liste in je_schiff.items():
        s = AU[sid]
        wk = next(k for k, w in s["weapons"].items() if "Phalanx" in str(w.get("name")))
        base = float(s["weapons"][wk].get("aa") or 0)
        schuesse = 2            # K-C2 [S]: eine Phalanx-Anlage traegt (Bogen PA/SW), 2 Schuss je Inkrement im PD-Band
        liste.sort(key=lambda x: -float(fk(x[0]).get("fahrt_kts") or 0))
        rest = schuesse
        for fid, w in liste:
            m = fk(fid)
            if fid in SAM_TOT or m.get("flugstatus") != "unterwegs":
                out[w["id"]] = {"id": w["id"], "deltas": [], "regel_ref": CS2,
                                "rechenweg": f"{fid} bereits von SAM abgeschossen bzw. nicht mehr im Flug — kein CIWS-Fall."}
                continue
            sp, sig, man = aa_staerke(m)
            st = base + 0 + sp + sig + 0 + man + 0
            p = int(math.floor(2 + (90 - 2) * max(0.0, st) / 10.6))
            dl, bel, rw = [], [], [f"K-C1 [S]: AA-Strength {base} (Blatt aa) + CS Gen 5 0 + Fahrt {m.get('fahrt_kts')} kn "
                                   f"{sp:+d} + Signatur {m.get('signatur')} {sig:+d} + Hoehe VLow 0 + nicht manoevrierend "
                                   f"{man:+d} + Closing 0 = {st:.2f} -> {p} % (linear 0,0 -> 2 %, 10,6 -> 90 %). K-C2: "
                                   f"{schuesse} Schuss je Inkrement im PD-Band fuer {sid}, in der Reihenfolge der Ankunft."]
            k = 0
            while rest > 0:
                rest -= 1
                k += 1
                nid = f"T{N}-CIWS-{sid[4:]}-{fid[3:]}-{k}"
                jid, wurf, raw = nachwurf(nid, f"{sid}/{fid}/T{N}/ciws-{k}", w["id"], CS2 + "; " + CS5, mechanik="SFC-12")
                bel.append(jid)
                rw.append(f"Schuss {k}: {raw} -> {'ABSCHUSS' if wurf <= p else 'kein Treffer'} (<= {p}).")
                if wurf <= p:
                    dl += (w["entwurf"].get("deltas_bei_abschuss") or [])
                    break
            if k == 0:
                rw.append("Keine Schuesse mehr frei in diesem Inkrement (Saettigung).")
            a = {"id": w["id"], "deltas": dl, "regel_ref": CS2 + "; " + CS5 + "; Kriterien K-C1/K-C2 [S] (Z6-ZI-17), "
                 "RULES-GAP OF-HPN-01 Nr. 32", "rechenweg": " ".join(rw)}
            if bel:
                a["wurf_beleg"] = bel
                a["ergebnis"] = "abgeschossen" if dl else "nicht abgeschossen"
            out[w["id"]] = a
    return out


def ascm(w):
    """K-H [S]: Treffer Gen-3-Sucher gegen Ziel Medium mit Stoerung 3rd Gen J&D: Anhaltswert »With jamming (Gen 3 ECM vs
    Gen 3 seeker on Large): ~65%« minus halbe Mitte der Small-Abminderung (17,5/2 = 8,75) = 56 %; Taeuschkoerper im Blatt
    nicht gefuehrt. Schaden »38+D6/2« bzw. »33+D6/2«: D6/2 aufgerundet [S]."""
    e = w["entwurf"]
    fid = e["flugkoerper"]
    m = fk(fid)
    nw = e["nachwuerfe"][0]
    jid, wurf, raw = nachwurf(nw["id"], nw["zweck"], w["id"], CS9, mechanik="SFC-22", args_=nw["args"])
    gen = int(m.get("sucher_gen") or 3)
    base = {1: 65, 2: 75, 3: 80, 4: 85}[gen]
    p = int(math.floor((65 if gen == 3 else base - 15) - 8.75))
    rw = [f"K-H [S]: Sucher {m.get('lenkung')} Gen {gen}, Ziel {e.get('ziel')} Signatur {e.get('ziel_signatur')}, ECM "
          f"{e.get('ziel_ecm')}: Anhaltswert mit Stoerung 65 % (Large) − 8,75 (Medium) = {p} %; Platzierung im Startzug "
          "gelungen (FCT-10, Journal des Startzugs). " + raw]
    if wurf <= p:
        w6 = {"YJ-83K": 38, "Kh-31A Taifun [AS-17 Krypton": 33}.get(m.get("waffe_name"), None)
        if w6 is None:
            raise SystemExit(f"DP-Basis fehlt fuer {m.get('waffe_name')}")
        jid6, d6, raw6 = nachwurf(f"T{N}-{fid}-dp", f"{fid}/T{N}/dp", w["id"], CS9, mechanik="SFC-22", funktion="roll_d6",
                                  args_=[f"{fid} Schaden D6"])
        dp = w6 + int(math.ceil(d6 / 2))
        dl = []
        for x in e["deltas_bei_treffer"]:
            x = json.loads(json.dumps(x))
            if x["pfad"] == "master_plot.treffer.-":
                x["neu"]["dp"] = dp
                x["neu"]["wurf_beleg"] = [jid, jid6]
            dl.append(x)
        rw.append(f"TREFFER (<= {p}). Schaden {w6} + D6/2 ({raw6} -> {int(math.ceil(d6 / 2))}) = {dp} DP.")
        return {"id": w["id"], "deltas": dl, "regel_ref": CS9 + "; Kriterium K-H [S] (Z6-ZI-17), RULES-GAP OF-HPN-01 Nr. 37/38",
                "rechenweg": " ".join(rw), "wurf_beleg": [jid, jid6], "ergebnis": f"Treffer {e.get('ziel')} {dp} DP"}
    rw.append(f"kein Treffer (> {p}).")
    return {"id": w["id"], "deltas": e["deltas_bei_fehl"], "regel_ref": CS9 + "; Kriterium K-H [S] (Z6-ZI-17)",
            "rechenweg": " ".join(rw), "wurf_beleg": [jid], "ergebnis": "Fehl"}


def antworten(ws):
    out = []
    for w in ws:
        if w["typ"] == "aaw_bekaempfung":
            if "aaw" not in _CACHE:
                _CACHE["aaw"] = aaw_plan([x for x in Z.ws_typ("aaw_bekaempfung")])
                for a in _CACHE["aaw"].values():
                    for dd in a["deltas"]:
                        if dd["pfad"].endswith(".flugstatus") and dd["neu"] == "abgeschossen":
                            SAM_TOT.add(dd["pfad"].split(".")[2])
            out.append(_CACHE["aaw"][w["id"]])
        elif w["typ"] == "ciws_bekaempfung":
            if "aaw" not in _CACHE and Z.ws_typ("aaw_bekaempfung"):
                raise SystemExit("CIWS vor AAW beantwortet — Reihenfolge")
            if "ciws" not in _CACHE:
                _CACHE["ciws"] = ciws_plan([x for x in Z.ws_typ("ciws_bekaempfung")])
            out.append(_CACHE["ciws"][w["id"]])
        elif w["typ"] == "ascm_angriff":
            out.append(ascm(w))
        else:
            raise SystemExit(f"Kampf-Worksheet ohne Antwortregel: {w['id']} ({w['typ']}) — von Hand")
    return out
