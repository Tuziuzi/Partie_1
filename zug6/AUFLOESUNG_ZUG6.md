# SCHWARZE SEE — Auflösung Zug 6 (Jahr 2031)

**Stand: 29.11.2026 · Delta V + ERDE-01 · Spielleitung · nur für den Gastgeber**

> Gebucht wird mit `zug6/skripte/buchung_zug6.py`. Das Skript schreibt die Vorschläge aus
> `stand/zug6/aufloesung/{deltav,wirtschaft,wirtschaft_nach,verdeckt_innen,krieg}` und die Blätter in
> `stand/zug6/sv01/`. Es würfelt nichts neu. Gerechnet wird nur dort, wo die Spielleitung es verlangt
> hat: das kombinierte BIP 2031 (`bip2031_kombiniert.py`), die ZH-01-Posten gegen die gebuchten
> Konten und die Bodenkonto-Vorschau Zug 7 (`zh01_zug6.py`, Regelinstanz `zh01.py`).
> Der Probelauf auf der Kopie `stand/zug6/aufloesung/buchung_probe/` hat alle Prüfungen bestanden
> (Protokoll `probelauf.log`, siehe §8). Der echte Stand ist noch **nicht** gebucht.

---

## 1. Das Ergebnis in fünf Zeilen

1. **Krieg in der Taiwanstraße (W2-2031-01).** Indien und China greifen an, Taiwan verteidigt.
   Gefallene laut E-1: IND 14 102, CHN 18 390, TWN 6 608. Mit Indiens State of the Art steht Taiwan
   danach bei heer 1 · luft 1 · sam 5 · see 2 (vorher 6/6/5/6). Das gemeinsame Zoom-in ZI-2031-01 ist
   bestätigt und vorgemerkt, aber noch nicht gespielt.
2. **Forschung, nachgeholte Ration 2030:** China erforscht den nuklearthermischen Festkernantrieb
   (1W6 = 6), Indien die Starship-Trägerklasse (1W6 = 5). Der EU-Wurf für die Seekabel-Überwachung
   scheitert (1W6 = 2). Die NPC-Rationen verfallen.
3. **BIP 2031 (kombiniert):** China 18,1745 → **18,4840**, EU 23,0029 → **22,1380**, Indien
   5,2743 → **5,5495** Bio USD. Die EU trägt den UN-Sanktionsimpuls von −5,0 Pp.
4. **Niemand wertet eine Zone.** Kein Asset hat 1 km/s, Earth Surface hält niemand, der
   Rundenscore ist überall 0. China gewinnt aber die Tonnenvergleiche Geheimdienste und Force
   Projection. Ob das zählt, ist RG Z5-006 (§7).
5. Coup, Kaskade, C-7 und WK-1c-Bruch bleiben ruhig. Indien trägt einen Terroranschlag V2.
   Die Infiltration der europäischen Lieferkette durch Indien bleibt unentdeckt.

---

## 2. Vorentscheidungen

| ID | Inhalt (gebucht wie entschieden) |
|---|---|
| Z6-052 | T1 Taiwan wird eigene Fraktion. T2 gemeinsames Zoom-in. T3 »2 gilt« = Abschnitt 2: Sprengköpfe bereinigen, IND-Repression 0,6, IND-Dienste 2 Plätze, Ration als Übersteuerung Rationsjahr 2030, C-3-Bestellzug 6, GZ-01-Zerfall. |
| Z6-053 | Nr. 5 Sanktionen. Nr. 6 IND-Doktrin aus Zug 4 nichtig. Nr. 8 CHN-Repression 1,0. Nr. 9/10 Forschung CHN/IND. Nr. 12 IND-Raumquote. Nr. 13–16 verdeckte Operationen und SotA. Nr. 17 Seeds. |
| Z6-057 | T5: Das Kriegsverbot gilt für Indien. Angriff nur ohne Mandat (VB-6-01). |
| Z6-062 | (1) USA/RUS werden fortgeschrieben. (2) NPC-Rationen verfallen. (3) Starship-Kosten 1,0 t offen bis Zug 7. (4) Yoda wird als Werftauftrag gelesen, der Seekabel-Ersatzwurf gilt. (5) Kessler-Würfe und Station-Keeping nur als Befund. (6) Earth Surface 2 von 3, damit niemand. (7) Glättung vorwärts, Zivilkonto-Pauschale und Ersatzhandels-Erosion kombiniert, CHN-Quote 4,0 % ab Zug 7. (8) Kein w_index-Schock. (9) a(TWN) = 1,0, Verluste auf heer/luft/see, SotA nach E-1. |
| Z6-063/064 | ZI-2031-01 ist von IND und CHN bestätigt: Landezone TW-N, Landungskopf, Kräftevorschlag der Spielleitung. |

