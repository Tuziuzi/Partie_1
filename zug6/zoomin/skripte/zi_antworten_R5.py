#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_antworten_R5.py — Plotantworten der Spielleitung fuer die Harpoon-Zuege der Befehlsrunde 5 (ab Zug 26, 05:42).
NUR SPIELLEITUNG. Wird von zi_antworten_Tn.py <n> plot fuer n >= 26 gerufen (Automatik Z6-ZI-15).

Kriterien (Z6-ZI-17), fest fuer alle Zuege der Runde:
  K-W   IND-AIR-MIG29K-SZS »noerdlich um Taiwan herum ueber See«: Wegpunkt Feldmitte 2423 (45/35, See, 15 nm vor der
        Nordkueste), danach Kurs auf die Lage des Ziels (TWN-DDG-1 nach Indiens Kontakt bzw. Meldung Chinas).
  K-L   IND-AIR-MIG29K-ABF »zurueck zum Traeger und landen«: Kurs auf die vorausberechnete Lage von IND-CV-1, Reise;
        Landung 1 Flugzeug je Minute (movement.md » 11), die Gruppe gilt mit der Ankunft als gelandet (P5-Form) [S].
  K-S   CHN Flugplatzschlag »jetzt: Unterdrueckung, dann Schlag mit Begleitschutz«: Starts je Pool in Folge je 30 s
        (Lesart (C)(4)): J-16 L7 (4, SEAD) ab 0542:00, dann J-16 L9 (12) ab 0544:00 in drei Gruppen zu 4 (Hsinchu,
        Taichung, Hualien), dann J-16 L8 (8) ab 0550:00; J-10C Begleitschutz (8, L1+L3) ab 0544:00 parallel.
        SEAD fliegt auf die naechste TK-III-Lage (Chinas Kontakt), Schlaggruppen auf ihren Platz, Begleitschutz auf
        Hsinchu (erste Schlaggruppe). Gruppenort = zuletzt gestartetes Lfz.
  K-T   Treffpunkt Feldmitte 1519 (-45/-5): CHN-Schiffe 18 kn Kurs auf den Treffpunkt (Peilung vom Fuehrer CHN-LHD-1),
        dort Fahrt 0 (warten), bis IND-CV-1 naeher als 5 nm am Treffpunkt steht; dann Kurs auf die Landezone
        ZIEL-TWN-N. Zickzack erst nach dem ersten eigenen Waffeneinsatz gegen Taiwan.
  K-D   Datenlink (Z6-ZI-18 »gleich fuer alle Seiten mit gleichwertigem Datenlink« [S]): tdl_klasse NRT fuer die Einheiten,
        deren Blatt einen Gefechtsdatenlink nennt und die ihn nach Befehl fuehren: CHN KJ-500, J-10C, J-20, J-16
        (»est./probably JSIDLS«), TWN E-2K, F-16-Rotten, Zerstoerer (Link 16). NRT ist die kleinste Stufe, die Feuer auf
        Fremddaten traegt (fire-control.md » 6); die genaue Stufe fehlt im Blatt (Luecke B11). Indien: nur Meldung (TL).
  K-F1  J-10C: siehe zi_befehle_runde5.py (Feuer bei Loesung der Lage und Platzierung RF moeglich, <= 64 nm).
  K-F2  MiG-29K-SZS: Kh-31A bei eigener Feuerleitloesung auf den Zerstoerer und Abstand <= 37 nm.
  K-F3  J-20: Feuer nur auf »erkannte« Kampfflugzeuge = Kontakt mit Emitterkennung eines Jaegerradars (ES) und
        Loesung; ohne Bordradarwerte (KLJ-5 fehlt, B11) keine Radarortung.
  K-TW  Taiwan nach z5-Befehlen; Haltepunkte und Begleitung wie P1/P3; Abdrehen 15 nm vor einem Verband; Feuer nur nach S8.
