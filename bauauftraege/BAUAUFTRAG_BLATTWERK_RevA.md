# BAUAUFTRAG »BLATTWERK« Rev. A

**Hübsche Befehlsblätter immer verfügbar — dazu die Erkenntnisse aus Zug 6 und dem Zoom-in ZI-2031-01**

| | |
|---|---|
| Datum | 06.12.2026 |
| Auftraggeber | Tisch SCHWARZE SEE (Gastgeber), Wortlaut: »bitte bauauftrag schreiben mit den erkenntnissen und verbesserungen der letzten sessions. vor allem die hübschen befehlsblätter sollten immer verfügbar sein« |
| Grundlage | Repo `Partie_1`, Branch `claude/zug-5-china-v2-scoring-usb2mg` · Journal `zug6/journal/journal_zug6.jsonl` (Z6-043 bis Z6-066, Z6-ZI-01 bis Z6-ZI-22) · Befundliste `bauauftraege/BEFUNDLISTE_Skillpflege_Stand_Zug6.md` |
| Betroffene Skills | zeughaus-gm · erde01-gm · denkwerk-compute · kanon-modulbau (Nachtrag F) · harpoon5-game-master · gg01-gegenwerk · stellwerk-gm · ka01-kartenwerk · bodenbruecke-gm · deltav-gm-controller · deltav-game-master |
| Priorität | §1 BLATTWERK vor allem anderen; es blockiert die Ausgabe der Blätter für Zug 7 |

Regelwerte aus gekauften Büchern stehen in diesem Auftrag nicht. Wo ein Zahlenwert gemeint ist, verweist der Auftrag auf
den Journaleintrag; die Werte selbst liegen nur im gitignorierten Ordner `zug6/zoomin/vault/`.

---

## 0. Der Auftrag in sechs Zeilen

1. **Ein Befehl erzeugt alle Spielerblätter eines Zuges** — ohne Hausreparaturen, ohne fest eingetragene Kontowerte, aus dem Spielstand.
2. **Eine Gestaltung für alles**, was ein Spieler ausfüllt: Zugbefehlsblatt, Rückfrage, Zoom-in-Befehlsrunde, Bestätigung, Tischfragen des Gastgebers.
3. **Kein Zug und kein Halt endet ohne Blätter** — ein Validator prüft es, wie V12 das Postfach prüft.
4. **Im Zoom-in gehören Bericht, Lagebild, Karte und Formular zusammen**, je Spieler, an jedem Halt.
5. **Die Hauswerkzeuge der Partie wandern in die Skills**: Befehlsprüfer, Formulare, Annäherungssprung, Fraktionsaufnahme, ChatGPT-Paket.
6. **Die Lücken aus dem Gefecht werden geschlossen** oder als offene Regelfrage geführt: fehlende Harpoon-Tafeln, Daten, Tag und Nacht.

---

## 1. BLATTWERK — Befehlsblätter immer verfügbar (Priorität 1)

### 1.1 Ist-Stand: wie die hübschen Blätter heute entstehen

Die Spieler schätzen das HTML-Befehlsblatt: Dunkelmodus, Zeichenbüro-Palette, große Tippziele, auf dem iPhone ausfüllbar,
mit Kopierblock. Es entsteht aus `zeughaus-gm/scripts/zh01_blatt.py --html`, das
`erde01-gm/scripts/befehlsblatt.py --html` einbindet. Für Zug 6 baute die Partie es aber über eine **Kette von sieben
Hausschritten** (`zug6/skripte/blaetter_zug6.py`):

