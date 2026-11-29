#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scharfe Buchung Zug 6 (2031) — SCHWARZE SEE.

SCHREIBT die Aufloesung von Zug 6 in gamestate.json und erde01_state_schwarzesee.json. Die
Wuerfe sind gefallen; nichts wird neu gewuerfelt. Gerechnet wird nur dort, wo die Spielleitung
es ausdruecklich verlangt hat (Z6-062 Nr. 7: BIP 2031 kombiniert; ZH-01-Posten Zug 6 gegen die
gebuchten Konten; Bodenkonto-Vorschau Zug 7) — beides ueber die Regelinstanzen in
bip2031_kombiniert.py und zh01_zug6.py, deren Belege unter <stand>/zug6/aufloesung/ liegen.

Quellen (Buchungsvorschlaege, alle gegen denselben Vorstand gerechnet, sha256 in
<stand>/zug6/aufloesung/*/staende_vorher.sha256):
  deltav/          Delta-V-Lauf R6 (run -> finalize v1 -> finalize v2), Ergebnis kopie/gamestate.json
  wirtschaft/ wirtschaft_nach/   BIP 2031, q_raum, C-7, WK-1c, Restraum, NPC-Konten
  verdeckt_innen/  A-2, B-2, A-7.4, C-4, DW-01, G-13, GZ-01, Repression
  krieg/           W2-2031-01, E-1/BD-01, SotA, Postfach, Kriegsregister
  sv01/            Vertreter- und NPC-Blaetter
Entscheide: Z6-052 (T1-T4), Z6-053, Z6-057, Z6-062.

Aufruf:
  python3 zug6/skripte/buchung_zug6.py --stand <stand>              Trockenlauf (nichts geschrieben)
  python3 zug6/skripte/buchung_zug6.py --stand <stand> --schreiben  scharf

Ablauf scharf: Gatter auf dem Vorstand -> Snapshots -> Rechnung -> Buchung im Speicher ->
Schreiben -> Gatter/Validatoren auf dem Nachstand. Faellt ein Pruefer durch, werden beide
Staende aus den Snapshots zurueckgeschrieben und nichts anderes wird abgelegt (Exit 1).
Idempotent-sicher: bricht ab, wenn Zug 6 schon gebucht ist.
"""
import argparse, copy, datetime, glob, json, os, shutil, subprocess, sys

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HIER, "..", ".."))
SKB = sorted(glob.glob("/root/.claude/skills/synced/*/zeughaus-gm"))[0].rsplit("/", 1)[0]
WN01 = os.path.join(SKB, "erde01-gm", "scripts", "wn01_validator.py")
WN02 = os.path.join(SKB, "deltav-game-master", "scripts", "wn02_validator.py")
ZH01 = os.path.join(SKB, "zeughaus-gm", "scripts", "zh01.py")
GATTER = os.path.join(REPO, "pruefer", "schiffspruefer.py")
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(SKB, "stellwerk-gm", "scripts"))
import bip2031_kombiniert   # noqa: E402
import zh01_zug6            # noqa: E402
import sv01_pipeline        # noqa: E402  (Regelinstanz SV-01: do_setze / do_vertrete)

ZUG, JAHR = 6, 2031
GS_N, ES_N = "gamestate.json", "erde01_state_schwarzesee.json"


# ======================================================================== Helfer
def lade(p):
    return json.load(open(p, encoding="utf-8"))