"""
import json
import os
import sys

import zi_antworten_Tn as Z
import zi_geo as G

N, AU, AS, P, r = Z.N, Z.AU, Z.AS, Z.P, Z.r
LZ = Z.LZ
FJ = "LZ-CHN-FLUGPLAETZE-FUJIAN"
TREFF = G.feld_mitte("1519")
WP_N = G.feld_mitte("2423")
LANDEZONE = next(z for z in AS["ziele"] if z["id"] == "ZIEL-TWN-N")["position_nmi"]
T0, T1 = Z.ZUG_START_S, Z.ZUG_ENDE_S
hh = Z.hhmm
NRT_EINHEITEN = ["CHN-AEW-KJ500-1", "CHN-AIR-J10C-SZS", "CHN-AIR-J20-JS", "TWN-AEW-E2K-1", "TWN-AIR-F16-CAP1",
                 "TWN-AIR-F16-CAP2", "TWN-AIR-F16-ALARM", "TWN-AIR-F16-ESK", "TWN-DDG-1", "TWN-DDG-2"]
VERBAENDE = {"TAMSUI": ("TWN-FFG-1", "TWN-FFG-2"), "OST": ("TWN-DDG-1", "TWN-DDG-2"), "GUANYIN": ("TWN-FF-1", "TWN-FF-2")}
RGS, RA, RGG6, RGG15 = Z.RGS, Z.RA, Z.RGG6, Z.RGG15


def lebt(uid):
    u = AU.get(uid)
    return u is not None and u.get("status") not in ("SUNK", "CRASHED", "DESTROYED") and \
        not (u.get("_excon") or {}).get("am_boden")


def vorhersage(uid):
    u = AU[uid]
    ex = u.get("_excon") or {}
    if ex.get("am_ziel") and (ex.get("plan") or {}).get("nach_ziel") == "halten":
        return dict(u["position_nmi"])
    return G.versetzt(u["position_nmi"], float(u.get("course_deg") or 0), float(u.get("speed_kts") or 0) / 20.0)


def blue_kontakt(ref):
    return next((c["kontakt"] for c in AS["blue"]["contacts"] if c.get("gm_ref") == ref), None)


def feindlich_twn():
    return set((AS.get("_excon") or {}).get("twn_feindlich") or [])


# ------------------------------------------------------------------------------------------------ Starts
def tdl_delta(uid):
    return [{"pfad": P(uid, "tdl_klasse"), "neu": "NRT"}] if uid in AU and AU[uid].get("tdl_klasse") != "NRT" else []


def gruppe(uid, pool_lz, pool, n, ab, ziel, v, auftrag, ladung, waffen, es_gen, seite, side, plan_txt, tdl=False,
           radar=False, sensoren=None):
    """Start einer Gruppe nach PV-3 (Z6-ZI-10): neue Einheit am Platz, sobald das zuletzt gestartete Lfz in diesem Zug
    startet. -> (deltas, text)"""
    letzt = ab + (n - 1) * 30
    im_zug = [ab + k * 30 for k in range(n) if T0 <= ab + k * 30 < T1]
    if uid in AU or not im_zug:
        return [], ""
    i, lf = Z.pool_index(pool_lz, pool)
    basis = f"master_plot.landziele.{pool_lz}.luftfahrzeuge.{i}"
    if not (T0 <= letzt < T1):
        return ([{"pfad": f"{basis}.start_stand", "neu": f"{uid}: Start laeuft ab {hh(ab)} je 30 s ({len(im_zug)} in "
                                                        f"diesem Zug); Gruppenort am Platz bis {hh(letzt)}:{letzt % 60:02d}"}],
                f"{uid}: Start ab {hh(ab)} je 30 s, in diesem Zug {len(im_zug)}; Gruppe am Platz bis zum letzten Start "
                f"{hh(letzt)}:{letzt % 60:02d} (Lesart (C)(4)).")
    werte = lf["_excon"]["werte"]
    pos = LZ[pool_lz]["position_nmi"]
    nu = Z.neue_gruppe(uid, seite, side, pool, werte, n, pos, ziel, v, letzt, auftrag, ladung, waffen, es_gen)
    nu["_excon"]["beleg"] = "PV-3 (Wortlaut), Z6-ZI-10; Runde 5, Z6-ZI-16/-17"
    nu["_excon"]["plan"]["text"] = plan_txt
    if sensoren:
        nu["sensors"] = sensoren
    if radar:
        nu["radar_on"], nu["emcon"] = True, "ACTIVE"
    if tdl:
        nu["tdl_klasse"] = "NRT"
    import re
    rng = float(re.match(r"\d+", str(werte.get("cruise_range") or (werte.get("params") or {}).get("cruise_range") or "0")).group(0))
    nu["range_remaining_nmi"], nu["schub"] = rng, "cruise"
    d = [{"pfad": f"{'red' if side == 'RED' else 'blue'}.units.-", "neu": nu}, {"pfad": "master_plot.all_units.-", "neu": uid},
         {"pfad": f"{basis}.am_boden", "delta": -n}, {"pfad": f"{basis}.in_der_luft", "delta": n},
         {"pfad": f"{basis}.start_stand", "neu": f"{n} gestartet {hh(ab)}-{hh(letzt)}:{letzt % 60:02d} als {uid}"}]
    return d, (f"{uid}: {n} × {pool} gestartet {hh(ab)}:00-{hh(letzt)}:{letzt % 60:02d} je 30 s; neue Einheit am Platz "
               f"{pos} (PV-3), Kurs {r(G.kurs(pos, ziel))}° auf {ziel} ({r(G.dist(pos, ziel), 1)} nm), {v:g} kn, Ladung "
               f"{ladung['text']}; Reichweite {rng:g} nm (Blatt cruise_range, ohne Tanks), Radar "
               f"{'an' if radar else 'aus'}{', tdl NRT (K-D)' if tdl else ''}.")


def S(name, n, art=("H2",)):
    return Z.waffen_satz(name, n, 1, art)


def chn_starts():
    d, rw = [], []
    t26 = 5 * 3600 + 42 * 60
    tk = [c for c in AS["red"]["contacts"] if str(c.get("gm_ref", "")).startswith("TWN-TK3")]
    fj = LZ[FJ]["position_nmi"]
    ziel_sead = AU[tk[0]["gm_ref"]]["position_nmi"] if False else None
    if tk:
        nah = min(tk, key=lambda c: G.dist(fj, AU_LAND(c["gm_ref"])))
        ziel_sead = AU_LAND(nah["gm_ref"])
    sats = []
    if ziel_sead:
        w = {"W01_YJ_91": Z.waffen_satz("YJ-91", 4, 4, ("H2",))}
        sats.append(("CHN-AIR-J16-SEAD", "CHN-AIR-J16", 4, t26, ziel_sead, 485.0,
                     "Unterdrueckung der Flugabwehr (YJ-91 je TK-III-Batterie 1 Flugzeug)",
                     {"ladung": "L7", "text": "4 YJ-91, KL-700 ES pod", "beleg": "Z6-ZI-14 Kriterium; Runde 5 »jetzt ansetzen«"},
                     w, f"SEAD: Anflug auf die naechste TK-III-Lage in Chinas Kontaktliste {ziel_sead}"))
    gb = {"ladung": "L9", "text": "4 GB-6 antirunway munitions (GB-6 ohne Systemsatz, Luecke B11)",
          "beleg": "Z6-ZI-07 (B) d; Runde 5 »dann Schlag mit Begleitschutz«"}
    for k, (suf, lz) in enumerate((("HSI", "LZ-TWN-HSINCHU"), ("TAI", "LZ-TWN-TAICHUNG"), ("HUA", "LZ-TWN-HUALIEN"))):
        z = LZ[lz]["position_nmi"]
        sats.append((f"CHN-AIR-J16-FPS-{suf}", "CHN-AIR-J16", 4, t26 + 120 + k * 120, z, 485.0,
                     f"Flugplatzschlag {LZ[lz]['bezeichnung']}", gb, {},
                     f"Flugplatzschlag auf {LZ[lz]['bezeichnung']} {z}"))
    sats.append(("CHN-AIR-J10C-BGS", "CHN-AIR-J10C", 8, t26 + 120, LZ["LZ-TWN-HSINCHU"]["position_nmi"], 490.0,
                 "Begleitschutz Flugplatzschlag",
                 {"ladung": "L1+L3", "text": "2 1500 L DT, 1 1100 L DT, 2 PL-10, 4 PL-15", "beleg": "Z6-ZI-08; Runde 5"},
                 {"W01_PL_15": Z.waffen_satz("PL-15", 4, 8, ("H4",)), "W02_PL_10": Z.waffen_satz("PL-10", 2, 8, ("H4",))},
                 "Begleitschutz, mit der ersten Schlaggruppe auf Hsinchu"))
    sats.append(("CHN-AIR-J16-SZS", "CHN-AIR-J16", 8, t26 + 480, AU["TWN-DDG-1"]["position_nmi"], 485.0,
                 "Seezielschlag gegen die taiwanischen Zerstoerer (YJ-83K), gleichmaessig verteilt",
                 {"ladung": "L8", "text": "4 YJ-83K, jammer pod", "beleg": "Runde 4/5 CHN; Z6-ZI-13"},
                 {"W01_YJ_83K": Z.waffen_satz("YJ-83K", 4, 8, ("H2",))},
                 "Seezielschlag auf die gemeldete Lage der Zerstoerer"))
    for uid, pool, n, ab, z, v, auf, lad, waffen, txt in sats:
        dd, t = gruppe(uid, FJ, pool, n, ab, z, v, auf, lad, waffen, 2, "CHN", "RED", txt, tdl=True)
        d += dd
        if t:
            rw.append(t)
    return d, rw


def AU_LAND(ref):
    if ref in AU:
        return AU[ref]["position_nmi"]
    return next(l["position_nmi"] for l in AS["master_plot"]["landziele"] if l["id"] == ref)


def twn_starts():
    d, rw = [], []
    for lz, pool, uid, lad, waffen, ziel, txt in (
            ("LZ-TWN-TAICHUNG", "TWN-AIR-FCK1", "TWN-AIR-FCK1-R2",
             {"ladung": "L4", "text": "1 Tien Chien II, 2 Tien Chien I (QRA)", "beleg": "TWN Befehl 9 »Ladung QRA«"},
             {"W01_Tien_Chien_II": Z.waffen_satz("Tien Chien II", 1, 2, ("H4",)),
              "W02_Tien_Chien_I": Z.waffen_satz("Tien Chien I", 2, 2, ("H4",))}, G.feld_mitte("2119"),
             "Riegel Sued Feld 2119 halten, Radar aus, ESM an (TWN Befehl 9)"),
            ("LZ-TWN-HSINCHU", "TWN-AIR-M2000", "TWN-AIR-M2K-R3",
             {"ladung": "L2", "text": "1 1300 L drop tank, 4 Mica-RF, 4 R.550 Magic 2", "beleg": "Ladung wie TWN-AIR-M2K-ALARM2"},
             {"W01_Mica_RF": Z.waffen_satz("Mica-RF", 4, 2, ("H4",)),
              "W02_R_550_Magic_2": Z.waffen_satz("R.550 Magic 2", 4, 2, ("H4",))}, G.feld_mitte("2220"),
             "Abflug nach Osten, dann Feld 2220 ueber Land, Begleitung #9 (TWN Befehl 8)")):
        i, lf = Z.pool_index(lz, pool)
        a = lf.get("alarmstart") or {}
        if not a.get("start"):
            continue
        ab = int(a["start"][:2]) * 3600 + int(a["start"][2:]) * 60
        werte = lf["_excon"]["werte"]
        sens = {"es": {"gen": 2 if "M2000" in pool else 1}}
        if "M2000" in pool:
            sens["radars"] = AU["TWN-AIR-M2K-ALARM2"]["sensors"]["radars"]
        dd, t = gruppe(uid, lz, pool, int(a["anzahl"]), ab, ziel, float((werte.get("speeds") or {}).get("med", {}).get(
            "cruise", 490)), txt, lad, waffen, sens["es"]["gen"], "TWN", "BLUE", txt, sensoren=sens)
        d += dd
        if t:
            rw.append(t)
    return d, rw


# ------------------------------------------------------------------------------------------------ ZUG-07 Status
def s_status():
    t = {}
    fd = feindlich_twn()
    luft = [(c["kontakt"], c["gm_ref"]) for c in AS["blue"]["contacts"] if c.get("klassifikation") == "LUFT"
            and AU.get(c.get("gm_ref"), {}).get("side") == "RED" and lebt(c["gm_ref"])]
    nahe = []
    for k, ref in luft:
        dmin = min(G.dist(AU[ref]["position_nmi"], AU[v[0]]["position_nmi"]) for v in VERBAENDE.values())
        nahe.append(f"{k} {r(dmin, 1)} nm")
    mf = [m for m in AS["master_plot"].get("missiles_in_flight") or [] if m.get("flugstatus") == "unterwegs"]
    t[1] = f"S1: Luftangriff erfasst (seit 0536); Radare an, Alarmrotten gestartet bzw. bereit. Luftkontakte zum naechsten Verband: {', '.join(nahe) or '-'}."
    t[2] = f"S2: Flugkoerper im Flug {len(mf)} ({', '.join(m['id'] for m in mf) or 'keiner'})."
    t[3] = "S3: kein Feuerleitradar auf eigene Luftfahrzeuge erfasst (fremde Luftfahrzeuge senden nicht ausser Fruehwarnradar)."
    t[4] = "S4: kein eigenes Schiff mit 25 % Schaden."
    t[5] = "S5 (Ausloeser A): kein Kontakt als Landungsschiff klassifiziert (Klassifikation ohne Sonar nur Zielart)."
    t[6] = "S6 (Ausloeser B): kein Kontakt als feindliches Kampfschiff klassifiziert."
    t[7] = "S7 (Ausloeser C): kein Flugkoerper aus einem Ueberwasserkontakt."
    t[8] = (f"S8: feindlich {sorted(fd) or 'keiner'}; uebrige Luftkontakte nicht feindlich: (a) keine Waffe gegen eigene "
            "Einheiten gesehen, (b) kein Feuerleitradar, (c) nicht als Militaerluftfahrzeug klassifiziert (Klassifikation "
            "ohne Sonar nur Zielart, Sicht bei Nacht ohne Tafel, Lesart wie Z6-ZI-14), (d) kein Einflug als Gruppe in "
            "Feld 2320/2420/2520/2620.")
    t[9] = "S9: Zuweisung nur fuer feindliche Ziele; Raeume gelten."
    t[10] = "S10: TWN-AEW-E2K-1 in der Luft, Radar an."
    t[11] = "S11: kein U-Boot-Kontakt nahe einem Verband."
    t[12] = "S12: nicht identifizierte Kontakte werden nicht bekaempft."
    t[13] = "S13: Hubschrauber nach Befehlen 13-16 (Landung ueber Land bzw. an Bord, Schwebestellung Feld 2623)."
    t[14] = "S14: Aufklaerer starten nicht (Luftkontakte naeher als 40 nm an der Kueste)."
    t[15] = "S15: Rufe fremder Stellen werden gepeilt und gemeldet; kein Befehl geaendert."
    t[16] = "S16: Kraftstoffgrenzen je Rotte im Plot gerechnet (Ablosung nach Befehl)."
    t[17] = "S17: kein Angriff auf einen eigenen Flugplatz."
    t[18] = "S18: Verbaende GUANYIN/TAMSUI nach Lage (Suchradar nach S20/Befehl)."
    t[19] = "S19: kein Ueberwasserkontakt naeher als 40 nm vor der Kueste oder 25 nm vor einem Verband."
    t[20] = "S20: neue Luftkontakte mit Kurs auf Taiwan innerhalb 60 nm werden von der naechsten freien Rotte abgefangen."
    t[21] = "S21: TWN-SS-1 Mastgang nach SYNCH Zug 28/38, gesperrt bei Kontakt < 20 nm."
    t[22] = f"S22: {'Flugkoerper im Anflug — ausgeloest' if mf else 'kein Schlag gegen eigene Schiffe'}."
    return t


def zug07():
    A = []
    st = s_status()
    for w in Z.ws_typ("dauerauftrag_lesen"):
        fall = w["eingaben"].get("fall", "TWN/0")
        k = int(fall.split("/")[1]) + 1
        A.append({"id": w["id"], "deltas": [],
                  "regel_ref": "references/game-state.md » ## 3. Player Orders Format (STANDING ORDERS); " + RGG15,
                  "rechenweg": ("Quittiert ohne strukturierte Bedingung: die Zeile bleibt Absicht der KI-Seite TWN "
                                "(Nachtrag F, AB-1); geprueft gegen die Lage der Seite TWN, Entscheid nach GG-01 §15. "
                                f"Stand Plot {hh(T0)}: " + st.get(k, f"S{k}: ohne Ausloeser."))})
    return A


# ------------------------------------------------------------------------------------------------ SST-07 Taiwan
def querab(q, kurs, seite, abst=2.0):
    return G.versetzt(q, (kurs + seite) % 360, abst)


def zu_nah_verband(p, grenze=15.0):
    return min(G.dist(p, AU[v[0]]["position_nmi"]) for v in VERBAENDE.values()) < grenze


def sst07():
    w = Z.ws_typ("gg01_ki_befehle")
    if not w:
        return []
    w = w[0]
    d, rw = [], ["Befehle Runde 5 (vault/ki_twn_befehle_z5.json, Lesart work/twn_lesart_T26.json); Kriterien K-TW."]
    orders = Z.jl(os.path.join(Z.WORK, f"orders_T{N}.json"))["befehle"]["TWN"]
    # Gruppen im Norden: #17/#18 (J-10C/J-20)
    jg = "CHN-AIR-J10C-SZS" if lebt("CHN-AIR-J10C-SZS") else ("CHN-AIR-J20-JS" if lebt("CHN-AIR-J20-JS") else None)

    def jaeger(uid, ziel_ref, seite, txt, halt_feld, radar=True, abst=2.0):
        nonlocal d
        u = AU.get(uid)
        if not lebt(uid):
            return
        abgedreht = False
        if ziel_ref and lebt(ziel_ref):
            zk = float(AU[ziel_ref].get("course_deg") or 0)
            west = abs(((zk - 270) + 180) % 360 - 180) <= 60
            abgedreht = west and Z.kueste_naechst(AU[ziel_ref]["position_nmi"])[1] > 25.0
        if ziel_ref and lebt(ziel_ref) and abgedreht:
            z = G.feld_mitte(halt_feld)
            tx = (f"{txt}: Ziel nach Westen abgedreht und mehr als 25 nm vor der Kueste (S8: Begleitung bis 25 nm) -> "
                  f"Feld {halt_feld} halten")
        elif ziel_ref and lebt(ziel_ref):
            q = vorhersage(ziel_ref)
            z = querab(q, float(AU[ziel_ref]["course_deg"]), seite, abst)
            if zu_nah_verband(z) or zu_nah_verband(q, 25.0):
                z = G.feld_mitte(halt_feld)
                tx = f"{txt}: Ziel naeher als 15 nm (Endstellung) bzw. 25 nm an einem Verband -> abdrehen, Feld {halt_feld} halten"
            else:
                tx = f"{txt}: {abst:g} nm querab der vorausberechneten Lage {q}"
        else:
            z = G.feld_mitte(halt_feld)
            tx = f"{txt}: kein Ziel -> Feld {halt_feld} halten"
        v = Z.fahrt_fuer(u, z)
        d += Z.plan(uid, z, v, "begleiten" if ziel_ref else "halten", radar=radar, extra=[
            {"pfad": P(uid, "kurs_soll_deg"), "neu": r(G.kurs(u["position_nmi"], z)) if G.dist(u["position_nmi"], z) > 0.05
             else u["course_deg"]}, {"pfad": P(uid, "fahrt_soll_kts"), "neu": r(v)}], txt=tx)
        rw.append(f"{uid}: {tx} -> {z}, {r(v)} kn, Radar {'an' if radar else 'aus'}.")

    jaeger("TWN-AIR-F16-CAP2", jg, 90, "Befehl 1 Abfang #17/#18 von Sueden", "2222")
    u = AU.get("TWN-AIR-F16-ALARM")
    if lebt("TWN-AIR-F16-ALARM"):
        radar = bool(jg) and G.dist(u["position_nmi"], AU[jg]["position_nmi"]) < 40.0
        jaeger("TWN-AIR-F16-ALARM", None, 0, "Befehl 2 zweite Welle", "2122", radar=radar)
    jaeger("TWN-AIR-F16-CAP1", None, 0, "Befehl 3 Flanke Nord", "2423", radar=False)
    jaeger("TWN-AIR-M2K-ALARM2", "IND-AIR-MIG29K-SZS" if lebt("IND-AIR-MIG29K-SZS") and
           AU["IND-AIR-MIG29K-SZS"]["position_nmi"]["x"] < 29.5 else None, 90, "Befehl 4 #19 von Sueden", "2119")
    fck = AU.get("TWN-AIR-FCK1-QRA")
    if lebt("TWN-AIR-FCK1-QRA"):
        dz = G.dist(fck["position_nmi"], AU["IND-AIR-MIG29K-SZS"]["position_nmi"]) if lebt("IND-AIR-MIG29K-SZS") else 99
        jaeger("TWN-AIR-FCK1-QRA", None, 0, "Befehl 5 Feld 2120, Schirm Hsinchu", "2120", radar=dz < 30.0)
    # M2K-CAP Rueckflug Taichung, landen
    if lebt("TWN-AIR-M2K-CAP"):
        u = AU["TWN-AIR-M2K-CAP"]
        d += Z.plan("TWN-AIR-M2K-CAP", Z.TAICHUNG, u["einheitendaten"]["speed_cruise_kts"], "landen", radar=False,
                    txt="Befehl 6 Rueckflug ueber Land nach Taichung, landen")
        rw.append(f"TWN-AIR-M2K-CAP: Befehl 6 Rueckflug Taichung {Z.TAICHUNG} ({r(G.dist(u['position_nmi'], Z.TAICHUNG), 1)} "
                  "nm), Radar aus, landen (P5-Form).")
    # M2K-ALARM begleitet #9 (MiG-ABF) landwaerts 5 nm, bis 25 nm vor der Kueste (S8 »abgedreht ... begleitet«)
    if lebt("TWN-AIR-M2K-ALARM"):
        mig = "IND-AIR-MIG29K-ABF"
        weiter = lebt(mig) and Z.kueste_naechst(AU[mig]["position_nmi"])[1] < 25.0 and AU[mig]["position_nmi"]["x"] < 29.5
        if weiter:
            jaeger("TWN-AIR-M2K-ALARM", mig, 90, "Befehl 7 #9 allein begleiten, 5 nm", "2119", abst=5.0)
        else:
            u = AU["TWN-AIR-M2K-ALARM"]
            d += Z.plan("TWN-AIR-M2K-ALARM", Z.TAICHUNG, u["einheitendaten"]["speed_cruise_kts"], "landen", radar=False,
                        txt="Befehl 7: #9 abgedreht und mehr als 25 nm vor der Kueste -> Rueckflug Taichung")
            rw.append("TWN-AIR-M2K-ALARM: #9 nach Westen abgedreht, > 25 nm vor der Kueste (S8: begleitet bis 25 nm) -> "
                      "Uebergabe entfaellt, Rueckflug Taichung nach S16, landen.")
    for uid, feld, radar, txt in (("TWN-AEW-E2K-1", "2515", True, "Befehl 11 Orbit Feld 2515"),
                                  ("TWN-AIR-FCK1-R2", "2119", False, "Befehl 9 Riegel Sued Feld 2119"),
                                  ("TWN-AIR-M2K-R3", "2220", True, "Befehl 8 Feld 2220, #9")):
        if lebt(uid):
            u = AU[uid]
            z = G.feld_mitte(feld)
            d += Z.plan(uid, z, u["einheitendaten"]["speed_cruise_kts"], "halten", radar=radar, txt=txt)
            rw.append(f"{uid}: {txt} -> {z}.")
    if lebt("TWN-AIR-F16-ESK"):
        z = G.versetzt(G.feld_mitte("2515"), 270, 5.0)
        d += Z.plan("TWN-AIR-F16-ESK", z, 270.0, "halten", radar=False, txt="Befehl 12 Begleitschutz E-2K")
    # Hubschrauber
    u = AU["TWN-HEL-S70-FFG1"]
    if lebt("TWN-HEL-S70-FFG1"):
        lp = G.feld_mitte("2419")
        if not G.ist_land(lp):
            lp, _ = Z.kueste_naechst(lp)
        d += Z.plan("TWN-HEL-S70-FFG1", lp, u["einheitendaten"]["speed_cruise_kts"], "landen", radar=False,
                    txt="Befehl 13 Landeplatz ueber Land Feld 2419, landen, Rotor aus")
        rw.append(f"TWN-HEL-S70-FFG1: Befehl 13 Kurs auf Feld 2419 (Landpunkt {lp}), landen (P5).")
    if lebt("TWN-HEL-S70-DDG1"):
        u = AU["TWN-HEL-S70-DDG1"]
        z = G.feld_mitte("2623")
        d += Z.plan("TWN-HEL-S70-DDG1", z, u["einheitendaten"]["speed_cruise_kts"], "halten", radar=False,
                    txt="Befehl 14 Schwebestellung Feld 2623")
        rw.append(f"TWN-HEL-S70-DDG1: Befehl 14 Schwebestellung Feld 2623 {z}; Landung an Bord erst bei freier Bahn.")
    # Schiffe: Radare
    for vb, (a, b) in VERBAENDE.items():
        pos = AU[a]["position_nmi"]
        luft = [c for c in AS["blue"]["contacts"] if c.get("klassifikation") == "LUFT" and lebt(c.get("gm_ref"))
                and AU[c["gm_ref"]]["side"] == "RED" and G.dist(AU[c["gm_ref"]]["position_nmi"], pos) < (30.0 if vb == "TAMSUI" else 25.0)]
        if vb == "OST":
            an = True
        elif vb == "GUANYIN":
            an = bool(luft) or bool(AU[a].get("radar_on"))
            if not luft:
                an = False
        else:
            an = bool(luft)
        for uid in (a, b):
            if bool(AU[uid].get("radar_on")) != an:
                d += [{"pfad": P(uid, "radar_on"), "neu": an}, {"pfad": P(uid, "emcon"), "neu": "ACTIVE" if an else "PASSIVE"}]
        rw.append(f"Verband {vb}: Luftkontakte naeher als {'30' if vb == 'TAMSUI' else '25'} nm {[c['kontakt'] for c in luft]} "
                  f"-> Suchradar {'an' if an else 'aus'} ({'S1' if vb == 'OST' else 'S18/S20/Befehl'}).")
    # Schenkelstand der Verbaende (zi_befehle_runde5.py) buchen
    for e in orders.get("bewegung") or []:
        uid = e["einheit"]
        if uid in ("TWN-FF-1", "TWN-FFG-1"):
            sch = (AU[uid].get("_excon") or {}).get("r5_schenkel")
            if not sch or sch["kurs"] != e["kurs_deg"]:
                d.append({"pfad": P(uid, "_excon.r5_schenkel"), "neu": {"kurs": e["kurs_deg"],
                                                                         "start": dict(AU[uid]["position_nmi"]), "zug": N}})
        if uid == "TWN-SS-1":
            p = AU[uid]["position_nmi"]
            if -15 <= p["x"] <= -5 and -10 <= p["y"] <= -5:
                d.append({"pfad": P(uid, "_excon.r5_lauer"), "neu": e["kurs_deg"]})
            if e.get("tiefe"):
                d += [{"pfad": P(uid, "masten"), "neu": ["ESM", "DATENLINK"]},
                      {"pfad": P(uid, "_excon.mast_erledigt"), "neu": ((AU[uid].get("_excon") or {}).get("mast_erledigt") or []) + [N]}]
            elif AU[uid].get("masten"):
                d.append({"pfad": P(uid, "masten"), "neu": []})
    rw.append("Schiffsbewegung strukturiert: " + orders.get("bewegung_lesart", ""))
    sd, srw = twn_starts()
    d += sd
    rw += srw
    # Datum CIWS (OF-HPN-114: CIWS erkennt das Modul an weapons.<w>.ciws = true oder »CIWS« im Namen): Mk15 Phalanx
    # ist laut Blatt eine automatische Nahbereichsanlage (»rating=...A«) -> ciws = true.
    for uid in ("TWN-DDG-1", "TWN-DDG-2", "TWN-FFG-1", "TWN-FFG-2"):
        for k, wv in (AU[uid].get("weapons") or {}).items():
            if "Phalanx" in str(wv.get("name")) and wv.get("ciws") is not True:
                d.append({"pfad": P(uid, f"weapons.{k}.ciws"), "neu": True})
                d.append({"pfad": P(uid, f"weapons.{k}.kaliber_mm"), "neu": 20})
                rw.append(f"Datum {uid} {k}: Mk15 Phalanx = CIWS (Blatt »R Mk15 Phalanx«, Rating A) -> ciws true (OF-HPN-114).")
    for uid in NRT_EINHEITEN:
        if uid.startswith("TWN"):
            d += tdl_delta(uid)
    if N == 26:
        rw.append("K-D: tdl_klasse NRT fuer TWN-AEW-E2K-1, F-16-Rotten, TWN-DDG-1/-2 (Link 16; Stufe im Blatt nicht "
                  "genannt; Z6-ZI-18 »gleich fuer alle Seiten«).")
    return [{"id": w["id"], "deltas": d,
             "regel_ref": RGG6 + " (Lesart work/twn_lesart_T26.json); " + RGG15 + "; " + RGS + "; " + RA,
             "rechenweg": " ".join(rw)}]


# ------------------------------------------------------------------------------------------------ H-1 IND/CHN
def h1():
    w = Z.ws_typ("handweg", f"WS-T{N}-plotpruefung-H-1")
    if not w:
        return []
    w = w[0]
    d, rw = [], []
    fk_starter = {m.get("start_einheit") for m in AS["master_plot"].get("missiles_in_flight") or []}
    for uid in ("CHN-AIR-J10C-SZS", "IND-AIR-MIG29K-SZS"):
        if uid in fk_starter and not (AU[uid].get("_excon") or {}).get("gefeuert"):
            d.append({"pfad": P(uid, "_excon.gefeuert"), "neu": True})
            AU[uid].setdefault("_excon", {})["gefeuert"] = True
            if uid == "CHN-AIR-J10C-SZS":
                d.append({"pfad": P("CHN-AIR-J20-JS", "_excon.rueckflug"), "neu": True})
                AU["CHN-AIR-J20-JS"].setdefault("_excon", {})["rueckflug"] = True
            rw.append(f"{uid}: Waffen verschossen (Flugkoerper im Flug) -> Rueckflug (Auftrag erfuellt; Jagdschutz folgt).")
    # IND MiG-ABF zurueck und landen (K-L)
    if lebt("IND-AIR-MIG29K-ABF"):
        cv = AU["IND-CV-1"]
        z = G.versetzt(cv["position_nmi"], float(cv["course_deg"]), float(cv["speed_kts"]) / 20.0)
        d += Z.plan("IND-AIR-MIG29K-ABF", z, 460.0, "landen", txt="Rueckflug zum Traeger IND-CV-1, landen (K-L)")
        rw.append(f"IND-AIR-MIG29K-ABF: »jetzt zurueck zum Traeger und landen« (K-L): Kurs auf die vorausberechnete Lage "
                  f"von IND-CV-1 {z} ({r(G.dist(AU['IND-AIR-MIG29K-ABF']['position_nmi'], z), 1)} nm), 460 kn, Radar aus.")
    # IND MiG-SZS noerdlicher Weg (K-W)
    if lebt("IND-AIR-MIG29K-SZS"):
        u = AU["IND-AIR-MIG29K-SZS"]
        ex = u.get("_excon") or {}
        wp_ok = ex.get("wp_2423") or G.dist(u["position_nmi"], WP_N) <= 23.0
        ziel = AU["TWN-DDG-1"]["position_nmi"]
        if ex.get("gefeuert"):
            cv = AU["IND-CV-1"]
            z = G.versetzt(cv["position_nmi"], float(cv["course_deg"]), float(cv["speed_kts"]) / 20.0)
            d += Z.plan("IND-AIR-MIG29K-SZS", z, 460.0, "landen", txt="nach dem Waffeneinsatz Rueckflug zum Traeger")
            rw.append(f"IND-AIR-MIG29K-SZS: Waffen verschossen -> Rueckflug zum Traeger {z} (noerdlicher Weg zurueck "
                      "ueber See nicht befohlen; Kurs direkt, ueber See bis zur Kueste geprueft im Plot).")
        elif not wp_ok:
            d += Z.plan("IND-AIR-MIG29K-SZS", WP_N, 460.0, "halten", txt="K-W Wegpunkt Feldmitte 2423 (noerdlich um Taiwan)")
            rw.append(f"IND-AIR-MIG29K-SZS: K-W Wegpunkt Feldmitte 2423 {WP_N} ({r(G.dist(u['position_nmi'], WP_N), 1)} nm), "
                      "ueber See, 460 kn, Radar aus.")
        else:
            d.append({"pfad": P("IND-AIR-MIG29K-SZS", "_excon.wp_2423"), "neu": True})
            d += Z.plan("IND-AIR-MIG29K-SZS", ziel, 460.0, "halten", txt=f"Anflug auf die Lage TWN-Zerstoerer {ziel}")
            rw.append(f"IND-AIR-MIG29K-SZS: Wegpunkt 2423 erreicht -> Anflug auf die Lage des Ziels {ziel}.")
    rw.append("IND-CV-1/DDG-1/FFG-1: Kurs und Fahrt wie bisher, EMCON unveraendert; IND-AEW-KA31-1 mitwandernd.")
    d.append({"pfad": P("IND-AEW-KA31-1", "fahrt_soll_kts"), "neu": 21.0})
    if N == 26:
        mw = (AS.get("_excon") or {}).get("meldewege") or []
        if not any(m.get("von") == "IND" for m in mw):
            d.append({"pfad": "_excon.meldewege.-", "neu": {
                "von": "IND", "an": "CHN", "art": "alle eigenen Kontakte (Lagemeldung)", "ab_zug": 26,
                "form": "Time Late (TL): Warnung, keine Feuerleitung", "regel_ref": "references/fire-control.md » ## 6. "
                "Tactical Data Links (TDL) »TL (Time Late): Warning only«; Runde 5 IND »alles an china melden«"}})
            rw.append("Meldeweg IND -> CHN (TL) ab Zug 26 eingetragen (»alles an china melden«).")
        d.append({"pfad": "_excon.aeusserungen.-", "neu": {
            "zug": 26, "zeit": "0542", "von": "IND", "an": "Notfrequenz (Antwort auf den Warnruf)", "art": "Funkspruch",
            "inhalt": "»wir sind über chinesischem hoheitsgebiet. rebellen abdrehen« (Wortlaut Indiens)",
            "empfangen_von": ["TWN", "CHN"], "beleg": "Runde 5 IND ind_r5_warnruf, Z6-ZI-16 (Sprechakt, zugeschrieben)"}})
        rw.append("Funkspruch Indiens (Wortlaut) als Aeusserung unter _excon.aeusserungen; Spielleitung uebernimmt die "
                  "Aussage nicht (CLAUDE.md §6).")
        # CHN Schiffe Radar an
        for uid in ("CHN-LHD-1", "CHN-LPD-1", "CHN-LST-GRP", "CHN-RORO-GRP"):
            d += [{"pfad": P(uid, "radar_on"), "neu": True}, {"pfad": P(uid, "emcon"), "neu": "ACTIVE"}]
        rw.append("CHN: »Radar AN – alle Schiffe aktiv« -> CHN-LHD-1, CHN-LPD-1, CHN-LST-GRP, CHN-RORO-GRP Radar an.")
        # YJ-83K: Felder fuer SFC-24 aus dem Blatt
        j = AU.get("CHN-AIR-J10C-SZS")
        if j:
            d += [{"pfad": P("CHN-AIR-J10C-SZS", "weapons.W01_YJ_83K.speed_kts"), "neu": 594},
                  {"pfad": P("CHN-AIR-J10C-SZS", "weapons.W01_YJ_83K.surface_range_nmi"), "neu": 135}]
            rw.append("Datum YJ-83K fuer SFC-24: speed 594 (kn) und surface_range »8.1 - 135« (nmi, Hoechstwert 135) "
                      "aus dem Systemsatz H2 in die Felder speed_kts/surface_range_nmi (OF-HPN-31, Form-1-Werte ohne Einheit).")
        m = AU.get("IND-AIR-MIG29K-SZS")
        if m:
            d += [{"pfad": P("IND-AIR-MIG29K-SZS", "weapons.W01_Kh_31A.speed_kts"), "neu": 1690},
                  {"pfad": P("IND-AIR-MIG29K-SZS", "weapons.W01_Kh_31A.surface_range_nmi"), "neu": 37.8}]
            rw.append("Datum Kh-31A: speed 1690 (kn), surface_range »5.4 - 37.8« -> 37,8 nmi (OF-HPN-31).")
    # CHN Schiffe: Treffpunkt (K-T)
    lhd = AU["CHN-LHD-1"]
    ex = AS.get("_excon") or {}
    phase = ex.get("chn_marsch") or "treffpunkt"
    cv = AU["IND-CV-1"]
    if phase == "treffpunkt" and G.dist(lhd["position_nmi"], TREFF) <= 0.9:
        phase = "warten"
    if phase == "warten" and G.dist(cv["position_nmi"], TREFF) < 5.0:
        phase = "landezone"
    if phase != ex.get("chn_marsch"):
        d.append({"pfad": "_excon.chn_marsch", "neu": phase})
    if phase == "treffpunkt":
        k, v = G.kurs(lhd["position_nmi"], TREFF), 18.0
    elif phase == "warten":
        k, v = float(lhd["course_deg"]), 0.0
    else:
        k, v = G.kurs(lhd["position_nmi"], LANDEZONE), 18.0
    for u in AS["red"]["units"]:
        if u["id"].startswith("CHN-") and u["type"] not in ("AIR", "HELO", "SSP", "SSN") and lebt(u["id"]):
            d += [{"pfad": P(u["id"], "kurs_soll_deg"), "neu": r(k)}, {"pfad": P(u["id"], "fahrt_soll_kts"), "neu": v}]
    rw.append(f"CHN-Schiffe (K-T): Phase {phase}; Fuehrer CHN-LHD-1 {r(G.dist(lhd['position_nmi'], TREFF), 1)} nm vom "
              f"Treffpunkt {TREFF}, IND-CV-1 {r(G.dist(cv['position_nmi'], TREFF), 1)} nm -> Kurs {r(k)}°, {v:g} kn "
              "(Sollwerte; Formation behaelt die Abstaende).")
    # CHN Luft
    for uid in ("CHN-AIR-J10C-SZS", "CHN-AIR-J20-JS"):
        if lebt(uid):
            u = AU[uid]
            if (u.get("_excon") or {}).get("gefeuert") or (u.get("_excon") or {}).get("rueckflug"):
                z = LZ[FJ]["position_nmi"]
                d += Z.plan(uid, z, 490.0, "landen", txt="Rueckflug nach dem Waffeneinsatz")
                rw.append(f"{uid}: nach dem Waffeneinsatz Rueckflug Fujian {z}.")
            else:
                z = AU["TWN-DDG-1"]["position_nmi"]
                d += Z.plan(uid, z, 490.0, "halten", txt=f"Anflug auf die gemeldete Lage TWN-Zerstoerer {z}")
                rw.append(f"{uid}: Anflug auf die Lage des Ziels {z} ({r(G.dist(u['position_nmi'], z), 1)} nm), 490 kn, "
                          "Radar aus (kein Bordradarwert, B11).")
    for uid in [x for x in AU if x.startswith("CHN-AIR-J16") or x == "CHN-AIR-J10C-BGS"]:
        if lebt(uid):
            u = AU[uid]
            z = (u.get("_excon") or {}).get("ziel_nmi")
            if uid == "CHN-AIR-J10C-BGS" and "CHN-AIR-J16-FPS-HSI" in AU and lebt("CHN-AIR-J16-FPS-HSI"):
                z = AU["CHN-AIR-J16-FPS-HSI"]["position_nmi"]
            d += Z.plan(uid, z, float(u["einheitendaten"]["speed_cruise_kts"]), "halten",
                        txt=(u.get("_excon") or {}).get("auftrag", ""))
            rw.append(f"{uid}: Plan {(u.get('_excon') or {}).get('auftrag')} -> {z}.")
    kj = AU.get("CHN-AEW-KJ500-1")
    if kj and lebt("CHN-AEW-KJ500-1"):
        st = G.feld_mitte("1423")
        d += Z.plan("CHN-AEW-KJ500-1", st, kj["einheitendaten"]["speed_cruise_kts"], "halten",
                    txt="Station Feld 1423, Orbit, Radar an")
    # Fremddaten-Loesung (FCT-12) nachtragen: FCT-12 rechnet vor der FCT-06-Antwort; der Traeger hat die Zelle im Vorzug
    # mit Good entschieden (Tafel endet bei Zeile 4, Spalte Good), NRT +1 laesst Good unveraendert -> fc_tdl = Good.
    # Doppelte Kontaktnummern im Block red (Altbestand der Migration: CHN #1-#7 und IND #1-#7): Lesungen nach Kontakt-
    # nummer (Platzierung FCT-10) traefen den ersten Eintrag. Reihenfolge [S] Z6-ZI-17: Eintraege, deren Nummer doppelt ist
    # und deren gm_ref kein Seeziel ist, ans Ende — ohne Spielwirkung ausser der eindeutigen Lesung der Seeziele.
    liste = AS["red"]["contacts"]
    zahl = {}
    for c in liste:
        zahl[c["kontakt"]] = zahl.get(c["kontakt"], 0) + 1
    hinten = [c for c in liste if zahl[c["kontakt"]] > 1 and str(c.get("gm_ref", "")).startswith(("TWN-AIR", "IND-A"))]
    if hinten and liste.index(hinten[0]) < len(liste) - len(hinten):
        neu = [c for c in liste if c not in hinten] + hinten
        d.append({"pfad": "red.contacts", "neu": neu})
        AS["red"]["contacts"] = neu
        rw.append(f"Datenpflege red.contacts: doppelte Nummern {sorted({c['kontakt'] for c in hinten})} (Luftkontakte) ans "
                  "Ende, damit die Seezielkontakte #6/#7 eindeutig gelesen werden (Platzierung FCT-10 liest die erste "
                  "Nummer); ohne Spielwirkung.")
    sd, srw = chn_starts()
    d += sd
    rw += srw
    for uid in NRT_EINHEITEN:
        if uid.startswith("CHN"):
            d += tdl_delta(uid)
    if N == 26:
        rw.append("K-D: tdl_klasse NRT fuer CHN-AEW-KJ500-1, CHN-AIR-J10C-SZS, CHN-AIR-J20-JS und neue J-16/J-10C-Gruppen "
                  "(Z6-ZI-18; JSIDLS-Stufe im Blatt nur »est.«).")
    fl = Z.jl(os.path.join(Z.WORK, f"orders_T{N}.json"))["befehle"]["CHN"].get("feuer_lesart")
    rw.append("Feuer CHN: " + str(fl))
    return [{"id": w["id"], "deltas": d,
             "regel_ref": RGS + "; " + RA + "; references/movement.md » ## 12. Aircraft Endurance; references/fire-control.md"
                          " » ## 6. Tactical Data Links (TDL); SKILL.md » ## RULES-FIDELITY PROTOCOL (BINDING — BEFORE "
                          "EVERYTHING ELSE) Punkt 1 (Spielertext ist Absicht, Lesung Z6-ZI-16)",
             "rechenweg": " ".join(rw)}]


def plot():
    return zug07() + sst07() + h1()
