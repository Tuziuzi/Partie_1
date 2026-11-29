#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZH-01 Zug 6 (2031) — Rechnung der Bodenposten und der Bodenkonto-Vorschau Zug 7.

Regelinstanz ist zh01.py (CLAUDE.md §3). Dieses Skript ruft sie auf, haelt jeden Aufruf mit
Ausgabe fest und schreibt NICHTS in den Stand; das Ergebnis liegt als Beleg unter
<stand>/zug6/aufloesung/zh01/zh01_zug6.json und wird von buchung_zug6.py gebucht.

Grundlagen
  Konten Zug 6: die GEBUCHTEN Werte zeughaus.fraktionen.<F>.bodenkonto.zug6_t / zug6_tranche_t
    (Z6-045). zh01_blattlesen.py rechnet fuer CHN mit 2567,7 / 385,2 (Befund B14 der
    Regelpruefung) — genommen wird das gebuchte Konto 2691,1 / 403,7.
  CHN: bereinigtes Blatt stand/zug6/eingang/kopie_Zug6_CHN.bereinigt.txt (z_intel 30, z_fp 34,5,
    z_modern 20, z_advanced 67, z_future 15, z_asat 2, z_koepfe 11, z_zieltsk luft); SotA laut
    Antwort r2 »in Zug 6 nicht kaufen« (Feld chn_sota) -> 0. Tranchenreihenfolge wie Zug 3/4
    (Blattreihenfolge SotA, Future, ASAT, Koepfe), Deckel Z-3.1.
  IND: T3 (Z6-052) Dienste 0 % -> 2 Slots, 0 t; SotA 4/4/3 gegen TWN = 11 Pp (Antwort r3, Z6-053 Nr. 16).
  EU: Vertreterblatt stand/zug6/sv01/blatt_EU_z6.json, Zeile »boden« (6 / 20 / 15 %, Ziel see, 0 Koepfe).
  Wettbewerbsposten in Tonnen: Einsatz = round(Konto x Prozent / 100, 1) wie zh01_blattlesen
    (»einsatz_t«); Geheimdienste ueber zh01.py dienste.
  USA/RUS: Buchungsvorschlag wirtschaft/buchungen_vorschlag.json »zeughaus_npc_zug6« (HE-25).
  Vorschau Zug 7 (HE-15, Vermerk): Ausgaben = BIP 2031 (kombiniert) x Quote; CHN 4,0 % ANGESPANNT
    (Z6-062 Nr. 7), EU 1,7493 %, IND 2,0039 % NORMATIV (Z5-046). V1 Vortrag = Restraum 2032 nach
    finalize R6; V2 = C-9-Zugrand-Trockenlauf C (wirtschaft/buchungen_vorschlag.json c9_trockenlauf.C).

    python3 zug6/skripte/zh01_zug6.py --stand <stand> [--bip <bip2031_kombiniert.json>]