def speichere(p, d):
    json.dump(d, open(p + ".neu", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(p + ".neu", p)


def pfad_teile(pfad):
    return [int(x) if x.isdigit() else x for x in pfad.split(".")]


def hole(d, pfad):
    for k in pfad_teile(pfad):
        d = d[k]
    return d


def setze(d, pfad, wert, alt=..., protokoll=None):
    """Setzt d[pfad] = wert. Mit alt: bricht ab, wenn der Bestand nicht dem Vorschlag entspricht."""
    t = pfad_teile(pfad)
    for k in t[:-1]:
        d = d.setdefault(k, {}) if isinstance(d, dict) else d[k]
    vorher = d.get(t[-1]) if isinstance(d, dict) else d[t[-1]]
    if alt is not ... and vorher != alt:
        raise SystemExit(f"ABBRUCH: {pfad} steht auf {vorher!r}, der Vorschlag erwartet {alt!r}")
    d[t[-1]] = wert
    if protokoll is not None:
        protokoll.append((pfad, vorher, wert))


def diff_ops(a, b, p=""):
    """Blattweise Aenderungen a -> b (Listen ungleicher Laenge als Ganzes)."""
    ops = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in b:
            q = f"{p}.{k}" if p else str(k)
            if k not in a:
                ops.append((q, ..., b[k]))
            else:
                ops += diff_ops(a[k], b[k], q)
        for k in a:
            if k not in b:
                raise SystemExit(f"finalize hat {p}.{k} entfernt — nicht vorgesehen")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            ops += diff_ops(x, y, f"{p}.{i}")
    elif a != b:
        ops.append((p, a, b))
    return ops


def lauf(argv, cwd=None):
    r = subprocess.run(argv, capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def gatter_und_validatoren(st):
    erg = {}
    erg["schiffspruefer"] = lauf([sys.executable, GATTER, "--state", os.path.join(st, GS_N)], cwd=REPO)
    erg["wn01_validator"] = lauf([sys.executable, WN01, os.path.join(st, ES_N)])
    erg["wn02_validator"] = lauf([sys.executable, WN02, os.path.join(st, GS_N)])
    erg["zh01_pruefe"] = lauf([sys.executable, ZH01, "pruefe"])
    return erg


def kurz(txt, n=6):
    z = [l for l in txt.splitlines() if l.strip()]
    keep = [l for l in z if any(s in l for s in ("ERGEBNIS", "Befunde:", "Fehler", "FEHLER", "WARNUNG", "BESTANDEN"))]
    return "\n".join(keep[:n] or z[-n:])


# ======================================================================== Buchung
def buche(st, gs, es, B, Z, opt):
    A = os.path.join(st, "zug6", "aufloesung")
    log = []          # (bereich, pfad, alt, neu)
    jn = []           # Journalzeilen
    befunde = []      # fuer AUFLOESUNG und Journal

    def P(bereich):
        prot = []
        log.append((bereich, prot))
        return prot

    # ------------------------------------------------------------------ 1 Delta V (R6)
    p = P("Delta V R6 (finalize)")
    vor = lade(os.path.join(A, "deltav", "gamestate_kopie_vor_finalize.json"))
    nach = lade(os.path.join(A, "deltav", "kopie", GS_N))
    ops = diff_ops(vor, nach)
    for pfad, alt, neu in ops:
        if pfad == "meta.lastModified":
            continue
        setze(gs, pfad, copy.deepcopy(neu), alt=None if alt is ... else alt, protokoll=p)
    gs["meta"]["lastModified"] = datetime.datetime.now().isoformat(timespec="seconds")
    # Z6-062 Nr. 3: IND-Starship-Kosten als offene Zahlung Zug 7 (finalize hat available_t zurueckgesetzt)
    vb = gs["factions"]["IND"]["research"]["vorbescheide"]
    i = next(i for i, v in enumerate(vb) if v["name"].startswith("Starship"))
    setze(gs, f"factions.IND.research.vorbescheide.{i}.zahlung_offen",
          {"t": 1.0, "konto": "economy.resources.industrial.available_t", "faellig_zug": 7, "faellig_jahr": 2032,
           "status": "offen", "beleg": "Z6-062 Nr. 3; research.md »Kosten und Wuerfe« 0,25 x 4,0 t; Z6-053 Nr. 10",
           "vermerk": "Die Buchung 4,0 -> 3,0 aus finalize R6 (R6-buchung-40) ist durch den Jahresreset der "
                      "Industrie ueberschrieben; die Zahlung wird in Zug 7 von available_t abgezogen."},
          alt=None, protokoll=p)
    # Z6-062 Nr. 2: NPC-Rationen 2030 verfallen
    for f in ("USA", "RUS", "REST"):
        setze(gs, f"factions.{f}.research.ration",
              {"jahr": 2030, "stufe": "L1", "verbraucht_durch": "verfallen",
               "_hinweis": gs["factions"][f]["research"]["ration"].get("_hinweis"),
               "beleg": "Z6-062 Nr. 2: NPC-Ration 2030 verfaellt — »defensive Forschung« (R6-npc-*) nennt keine "
                        "konkrete Technik, keine Regel waehlt eine (research.md §1.1: nicht ansparbar)"},
              alt={"jahr": None, "stufe": None, "verbraucht_durch": None,
                   "_hinweis": gs["factions"][f]["research"]["ration"].get("_hinweis")}, protokoll=p)
    # Restraum-Vortrag: finalize hat gilt_fuer_jahr 2032 gebucht (R6-launch-vortrag-*) — nur Herkunft nachziehen
    wv = lade(os.path.join(A, "wirtschaft", "buchungen_vorschlag.json"))["deltav_launch_restraum_vortrag"]
    for f, fd in gs["factions"].items():
        lb = fd["economy"]["resources"]["launch"]
        alt_beleg = lb.get("_vortrag_beleg")
        lb["_vortrag_beleg"] = {"gilt_fuer_jahr": 2032, "herkunftsjahr": 2031, "gestartet_gewichtet_t_2031": 0.0,
                                "restraum_vortrag_t": lb["restraum_vortrag_t"],
                                "regelref": "launch_c2.md §5.6 (B-16) · finalize R6 Journal R6-launch-vortrag-" + f,
                                "vortrag_2031": wv[f]["_vortrag_beleg"] | {"restraum_vortrag_t": wv[f]["restraum_vortrag_t"]},
                                "vermerk": "Vortrag fuer 2031 (aus 2030) war gleich der Kapazitaet; finalize R6 bucht den "
                                           "Vortrag fuer 2032 (aus 2031) — nicht doppelt gebucht.",
                                "vortrag_2030": alt_beleg}
        p.append((f"factions.{f}.economy.resources.launch._vortrag_beleg", None, "gilt_fuer_jahr 2032"))

    # ------------------------------------------------------------------ 2 SV-01
    p = P("SV-01 stellwerkConfig")
    r1 = sv01_pipeline.do_setze(gs, "EU", "A3")
    r2 = sv01_pipeline.do_vertrete(gs, "Roman", "V2")
    eu = gs["stellwerkConfig"]["fraktionen"]["EU"]
    prof = lade(os.path.join(st, "work", "sv01", "profil_roman_zug6.json"))
    eu["profil"] = prof.get("profil", eu.get("profil"))
    eu["profil_quelle"] = ("sv01_pipeline profile aus Romans eigenen Blaettern Zug 1 und 5 (work/sv01/profil_roman_zug6.json, "
                           "Z6-041/Z6-044)")
    eu["hinweis"] = "Zug 6: A3/V2 ohne Uebergabebrief (Z6-041), Treuhand-Schranken §3 voll, keine Freigaben."
    eu["vertretung_zug6"] = {"blatt": "zug6/sv01/blatt_EU_z6.json", "guard": "zug6/sv01/guard_EU_z6.json", "journal": "Z6-044"}
    for f in ("USA", "RUS"):
        gs["stellwerkConfig"]["fraktionen"][f]["fortschreibung_zug6"] = (
            "Unveraendert A0/V2: Zug-6-Blatt als Fortschreibung der Zug-4-Blaetter nach Praezedenz Zug 5 "
            "(A4 -> A3-artig mit Treuhand), Z6-062 Nr. 1; Blatt zug6/sv01/blatt_" + f + "_z6.json")
    p += [("stellwerkConfig.fraktionen.EU", None, f"{r1} · {r2}"),
          ("stellwerkConfig.fraktionen.USA/RUS.fortschreibung_zug6", None, "Vermerk")]

    # ------------------------------------------------------------------ 3 Krieg (Delta-V-Seite)
    p = P("Krieg W2-2031-01 (gamestate)")
    K = lade(os.path.join(A, "krieg", "buchungen_vorschlag.json"))["buchungen"]
    kg = {k["nr"]: k for k in K}
    for nr in [f"K6-{i:02d}" for i in range(1, 22)]:
        k = kg[nr]
        if nr == "K6-20":
            continue   # SotA-Zeile: im ZH-01-Block unten (aufwertung_zug6 vollstaendig)
        setze(gs, k["pfad"], copy.deepcopy(k["neu"]), alt=k["alt"], protokoll=p)
    # BD-01 Qualitaet CHN luft nach der Zug-6-Aufwertung (unten) — E-1 rechnete mit dem Vorstand

    # ------------------------------------------------------------------ 4 ZH-01 Zug 6
    p = P("ZH-01 Zug 6")
    zf = gs["zeughaus"]["fraktionen"]
    zb = gs["zeughaus"]["buchungen"]
    F = Z["fraktionen"]
    for f in ("CHN", "EU", "IND"):
        zf[f]["bodenkonto"]["letzter_zug"] = 6
    # IND (T3): Dienste 0 % -> 2 Slots; SotA 110 t gegen TWN
    i_ = F["IND"]
    setze(gs, "zeughaus.fraktionen.IND.dienste",
          {"pct": 0.0, "kosten_t": i_["geheimdienste"]["kosten_t"], "slots": i_["geheimdienste"]["slots"],
           "beleg": "T3 (Z6-052) Abschnitt 2 »IND-Dienstplaetze 2« · zh01.py dienste --fraktion IND --pct 0 --konto 764.0",
           "vorher_zug5": copy.deepcopy(zf["IND"]["dienste"])}, protokoll=p)
    k20 = kg["K6-20"]["neu"]
    if (k20["t"], k20["tranche_t"], k20["tranche_rest_verfallen_t"]) != (
            i_["state_of_the_art"]["kosten_t"], i_["tranche_t"], i_["tranche_rest_verfallen_t"]):
        raise SystemExit("ABBRUCH: SotA-Rechnung zh01_zug6 weicht vom Kriegsvorschlag K6-20 ab")
    setze(gs, "zeughaus.fraktionen.IND.aufwertung_zug6",
          {"ziel_tsk": None, "modernisierung_t": 0.0, "advanced_t": 0.0,
           "hochtechnologie": {"state_of_the_art": copy.deepcopy(k20)},
           "tranche_rest_verfallen_t": i_["tranche_rest_verfallen_t"],
           "bodenkonto_verfallen_t": i_["konto_rest_verfallen_t"],
           "beleg": "Antwort r3 ind_sota 4/4/3 gegen TWN (Z6-053 Nr. 16, TE-K7) · Z-2 state_of_the_art_pp 10 t · "
                    "Z-3.1 Tranche 114,6 · Z-1.4 Rest verfaellt · Wirkung K6-10..12 (SOTA-2031-IND-01)"},
          alt=None, protokoll=p)
    # IND Doktrin (Z6-053 Nr. 6): Zug-4-Bewegung nichtig, ersteinsatz_begrenzt (Blatt Zug 6 z_doktrin)
    alt_d = copy.deepcopy(zf["IND"]["doktrin"])
    setze(gs, "zeughaus.fraktionen.IND.doktrin",
          {"stufe": "ersteinsatz_begrenzt", "ausgang": alt_d.get("ausgang"), "bewegung": "0 (Zug-4-Bewegung nichtig)",
           "gebucht_zug": 6, "quelle": "Z6-053 Nr. 6 (Praezedenz Zug 2, Z5-014 geschlossen); Blatt Zug 6 z_doktrin "
                                       "ersteinsatz_begrenzt", "nichtig_zug4": alt_d}, protokoll=p)
    zb.append({"zug": 6, "jahr": JAHR, "fraktion": "IND", "posten": "geheimdienste", "t": 0.0, "leiter": "MASSE"})
    zb.append({"zug": 6, "jahr": JAHR, "fraktion": "IND", "posten": "state_of_the_art", "t": k20["t"],
               "stueck": k20["punkte"], "ziel": "TWN", "leiter": "HOCHTECHNOLOGIE", "gefecht": k20["gefecht"]})
    # CHN (Blatt, gebuchtes Konto 2691,1 / 403,7)
    c = F["CHN"]
    zf["CHN"]["dienste"] = {"pct": c["geheimdienste"]["pct"], "kosten_t": c["geheimdienste"]["kosten_t"],
                            "slots": c["geheimdienste"]["slots"],
                            "beleg": "Blatt z_intel · zh01.py dienste --fraktion CHN --pct 30 --konto 2691.1"}
    zf["CHN"]["force_projection"] = {"kosten_t": c["force_projection"]["kosten_t"], "pct": c["force_projection"]["pct"]}
    zf["CHN"]["aufwertung_zug6"] = {
        "ziel_tsk": c["ziel_tsk"], "modernisierung_t": c["modernisierung"]["kosten_t"], "advanced_t": c["advanced"]["kosten_t"],
        "hochtechnologie": {"state_of_the_art": c["state_of_the_art"]["kosten_t"],
                            "future_sp": {"stueck": c["future_sp"]["stueck"], "t": c["future_sp"]["kosten_t"]},
                            "asat": {"stueck": c["asat"]["stueck"], "t": c["asat"]["kosten_t"]},
                            "sprengkoepfe": {"stueck": c["sprengkoepfe"]["stueck"], "t": c["sprengkoepfe"]["kosten_t"]}},
        "kategorie_neu": c["kategorie_neu"], "q_bd01": c["q_bd01"],
        "tranche_rest_verfallen_t": c["tranche_rest_t"], "bodenkonto_verfallen_t": c["konto_rest_verfallen_t"],
        "beleg": "Blatt kopie_Zug6_CHN.bereinigt.txt (z_fp 34,5, z_modern 20, z_advanced 67, z_future 15, z_asat 2, "
                 "z_koepfe 11, z_zieltsk luft); SotA 0 laut Antwort r2; Konto 2691,1/403,7 gebucht (Z6-045) statt "
                 "2567,7 aus zh01_blattlesen (B14); zh01_zug6.json"}
    for posten, t, st_, leiter in (("geheimdienste", c["geheimdienste"]["kosten_t"], None, "MASSE"),
                                   ("force_projection", c["force_projection"]["kosten_t"], None, "MASSE"),
                                   ("modernisierung", c["modernisierung"]["kosten_t"], None, "MASSE"),
                                   ("advanced", c["advanced"]["kosten_t"], c["advanced"]["punkte"], "PRAEZISION"),
                                   ("state_of_the_art", 0.0, 0, "HOCHTECHNOLOGIE"),
                                   ("future_sp", c["future_sp"]["kosten_t"], c["future_sp"]["stueck"], "HOCHTECHNOLOGIE"),
                                   ("asat", c["asat"]["kosten_t"], c["asat"]["stueck"], "HOCHTECHNOLOGIE"),
                                   ("sprengkoepfe", c["sprengkoepfe"]["kosten_t"], c["sprengkoepfe"]["stueck"], "HOCHTECHNOLOGIE")):
        z = {"zug": 6, "jahr": JAHR, "fraktion": "CHN", "posten": posten, "t": t, "leiter": leiter}
        if st_ is not None:
            z["stueck"] = st_
        zb.append(z)
    setze(gs, "factions.CHN.bd01.qualitaet.luft", c["kategorie_neu"], alt="legacy", protokoll=p)
    p.append(("zeughaus.fraktionen.CHN.*", None, f"Summe {c['summe_t']} t von {c['konto_t']} t"))
    # EU (Vertreterblatt)
    e_ = F["EU"]
    zf["EU"]["dienste"] = {"pct": e_["geheimdienste"]["pct"], "kosten_t": e_["geheimdienste"]["kosten_t"],
                           "slots": e_["geheimdienste"]["slots"],
                           "beleg": "Vertreterblatt boden.geheimdienste_pct 6 · zh01.py dienste --fraktion EU --pct 6 --konto 1919.4"}
    zf["EU"]["force_projection"] = {"kosten_t": e_["force_projection"]["kosten_t"], "pct": e_["force_projection"]["pct"]}
    zf["EU"]["aufwertung_zug6"] = {
        "ziel_tsk": e_["modernisierung"]["ziel_tsk"], "modernisierung_t": e_["modernisierung"]["kosten_t"], "advanced_t": 0.0,
        "hochtechnologie": {}, "tranche_rest_verfallen_t": e_["tranche_rest_verfallen_t"],
        "bodenkonto_verfallen_t": e_["konto_rest_verfallen_t"],
        "vergleich_modernisierung": "verloren gegen CHN (Z-2c) — keine Kategorieaenderung der see",
        "beleg": "Vertreterblatt zug6/sv01/blatt_EU_z6.json Zeile boden (SV-01 A3/V2, Z6-044); Prozent gegen das "
                 "gebuchte Konto 1919,4 (Z6-045), nicht gegen die 1670,6 der Blattbegruendung"}
    for posten, t in (("geheimdienste", e_["geheimdienste"]["kosten_t"]),
                      ("force_projection", e_["force_projection"]["kosten_t"]),
                      ("modernisierung", e_["modernisierung"]["kosten_t"])):
        zb.append({"zug": 6, "jahr": JAHR, "fraktion": "EU", "posten": posten, "t": t, "leiter": "MASSE"})
    # USA / RUS (NPC, wie vorgeschlagen)
    for f in ("USA", "RUS"):
        n = F[f]
        bk = zf[f]["bodenkonto"]
        bk.update({"letzter_zug": 6, "konto_t_zug6": n["konto_t"], "tranche_t_zug6": n["tranche_t"],
                   "ausgaben_mrd_usd_zug6": n["ausgaben_mrd"], "vortrag_t_zug6": n["vortrag_t"],
                   "zug6_beleg": n["beleg"] + "; c2 gerechnet " + n["c2_gerechnet"] + ", Delta V " + n["c2_deltav"]})
        zf[f]["dienste"] = dict(n["geheimdienste"], beleg="HE-25 Fortschreibung (Z5-023), Z6-062 Nr. 1")
        zf[f]["force_projection"] = dict(n["force_projection"])
        zb.append({"zug": 6, "jahr": JAHR, "fraktion": f, "posten": "geheimdienste", "t": n["geheimdienste"]["kosten_t"],
                   "leiter": "MASSE"})
        if n["force_projection"]["kosten_t"]:
            zb.append({"zug": 6, "jahr": JAHR, "fraktion": f, "posten": "force_projection",
                       "t": n["force_projection"]["kosten_t"], "leiter": "MASSE"})
        p.append((f"zeughaus.fraktionen.{f}.bodenkonto.konto_t_zug6", None, n["konto_t"]))
    # Tonnenvergleiche (Z-2c) — Wirkung auf die Serie offen (RG Z5-006)
    gs["zeughaus"]["vergleich_zug6"] = {
        p_: {"sieger": v["sieger"], "rangliste_t": v["rangliste_t"], "wirkung_regel": v["wirkung"] if "wirkung" in v else None}
        for p_, v in Z["vergleich"].items()}
    gs["zeughaus"]["vergleich_zug6"]["_vermerk"] = (
        "Ausserhalb der Serienwertung gebucht wie R6 WS-scoring (Rundenscore 0). Ob die Budget-Extras "
        "(Geheimdienste 1x extra auf der Erde, Force Projection automatisch auf der Erde) in den Rundenscore "
        "eingehen, ist RG Z5-006 — in Zug 6 ENTSCHEIDUNGSERHEBLICH (CHN gewinnt beide). Dem Tisch.")
    # Bodenkonto-Vorschau Zug 7 (Vermerk, kein Konto)
    for f, v in Z["vorschau_zug7"].items():
        zf[f]["bodenkonto"]["zug7_vorschau"] = dict(v, vermerk="VORSCHAU, kein Konto. Gebucht wird das Zug-7-Konto "
                                                    "mit dem tatsaechlichen Vortrag 2032 zu Beginn von Zug 7 (HE-15).")
        p.append((f"zeughaus.fraktionen.{f}.bodenkonto.zug7_vorschau", None, v["V1_vortrag_nach_finalize"]["bodenkonto_t"]))
    # Sprengkoepfe: Bestand = Buchungssumme (T3)
    p = P("Sprengkoepfe (T3)")
    gd = Z["sprengkoepfe_gedeckt"]
    for f in ("CHN", "IND"):
        g = gd[f]
        basis = opt.chn_basis if (f == "CHN" and opt.chn_basis is not None) else g["gedeckt"]
        if basis != g["gedeckt"]:
            befunde.append(f"Sprengkoepfe {f}: Basis per --chn-sprengkoepfe-basis {basis} gesetzt, gedeckt waeren {g['gedeckt']}")
        sk = zf[f]["sprengkoepfe"]
        alt_l, alt_n = sk["lager"], gs["factions"][f]["nukes"]
        zuwachs = F["CHN"]["sprengkoepfe"]["stueck"] if f == "CHN" else 0
        neu = basis + zuwachs
        if (alt_l, alt_n) != (neu, neu):
            zb.append({"zug": 6, "jahr": JAHR, "fraktion": f, "posten": "bestandsbereinigung_sprengkoepfe",
                       "lager_alt": alt_l, "nukes_alt": alt_n, "gedeckt_vor_zug6": g["gedeckt"], "basis_gebucht": basis,
                       "kette": g["kette"], "regelref": "CLAUDE.md §2 Bestand = Buchungssumme; T3 (Z6-052) Abschnitt 2"})
        setze(gs, f"zeughaus.fraktionen.{f}.sprengkoepfe.lager", neu, alt=alt_l, protokoll=p)
        setze(gs, f"zeughaus.fraktionen.{f}.sprengkoepfe.kum_masse_t", round(neu * 10.0, 1), protokoll=p)
        setze(gs, f"factions.{f}.nukes", neu, alt=alt_n, protokoll=p)
        if zuwachs:
            sk["im_bau_zug6"] = {"stueck": zuwachs, "kosten_t": F["CHN"]["sprengkoepfe"]["kosten_t"],
                                 "p_stufe": F["CHN"]["sprengkoepfe"]["p_stufe"], "fertig_zug": JAHR,
                                 "bauzeit_a": F["CHN"]["sprengkoepfe"]["bauzeit_a"]}
        sk["bereinigung_zug6"] = {"kette": g["kette"], "gedeckt": g["gedeckt"], "lager_vorher": alt_l,
                                  "nukes_vorher": alt_n, "zuwachs_zug6": zuwachs, "bestand": neu,
                                  "beleg": "zh01_zug6.sprengkoepfe_gedeckt (SETUP + zeughaus.buchungen)"}

    # ------------------------------------------------------------------ 5 ERDE-01
    p = P("ERDE-01 Wirtschaft")
    res, bu = es["truth"]["ressourcen"], es["truth"]["buchungen"]
    bel_b = ("bip2031_kombiniert.py (Termtabelle, Beleg zug6/aufloesung/wirtschaft_kombiniert/bip2031_kombiniert.json) "
             "auf wirtschaft/wirtschaft_zug6.py + wirtschaft_nach/wirtschaft_nach.py; Wuerfe W-006-WN01..13; Z6-062 Nr. 7")
    for blk, b in B["bloecke"].items():
        terme = " · ".join(f"{t['term'].split(' (')[0]} {t['pp']:+.4f}" for t in b["terme"] if t["pp"] and t["art"] != "niveau")
        bu.append({"id": f"Z6-BIP-{blk}", "zug": ZUG, "fraktion": blk, "konto": "bip_bio_usd", "delta": b["delta_rate"],
                   "grund": f"Zug-6-Wirtschaftsdomaene {b['rate_pp']:+.4f} Pp (Jahr 2031, kombiniert Z6-062 Nr. 7) — {terme}",
                   "beleg": bel_b})
        if b["delta_niveau"]:
            bu.append({"id": f"Z6-C4ES-{blk}", "zug": ZUG, "fraktion": blk, "konto": "bip_bio_usd", "delta": b["delta_niveau"],
                       "grund": f"C-4 Einzelsanktion Chinas gegen die EU, Niveau einmalig {b['niveau_pp']} % auf BIP 2030 "
                                f"{b['bip_2030']} (additiv, Z6-053 Nr. 5); Verhaltenswurf W-006-0001 39 > 26 NEIN",
                       "beleg": "erde01_engine.py sanktion einzelsanktion · wirtschaft/wirtschaft_zug6.py (belege/*.txt)"})
        setze(es, f"truth.ressourcen.{blk}.bip_bio_usd", b["bip_2031"], alt=b["bip_2030"], protokoll=p)
    wn = lade(os.path.join(A, "wirtschaft_nach", "buchungen_vorschlag_nach.json"))
    for z in wn["buchungen"]:
        if z["konto"] != "q_raum":
            continue
        bu.append({k: z[k] for k in ("id", "zug", "fraktion", "konto", "delta", "grund", "beleg")})
        alt = res[z["fraktion"]]["q_raum"]
        neu = round(alt + z["delta"], 6)
        setze(es, f"truth.ressourcen.{z['fraktion']}.q_raum", neu, alt=alt, protokoll=p)
        setze(es, f"module.erde01.daten.c9.q_raum.{z['fraktion']}", neu, alt=alt, protokoll=p)
    # Erhaltungssatz
    summen = {}
    for b in bu:
        k = (b["fraktion"], b["konto"])
        summen[k] = round(summen.get(k, 0.0) + b["delta"], 6)
    for fr, konten in res.items():
        for konto, bestand in konten.items():
            if abs(summen.get((fr, konto), float("nan")) - bestand) > 1e-6:
                raise SystemExit(f"ABBRUCH Erhaltungssatz: {fr}.{konto} Bestand {bestand} != Buchungssumme {summen.get((fr, konto))}")

    p = P("ERDE-01 Innen/verdeckt")
    vi = lade(os.path.join(A, "verdeckt_innen", "buchungsvorschlaege.json"))["buchungen"]
    W = lade(os.path.join(A, "verdeckt_innen", "wuerfe.json"))["wuerfe"]
    setze(es, "truth.regime.china.repression", 1.0, alt=0.8, protokoll=p)
    setze(es, "truth.regime.indien.repression", 0.6, alt=0.4, protokoll=p)
    sta = es["module"]["erde01"]["daten"]["staaten"]
    setze(es, "module.erde01.daten.staaten.china.repression",
          {"wert": 1.0, "beleg": "Z6-053 Nr. 8 (CHN »alle Hebel« -> nur Repression 0,8 -> 1,0)", "vorher": sta["china"]["repression"]},
          protokoll=p)
    sta["indien"]["repression"]["beleg_zug6"] = "truth.regime.indien.repression 0,4 -> 0,6 nachgezogen (Z6-036, T3 Z6-052 Abschnitt 2)"
    gz = es["module"]["gz01"]["daten"]["druck"]["indien"]["eu"]
    gz_neu = next(x for x in vi if x["pfad"] == "module.gz01.daten.druck.indien.eu")["neu"]
    gz["zug5"] = {k: gz[k] for k in list(gz) if k != "zug5"}
    gz.update(gz_neu)
    gz.update({"zufluesse_zug6": {}, "zerfall_je_zug": 0.25,
               "beleg": "gz01_calc.py druck indien eu --stand=29.3 --medienfreiheit=0.88 --z=1.045 "
                        "(verdeckt_innen/gz01_druck.jsonl Zeile 1), GZ-1 §2; T3 GZ-01-Zerfall ohne neue Op"})
    p.append(("module.gz01.daten.druck.indien.eu.stand", 29.3, gz_neu["stand"]))
    kas = next(x for x in vi if x["pfad"].startswith("module.erde01.daten.staaten.<block>.kaskade"))["neu"]
    nrw = {x["nr"]: x for x in W}
    blk_nr = {"usa": (2, 8, 14), "eu": (3, 9, 15), "indien": (4, 10, 16), "china": (5, 11, 17),
              "russland": (6, 12, 18), "rest": (7, 13, 19)}
    for s, (nc, nk, nt) in blk_nr.items():
        co, ka, te = nrw[nc], nrw[nk], nrw[nt]
        ro = te["roh"]
        sta[s]["zug6_innen"] = {
            "coup_a2": {"wurf": co["roh"]["wurf"]["id"], "w10000": co["roh"]["wurf"]["ergebnis"],
                        "p_varianten": co["p_varianten"], "treffer": False, "robust": co["robust"]},
            "kaskade_b2": {"wurf": ka["roh"]["wurf"]["id"], "w10000": ka["roh"]["wurf"]["ergebnis"], "b": ka["b"],
                           "z": ka["z"], "p_je_zug": kas[s], "ergebnis": ka["ergebnis"]},
            "terror_a74": {"T": te["T"], "ergebnis": te["ergebnis"], "klasse": ro.get("klasse"),
                           "akteur": ro.get("akteur_typ") and f"{ro['akteur_typ']} {ro['akteur_name']}",
                           "beschreibung": ro.get("beschreibung"), "rally_faehig": ro.get("rally_faehig"),
                           "wuerfe": [w["id"] for w in (ro.get("wurf_lage"), ro.get("wurf_akteur"), ro.get("wurf_klasse")) if w]},
            "beleg": "verdeckt_innen/wuerfe.json (wuerfe_zug6.py, Seeds coup 20310108 / aufloesung 20310103)"}
        p.append((f"module.erde01.daten.staaten.{s}.zug6_innen", None, f"coup kein Treffer · Kaskade {ka['ergebnis']} · Terror {te['ergebnis']}"))
    g13 = next(x for x in vi if x["pfad"].startswith("G-13"))["neu"]
    es["module"]["erde01"]["daten"].setdefault("hybrid", {}).setdefault("g13", {}).setdefault("indien", {})["eu"] = dict(
        g13, wurf="W-006-0025", regelref="G-13", beleg="Z6-053 Nr. 14; verdeckt_innen/wuerfe.json Nr. 22")
    p.append(("module.erde01.daten.hybrid.g13.indien.eu", None, "Infiltration, unentdeckt"))

    p = P("ERDE-01 Krieg")
    kr = copy.deepcopy(kg["K6-25"]["neu"])
    kr["kontakte_e22_vorgemerkt"] = {k["pfad"].split(".")[1]: k["neu"] for k in K if k["nr"] in
                                     [f"K6-{i}" for i in range(26, 33)]}
    kr["kontakte_e22_vermerk"] = ("E-2.2 oeffentlicher Akt: Kontakt bei allen sieben Staaten. beliefs ist leer; wn01 V5 "
                                  "verlangt innenbild je Eintrag — gebucht mit der Vollaufstellung (Z6-053 Nr. 1), bis "
                                  "dahin hier.")
    zi = lade(os.path.join(A, "krieg", "zoomin_anforderungspaket.json"))
    kr["zoomin"] = {"gefecht": "ZI-2031-01", "status": "VORGEMERKT — Anforderungspaket bestaetigt (Z6-063 IND, Z6-064 CHN), "
                                                        "NICHT gespielt; nach Zugschluss (OF-HK-107 A+F), Rueckbuchung als Kriegslage Zug 6",
                    "art": zi["art"], "ort": "H-TWS Taiwanstrasse, Landezone TW-N (Z6-063/Z6-064)",
                    "kriegsziel": "Landungskopf Nordtaiwan (TW-N); Kriegsziel Einnahme Taiwans (Z6-064)",
                    "paket": "zug6/aufloesung/krieg/zoomin_anforderungspaket.json",
                    "kontingent_a_kriegszug": zi["kontingent_a_kriegszug"],
                    "handoff": "nicht angelegt — V7-Pflichtfelder (lage, ziele, abbruchkriterien, rueckuebersetzung, "
                               "uhr_sync) entstehen beim Spielen des Zoom-ins"}
    kr["twn_lw01_bestand"] = {"datei": "kampagne/lw01_twn_bestand.json", "guete": "C",
                              "vermerk": "Abnahme durch den Tisch offen"}
    kr["sota"]["wirkung"] = {"heer": "5 -> 1", "luft": "5 -> 1", "see": "5 -> 2", "nach": "E-1 (Z6-062 Nr. 9)"}
    kr["a_twn"] = {"wert": 1.0, "marke": "S", "beleg": "Z6-062 Nr. 9"}
    es["module"]["erde01"]["daten"].setdefault("kriegsregister", []).append(kr)
    p.append(("module.erde01.daten.kriegsregister", None, kr["id"]))
    for nr in ("K6-22", "K6-23", "K6-24"):
        o = copy.deepcopy(kg[nr]["neu"])
        o["zug_stand"] = ZUG
        fr = o["fraktion"]
        es["postfach"][fr]["archiv"].append(o)
        p.append((f"postfach.{fr}.archiv", None, o["id"]))
    # Postfach: alle Orders des Zuges 6 aufgeloest ins Archiv
    for fr, fach in es["postfach"].items():
        bleib = []
        for o in fach["orders"]:
            if o.get("zug") == ZUG or o.get("zug_stand") == ZUG:
                o["aufgeloest"] = True
                fach["archiv"].append(o)
                p.append((f"postfach.{fr}.archiv", None, o.get("id")))
            else:
                bleib.append(o)
        fach["orders"] = bleib

    # Wurfprotokoll (WN-01 Pflicht 5)
    p = P("ERDE-01 audit.wuerfe")
    aw = es["audit"]["wuerfe"]
    vorhanden = {w["id"] for w in aw}

    def wurf_rein(w, **extra):
        w = dict(w, **extra)
        w.setdefault("zug", ZUG)
        if w["id"] in vorhanden:
            raise SystemExit(f"ABBRUCH: Wurf {w['id']} steht schon in audit.wuerfe")
        aw.append(w)
        vorhanden.add(w["id"])
        p.append(("audit.wuerfe", None, w["id"]))

    def such(d):
        if isinstance(d, dict):
            if str(d.get("id", "")).startswith("W-006-") and "wurf" in d and "ergebnis" in d and "stufe" in d:
                yield d
            for v in d.values():
                yield from such(v)
        elif isinstance(d, list):
            for v in d:
                yield from such(v)
    for x in W:
        for w in such(x.get("roh")):
            wurf_rein({k: w[k] for k in ("id", "zug", "stufe", "seed", "wurf", "ergebnis", "zweck", "regelref")},
                      quelle="zug6/aufloesung/verdeckt_innen/wuerfe.json Nr. %d" % x["nr"])
    dw = nrw[20]
    wurf_rein({"id": "W-006-0026", "zug": ZUG, "stufe": "aufloesung", "seed": dw["seed"], "wurf": "1" + dw["wurf"],
               "ergebnis": dw["ergebnis_wurf"], "zweck": "DW-01 §5.2 Sabotage (Datenvergiftung) IND -> TWN, Umfang 5, ff — kein Effekt",
               "regelref": "DW-01 §5.2", "id_hinweis": "dw01.py angriff vergibt keine Wurf-ID; Nummer beim Buchen vergeben "
                                                       "(verdeckt_innen/buchungsvorschlaege.json)",
               "quelle": "zug6/aufloesung/verdeckt_innen/wuerfe.json Nr. 20"})
    for w in lade(os.path.join(A, "wirtschaft_nach", "wuerfe.json"))["wuerfe"]:
        wurf_rein({k: w[k] for k in ("id", "stufe", "seed", "wurf", "ergebnis", "zweck", "regelref")},
                  id_motor=w.get("id_motor"), befehl=w.get("befehl"), quelle="zug6/aufloesung/wirtschaft_nach/wuerfe.json")
    for w in lade(os.path.join(A, "krieg", "wuerfe.json")):
        if str(w.get("id", "")).startswith("W-006-"):
            wurf_rein({k: w[k] for k in ("id", "zug", "stufe", "seed", "wurf", "ergebnis", "zweck", "regelref")},
                      id_motor=w["id_motor"], nonce=w["nonce"], verluste_gefallene=w["verluste_gefallene"],
                      quelle="zug6/aufloesung/krieg/wuerfe.json")

    # Domaenen Zug 6, Regler, Rechenprotokoll, Kopf
    p = P("ERDE-01 Domaenen/Kopf")
    bb = B["bloecke"]
    d6 = {
        "wirtschaft": {"status": "aufgeloest", "text": " · ".join(
            f"{blk} {b['bip_2030']} -> {b['bip_2031']} Bio USD ({b['summe_pp']:+.4f} Pp)" for blk, b in bb.items())
            + ". Kombiniert nach Z6-062 Nr. 7 (Zivilkonto-Pauschale + Ersatzhandels-Erosion 0,35); Glaettung WK-1a "
              "vorwaerts, 2030 nicht rueckgebucht. C-7 China W-006-WN01 2W10 = 15 gegen 5,6: keine Kaskade. WK-1c "
              "Dekaden-/Bruchwurf 2030-2040 W-006-WN02..13: kein Bruch. Kein WK-2-Kriegsschock auf w_index (prozeduren.md).",
            "terme": {blk: [{"term": t["term"], "pp": t["pp"], "art": t["art"]} for t in b["terme"]] for blk, b in bb.items()},
            "beleg": "zug6/aufloesung/wirtschaft_kombiniert/bip2031_kombiniert.json"},
        "innenpolitik": {"status": "aufgeloest", "text":
            "A-2 Coup-Wuerfe W-006-0002..0007: kein Treffer in jeder Lesart. B-2 Kaskade W-006-0008..0013: alle ruhig. "
            "A-7.4 Terror: USA V1 Nadelstich (T5), INDIEN V2 Anschlag, Tote zweistellig (T2 ethnonationalistisch-"
            "separatistisch, nicht rallyfaehig, Wachstumskanal 0), uebrige kein Vorfall. Repression China 0,8 -> 1,0 "
            "(Z6-053 Nr. 8), Indien 0,4 -> 0,6 nachgezogen (T3). GZ-01 indien->eu 29,3 -> 21,98 (Zerfall, G2)."},
        "intel": {"status": "aufgeloest", "text":
            "IND Sabotage (Datenvergiftung) gegen Taiwans Rechenzentren W-006-0026 1W10 = 1 gegen 8+: kein Effekt; "
            "Entdeckung W-006-0024 92 > 60: unentdeckt. IND G-13 Infiltration Lieferkette gegen EU W-006-0025 13 > 8: "
            "unentdeckt, latent (3 Zuege). CHN Cyber gegen TWN findet nicht statt (Cyberdifferenz 0, Z6-053 Nr. 15). "
            "C-4 Verhaltenswurf EU W-006-0001 39 > 26: nein. Tonnenvergleich Geheimdienste (Z-2c): "
            + " · ".join(f"{x['fraktion']} {x['einsatz_t']}" for x in Z["vergleich"]["geheimdienste"]["rangliste_t"])
            + f" -> Sieger {', '.join(Z['vergleich']['geheimdienste']['sieger'])} (Wirkung auf die Serie: RG Z5-006 offen)."},
        "militaer": {"status": "aufgeloest", "text":
            "W2-2031-01 Taiwanstrasse: IND und CHN Angreifer, TWN Verteidiger. E-1 W-006-K01..K03 (Gefallene IND 14 102 · "
            "CHN 18 390 · TWN 6 608), BD-01 auf heer/luft/see: IND 64/54/50 -> 61/52/50, CHN 105/105/114 -> 101/101/109, "
            "TWN 6/6/6 -> 5/5/5; SotA SOTA-2031-IND-01 (4/4/3) danach TWN -> 1/1/2. IND forbiddenBreaksTotal 0 -> 1 "
            "(VB-6-01). Zoom-in ZI-2031-01 vorgemerkt, nicht gespielt. Kein Kernwaffeneinsatz.", "kriegsregister": "KR-2031-TWS"},
        "forschung": {"status": "aufgeloest", "text":
            "Delta V R6 (Seed 20310101), nachgeholte L1-Ration 2030: CHN NTR 1W6 = 6 erforscht (W1 ruht bis 2035); "
            "IND Starship-Traegerklasse 1W6 = 5 erforscht (SK-1 'erforscht', Kosten 1,0 t offen fuer Zug 7); EU "
            "Seekabel-/Pipelineueberwachung 1W6 = 2 gescheitert (Yoda als Werftauftrag zurueckgewiesen). NPC-Rationen "
            "USA/RUS/REST verfallen (Z6-062 Nr. 2)."},
        "aussenpolitik": {"status": "aufgeloest", "text":
            "IND UN-Sanktion un_umfassend gegen EU (Z6-053 Nr. 5, -5,0 Pp Impuls) und CHN Einzelsanktion gegen EU "
            "(-0,39 % Niveau) im BIP gebucht. EU-Vertretung: Haltung halten (SV-01 A3/V2)."},
    }
    es["module"]["erde01"]["daten"]["domaenen_zug6"] = d6
    es["module"]["erde01"]["daten"]["regler_zug6"] = {
        "china": {"repression_alt": 0.8, "repression_neu": 1.0, "ruestungsquote": "ANGESPANNT ab Zug 7 (Bestellzug 6, 4,0 %)",
                  "q_raum": res["china"]["q_raum"], "beleg": "Blatt + Antwort »Zu 4, 4%«; Z6-053 Nr. 8; Z6-062 Nr. 7"},
        "indien": {"repression_alt": 0.4, "repression_neu": 0.6, "ruestungsquote": "NORMATIV", "q_raum": res["indien"]["q_raum"],
                   "beleg": "T3 (Z6-052); Z6-053 Nr. 12; Antwort r3 ind_raumquote 0,29"},
        "eu": {"repression_neu": 0.2, "safety": 0.6, "ruestungsquote": "NORMATIV", "beleg": "Vertreterblatt erde01_regler"}}
    es["audit"]["rechenprotokolle"].append({
        "id": "R-Z6-01", "zug": ZUG, "mechanik": "WN-01 Pflicht 4", "gegenstand": "BIP 2031 kombiniert, q_raum",
        "ergebnis": " · ".join(f"{blk} {b['bip_2030']} -> {b['bip_2031']}" for blk, b in bb.items()),
        "regelref": "WK-01 WK-1a/WK-1c/WK-2/WK-3.2-Ersatz DW-01 §2.4; C-3; C-4; C-9; Z6-062 Nr. 7"})
    es["audit"]["rechenprotokolle"].append({
        "id": "R-Z6-02", "zug": ZUG, "mechanik": "BD-01 §7 / E-1", "gegenstand": "W2-2031-01 Verlustbuchung",
        "ergebnis": "K6-01..K6-21 (krieg/buchungen_vorschlag.json), a(TWN) 1,0 [S]", "regelref": "BD-01 Rev. D §7; Z6-062 Nr. 9"})
    es["kopf"]["zug"] = ZUG
    es["kopf"]["uhr"]["datum_ingame"] = f"{JAHR}-12-31"
    es["kopf"]["aenderungslog"].append({"zug": ZUG, "hausentscheidung": True, "eintrag":
        "Zug 6 (2031) scharf gebucht mit zug6/skripte/buchung_zug6.py: Delta V R6, BIP 2031 kombiniert (Z6-062 Nr. 7), "
        "innen/verdeckt, Krieg W2-2031-01 (E-1/BD-01, SotA), ZH-01, SV-01. Zoom-in ZI-2031-01 vorgemerkt."})
    p.append(("kopf.zug", 5, ZUG))
    return log, befunde


# ======================================================================== Ablage
def sitreps_und_work(st, A, schreiben):
    """Delta-V-Ablage aus der finalize-Kopie: work/, saves/, sitreps/ (SITREPs bereinigt)."""
    kop = os.path.join(A, "deltav", "kopie")
    ziele = []
    for rel in ("work/journal_R6.jsonl", "work/worksheets_2031.json", "work/antworten_2031.json",
                "work/antworten_2031_versuch1.json", "work/orders_2031.json", "saves/gamestate_R5_J2031.json"):
        ziele.append((os.path.join(kop, rel), os.path.join(st, rel), None))
    for f in ("CHN", "EU", "IND"):
        ziele.append((os.path.join(kop, "sitreps", f"sitrep_{f}_2031.md"), os.path.join(st, "sitreps", f"sitrep_{f}_2031.md"), f))
    for q, z, f in ziele:
        if os.path.exists(z):
            raise SystemExit(f"ABBRUCH: {z} existiert schon — Zug 6 bereits abgelegt?")
    if not schreiben:
        return [z for _, z, _ in ziele]
    for q, z, f in ziele:
        os.makedirs(os.path.dirname(z), exist_ok=True)
        if f is None:
            shutil.copy2(q, z)
            continue
        zeilen = open(q, encoding="utf-8").read().split("\n")
        raus = [l for l in zeilen if "2031 ist kein Rationsjahr" in l]
        zeilen = [l for l in zeilen if "2031 ist kein Rationsjahr" not in l]
        zeilen = [l.replace("Befunde zu eigenen Befehlen: 1", f"Befunde zu eigenen Befehlen: {1 - len(raus)}")
                  if l.startswith("▸ Befunde zu eigenen Befehlen") else l for l in zeilen]
        if f == "IND":
            zeilen = [("   · Starship-Trägerklasse: Kosten 1,0 t — offene Zahlung, wird in Zug 7 aus "
                       "industrial.available_t abgezogen  [research.md »Kosten und Würfe« · Z6-062 Nr. 3]")
                      if "industrial.available_t: 4.0 → 3.0" in l else l for l in zeilen]
        open(z, "w", encoding="utf-8").write("\n".join(zeilen))
    return [z for _, z, _ in ziele]


def journal(st, log, befunde, B, Z, val, stamp):
    bb = B["bloecke"]
    eintraege = [
        {"id": "Z6-BU-01", "zug": ZUG, "typ": "buchung", "ref": "buchung_zug6.py",
         "betrifft": "Scharfe Buchung Zug 6 (2031)",
         "text": (f"Snapshots snapshots/*_vor_zug6_BUCHUNG.json ({stamp}). Gebucht: Delta V R6 aus finalize-Kopie "
                  f"(Forschung CHN NTR, IND Starship, EU gescheitert; Boiloff; Restraum 2032; Scoring leer), NPC-Rationen "
                  f"verfallen, IND-Starship 1,0 t offen Zug 7; SV-01 EU A3/V2; Krieg W2-2031-01 K6-01..21; ZH-01 Zug 6 "
                  f"(CHN gegen 2691,1/403,7, EU Vertreterblatt, IND Dienste 0 %/SotA 110 t, USA/RUS NPC); Sprengkoepfe "
                  f"Bestand = Buchungssumme; BIP 2031 kombiniert china {bb['china']['bip_2031']} · eu {bb['eu']['bip_2031']} · "
                  f"indien {bb['indien']['bip_2031']}; q_raum CHN/IND; Repression CHN 1,0 / IND 0,6; GZ-01 21,98; "
                  f"G-13-Register; Kriegsregister KR-2031-TWS; audit.wuerfe Zug 6; Uhr 6 / 2031-12-31, Delta V 6 / 2032. "
                  f"Gatter: " + " · ".join(f"{k} rc {v[0]}" for k, v in val.items())),
         "status": "gebucht"},
        {"id": "Z6-BU-02", "zug": ZUG, "typ": "befund", "ref": "T3, CLAUDE.md §2",
         "betrifft": "Sprengkoepfe: gedeckt ist keiner der beiden Altwerte bei China",
         "text": ("Kette aus zeughaus.buchungen: CHN SETUP 700 + Zug 2 20 + Zug 3 26 (t 130, Stueck aus im_bau_zug3) + Zug 4 0 = "
                  f"{Z['sprengkoepfe_gedeckt']['CHN']['gedeckt']}; Stand trug lager 726 / nukes 700 — die 20 Koepfe aus Zug 2 "
                  "wurden bezahlt (100 t), aber nie dem Lager zugeschlagen. IND SETUP 190 + Zug 2 9 = 199 (lager gedeckt, "
                  "nukes 190 war ungebucht). Gebucht: Bestand = Buchungssumme, CHN zuzueglich 11 Koepfe Zug 6. Der Zuwachs "
                  "um 20 gegenueber dem SITREP Z3 (»700 -> 726«) ist China im naechsten SITREP zu nennen."),
         "status": "gebucht; Tisch informieren"},
        {"id": "Z6-BU-03", "zug": ZUG, "typ": "regelluecke", "ref": "RG Z5-006",
         "betrifft": "Budget-Extras jetzt entscheidungserheblich",
         "text": ("Tonnenvergleiche Zug 6: Geheimdienste und Force Projection gewinnt CHN (807,3 / 928,4 t). R6 buchte den "
                  "Rundenscore 0 (Budget-Extras ausserhalb der Serienwertung). Zaehlen die Extras als Rundenscore, waere CHN "
                  "eindeutiger Rundensieger und die Serie ginge 0 -> 1. Nicht gebucht; dem Tisch."),
         "status": "offen"},
    ]
    for b in befunde:
        eintraege.append({"id": f"Z6-BU-{len(eintraege) + 1:02d}", "zug": ZUG, "typ": "befund", "ref": "buchung_zug6.py",
                          "betrifft": "Lauf", "text": b, "status": "offen"})
    ziele = [os.path.join(st, "zug6", "journal", "journal_zug6.jsonl")]
    if os.path.abspath(st) == os.path.join(REPO, "stand"):
        ziele.append(os.path.join(REPO, "zug6", "journal", "journal_zug6.jsonl"))
    for z in ziele:
        os.makedirs(os.path.dirname(z), exist_ok=True)
        with open(z, "a", encoding="utf-8") as fh:
            for e in eintraege:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    return [e["id"] for e in eintraege]


# ======================================================================== main
def main():
    ap = argparse.ArgumentParser(description="Scharfe Buchung Zug 6 (2031)")
    ap.add_argument("--stand", required=True, help="Arbeitsstand (Verzeichnis mit gamestate.json und erde01_state_schwarzesee.json)")
    ap.add_argument("--schreiben", action="store_true", help="scharf buchen (ohne: Trockenlauf)")
    ap.add_argument("--chn-sprengkoepfe-basis", dest="chn_basis", type=int, default=None,
                    help="Tischentscheid: Basis des CHN-Lagers vor Zug 6 statt der Buchungssumme")
    opt = ap.parse_args()
    st = os.path.abspath(opt.stand)
    A = os.path.join(st, "zug6", "aufloesung")
    GS, ES = os.path.join(st, GS_N), os.path.join(st, ES_N)
    gs, es = lade(GS), lade(ES)

    # Idempotenz
    grund = []
    if es["kopf"]["zug"] >= ZUG:
        grund.append(f"erde01 kopf.zug = {es['kopf']['zug']}")
    if gs["state"]["turnNumber"] >= ZUG:
        grund.append(f"gamestate turnNumber = {gs['state']['turnNumber']}")
    if any(b["id"].startswith("Z6-BIP-") for b in es["truth"]["buchungen"]):
        grund.append("Buchung Z6-BIP-* vorhanden")
    if any(os.path.exists(os.path.join(st, "snapshots", n))
           for n in ("gamestate_vor_zug6_BUCHUNG.json", "erde01_vor_zug6_BUCHUNG.json")):
        grund.append("Snapshot *_vor_zug6_BUCHUNG vorhanden")
    if grund:
        sys.exit("ABBRUCH — Zug 6 ist schon gebucht: " + "; ".join(grund))

    # Vorstand gegen die Quellen
    sha = subprocess.run(["sha256sum", GS, ES], capture_output=True, text=True).stdout.split()
    soll = open(os.path.join(A, "deltav", "echter_stand_vorher.sha256")).read().split()
    if [sha[0], sha[2]] != [soll[0], soll[2]]:
        print("WARNUNG: Vorstand weicht von den Quell-Pruefsummen ab — die Buchung prueft jeden Altwert einzeln.")

    # §0 Gatter auf dem Vorstand
    rc, out = lauf([sys.executable, GATTER, "--state", GS], cwd=REPO)
    print("Gatter (Vorstand):", kurz(out, 3))
    if rc != 0:
        sys.exit("ABBRUCH: Gatter meldet FEHLER auf dem Vorstand (CLAUDE.md §0)")

    # Rechnung (nur wo verlangt) — Belege unter zug6/aufloesung/
    B = bip2031_kombiniert.rechne(st)
    Z = zh01_zug6.rechne(st, B)

    gs1, es1 = copy.deepcopy(gs), copy.deepcopy(es)
    log, befunde = buche(st, gs1, es1, B, Z, opt)
    ablage = sitreps_und_work(st, A, False)

    print(f"\n{'SCHARF' if opt.schreiben else 'TROCKENLAUF'} — Buchungen je Bereich:")
    for bereich, prot in log:
        print(f"  {bereich}: {len(prot)}")
    print("  BIP 2031: " + " · ".join(f"{k} {v['bip_2030']} -> {v['bip_2031']}" for k, v in B["bloecke"].items()))
    print("  Ablage: " + ", ".join(os.path.relpath(z, st) for z in ablage))
    if not opt.schreiben:
        print("TROCKENLAUF — nichts geschrieben.")
        return 0

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap = os.path.join(st, "snapshots")
    os.makedirs(snap, exist_ok=True)
    s_gs, s_es = os.path.join(snap, "gamestate_vor_zug6_BUCHUNG.json"), os.path.join(snap, "erde01_vor_zug6_BUCHUNG.json")
    shutil.copy2(GS, s_gs)
    shutil.copy2(ES, s_es)
    # Belege der Rechnung
    for rel, obj in (("wirtschaft_kombiniert/bip2031_kombiniert.json", B), ("zh01/zh01_zug6.json", Z)):
        os.makedirs(os.path.dirname(os.path.join(A, rel)), exist_ok=True)
        speichere(os.path.join(A, rel), obj)
    # Kampagnendatei TWN (Guete C, Abnahme offen)
    tw = lade(os.path.join(REPO, "zug6", "kampagne", "lw01_twn_bestand.json"))
    tw["_status"] = "Kampagnendatei Guete C — Abnahme durch den Tisch offen (Z6-058, Z6-062 Nr. 9)"
    os.makedirs(os.path.join(st, "kampagne"), exist_ok=True)
    speichere(os.path.join(st, "kampagne", "lw01_twn_bestand.json"), tw)

    speichere(GS, gs1)
    speichere(ES, es1)
    val = gatter_und_validatoren(st)
    ok = all(v[0] == 0 for v in val.values())
    print("\nGatter und Validatoren (Nachstand):")
    for k, (r, o) in val.items():
        print(f"  {k}: rc {r}\n    " + kurz(o).replace("\n", "\n    "))
    if not ok:
        shutil.copy2(s_gs, GS)
        shutil.copy2(s_es, ES)
        for z in (s_gs, s_es):
            os.replace(z, z.replace("_BUCHUNG.json", f"_BUCHUNG_verworfen_{stamp}.json"))
        sys.exit("DURCHGEFALLEN — beide Staende aus den Snapshots zurueckgeschrieben (Snapshots als *_verworfen_* "
                 "behalten); keine SITREPs, Saves oder Journalzeilen abgelegt.")
    # WN-01-Ergebnis in audit.validator
    lauf([sys.executable, WN01, ES, "--write-back"])
    sitreps_und_work(st, A, True)
    os.makedirs(os.path.join(st, "saves"), exist_ok=True)
    shutil.copy2(GS, os.path.join(st, "saves", "gamestate_nach_zug6.json"))
    shutil.copy2(ES, os.path.join(st, "saves", "erde01_nach_zug6.json"))
    ids = journal(st, log, befunde, B, Z, val, stamp)
    g2, e2 = lade(GS), lade(ES)
    print(f"\nGEBUCHT — Delta V Zug {g2['state']['turnNumber']} / Jahr {g2['state']['currentYear']} · ERDE-01 Zug "
          f"{e2['kopf']['zug']} · {e2['kopf']['uhr']['datum_ingame']} · Journal {', '.join(ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
