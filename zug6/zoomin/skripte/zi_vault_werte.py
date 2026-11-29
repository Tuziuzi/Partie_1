#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Harpoon-Werte aus dem Werteblock lesen und NUR unter zug6/zoomin/vault/ ablegen. KEIN WURF.

Der Werteblock vault/zi_2031_01_stats.md stammt aus der harpoon-vault (gekaufte Bücher) und ist gitignoriert; alles,
was dieses Skript schreibt, liegt ebenfalls unter vault/. Dieses Skript selbst enthält keine Buchwerte.

Eingaben:  vault/zi_2031_01_stats.md, hpn_gamestate_ZI-2031-01.json (ohne Werte, aus zi_aufbau.py)
Ausgaben (alle unter vault/):
  einheiten_werte.json          Klassenblätter und Systemsätze strukturiert, Zuordnung je Einheit, offene Verweise
  hpn_gamestate_werte.json      Excon-Stand mit eingesetzten Werten (NUR Spielleitung; spielbarer Stand)
  lagebild_IND_werte.html       Werteblätter der EIGENEN Einheiten Indiens (lokal an Jakob)
  lagebild_CHN_werte.html       Werteblätter der EIGENEN Einheiten Chinas (lokal an Andi)
  ki_twn_briefing_werte.json    Werteblätter der EIGENEN Einheiten Taiwans (für das KI-Paket)

    python3 zug6/zoomin/skripte/zi_vault_werte.py      (nach zi_aufbau.py)
