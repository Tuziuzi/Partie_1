#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ZI-2031-01 — Ausgaben nach den taktischen Zügen ab 0430 (Halt laut vault/hpn_gamestate_werte.json → halt):
Protokoll (vault), Verlauf (wertefrei, fortgeschrieben), wertefreier Excon-Stand, Lagebilder und Karten IND/CHN (nur eigene Ortung),
Befehlsformulare Zug 3 (RF-01), Taiwan-Sicht (vault, vollständig mit eigenen Batterien, Flugplätzen, Doktrin, Befehlsstand).

Außerhalb von vault/ steht keine Harpoon-Zahl (Reichweiten, Schadenspunkte, Fahrtgrenzen, Munitionszahlen).

    python3 zug6/zoomin/skripte/zi_ausgaben_taktisch.py      (nach zi_harpoon_taktisch.py)
"""
import copy
import html
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ZI = os.path.abspath(os.path.join(HIER, ".."))
V = os.path.join(ZI, "vault")
REPO = os.path.abspath(os.path.join(ZI, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "werkzeuge"))
import rueckfrage_formular as RF  # noqa: E402

W = json.load(open(os.path.join(V, "hpn_gamestate_werte.json")))
T = W["halt"]["zeit"]
RE = json.load(open(os.path.join(V, f"taktisch_rechnung_bis_{T}.json")))
WP = json.load(open(os.path.join(V, "wuerfe_ZI.json")))
LOGTXT = open(os.path.join(V, f"taktisch_log_bis_{T}.md")).read()
SZ = json.load(open(os.path.join(ZI, "szenario_ZI-2031-01.json")))
DOKTRIN = json.load(open(os.path.join(V, "gg01", "doktrin_seekrieg_vorsichtig_20310300.json")))
PUB = json.load(open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json")))
U = {u["id"]: u for u in W["red"]["units"] + W["blue"]["units"]}
ORTE = {k: (o["x_nm"], o["y_nm"]) for k, o in SZ["karte"]["orte"].items()}
HALT_ZUG = W["halt"]
ZUGN = W["turn_number"]
NEU_AB = 10   # Würfe Nr. ≥ 10 sind die dieses Abschnitts (1–9 bis 0430)


def feld(x, y):
    return f"{int(math.floor((x + 100) / 10)) + 10:02d}{int(math.floor((y + 100) / 10)) + 10:02d}"


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def P(u):
    return (u["position_nmi"]["x"], u["position_nmi"]["y"])


def schwerpunkt(ids):
    p = [P(U[i]) for i in ids]
    return sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)


def uhr(m):
    m = round(m)
    return f"{m // 60:02d}{m % 60:02d}"


def t_min(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[2:])


def gerundet(v):
    return f"rund {int(round(v / 50.0) * 50)} kn" if v else "—"


TREFF = (-45.0, -5.0)
CHN_S = ["CHN-DDG-1", "CHN-DDG-2", "CHN-DDG-3", "CHN-DDG-4", "CHN-FFG-1", "CHN-FFG-2", "CHN-LHD-1", "CHN-LPD-1", "CHN-LST-GRP", "CHN-RORO-GRP"]
IND_S = ["IND-CV-1", "IND-DDG-1", "IND-FFG-1"]
rc, ri = dist(schwerpunkt(CHN_S), TREFF), dist(schwerpunkt(IND_S), TREFF)
ANK_C, ANK_I = uhr(t_min(T) + rc / 18 * 60), uhr(t_min(T) + ri / 21 * 60)
neue_wuerfe = [w for w in WP["wuerfe"] if w["nr"] >= NEU_AB]
n_es = len([w for w in neue_wuerfe if "/ES " in w["zweck"]])
n_son = len([w for w in neue_wuerfe if "/Sonar" in w["zweck"]])
n_es_fehl = len([w for w in neue_wuerfe if "/ES " in w["zweck"] and not w["erfolg"]])
n_son_erf = len([w for w in neue_wuerfe if "/Sonar" in w["zweck"] and w["erfolg"]])

# ================================================================== 1. wertefreier Excon-Stand
pu = {u["id"]: u for u in PUB["red"]["units"] + PUB["blue"]["units"]}
FELDER = ["name", "anzahl", "position_nmi", "feld", "course_deg", "kurs_deg", "speed_kts", "depth", "altitude", "emcon", "radar_on",
          "sonar_mode", "status", "in_der_luft", "ladung", "beleg", "am_ziel", "start", "auftrag", "ziel_nmi"]
for uid, u in U.items():
    if uid in pu:
        for k in FELDER:
            if k in u:
                pu[uid][k] = u[k]
        if uid == "CHN-LST-GRP":
            pu[uid]["notes"] = ("Berichtigt nach Z6-ZI-06: 15 Type 072A/B (Klassenbestand); 8 tragen Indiens 2 000 Mann. Werte: vault/.")
    else:
        blk = "blue" if u["seite"] == "TWN" else "red"
        neu = {k: u[k] for k in ("id", "name", "side", "seite", "type", "anzahl", "gruppe_von", "klasse_real", "beleg", "position_nmi", "feld",
                                  "course_deg", "kurs_deg", "speed_kts", "depth", "altitude", "emcon", "radar_on", "status", "auftrag", "start",
                                  "ziel_nmi", "ladung", "lw01", "unterstellt") if k in u}
        neu["_werte"] = "vault/hpn_gamestate_werte.json"
        PUB[blk]["units"].append(neu)
for blk in ("red", "blue"):
    PUB[blk]["contacts"] = copy.deepcopy(W[blk].get("contacts", []))
    for c in PUB[blk]["contacts"]:
        if c.get("fahrt_kts"):
            c["fahrt_kts"] = int(round(c["fahrt_kts"] / 50.0) * 50)
            c["bericht"] = c["bericht"].replace(f"°, {[x for x in W[blk]['contacts'] if x['kontakt'] == c['kontakt'] and x['seite'] == c['seite']][0]['fahrt_kts']} kn", f"°, rund {c['fahrt_kts']} kn")
PUB["environment"] = W["environment"]
PUB["turn_number"], PUB["game_time"], PUB["turn_type"] = W["turn_number"], W["game_time"], W["turn_type"]
PUB["turn_log"] = W["turn_log"]
PUB["dice_log"] = [{"datei": "vault/wuerfe_ZI.json (gitignoriert)", "anzahl": len(WP["wuerfe"])}]
import re  # noqa: E402
PUB["halt"] = dict(W["halt"])
PUB["halt"]["grund"] = re.sub(r"\(≤ R-27R-Reichweite [0-9.]+ nm\)", "(in Reichweite der eigenen Luft-Luft-Flugkörper)", W["halt"]["grund"])
PUB["stehende_befehle_status"] = {"TWN_luftangriff": W["stehende_befehle_status"]["TWN_luftangriff"]}
PUB["master_plot"]["all_units"] = W["master_plot"]["all_units"]
PUB["_blatt"] = PUB.get("_blatt", "").split(" — Stand nach")[0] + f" — Stand nach Harpoon-Zug {ZUGN} ({T}), wertefrei; Werte und Wurfprotokoll nur in vault/."
json.dump(PUB, open(os.path.join(ZI, "hpn_gamestate_ZI-2031-01.json"), "w"), ensure_ascii=False, indent=1)

# ================================================================== 2. Protokoll (vault)
wz = "\n".join(f"| {w['nr']} | {w['seed']} | {w['zweck']} | {w['wuerfel']} | {w['ergebnis']} | "
               f"{'—' if w.get('erfolg_bei') is None else ('≤' + str(w['erfolg_bei']) + (' → Erfolg' if w.get('erfolg') else ' → kein Erfolg'))} |"
               for w in neue_wuerfe)


def kontaktzeilen(seite):
    blk = "blue" if seite == "TWN" else "red"
    return "\n".join(f"| {c['kontakt']} | {c['gm_ref']} | {c['sensor']} | {c.get('feld') or '—'} | {c['klassifikation']} | {c['track_turns']} | "
                     f"{c['erstkontakt']} | {c['bericht']} |" for c in W[blk]["contacts"] if c["seite"] == seite) or "| — |"


pos_tab = "\n".join(f"| {u['id']} | {u.get('feld')} | {u['position_nmi']['x']:.1f} / {u['position_nmi']['y']:.1f} | "
                    f"{u.get('course_deg', u.get('kurs_deg', '—'))} | {u.get('speed_kts', u.get('v_kts', '—'))} | "
                    f"{u.get('depth') or u.get('altitude') or '—'} | {u.get('emcon', 'Radar an' if u.get('radar_on') else '—')} |"
                    for u in W["red"]["units"] + W["blue"]["units"]
                    if u.get("position_nmi") and (u["type"] not in ("AIR", "HELO", "LAND") or u.get("status") == "IN DER LUFT"))
PROT = f"""# ZI-2031-01 · Gefechtsprotokoll Excon · 0430–{T} (Harpoon-Züge 2–{ZUGN}, Tactical)