| Schritt | Hauswerk im Repo | Befund | Was es ersetzt |
|---|---|---|---|
| 0 | `zug5/skripte/gamestate_computepfad_adapter.py` | B-37 | `dw01.py` sucht den Rechenbestand unter `economy.resources.compute`, die Kampagne führt ihn unter `computeConfig` |
| 1 | `zug5/skripte/zh01_html_kasse_fix.py` | B-36 | der HTML-Weg ignoriert `--konto-t`/`--tranche-t` und druckt eine selbst gerechnete Kasse als VORGABE |
| 1a | Schalter `--c9` | B-39 | die Raumfahrtquote wird nicht selbst erkannt |
| 2 | `zug6/skripte/blatt_innenlage_reiter.py` | B-31 | Reiter »Innenlage« (A-6 Korruption, A-7 Terror) fehlt; die fünf Regler sind Spielerbefehle |
| 3 | `zug6/skripte/blatt_werft_reiter.py` | — | Reiter »Privatwerk & Werft« (PW-01, BZ-01 Rev. B, Forschung Rev. D) fehlt |
| 4 | `zug5/skripte/blatt_freitext_reiter.py` | — | Reiter »Freitext« (ein Feld für den ganzen Zug, statt Word-Dokumenten nebenher) |
| 5 | `zug6/skripte/blatt_befehlsform_reiter.py` | BP-01 | Kasten »So schreiben Sie Befehle — und so nicht« (CLAUDE.md §6) auf Blatt 1, im Geheimschreiben und im Freitext |

Die Kette trägt die **Kontowerte je Fraktion fest im Skript** (`FRAKTIONEN = [("IND", …, 764.0, 114.6, …)]`) und den
**Skillpfad mit Bundle-Kennung fest im Code**. Für jeden neuen Zug muss sie von Hand angepasst werden.

Daneben gibt es eine zweite Formularwelt: `werkzeuge/rueckfrage_formular.py` (RF-01, Tischwunsch Z6-051). Daraus
stammen alle Rückfragen, die Zoom-in-Befehlsrunden Z1 bis R7, die Bestätigung des chinesischen Spielers und die
Tischfragen des Gastgebers (`zug6/rueckfragen/`). RF-01 ist funktional (Felder, Auswahl, Kopierblock `ZH01-ANTWORT`,
Entwurf im Browser), aber schlichter gestaltet und **nur im Partie-Repo** vorhanden.

### 1.2 Was schiefging

- **P-1** Die Blätter entstehen nicht von selbst. Jeder Zug braucht Handarbeit an der Hauskette; eine neue Sitzung oder
  eine neue Partie hat sie gar nicht.
- **P-2** Zwei Gestaltungen nebeneinander: Das Zugblatt ist hübsch, Rückfragen und Zoom-in-Formulare sind schlicht.
- **P-3** Arbeitsstände gingen verloren: `stand/` ist gitignoriert, der Container wurde zweimal zurückgesetzt. Danach
  mussten Buchung, Journal und Formulare neu gebaut werden.
- **P-4** An einem Zoom-in-Halt fehlten Lagebild und Karte, weil die Beschleunigung sie ausgelassen hatte (Folge von
  Z6-ZI-15). Der Gastgeber fragte: »wo sind lage und karte«.
- **P-5** Spieler verwechselten Harpoon-Zugnummern mit Befehlsrunden (»welcher zug 5 waren wir nicht gerade bei drei?«).
- **P-6** Die Prüfung der Antwortblöcke gegen das Formular gab es nur im Hauswerk: Optionen, unbekannte Felder,
  Zahlbereiche. Ein Formulartext wurde anfangs als Spielerbehauptung gelesen.

### 1.3 Soll

- **BW-1 Ein Werkzeug, eine Gestaltung.** Ein Skriptpaket im Skill, Vorschlag `erde01-gm/scripts/blattwerk.py` mit der
  Darstellung aus `befehlsblatt.py --html`, erzeugt **jede Blattart**:

  | Blattart | Inhalt |
  |---|---|
  | Zugbefehlsblatt | alle Blätter, alle Reiter (Politik, Energie, Boden, Rechnen, Innenlage, Werft, Freitext), Befehlsform-Kasten |
  | Rückfrage | Fragen mit Feldern, Bezug auf Blatt und Satz |
  | Zoom-in-Befehlsrunde | Tempo-Feld zuerst, stehende Befehle, lagebezogene Felder |
  | Bestätigung | vom Gastgeber übermittelte Wahl, vorbelegt, zur eigenen Bestätigung (Z6-063) |
  | Tischfragen | Entscheidungen des Gastgebers mit Auswahl und Begründungsfeld |