---

## 3. Delta V — Lauf R6

Befehlsfolge: `run`, dann `finalize` Versuch 1 (abgelehnt, Nachwürfe gefallen), dann `finalize` mit
`antworten_bauen.py v2`. Lauf-Seed **20310101**. Ergebnis ist `deltav/kopie/gamestate.json`. Das
Buchungsskript überträgt jede geänderte Stelle einzeln und prüft dabei den Altwert.

| Wurf | Seed | Ergebnis | Buchung |
|---|---|---|---|
| R6-forschung-CHN-1 | 2197304 | 1W6 = 6 ≥ 4 | NTR in `completedL1`. W1 ruht bis 2035, Baukasten ab Zug 7 |
| R6-forschung-IND-1 | 8486175 | 1W6 = 5 ≥ 4 | Starship in `completedL1`, SK-1 auf »erforscht« (nicht aktiv) |
| R6-forschung-EU-1 | 2493023 | 1W6 = 2 < 4 | gescheitert. Yoda als Werftauftrag zurückgewiesen |
| NPC USA/RUS/REST | — | — | `ration.verbraucht_durch = "verfallen"` (Z6-062 Nr. 2) |

- **Starship-Kosten:** Finalize buchte `available_t` 4,0 → 3,0, und der Industrie-Reset hat das wieder
  überschrieben. Die 1,0 t stehen jetzt unter `factions.IND.research.vorbescheide[0].zahlung_offen`
  und sind in Zug 7 fällig.
- **Boiloff** ist bei allen Fraktionen gebucht. **Restraum-Vortrag 2032** (aus 2031) hat finalize
  gebucht: CHN 400, EU 45, IND 40, USA 2000, RUS 100, REST 64,5, TWN 0. Der Vortrag 2031 war gleich
  der Kapazität und steht nur als Herkunft unter `_vortrag_beleg.vortrag_2031`, er wird nicht doppelt
  gebucht.
- **Scoring:** Die Zonen sind leer, der Rundenscore ist 0, keine Serie bewegt sich. Militärpunkte
  vor den Kriegsverlusten (`militaerpunkte_z6.py`): USA 678,0 · CHN 574,0 · REST 377,0 · EU 370,0 ·
  RUS 324,6 · IND 244,6 · TWN 23,0. Die USA gewinnen damit nur 1 von 3 Teilkategorien, Earth Surface
  hält niemand.
- **SITREPs** CHN/EU/IND 2031 werden aus der Kopie übernommen. Die Zeile »2031 ist kein Rationsjahr«
  ist gestrichen. In Indiens SITREP ersetzt der Vermerk zur offenen Zahlung die Zeile »available_t 4,0 → 3,0«.
- **Uhr:** turnNumber 6, currentYear 2032 (so setzt es finalize).

---

## 4. ERDE-01

### 4.1 Wirtschaft — BIP 2031 kombiniert (Z6-062 Nr. 7)

Die Termtabelle stammt aus `wirtschaft_nach/ergebnis_nach.json`. Zwei Terme werden ersetzt, beide in
**derselben** Summe: das Zivilkonto bekommt die DW-01-Pauschale (laut `dw01.py zuteilung` Stufe 2,
+0,60 statt WK-3.2 +0,2207), und die laufende Sanktionszeile wird mit der Restwirkung 0,35 aus
`wk01_calc.py ersatzhandel`, Maßnahmenjahr 5, multipliziert. Die Rechnung macht
`bip2031_kombiniert.py`, der Beleg liegt in `wirtschaft_kombiniert/bip2031_kombiniert.json`.

| Term (Pp) | China | EU | Indien |
|---|---:|---:|---:|
| Basis WK-1a (geglättet, Gewicht 0,8) | +3,2600 | +1,2800 | +5,6200 |
| WK-2-Erholung | +0,2990 | +0,1490 | — |
| Sanktionszeile × 0,35 | −0,2450 | −0,3150 | — |
| Indiens Teilentkopplung | — | −0,0500 | — |
| Zivilkonto (Pauschale) | +0,6000 | +0,6000 | 0 (Stufe 0) |
| C-3 Rüstung 1,7697 → 4,0 % (Bestellzug 6) | −1,2270 | — | — |
| C-9 Raumquote | −0,0830 | — | −0,1320 |
| UN-Sanktion un_umfassend (Impuls) | — | −5,0000 | — |
| WK-1c Dekadenwurf | −0,9010 | −0,0340 | −0,2710 |
| **Summe Rate** | **+1,7030** | **−3,3700** | **+5,2170** |
| Einzelsanktion CHN (Niveau) | — | −0,39 % | — |
| BIP 2030 = Buchungssumme | 18,1745 | 23,0029 | 5,2743 |
| Buchungen | Z6-BIP-china +0,3095 | Z6-BIP-eu −0,7752 · Z6-C4ES-eu −0,0897 | Z6-BIP-indien +0,2752 |
| **BIP 2031** | **18,4840** | **22,1380** | **5,5495** |