**NUR SPIELLEITUNG — enthält Harpoon-Werte (vault/, gitignoriert).** Regelort harpoon5-game-master SKILL.md v2.4 §3.2 (Tactical
Turn: Plot, Bewegung, geplantes Feuer, Ortung, Reaktionsfeuer, Auflösung) + references detection.md §1–§5, §9, movement.md §1, §7,
§9, §11; advanced-air-operations »Fly-Off«; GG-01 regeln.md §7, §15; Journal Z6-ZI-02, Z6-ZI-04, Z6-ZI-06 und Z6-ZI-07 (dieser Abschnitt).
Seeds: Harpoon-Zug n = 20310300+n (Z6-ZI-02), Züge 2–{ZUGN} = 20310302–{20310300 + ZUGN}. Würfe: vault/wuerfe_ZI.json Nr. {NEU_AB}–{WP['wuerfe'][-1]['nr']}
(dieser Abschnitt {len(neue_wuerfe)}: {n_es} ES-Ersterfassung, {n_son} Sonar passiv); Nr. 1–9 aus Zug 1 unverändert gelesen, nichts neu gewürfelt.
Skripte: zug6/zoomin/skripte/zi_harpoon_taktisch.py (Auflösung), zi_ausgaben_taktisch.py (Ausgaben).

**Halt: {T}, Ende der Ortungsphase von Harpoon-Zug {ZUGN}.** Gründe: {W['halt']['grund']}.
Nächster Zug: {W['halt']['naechster_zug']}.

**Lesarten dieses Abschnitts [S] (Journal Z6-ZI-07):**
1. ES-Ersterfassung eines Suchradars mit 1W100 ≤ 90 je Beobachter–Sender–Radar und Zug (detection.md §4 »Search radars: 90% per
   Tactical Turn«); ein erfasster Sender bleibt gehalten, solange er ununterbrochen sendet und in Reichweite und Sichtlinie bleibt
   (kein erneuter Wurf je Zug). Die in Zug 1 (Intermediate, »automatic«) erfassten Paare gelten als gehalten.
2. Luftziele im Bereich eines eingeschalteten Such-/3D-Radars und in Sichtlinie sind erfasst (wie Zug 1); die Combat-System-
   Reaktionstafel gilt erst für die Bekämpfung (combat-surface.md §1 Schritt 3).
3. Kurs und Fahrt eines Radarkontakts erst ab dem Zug nach der Ersterfassung (fire-control: »Contact tracking begins turn AFTER first
   detection«); ortsfest kreisende Luftziele werden als »ortsfest« gemeldet.
4. Flugzeuggruppen: Ort des zuletzt gestarteten Luftfahrzeugs (wie Zug 1); Starts im Fly-off-Takt 30 s.
5. Luftfahrzeuge des Verbündeten erscheinen im Radar des anderen als unidentifizierte Luftkontakte (Lagerteilung keine).
6. Stehender Befehl Taiwans »Luftangriff (mehrere Luftkontakte …) innerhalb 80 nm«: Gruppe 3+ (vergrößerte Signatur) = mehrere
   Luftkontakte; »auf Nordtaiwan oder einen eigenen Verband« = getrackter Kurs weicht ≤ 45° von der Peilung auf einen eigenen
   Verband oder einen Küstenpunkt (Guanyin, Taoyuan, Tamsui, Hafen Taipeh, Keelung) ab, Abstand ≤ 80 nm. Ausführung in der
   Plotphase des Folgezugs (EMCON-Wechsel und Starts sind Plothandlungen).

{LOGTXT}

## Würfe dieses Abschnitts (Nr. {NEU_AB}–{WP['wuerfe'][-1]['nr']})
| Nr | Seed | Zweck | Würfel | Ergebnis | Bewertung |
|---|---|---|---|---|---|
{wz}

## Kontakte je Seite um {T} (Lagerteilung keine)
### China
| Kontakt | wahr | Sensor | Feld | Stufe | Track | erst | Bericht |
|---|---|---|---|---|---|---|---|
{kontaktzeilen('CHN')}

### Indien
| Kontakt | wahr | Sensor | Feld | Stufe | Track | erst | Bericht |
|---|---|---|---|---|---|---|---|
{kontaktzeilen('IND')}

### Taiwan
| Kontakt | wahr | Sensor | Feld | Stufe | Track | erst | Bericht |
|---|---|---|---|---|---|---|---|
{kontaktzeilen('TWN')}

## Master Plot {T}
| Einheit | Feld | x / y nm | Kurs | Fahrt kn | Tiefe/Höhe | EMCON |
|---|---|---|---|---|---|---|
{pos_tab}

## Waffen, Schaden, Verluste
Kein Waffeneinsatz in den Zügen 2–{ZUGN}: Taiwan hält keinen klassifizierten Gegner mit Lösung im Vorrang seiner FEUERREGEL; China
hält keinen als taiwanisches Kriegsschiff oder Kampfflugzeug erkannten Kontakt (Z6-ZI-04 Nr. 11) und keine Einheit des Lagers wurde
angegriffen (Bedingung Z6-ZI-06); Indien nur Selbstverteidigung. Verluste: keine. CHN-Rückzugsauflage v = 0,00. Keine Kernwaffen.