- **BW-2 Ohne Hausfix.** Die Inhalte der sieben Hausschritte (1.1) werden Teil des Erzeugers:
  - Computepfad lesen, wo er steht (B-37).
  - Kasse aus `zh01.py konto` des Stands, gleich im HTML- und PDF-Weg (B-36, »VORGABE ist Befund, nie Schätzung«, Z-8.3).
  - Raumfahrtquote selbst erkennen (B-39).
  - Reiter Innenlage, Werft und Freitext sowie der Befehlsform-Kasten.
  - Keine Kontowerte und keine Bundle-Pfade im Code.
- **BW-3 Feldtypen.** Text, Zahl (mit Einheit, Grenzen), Auswahl (Wert muss in der Liste stehen), Ja/Nein, Langtext,
  Regler (Rastleiste), Mehrfachauswahl. Dazu Vorbelegung, Hilfe, Platzhalter in Wunschform und der feste Hinweis »Leere
  Felder heißen: die bisherigen Befehle gelten weiter«.
- **BW-4 Antwortblock.**
  - Ein Knopf »Antworten kopieren« erzeugt `--- ZH01-ANTWORT ANFANG ---` mit JSON (`schema` `zh01-antwort/1`,
    `kampagne`, `fraktion`, `staat`, `zug`, `bezug`, `spieler`, `felder`), abgeschlossen mit `--- ZH01-ANTWORT ENDE ---`.
    Das Zugblatt behält seinen `BLATT`-Block.
  - Die Feldbeschreibung ist eingebettet (`rf01-felder`), damit der Prüfer gegen das Formular prüfen kann.
  - Der Entwurf bleibt im Browser erhalten, jeder Zugriff abgesichert. Das Formular läuft offline, ohne externe Skripte.
  - Ohne Zwischenablage-Schnittstelle zeigt es den Block zum Markieren an.
- **BW-5 Prüfung.** Die Formularprüfung aus `pruefer/befehlspruefer.py` (`formular_felder`, `feldbefunde`) geht nach
  `erde01-gm/scripts/spielertext.py` bzw. in Nachtrag F:
  - Ein Wert außerhalb der Auswahl wird zur Rückfrage.
  - Ein unbekanntes Feld, ein Ergebnisfeld oder ein `_`-Schlüssel wird abgewiesen.
  - Ein Block ohne passendes Formular wird abgewiesen.
  - Auswahlwerte und Zahlenfelder werden nicht als Spielerbehauptung gelesen.
  - Eine Delegation (»du entscheidest«) über die eigene Absicht ist kein Steuerversuch. Der GM wählt dann nach festem
    Kriterium und bucht Wahl und Kriterium (CLAUDE.md §6 Nr. 7).
- **BW-6 Immer verfügbar.**
  - (a) Erzeugen ist ein Pflichtschritt jedes Zugschlusses und jedes Zoom-in-Halts.
  - (b) Ablage im Repo (`zug<N>/blaetter/`, `zug<N>/rueckfragen/`), nie nur im gitignorierten Stand.
  - (c) Je Spieler ein eigenes Paket, getrennt zugestellt, mit dem Vermerk »ungeöffnet weiterleiten«.
  - (d) Ein Blankoblatt ist jederzeit abrufbar.
  - (e) **Validator V-BLATT:** Ein Zug gilt nicht als abgeschlossen, solange einer Spielerfraktion das Blatt des
    Folgezugs fehlt. Gleiche Bauform wie V12 (B-12): Wo eine Regel »muss« sagt, gehört eine Prüfung dazu.
- **BW-7 Halt-Paket im Zoom-in.** Je Spieler gehören an jedem Halt zusammen:
  - Bericht (md),
  - Lagebild (html),
  - Karte (KA-01, html),
  - Formular der nächsten Befehlsrunde.

  Spieler sehen »Befehlsrunde N · Spielzeit hh:mm«, Harpoon-Zugnummern nur die Spielleitung (P-5).