"""
import copy
import html
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
VAULT = os.path.join(ZI, "vault")
QUELLE = os.path.join(VAULT, "zi_2031_01_stats.md")
if not os.path.isfile(QUELLE):
    sys.exit("Werteblock fehlt: " + QUELLE + " (gitignoriert; lokal aus der harpoon-vault holen)")

ZEILEN = open(QUELLE, encoding="utf-8").read().splitlines()
KV_SPLIT = re.compile(r";\s(?=[A-Za-z_0-9]+=)")


def kv(text):
    out = {}
    for teil in KV_SPLIT.split(text.strip()):
        if "=" not in teil:
            out.setdefault("_rest", []).append(teil)
            continue
        k, v = teil.split("=", 1)
        v = v.strip()
        try:
            out[k.strip()] = json.loads(v)
        except Exception:
            out[k.strip()] = v
    return out


SYS_RE = re.compile(r"^- \[([^\]]+)\] (.*?) \(([a-z_0-9]+|HAUSWERT[^()]*)\): (.*)$")

# ------------------------------------------------------------------ Parser
klassen, systeme, sonst = {}, [], []
abschnitt, akt, feld = None, None, None
for nr, z in enumerate(ZEILEN, 1):
    if z.startswith("## "):
        abschnitt, akt, feld = z[3:].strip(), None, None
        continue
    if z.startswith("### "):
        kopf = z[4:].strip()
        teile = [t.strip() for t in kopf.split(" — ")]
        key = teile[0]
        if key.startswith("Systemsätze") or key.startswith("Lücken"):
            akt, feld = None, "hausliste"
            sonst.append({"abschnitt": key, "zeilen": []})
            continue
        akt = {"kopf": kopf, "abschnitt": abschnitt, "zeile": nr, "art_nation": teile[1] if len(teile) > 1 else None,
               "quelle": teile[2] if len(teile) > 2 else None, "hauswert": "HAUSWERT" in kopf,
               "waffen": [], "sensoren": [], "ladungen": [], "sonstiges": []}
        klassen[key] = akt
        feld = None
        continue
    if not z.strip():
        continue
    m = SYS_RE.match(z)
    if m and (akt is None or feld == "hausliste" or abschnitt and abschnitt.startswith(("SYSTEMSAETZE", "ERGAENZENDE"))):
        annex, name, buch, rest = m.groups()
        systeme.append({"annex": annex, "name": name.strip(), "buch": buch, "werte": kv(rest), "roh": rest,
                        "hauswert": buch.startswith("HAUSWERT"), "abschnitt": abschnitt, "zeile": nr})
        continue
    if feld == "hausliste" and akt is None:
        sonst[-1]["zeilen"].append(z)
        continue
    if akt is None:
        if abschnitt and z.startswith("Ohne Systemsatz"):
            sonst.append({"abschnitt": abschnitt, "zeilen": [z]})
        continue
    if z.startswith("Alias:"):
        akt["alias"] = z[6:].strip()
    elif z.startswith("Verdr "):
        akt["grunddaten"] = z
        m2 = re.search(r"DP (\d+|None)", z)
        akt["dp"] = int(m2.group(1)) if m2 and m2.group(1).isdigit() else None
    elif z.startswith("Damage Value"):
        akt["grunddaten"] = z
        m2 = re.search(r"Damage Value (\d+)", z)
        akt["damage_value"] = int(m2.group(1)) if m2 else None
    elif z.startswith("Params:"):
        akt["params"] = kv(z[7:])
        akt["params_roh"] = z[7:].strip()
    elif z.startswith("Schadensstufen:"):
        akt["schaden"] = kv(z[15:])
    elif z.startswith("Waffen:"):
        feld = "waffen"
    elif z.startswith("Sensoren:"):
        rest = z[9:].strip()
        if rest:
            akt["sensoren"] += [s.strip() for s in rest.split(";") if s.strip()]
            feld = None
        else:
            feld = "sensoren"
    elif z.startswith("Ladungen:"):
        feld = "ladungen"
    elif z.startswith("QUELLE UNSICHER:"):
        akt["quelle_unsicher"] = z[16:].strip()
    elif z.startswith("OFFENE VERWEISE:"):
        akt["offene_verweise"] = z[16:].strip()
    elif z.startswith("Luftgruppe"):
        akt["luftgruppe"] = z
    elif z.startswith("- ") and feld in ("waffen", "sensoren", "ladungen"):
        akt[feld].append(z[2:].strip())
    else:
        akt["sonstiges"].append(z)

# ------------------------------------------------------------------ Systemsätze einer Klasse zuordnen (Namensabgleich)
def schluessel(name):
    k = set()
    for teil in re.split(r",|\s/\s|\s\[", name):
        teil = teil.strip(" ]")
        if len(teil) >= 4:
            k.add(teil)
    erstes = name.split()[0] if name.split() else ""
    if len(erstes) >= 4 and re.search(r"[\d-]", erstes):
        k.add(erstes.rstrip(","))
    rest = " ".join(name.split()[1:])
    if len(rest) >= 6:
        k.add(rest.split(" [")[0].split(",")[0].strip())
    return k


SYS_KEYS = [(s, schluessel(s["name"])) for s in systeme]
# Hauswert-Sätze, deren Name im Blatt anders lautet (Abschnitt »Lücken Taiwan« des Werteblocks)
ALIAS = {"Hai-Kun-Sonaranlage": "Hai Kun suite"}
for s_, ks in SYS_KEYS:
    for a_, b_ in ALIAS.items():
        if s_["name"].startswith(a_):
            ks.add(b_)


def text_der_klasse(b):
    return " ".join([b.get("params_roh", ""), " ".join(b["waffen"]), " ".join(b["sensoren"]), " ".join(b["ladungen"]),
                     b.get("luftgruppe", "")])


def systeme_fuer(b):
    t = text_der_klasse(b)
    return [i for i, (s, ks) in enumerate(SYS_KEYS) if any(k in t for k in ks)]


def offene(b):
    return [w for w in b["waffen"] + b["sensoren"] if "[OFFEN" in w]


# ------------------------------------------------------------------ Excon-Stand ohne Werte einlesen, Werte einsetzen
ST = json.load(open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json"), encoding="utf-8"))
FEHLT = []
ZUORDNUNG = {}


def ship_werte(u, b):
    p = b.get("params", {})
    sch = b.get("schaden", {})
    sc = str(p.get("size_class", "")).split("/")[0] or None
    dam = sch.get("dam_pts")
    lesart = None
    if dam is None and "dam_pts_1_2" in sch:
        dam = sch["dam_pts_1_2"]
        lesart = "Blatt führt dam_pts_1_2 und dam_pts_3; gesetzt dam_pts_1_2 für alle Rümpfe [S] — Tisch"
    dp = int(dam[-1]) if dam else b.get("dp")
    sub = u["type"].startswith("SS")
    speeds = sch.get("subm_speed") if sub else sch.get("surf_speed")
    w = {"size_class": sc, "damage_pts_max": dp, "damage_pts_current": dp,
         "damage_thresholds": dam, "speed_max_kts": speeds[0] if speeds else None,
         "speed_current_max_kts": speeds[0] if speeds else None, "speed_table": speeds,
         "surf_speed_table": sch.get("surf_speed"), "params": p,
         "weapons": {"_bezeichnung_real": u["weapons"].get("_bezeichnung_real"), "blatt": b["waffen"]},
         "sensors": {"blatt": b["sensoren"]}}
    if sub:
        w["battery_charge"] = p.get("btry_rtng")
    if lesart:
        w["_lesart"] = lesart
    return w


def air_werte(b):
    p = b.get("params", {})
    return {"damage_value": b.get("damage_value"), "maneuver_rating": p.get("maneuver_rating"), "speeds": p.get("speeds"),
            "cruise_range": p.get("cruise_range"), "ceiling": p.get("ceiling"), "sensors": p.get("sensors"),
            "signature": p.get("signature"), "size_class": p.get("size"), "params": p,
            "ladungen": {f"L{i + 1}": l for i, l in enumerate(b["ladungen"])}}


WST = copy.deepcopy(ST)
WST["_blatt"] = ("Spielstand des Excon ZI-2031-01 MIT Harpoon-Werten — NUR SPIELLEITUNG, liegt nur unter vault/ (gitignoriert, "
                 "Werte aus gekauften Büchern). Erzeugt von skripte/zi_vault_werte.py aus hpn_gamestate_ZI-2031-01.json + vault/zi_2031_01_stats.md.")
for block in ("red", "blue"):
    for u in WST[block]["units"]:
        key = u.get("werteblock")
        if u["type"] == "LAND":
            continue
        b = klassen.get(key)
        if not b:
            FEHLT.append({"einheit": u["id"], "werteblock": key})
            continue
        ZUORDNUNG[u["id"]] = key
        if u["type"] in ("AIR", "HELO"):
            u["werte"] = air_werte(b)
            u["size_class"] = u["werte"]["size_class"]
        else:
            w = ship_werte(u, b)
            for k in ("size_class", "damage_pts_max", "damage_pts_current", "speed_max_kts", "speed_current_max_kts"):
                u[k] = w[k]
            if "battery_charge" in w:
                u["battery_charge"] = w["battery_charge"]
            u["weapons"] = w["weapons"]
            u["sensors"] = w["sensors"]
            u["werte"] = {k: v for k, v in w.items() if k not in ("weapons", "sensors")}
            bh = u.get("bordhubschrauber") or {}
            if bh.get("werteblock"):
                hb = klassen.get(bh["werteblock"])
                if hb:
                    u["bordhubschrauber_werte"] = air_werte(hb)
                else:
                    FEHLT.append({"einheit": u["id"] + " (Bordhubschrauber)", "werteblock": bh["werteblock"]})
        u.pop("_werte", None)

json.dump(WST, open(os.path.join(VAULT, "hpn_gamestate_werte.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

benutzt = sorted(set(ZUORDNUNG.values()) | {u.get("bordhubschrauber", {}).get("werteblock") for blk in ("red", "blue")
                                             for u in ST[blk]["units"] if (u.get("bordhubschrauber") or {}).get("werteblock")})
EW = {
    "_blatt": "Harpoon-Werte ZI-2031-01 strukturiert — NUR unter vault/ (gitignoriert). Quelle vault/zi_2031_01_stats.md; Indien HAUSWERTE (Z6-ZI-01 Nr. 3).",
    "klassen": klassen,
    "systemsaetze": systeme,
    "hauslisten_und_hinweise": sonst,
    "einheit_zu_blatt": ZUORDNUNG,
    "benutzte_blaetter": benutzt,
    "offen_je_blatt": {k: offene(klassen[k]) for k in benutzt if k in klassen and offene(klassen[k])},
    "fehlende_blaetter": FEHLT,
}
json.dump(EW, open(os.path.join(VAULT, "einheiten_werte.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ Werteblätter je Seite (nur eigene Einheiten)
def eigene_blaetter(seite):
    units = [u for blk in ("red", "blue") for u in ST[blk]["units"] if u["seite"] == seite and u["type"] != "LAND"]
    keys = []
    for u in units:
        for k in (u.get("werteblock"), (u.get("bordhubschrauber") or {}).get("werteblock")):
            if k and k in klassen and k not in keys:
                keys.append(k)
    sysidx = sorted({i for k in keys for i in systeme_fuer(klassen[k])})
    return units, keys, sysidx


def blatt_json(seite):
    units, keys, sysidx = eigene_blaetter(seite)
    return {"einheiten": {u["id"]: {"klasse": u.get("klasse_real"), "anzahl": u.get("anzahl", 1), "werteblock": u.get("werteblock"),
                                    "bordhubschrauber": u.get("bordhubschrauber")} for u in units},
            "blaetter": {k: klassen[k] for k in keys},
            "systemsaetze": [systeme[i] for i in sysidx]}


STIL = """<style>
:root{--papier:#F4F5F2;--karte:#FFFFFF;--tinte:#1A2129;--grau:#5A6570;--linie:#D5DADC;--akzent:#22456A;--warn:#A3302B;
--mono:ui-monospace,"SF Mono",Menlo,monospace;--text:system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--papier:#10151A;--karte:#171E25;--tinte:#E4E8EB;--grau:#9AA6B0;
--linie:#2A333B;--akzent:#8DB3DC;--warn:#F0897F;color-scheme:dark}}
:root[data-theme="dark"]{--papier:#10151A;--karte:#171E25;--tinte:#E4E8EB;--grau:#9AA6B0;--linie:#2A333B;--akzent:#8DB3DC;--warn:#F0897F;color-scheme:dark}
*{box-sizing:border-box}html,body{margin:0;overflow-x:hidden}
body{background:var(--papier);color:var(--tinte);font-family:var(--text);font-size:16px;line-height:1.5}
.rahmen{max-width:52rem;margin:0 auto;padding:1rem 16px 3rem;display:flex;flex-direction:column;gap:1rem}
.leiste{font-family:var(--mono);font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--grau);border-top:3px solid var(--akzent);padding-top:.45rem;display:flex;flex-wrap:wrap;gap:.2rem 1rem}
.leiste b{color:var(--warn)}
h1{font-size:1.6rem;line-height:1.15;margin:.3rem 0 0}h2{font-size:1.15rem;margin:0 0 .3rem}h3{font-size:.95rem;margin:.6rem 0 .2rem}
.box{background:var(--karte);border:1px solid var(--linie);border-radius:6px;padding:.8rem;overflow-wrap:anywhere}
.mono{font-family:var(--mono);font-size:.8rem}
ul{margin:.2rem 0;padding-left:1.1rem}li{margin:.1rem 0}
.hinweis{font-size:.85rem;color:var(--grau)}
details summary{cursor:pointer;font-weight:600}
</style>"""


def li(xs):
    return "<ul>" + "".join(f"<li class=\"mono\">{html.escape(x)}</li>" for x in xs) + "</ul>" if xs else "<p class=\"hinweis\">—</p>"


def blatt_html(k, b, einsatz):
    p = b.get("params_roh", "")
    sch = ", ".join(f"{kk}={json.dumps(vv, ensure_ascii=False)}" for kk, vv in (b.get("schaden") or {}).items())
    lad = [f"L{i + 1}: {l}" for i, l in enumerate(b["ladungen"])]
    teile = [f'<section class="box"><h2>{html.escape(k)}</h2><p class="hinweis">{html.escape(b["kopf"])}</p>',
             f'<p class="hinweis">Eingesetzt: {html.escape(einsatz)}</p>',
             f'<p class="mono">{html.escape(b.get("grunddaten", ""))}</p>']
    if p:
        teile.append(f'<h3>Kennwerte</h3><p class="mono">{html.escape(p)}</p>')
    if sch:
        teile.append(f'<h3>Schadensstufen</h3><p class="mono">{html.escape(sch)}</p>')
    if b["waffen"]:
        teile.append("<h3>Waffen</h3>" + li(b["waffen"]))
    if b["sensoren"]:
        teile.append("<h3>Sensoren</h3>" + li(b["sensoren"]))
    if lad:
        teile.append("<h3>Ladungen (im Befehl als L-Nummer nennen)</h3>" + li(lad))
    if b.get("luftgruppe"):
        teile.append(f'<p class="mono">{html.escape(b["luftgruppe"])}</p>')
    for x in ("quelle_unsicher", "offene_verweise"):
        if b.get(x):
            teile.append(f'<p class="hinweis">{"Quelle unsicher" if x == "quelle_unsicher" else "Offene Verweise"}: {html.escape(b[x])}</p>')
    if b["hauswert"]:
        teile.append('<p class="hinweis"><b>HAUSWERT</b> — nicht aus einem Buch; Tischentscheidung Z6-ZI-01 Nr. 3.</p>')
    teile.append("</section>")
    return "".join(teile)


def werte_html(seite, spieler, staat):
    units, keys, sysidx = eigene_blaetter(seite)
    einsatz = {}
    for u in units:
        if u.get("werteblock") in keys:
            einsatz.setdefault(u["werteblock"], []).append(f'{u["id"]}' + (f' ×{u["anzahl"]}' if u.get("anzahl") else ""))
        bh = u.get("bordhubschrauber") or {}
        if bh.get("werteblock") in keys and bh.get("anzahl"):
            einsatz.setdefault(bh["werteblock"], []).append(f'{bh["anzahl"]} {bh["klasse"]} an Bord {u["id"]}')
    blaetter = "".join(blatt_html(k, klassen[k], "; ".join(einsatz.get(k, []))) for k in keys)
    sysz = "".join(f'<li class="mono">[{html.escape(systeme[i]["annex"])}] {html.escape(systeme[i]["name"])} ({html.escape(systeme[i]["buch"])}): '
                   f'{html.escape(systeme[i]["roh"])}</li>' for i in sysidx)
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Werteblatt {staat}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich · lokal</b></span><span>Nur {spieler} · {staat}</span><span>ZI-2031-01 · t0</span></div>
<div><h1>Werteblatt {staat} · eigene Einheiten</h1>
<p class="hinweis">Harpoon-V-Werte Ihrer eigenen Klassen (Werteblock aus der harpoon-vault, 29.11.2026{"; Indien mit HAUSWERTEN nach Z6-ZI-01 Nr. 3" if seite == "IND" else ""}).
Werte aus gekauften Büchern: nur lokal, nicht weitergeben, nicht ins Repo. Fremde Einheiten stehen hier nicht.</p></div>
{blaetter}
<section class="box"><details><summary>Systemsätze zu Ihren Blättern ({len(sysidx)})</summary><ul>{sysz}</ul>
<p class="hinweis">Zuordnung über den Namen (Werkzeug); im Zweifel entscheidet die Spielleitung nach dem Blatt.</p></details></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_vault_werte.py</p>
</div></body></html>"""


open(os.path.join(VAULT, "lagebild_IND_werte.html"), "w", encoding="utf-8").write(werte_html("IND", "Jakob", "Indien"))
open(os.path.join(VAULT, "lagebild_CHN_werte.html"), "w", encoding="utf-8").write(werte_html("CHN", "Andi", "China"))
KI = {"gegenwerk": {"art": "ki_briefing_werte", "modul": "GG-01", "seite": "TWN", "zug": 1,
                    "hinweis": "Harpoon-Werte NUR der eigenen Einheiten Taiwans; Beilage zu ki_twn_briefing.json; liegt nur unter vault/ (gitignoriert)."}}
KI.update(blatt_json("TWN"))
KI["hinweise_werteblock"] = [z for h in sonst if h["abschnitt"].startswith("Lücken Taiwan") for z in h["zeilen"]]
json.dump(KI, open(os.path.join(VAULT, "ki_twn_briefing_werte.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("Blätter:", len(klassen), "Systemsätze:", len(systeme), "zugeordnet:", len(ZUORDNUNG), "fehlend:", FEHLT)
for s in ("IND", "CHN", "TWN"):
    _, k, si = eigene_blaetter(s)
    print(s, "Blätter", k, "Systemsätze", len(si))
print("offen je Blatt:", {k: len(v) for k, v in EW["offen_je_blatt"].items()})
