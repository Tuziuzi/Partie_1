#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Antworten der Spielleitung, Phase bewegung, Harpoon-Zuege ab 6 (ZI-2031-01). Aufruf: zi_antworten_Tn.py <n> bewegung.

Je Fall: Luftfahrzeuge nach dem Plan der Plotantwort (_excon.plan: Ziel, Fahrt, nach dem Ziel Halten/Begleiten/Landen;
Lesarten P1-P5 im Kopf von zi_antworten_Tn.py), Wenden und Fahrtaenderung innerhalb des Zuges (Regel fehlt, OF-HPN-01
Nr. 9, wie Zug 5); Steigflug nach movement.md » 9 mit Bandwechsel anteilig; Schiffe ohne Kurs-/Fahrtaenderung auf
gerader Bahn; getauchtes U-Boot mit mittlerer Fahrt (OF-HPN-42).
"""
import os

import zi_antworten_Tn as Z
import zi_geo as G

MV = "references/movement.md"
STEIG = {"Piston/Turboprop": 900.0, "Turboprop": 900.0}
STATION_KJ500 = G.feld_mitte("1423")


def steigrate(u):
    ed = u["einheitendaten"]
    if ed.get("aircraft_type") == "Jet":
        man = float(str((u.get("_excon") or {}).get("man_rtng_blatt") or ed.get("man_rtng") or "2.5").split("/")[0])
        rate = 3000.0 if man >= 2.5 else 1500.0
        if float(u.get("zuladung_anteil") or 0) >= 0.5:
            rate /= 2
        return rate
    return STEIG.get(ed.get("aircraft_type"), 900.0)


def steigflug(u, ziel_band="MEDIUM", sek=180):
    """Steigrate je Zug (movement.md » 9: Turboprop 900 m; Jet ManRtng >= 2,5 3000 m, sonst 1500 m; voll beladen halbe
    Steigrate), doppelt bei Low; Bandwechsel anteilig; Ziel Bandmitte Medium 4750 m. -> (hoehe_m, band, text)."""
    h = float(u.get("altitude_m") if u.get("altitude_m") is not None else 1200.0)
    rate = steigrate(u) * sek / 180.0
    if h < 2001:
        t_low = (2001 - h) / (2 * rate)              # Anteil des Zuges bis Medium
        if t_low >= 1:
            neu = h + 2 * rate
        else:
            neu = 2001 + (1 - t_low) * rate
    else:
        neu = h + rate
    neu = round(min(neu, 4750.0))
    band = "MEDIUM" if neu >= 2001 else "LOW"
    return neu, band, (f"Steigflug {u['einheitendaten'].get('aircraft_type')} {Z.r(rate, 0)} m in {sek} s, doppelt bei Low: "
                       f"{h:g} m -> {neu} m ({band}; Low bis 2000 m doppelt, Rest einfach; Ziel Bandmitte 4750 m)")


def fall_luft(f, u, uid, blk):
    Pf = f"{blk}.units.{uid}"
    d, txt = [], ""
    ex = u.get("_excon") or {}
    pl = ex.get("plan") if (ex.get("plan") or {}).get("zug") == Z.N else None
    start = f["start"]["position_nmi"]
    ed = u["einheitendaten"]
    if pl:
        ziel, v, nach = pl["ziel_nmi"], float(pl["v_kts"]), pl["nach_ziel"]
        sek = 180
        st_s = ex.get("start_s")
        if isinstance(st_s, (int, float)) and st_s > Z.ZUG_START_S:
            sek = max(0, Z.ZUG_ENDE_S - int(st_s))
        if v <= 0 or G.dist(start, ziel) < 1e-6:
            pos, k, s, am = dict(start), u["course_deg"], 0.0, True
        else:
            pos, k, s, am = G.bewegt(start, ziel, v, sek)
        if nach == "landen" and am:
            d += [{"pfad": f"{Pf}.position_nmi", "neu": pos}, {"pfad": f"{Pf}.speed_kts", "neu": 0.0},
                  {"pfad": f"{Pf}.altitude_m", "neu": 0.0}, {"pfad": f"{Pf}.altitude", "neu": "SSkim/NOE"},
                  {"pfad": f"{Pf}._excon.am_boden", "neu": True},
                  {"pfad": f"{Pf}._excon.status_text", "neu": "GELANDET"}, {"pfad": f"{Pf}.radar_on", "neu": False}]
            if k is not None:
                d.append({"pfad": f"{Pf}.course_deg", "neu": Z.r(k)})
            txt = f"{uid}: {Z.r(s, 2)} nm auf {Z.r(k) if k is not None else '-'}° -> Landeplatz {pos}, gelandet (P5)."
        else:
            v_end = v if not am else max(ed.get("speed_cruise_kts") or v, 0.0)
            if ed.get("aircraft_type") == "Helicopter" and am and nach == "halten":
                v_end = 0.0
            d += [{"pfad": f"{Pf}.position_nmi", "neu": pos}, {"pfad": f"{Pf}.speed_kts", "neu": float(v_end)}]
            if k is not None:
                d.append({"pfad": f"{Pf}.course_deg", "neu": Z.r(k)})
            d.append({"pfad": f"{Pf}._excon.am_ziel", "neu": bool(am)})
            txt = (f"{uid}: Plan »{pl.get('text', '')}«: {Z.r(s, 2)} nm mit {v:g} kn in {sek} s auf "
                   f"{Z.r(k) if k is not None else 'Station'}° -> {pos}"
                   + (" = Ziel erreicht, Halten/Kreisen (P1)" if am and nach != "landen" else "") + ".")
        d += [{"pfad": f"{Pf}.kurs_soll_deg", "neu": None}, {"pfad": f"{Pf}.fahrt_soll_kts", "neu": None}]
    else:
        e = f.get("entwurf") or {}
        d += e.get("deltas") or []
        txt = f"{uid}: Entwurf uebernommen ({e.get('vorschlag')})."
    if ed.get("aircraft_type") == "Turboprop":
        d.append({"pfad": f"{Pf}.einheitendaten.aircraft_type", "neu": "Piston/Turboprop"})
        txt += (" Datum: aircraft_type »Turboprop« ist kein Wahlwert -> »Piston/Turboprop« (Blatt engine_type TP, "
                "Lesart L11).")
    if str(u.get("hoehe_soll") or "").upper() == "MEDIUM" and (ed.get("aircraft_type") in STEIG or ed.get("aircraft_type") == "Jet"):
        sek_h = 180
        if isinstance(ex.get("start_s"), (int, float)) and ex["start_s"] > Z.ZUG_START_S:
            sek_h = max(0, Z.ZUG_ENDE_S - int(ex["start_s"]))
        hm, band, t = steigflug(u, sek=sek_h)
        d += [{"pfad": f"{Pf}.altitude_m", "neu": float(hm)}, {"pfad": f"{Pf}.altitude", "neu": band}]
        if band == "MEDIUM" and hm >= 4750:
            d.append({"pfad": f"{Pf}.hoehe_soll", "neu": None})
        txt += " " + t + "."
    return d, txt


RORO_FUEHRER = {}


def kriegsschiff_kandidat(f):
    for c in (f.get("entwurf") or {}).get("kandidaten") or []:
        a = c.get("annahme") or {}
        if a.get("propulsion.merchant") is False and a.get("propulsion.waterjet") is False and c.get("deltas"):
            return c
    return None


def antworten():
    A = []
    for w in Z.ws_typ(praefix=f"WS-T{Z.N}-bewegung-MOV-01"):
        for f in w["eingaben"]["faelle"]:
            if f["fall"] == "CHN-LHD-1" and kriegsschiff_kandidat(f):
                RORO_FUEHRER["c"] = kriegsschiff_kandidat(f)
    for w in Z.ws_typ(praefix=f"WS-T{Z.N}-bewegung-MOV-01"):
        d, rw = [], []
        for f in w["eingaben"]["faelle"]:
            uid, blk = f["fall"], f["block"]
            u = Z.AU[uid]
            Pf = f"{blk}.units.{uid}"
            art = (u.get("einheitendaten") or {}).get("art")
            if art == "luftfahrzeug" or u["type"] in ("AIR", "HELO"):
                dd, t = fall_luft(f, u, uid, blk)
                d += dd
                rw.append(t)
            elif str(f["start"].get("depth") or "SURFACE").upper() not in ("SURFACE", ""):
                b = f.get("befehl") or {}
                e = f.get("entwurf") or {}
                k = b.get("kurs_deg", f["start"]["course_deg"])
                weg = e.get("weg_nmi", f["start"]["speed_kts"] / 20.0)
                pos = G.versetzt(f["start"]["position_nmi"], k, weg)
                d += [{"pfad": f"{Pf}.position_nmi", "neu": pos}, {"pfad": f"{Pf}.course_deg", "neu": float(k)},
                      {"pfad": f"{Pf}.speed_kts", "neu": float(e.get("fahrt_kts", b.get("fahrt_kts", f["start"]["speed_kts"])))}]
                rw.append(f"{uid}: getaucht, Fahrtaenderung ohne Tafel -> Entwurf »{e.get('vorschlag')}«: Weg {weg} nm "
                          f"(mittlere Fahrt) auf Kurs {k:g} -> {pos}.")
            elif kriegsschiff_kandidat(f):
                c = kriegsschiff_kandidat(f)
                d += c["deltas"]
                rw.append(f"{uid}: Kurs-/Fahrtaenderung nach Wendetafel (Warships), Kandidat merchant=False, waterjet=False "
                          f"(Kriterium Z6-ZI-17: Kriegsschiffe mit Schraubenantrieb; Datum fehlt, OF-HPN-48) -> Kurs "
                          f"{c['kurs_deg']}, {c['fahrt_kts']} kn.")
            elif uid == "CHN-RORO-GRP" and RORO_FUEHRER.get("c"):
                c = RORO_FUEHRER["c"]
                s = f["start"]
                pos = {"x": round(s["position_nmi"]["x"] + c["versatz_nmi"][0], 4),
                       "y": round(s["position_nmi"]["y"] + c["versatz_nmi"][1], 4)}
                d += [{"pfad": f"{Pf}.position_nmi", "neu": pos}, {"pfad": f"{Pf}.course_deg", "neu": c["kurs_deg"]},
                      {"pfad": f"{Pf}.speed_kts", "neu": c["fahrt_kts"]}]
                rw.append(f"{uid}: Handelsschiffe, Wendetafel nennt nur Warships -> Lesart [S] Z6-ZI-17: die Gruppe haelt "
                          f"ihren Platz im Verband und folgt der Bahn des Fuehrers CHN-LHD-1 (Versatz {c['versatz_nmi']}, "
                          f"Kurs {c['kurs_deg']}, {c['fahrt_kts']} kn) -> {pos}.")
            else:
                s = f["start"]
                pos = G.versetzt(s["position_nmi"], s["course_deg"], s["speed_kts"] / 20.0)
                d.append({"pfad": f"{Pf}.position_nmi", "neu": pos})
                rw.append(f"{uid}: keine Fahrt- oder Kursaenderung ({s['speed_kts']} kn, {s['course_deg']}°) -> die "
                          f"Fahrttafel wird nicht gebraucht; Weg {s['speed_kts'] / 20.0} nm -> {pos}.")
        A.append({"id": w["id"], "deltas": d,
                  "regel_ref": (f"{MV} » ## 1. Ship Speed Change (per Tactical Turn); {MV} » ## 8. Air Throttle & Speed; "
                                f"{MV} » ## 9. Air Altitude Change Rates (per 3-min Tactical Turn); {MV} » ## 11. "
                                "Aircraft Launching & Landing; SKILL.md » ## 1. GAME SCALES & TIME (Knots ÷ 20 = nmi per "
                                "Tactical Turn)"),
                  "rechenweg": "Lesarten P1-P5 (zi_antworten_Tn.py, Z6-ZI-14); Luftfahrzeuge wenden und aendern die Fahrt "
                               "innerhalb des Zuges (Regel fehlt, OF-HPN-01 Nr. 9, wie Zug 5). " + " ".join(rw)})
    for w in Z.ws_typ(praefix=f"WS-T{Z.N}-bewegung-"):
        if "MOV-01" in w["id"]:
            continue
        if w["typ"] in ("aaw_bekaempfung",) or "-SFC-" in w["id"] or "-AIR-" in w["id"]:
            import zi_antworten_kampf as K      # Kampf-Worksheets: eigene Kriterien (K-A), sonst Abbruch zur Handarbeit
            A += K.antworten([w])
            continue
        if w["typ"] not in ("batterie_urteil", "ausdauer_daten", "seekarte_land", "aip_urteil", "bewegung_offen_daten",
                            "bewegung_offen_urteil"):
            raise SystemExit(f"Bewegungs-Worksheet ohne Antwortregel: {w['id']} ({w['typ']}) — von Hand")
        A.append(sonst(w))
    return A


def sonst(w):
    """Uebrige Bewegungs-Worksheets (MOV-13 Batterie, MOV-15 AIP, MOV-29 Reichweite): Entwurf bzw. Tafel."""
    d, rw = [], []
    for f in w["eingaben"].get("faelle") or []:
        e = f.get("entwurf") or {}
        if e.get("deltas"):
            d += e["deltas"]
            rw.append(f"{f.get('fall')}: Entwurf uebernommen.")
        else:
            rw.append(f"{f.get('fall')}: ohne Entwurf — {f.get('grund') or f.get('offen')}")
    return {"id": w["id"], "deltas": d, "regel_ref": " ; ".join(w.get("anker") or [MV]),
            "rechenweg": " ".join(rw) or "quittiert"}