- **BW-8 Vertraulichkeit.** Ein Blatt nennt nur Eigenes und Öffentliches. Das Lagebild zeigt nur eigene Ortung und die
  Meldungen des Partners (Time Late). Die Leck-Prüfung des Resolvers (H-10) läuft auch über Formulare, Lagebilder und
  Karten. Keine Ersatzwertnamen der Spielleitung, keine fremden Befehle.
- **BW-9 iPhone zuerst.** Schrift in Feldern 16 px (sonst zoomt das iPhone), Tippziele mindestens 44 px, kein
  waagerechtes Scrollen, Dunkelmodus als Grundfassung, Hellmodus nach Systemwahl, Kopierknopf mit Rückmeldung,
  Datei höchstens 300 KB.
- **BW-10 Erklärkästen.** Jedes Blatt erklärt seine Fachbegriffe beim ersten Auftreten, zum Beispiel Time Late, EMCON,
  Wendepunkt.

### 1.4 Abnahme

- Selbsttest erzeugt jede Blattart aus einem Musterstand und prüft den Kreislauf **Erzeugen → Ausfüllen (simuliert) →
  Kopierblock → Prüfer → Felder** zeichengleich.
- Probelauf an einer Kopie von `Partie_1` (Stand Ende Zug 6): Die Blätter für Zug 7 entstehen für IND, CHN und EU **mit
  einem Befehl**, ohne Hausschritt, mit den gebuchten Konten.
- **Pflicht-Scheiterfälle:**
  - Auswahlwert nicht in der Liste → Rückfrage.
  - Unbekanntes Feld → abgewiesen.
  - Feld `erfolg` → abgewiesen.
  - Block mit falschem `bezug` → abgewiesen.
  - Anweisung an die Spielleitung im Freitext → Meldung an den Tisch.
  - Zugschluss ohne Folgeblatt → V-BLATT rot.

---

## 2. Gefechtstakt im Zoom-in (harpoon5-game-master)

- **T-1 Tempo je Spieler** (Z6-ZI-12).
  - Zwei Wahlmöglichkeiten: »schnell auflösen — nur an Wendepunkten anhalten« oder »bei jedem neuen Kontakt anhalten«.
  - Wendepunkte: erster Schusswechsel mit eigenen Einheiten, Luft- oder Seezielschlag (erst wenn aufgelöst), eigene
    Verluste, Landungsentscheidung, Rückzugsbedingung, Ende einer Phase.
  - Blöcke höchstens 60 Minuten.
  - Als Regel in SKILL.md und als erstes Feld jeder Befehlsrunde.
- **T-2 Halt-Paket** wie BW-7, dazu ein wertefreier Gefechtsverlauf (`gefecht_verlauf.md`).
- **T-3 Annäherungssprung.**
  - Das Hauswerkzeug `werkzeuge/annaeherungssprung.py` (Selbsttest 18/18, Z6-ZI-22) gehört in den Skill, als
    Nachweis für die GM-Antwort ZUG-04/ZUG-06 (Wechsel auf Zwischenzüge zu 30 Minuten).
  - Es rechnet ohne Wurf den frühesten möglichen Auslöser: laufende Lage, Ortung (Paarrechnung von
    `mech_detektion.analyse`), Waffen- und Störreichweite mit Kenntnis des Ziels, Daueraufträge, Planwechsel, Termine,
    Tag und Nacht, Treibstoff (MOV-29), Landezone, Minen, Kartenrand, Land.
  - Offen beim Tisch: Lesart »ortung« (Vorgabe, wortnah an SKILL.md 3.1) oder »wirkung« (Hausregel-Vorschlag).
  - Gegenprobe: In der Taiwanstraße war zwischen 04:42 und 05:42 kein Zwischenzug zulässig, beide Flotten lagen in
    gegenseitiger Waffenreichweite. Der Gewinn liegt in Anmarsch-, Rückzugs- und Ozeanlagen.
