#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_b11_nachtrag.py — Befund B11 (Z6-ZI-11): fehlende Waffen der taiwanischen Jaeger und fehlende CS-Gen nachtragen.

NUR SPIELLEITUNG (Werte aus vault/, CLAUDE.md §4; Harpoon-Werte aus gekauften Buechern). Vor dem ersten Feuer, zwischen
Harpoon-Zug 5 (gebucht) und Zug 6 (nicht gestartet). Weg: wie Migration Schritt 3 (zi_werte_nach_h1b.py) — je Einheit
eine Szenario-Eingabe mit quelle je Pfad, `hpn_import_form1.py stapel` prueft und strukturiert; uebernommen werden NUR
die nachgetragenen Pfade (weapons, sensors.radars, einheitendaten.*), die Lage bleibt unberuehrt.

Was der Werteblock nicht traegt, bleibt LEER und steht als Luecke im Protokoll (nicht erfunden):
  * CS-Gen der Kampfflugzeuge F-16 Block 70, Mirage 2000-5, F-CK-1, MiG-29K (Blaetter ohne Angabe »combat system«)
  * Radar APG-67 (F-CK-1): kein Systemsatz im Werteblock
  * Radar N-010 Zhuk (MiG-29K): Werteblock nur »Zhuk-MS (Tested on Su-27KUB)« — nicht eindeutig derselbe Satz
  * CS-Gen der Ro-Ro-Gruppe (Setzung roro_werte_S.json ohne Kampfsystem)

Lesarten [S] (Journal Z6-ZI-14):
  B11-1 Ladung der Rotten ohne entschiedene Ladung nach dem KI-Befehl Zug 1 (vault/ki_twn_befehle_z1.json, Befehl F-16
        »(a) CAP ... Ladung 2 AIM-9X-2 + 4 AIM-120C-7 + Tanks«, Mirage »QRA-CAP ... Ladung 1 Tank 1300 L + 4 Mica-RF +
        4 R.550 Magic 2«); Mirage-Alarmrotte wie TWN-AIR-M2K-ALARM2 (Z6-ZI-11: QRA-Ladung L1). Bestand = je Flugzeug
        x anzahl (L14).
  B11-2 dogfight/snap aus den H4-Spalten »dogfight«/»snap_u_d« (Y/N) als bool (waffen_optional).
  B11-3 Bordkanone aus off_guns des Blatts (»M61A1 Vulcan 20mm (3.7)« -> gun_rating 3.7, kaliber_mm 20), Bestand
        nicht beziffert (Feld remaining fehlt -> bedarf, nicht erfunden).
  B11-4 ecm woertlich aus counterm des Blatts. man_rtng ist im Blatt zweiwertig (»4.5/2.5« = niedrige Fahrt / FMP,
        advanced-air-operations » Aircraft Maneuver Ratings); das Schema verlangt eine Zahl -> NICHT eingetragen (Luecke,
        Wahl je Fall im Luftkampf-Worksheet nach Fahrt), Text unter _excon.man_rtng_blatt.
  B11-5 CS-Gen Schiffe: einheitendaten.combat_system = cbt_sys des Blatts woertlich (»Gen 5 Human« ist kein Wahlwert
        des Form-1-Schemas -> Befund pruefung, woertlich behalten; die Module lesen die Ziffer per Regex), dazu
        cs_modus »human«/»auto« (combat-surface.md » 1. »5th/6th Human«).
  B11-6 MiG-29K: R-73 der entschiedenen Ladung L2 (»2 R-27R, 2 R-73 (short TO position)«) fehlte (Migration: Regex am
        Klammerzusatz gescheitert, _migration.h1b.offen) -> nachgetragen, Bestand 2 x 4.

