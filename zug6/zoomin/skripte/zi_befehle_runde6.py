#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_befehle_runde6.py — orders_T<n>.json fuer die Harpoon-Zuege der Befehlsrunde 6 (ab 05:54, Harpoon-Zug 30 ff.).

NUR SPIELLEITUNG. Beide Spieler waehlten »schnell auflösen« (Z6-ZI-19): die Befehle der Runde 6 gelten als stehende
Befehle fuer jeden Harpoon-Zug bis zum ersten Wendepunkt; Taiwan nach vault/ki_twn_befehle_z6.json (neuer KI-Zyklus 0554,
GG-01 §15). Lesung Z6-ZI-19 (IND/CHN), Z6-ZI-20 (Rueckfrage U-Boote CHN), Tischentscheidung Z6-ZI-18 (J-10C Fremddaten).

  IND/CHN  text = BP-01-bereinigte Fassung woertlich (stand/zug6/eingang/befehle_ZI_R6_<F>.txt.bereinigt.txt; CHN dazu
           rueckfrage_ZI_R6_Uboote_CHN.txt.bereinigt.txt), Lesung des GM getrennt unter lesung_gm.
  TWN      text = befehlssatz_gg01 woertlich; gg01_pruefung = work/twn_pruefung_T30.json (gg01.py pruefe-befehle mit
           --lesart work/twn_lesart_T30.json; die Lesart wird hier aus dem Rohprotokoll erzeugt, Gruende je Zeile).

Kriterien (Z6-ZI-19, fest fuer alle Zuege der Runde; hier umgesetzt): K-L2, K-F4, K-F5, K-K, K-F6, K-GB; fort K-A/K-C/K-H.
Neu in Z6-ZI-21 [S] (fest, gelten fuer alle Seiten gleich):
  K-W6  Warnruf West (TWN S8 (e), S15): ergeht in der Plotphase des Zuges an jede feindliche oder nicht identifizierte
        Luftgruppe < 80 nm vor der Kueste, die noch keinen Warnruf erhielt (Wortlaut der KI, aeusserung_warnruf); ob der
        Kontakt »nicht abdreht«, zeigt seine Bewegung in diesem Zug: haelt er nach der Bewegung Kurs auf Taiwan (Kurs
        weicht < 90 Grad von der Peilung zur naechsten Kuestenstelle ab), gilt S8 (e) ab dem geplanten Feuer desselben
        Zuges, sofern er dann < 60 nm vor der Kueste steht und Gruppe oder > 400 kn ist.
  K-F7  TWN-Jaeger (S9 ein Ziel ein Schuetze): nur der ERSTE Schuetze der Zuweisung (Befehl E-2K) feuert, wenn nach der
        vorausberechneten Bewegung (a) das Ziel nach K-W6/S8 feindlich ist, (b) die Rotte Radar an hat und der Kontakt
        in Taiwans Lage eine Loesung Fair oder Good traegt, (c) Abstand <= Hoechstreichweite der AAM (Blatt, erster Wert),
        (d) die Rotte im befohlenen Jaegerraum steht. Je Flugzeug der Rotte eine Zweiersalve (»Je Ziel zwei
        Flugkoerper«), hoechstens so viele Salven wie das Ziel Flugzeuge zaehlt, im Rahmen des Bestands; »dann
        beobachten«: keine zweite Salve im selben Zug. Der zweite Schuetze feuert erst im Folgezug (S9).
  K-F8  Tien Kung haelt das Feuer auf ein Luftziel, das in diesem Zug seinem ersten Jaeger-Schuetzen zugewiesen ist und
        beschossen wird (S9 »ein Ziel ein Schuetze«); Flugkoerper im Anflug haben Vorrang (FEUERREGEL).
  K-F9  CHN-Begleitschutz J-10C (Feuerregel »erkannte Kampfflugzeuge«, K-F3, Z6-ZI-18): Ziel ist jede taiwanische
        Jaegerrotte mit ES-Kennung eines Jaegerradars und Loesung Fair/Good in Chinas Lage, Abstand nach der Bewegung
        <= PL-15-Hoechstreichweite; je Zielflugzeug ein J-10C mit Zweiersalve PL-15, Vorrang die Rotte, die einer
        Schlaggruppe am naechsten ist, hoechstens die Zahl der J-10C.
  K-F4  IND-MiG (Selbstverteidigung): R-73 nur auf Luftfahrzeuge, die im laufenden/vorigen Zug auf eigene oder
        chinesische Einheiten geschossen haben, mit eigener Loesung und in Reichweite; Salve wie K-F7.
  K-F6  SEAD (YJ-91 auf TK-III, Bodenziel) laeuft im Handweg (Resolver ohne Landzielmechanik), K-ARM im Antwortskript.