"""
import argparse, glob, json, os, subprocess, sys

ZH = sorted(glob.glob("/root/.claude/skills/synced/*/zeughaus-gm/scripts/zh01.py"))[0]
QUOTE7 = {"CHN": (4.0, "ANGESPANNT"), "EU": (1.7493, "NORMATIV"), "IND": (2.0039, "NORMATIV")}
STAAT = {"CHN": "china", "EU": "eu", "IND": "indien"}
PREIS = {"future_sp": 10.0, "asat_schuss": 20.0, "state_of_the_art_pp": 10.0, "advanced_punkt": 1.0}


class Lauf:
    def __init__(self):
        self.aufrufe = []

    def zh(self, *args):
        argv = [sys.executable, ZH] + [str(a) for a in args] + ["--json"]
        r = subprocess.run(argv, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"zh01.py {' '.join(map(str, args))} -> rc {r.returncode}\n{r.stderr}")
        d = json.loads(r.stdout)
        self.aufrufe.append({"aufruf": "zh01.py " + " ".join(map(str, args)) + " --json", "ergebnis": d})
        return d


def _blatt(pfad):
    t = open(pfad, encoding="utf-8").read()
    a = t.index("--- ZH01-BLATT ANFANG ---") + len("--- ZH01-BLATT ANFANG ---")
    return json.loads(t[a:t.index("--- ZH01-BLATT ENDE ---")])["felder"]


def _antwort(pfad):
    t = open(pfad, encoding="utf-8").read()
    a = t.index("--- ZH01-ANTWORT ANFANG ---") + len("--- ZH01-ANTWORT ANFANG ---")
    return json.loads(t[a:t.index("--- ZH01-ANTWORT ENDE ---")])["felder"]


def sprengkoepfe_gedeckt(gs):
    """Bestand = Buchungssumme (CLAUDE.md §2, T3 »Sprengkoepfe bereinigen«): SETUP-Zeile von
    zeughaus.buchungen (»<F>: nukes None → n«) plus jede Zeile posten 'sprengkoepfe' mit 'stueck';
    eine Zeile ohne 'stueck' (Zug 3 CHN: nur t 130,0) nimmt die genehmigte Stueckzahl des Auftrags
    sprengkoepfe.im_bau_zug<N> derselben Fraktion. Rueckgabe {F: {gedeckt, kette, lager, nukes}}."""
    import re
    zh = gs["zeughaus"]
    erg = {}
    for f in ("CHN", "IND"):
        sk = zh["fraktionen"][f]["sprengkoepfe"]
        kette, n = [], None
        for b in zh["buchungen"]:
            if b.get("beleg") == "SETUP":
                for a in b.get("aenderungen", []):
                    m = re.match(rf"{f}: nukes None → (\d+)", a)
                    if m:
                        n = int(m.group(1)); kette.append(("SETUP", n))
            elif b.get("fraktion") == f and b.get("posten") == "sprengkoepfe":
                st = b.get("stueck")
                if st is None:
                    auftrag = sk.get(f"im_bau_zug{b['zug']}") or {}
                    st = auftrag.get("genehmigt", auftrag.get("stueck"))
                    kette.append((f"Zug {b['zug']} (t {b['t']}, Stueck aus im_bau_zug{b['zug']})", st))
                else:
                    kette.append((f"Zug {b['zug']}", st))
                n += int(st or 0)
        erg[f] = {"gedeckt": n, "kette": kette, "lager": sk["lager"], "nukes": gs["factions"][f]["nukes"]}
    return erg


def _t(konto, pct):
    return round(konto * pct / 100, 1)


def rechne(stand_dir, bip):
    L = Lauf()
    gs = json.load(open(os.path.join(stand_dir, "gamestate.json"), encoding="utf-8"))
    zf = gs["zeughaus"]["fraktionen"]
    ein = os.path.join(stand_dir, "zug6", "eingang")
    konto = {f: (zf[f]["bodenkonto"]["zug6_t"], zf[f]["bodenkonto"]["zug6_tranche_t"]) for f in ("CHN", "EU", "IND")}
    out = {"schema": "zh01_zug6/1", "zug": 6, "jahr": 2031, "konten_zug6": konto, "fraktionen": {}}

    # ---------------- CHN -------------------------------------------------------------
    b = _blatt(os.path.join(ein, "kopie_Zug6_CHN.bereinigt.txt"))
    ant = _antwort(os.path.join(ein, "antwort_Zug6_CHN_r2.bereinigt.txt"))
    k, tr = konto["CHN"]
    gedeckt = sprengkoepfe_gedeckt(gs)
    out["sprengkoepfe_gedeckt"] = gedeckt
    lager = gedeckt["CHN"]["gedeckt"]
    d = L.zh("dienste", "--fraktion", "CHN", "--pct", b["z_intel"], "--konto", k)
    fp, mod = _t(k, b["z_fp"]), _t(k, b["z_modern"])
    adv = round(b["z_advanced"] * PREIS["advanced_punkt"], 1)
    sota_pp = 0 if "nicht kaufen" in str(ant.get("chn_sota", "")) else b["z_sota"]
    # Hochtechnologie in Blattreihenfolge gegen die Tranche (Z-3.1)
    rest = tr
    sota_t = round(sota_pp * PREIS["state_of_the_art_pp"], 1); rest = round(rest - sota_t, 1)
    fut_n = min(int(b["z_future"]), int(rest // PREIS["future_sp"])); fut_t = fut_n * PREIS["future_sp"]; rest = round(rest - fut_t, 1)
    asat_n = min(int(b["z_asat"]), int(rest // PREIS["asat_schuss"])); asat_t = asat_n * PREIS["asat_schuss"]; rest = round(rest - asat_t, 1)
    sk = L.zh("sprengkopf", "--fraktion", "CHN", "--stueck", int(b["z_koepfe"]), "--lager", lager, "--hochtech-t", rest)
    sk_n, sk_t = sk["auftrag"]["genehmigt"], sk["auftrag"]["kosten_t"]; rest = round(rest - sk_t, 1)
    aufw = {w: L.zh("aufwertung", "--fraktion", "CHN", "--ziel", b["z_zieltsk"], "--was", w)
            for w in ("modernisierung", "advanced", "future")}
    summe = round(d["kosten_t"] + fp + mod + adv + sota_t + fut_t + asat_t + sk_t, 1)
    out["fraktionen"]["CHN"] = {
        "quelle": "Blatt kopie_Zug6_CHN.bereinigt.txt + Antwort r2 (chn_sota)",
        "konto_t": k, "tranche_t": tr,
        "blattlesen_befund_B14": "zh01_blattlesen.py rechnet mit 2567,7 / 385,2 (Konto vor Z6-045) — gebucht ist 2691,1 / 403,7",
        "geheimdienste": {"pct": b["z_intel"], "kosten_t": d["kosten_t"], "slots": d["slots_je_zug"]},
        "force_projection": {"pct": b["z_fp"], "kosten_t": fp},
        "modernisierung": {"pct": b["z_modern"], "kosten_t": mod},
        "advanced": {"punkte": b["z_advanced"], "kosten_t": adv},
        "state_of_the_art": {"pp": sota_pp, "kosten_t": sota_t, "grund": "Antwort r2 chn_sota »in Zug 6 nicht kaufen«; Z6-053 Nr. 16"},
        "future_sp": {"gewuenscht": b["z_future"], "stueck": fut_n, "kosten_t": fut_t},
        "asat": {"gewuenscht": b["z_asat"], "stueck": asat_n, "kosten_t": asat_t},
        "sprengkoepfe": {"gewuenscht": b["z_koepfe"], "stueck": sk_n, "kosten_t": sk_t, "p_stufe": sk["p_stufe"]["stufe"],
                         "preis_je_stueck_t": sk["preis_je_stueck_t"], "bauzeit_a": sk["bauzeit"]["jahre"],
                         "lager_fuer_serienzaehler": lager},
        "ziel_tsk": b["z_zieltsk"],
        "kategorie_neu": aufw["future"]["kategorie_neu"], "q_bd01": aufw["future"]["q_bd01"],
        "summe_t": summe, "tranche_genutzt_t": round(sota_t + fut_t + asat_t + sk_t, 1),
        "tranche_rest_t": rest, "konto_rest_verfallen_t": round(k - summe, 1)}

    # ---------------- IND -------------------------------------------------------------
    antI = _antwort(os.path.join(ein, "antwort_Zug6_IND_r3.bereinigt.txt"))
    k, tr = konto["IND"]
    d = L.zh("dienste", "--fraktion", "IND", "--pct", 0, "--konto", k)
    sota_pp = 4 + 4 + 3
    sota_t = round(sota_pp * PREIS["state_of_the_art_pp"], 1)
    out["fraktionen"]["IND"] = {
        "quelle": "T3 (Z6-052) Dienste 0 %; Antwort r3 ind_sota »" + antI["ind_sota"] + "«",
        "konto_t": k, "tranche_t": tr,
        "geheimdienste": {"pct": 0.0, "kosten_t": d["kosten_t"], "slots": d["slots_je_zug"]},
        "state_of_the_art": {"pp": sota_pp, "aufteilung": {"heer": 4, "luft": 4, "see": 3}, "ziel": "TWN",
                             "kosten_t": sota_t, "gefecht": "SOTA-2031-IND-01"},
        "summe_t": sota_t, "tranche_rest_verfallen_t": round(tr - sota_t, 1),
        "konto_rest_verfallen_t": round(k - sota_t - d["kosten_t"], 1)}

    # ---------------- EU (Vertreterblatt) ---------------------------------------------
    eu = json.load(open(os.path.join(stand_dir, "zug6", "sv01", "blatt_EU_z6.json"), encoding="utf-8"))["boden"]
    k, tr = konto["EU"]
    d = L.zh("dienste", "--fraktion", "EU", "--pct", eu["geheimdienste_pct"], "--konto", k)
    fp, mod = _t(k, eu["force_projection_pct"]), _t(k, eu["modernisierung_pct"])
    a_eu = L.zh("aufwertung", "--fraktion", "EU", "--ziel", eu["ziel_tsk"], "--was", "modernisierung")
    summe = round(d["kosten_t"] + fp + mod, 1)
    out["fraktionen"]["EU"] = {
        "quelle": "Vertreterblatt blatt_EU_z6.json Zeile boden (SV-01 A3/V2)",
        "konto_t": k, "tranche_t": tr,
        "geheimdienste": {"pct": eu["geheimdienste_pct"], "kosten_t": d["kosten_t"], "slots": d["slots_je_zug"]},
        "force_projection": {"pct": eu["force_projection_pct"], "kosten_t": fp},
        "modernisierung": {"pct": eu["modernisierung_pct"], "kosten_t": mod, "ziel_tsk": eu["ziel_tsk"],
                           "kategorie_bei_vergleichssieg": a_eu["kategorie_neu"]},
        "sprengkoepfe": {"stueck": eu["sprengkoepfe"]},
        "summe_t": summe, "tranche_rest_verfallen_t": tr, "konto_rest_verfallen_t": round(k - summe, 1)}

    # ---------------- USA / RUS (NPC, Vorschlag) --------------------------------------
    vs = json.load(open(os.path.join(stand_dir, "zug6", "aufloesung", "wirtschaft", "buchungen_vorschlag.json"),
                        encoding="utf-8"))["zeughaus_npc_zug6"]
    for f in ("USA", "RUS"):
        v = vs[f]
        out["fraktionen"][f] = {"quelle": "wirtschaft/buchungen_vorschlag.json zeughaus_npc_zug6 (HE-25, Z6-062 Nr. 1)",
                                "konto_t": v["bodenkonto.konto_t_zug6"], "tranche_t": v["bodenkonto.tranche_t_zug6"],
                                "ausgaben_mrd": v["bodenkonto.ausgaben_mrd_usd_zug6"], "vortrag_t": v["bodenkonto.vortrag_t_zug6"],
                                "geheimdienste": v["dienste"], "force_projection": v["force_projection"],
                                "c2_gerechnet": v["c2_gerechnet"], "c2_deltav": v["c2_deltav"], "beleg": v["beleg"]}

    # ---------------- Tonnenvergleiche (Z-2c) -----------------------------------------
    F = out["fraktionen"]
    gd = {f: F[f]["geheimdienste"]["kosten_t"] for f in ("USA", "CHN", "EU", "RUS", "IND")}
    fpv = {f: F[f]["force_projection"]["kosten_t"] for f in ("USA", "CHN", "EU", "RUS")}
    fpv["IND"] = 0.0
    mo = {"CHN": F["CHN"]["modernisierung"]["kosten_t"], "EU": F["EU"]["modernisierung"]["kosten_t"],
          "USA": 0.0, "RUS": 0.0, "IND": 0.0}
    out["vergleich"] = {p: L.zh("vergleich", "--posten", p, "--einsatz", ",".join(f"{f}={t}" for f, t in e.items()))
                        for p, e in (("geheimdienste", gd), ("force_projection", fpv), ("modernisierung", mo))}

    # ---------------- Bodenkonto-Vorschau Zug 7 (Vermerk) -----------------------------
    gfin = json.load(open(os.path.join(stand_dir, "zug6", "aufloesung", "deltav", "kopie", "gamestate.json"),
                          encoding="utf-8"))["factions"]   # Restraum 2032 nach finalize R6
    c9 = json.load(open(os.path.join(stand_dir, "zug6", "aufloesung", "wirtschaft", "buchungen_vorschlag.json"),
                        encoding="utf-8"))["c9_trockenlauf"]["C"]["fraktionen"]
    vor = {}
    for f, (q, c2) in QUOTE7.items():
        b31 = bip["bloecke"][STAAT[f]]["bip_2031"]
        ausg = round(b31 * 1000 * q / 100, 1)
        v1 = gfin[f]["economy"]["resources"]["launch"]["restraum_vortrag_t"]
        v2 = c9[f]["neu"]
        r1 = L.zh("konto", "--fraktion", f, "--c2", c2, "--ausgaben", ausg, "--restraum-vortrag", v1)
        r2 = L.zh("konto", "--fraktion", f, "--c2", c2, "--ausgaben", ausg, "--restraum-vortrag", v2)
        vor[f] = {"bip_2031": b31, "quote_pct": q, "c2": c2, "ausgaben_mrd": ausg,
                  "V1_vortrag_nach_finalize": {"vortrag_t": v1, "bodenkonto_t": r1["bodenkonto_t"],
                                               "tranche_t": r1["hochtechnologie"]["tranche_t"]},
                  "V2_c9_zugrand_lauf_C": {"vortrag_t": v2, "bodenkonto_t": r2["bodenkonto_t"],
                                           "tranche_t": r2["hochtechnologie"]["tranche_t"],
                                           "lage": c9[f]["lage"]},
                  "quote_beleg": ("Z6-062 Nr. 7 (ZH-01-Quote CHN 4,0 % ab Zug 7, Folge der C-2-Stufe ANGESPANNT); "
                                  "Quelle Antwort CHN »Zu 4, 4%«") if f == "CHN" else "Z5-046, unveraendert"}
    out["vorschau_zug7"] = vor
    out["aufrufe"] = L.aufrufe
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stand", required=True)
    ap.add_argument("--bip", default=None)
    a = ap.parse_args()
    st = os.path.abspath(a.stand)
    bp = a.bip or os.path.join(st, "zug6", "aufloesung", "wirtschaft_kombiniert", "bip2031_kombiniert.json")
    r = rechne(st, json.load(open(bp, encoding="utf-8")))
    ziel = os.path.join(st, "zug6", "aufloesung", "zh01")
    os.makedirs(ziel, exist_ok=True)
    json.dump(r, open(os.path.join(ziel, "zh01_zug6.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f, v in r["fraktionen"].items():
        print(f, json.dumps({k: v[k] for k in v if k not in ("quelle", "beleg", "blattlesen_befund_B14")}, ensure_ascii=False))
    for p, v in r["vergleich"].items():
        print("Vergleich", p, "Sieger", v["sieger"], [(x["fraktion"], x["einsatz_t"]) for x in v["rangliste_t"]])
    for f, v in r["vorschau_zug7"].items():
        print("Vorschau Zug 7", f, json.dumps(v, ensure_ascii=False))


if __name__ == "__main__":
    main()
