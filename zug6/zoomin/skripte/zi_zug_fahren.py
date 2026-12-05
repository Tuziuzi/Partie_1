#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zi_zug_fahren.py — einen Harpoon-Zug der Befehlsrunde 4 vollstaendig fahren (ZI-2031-01, »schnell auflösen«).

NUR SPIELLEITUNG. Schritte (references/resolver.md §4, SKILL.md »FAST RESOLUTION«):
  orders_T<n>.json (zi_befehle_runde4.py) -> resolve_turn.py run --seed 20310300+n -> je Haltepunkt die Antworten der
  Spielleitung (zi_antworten_Tn.py <n> plot|bewegung|detektion) -> run --fortsetzen -> finalize -> replay --zug n.
Bricht ab (rc 2), sobald ein Worksheet ohne Antwortregel offen ist (dann von Hand) oder ein Schritt scheitert.

Aufruf: python3 zi_zug_fahren.py <n>
"""
import json
import os
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
HPN = os.path.normpath(os.path.join(HIER, "..", "vault", "hpn"))
WORK = os.path.join(HPN, "work")
BUNDLE = "/root/.claude/skills/synced/2c0e114f-f980-4879-be59-84347099c9f5_db129feb-ec7e-452e-ac0f-412f398c1773"
RT = os.path.join(BUNDLE, "harpoon5-game-master", "scripts", "resolve_turn.py")
PHASE_MOD = {"plotpruefung": "plot", "bewegung": "bewegung", "detektion": "detektion", "geplantes_feuer": "feuer",
             "reaktionsfeuer": "feuer"}


def sh(args, cwd=HPN, ok=(0,)):
    r = subprocess.run(args, capture_output=True, text=True, cwd=cwd)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode not in ok:
        print(out[-3000:])
        raise SystemExit(f"rc {r.returncode}: {' '.join(args[:4])}")
    return out


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def beantwortet(n):
    p = os.path.join(WORK, f"antworten_T{n}.json")
    return {a["id"] for a in jl(p)["antworten"]} if os.path.exists(p) else set()


def offene(n):
    ws = jl(os.path.join(WORK, f"worksheets_T{n}.json"))
    fertig = beantwortet(n)
    return [w for w in ws["worksheets"] if w["status"] == "offen" and w["id"] not in fertig]


def antworten(n):
    of = offene(n)
    phasen = []
    for w in of:
        ph = w["id"].split("-")[2]
        if ph in ("geplantes_feuer", "reaktionsfeuer") and w["typ"] not in ("aam_reichweite", "aam_angriff",
                                                                        "schaden_luftfahrzeug"):
            raise SystemExit(f"Worksheet ohne Antwortregel: {w['id']} ({w['typ']}) — von Hand")
        if ph not in PHASE_MOD:
            raise SystemExit(f"Worksheet ohne Antwortregel: {w['id']} ({w['typ']}) — von Hand")
        if ph not in phasen:
            phasen.append(ph)
    for ph in phasen:
        print(sh([sys.executable, os.path.join(HIER, "zi_antworten_Tn.py"), str(n), PHASE_MOD[ph]], cwd=HIER).strip())


def main(n):
    lp = os.path.join(WORK, f"lauf_T{n}.json")
    if not os.path.exists(lp):
        gen = "zi_befehle_runde6.py" if n >= 30 else ("zi_befehle_runde5.py" if n >= 26 else "zi_befehle_runde4.py")
        print(sh([sys.executable, os.path.join(HIER, gen), str(n)], cwd=HIER).strip())
        out = sh([sys.executable, RT, "run", "hpn_gamestate.json", f"work/orders_T{n}.json", "--seed", str(20310300 + n)])
    else:
        print("Lauf vorhanden, fortsetzen:", jl(lp)["status"])
    for _ in range(12):
        lauf = jl(os.path.join(WORK, f"lauf_T{n}.json"))
        st = lauf["status"]
        if st == "gebucht":
            break
        if st == "wartet":
            antworten(n)
            out = sh([sys.executable, RT, "run", "--fortsetzen", "hpn_gamestate.json", "--antworten",
                      f"work/antworten_T{n}.json", "--zug", str(n)])
            continue
        if st == "fertig":
            if offene(n):
                antworten(n)
            out = sh([sys.executable, RT, "finalize", "hpn_gamestate.json", "--antworten", f"work/antworten_T{n}.json",
                      "--zug", str(n)])
            print(out.strip().splitlines()[-1][:300])
            continue
        raise SystemExit(f"Laufstatus {st}")
    rp = sh([sys.executable, RT, "replay", "--zug", str(n), "hpn_gamestate.json"], ok=(0, 1))
    print(rp.strip().splitlines()[-1])
    st = jl(os.path.join(HPN, "hpn_gamestate.json"))
    print("Stand:", st["turn_number"], st["game_time"])
    vor = jl(os.path.join(WORK, "saves", f"hpn_gamestate_T{n}_vor.json"))
    V = {u["id"]: u for b in ("red", "blue") for u in vor[b]["units"]}
    import math
    warn = 0
    for b in ("red", "blue"):
        for u in st[b]["units"]:
            pl = (u.get("_excon") or {}).get("plan") or {}
            if pl.get("zug") != n or u["id"] not in V:
                continue
            z, a, e = pl["ziel_nmi"], V[u["id"]]["position_nmi"], u["position_nmi"]
            d0 = math.hypot(z["x"] - a["x"], z["y"] - a["y"])
            d1 = math.hypot(z["x"] - e["x"], z["y"] - e["y"])
            soll = max(0.0, d0 - float(pl["v_kts"]) / 20.0)
            if d1 > soll + 0.2:
                warn += 1
                print(f"WARNUNG Plan {u['id']}: Ende {e} {d1:.2f} nm vom Ziel {z} (erwartet <= {soll:.2f})")
    if warn:
        raise SystemExit(2)


if __name__ == "__main__":
    main(int(sys.argv[1]))
