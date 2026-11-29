# Zoom-in ZI-2031-01 — Stand nach Tischentscheidung Z6-ZI-01

Gefecht Taiwanstraße (Harpoon 5), danach Landung Nordtaiwan. Aufbau t0, **kein Wurf**.

## Fassungen

| Datei | Stand |
|---|---|
| `zug6/rueckfragen/Befehle_ZI_2031_01_Z1v2_JAKOB_INDIEN.html` | **gilt** — Befehle Zug 1, Klassen nach Z6-ZI-01 |
| `zug6/rueckfragen/Befehle_ZI_2031_01_Z1v2_ANDI_CHINA.html` | **gilt** — dto. |
| `zug6/rueckfragen/Befehle_ZI_2031_01_Z1_*.html` | **überholt** (Klassenvorschlag vor Z6-ZI-01, u. a. 3× Type 039B, 12 J-20A, 24 GJ-2, F-16V, Rafale-Wahl). Bleiben liegen; Antworten darauf nicht annehmen, sondern auf Z1v2 verweisen. |

Szenario, Excon-Stand, Karten (`karte_gm/IND/CHN.html`), Lagebilder t0, `gg01/` und `ki_twn_briefing.json` sind auf die
Klassenliste von Z6-ZI-01 neu erzeugt.

## Werte: nur unter `vault/` (gitignoriert)

Harpoon-Zahlenwerte stammen aus gekauften Büchern. Außerhalb von `vault/` stehen nur Klassen, Stückzahlen, Positionen
und Verweise. `vault/` enthält (lokal, nicht im Repo):

- `zi_2031_01_stats.md` — Werteblock aus der harpoon-vault (Quelle; Indien HAUSWERTE nach Z6-ZI-01 Nr. 3)
- `einheiten_werte.json` — Blätter und Systemsätze strukturiert, Zuordnung Einheit → Blatt, offene Verweise
- `hpn_gamestate_werte.json` — Excon-Stand **mit** Werten (der spielbare Stand, nur Spielleitung)
- `lagebild_IND_werte.html`, `lagebild_CHN_werte.html` — Werteblätter der eigenen Einheiten, lokal an den Spieler
- `ki_twn_briefing_werte.json`, `gg01/zug_1_TWN_sicht.json` — Werte der eigenen Einheiten Taiwans für das KI-Paket

## Neu erzeugen (Reihenfolge)

```bash
python3 zug6/zoomin/skripte/zi_aufbau.py            # Szenario, Excon-Stand ohne Werte
python3 zug6/zoomin/skripte/zi_karten.py            # Karten GM/IND/CHN
python3 zug6/zoomin/skripte/zi_lagebild_formulare.py  # Lagebilder t0, Formulare Z1v2
python3 zug6/zoomin/skripte/zi_vault_werte.py       # nur lokal: Werte nach vault/
G=<skills>/gg01-gegenwerk/scripts/gg01.py
python3 $G sicht --spielstand zug6/zoomin/hpn_gamestate_ZI-2031-01.json --seite TWN --spiel harpoon --zug 1 \
  --ssr-datei zug6/zoomin/gg01/quickstart.txt --protokoll-dir zug6/zoomin/gg01     # ebenso IND, CHN
python3 $G sicht --spielstand zug6/zoomin/vault/hpn_gamestate_werte.json --seite TWN --spiel harpoon --zug 1 \
  --ssr-datei zug6/zoomin/gg01/quickstart.txt --protokoll-dir zug6/zoomin/vault/gg01
python3 zug6/zoomin/skripte/zi_ki_briefing.py
```

## Offene Punkte vor dem ersten Wurf (Übergabe §6a, Stand 29.11.2026)

Auch maschinenlesbar in `szenario_ZI-2031-01.json` → `offen_vor_erstem_wurf`.

1. **Vault Indien** — beantwortet (Z6-ZI-01 Nr. 3, Hauswerte). Rest: China wurde nicht gefragt (Einwandfeld im
   China-Formular); Hauswerte weichen teils vom realen Gerät ab (Geschütz Visakhapatnam) → Tisch.
2. **Transportraum** — offen. Der Werteblock beantwortet ihn nicht; ein Blatt Type 072A/B (LST) liegt vor.
   Tisch: LST außerhalb a_Z ja/nein und Zahl; Indien hat kein Landungsschiff.
3. **Nicht im Paket** — teilweise: AEW und Bordhubschrauber durch Z6-ZI-01 Nr. 2 [S]. Küstenbatterien, Flugabwehr
   am Boden, feste Radare, Tanker bleiben Tischfrage.
4. **Umwelt** — offen (Seegang, Sicht, Wind, Regen ohne Regelort; Datum/Uhrzeit Vorschlag; Duct-Wurf beim Start,
   Seed vorher im Journal).
5. **Setzungen [S]** — offen; Lagerteilung »keine« wird durch den Werteblock gestützt (indischer Link ohne Verbund mit
   China); v = DP-Verlust/DP-max jetzt rechenbar, Lesart bleibt Tisch.
6. **Stufe 2** — offen (Camberley-SSR, Landkarte TW-N).
7. **Anfangskontakte / vps-Vorzeichen** — offen.
8. **Neu aus dem Werteblock** — Type 052D mit zwei DP-Reihen (gesetzt: Reihe Bau 1–2 für alle [S]); Ausführung der
   Yuan-Boote (Formularfeld); Kidd-Bordhubschrauber nur auf Kee Lung [S]; Systeme ohne Satz (Liste
   `vault/einheiten_werte.json` → `offen_je_blatt`).