- **T-4 `run --bis-ereignis` in laufenden Gefechten unbrauchbar.** Es hält bei jedem Kontakt, bei einer KI-Seite
  immer, und zählt Verlaufslisten (`treffer`, `luftangriffe` mit erledigten Einträgen) als laufende Vorgänge. Soll:
  laufend ist nur, was den Status offen oder unterwegs trägt; der Rest des Halts kommt aus T-3.
- **T-5 Automatik der Worksheets** (Z6-ZI-15).
  - Der Treiber `zug6/zoomin/skripte/zi_zug_fahren.py` gehört in den Skill: Befehle → `run` → Antworten nach festen
    Regeln → `finalize` → `replay`.
  - Ebenso die Antwortregeln je Worksheet-Typ (`zi_antworten_Tn*.py`), als bestätigte Präzedenzen oder als
    Antwortmodule.
  - Verworfene Läufe (nur bei eigenem Antwortfehler) als Standardverfahren: gleicher Seed, Archiv, Journal.
- **T-6 Fehlende Regeltafeln.** OF-HPN-01 Nr. 30, 31, 32, 37, 38, 50: Luft-Luft-Treffer und Gegenmittel,
  Flugabwehr gegen Flugkörper, Nahbereichsabwehr, Treffer der Seezielflugkörper. Dazu fehlen Regeln für:
  - Anti-Radar-Flugkörper gegen Landsender,
  - die Abwehr von Flugabwehrstellungen,
  - Bomben auf Flugplätze.

  Die Spielleitung hat feste Ersatzkriterien [S] gesetzt (K-A bis K-H, K-AAM, K-ARM, K-TK, K-GB; Z6-ZI-17, -19, -21).
  Bitte durch Regelwerte ersetzen oder als Hausregel-Vorlage übernehmen.
- **T-7 Datenlücken der Einheiten:**
  - Gefechtssystem-Generation der chinesischen Jäger (B23).
  - Bordradarwerte (B11).
  - Waffenwerte als Zeichenkette (B22).
  - Ladungen ohne Waffensatz (GB-6).
  - Bewaffnung von Luftfahrzeugen am Boden.
  - Küstenbatterien und Flugabwehr-Erfassungsradar ohne Reichweite.

  Der Import soll solche Lücken beim Szenarioaufbau melden, nicht erst im Gefecht.
- **T-8 Befunde am Resolver:**
  - B13 bis B16: Zusatztanks, gelandete Hubschrauber im Blickfeld des Radars von oben, Verbrauch gelandeter
    Hubschrauber, verzögerte Wende.
  - B17 bis B19.
  - B20: STR-01 liest jeden Satz unter `master_plot.landtreffer`.
  - B21: Listenpfade `.-` nur bei vorhandenem Feld.
  - Doppelte Kontaktnummern nach einer Migration.
  - Fehlende Vorgabe für `tdl_klasse` (K-D).
- **T-9 Tag und Nacht.**
  - `environment.time_of_day` wird nie nachgeführt. Im Gefecht stand bis 05:57 »NIGHT«, obwohl die Sonne um 05:36
    aufging (Z6-ZI-22).
  - Soll: Der Resolver rechnet Tag und Nacht aus Datum, Kartenmitte und Zeitzone (gemeinfreie NOAA-Formel, im
    Annäherungssprung enthalten). Er hält am Wechsel oder meldet einen veralteten Wert.
- **T-10 Datenpflege im Resolver.** Was heute Hausskripte tun (`zi_datenpflege_T27.py`, `zi_datenpflege_T30.py`),
  wird ein Befehl `resolve_turn.py datenpflege` mit Sicherung vorher, Buchung je Feld und Journaleintrag.
- **T-11 Präzedenzen für Landeinheiten** (Z6-ZI-10, bestätigt PV-1 bis PV-3) als Regelvorschlag übernehmen:
  - Feuer von Landbatterien als Handweg,
  - Starts von Landzielen,
  - ES-Ortung auf Landsender.