Erhaltungssatz: Bestand 2030 = Buchungssumme, und 2031 = 2030 + neue Buchungen. Das Skript prüft es
für jedes Konto unter `truth.ressourcen`, bevor es schreibt. `q_raum`: Z6-C9Q-china +0,0015 → 0,0025,
Z6-C9Q-indien +0,0024 → 0,0029. Gespiegelt wird beides nach `module.erde01.daten.c9.q_raum`.

| Wurf | Seed / Stufe | Ergebnis |
|---|---|---|
| W-006-WN01 C-7 China | 20310103 aufloesung | 2W10 = 15 gegen 5,6 → keine Kaskade |
| W-006-WN02…13 WK-1c Dekade/Bruch, sechs Blöcke | 20310103 | Dekade USA −0,234 · CHN −0,901 · EU −0,034 · IND −0,271 · RUS −0,145 · REST +0,571. Kein Bruch |

Ein Kriegsschock auf w_index wird nicht gebucht (prozeduren.md, Z6-062 Nr. 8).

### 4.2 Innen und verdeckt

| Wurf | Seed | Ergebnis |
|---|---|---|
| W-006-0001 C-4 Verhalten EU | 20310103 | 39 > 26 → nein |
| W-006-0002…0007 A-2 Coup, sechs Blöcke | 20310108 coup | kein Treffer, in jeder Lesart |
| W-006-0008…0013 B-2 Kaskade | 20310103 | alle ruhig (p: CHN 0,0453 · RUS 0,0271 · IND 0,0179 · REST 0,0052 · USA/EU 0) |
| W-006-0014…0016 Terror USA | 20310103 | V1 Nadelstich (T5) |
| W-006-0018…0020 Terror Indien | 20310103 | **V2 Anschlag, Tote zweistellig** (T2), nicht rallyfähig, Wachstumskanal 0 |
| W-006-0017/0021…0023 Terror EU/CHN/RUS/REST | 20310103 | kein Vorfall |
| W-006-0026 DW-01 Sabotage IND → TWN | 20310103 | 1W10 = 1 gegen 8+ → kein Effekt (ID beim Buchen vergeben) |
| W-006-0024 Entdeckung | 20310103 | 92 > 60 → unentdeckt |
| W-006-0025 G-13 Infiltration IND → EU | 20310103 supply | 13 > 8 → unentdeckt, latent 3 Züge |

Gebucht: Repression China 0,8 → 1,0 (Z6-053 Nr. 8), Indien 0,4 → 0,6 (T3). GZ-01 indien→eu sinkt durch
Zerfall von 29,3 auf 21,98, weiter G2, z-Zuschlag 0,077. Neu angelegt: das G-13-Register
`module.erde01.daten.hybrid.g13.indien.eu`, je Block `staaten.<s>.zug6_innen` und die Einträge in
`audit.wuerfe`.

### 4.3 Krieg W2-2031-01 (BD-01)

| Wurf | Seed | W10000 | Gefallene |
|---|---|---:|---:|
| W-006-K01 IND Angreifer | 20310103 | 5280 | 14 102 |
| W-006-K02 CHN Angreifer | 20310103 | 6405 | 18 390 |
| W-006-K03 TWN Verteidiger | 20310103 | 24 | 6 608 |

| | heer | luft | sam | see |
|---|---|---|---|---|
| IND (a 0,1) | 64 → 61 | 54 → 52 | 51 | 50 → 50 |
| CHN (a 0,5) | 105 → 101 | 105 → 101 | 116 | 114 → 109 |
| TWN (a 1,0 [S]) E-1 | 6 → 5 | 6 → 5 | 5 | 6 → 5 |
| TWN nach SOTA-2031-IND-01 (4/4/3) | 5 → 1 | 5 → 1 | 5 | 5 → 2 |