## Offene Tischfragen aus diesem Abschnitt
- RULES-GAP Erfassungsradar Tien Kung III (Chang Shan) — [S] 108 nm, Gen 5, 3D.
- RULES-GAP N-010 Zhuk (MiG-29K) — [S] Ersatz Zhuk-MS (in diesem Abschnitt ohne Wirkung, Radar aus).
- RULES-GAP E-801 Oko (Ka-31) — [S] Ersatz Z-18F radar (SS, 360°).
- RULES-GAP Radar KJ-500 — [S] Ersatz APS-145 (wirkt ab Start 0440).
- Ro-Ro-Fähren [S] (Z6-ZI-06 vorläufig): Zahl {RE['n_roro']}, Werte nur hier.
"""
open(os.path.join(V, f"gefecht_protokoll_bis_{T}.md"), "w").write(PROT)

# ================================================================== 3. Verlauf (wertefrei, fortgeschrieben)
alt = open(os.path.join(ZI, "gefecht_verlauf.md")).read().split("\n## Harpoon-Züge 2")[0].rstrip() + "\n"
alt = alt.replace("`vault/gefecht_protokoll_bis_0430.md` (lokal)", f"`vault/gefecht_protokoll_bis_0430.md` und `vault/gefecht_protokoll_bis_{T}.md` (lokal)")
VERL = alt + f"""
## Harpoon-Züge 2–{ZUGN} · 0430–{T} · Tactical (3-Minuten-Züge)

**Berichtigung des Stands (Z6-ZI-06).** Die 40 Landungsschiffe Type 072 aus Zug 1 überstiegen den Klassenbestand und gelten nicht.
Die Landungsgruppe führt 15 Type 072 (acht davon mit Indiens 2 000 Mann) und {RE['n_roro']} requirierte zivile Ro-Ro-Fähren als langsame,
ungepanzerte Transporter für den Rest der chinesischen Truppe [S]. Die Fähren liefen in Zug 1 passiv mit; an der Ortung änderte das
nichts. Taiwans Küstenbatterien (vier Tien Kung III, vier Hsiung Feng II/III) stehen jetzt als Einheiten im Stand.

**Befehle.** Indien: vier MiG-29K auf Abfangkurs Feld 2220 (Start 0430 im 30-Sekunden-Takt, Radar aus, Führung über das
Schiffsradar), ein Ka-31 kreist 5 nm vor dem Verband mit Radar an, Kalvari deckt die Flanke zur Taiwanseite (fällt bei 21 kn des
Verbands zurück). China: 18 kn zum Treffpunkt; Frühwarner ab 0440; der Luftschlag auf die Flugplätze (Kriterium: zwölf J-16 mit
Anti-Startbahn-Munition, je Militärflugplatz vier) ist frühestens 0500 startbereit. Taiwan: Wartestellungen unter der Küste,
Jagdschirm verlegt nach Nordost (Feld 2522) und Südwest (Feld 2018), Frühwarner E-2K nach Bereitzeit erst 0440.
Doktrinvarianz Taiwans aus dem Startwurf angewandt (vorsichtiger in Tempo und Risiko).

**0433.** Die Flugabwehrbatterie Linkou erfasst die indische Vierergruppe im Steigflug; Chinas Geleit sieht sie ebenfalls, ohne
Kennung. Taiwans Jäger peilen das Radar des indischen Hubschraubers.
**0436.** Taiwan hat Kurs und Fahrt der Gruppe (auf die Küste zu, unter 80 nm): Taiwans stehender Befehl »Luftangriff« ist ausgelöst.
Die indischen MiG-29K peilen das Flugabwehrradar Linkou.
**0436–0439.** Taiwan schaltet zu Beginn des Zuges die Suchradare beider Kidd-Zerstörer und aller Tien-Kung-Batterien ein und
startet die Alarmrotten (vier F-16 aus Hualien, zwei Mirage aus Hsinchu). In der Ortung um 0439 peilen die MiG-29K beide Zerstörer und drei weitere Flugabwehrradare — Typ
erkannt, keine Entfernung. Die MiG-29K stehen rund 17 nm vor der Mirage-Rotte (Feld 2018). Chinas Geleit sieht die beiden
neuen Gruppen über Taiwan, ohne Kennung. Taiwan hat jetzt Kreuzpeilungen auf Chinas Geleit und Indiens Geleitschiffe
(Landungsgruppe, Vikrant und alle U-Boote weiter ungeortet).

**Kampf und Verluste:** keine. Würfe: {len(neue_wuerfe)} ({n_es} ES-Ersterfassungen, davon {n_es_fehl} ohne Erfolg; {n_son} Sonarwürfe
mit 1–2 % Chance, {n_son_erf} Erfolg). China-Rückzugsauflage nicht berührt.

**Halt {T}** — Entscheidungspunkt Indiens: Abfang der MiG-29K (Kontakt in Reichweite der eigenen Luft-Luft-Flugkörper) und Ortung und
Klassifikation taiwanischer Kriegsschiffe (Kidd-Klasse) über ihre Radare.