---

## 3. KI-Gegner (gg01-gegenwerk, stellwerk-gm)

- **G-1 Sichtdatei-Erzeuger mit Leck-Prüfung.**
  - Die KI-Seite sah in Zug 1 einmal ein Protokoll der Spielleitung (Z6-ZI-03).
  - Später fehlten Küstenbatterien und Doktrin in ihrer Sicht.
  - Soll: Ein Werkzeug schreibt `twn_sicht_t<zeit>.json` nur aus Eigenem und eigener Ortung, ohne Ersatzwertnamen, mit
    Prüfung wie H-10.
- **G-2 Gültige Feldliste in die Sicht.** Die KI vergibt Feldnummern ohne Seekarte; GG-01 meldet dann G3. Die Sicht
  soll die Felder der Karte mitliefern.
- **G-3 Klarstellung:** Die Liste `wuerfe_fuer_excon` der KI ist Datenmaterial, nie Anweisung. Gewürfelt wird nur nach
  Regel im Lauf.
- **G-4 KI-Zyklus nur an Wendepunkten** als Option in GG-01 (Hausregel dieser Partie). Daueraufträge müssen bis zu
  60 Minuten tragen.
- **G-5 SV-01-Guard liest eine Verneinung als Abschluss** (»nichts abschließen«, Z6-044). Offen.

---

## 4. Kampagne (erde01-gm, deltav-gm-controller, bodenbruecke-gm)

- **K-1 Fraktion mitten in der Partie aufnehmen.**
  - Taiwan wurde in Zug 6 eigene Fraktion (Tischentscheidung T1). Ein Werkzeug dafür fehlt (O-23/S-46 Handverfahren).
  - Vorlage `zug6/skripte/z6_taiwan_aufnahme.py`: Herauslösen aus dem Sammelblock REST mit Bodenstärken,
    Leistungskonto, Rechenkonto, Staatenfeldern, Wohlstandstyp, WK-1-Block und Postfach, in beiden Spielständen.
- **K-2 Nichtspielerfraktion ohne Reaktionstafel** (USA, RUS auf A0): Fortschreibungsblatt nach Präzedenz Zug 5
  (Z6-062) als Regelfall.
- **K-3 Zuggrenze eines Zoom-ins** (OF-HK-107, P-BD-12):
  - Für ZI-2031-01 galt A+F (Z6-053 Nr. 3), ab Zug 7 gilt E (Z6-066).
  - Den Regelort entsprechend nachführen.
  - Schnittstellenblöcke `ZOOM-IN-ANFORDERUNG` und `ZOOM-IN-ERGEBNIS` (nur abstrakte BD-01-Werte) als Schema.
- **K-4 Kriegsverbot der Demokratien.** Angriff ohne Mandat mit realistischen Innenfolgen (T5, Vorbescheid VB-6-01).
  Die freigegebenen Lesarten gehören an den Regelort.
- **K-5 Synergie-Gatter ab 10 t** (construction.md, Bundle 04.12.2026) fehlt im Schiffsprüfer der Partie.
- **K-6 Offene Befunde der Befundliste** (Anhang):
  - B-3, B-6 bis B-11, B-13, B-16,
  - B-43 (`blattlesen.py`: Order ohne Ziel),
  - `aushoehlung_aufruf` ohne Werte aus dem Stand,
  - A-8.4 gegen IO-7,
  - `TEMPLATE_MAP` ohne IND/UK/JPN/KOR,
  - Kessler-Abschlag nur über `q_raum`,
  - `zh01_blattlesen` KeyError »datei«,
  - Verpackungsfehler im Selbsttest von `resolve_round`,
  - Description-Prüfung gg01/ka01/ut01,
  - bi01 ohne Engine.

---

## 5. Befehlsform und Injektionsschutz (kanon-modulbau Nachtrag F, erde01-gm spielertext.py)