Aufruf: python3 zi_b11_nachtrag.py --bundle <Bundle> [--trocken]
"""
import argparse
import copy
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import zi_werte_nach_h1b as H  # noqa: E402

VAULT = os.path.normpath(os.path.join(HIER, "..", "vault"))
HPN = os.path.join(VAULT, "hpn")
WORK = os.path.join(HPN, "work")
STAND = os.path.join(HPN, "hpn_gamestate.json")
WQ = "vault/einheiten_werte.json"

LADUNG_NEU = {
    "TWN-AIR-F16-CAP1": ("L2+L3", "2 370 USG DT, 1 300 USG DT, 2 AIM-9X-2, 4 AIM-120C-7",
                         "B11-1: vault/ki_twn_befehle_z1.json Befehl F-16 (a) CAP »Ladung 2 AIM-9X-2 + 4 AIM-120C-7 + Tanks«"),
    "TWN-AIR-F16-CAP2": ("L2+L3", "2 370 USG DT, 1 300 USG DT, 2 AIM-9X-2, 4 AIM-120C-7",
                         "B11-1: vault/ki_twn_befehle_z1.json Befehl F-16 (a) CAP »Ladung 2 AIM-9X-2 + 4 AIM-120C-7 + Tanks«"),
    "TWN-AIR-M2K-CAP": ("L2", "1 1300 L drop tank, 4 Mica-RF, 4 R.550 Magic 2",
                        "B11-1: vault/ki_twn_befehle_z1.json Mirage QRA-CAP »Ladung 1 Tank 1300 L + 4 Mica-RF + 4 R.550 Magic 2«"),
    "TWN-AIR-M2K-ALARM": ("L1", "1 1300 L drop tank, 2 Mica-RF, 2 R.550 Magic 2 (QRA)",
                          "B11-1: Alarmrotte = QRA-Ladung wie TWN-AIR-M2K-ALARM2 (Z6-ZI-11, wie Zug 2-4)"),
}
GUNS = {  # Mutterverband -> (Name, gun_rating, kaliber_mm), aus off_guns des Blatts
    "TWN-AIR-F16B70": ("M61A1 Vulcan 20mm", 3.7, 20, "off_guns »M61A1 Vulcan 20mm (3.7)«"),
    "TWN-AIR-M2000": ("2 DEFA 554 30mm", 4.1, 30, "off_guns »2 DEFA 554 30mm (4.1) (Mirage 2000 5Ei only)«"),
    "TWN-AIR-FCK1": ("M61A1 20mm Vulcan", 3.7, 20, "off_guns »1 M61A1 20mm Vulcan (3.7)«"),
    "IND-AIR-MIG29K": ("GSh-30-1 30mm", 2.5, 30, "off_guns »1 GSh-30-1 30mm (2.5)«"),
}
RADAR = {"TWN-AIR-F16B70": "APG-83", "TWN-AIR-M2000": "RDY-1"}
LUECKE_RADAR = {"TWN-AIR-FCK1": "APG-67 (Blatt »APG-67 radar«): kein Systemsatz im Werteblock",
                "IND-AIR-MIG29K": "N-010 Zhuk (Blatt »N-010 Zhuk radar«): Werteblock nur Zhuk-MS »Tested on Su-27KUB«, "
                                  "nicht eindeutig derselbe Satz"}
HELM = {"TWN-AIR-F16B70": "HMD", "TWN-AIR-M2000": "keine", "TWN-AIR-FCK1": "keine"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def yn(v):
    return {"Y": True, "N": False}.get(str(v).strip().upper()[:1]) if v not in (None, "") else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args()
    imp = os.path.join(a.bundle, "harpoon5-game-master", "scripts", "hpn_import_form1.py")
    st = jl(STAND)
    ew = jl(os.path.join(VAULT, "einheiten_werte.json"))
    S = H.Saetze(ew)
    KL = ew["klassen"]
    E2B = ew["einheit_zu_blatt"]
    pools = {}
    for lz in st["master_plot"].get("landziele") or []:
        for lf in lz.get("luftfahrzeuge") or []:
            pools[lf["pool"]] = (lf["_excon"].get("werte") or {}, lf["_excon"].get("werteblock"))
    for b in ("red", "blue"):
        for u in st[b]["units"]:
            for lf in (u.get("_excon") or {}).get("luftgruppen_an_bord") or []:
                pools[lf["pool"]] = (lf["_excon"].get("werte") or {}, lf["_excon"].get("werteblock"))
    luecken, protokoll, faelle, plan = [], [], [], {}

    def h4(name):
        s, art = S.finde(name, ("H4", "H2"))
        return s, art

    for b in ("red", "blue"):
        for u in st[b]["units"]:
            uid = u["id"]
            ed = u.get("einheitendaten") or {}
            ex = u.get("_excon") or {}
            zus = {"weapons": {}, "einheitendaten": {}, "sensors": {}}
            q = {}
            if ed.get("art") == "luftfahrzeug" and u["type"] == "AIR" and uid.startswith(("TWN-AIR", "IND-AIR")):
                mutter = ex.get("gruppe_von")
                w, blatt = pools.get(mutter, ({}, None))
                p = w.get("params") or {}
                hq = f"{WQ} » klassen » {blatt} » params"
                lad = ex.get("ladung_entschieden")
                if uid in LADUNG_NEU:
                    l, t, beleg = LADUNG_NEU[uid]
                    lad = {"ladung": l, "text": t, "beleg": beleg}
                    zus["_excon.ladung_entschieden"] = lad
                if not lad:
                    luecken.append((uid, "weapons", "keine entschiedene Ladung"))
                elif not u.get("weapons") or uid.startswith("IND-AIR-MIG29K"):
                    alt = dict(u.get("weapons") or {})
                    i = len(alt)
                    namen_alt = {v.get("name") for v in alt.values()}
                    for it in re.split(r",\s*", lad["text"]):
                        m = re.match(r"(\d+)\s+(.*?)(\s*\(.*\))?$", it.strip())
                        if not m or re.search(r"(DT|drop tank|USG|L drop)", it):
                            continue
                        name = m.group(2).strip()
                        s, art = h4(name)
                        if s is None:
                            luecken.append((uid, "weapons", f"kein H2/H4-Satz fuer »{it}«"))
                            continue
                        e = H.waffen_eintrag(s, "flugkoerper")
                        if e["name"] in namen_alt:
                            continue
                        i += 1
                        e["remaining"] = int(m.group(1)) * int(u.get("anzahl") or 1)
                        df, sn = yn(s["werte"].get("dogfight")), yn(s["werte"].get("snap_u_d"))
                        if df is not None:
                            e["dogfight"] = df
                        if sn is not None:
                            e["snap"] = sn
                        k = H.schluessel(i, e["name"])
                        zus["weapons"][k] = e
                        q[f"weapons.{k}"] = S.q(s) + f" ({art})"
                        q[f"weapons.{k}.remaining"] = (f"Ladung {lad['ladung']} »{lad['text']}« je Flugzeug × anzahl "
                                                       f"{u.get('anzahl')} ({lad['beleg']}; L14)")
                        if df is not None or sn is not None:
                            q[f"weapons.{k}.dogfight"] = q[f"weapons.{k}.snap"] = S.q(s) + " » dogfight/snap_u_d (B11-2)"
                    # dogfight/snap fuer vorhandene Flugkoerper (MiG R-27R)
                    for k, v in alt.items():
                        s, art = h4(v.get("name", ""))
                        if s and "dogfight" not in v:
                            df, sn = yn(s["werte"].get("dogfight")), yn(s["werte"].get("snap_u_d"))
                            zus.setdefault("weapons_ergaenzt", {})[k] = {"dogfight": df, "snap": sn}
                            q[f"weapons.{k}.dogfight"] = q[f"weapons.{k}.snap"] = S.q(s) + " » dogfight/snap_u_d (B11-2)"
                if mutter in GUNS and not any((v.get("gun_rating") is not None) for v in (u.get("weapons") or {}).values()):
                    n, gr, kal, txt = GUNS[mutter]
                    k = "G01_" + re.sub(r"[^A-Za-z0-9]+", "_", n).strip("_")
                    zus["weapons"][k] = {"art": "bordkanone", "name": n, "gun_rating": gr, "kaliber_mm": kal}
                    q[f"weapons.{k}"] = f"{hq} » {txt} (B11-3)"
                if mutter in RADAR and not (u.get("sensors") or {}).get("radars"):
                    s, art = S.finde(RADAR[mutter], ("J1", "J3"))
                    zus["sensors"]["radars"] = [H.radar_eintrag(s, RADAR[mutter])]
                    q["sensors.radars.0"] = S.q(s) + f" ({art}); Blatt sensors »{p.get('sensors')}«"
                if mutter in LUECKE_RADAR:
                    luecken.append((uid, "sensors.radars", LUECKE_RADAR[mutter]))
                if p.get("maneuver_rating") and not isinstance(ed.get("man_rtng"), (int, float)):
                    zus["_excon.man_rtng_blatt"] = p["maneuver_rating"]
                    luecken.append((uid, "einheitendaten.man_rtng",
                                    f"zweiwertig »{p['maneuver_rating']}« (niedrige Fahrt / FMP): das Schema verlangt eine "
                                    "Zahl, die Wahl haengt von der Fahrt ab -> Luftkampf-Worksheet (B11-4); Text unter "
                                    "_excon.man_rtng_blatt"))
                if not ed.get("ecm") and p.get("counterm"):
                    zus["einheitendaten"]["ecm"] = p["counterm"]
                    q["einheitendaten.ecm"] = f"{hq} » counterm »{p['counterm']}« (B11-4)"
                if mutter in HELM and not ed.get("helmet_sight"):
                    zus["einheitendaten"]["helmet_sight"] = HELM[mutter]
                    q["einheitendaten.helmet_sight"] = f"{hq} » sensors »{p.get('sensors')}«"
                if not ed.get("combat_system") and not ed.get("cs_gen"):
                    luecken.append((uid, "einheitendaten.combat_system",
                                    f"Blatt {blatt} nennt kein Kampfsystem (sensors »{p.get('sensors')}«)"))
            elif uid == "TWN-AEW-E2K-1" and not ed.get("combat_system"):
                zus["einheitendaten"]["combat_system"] = "Gen 6 Automatic"
                q["einheitendaten.combat_system"] = (f"{WQ} » klassen » E-2T/K Hawkeye » params » sensors »... Link 16 "
                                                     "data link, Gen 6 Automatic combat system (E-2K)«")
            elif ed.get("art") in ("schiff", "uboot") and not ed.get("combat_system"):
                kl = E2B.get(uid) or {"CHN-LST-GRP": "Type 072A, Type 072B"}.get(uid)
                cs = ((KL.get(kl) or {}).get("params") or {}).get("cbt_sys") if kl else None
                if cs:
                    zus["einheitendaten"]["combat_system"] = cs
                    q["einheitendaten.combat_system"] = f"{WQ} » klassen » {kl} » params » cbt_sys »{cs}« (B11-5)"
                    mo = "human" if "Human" in cs else ("auto" if "Automatic" in cs else None)
                    if mo and re.search(r"Gen\s*[56]", cs):
                        zus["einheitendaten"]["cs_modus"] = mo
                        q["einheitendaten.cs_modus"] = q["einheitendaten.combat_system"] + " -> cs_modus (B11-5)"
                else:
                    luecken.append((uid, "einheitendaten.combat_system", f"Blatt/Setzung {kl} ohne cbt_sys"))
            if any(zus[k] for k in ("weapons", "einheitendaten", "sensors")) or "weapons_ergaenzt" in zus:
                plan[uid] = (b, zus, q)
                ein = copy.deepcopy(u)
                for k, v in zus["weapons"].items():
                    ein.setdefault("weapons", {})[k] = v
                for k, v in (zus.get("weapons_ergaenzt") or {}).items():
                    ein["weapons"][k].update({kk: vv for kk, vv in v.items() if vv is not None})
                ein.setdefault("einheitendaten", {}).update(zus["einheitendaten"])
                if zus["sensors"]:
                    ein.setdefault("sensors", {}).update(zus["sensors"])
                qq = dict(ein.get("quellen") or {})
                qq.update(q)
                ein.pop("quellen", None)
                faelle.append({"fall": uid, "szenario": {"quelle": "vault/hpn/hpn_gamestate.json (Stand 0442 nach "
                                                         "Zug 5, Lage unveraendert)", "einheit": ein, "quellen": qq}})
    os.makedirs(WORK, exist_ok=True)
    sp = os.path.join(WORK, "b11_stapel.json")
    ep = os.path.join(WORK, "b11_ergebnis.json")
    json.dump({"faelle": faelle}, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, imp, "stapel", sp, "--aus", ep], capture_output=True, text=True)
    print("stapel rc", r.returncode, r.stdout.strip()[-400:], r.stderr.strip()[-400:])
    erg = jl(ep)
    neu = {f["fall"]: f["einheit"] for f in erg["faelle"]}
    # nur die nachgetragenen Pfade uebernehmen
    U = {u["id"]: u for b in ("red", "blue") for u in st[b]["units"]}
    for uid, (b, zus, q) in plan.items():
        n = neu[uid]
        u = U[uid]
        for k in zus["weapons"]:
            if k in (n.get("weapons") or {}):
                u.setdefault("weapons", {})[k] = n["weapons"][k]
                protokoll.append(f"{uid}: weapons.{k} = {json.dumps(n['weapons'][k], ensure_ascii=False)}")
            else:
                luecken.append((uid, f"weapons.{k}", "vom Import nicht uebernommen"))
        for k, v in (zus.get("weapons_ergaenzt") or {}).items():
            for kk in ("dogfight", "snap"):
                nv = n["weapons"][k].get(kk)
                if nv is not None:
                    u["weapons"][k][kk] = nv
                    protokoll.append(f"{uid}: weapons.{k}.{kk} = {nv}")
        for k in zus["einheitendaten"]:
            if k in (n.get("einheitendaten") or {}):
                u.setdefault("einheitendaten", {})[k] = n["einheitendaten"][k]
                protokoll.append(f"{uid}: einheitendaten.{k} = {n['einheitendaten'][k]!r}")
            else:
                luecken.append((uid, f"einheitendaten.{k}", "vom Import nicht uebernommen"))
        if zus["sensors"].get("radars") and (n.get("sensors") or {}).get("radars"):
            u.setdefault("sensors", {})["radars"] = n["sensors"]["radars"]
            protokoll.append(f"{uid}: sensors.radars = {n['sensors']['radars'][0].get('name')}")
        if "_excon.man_rtng_blatt" in zus:
            u["_excon"]["man_rtng_blatt"] = zus["_excon.man_rtng_blatt"]
        if "_excon.ladung_entschieden" in zus:
            u["_excon"]["ladung_entschieden"] = zus["_excon.ladung_entschieden"]
            protokoll.append(f"{uid}: _excon.ladung_entschieden = {zus['_excon.ladung_entschieden']['ladung']}")
        uq = u.setdefault("quellen", {})
        for p, v in q.items():
            uq[p] = v
    st.setdefault("_excon", {})["b11_nachtrag"] = {
        "datum": datetime.date.today().isoformat(), "werkzeug": "skripte/zi_b11_nachtrag.py",
        "stapel": "vault/hpn/work/b11_stapel.json", "ergebnis": "vault/hpn/work/b11_ergebnis.json",
        "zaehlung_stapel": erg.get("zaehlung"), "lesarten": __doc__.split("Lesarten [S]")[1].split("Aufruf:")[0].strip(),
        "eingetragen": protokoll,
        "luecken": [{"einheit": x[0], "pfad": x[1], "grund": x[2]} for x in luecken]}
    print(f"eingetragen {len(protokoll)}, Luecken {len(luecken)}")
    for x in luecken:
        print("  LUECKE", x)
    if a.trocken:
        return 0
    vor = os.path.join(WORK, "saves", "hpn_gamestate_vor_B11.json")
    if not os.path.exists(vor):
        shutil.copy(STAND, vor)
    alt = (st["_excon"].get("b11_nachtrag_frueher") or []) + ([jl(STAND)["_excon"]["b11_nachtrag"]]
                                                              if "b11_nachtrag" in jl(STAND).get("_excon", {}) else [])
    if alt:
        st["_excon"]["b11_nachtrag_frueher"] = alt
    json.dump(st, open(STAND, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    pp = os.path.join(WORK, "pruefe_nach_B11.json")
    r = subprocess.run([sys.executable, imp, "pruefe", STAND, "--aus", pp], capture_output=True, text=True)
    print("pruefe:", r.stdout.strip()[-300:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