Gebucht sind außerdem die BD-01-Blöcke (Splitter, Wiederaufbau C-5 für 10 Züge, Register) und IND
`forbiddenBreaksTotal` 0 → 1 (VB-6-01). Die drei Kriegsorders O-*-E2-Z6 gehen aufgelöst ins
Postfach-Archiv. Das Kriegsregister `KR-2031-TWS` führt die E-2.2-Kontakte aller sieben Staaten als
Vormerkung bis zur Vollaufstellung. Dort liegt auch das **Zoom-in ZI-2031-01 als vorgemerktes
Anforderungspaket** (nicht gespielt, kein Handoff) und der Verweis auf `kampagne/lw01_twn_bestand.json`
(Güte C, **Abnahme durch den Tisch offen**).

### 4.4 Uhr

`kopf.zug` 5 → 6, `datum_ingame` 2031-12-31. Die Seed-Registry für Zug 6 steht seit Z6-061.

---

## 5. ZH-01 Zug 6 (Rechnung `zh01_zug6.py`, Beleg `zh01/zh01_zug6.json`)

| | Konto / Tranche | Dienste | FP | Modern. | Hochtech | verfällt |
|---|---|---|---|---|---|---|
| CHN | 2691,1 / 403,7 | 30 % = 807,3 t, 8 Slots | 928,4 | 538,2 (luft) | Future 15 = 150 · ASAT 2 = 40 · Köpfe 11 = 55 (P4) · SotA 0 | Konto 105,2 |
| IND | 764,0 / 114,6 | 0 % = 0 t, 2 Slots (T3) | — | — | SotA 11 Pp = 110 t gegen TWN | Tranche 4,6 · Konto 654,0 |
| EU | 1919,4 / 287,9 | 6 % = 115,2 t, 5 Slots | 383,9 | 287,9 (see) | — | Konto 1132,4 |
| USA | 7463,6 / 1119,5 | 10 % = 746,4 t, 7 Slots | 447,8 | — | — | wie vorgeschlagen |
| RUS | 1079,8 / 162,0 | 14 % = 151,2 t, 8 Slots | 0 | — | — | wie vorgeschlagen |

- CHN: Advanced 67 t (PRÄZISION) kommt dazu. Aufwertung luft → **future** (q 1,4), BD-01-Qualität
  luft gebucht. `zh01_blattlesen` rechnet mit 2567,7 / 385,2 (B14). Genommen sind die gebuchten Konten.
- IND: Die Doktrin aus Zug 4 ist nichtig, die Stufe steht wieder auf `ersteinsatz_begrenzt` (Z6-053 Nr. 6).
- Tonnenvergleiche (Z-2c): Geheimdienste CHN 807,3 vor USA 746,4. Force Projection CHN 928,4 vor USA
  447,8. Modernisierung CHN 538,2 vor EU 287,9. Die Wirkung auf die Serie ist nicht gebucht (§7).
- **Sprengköpfe, Bestand = Buchungssumme (T3).** Indien: SETUP 190 + Zug 2 9 = **199**. Gedeckt ist das
  Lager. `nukes` 190 war ungebucht und wird auf 199 gezogen. China: SETUP 700 + Zug 2 20 + Zug 3 26
  (130 t zu P4) + Zug 4 0 = **746**. **Keiner der beiden Altwerte (700/726) ist gedeckt.** Die 20 Köpfe
  aus Zug 2 wurden bezahlt, aber nie dem Lager zugeschlagen. Gebucht sind 746 + 11 aus Zug 6 = **757**.
  Wer anders entscheidet, nutzt `--chn-sprengkoepfe-basis`.
- **Bodenkonto-Vorschau Zug 7** (HE-15, Vermerk unter `bodenkonto.zug7_vorschau`, kein Konto):

| | BIP 2031 × Quote | V1 Vortrag nach finalize | V2 C-9-Zugrand Lauf C |
|---|---|---|---|
| CHN 4,0 % ANGESPANNT | 739,4 Mrd | 400 → **5667,5 / 1133,5** | 450 → 5717,5 / 1143,5 |
| EU 1,7493 % | 387,3 Mrd | 45 → **1849,0 / 277,4** | 40,5 → 1844,5 / 276,7 |
| IND 2,0039 % | 111,2 Mrd | 40 → **801,7 / 120,3** | 36 → 797,7 / 119,7 |

---

## 6. SV-01