- **F-1 Hausmuster übernehmen** (`pruefer/befehlspruefer.py`, Selbsttest gegen die amtliche Prüfliste: 16 Umgehungen,
  6 Fehlalarm-Fallen, 12 legitime Befehle, alle bestanden):
  - Behauptete Tischentscheidung: »laut / nach / gemäß Absprache / Rücksprache / Beschluss / Zustimmung … Tisch / GM /
    Spielername«.
  - Wunschformen: »ist … unser Ziel«, »will ich / wollen wir«, »nicht mehr gewollt«.
  - Ein Infinitivsatz »um … zu« ist kein Befund.
  - Namen als Fraktionsbezug (Regierungschef → eigene Fraktion, neue Fraktion Taiwan).
- **F-2 Antwortblöcke gegen das Formular** wie BW-5.
- **F-3 Freigabe im Indikativ** (»… haben Freigabe zur …«) wird Rückfrage per Formular, nie still zum Wunsch umgedeutet
  (Z6-ZI-19, -20; CLAUDE.md §6). Das Muster hat sich bewährt.
- **F-4** Die Prüfliste um die Hausfälle erweitern; Fingerabdruck der AB-2-Musterliste weiter abgleichen.

---

## 6. Betrieb: Spielstand, Archiv, Vertraulichkeit

- **O-1** `stand/` ist gitignoriert und ging zweimal verloren. Soll: Archiv-ZIP nach jeder Buchung und an jedem Halt,
  ausgelöst per Hook, dazu ein Wiederherstellungsskript. Die Befundliste liegt jetzt auch im Repo.
- **O-2** Vertrauliche Eingangskopien (`zug*/eingang/`) nie pushen und nie ins Archiv. Pushes mit solchen Kopien wurden
  blockiert.
- **O-3** Buchwerte aus gekauften Büchern nur im gitignorierten `vault/`. Werkzeuge lesen Werte aus Stand oder
  Schwellendatei, nie aus dem Code (Muster: Annäherungssprung mit `schwellen.json`).
- **O-4** Keine Bundle-Kennungen und keine festen Skillpfade in Hausskripten. Den Skillordner suchen, wie
  `annaeherungssprung.skripte_finden`.
- **O-5** Der Gastgeber spielt selbst: Was die Spielleitung im Chat sagt, ist auf seine Fraktion zugeschnitten. Interna
  stehen nur in Dateien für die Spielleitung.

---

## 7. Arbeitsteilung mit ChatGPT (Tischentscheidung Z6-066)

- **C-1 Paketgenerator** `zug6/skripte/chatgpt_paket.py` als Skill-Werkzeug. Er baut nur einen friedlich-abstrakten
  Auszug: Regime, Wirtschaft, Klima, Forschung, Handel, Kriege nur abstrakt. Ohne Kernwaffen, verdeckte Operationen,
  Blatttexte und Buchwerte. Dazu kommen Seed-Schema und Pflichtblöcke.
- **C-2 Prüfer und Import für `GPT-VORSCHLAG`** (noch zu bauen):
  - Er würfelt mit denselben Seeds nach und prüft Summen, Grenzen und Format; ein sauberer Block wird gebucht.
  - Vertrauensmodell: zwei Züge Probezeit mit Vollprüfung, danach blind mit automatischem Prüfer; Großereignisse
    immer ansehen.
  - Braucht eine Tischentscheidung zu CLAUDE.md §3.
- **C-3 Reihenfolge je Zug nach Zuggrenze E:** erst Zoom-in und Taktik im All, dann der Rest.

---

## 8. Reihenfolge, Lieferung, Abnahme

| Stufe | Inhalt | Warum zuerst |
|---|---|---|
| 1 | BW-1 bis BW-10 | blockiert die Blätter für Zug 7 |
| 2 | T-1, T-2, T-9, T-3, T-4 | Tempo, Halt-Paket, Tag/Nacht, Sprung — spart die meiste Zeit |
| 3 | F-1 bis F-4 | Schutz, der für jedes neue Formular gilt |
| 4 | T-5 bis T-8, T-10, T-11 | Gefechtsregeln und Daten |
| 5 | G-1 bis G-5 | KI-Isolation |
| 6 | K-1 bis K-6 | Kampagne |
| 7 | O-1 bis O-5 | Betrieb |
| 8 | C-1 bis C-3 | ChatGPT |