**Jetzt zu entscheiden.** Indien: Weiterflug, Abdrehen oder Halten der MiG-29K vor einer Luftabwehr, die jetzt sendet; Feuerregel;
Umgang mit den gepeilten Zerstörern; Meldung an China; Kalvari. China: Lage um zwei neue Luftgruppen über Taiwan und eine
unidentifizierte Gruppe aus Süden; Luftschlag (Zahl/Ladung nach Kriterium bestätigen oder ändern); Frühwarner-Station. Taiwan (KI,
Zug 5): nach `vault/twn_sicht_t{T}.json`.
"""
open(os.path.join(ZI, "gefecht_verlauf.md"), "w").write(VERL)

# ================================================================== 4. Karten
src = open(os.path.join(HIER, "zi_karten.py")).read().split("GM_EXTRA = ")[0]
ns = {"__file__": os.path.join(HIER, "zi_karten.py"), "__name__": "zi_karten_lib"}
exec(compile(src, "zi_karten_lib", "exec"), ns)
SEITENSTAND = copy.deepcopy(PUB)
SEITENSTAND["red"]["units"] = [u for u in SEITENSTAND["red"]["units"] if u["id"] != "IND-AMPH-1"]
ns["ST"] = SEITENSTAND
STIL = ns["STIL"]


def kontakt_svg(seite, detail):
    blk = "blue" if seite == "TWN" else "red"
    t = []
    s = 1.3 if detail else 2.4
    fs = 1.5 if detail else 3.6
    for c in W[blk]["contacts"]:
        if c["seite"] != seite:
            continue
        if c.get("position_nmi"):
            x, y = c["position_nmi"]["x"], -c["position_nmi"]["y"]
            t.append(f'<g><path d="M{x} {y - s}l{s} {s}l{-s} {s}l{-s} {-s}z" fill="none" stroke="var(--twn)" stroke-width="1.6" '
                     f'vector-effect="non-scaling-stroke"><title>Kontakt {c["kontakt"]} · {html.escape(c["bericht"])}</title></path>'
                     f'<text x="{x + s * 1.2}" y="{y - s * .6}" style="font-size:{fs}px" class="zl" fill="var(--twn)">{c["kontakt"]}</text></g>')
        elif c.get("sensor") == "ES" and not detail:
            for pl in c["peilungen"]:
                b = U[pl["von"]]
                x0, y0 = P(b)
                r = math.radians(pl["peilung_deg"])
                x1, y1 = x0 + 70 * math.sin(r), y0 + 70 * math.cos(r)
                t.append(f'<line x1="{x0}" y1="{-y0}" x2="{x1:.1f}" y2="{-y1:.1f}" stroke="var(--twn)" stroke-width=".9" stroke-dasharray="1 2" '
                         f'vector-effect="non-scaling-stroke" opacity=".8"><title>{c["kontakt"]} · {html.escape(c["bericht"])}</title></line>'
                         f'<text x="{x1:.1f}" y="{-y1:.1f}" style="font-size:{fs * .8}px" class="zl" fill="var(--twn)">{c["kontakt"]}</text>')
    return "".join(t)


def treffpunkt_svg(detail):
    if detail:
        return ""
    x, y = TREFF
    return (f'<rect x="{x - 5}" y="{-y - 5}" width="10" height="10" fill="none" stroke="var(--ziel)" stroke-width="1.6" stroke-dasharray="3 2" '
            f'vector-effect="non-scaling-stroke"/><text x="{x}" y="{-y + 9}" class="zl" style="font-size:3.4px" fill="var(--ziel)" '
            f'text-anchor="middle">Treffpunkt 1519</text>')


def bezug_name(c):
    b = U.get(c.get("bezug"))
    if not b:
        return "—"
    return b.get("klasse_real") or b["name"].split(" (")[0]


def kontaktbeschreibung(c):
    if c["sensor"] == "Radar":
        teile = [f"Feld {c['feld']}", f"Peilung {c['peilung_deg']:03d}°, {c['entfernung_nmi']:g} nm von {bezug_name(c)}"]
        if c["klassifikation"] == "LUFT":
            teile.append(f"Luft, Höhe {'mittel' if c.get('hoehe') == 'MEDIUM' else 'niedrig'}")
            teile.append(c.get("anzahl_geschaetzt") or "")
        if c.get("kurs_deg") is not None:
            teile.append(f"Kurs {c['kurs_deg']:03d}°, {gerundet(c.get('fahrt_kts'))}")
        elif c.get("ortsfest"):
            teile.append("kreist ortsfest")
        else:
            teile.append("Kurs/Fahrt ab dem nächsten Zug")
        teile.append("Radarsender " + ", ".join(c["emitter"]) + " gepeilt" if c.get("emitter") else "unidentifiziert")
        return " · ".join(x for x in teile if x)
    if c["sensor"] == "ES":
        pl = "; ".join(f"{p['peilung_deg']:03d}° von {html.escape((U[p['von']].get('klasse_real') or U[p['von']]['name']).split(' (')[0])} (Feld {feld(*P(U[p['von']]))})"
                       for p in c["peilungen"])
        return f"Radarsender {', '.join(c['emitter'])} · Peilung {pl} · " + (
            f"Kreuzpeilung Feld {c['feld']}" if c.get("kreuzpeilung") else "keine Entfernung (nur eine Peilrichtung)")
    return c["bericht"]


def karte_seite(seite, titel, leiste, unter):
    gesamt = ns["svg_karte"](seite, -100, 100, -100, 100, 10, 4.2, f"Lagekarte Taiwanstraße {T}")
    detail = ns["svg_karte"](seite, -20, 70, -25, 32, 5, 1.9, f"Ausschnitt TW-N {T}", detail=True)
    gesamt = gesamt.replace("</svg>", treffpunkt_svg(False) + kontakt_svg(seite, False) + "</svg>")
    detail = detail.replace("</svg>", kontakt_svg(seite, True) + "</svg>")
    kz = "".join(f'<tr><td>{c["kontakt"]}</td><td>{c["erstkontakt"]}</td><td>{html.escape(kontaktbeschreibung(c))}</td></tr>'
                 for c in W["red"]["contacts"] if c["seite"] == seite)
    leg = ns["legende"](seite).replace("</div>", '<span>◇ Kontakt (eigene Ortung) · ··· Peilung ohne Entfernung</span></div>')
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titel)}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste">{leiste}</div>
<div><h1>{html.escape(titel)}</h1><p class="hinweis" style="margin:.3rem 0 0">{unter}</p></div>
<section><h2>Taiwanstraße · {T} · Felder 10 × 10 nm</h2><div class="karte">{gesamt}</div>{leg}
<p class="hinweis">Eigene Einheiten und eigene Ortung. Punktlinie: Peilung eines Radarsenders vom peilenden Luftfahrzeug, Entfernung unbekannt. Raster Feld dddd = Spalte + Zeile, SW 1010.</p></section>
<section><h2>Ausschnitt TW-N · Raster 5 nm</h2><div class="karte">{detail}</div></section>
<section class="karte-box"><h2>Kontakte {T}</h2><div class="tab"><table><tr><th>Nr.</th><th>seit</th><th>Ortung</th></tr>{kz}</table></div></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · Stand {T} nach Harpoon-Zug {ZUGN} · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_taktisch.py</p>
</div></body></html>"""


for seite, spieler, staat in (("IND", "Jakob", "Indien"), ("CHN", "Andi", "China")):
    open(os.path.join(ZI, f"karte_{seite}_t{T}.html"), "w").write(karte_seite(
        seite, f"Lagekarte ZI-2031-01 · {staat} · {T}", f'<span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>{T}</span>',
        "Eigene Kräfte und eigene Ortung. Der Verbündete erscheint nicht (kein gemeinsamer Datenlink, keine Meldung eingegangen); "
        "seine Luftfahrzeuge sehen Sie nur als unidentifizierte Radarkontakte."))

# ================================================================== 5. Lagebilder


def eigene(seite):
    zeilen = []
    for u in W["red"]["units"]:
        if u["seite"] != seite or u["id"] == "IND-AMPH-1":
            continue
        if u["type"] in ("AIR", "HELO") and u.get("gruppe_von"):
            name = u["name"]
        else:
            name = (u.get("klasse_real") or u["name"]) + (f" × {u['anzahl']}" if u.get("anzahl") and u["type"] in ("LST", "AK", "AIR", "HELO") else "")
        kf = ""
        k_ = u.get("course_deg") if u.get("course_deg") is not None else u.get("kurs_deg")
        if u["type"] in ("AIR", "HELO") and u.get("status") == "IN DER LUFT":
            kf = f"{k_:03d}° · " + ("am Ziel, kreisend" if u.get("am_ziel") else "im Anflug") if k_ is not None else ""
        elif k_ is not None and u.get("speed_kts"):
            kf = f"{k_:03d}° / {u['speed_kts']} kn"
        tiefe = f" · {u['depth'].lower()}" if u.get("depth") not in (None, "SURFACE") else ""
        hoehe = f" · {'mittlere Höhe' if u.get('altitude') == 'MEDIUM' else 'niedrig'}" if u.get("status") == "IN DER LUFT" else ""
        sender = " · Radar an" if u.get("radar_on") else (" · passiv" if u.get("emcon") or u.get("status") == "IN DER LUFT" else "")
        zustand = u.get("status", "OK")
        zustand = "unbeschädigt" if zustand == "OK" else zustand
        zeilen.append(f"<tr><td>{html.escape(name)}</td><td class='z'>Feld {u.get('feld') or feld(*P(u))}</td><td>{html.escape((kf + tiefe + hoehe).strip(' ·'))}"
                      f"{sender}</td><td>{html.escape(zustand)}</td></tr>")
    return "<div class='tab'><table><tr><th>Einheit</th><th>Ort</th><th>Kurs · Lage · Sender</th><th>Zustand</th></tr>" + "".join(zeilen) + "</table></div>"


