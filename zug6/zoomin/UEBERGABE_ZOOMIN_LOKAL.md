# Übergabe — Zoom-in ZI-2031-01 lokal spielen

**SCHWARZE SEE · Gefecht Taiwanstraße / Nordtaiwan · Stand 29.11.2026**

Das Gefecht wird auf dem PC des Gastgebers in Claude Code gespielt, weil nur dort die Harpoon-Datenbank
(harpoon-vault, `out/harpoon.db`) liegt. Die Kampagne selbst läuft in der Cloud-Sitzung weiter; das
Gefechtsergebnis kommt per Git zurück.

## 1. Was feststeht (nicht neu verhandeln)

| Punkt | Festlegung | Beleg |
|---|---|---|
| Lage | Zug 6 (2031) ist gebucht: W2-Regionalkrieg, Indien und China greifen an, Taiwan verteidigt | `zug6/AUFLOESUNG_ZUG6.md`, Journal Z6-BU-01..03 |
| Gefecht | **ZI-2031-01**, gemeinsames Zoom-in nach Tischentscheidung T2, Taiwan führt die KI (SV-01 A2 / GG-01) | Z6-052, Z6-053 Nr. 3, Z6-057 |
| Ablauf | Stufe 1 See- und Luftgefecht Taiwanstraße (Harpoon 5) · Stufe 2 bei Durchkommen Landung **Nordtaiwan (TW-N)** | Z6-063, Z6-064 |
| Ziel | Gefecht: Landungskopf in TW-N bilden und halten · Krieg: Einnahme Taiwans | Z6-063, Z6-064 |
| Kräfte | Vorschlag der Spielleitung, von beiden bestätigt (siehe §3) | Z6-063, Z6-064 |
| Auflagen | keine Kernwaffen (beide; die Ausnahme »außer wir verlieren« wirkt nicht) · China Rückzug ab 30 % Verlust | Z6-060 |
| Tor | R liegt außerhalb 0,35–0,65; T2 ersetzt die Torprüfung nur für dieses gemeinsame Gefecht | Z6-053 Nr. 3 |
| Wertung | nach Zugschluss gespielt, gilt als Kriegslage von Zug 6 (OF-HK-107 A+F); je Angreifer a_Z unter der Gefechts-ID | Z6-053 Nr. 3 |
| Indien | Angriff ohne Mandat (T5, VB-6-01 angenommen); Innenfolgen erst Zug 7 | Z6-057, Z6-059 |

## 2. Rollen

- **Jakob** kommandiert den indischen Verband, **Andi** den chinesischen. Ein Lager, kein Beschuss untereinander.
- **Taiwan** führt eine isolierte KI: Ihre Entscheidungen fallen in einem eigenen Kontext (Subagent), der nur
  Taiwans eigenes Lagebild sieht (`ki_twn_briefing.json` bzw. das jeweilige TWN-Lagebild).
- **Spielleitung** (Claude lokal): Harpoon-5-Auflösung, Würfe mit Seed, Lagebilder je Seite, Karten.
- Befehle kommen als Formular (`werkzeuge/rueckfrage_formular.py`, Block `ZH01-ANTWORT`) und laufen durch
  `pruefer/befehlspruefer.py` (CLAUDE.md §6). Ein Befehl bestimmt die Handlung, nie das Ergebnis.
- **Vertraulichkeit:** Jeder Spieler sieht nur, was seine Sensoren und die verbündete Ortung erfassen; die
  Spielleitung verrät keine taiwanischen Positionen ohne Ortung und keine Befehle des Mitspielers, außer was
  im gemeinsamen Lagebild steht.

## 3. Kräfte (bestätigt)

| Seite | Heer | Land/Luft | See |
|---|---|---|---|
| China | 10 000 Mann, 150 Schützenpanzer, 36 Rohre | 12 Kampfhubschrauber, 48 Kampfflugzeuge, 24 Drohnen | 8 große Kampfschiffe, 3 U-Boote |
| Indien | 2 000 Mann | 16 Trägerflugzeuge | 3 große Kampfschiffe, 1 U-Boot |
| Taiwan (KI) | 5 000 Mann, 40 Kampfpanzer, 12 Raketenwerfer | 8 AH-64E, 36 Kampfflugzeuge | 6 große Kampfschiffe, 2 U-Boote |

Konkrete Klassen und Harpoon-Werte: `zug6/zoomin/szenario_ZI-2031-01.json` (sobald vorhanden) und
`skripte/zi_einheiten.py`. Was dort »offen (Vault)« ist, holt Schritt 4.

## 4. Einrichten auf dem PC

1. Repo aktualisieren und Branch holen:
   ```
   git fetch origin claude/zug-5-china-v2-scoring-usb2mg
   git checkout claude/zug-5-china-v2-scoring-usb2mg
   git pull
   ```
2. Arbeitsstand entpacken: `SCHWARZE_SEE_spielstand_zug6_gebucht.zip` nach `stand/` (ist gitignoriert).
3. Gatter laufen lassen: `python pruefer/schiffspruefer.py` (muss BESTANDEN melden).
4. Harpoon-Werte holen:
   ```
   python zug6/zoomin/lokal_vault_holen.py --vault "C:\Users\Tuziuzi\Desktop\Spiele\Weltraum - Kopie (2) - Kopie\Claude_TEST\Harpoon_Daten\harpoon-vault"
   ```
   Ablage `zug6/zoomin/vault/` (gitignoriert — Werte aus gekauften Büchern kommen nicht ins Repo).
   Nichttreffer: Vorschläge im Protokoll; die Spielleitung wählt nicht still, sondern meldet sie.
5. Skills: Die lokal installierten Skills müssen dem Bundle der Cloud entsprechen (harpoon5-game-master,
   ka01-kartenwerk, gg01-gegenwerk, bodenbruecke-gm, stellwerk-gm, erde01-gm, deltav-game-master).

## 5. Spielablauf

1. Szenario laden, offene Vault-Werte einsetzen, Wetter/Seegang nach Regel würfeln (Seed nach Hausschema:
   Gefechts-Seeds ab 20310300, vor dem ersten Wurf im Journal festlegen).
2. Lagebild t0 und Befehlsformular an Jakob und an Andi getrennt; TWN-KI entscheidet isoliert.
3. Je Harpoon-Zug: Befehle prüfen → auflösen (Ortung, Waffen, Abwehr, Schaden) → Lagebilder je Seite.
4. Stufe 2 nur, wenn der Landungsverband die Straße passiert; sonst endet das Gefecht nach Stufe 1.
5. Ende: Verluste je Seite → Rückübersetzung nach BD-01 auf groundForces (Delta V) und ERDE-01 unter der
   Gefechts-ID, Journaleinträge **Z6-ZI-01 ff.**, Gatter + wn01 + wn02 + zh01 pruefe.

## 6. Rückgabe an die Kampagne

- Gefechtsprotokoll `zug6/zoomin/gefecht_ZI-2031-01.md`, Würfe `zug6/zoomin/wuerfe.json`,
  Rückbuchungsskript `zug6/zoomin/rueckbuchung_ZI-2031-01.py`.
- Neues Archiv `SCHWARZE_SEE_spielstand_zug6_nach_ZI.zip` (ohne `zug*/eingang/`).
- Commit und Push auf `claude/zug-5-china-v2-scoring-usb2mg`. Danach geht es in der Cloud mit Zug 7 weiter
  (Vollaufstellung ERDE-01, Innenfolgen VB-6-01, offene Punkte aus `AUFLOESUNG_ZUG6.md`).