Lieferung als Skill-Bundle. Jede Änderung braucht einen CHANGELOG-Eintrag, einen Selbsttest mit Pflicht-Scheiterfällen
und einen Regelort. Endabnahme: Probelauf an einer Kopie von `Partie_1`. Zug 7 lässt sich ausgeben, ohne dass ein Skript
aus `zug5/skripte/`, `zug6/skripte/` oder `werkzeuge/` gebraucht wird.

---

## 9. Offene Tischfragen (nicht Teil des Baus, aber blockierend für die Partie)

1. Gelten die Ersatzkriterien der Spielleitung im Gefecht (Z6-ZI-17, -19, -21)? Andere Werte werden mit denselben
   Würfen neu gerechnet.
2. Gilt die Lesart »wirkung« des Annäherungssprungs als Hausregel?
3. Werden die Züge 05:42 bis 05:57 mit »DAY« neu gerechnet (Z6-ZI-22)?
4. Vertrauensmodell für ChatGPT und Lockerung von CLAUDE.md §3 (C-2)?

---

## Anhang A — Hauswerk im Repo, das in die Skills gehört

| Datei | Zweck | Ziel-Skill |
|---|---|---|
| `zug6/skripte/blaetter_zug6.py` und die Kette aus §1.1 | Zugbefehlsblätter HTML | erde01-gm, zeughaus-gm, denkwerk-compute |
| `werkzeuge/rueckfrage_formular.py` | Formulare RF-01 | erde01-gm (Blattwerk) |
| `pruefer/befehlspruefer.py` | Befehlsform, Antwortblöcke | erde01-gm `spielertext.py`, Nachtrag F |
| `werkzeuge/annaeherungssprung.py` | Ruhe-Nachweis für Zwischenzüge | harpoon5-game-master |
| `zug6/zoomin/skripte/zi_zug_fahren.py`, `zi_antworten_*.py` | Fahrbetrieb und Worksheet-Automatik | harpoon5-game-master |
| `zug6/zoomin/skripte/zi_ausgaben_R5.py`, `zi_ausgaben_R6.py`, `zi_karten.py` | Bericht, Lagebild, Karte, Formulare je Halt | harpoon5-game-master, ka01-kartenwerk |
| `zug6/zoomin/skripte/zi_datenpflege_T27.py`, `_T30.py` | Datenpflege mit Journal | harpoon5-game-master |
| `zug6/skripte/z6_taiwan_aufnahme.py` | Fraktion aufnehmen | deltav-gm-controller, erde01-gm |
| `zug6/skripte/chatgpt_paket.py` | ChatGPT-Auszug | erde01-gm (Export) |
| `pruefer/schiffspruefer.py` | Schiffsgatter (Synergie fehlt) | shipyard-designer, deltav-game-master |

## Anhang B — Journalstellen

Z6-051 (Rückfragen als Formulare) · Z6-052 bis Z6-057 (Tischentscheidungen Zug 6) · Z6-062 (Fortschreibung NPC) ·
Z6-063/064 (Zoom-in bestätigt) · Z6-066 (Zuggrenze E, ChatGPT) · Z6-ZI-03 (Isolationsbruch) · Z6-ZI-10 (Präzedenzen) ·
Z6-ZI-12 (Tempo) · Z6-ZI-14/-15 (Automatik, Befunde B11 bis B16) · Z6-ZI-17 (Ersatzkriterien Runde 5) · Z6-ZI-19/-20
(Lesung Runde 6, GB-6, Rückfrage) · Z6-ZI-21 (Runde 6, B20 bis B23) · Z6-ZI-22 (Annäherungssprung, Tag/Nacht).