def kontakte(seite):
    return "<ul>" + "".join(f"<li><b>{c['kontakt']}</b> (seit {c['erstkontakt']}) · {html.escape(kontaktbeschreibung(c))}</li>"
                            for c in W["red"]["contacts"] if c["seite"] == seite) + "</ul>"


mig = U["IND-AIR-MIG29K-ABF"]
kont_ind = {c["gm_ref"]: c for c in W["red"]["contacts"] if c["seite"] == "IND"}
d_m2k = dist(P(mig), P(U["TWN-AIR-M2K-CAP"]))
d_cap2 = dist(P(mig), P(U["TWN-AIR-F16-CAP2"]))
d_alarm_m = dist(P(mig), P(U["TWN-AIR-M2K-ALARM"]))
IND_LI = (f"<li>04:30–04:31: vier MiG-29K (leichte Luft-Luft-Ladung) starteten von der Vikrant auf Abfangkurs Feld 2220, Radar aus, geführt "
          f"über das Radar der Visakhapatnam. Stand {T}: Feld {mig['feld']}, Kurs {mig['kurs_deg']:03d}°, mittlere Höhe.</li>"
          f"<li>04:32: ein Ka-31 startete und kreist 5 nm vor dem Verband, Radar an (Aufklärung). Die MH-60R und der zweite Ka-31 sind an Deck.</li>"
          "<li>Kalvari: läuft wie befohlen zur Flanke Richtung Taiwan, aber leise (höchstens 8 kn); bei 21 kn des Verbands fällt sie "
          "zurück und deckt den Verband nicht mehr. Bitte Fahrt oder Auftrag des Boots neu bestimmen.</li>"
          f"<li>Verband 21 kn, Kurs 035° zum Treffpunkt Feld 1519 (Ankunft bei gleicher Fahrt etwa {ANK_I}).</li>"
          f"<li><b>Abfang:</b> Kontakt #{kont_ind['TWN-AIR-M2K-CAP']['kontakt'][1:]} (Rotte, Feld 2018, kreist) liegt {d_m2k:.1f} nm vor Ihren MiG-29K, "
          f"Kontakt #{kont_ind['TWN-AIR-M2K-ALARM']['kontakt'][1:]} (neu, Feld 2119) {d_alarm_m:.1f} nm, Kontakt #{kont_ind['TWN-AIR-F16-CAP2']['kontakt'][1:]} "
          f"(Feld 2220, Ihr Abfangziel) {d_cap2:.1f} nm — Ihre MiG-29K sind in Reichweite ihrer Luft-Luft-Flugkörper. Keiner der Kontakte "
          "ist identifiziert, keiner hat Sie angegriffen.</li>"
          "<li><b>Taiwans Luftabwehr sendet:</b> Die Warnempfänger der MiG-29K peilen seit 04:36 ein Erfassungsradar des "
          "Flugabwehrsystems Tien Kung III (Richtung Linkou) und seit 04:39 drei weitere dieser Radare (Richtungen Taipeh, Keelung, "
          "Taoyuan). Aus Richtung Hualien steigt eine neue Gruppe von drei oder mehr Flugzeugen auf (#4).</li>"
          "<li><b>Taiwanische Kriegsschiffe:</b> seit 04:39 peilen die MiG-29K zwei Schiffe, deren Luftraumradare SPS-48E und SPS-49 "
          "nur die Zerstörer der Kee-Lung-Klasse (ex-US Kidd) der taiwanischen Marine führen — zwei Kee-Lung-Zerstörer, Richtung 072° "
          "und 075° von Feld 1818, Entfernung unbekannt (eine Peilbasis).</li>")
IND_DRAN = ("<ul><li>Abfang: Weiterflug nach Feld 2220 (über die Küste in den Bereich der sendenden Flugabwehr), Halten auf Abstand, "
            "Begleiten/Identifizieren oder Abdrehen? Radar der MiG-29K an oder aus?</li>"
            "<li>Feuerregel: bleibt es bei »nur Selbstverteidigung«, auch gegenüber den nun klassifizierten Zerstörern?</li>"
            "<li>Meldung an China (kein gemeinsamer Datenlink): was soll China von Ihnen erfahren?</li>"
            "<li>Kalvari: Fahrt/Auftrag; Ka-31: Station und Radar.</li></ul>")
kont_chn = {c["gm_ref"]: c for c in W["red"]["contacts"] if c["seite"] == "CHN"}
CHN_LI = (f"<li><b>Berichtigung des Transportraums (Spielleitung, Z6-ZI-06):</b> Statt der in Zug 1 angesetzten 40 Type 072 führt Ihre "
          f"Landungsgruppe 15 Type 072A/B (der heutige Klassenbestand; acht davon tragen Indiens 2 000 Mann) und {RE['n_roro']} requirierte zivile "
          "Ro-Ro-Fähren für den Rest Ihrer Truppe — langsam und ungepanzert, ohne eigene Waffen, Radar aus. Sie liefen seit 04:00 mit; "
          "an der Ortung ändert das nichts. Vorläufig, vom Tisch änderbar.</li>"
          f"<li>Verband 18 kn zum Treffpunkt Feld 1519 (Ankunft bei gleicher Fahrt etwa {ANK_C}). U-Boote weiter leise Richtung Nordtaiwan; "
          "kein Schiff geortet.</li>"
          "<li>Luft: Ihr Befehl nennt keine Zahl. Die Spielleitung setzt nach festem Kriterium (das eigens für Startbahnen vorhandene "
          "Mittel, je Militärflugplatz mit Jägern eine Viererrotte): <b>zwölf J-16 mit Anti-Startbahn-Munition GB-6</b> gegen Hsinchu, "
          "Hualien und Taichung, ohne Begleitschutz; startbereit frühestens 05:00. Bitte bestätigen oder ändern.</li>"
          "<li>Frühwarner KJ-500 startet 04:40 aus Fuzhou, Radar an, Station Feld 1423 (hinter Ihrem Verband; Kriterium der Spielleitung).</li>"
          f"<li>Ortung: Kontakt #{kont_chn['IND-AIR-MIG29K-ABF']['kontakt'][1:]} — eine Gruppe von drei oder mehr Flugzeugen, seit 04:33 im "
          "Radar, südöstlich Ihres Verbands auf Kurs 067° zur Küste bei Guanyin; #"
          f"{kont_chn['IND-AEW-KA31-1']['kontakt'][1:]} — ein langsames, niedriges Luftziel im Süden. Beide unidentifiziert. Seit 04:39 zwei "
          f"neue Gruppen über Taiwan: #{kont_chn['TWN-AIR-F16-ALARM']['kontakt'][1:]} (drei oder mehr, steigt bei Hualien auf) und "
          f"#{kont_chn['TWN-AIR-M2K-ALARM']['kontakt'][1:]} (Feld 2119, bei Hsinchu). Die drei Kontakte von 04:30 kreisen jetzt in Feld 2522, "
          "2220 und 2018.</li>")
CHN_DRAN = ("<ul><li>Keiner der Kontakte ist erkannt; Ihre Feuerregel greift nicht. Sollen Luftkontakte über Taiwan anders behandelt "
            "werden?</li><li>Luftschlag: Zahl, Ladung, Ziele und Begleitschutz bestätigen oder ändern (Start frühestens 05:00).</li>"
            "<li>Frühwarner-Station; Meldung an Indien.</li></ul>")