`stellwerkConfig.EU` wird über `sv01_pipeline.do_setze` / `do_vertrete` auf A3 / V2 gesetzt, mit
Romans Profil aus `profil_roman_zug6.json` [7,56 · 6,28 · 4,76 · 8,2 · 4,52 · 3,8]. USA und RUS bleiben
unverändert A0/V2 und bekommen den Vermerk »Fortschreibung nach Präzedenz Zug 5« (Z6-062 Nr. 1).
Die EU-Bodenzeile des Vertreterblatts ist in §5 gebucht.

---

## 7. Regellücken und Befunde

1. **RG Z5-006 ist jetzt entscheidungserheblich.** China gewinnt Geheimdienste (»1× extra auf der
   Erde«) und Force Projection (»automatisch auf der Erde«). Gebucht ist der Rundenscore 0. Zählen die
   Extras, wäre China eindeutiger Rundensieger und die Serie ginge 0 → 1.
2. **Sprengköpfe CHN:** Gedeckt sind 746, nicht 700 oder 726 (§5). Das gehört in Chinas nächsten SITREP.
3. Kessler-Trefferwürfe K-R und Station-Keeping: RULES-GAP je Objekt (Masse, Band). Nur als Befund,
   fällig in Zug 7.
4. `zh01_blattlesen` rechnet mit dem Konto vor Z6-045 (B14), Skillpflege.
5. RUS-Tranche: Mit der Delta-V-Stufe KRIEGSWIRTSCHAFT wären es 323,9 t statt der gebuchten 162,0
   (Quellenvorrang P-ZH-12).
6. SotA-Verluste haben keinen Regelort für Wiederaufbau und Bereitschaft. BD-01 zeigt TWN mit 0,83 je TSK.
7. Im Postfach liegen noch Orders aus Zug 4 mit `aufgeloest: false`, die Zug 5 nicht archiviert hat.
   V12 zählt sie nicht.
8. `config.json` (gm_core) ist veraltet: Der Pfad zu `module.erde01.state` ist falsch, 17 Prüfsummen
   stimmen nicht, taiwan fehlt. C-9 hat am Zugrand deshalb noch nie gebucht. Die V2-Spalte der
   Vorschau ist nur ein Trockenlauf.
9. Würfe sind fällig, aber nicht gefallen: D-1-Blowback der IND-Sabotage aus Zug 5 (bei der
   Vollaufstellung), C-4-Verhaltenswurf für un_umfassend (falls gewollt), Cyberangriff IND → EU aus
   Blatt 4 (nicht entschieden).
10. Nicht gebucht, weil nicht beauftragt: die EH-01-Energiedomäne 2031 und die Blatt-4-Zuteilungen
    Zug 6 (`computeConfig`). Indiens Wirtschaftsbeleg rechnete mit T3/F0. Laut Z6-053 Nr. 11 gilt
    F3/T0. Die Z-Stufe ist in beiden Fällen 0.

---

## 8. Probelauf und echter Lauf

Probelauf auf `stand/zug6/aufloesung/buchung_probe/` (vollständige Kopie von `stand/`):
Gatter vorher BESTANDEN. Nachher: `schiffspruefer` BESTANDEN (0 Fehler, 1 Hinweis), `wn01_validator`
BESTANDEN (0 Fehler, V4-Warnung zu 16 Alt-Seeds aus Zug 1–5, V12 Postfach abgearbeitet),
`wn02_validator` 0 Fehler (1 Warnung Ω0-Referenz), `zh01.py pruefe` BESTANDEN. Der zweite Lauf bricht
ab (Idempotenz). Der Rückrollweg ist an einer absichtlich beschädigten Kopie geprüft.

Echter Lauf:

```bash
cd /home/user/Partie_1
python3 zug6/skripte/buchung_zug6.py --stand stand              # Trockenlauf
python3 zug6/skripte/buchung_zug6.py --stand stand --schreiben  # scharf
```

---

## 9. Was der Tisch noch braucht

1. Eine Entscheidung zu RG Z5-006: Zählen die Budget-Extras als Rundenscore? Für China hängt die Serie daran.
2. Die Bestätigung der CHN-Sprengkopfbasis 746, sonst ein Tischentscheid mit Basis 726 oder 700.
3. Die Abnahme von Taiwans LW-01-Bestand (Güte C) und von a(TWN) = 1,0 [S].
4. Das Spielen des Zoom-ins ZI-2031-01 nach Zugschluss und die Rückbuchung als Kriegslage Zug 6.
5. Die ERDE-01-Vollaufstellung zwischen Zug 6 und 7 (Z6-053 Nr. 1). Dabei werden die E-2.2-Kontakte
   und die überfälligen Würfe gebucht.
6. Die RUS-c2-Lesart für die Tranche (162,0 oder 323,9 t).