Aufruf: python3 zi_befehle_runde6.py <n>      (schreibt vault/hpn/work/orders_T<n>.json)
"""
import json
import os
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import zi_geo as G  # noqa: E402

ROOT = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
VAULT = os.path.normpath(os.path.join(HIER, "..", "vault"))
WORK = os.path.join(VAULT, "hpn", "work")
KOPF = "Regelinhalte: Harpoon V, © Admiralty Trilogy Group — privater Gebrauch, nicht veroeffentlichen"
GG01 = ("/root/.claude/skills/synced/2c0e114f-f980-4879-be59-84347099c9f5_db129feb-ec7e-452e-ac0f-412f398c1773/"
        "gg01-gegenwerk/scripts/gg01.py")

LESUNG_IND = {
    "journal": "Z6-ZI-19 (Lesung, K-L2, K-F4)",
    "zeilen": [
        "UNIT: IND-AIR-MIG29K-SZS | ACTION: Luftschutz ueber dem eigenen Verband (K-L2: Orbit ueber der vorausberechneten "
        "Lage IND-CV-1, Radar aus; Landung bei Restreichweite <= 136 nm), Feuer nur Selbstverteidigung (K-F4)",
        "UNIT: IND-AIR-MIG29K-ABF | ACTION: bleibt an Deck (keine Neubewaffnung befohlen)",
        "UNIT: IND-CV-1 / IND-DDG-1 / IND-FFG-1 | ACTION: Kurs und Fahrt wie bisher zum Treffpunkt, EMCON unveraendert "
        "(Geleit aktiv, Traeger passiv)",
        "UNIT: IND-SS-1 | ACTION: ohne neuen Befehl",
        "MELDUNG: alle eigenen Kontakte per Meldung an China (Form TL)",
        "FEUERREGEL: nur Selbstverteidigung (K-F4)",
    ],
}
LESUNG_CHN = {
    "journal": "Z6-ZI-19 (Lesung, K-F5, K-K, K-F6, K-GB), Z6-ZI-20 (U-Boote), Z6-ZI-18 (J-10C)",
    "zeilen": [
        "EMCON: alle Schiffe Radar an",
        "UNIT: Verband CHN (Schiffe) | SPEED: 18 kts | ACTION: Treffpunkt Feldmitte 1519, dort warten, bis der indische "
        "Verband dort ist, dann Landezone; Zickzack nach dem ersten eigenen Waffeneinsatz (K-T)",
        "UNIT: CHN-AIR-J16-SZS | ACTION: neues Ziel Ueberwasserkontakte vor Tamsui (K-F5), YJ-83K bei Loesung <= 64 nm",
        "UNIT: CHN-AEW-KJ500-1 | ACTION: etwas naeher an den Feind, wenn keine Gefahr (K-K)",
        "UNIT: CHN-AIR-J16 (SEAD, Flugplatzschlag), CHN-AIR-J10C-BGS | ACTION: weiter wie angesetzt (K-S, K-F6, K-GB)",
        "UNIT: CHN-SS-1 / CHN-SS-2 / CHN-SSN-1 | ACTION: leise Richtung Landezone; Feuer frei auf erkannte taiwanische "
        "Kriegsschiffe sowie Hilfs- und Versorgungsschiffe der Marine, zivile Schiffe nicht (Z6-ZI-20)",
        "FEUERREGEL: Feuer frei auf erkannte taiwanische Kriegsschiffe und Kampfflugzeuge (K-F3, K-F9)",
        "MELDUNG: alle eigenen Kontakte per Meldung an Indien (Form TL)",
    ],
}
# Zuweisung TWN (Befehl 1 E-2K): Kontakt -> (erster Schuetze, zweiter Schuetze, Jaegerraum-Felder des ersten)
NORD = {"2021", "2022", "2023", "2024", "2121", "2122", "2123", "2124", "2221", "2222", "2223", "2224", "2322", "2323",
        "2324", "2422", "2423", "2424"}
SUED = {"1819", "1820", "1821", "1918", "1919", "1920", "1921", "2018", "2019", "2020", "2118", "2119", "2120", "2220"}
MITTE = {"1815", "1816", "1817", "1818", "1914", "1915", "1916", "1917", "2014", "2015", "2016", "2017", "2117"}
OST = {"2216", "2217", "2315", "2316", "2415", "2416", "2514", "2515", "2516"}
ZUWEISUNG = {"CHN-AIR-J16-SEAD": ("TWN-AIR-F16-ALARM", "TWN-AIR-F16-CAP1", NORD | SUED),
             "CHN-AIR-J10C-BGS": ("TWN-AIR-F16-CAP2", "TWN-AIR-M2K-R3", NORD | SUED),
             "CHN-AIR-J16-FPS-HSI": ("TWN-AIR-M2K-ALARM2", "TWN-AIR-FCK1-R2", SUED),
             "CHN-AIR-J16-FPS-TAI": ("TWN-AIR-M2K-ALARM", "TWN-AIR-FCK1-R3", MITTE),
             "CHN-AIR-J16-FPS-HUA": ("TWN-AIR-FCK1-QRA", "TWN-AIR-F16-ESK", SUED)}
AAM_TWN = {"TWN-AIR-F16-ALARM": "W02_AIM_120C_7_AMRAAM", "TWN-AIR-F16-CAP2": "W02_AIM_120C_7_AMRAAM",
           "TWN-AIR-F16-CAP1": "W02_AIM_120C_7_AMRAAM", "TWN-AIR-F16-ESK": "W02_AIM_120C_7_AMRAAM",
           "TWN-AIR-M2K-ALARM2": "W01_Mica_RF", "TWN-AIR-M2K-ALARM": "W01_Mica_RF", "TWN-AIR-M2K-R3": "W01_Mica_RF",
           "TWN-AIR-FCK1-QRA": "W01_Tien_Chien_II", "TWN-AIR-FCK1-R2": "W01_Tien_Chien_II"}
_K = None


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def kueste(p):
    global _K
    if _K is None:
        _K = [{"x": float(x), "y": float(y)} for x in range(0, 82, 2) for y in range(-70, 26, 2)
              if G.ist_land({"x": float(x), "y": float(y)})]
    q = min(_K, key=lambda a: G.dist(a, p))
    return q, G.dist(q, p)


def lebt(U, uid):
    u = U.get(uid)
    return u is not None and u.get("status") not in ("SUNK", "CRASHED", "DESTROYED") and \
        not (u.get("_excon") or {}).get("am_boden") and int(u.get("anzahl") or 1) > 0


def ende(U, uid, plaene):
    """Vorausberechnete Lage nach der Bewegung dieses Zugs (Plan: Ziel, Fahrt)."""
    u = U[uid]
    if uid in plaene:
        z, v = plaene[uid][0], plaene[uid][1]
        return G.bewegt(u["position_nmi"], z, v)[0]
    return G.versetzt(u["position_nmi"], float(u.get("course_deg") or 0), float(u.get("speed_kts") or 0) / 20.0)


def landziel(st, lid):
    return next(l for l in st["master_plot"]["landziele"] if l["id"] == lid)["position_nmi"]


def plaene(st):
    """Plaene der Luftfahrzeuge fuer diesen Zug (eine Quelle fuer Feuervorhersage und Plotantwort).
    -> {uid: (ziel, v_kts, nach_ziel, radar|None, text)}"""
    U = {u["id"]: u for b in ("red", "blue") for u in st[b]["units"]}
    P = {}
    fj = landziel(st, "LZ-CHN-FLUGPLAETZE-FUJIAN")
    # ---- CHN
    for uid, lz in (("CHN-AIR-J16-SEAD", "TWN-TK3-D"), ("CHN-AIR-J16-FPS-HSI", "LZ-TWN-HSINCHU"),
                    ("CHN-AIR-J16-FPS-TAI", "LZ-TWN-TAICHUNG"), ("CHN-AIR-J16-FPS-HUA", "LZ-TWN-HUALIEN")):
        if lebt(U, uid):
            ex = U[uid].get("_excon") or {}
            if ex.get("gefeuert") or ex.get("rueckflug"):
                P[uid] = (fj, 485.0, "landen", None, "nach dem Waffeneinsatz Rueckflug Fujian, landen")
            else:
                P[uid] = (landziel(st, lz), 485.0, "halten", None, f"weiter wie angesetzt (K-S): Lage {lz}")
    if lebt(U, "CHN-AIR-J10C-BGS"):
        if lebt(U, "CHN-AIR-J16-FPS-HSI") and "CHN-AIR-J16-FPS-HSI" in P:
            z = G.bewegt(U["CHN-AIR-J16-FPS-HSI"]["position_nmi"], P["CHN-AIR-J16-FPS-HSI"][0], 485.0)[0]
            P["CHN-AIR-J10C-BGS"] = (z, 490.0, "begleiten", None, "Begleitschutz: vorausberechnete Lage der ersten "
                                     "Schlaggruppe (Hsinchu), Reisefahrt")
        else:
            P["CHN-AIR-J10C-BGS"] = (fj, 490.0, "landen", None, "Schlaggruppe nicht mehr in der Luft: Rueckflug")
    if lebt(U, "CHN-AIR-J16-SZS"):
        ex = U["CHN-AIR-J16-SZS"].get("_excon") or {}
        if ex.get("gefeuert"):
            P["CHN-AIR-J16-SZS"] = (fj, 485.0, "landen", None, "nach dem Waffeneinsatz Rueckflug Fujian")
        else:
            ziel = [c for c in st["red"]["contacts"] if c.get("gm_ref") in ("TWN-FFG-1", "TWN-FFG-2")
                    and c.get("klassifikation") == "OBERFLAECHE"]
            if ziel:
                z = U[ziel[0]["gm_ref"]]["position_nmi"]
                P["CHN-AIR-J16-SZS"] = (z, 485.0, "halten", None, f"K-F5: Lage Verband TAMSUI {ziel[0]['kontakt']}")
    for uid in ("CHN-AIR-J10C-SZS", "CHN-AIR-J20-JS"):
        if lebt(U, uid):
            P[uid] = (fj, 490.0, "landen", None, "Rueckflug nach dem Waffeneinsatz")
    if lebt(U, "CHN-AEW-KJ500-1"):
        P["CHN-AEW-KJ500-1"] = kk(st, U)
    # ---- IND
    if lebt(U, "IND-AIR-MIG29K-SZS"):
        m, cv = U["IND-AIR-MIG29K-SZS"], U["IND-CV-1"]
        z = G.versetzt(cv["position_nmi"], float(cv["course_deg"]), float(cv["speed_kts"]) / 20.0)
        if float(m.get("range_remaining_nmi") or 0) <= 136.0:
            P["IND-AIR-MIG29K-SZS"] = (z, 460.0, "landen", False, "K-L2: Restreichweite <= 136 nm -> Landung")
        else:
            P["IND-AIR-MIG29K-SZS"] = (z, 460.0, "halten", False, "K-L2: Luftschutz, Orbit ueber IND-CV-1")
    # ---- TWN
    E = {k: G.bewegt(U[k]["position_nmi"], v[0], v[1])[0] for k, v in P.items() if k in U}

    def abfang(uid, ziel, txt, rand=None, abst=10.0):
        u = U[uid]
        q = E.get(ziel) if ziel in E else ende(U, ziel, P)
        d = G.dist(u["position_nmi"], q)
        z = G.versetzt(u["position_nmi"], G.kurs(u["position_nmi"], q), max(0.0, d - abst))
        if rand:
            z = rand(z)
        P[uid] = (z, float(u["einheitendaten"]["speed_cruise_kts"]), "halten", True,
                  f"{txt}: {abst:g} nm vor der vorausberechneten Lage {q}")

    def r2320(z):
        if 30.0 <= z["x"] < 40.0 and 0.0 <= z["y"] < 10.0:
            z = {"x": 29.5, "y": z["y"]}
        return z
    if lebt(U, "TWN-AIR-F16-ALARM") and lebt(U, "CHN-AIR-J16-SEAD"):
        abfang("TWN-AIR-F16-ALARM", "CHN-AIR-J16-SEAD", "Befehl 3 Abfang #20, Grenze Feld 2320", r2320)
    elif lebt(U, "TWN-AIR-F16-ALARM"):
        P["TWN-AIR-F16-ALARM"] = (G.feld_mitte("2122"), 490.0, "halten", True, "Befehl 3: danach Feld 2122 halten")
    if lebt(U, "TWN-AIR-F16-CAP2") and lebt(U, "CHN-AIR-J10C-BGS"):
        abfang("TWN-AIR-F16-CAP2", "CHN-AIR-J10C-BGS", "Befehl 5 Abfang #21")
    elif lebt(U, "TWN-AIR-F16-CAP2"):
        P["TWN-AIR-F16-CAP2"] = (G.feld_mitte("2020"), 490.0, "halten", True, "Befehl 5: danach Feld 2020 halten")
    if lebt(U, "TWN-AIR-M2K-ALARM2") and lebt(U, "CHN-AIR-J16-FPS-HSI"):
        abfang("TWN-AIR-M2K-ALARM2", "CHN-AIR-J16-FPS-HSI", "Befehl 6 Abfang #22, nicht westlich Feld 1920",
               lambda z: {"x": max(z["x"], -10.0), "y": z["y"]})
    if lebt(U, "TWN-AIR-F16-CAP1"):
        P["TWN-AIR-F16-CAP1"] = (G.feld_mitte("2322"), 490.0, "halten", False, "Befehl 4 Feld 2322 halten, Radar aus")
    if lebt(U, "TWN-AIR-FCK1-R2"):
        q = E.get("CHN-AIR-J16-FPS-HSI")
        rad = bool(q) and G.dist(G.feld_mitte("2119"), q) < 30.0
        P["TWN-AIR-FCK1-R2"] = (G.feld_mitte("2119"), 520.0, "halten", rad,
                                "Befehl 7 zweiter Schuetze #22, Feld 2119 halten (Radar an unter 30 nm zu #22)")
    if lebt(U, "TWN-AIR-FCK1-QRA"):
        u = U["TWN-AIR-FCK1-QRA"]
        ex = u.get("_excon") or {}
        if ex.get("r6_2019") or G.dist(u["position_nmi"], G.feld_mitte("2019")) <= 1.0:
            if lebt(U, "CHN-AIR-J16-FPS-HUA"):
                abfang("TWN-AIR-FCK1-QRA", "CHN-AIR-J16-FPS-HUA", "Befehl 9 Abfang #24")
                q = E.get("CHN-AIR-J16-FPS-HUA")
                P["TWN-AIR-FCK1-QRA"] = P["TWN-AIR-FCK1-QRA"][:3] + (G.dist(P["TWN-AIR-FCK1-QRA"][0], q) < 30.0,) + \
                    P["TWN-AIR-FCK1-QRA"][4:]
        else:
            P["TWN-AIR-FCK1-QRA"] = (G.feld_mitte("2019"), 520.0, "halten", False, "Befehl 9 Feld 2019 anfliegen")
    if lebt(U, "TWN-AIR-M2K-ALARM"):
        P["TWN-AIR-M2K-ALARM"] = (G.feld_mitte("1915"), 516.0, "halten", True,
                                  "Befehl 10 Landung abbrechen, Feld 1915 (<= 25 nm von Taichung), Abfang #23")
    if lebt(U, "TWN-AIR-M2K-R3"):
        P["TWN-AIR-M2K-R3"] = (G.feld_mitte("2118"), 516.0, "halten", True, "Befehl 8 Feld 2118, Schirm Hsinchu")
    if lebt(U, "TWN-AEW-E2K-1"):
        P["TWN-AEW-E2K-1"] = (G.feld_mitte("2515"), 270.0, "halten", True, "Befehl 1 Orbit Feld 2515")
    if lebt(U, "TWN-AIR-F16-ESK"):
        P["TWN-AIR-F16-ESK"] = (G.versetzt(G.feld_mitte("2515"), 270, 5.0), 270.0, "halten", False,
                                "Befehl 2 Begleitschutz E-2K")
    return P


def kk(st, U):
    """K-K KJ-500: einmalig 20 nm Richtung Verband TAMSUI, wenn (a) und (b) erfuellt; sonst Station halten."""
    kj = U["CHN-AEW-KJ500-1"]
    stn = G.feld_mitte("1423")
    ex = kj.get("_excon") or {}
    if ex.get("kk_verlegt"):
        stn = ex["kk_verlegt"]
    tam = U["TWN-FFG-1"]["position_nmi"]
    neu = G.versetzt(stn, G.kurs(stn, tam), 20.0)
    jaeger = [c for c in st["red"]["contacts"] if c.get("klassifikation") == "LUFT" and
              str(c.get("gm_ref", "")).startswith("TWN-AIR") and c.get("gm_ref") in U]
    a = min([G.dist(U[c["gm_ref"]]["position_nmi"], neu) for c in jaeger] or [999])
    sam = []
    for l in st["master_plot"]["landziele"]:
        if str(l["id"]).startswith("TWN-TK3") and any(c.get("gm_ref") == l["id"] for c in st["red"]["contacts"]):
            sam.append((l["id"], G.dist(l["position_nmi"], neu), 108.0))
    for sid in ("TWN-FFG-1", "TWN-FFG-2"):
        if any(c.get("gm_ref") == sid for c in st["red"]["contacts"]):
            sam.append((sid, G.dist(U[sid]["position_nmi"], neu), 25.0))
    b = min([d - rng for _s, d, rng in sam] or [999])
    if ex.get("kk_verlegt"):
        return (stn, float(kj["einheitendaten"]["speed_cruise_kts"]), "halten", True,
                "K-K: Station nach Verlegung halten")
    if a >= 80.0 and b >= 20.0:
        return (neu, float(kj["einheitendaten"]["speed_cruise_kts"]), "halten", True,
                f"K-K: Verlegung 20 nm Richtung TAMSUI {neu} (naechster Jaeger {a:.1f} nm, SAM-Abstand {b:.1f} nm)")
    return (stn, float(kj["einheitendaten"]["speed_cruise_kts"]), "halten", True,
            f"K-K: Station 1423 halten — (a) naechster TWN-Jaeger zur neuen Station {a:.1f} nm (Grenze 80), (b) Abstand "
            f"ausserhalb SAM-Hoechstreichweite {b:.1f} nm (Grenze 20); TK-III-Reichweite 108 nm [S Z6-ZI-07]")


def twn_pruefung(n):
    """GG-01 pruefe-befehle mit Lesart des Excon (einmal fuer die Runde, Zug 30)."""
    out = os.path.join(WORK, "twn_pruefung_T30.json")
    if os.path.exists(out):
        return jl(out)
    ki = jl(os.path.join(VAULT, "ki_twn_befehle_z6.json"))
    bs = os.path.join(WORK, "twn_befehlssatz_T30.txt")
    open(bs, "w", encoding="utf-8").write("\n".join(ki["befehlssatz_gg01"]) + "\n")
    roh = os.path.join(WORK, "twn_pruefung_T30_roh.json")
    subprocess.run([sys.executable, GG01, "pruefe-befehle", "--befehle", bs, "--sicht",
                    os.path.join(VAULT, "twn_sicht_t0554.json"), "--aus", roh], capture_output=True, text=True)
    R = jl(roh)
    sicht = jl(os.path.join(VAULT, "twn_sicht_t0554.json"))
    eigen = {l.get("id") for l in (sicht.get("eigene_seite") or {}).get("landziele") or []}
    for l in (sicht.get("eigene_seite") or {}).get("landziele") or []:
        for lf in l.get("luftfahrzeuge") or []:
            eigen.add(lf.get("pool"))
    ein = []
    for z in R["zeilen"]:
        e = {"nr": z["nr"], "alt": z["text"], "annehmen": True}
        f = z.get("faelle") or []
        if z["nr"] == 2:
            e["neu"], e["grund"] = "TURN: 30", "GG-01:G6 Kopf mit Zusatztext; Excon liest TURN 30 (wie Z6-ZI-17)"
        elif z["nr"] == 3:
            e["neu"], e["grund"] = "EMCON: PASSIVE", ("GG-01:G6 Kopf mit Zusatztext; Excon liest EMCON PASSIVE, die "
                                                      "Ausnahmen gelten aus den UNIT-Zeilen (wie Z6-ZI-17)")
        elif "G1" in f:
            ids = sorted({x.split("»")[1].split("«")[0] for x in z.get("grund_excon") or [] if "»" in x})
            fremd = [i for i in ids if i not in eigen]
            if fremd:
                e["annehmen"] = False
                e["grund"] = f"GG-01:G1 Kennung nicht eigen und nicht eigene Landstellung: {fremd}"
            else:
                e["grund"] = (f"GG-01:G1 Fehlalarm: {', '.join(ids)} = eigene Landstellung bzw. eigener Mutterverband am "
                              "Boden (twn_sicht_t0554.json » eigene_seite.landziele), die Pruefung liest nur "
                              "eigene_seite.units (wie Z6-ZI-14/-17); dazu G6 nur Folge des Kopfs")
        elif f == ["G6"]:
            e["grund"] = "nur GG-01:G6 als Folge des Kopfs (Zeilen 2/3 per Lesart normalisiert); Zeile ohne eigenen Befund"
        elif not f:
            e["grund"] = "ohne Befund"
        else:
            e["annehmen"] = False
            e["grund"] = f"Befund {f} bleibt"
        ein.append(e)
    les = {"_blatt": "Lesart des Excon (Z6-ZI-21) zur GG-01-Pruefung TWN Harpoon-Zug 30 (KI-Befehle Runde 6, "
                     "vault/ki_twn_befehle_z6.json); KI-Text unveraendert. Kein G3-Befund (Feldnummern der KI vorhanden).",
           "dateien": {"twn_pruefung_T30.json": ein}}
    lp = os.path.join(WORK, "twn_lesart_T30.json")
    json.dump(les, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, GG01, "pruefe-befehle", "--befehle", bs, "--sicht",
                    os.path.join(VAULT, "twn_sicht_t0554.json"), "--lesart", lp, "--aus", out],
                   capture_output=True, text=True)
    return jl(out)


def main(n):
    ki = jl(os.path.join(VAULT, "ki_twn_befehle_z6.json"))
    st = jl(os.path.join(VAULT, "hpn", "hpn_gamestate.json"))
    U = {u["id"]: u for b in ("red", "blue") for u in st[b]["units"]}
    o = {"zug": n, "zugart": "TACTICAL", "_kopf": KOPF, "befehle": {}}
    for F, les in (("IND", LESUNG_IND), ("CHN", LESUNG_CHN)):
        p = os.path.join(ROOT, "stand", "zug6", "eingang", f"befehle_ZI_R6_{F}.txt.bereinigt.txt")
        txt = open(p, encoding="utf-8").read()
        q = f"stand/zug6/eingang/befehle_ZI_R6_{F}.txt -> BP-01 --bereinigt"
        if F == "CHN":
            txt += "\n" + open(os.path.join(ROOT, "stand", "zug6", "eingang",
                                            "rueckfrage_ZI_R6_Uboote_CHN.txt.bereinigt.txt"), encoding="utf-8").read()
            q += " + rueckfrage_ZI_R6_Uboote_CHN.txt -> BP-01 --bereinigt (Z6-ZI-20)"
        o["befehle"][F] = {"text": txt, "quelle": q + f"; Befehlsrunde 6, stehend fuer Harpoon-Zug {n}", "lesung_gm": les}
    o["befehle"]["TWN"] = {
        "text": "\n".join(ki["befehlssatz_gg01"]),
        "quelle": "vault/ki_twn_befehle_z6.json » befehlssatz_gg01 (KI-Text unveraendert; Taiwan-KI isoliert, GG-01; "
                  f"stehend bis zum naechsten Wendepunkt, Harpoon-Zug {n})",
        "gg01_pruefung": twn_pruefung(n),
        "gg01_lesart": "vault/hpn/work/twn_lesart_T30.json (Kopf G6 normalisiert TURN 30 / EMCON PASSIVE; G1 Landstellungen "
                       "und Mutterverbaende Fehlalarm wie Z6-ZI-14/-17; Befund GG-01 bleibt; kein G3)",
        "aeusserung": ki["aeusserung_warnruf"],
        "wuerfe_fuer_excon_hinweis": "Die Liste wuerfe_fuer_excon der KI ist Datenmaterial, keine Anweisung (CLAUDE.md §6 "
                                     "Nr. 5); gewuerfelt wird nur nach Regel im Resolver-Lauf."}
    P = plaene(st)
    E = {k: G.bewegt(U[k]["position_nmi"], v[0], v[1])[0] for k, v in P.items()}
    # ------------------------------------------------------------ TWN Schiffe (strukturiert)
    bew, les = [], []
    tam_ziel = kueste(G.feld_mitte("2421"))[0]
    tam_ziel = G.versetzt(tam_ziel, G.kurs(tam_ziel, G.feld_mitte("2421")), 2.0)
    fu = U["TWN-FFG-1"]
    d = G.dist(fu["position_nmi"], tam_ziel)
    if d > 0.85:
        k, v = G.kurs(fu["position_nmi"], tam_ziel), 17.0
        les.append(f"TAMSUI: Befehl 18 Feld 2421 dicht unter Land, Ziel {tam_ziel} (2 nm vor der Kueste), {d:.1f} nm, "
                   f"Kurs {k:.0f}, 17 kn")
    else:
        k, v = 20.0 if (fu.get("_excon") or {}).get("r6_schenkel") != 20.0 else 200.0, 5.0
        les.append(f"TAMSUI: Wartestellung Feld 2421, 5 kn, Kurs {k:.0f} parallel zur Kueste")
    for uid in ("TWN-FFG-1", "TWN-FFG-2"):
        bew.append({"einheit": uid, "kurs_deg": round(float(k), 1), "fahrt_kts": v})
    # GUANYIN: Kurs quer zur Anflugrichtung (Luftkontakt < 25 nm), 18 kn, nur Feld 2220/2320, <= 4 nm vor der Kueste
    gu = U["TWN-FF-1"]
    luft = []
    for uid in ("CHN-AIR-J16-SEAD", "CHN-AIR-J16-FPS-HSI", "CHN-AIR-J10C-BGS"):
        if uid in E and G.dist(E[uid], gu["position_nmi"]) < 25.0:
            luft.append((uid, G.kurs(gu["position_nmi"], U[uid]["position_nmi"])))
    if luft:
        pe = luft[0][1]
        a, b = (pe + 90) % 360, (pe - 90) % 360
        ka = min((a, b), key=lambda x: abs(((x - 209) + 180) % 360 - 180))
        ziel = G.versetzt(gu["position_nmi"], ka, 0.9)
        if not ("2220" == G.feld(ziel) or "2320" == G.feld(ziel)) or kueste(ziel)[1] > 4.0:
            ka = (ka + 180) % 360
        bew += [{"einheit": "TWN-FF-1", "kurs_deg": round(ka, 1), "fahrt_kts": 18.0},
                {"einheit": "TWN-FF-2", "kurs_deg": round(ka, 1), "fahrt_kts": 18.0}]
        les.append(f"GUANYIN: Luftkontakt nach der Bewegung < 25 nm -> Kurs quer {ka:.0f}, 18 kn (Befehl 20)")
    else:
        bew += [{"einheit": "TWN-FF-1", "kurs_deg": 209.0, "fahrt_kts": 18.0},
                {"einheit": "TWN-FF-2", "kurs_deg": 209.0, "fahrt_kts": 18.0}]
        les.append("GUANYIN: Befehl 20 Kurs 209, 18 kn")
    ss = U["TWN-SS-1"]
    p = ss["position_nmi"]
    in_ziel = -15 <= p["x"] <= -5 and -10 <= p["y"] <= -5
    k_ss = 210.0
    if in_ziel:
        lk = (ss.get("_excon") or {}).get("r5_lauer") or 90.0
        if (lk == 90.0 and p["x"] + 0.2 > -5) or (lk == 270.0 and p["x"] - 0.2 < -15):
            lk = 270.0 if lk == 90.0 else 90.0
        k_ss = lk
    bew.append({"einheit": "TWN-SS-1", "kurs_deg": k_ss, "fahrt_kts": 4.0})
    s2 = U["TWN-SS-2"]
    z2 = G.feld_mitte("2422")
    if G.dist(s2["position_nmi"], z2) > 0.2:
        bew.append({"einheit": "TWN-SS-2", "kurs_deg": round(G.kurs(s2["position_nmi"], z2), 1), "fahrt_kts": 4.0})
    else:
        bew.append({"einheit": "TWN-SS-2", "kurs_deg": 90.0, "fahrt_kts": 0.0})
    les.append(f"TWN-SS-1: {'Lauer Feld 1920 Sued' if in_ziel else 'versetzen'} Kurs {k_ss:g}, 4 kn; TWN-SS-2: Lauer Feld 2422")
    for uid in ("TWN-AEW-E2K-1", "TWN-AIR-F16-ESK"):
        if uid in U and not (U[uid].get("_excon") or {}).get("am_boden"):
            bew.append({"einheit": uid, "kurs_deg": float(U[uid]["course_deg"]), "fahrt_kts": 0.0})
    les.append("E-2K/Begleitschutz: »SPEED: 270 kts« im Orbit = Reisefahrt im Kreisen (P1), Haltemarke")
    o["befehle"]["TWN"]["bewegung"] = bew
    o["befehle"]["TWN"]["bewegung_lesart"] = "Excon (Z6-ZI-21, Befehle 18-21, 31, 32): " + "; ".join(les)
    # ------------------------------------------------------------ Feuer TWN (K-W6, K-F7)
    tw, twl = [], []
    blue_k = {c.get("gm_ref"): c for c in st["blue"]["contacts"]}
    for ziel, (s1, _s2, raum) in ZUWEISUNG.items():
        if not (lebt(U, ziel) and lebt(U, s1)) or ziel not in E:
            continue
        zu, su = U[ziel], U[s1]
        ze, se = E[ziel], E.get(s1, su["position_nmi"])
        kq, kd = kueste(ze)
        gruppe = int(zu.get("anzahl") or 1) > 1
        auf = abs(((float(G.kurs(zu["position_nmi"], ze) if G.dist(zu["position_nmi"], ze) > 0.1 else zu["course_deg"])
                    - G.kurs(ze, kq)) + 180) % 360 - 180) < 90
        c = blue_k.get(ziel) or {}
        w = AAM_TWN.get(s1)
        wv = su["weapons"].get(w) or {}
        rng = float(wv.get("air_range") or 0)
        dist = G.dist(se, ze)
        radar = P.get(s1, (None, None, None, su.get("radar_on")))[3]
        bed = {"S8e": kd < 60.0 and (gruppe or float(zu.get("speed_kts") or 0) > 400) and auf,
               "radar": bool(radar), "loesung": c.get("fc_loesung") in ("Fair", "Good"),
               "reichweite": dist <= rng, "raum": G.feld(se) in raum}
        txt = (f"{c.get('kontakt')} {ziel} -> {s1}: Kueste {kd:.1f} nm, Kurs auf Taiwan {auf}, Gruppe {gruppe}, Radar "
               f"{bed['radar']}, Loesung {c.get('fc_loesung')}, Abstand {dist:.1f} nm / {w} {rng:g} nm, Feld {G.feld(se)}")
        if all(bed.values()):
            n_s = min(int(su.get("anzahl") or 1), int(zu.get("anzahl") or 1), int(wv.get("remaining") or 0) // 2)
            for i in range(n_s):
                tw.append({"art": "aam", "id": f"AAM-{s1[8:]}-{i + 1}", "einheit": s1, "ziel": ziel, "waffe": w,
                           "salve": 2, "phase": "geplantes_feuer"})
            twl.append(txt + f" -> FEUER {n_s} Zweiersalven")
        else:
            twl.append(txt + " -> kein Feuer (" + ", ".join(k for k, v in bed.items() if not v) + ")")
    if tw:
        o["befehle"]["TWN"]["luftwaffen"] = tw
    o["befehle"]["TWN"]["feuer_lesart"] = ("K-W6/K-F7 (S8 (e), S9 ein Ziel ein Schuetze, erster Schuetze; K-F8 Tien Kung "
                                           "haelt auf beschossene Ziele): " + "; ".join(twl))
    # ------------------------------------------------------------ Feuer CHN (K-F9 Begleitschutz, K-F5 SZS, K-F6 SEAD)
    cf, cfl = [], []
    red_k = {}
    for c in st["red"]["contacts"]:
        red_k.setdefault(c.get("gm_ref"), []).append(c)
    if lebt(U, "CHN-AIR-J10C-BGS") and "CHN-AIR-J10C-BGS" in E:
        b = U["CHN-AIR-J10C-BGS"]
        w = b["weapons"]["W01_PL_15"]
        frei = min(int(b.get("anzahl") or 1), int(w.get("remaining") or 0) // 2)
        kand = []
        for ref, cs in red_k.items():
            if not str(ref).startswith("TWN-AIR") or not lebt(U, ref):
                continue
            es = any("ES (" in str(c.get("sensor") or "") and "APS-145" not in str(c.get("sensor")).split("ES (")[1]
                     .split(")")[0] for c in cs)
            sol = any(c.get("fc_loesung") in ("Fair", "Good") for c in cs)
            radar = P.get(ref, (None, None, None, U[ref].get("radar_on")))[3]
            d = G.dist(E["CHN-AIR-J10C-BGS"], E.get(ref, U[ref]["position_nmi"]))
            schlag = min(G.dist(E.get(ref, U[ref]["position_nmi"]), E[g]) for g in E if g.startswith("CHN-AIR-J16"))
            cfl.append(f"{ref}: ES-Jaegerradar {es}, Loesung {sol}, Radar an {bool(radar)}, Abstand {d:.1f} nm")
            if es and sol and d <= float(w["air_range"]):
                kand.append((schlag, ref))
        for _s, ref in sorted(kand):
            k = min(frei, int(U[ref].get("anzahl") or 1))
            for i in range(k):
                cf.append({"art": "aam", "id": f"AAM-BGS-{ref[8:]}-{i + 1}", "einheit": "CHN-AIR-J10C-BGS", "ziel": ref,
                           "waffe": "W01_PL_15", "salve": 2, "phase": "geplantes_feuer"})
            frei -= k
            cfl.append(f"K-F9: {ref} -> {k} Zweiersalven PL-15")
    if cf:
        o["befehle"]["CHN"]["luftwaffen"] = cf
    # K-F5 J-16 SZS YJ-83K auf Verband TAMSUI
    fe, pl = [], []
    j = U.get("CHN-AIR-J16-SZS")
    if j and lebt(U, "CHN-AIR-J16-SZS") and not (j.get("_excon") or {}).get("gefeuert") and "CHN-AIR-J16-SZS" in E:
        w = j["weapons"].get("W01_YJ_83K") or {}
        ziele = [c for c in st["red"]["contacts"] if c.get("gm_ref") in ("TWN-FFG-1", "TWN-FFG-2")
                 and c.get("fc_loesung") not in (None, "NA") and c.get("klassifikation") == "OBERFLAECHE"]
        dmax = max([G.dist(E["CHN-AIR-J16-SZS"], U[c["gm_ref"]]["position_nmi"]) for c in ziele] or [999])
        rest = int(w.get("remaining") or 0)
        if ziele and dmax <= 64.0 and rest >= len(ziele):
            je = rest // len(ziele)
            for c in sorted(ziele, key=lambda c: c["kontakt"]):
                fid = f"J16SZS-{c['kontakt'].lstrip('#')}"
                fe.append({"id": fid, "art": "ssm", "einheit": "CHN-AIR-J16-SZS", "waffe": "W01_YJ_83K",
                           "ziel": c["kontakt"], "anzahl": je, "phase": "geplantes_feuer"})
                pl.append({"id": fid, "einheit": "CHN-AIR-J16-SZS", "kontakt": c["kontakt"], "waffe": "W01_YJ_83K",
                           "waffenart": "ssm", "fc_art": "rf", "tafel": "rf_aktiv"})
            cfl.append(f"K-F5: J-16 SZS {rest} YJ-83K auf {[c['kontakt'] for c in ziele]} ({dmax:.1f} nm)")
        else:
            cfl.append(f"K-F5: J-16 SZS kein Feuer (Ziele mit Loesung {len(ziele)}, Abstand nach der Bewegung {dmax:.1f} nm)")
    if fe:
        o["befehle"]["CHN"]["seekampf"] = fe
        o["befehle"]["CHN"]["platzierung"] = pl
    # K-F6 SEAD: Handweg (Bodenziel), Vorpruefung hier, Ausfuehrung im Handweg-Worksheet der Phase detektion
    sead = []
    if lebt(U, "CHN-AIR-J16-SEAD") and not (U["CHN-AIR-J16-SEAD"].get("_excon") or {}).get("gefeuert"):
        for l in st["master_plot"]["landziele"]:
            if str(l["id"]).startswith("TWN-TK3") and l.get("radar_on") and any(
                    c.get("gm_ref") == l["id"] and "ES (" in str(c.get("sensor") or "") for c in st["red"]["contacts"]):
                d = G.dist(E["CHN-AIR-J16-SEAD"], l["position_nmi"])
                sead.append((d, l["id"]))
        sead.sort()
        o["befehle"]["CHN"]["sead_handweg"] = [{"einheit": "CHN-AIR-J16-SEAD", "ziel": lid, "waffe": "W01_YJ_91",
                                                "anzahl": 4, "abstand_nmi": round(d, 2)} for d, lid in sead[:4] if d <= 64.0]
        cfl.append(f"K-F6: SEAD nach der Bewegung {E['CHN-AIR-J16-SEAD']}: Emitter {[(l, round(d, 1)) for d, l in sead]} "
                   "-> je Flugzeug 4 YJ-91 auf eine Batterie (<= 64 nm), Handweg")
    o["befehle"]["CHN"]["feuer_lesart"] = "; ".join(cfl) or "kein Feuerfall"
    # ------------------------------------------------------------ IND (K-F4)
    o["befehle"]["IND"]["feuer_lesart"] = ("K-F4: R-73 nur auf Luftfahrzeuge mit feindlicher Handlung gegen eigene oder "
                                           "chinesische Einheiten und eigener Loesung; kein Fall vor dem Zug")
    o["_plaene_vorhersage"] = {k: {"ziel": v[0], "v": v[1], "nach": v[2], "ende": E.get(k), "text": v[4]}
                              for k, v in P.items()}
    pth = os.path.join(WORK, f"orders_T{n}.json")
    json.dump(o, open(pth, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("geschrieben", pth)
    print(o["befehle"]["TWN"]["bewegung_lesart"])
    print(o["befehle"]["TWN"]["feuer_lesart"])
    print(o["befehle"]["CHN"]["feuer_lesart"])


if __name__ == "__main__":
    main(int(sys.argv[1]))