def lagebild(seite, spieler, staat, partner_name, formular, extra_li, dran):
    anz = len([c for c in W["red"]["contacts"] if c["seite"] == seite])
    feuer = ("Ihre Feuerregel: »Feuer frei auf erkannte Kriegsschiffe und Kampfflugzeuge Taiwans«. Kein Kontakt ist erkannt — Ihr "
             "Verband schoss nicht." if seite == "CHN" else
             "Ihre Feuerregel: »nur Selbstverteidigung«. Kein Kontakt griff an — Ihre Einheiten schossen nicht.")
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lagebild {staat} {T}</title>{STIL}</head><body><div class="rahmen">
<div class="leiste"><span><b>Vertraulich</b></span><span>Nur {spieler} · {staat}</span><span>ZI-2031-01 · {T}</span></div>
<div><h1>Lagebild {staat} · {uhr(t_min(T))[:2]}:{T[2:]}</h1><p class="hinweis" style="margin:.3rem 0 0">15.04.2031, Nacht (Dämmerung ab 04:42, Sonnenaufgang 05:32).
Seegang 3. 3-Minuten-Züge seit 04:30; {'das Gefecht hält an <b>Ihrem Entscheidungspunkt</b>' if seite == 'IND' else 'das Gefecht hält für neue Befehle'} um {T[:2]}:{T[2:]}.</p></div>
<section class="karte-box"><h2>Was geschah 04:30–{T[:2]}:{T[2:]}</h2><ul>
{extra_li}
<li>Keine Schäden, keine Verluste, keine Munition verbraucht.</li></ul></section>
<section class="karte-box"><h2>Ortung · {anz} Kontakt{'e' if anz != 1 else ''}</h2>{kontakte(seite)}
<p class="hinweis">{feuer}</p>
<p class="hinweis">Nur Ihre eigene Ortung. Was {partner_name} sieht, wissen Sie nur, wenn es Ihnen gemeldet wird (kein gemeinsamer Datenlink; bisher keine Meldung).</p></section>
<section class="karte-box"><h2>Was Sie jetzt entscheiden</h2>{dran}</section>
<section class="karte-box"><h2>Eigene Kräfte</h2>{eigene(seite)}
<p class="hinweis">Munition: voll, kein Verbrauch. Bestände und Ladungen in Ihrem lokalen Werteblatt <b>lagebild_{seite}_werte.html</b>.</p></section>
<section class="karte-box"><h2>Ihre Befehle ab {T[:2]}:{T[2:]}</h2>
<p><a href="../rueckfragen/{formular}.html">{formular}.html</a> · Karte: <a href="karte_{seite}_t{T}.html">karte_{seite}_t{T}.html</a></p>
<p class="hinweis">Bis Ihr Block eintrifft, gelten Ihre bisherigen Befehle weiter. Als Wunsch schreiben; das Ergebnis würfelt die Regel.</p></section>
<p class="hinweis">SCHWARZE SEE · ZI-2031-01 · erzeugt mit zug6/zoomin/skripte/zi_ausgaben_taktisch.py</p>
</div></body></html>"""


FORM_C = "Befehle_ZI_2031_01_Z3_ANDI_CHINA"
FORM_I = "Befehle_ZI_2031_01_Z3_JAKOB_INDIEN"
open(os.path.join(ZI, f"lagebild_CHN_t{T}.html"), "w").write(lagebild("CHN", "Andi", "China", "Indien", FORM_C, CHN_LI, CHN_DRAN))
open(os.path.join(ZI, f"lagebild_IND_t{T}.html"), "w").write(lagebild("IND", "Jakob", "Indien", "China", FORM_I, IND_LI, IND_DRAN))

# ================================================================== 6. Formulare Zug 3 (RF-01)
FEUER_I = ["Feuerregel unverändert (nur Selbstverteidigung)", "Feuer frei auf erkannte taiwanische Kampfflugzeuge",
           "Feuer frei auf erkannte taiwanische Kriegsschiffe und Kampfflugzeuge", "Feuer nur auf Befehl"]
FEUER_C = ["Feuerregel unverändert (erkannte Kriegsschiffe und Kampfflugzeuge Taiwans)", "nur Selbstverteidigung", "Feuer nur auf Befehl",
           "Feuer frei auf alle Luftkontakte im Raum TW-N, die nicht als eigen oder verbündet erkannt sind"]
EMCON = ["unverändert (Geleit aktiv, Hauptschiff passiv)", "Radar AUS – nur passiv (schweigen)", "Radar AN – alle Schiffe aktiv"]
GEM = [f"Stand {T[:2]}:{T[2:]}. Taktische Züge zu 3 Minuten; Ihre Befehle gelten als stehende Befehle, bis Sie neue schicken.",
       "Ohne Zahl oder Ladung wählt die Spielleitung nach festem Kriterium und schreibt es ins Journal.",
       "Indien und China kämpfen in einem Lager; Beschuss untereinander ist ausgeschlossen. Keine Kernwaffen."]
IND_F = {
    "datei": FORM_I, "titel": f"Gefecht Taiwanstraße · Befehle ab {T[:2]}:{T[2:]}", "fraktion": "IND", "staat": "indien", "spieler": "Jakob",
    "zug": 6, "leiste": ["Vertraulich", "Nur Jakob · Indien", f"Zoom-in ZI-2031-01 · Harpoon-Zug {ZUGN + 1} ff."],
    "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl. Was dabei herauskommt, würfelt die Regel. Leere Felder "
             "heißen: die bisherigen Befehle gelten weiter.",
    "abschnitte": [
        {"kopf": "1 · Abfang der MiG-29K", "fragen": [
            {"frage": f"Ihre vier MiG-29K stehen in Feld {mig['feld']}, in Reichweite ihrer Luft-Luft-Flugkörper zu zwei unidentifizierten "
                      "Kontakten (Rotte in Feld 2018, neue Rotte in Feld 2119); Ihr Abfangziel in Feld 2220 liegt dahinter über der Küste. "
                      "Vier Flugabwehrradare Tien Kung III senden. Was sollen die MiG-29K tun?", "felder": [
                {"id": "ind_z3_mig", "typ": "auswahl", "label": "Auftrag der vier MiG-29K",
                 "optionen": ["weiter wie befohlen nach Feld 2220", "auf Abstand halten und Kontakte begleiten", "abdrehen und zum Verband zurück",
                              "anderer Auftrag (Textfeld)"]},
                {"id": "ind_z3_mig_text", "typ": "langtext", "label": "Einzelheiten (Feld, Höhe, Radar an/aus, Abstand) — optional",
                 "platzhalter": "»Ich möchte, dass die MiG-29K mit Radar an in Feld … kreisen und …«"},
                {"id": "ind_z3_feuerregel", "typ": "auswahl", "label": "Feuerregel ab jetzt", "optionen": FEUER_I}]}]},
        {"kopf": "2 · Die taiwanischen Zerstörer", "fragen": [
            {"frage": "Zwei Zerstörer der Kee-Lung-Klasse sind über ihre Radare gepeilt (nur Richtung, keine Entfernung). Was wollen Sie?",
             "felder": [{"id": "ind_z3_zerstoerer", "typ": "langtext", "label": "Umgang mit den Zerstörern (optional)",
                         "platzhalter": "»Ich möchte die Zerstörer weiter peilen lassen und …«"}]}]},
        {"kopf": "3 · Verband, U-Boot, Hubschrauber", "fragen": [
            {"frage": "Verband 21 kn zum Treffpunkt. Die Kalvari fällt leise (8 kn) zurück. Ka-31 kreist 5 nm voraus mit Radar an.", "felder": [
                {"id": "ind_z3_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld (optional)", "platzhalter": "»Weiter mit 21 kn …«"},
                {"id": "ind_z3_emcon", "typ": "auswahl", "label": "Radar der Schiffe (EMCON)", "optionen": EMCON},
                {"id": "ind_z3_uboot", "typ": "langtext", "label": "Kalvari (optional)", "platzhalter": "»Die Kalvari soll mit … kn …«"},
                {"id": "ind_z3_luft", "typ": "langtext", "label": "Weitere Starts, Ka-31, MH-60R (optional)",
                 "platzhalter": "»Ich möchte 4 weitere MiG-29K mit Ladung L… als Luftschirm über dem Verband …«"}]}]},
        {"kopf": "4 · Verbündeter", "fragen": [
            {"frage": "Kein gemeinsamer Datenlink. Was Sie China melden, gibt die Spielleitung als Ihre Meldung weiter — zugeschrieben.", "felder": [
                {"id": "ind_z3_meldung", "typ": "langtext", "label": "Meldung an China (optional)", "platzhalter": "»Wir melden: …«"}]}]},
    ],
    "kenntnis": GEM,
    "fuss": f"SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehle ab Harpoon-Zug {ZUGN + 1} · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
}
CHN_F = {
    "datei": FORM_C, "titel": f"Gefecht Taiwanstraße · Befehle ab {T[:2]}:{T[2:]}", "fraktion": "CHN", "staat": "china", "spieler": "Andi",
    "zug": 6, "leiste": ["Vertraulich", "Nur Andi · China", f"Zoom-in ZI-2031-01 · Harpoon-Zug {ZUGN + 1} ff."],
    "unter": "Schreiben Sie, was Ihr Verband tun soll — als Wunsch oder Befehl. Was dabei herauskommt, würfelt die Regel. Leere Felder "
             "heißen: die bisherigen Befehle gelten weiter.",
    "abschnitte": [
        {"kopf": "1 · Luftlage", "fragen": [
            {"frage": "Sieben Luftkontakte, keiner erkannt: drei kreisen über Taiwans Nordwestküste, zwei neue Gruppen steigen über Taiwan "
                      "auf, eine Gruppe aus Süden fliegt auf Guanyin zu, ein langsames Luftziel im Süden. Wie soll Ihr Verband sie behandeln?",
             "felder": [{"id": "chn_z3_feuerregel", "typ": "auswahl", "label": "Feuerregel ab jetzt", "optionen": FEUER_C},
                        {"id": "chn_z3_kontakte", "typ": "langtext", "label": "Verhalten gegenüber den Kontakten (optional)",
                         "platzhalter": "»Ich möchte …«"}]}]},
        {"kopf": "2 · Luftschlag auf die Flugplätze", "fragen": [
            {"frage": "Kriterium der Spielleitung, weil Ihr Befehl keine Zahl nennt: zwölf J-16 mit Anti-Startbahn-Munition GB-6, je vier "
                      "gegen Hsinchu, Hualien und Taichung, ohne Begleitschutz; startbereit frühestens 05:00.", "felder": [
                {"id": "chn_z3_schlag", "typ": "auswahl", "label": "Luftschlag",
                 "optionen": ["wie von der Spielleitung angesetzt", "mit Änderungen (Textfeld)", "zurückstellen"]},
                {"id": "chn_z3_schlag_text", "typ": "langtext", "label": "Änderungen: Zahl, Ladung (L-Nummer), Ziele, Begleitschutz (optional)",
                 "platzhalter": "»Ich möchte zusätzlich 8 J-10C mit Ladung L3 als Begleitschutz …«"}]}]},
        {"kopf": "3 · Verband, U-Boote, Frühwarner", "fragen": [
            {"frage": f"Verband 18 kn zum Treffpunkt (Ankunft etwa {ANK_C}); KJ-500 startet 04:40, Station Feld 1423.", "felder": [
                {"id": "chn_z3_kurs", "typ": "langtext", "label": "Kurs, Fahrt, Ziel-Feld (optional)", "platzhalter": "»Weiter mit 18 kn …«"},
                {"id": "chn_z3_emcon", "typ": "auswahl", "label": "Radar (EMCON)", "optionen": EMCON},
                {"id": "chn_z3_uboot", "typ": "langtext", "label": "U-Boote (optional)", "platzhalter": "»Die U-Boote sollen …«"},
                {"id": "chn_z3_fruehwarnung", "typ": "langtext", "label": "Frühwarner und weitere Starts (optional)",
                 "platzhalter": "»Der KJ-500 soll über Feld … kreisen …«"}]}]},
        {"kopf": "4 · Verbündeter und Angriff", "fragen": [
            {"frage": "Kein gemeinsamer Datenlink. Was Sie Indien melden, gibt die Spielleitung als Ihre Meldung weiter — zugeschrieben.",
             "felder": [{"id": "chn_z3_meldung", "typ": "langtext", "label": "Meldung an Indien (optional)", "platzhalter": "»Wir melden: …«"},
                        {"id": "chn_z3_angriff", "typ": "langtext", "label": "Bedingung oder Zeitpunkt für den Angriff Richtung Hafen Taipeh (optional)",
                         "platzhalter": "»Ich möchte den Angriff beginnen, sobald …«"}]}]},
    ],
    "kenntnis": GEM + ["Auflage: Rückzug ab 30 % Verlust (nach Gewicht der Einheiten). Stand: kein Verlust.",
                       "Transportraum berichtigt (Z6-ZI-06): 15 Type 072 und zivile Ro-Ro-Fähren, vorläufig."],
    "fuss": f"SCHWARZE SEE · Zoom-in ZI-2031-01 · Befehle ab Harpoon-Zug {ZUGN + 1} · Formular RF-01 · Antwort läuft durch den Befehlsprüfer.",
}
for b in (IND_F, CHN_F):
    print("Formular:", RF.schreibe(b, os.path.join(REPO, "zug6", "rueckfragen", b["datei"] + ".html")))

# ================================================================== 7. Taiwan-Sicht (vault; vollständig für Taiwan, nichts Fremdes außer eigener Ortung)
eigene_tw = []
for u in W["blue"]["units"]:
    x = copy.deepcopy(u)
    for k in ("ziel_folgt", "_ziel_jetzt", "radare_nur", "im_takt", "start_s"):
        x.pop(k, None)
    eigene_tw.append(x)
flugplaetze = []
for ort, wer in (("HUALIEN", ["TWN-AIR-F16B70", "TWN-AEW-E2K"]), ("HSINCHU", ["TWN-AIR-M2000"]), ("TAICHUNG", ["TWN-AIR-FCK1"]),
                 ("TAOYUAN", ["TWN-HEL-AH64"])):
    flugplaetze.append({"ort": SZ["karte"]["orte"][ort]["name"], "feld": SZ["karte"]["orte"][ort]["feld"],
                        "position_nmi": {"x": ORTE[ort][0], "y": ORTE[ort][1]}, "zustand": "unbeschädigt, höchste Bereitschaft",
                        "stationiert": [{"einheit": w, "klasse": U[w]["klasse_real"], "bestand": U[w].get("anzahl"),
                                         "status": U[w].get("status")} for w in wer]})
kontakte_tw = []
for c in W["blue"]["contacts"]:
    k = {kk: vv for kk, vv in c.items() if kk not in ("gm_ref", "seite", "erfasst_von")}
    kontakte_tw.append(k)
starts = {s["fid"]: s for s in RE["starts"]}


def startstatus(fid):
    s = starts.get(fid)
    if not s:
        return "nicht geplant"
    return ("in der Luft seit " + uhr(s["start_s"] / 60)) if s["erledigt"] else ("Start " + uhr(s["start_s"] / 60) + " (Bereitzeit)")


befehlsstand = [
    {"befehl": 1, "einheit": "TWN-AEW-E2K", "stand": "NOCH AM BODEN Hualien. »Sofortstart« kann die Bereitzeit nicht unterschreiten "
     "(Alarm seit 0400, Medium 40 min): " + startstatus("TWN-AEW-E2K-1") + "; danach Steigflug, Radar an, Orbit Feld 2520."},
    {"befehl": 2, "einheit": "TWN-AIR-F16B70", "stand": "(c) Begleitschutz 2: " + startstatus("TWN-AIR-F16-ESK") + ". (b) Alarmrotte 4: "
     + startstatus("TWN-AIR-F16-ALARM") + " (stehender Befehl Luftangriff) → Feld 2220. (d) 8 Seeziel-Alarm am Boden. (e) 2 MS-110 Start 0442 befohlen."},
    {"befehl": 3, "einheit": "TWN-AIR-F16-CAP1", "stand": "Feld 2522 erreicht, kreist, Radar aus, ESM an."},
    {"befehl": 4, "einheit": "TWN-AIR-M2K-CAP", "stand": "Feld 2018 erreicht, kreist, Radar aus, ESM an. Mirage-Alarmrotte 2: "
     + startstatus("TWN-AIR-M2K-ALARM") + " → Feld 2119."},
    {"befehl": 5, "einheit": "TWN-AIR-F16-CAP2", "stand": "hält Feld 2220, Radar aus, ESM an."},
    {"befehl": 6, "einheit": "TWN-DDG-1/2", "stand": "Wartestellung Feld 2621; Suchradare SPS-49, SPS-48E, SPS-55 AN seit 0436 (stehender Befehl Luftangriff)."},
    {"befehl": 7, "einheit": "TWN-FFG-1/2", "stand": "Wartestellung vor Tamsui, passiv."},
    {"befehl": 8, "einheit": "TWN-FF-1/2", "stand": "Wartestellung vor Guanyin, passiv."},
    {"befehl": 9, "einheit": "TWN-SS-1", "stand": "Lauerstellung, Kurs 000, 4 kn, passiv; keine Sonarortung."},
    {"befehl": 10, "einheit": "TWN-SS-2", "stand": "Lauerstellung Feld 2422, passiv; keine Sonarortung."},
    {"befehl": 11, "einheit": "TWN-BDE-1 / Batterien", "stand": "alle vier Tien-Kung-III-Batterien Radar AN seit 0436 (stehender Befehl); "
     "Hsiung-Feng-Batterien dunkel, feuerbereit über Datenlink."},
    {"befehl": 12, "einheit": "Seezielschlag", "stand": "nicht ausgelöst: kein Kontakt als Landungsverband klassifiziert (Auslöser A); "
     "kein klassifiziertes Kampfschiff mit Lösung Good unter 25 nm vor der Küste (Auslöser B)."},
    {"befehl": 13, "einheit": "F-CK-1, AH-64E, Flugplätze", "stand": "unverändert am Boden, Bereitschaft wie befohlen."},
    {"befehl": "stehend", "einheit": "Luftangriff", "stand": "AUSGELÖST 0436 (Ortung 0436: Gruppe 3+ Kurs 067° auf die Küste, unter 80 nm), "
     "ausgeführt in der Plotphase 0436."},
]
SICHT = {
    "gegenwerk": {"art": "sicht", "modul": "GG-01", "fassung": "1.5", "spiel": "harpoon", "seite": "TWN", "zug": ZUGN + 1, "lager": "TAIWAN",
                  "verbuendete": [], "gegner": ["CHN", "IND"],
                  "hinweis": "Seitensicht: nur, was Taiwan weiß (references/regeln.md §4, §14). Fremde Einheiten erscheinen nur als eigene "
                             "Kontakte; Excon-Protokoll und Würfe getrennt in vault/."},
    "lage": {
        "scenario": "ZI-2031-01 Taiwanstraße", "turn_type": "TACTICAL (3-min-Züge seit 0430)", "turn_number": ZUGN, "game_time": T,
        "naechster_zug": f"Harpoon-Zug {ZUGN + 1} ({T}–{uhr(t_min(T) + 3)})",
        "environment": W["environment"],
        "doktrin": {"profil": "seekrieg_vorsichtig", "gewuerfelt": "GG-01 §7, Partieseed 20310300 (Excon beim Start)",
                    "werte": DOKTRIN["werte"],
                    "varianz": [{"feld": v["feld"], "basis": v["basis"], "wert": v["wert"], "versatz": v["versatz"]} for v in DOKTRIN["varianz"]],
                    "hinweis": "Diese Werte gelten, nicht die Grundwerte (Zug 2 wurde auf Grundwerte geschrieben; der Excon wandte die "
                               "gewürfelten Werte an)."},
        "eigene_seite": {"units": eigene_tw, "kuestenbatterien": [u["id"] for u in eigene_tw if u["type"].startswith("LAND-")],
                         "flugplaetze": flugplaetze},
        "befehlsstand": befehlsstand,
        "kontakte": kontakte_tw,
        "marker": {"missiles_in_flight": [], "torpedoes_in_flight": [], "chaff_clouds": [], "minefields": [], "sonobuoy_fields": []},
        "verluste": {"eigene": "keine", "gegner_bekannt": "keine"},
        "ziele": [z for z in W["ziele"] if "TWN" in z.get("bekannt_fuer", [])],
        "karte": {"quelle": "karte_ka01/seekarte_ZI-2031-01.json"},
        "anforderungen_zulassung": {"zugelassen": False},
    },
}
txt = json.dumps(SICHT, ensure_ascii=False, indent=1)
FREMD = [u["id"] for u in W["red"]["units"]]
lecks = [f for f in FREMD if f in txt]
assert not lecks, f"Isolationsbruch: {lecks}"
for wort in ("Ro-Ro", "RORO", "Type 075", "Type 071", "Type 072", "Vikrant", "Kalvari", "MiG", "Ka-31", "Type 039", "Type 093", "KJ-500"):
    assert wort not in txt, f"Isolationsbruch: {wort}"
open(os.path.join(V, f"twn_sicht_t{T}.json"), "w").write(txt)
print("geschrieben:", T, ANK_C, ANK_I, "Würfe neu", len(neue_wuerfe))
