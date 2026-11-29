# -*- coding: utf-8 -*-
"""ZI-2031-01 — Einheitenkatalog (Daten, keine Rechnung).

Herkunft der Mengen: stand/zug6/aufloesung/krieg/zoomin_anforderungspaket.json (kraefte_vorschlag.pakete),
von beiden Spielern bestaetigt (Journal Z6-063, Z6-064). Diese Datei ordnet die Mengen realen Klassen zu.

Regeln fuer jeden Eintrag (CLAUDE.md §3, Auftrag der Spielleitung 29.11.2026):
  * Klassenliste nach Tischentscheidung Z6-ZI-01 (Journal zug6/journal/journal_zug6.jsonl, 29.11.2026): Nr. 1 Klassen,
    Nr. 2 Fruehwarnung/Bordhubschrauber [S], Nr. 3 Indien mit HAUSWERTEN.
  * Harpoon-Spielwerte (Groessenklasse, DP, Fahrt, Sensoren, Waffenwerte, Reichweiten) stehen NIE in dieser Datei
    (Werte aus gekauften Buechern). `werteblock` nennt nur die Ueberschrift des Blatts im Werteblock
    zug6/zoomin/vault/zi_2031_01_stats.md (gitignoriert); skripte/zi_vault_werte.py liest es lokal aus.
  * `vault.query` ist der Name, unter dem die Vault die Klasse als Schluessel/Alias fuehren wuerde; `vault.book`
    das Buch, in dem sie nach Inventar steht (docs/sitrep_inventar.json, references/datenmodell.md des Repos
    Deepstatetech/schiffe) oder null, wenn kein Band sie fuehrt (dann bleibt die Klasse ohne Harpoon-Werte).
  * `bewaffnung_real` nennt nur Systembezeichnungen (oeffentlich, Guete C), keine Zahlen.
  * Jede Klassenwahl innerhalb der bestaetigten Menge ist ein VORSCHLAG der Spielleitung [S] (P4-121: der GM waehlt
    nicht); der Spieler bestaetigt oder aendert im Befehlsformular.
"""

OFFEN = "siehe vault/hpn_gamestate_werte.json (gitignoriert)"
WERTEBLOCK = "vault/zi_2031_01_stats.md"
Z6ZI01 = "Z6-ZI-01 Nr. 1"

# ---------------------------------------------------------------- CHINA (Spieler Andi), Lager ANGREIFER
CHN = [
    {"id": "CHN-DDG-1", "typ": "DDG", "klasse": "Type 055 [Renhai]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Jiangnan/Dalian; PLAN-Dienst seit 2020", "werteblock": "Type 055", "beleg": Z6ZI01,
     "bewaffnung_real": ["HHQ-9B (VLS)", "YJ-18 (VLS)", "130 mm", "HHQ-10", "Type 346B Radar"],
     "bordhubschrauber": {"klasse": "Z-9", "anzahl": 1, "werteblock": "Z-9C/D Dolphin", "marke": "[S] Z6-ZI-01 Nr. 2; Blatt nennt Z-9 (Alternativen Z-18F, Z-20)"},
     "rolle": "Flaggschiff Ueberwasserkampfgruppe (SAG)"},
    {"id": "CHN-DDG-2", "typ": "DDG", "klasse": "Type 052D [Luyang III]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Jiangnan/Dalian; seit 2014", "werteblock": "Type 052D", "beleg": Z6ZI01,
     "bewaffnung_real": ["HHQ-9B (VLS)", "YJ-18 (VLS)", "130 mm", "HHQ-10", "Type 346A Radar"],
     "bordhubschrauber": {"klasse": "Z-9C", "anzahl": 1, "werteblock": "Z-9C/D Dolphin", "marke": "[S] Blatt nennt Ka-28 oder Z-9C; Z-9C gewaehlt, weil nur dafuer ein Blatt vorliegt"},
     "rolle": "SAG"},
    {"id": "CHN-DDG-3", "typ": "DDG", "klasse": "Type 052D [Luyang III]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie CHN-DDG-2", "werteblock": "Type 052D", "beleg": Z6ZI01, "bewaffnung_real": ["wie CHN-DDG-2"],
     "bordhubschrauber": {"klasse": "Z-9C", "anzahl": 1, "werteblock": "Z-9C/D Dolphin", "marke": "[S] wie CHN-DDG-2"}, "rolle": "SAG"},
    {"id": "CHN-DDG-4", "typ": "DDG", "klasse": "Type 052D [Luyang III]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie CHN-DDG-2", "werteblock": "Type 052D", "beleg": Z6ZI01, "bewaffnung_real": ["wie CHN-DDG-2"],
     "bordhubschrauber": {"klasse": "Z-9C", "anzahl": 1, "werteblock": "Z-9C/D Dolphin", "marke": "[S] wie CHN-DDG-2"}, "rolle": "Geleit Landungsgruppe"},
    {"id": "CHN-FFG-1", "typ": "FFG", "klasse": "Type 054A [Jiangkai II]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Hudong/Huangpu; seit 2008", "werteblock": "Type 054A", "beleg": Z6ZI01,
     "bewaffnung_real": ["HHQ-16 (VLS)", "YJ-83", "76 mm", "Yu-8 (VLS)"],
     "bordhubschrauber": {"klasse": "Z-9C", "anzahl": 1, "werteblock": "Z-9C/D Dolphin", "marke": "[S] Blatt nennt Z-9C"}, "rolle": "Geleit Landungsgruppe (U-Jagd)"},
    {"id": "CHN-FFG-2", "typ": "FFG", "klasse": "Type 054A [Jiangkai II]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie CHN-FFG-1", "werteblock": "Type 054A", "beleg": Z6ZI01, "bewaffnung_real": ["wie CHN-FFG-1"],
     "bordhubschrauber": {"klasse": "Z-9C", "anzahl": 1, "werteblock": "Z-9C/D Dolphin", "marke": "[S] wie CHN-FFG-1"}, "rolle": "Geleit Landungsgruppe (U-Jagd)"},
    {"id": "CHN-LHD-1", "typ": "LHD", "klasse": "Type 075 [Yushen]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Hudong-Zhonghua; seit 2021", "werteblock": "Type 075", "beleg": Z6ZI01,
     "bewaffnung_real": ["HHQ-10", "30 mm"], "rolle": "Landungsgruppe; traegt die 12 Kampfhubschrauber Z-10",
     "bordhubschrauber": {"klasse": "Transporthubschrauber (Z-8/Z-18/Z-20)", "anzahl": None, "werteblock": None,
                          "marke": "OFFEN — Zahl und Werte der Transporthubschrauber nicht im Paket und ohne Blatt (Transportraum, Tisch)"},
     "lesart": "amphibisches Grossschiff als 'grosskampfschiff' gezaehlt (LW-01 kennt keine eigene Klasse) [S]"},
    {"id": "CHN-LPD-1", "typ": "LPD", "klasse": "Type 071 [Yuzhao]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Hudong-Zhonghua; seit 2007", "werteblock": "Type 071", "beleg": Z6ZI01,
     "bewaffnung_real": ["76 mm", "30 mm"], "rolle": "Landungsgruppe",
     "bordhubschrauber": {"klasse": "Transporthubschrauber (Z-8/Z-18)", "anzahl": None, "werteblock": None, "marke": "OFFEN wie CHN-LHD-1"},
     "lesart": "wie CHN-LHD-1 [S]"},
    {"id": "CHN-SS-1", "typ": "SSP", "klasse": "Type 039B [Yuan]", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "VR China, Wuchang/Jiangnan; AIP", "werteblock": "Type 039A/039B/039C", "beleg": Z6ZI01,
     "ausfuehrung": "039B [S] — Z6-ZI-01 nennt 2x Type 039A/B; Ausfuehrung bestaetigt der Spieler (Formular Z1v2)",
     "bewaffnung_real": ["Yu-6 533 mm", "YJ-82/YJ-18B (Rohrstart)"], "rolle": "Vorposten Strasse"},
    {"id": "CHN-SS-2", "typ": "SSP", "klasse": "Type 039B [Yuan]", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "wie CHN-SS-1", "werteblock": "Type 039A/039B/039C", "beleg": Z6ZI01,
     "ausfuehrung": "039B [S] wie CHN-SS-1", "bewaffnung_real": ["wie CHN-SS-1"], "rolle": "Vorposten Strasse"},
    {"id": "CHN-SSN-1", "typ": "SSN", "klasse": "Type 093A [Shang II]", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "VR China, Bohai; Kernantrieb", "werteblock": "Type 093A/09IIIA", "beleg": Z6ZI01,
     "bewaffnung_real": ["Yu-6/Yu-10 533 mm", "YJ-18B (Rohrstart)"], "rolle": "Vorposten Strasse / Jagd"},
]
CHN_LUFT = [
    {"id": "CHN-AIR-J16", "typ": "Mehrzweckkampfflugzeug", "klasse": "J-16", "anzahl": 24, "lw01": "kampfflugzeug",
     "herkunft": "VR China, Shenyang; PLAAF/PLANAF", "werteblock": "J-16", "beleg": Z6ZI01, "basis": "Flugplaetze Fujian (Raum Fuzhou)"},
    {"id": "CHN-AIR-J10C", "typ": "Jaeger", "klasse": "J-10C", "anzahl": 16, "lw01": "kampfflugzeug",
     "herkunft": "VR China, Chengdu", "werteblock": "J-10B/C Menglong", "beleg": Z6ZI01, "basis": "Flugplaetze Fujian (Raum Fuzhou)"},
    {"id": "CHN-AIR-J20", "typ": "Jaeger (Tarnkappe)", "klasse": "J-20", "anzahl": 8, "lw01": "kampfflugzeug",
     "herkunft": "VR China, Chengdu", "werteblock": "J-20 Mighty Dragon", "beleg": Z6ZI01, "basis": "Flugplaetze Fujian (Raum Fuzhou)"},
    {"id": "CHN-UAV-WL2", "typ": "Kampfdrohne MALE", "klasse": "Wing Loong II", "anzahl": 12, "lw01": "kampfdrohne",
     "herkunft": "VR China, AVIC Chengdu", "werteblock": "Wing Loong II", "beleg": Z6ZI01, "basis": "Flugplaetze Fujian (Raum Fuzhou)"},
    {"id": "CHN-UAV-CH4B", "typ": "Kampfdrohne MALE", "klasse": "CH-4B", "anzahl": 12, "lw01": "kampfdrohne",
     "herkunft": "VR China, CASC", "werteblock": "CH-4A/B", "beleg": Z6ZI01, "basis": "Flugplaetze Fujian (Raum Fuzhou)"},
    {"id": "CHN-HEL-Z10", "typ": "Kampfhubschrauber", "klasse": "Z-10", "anzahl": 12, "lw01": "kampfhubschrauber",
     "herkunft": "VR China, Changhe", "werteblock": "Z-10 Pi Li Huo", "beleg": Z6ZI01, "basis": "an Bord CHN-LHD-1"},
    {"id": "CHN-AEW-KJ500", "typ": "Fruehwarnflugzeug", "klasse": "KJ-500", "anzahl": 1, "lw01": None,
     "herkunft": "VR China, Shaanxi", "werteblock": "KJ-500", "beleg": "Z6-ZI-01 Nr. 2 [S]", "basis": "Flugplaetze Fujian (Raum Fuzhou)",
     "vorschlag": "Ergaenzung [S] ausserhalb des LW-01-Pakets (nicht in a_Z)"},
]
CHN_LAND = [
    {"id": "CHN-BDE-1", "typ": "amphibische kombinierte Brigade", "personal": 5000, "schuetzenpanzer": 75,
     "artillerie_rohr": 18, "gerät_real": ["ZBD-05 (amphibischer SPz)", "122-mm-Sfl-Haubitze auf ZBD-05-Fahrgestell (Bezeichnung zu pruefen)"],
     "herkunft": "Muster: amphibische kombinierte Brigaden der PLA-Gruppenarmeen am Taiwan-Schauplatz (Guete C)"},
    {"id": "CHN-BDE-2", "typ": "amphibische kombinierte Brigade", "personal": 5000, "schuetzenpanzer": 75,
     "artillerie_rohr": 18, "gerät_real": ["wie CHN-BDE-1"], "herkunft": "wie CHN-BDE-1"},
]

# ---------------------------------------------------------------- INDIEN (Spieler Jakob), Lager ANGREIFER — HAUSWERTE (Z6-ZI-01 Nr. 3)
HAUSWERT = "HAUSWERT nach Z6-ZI-01 Nr. 3 (Vault kennt Indien nur 1984; Interessenkonflikt im Journal vermerkt)"
IND = [
    {"id": "IND-CV-1", "typ": "CV", "klasse": "Vikrant (IAC-1, Indigenous Aircraft Carrier)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Indien, Cochin Shipyard; Dienst seit 2022", "werteblock": "Vikrant (IAC-1)", "beleg": Z6ZI01, "wertequelle": HAUSWERT,
     "bewaffnung_real": ["Barak-8 (MRSAM)", "AK-630 30 mm"], "rolle": "Traeger der 16 Kampfflugzeuge",
     "bordhubschrauber": {"klasse": "MH-60R", "anzahl": 2, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] Z6-ZI-01 Nr. 2; Blatt wie S-70C(M) laut Hauswert"},
     "warnung": "Die Vikrant von 1961 (Ex-UK Majestic, SITREP 66) wird NICHT verwendet",
     "lesart": "Traeger zaehlt als einer der 3 grosskampfschiffe (LW-01 kennt keine Traegerklasse; ein 4. Rumpf ergaebe a_Z see 0,1129 > a 0,1)"},
    {"id": "IND-DDG-1", "typ": "DDG", "klasse": "Visakhapatnam (Project 15B)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Indien, Mazagon Dock; seit 2021", "werteblock": "Visakhapatnam (Project 15B)", "beleg": Z6ZI01, "wertequelle": HAUSWERT,
     "bewaffnung_real": ["BrahMos (VLS)", "Barak-8 (VLS)", "127 mm (real; Hauswert fuehrt Ersatzgeschuetz)", "AK-630", "RBU-6000", "533-mm-Torpedorohre"],
     "bordhubschrauber": {"klasse": "MH-60R", "anzahl": 2, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] Hauswert-Blatt nennt 2 MH-60R/Sea King; MH-60R gewaehlt"},
     "rolle": "Geleit Traegergruppe"},
    {"id": "IND-FFG-1", "typ": "FFG", "klasse": "Nilgiri (Project 17A)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Indien, Mazagon Dock/GRSE; seit 2025", "werteblock": "Nilgiri (Project 17A)", "beleg": Z6ZI01, "wertequelle": HAUSWERT,
     "bewaffnung_real": ["BrahMos (VLS)", "Barak-8 (VLS)", "76 mm"], "rolle": "Geleit Traegergruppe (U-Jagd)",
     "bordhubschrauber": {"klasse": "MH-60R", "anzahl": 1, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] laut Hauswert-Blatt"},
     "warnung": "Die Nilgiri-Klasse von 1972 (Leander, SITREP 66) wird NICHT verwendet"},
    {"id": "IND-SS-1", "typ": "SS", "klasse": "Kalvari (Scorpene, Project 75)", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "Indien/Frankreich, Mazagon Dock (Naval Group); seit 2017", "werteblock": "Kalvari (Scorpène)", "beleg": Z6ZI01, "wertequelle": HAUSWERT,
     "bewaffnung_real": ["SM39 Exocet", "533-mm-Torpedos"], "rolle": "Vorposten"},
]
IND_LUFT = [
    {"id": "IND-AIR-MIG29K", "typ": "Traegerkampfflugzeug", "klasse": "MiG-29K", "anzahl": 16, "lw01": "kampfflugzeug",
     "herkunft": "Russland (MiG), Indian Navy seit 2010", "werteblock": "MiG-29K", "beleg": Z6ZI01, "basis": "an Deck IND-CV-1"},
    {"id": "IND-AEW-KA31", "typ": "Fruehwarnhubschrauber", "klasse": "Ka-31", "anzahl": 2, "lw01": None,
     "herkunft": "Russland (Kamov), Indian Navy", "werteblock": "Ka-31", "beleg": "Z6-ZI-01 Nr. 2 [S]", "basis": "an Deck IND-CV-1",
     "vorschlag": "Ergaenzung [S] ausserhalb des LW-01-Pakets (nicht in a_Z)"},
]
IND_LAND = [
    {"id": "IND-AMPH-1", "typ": "amphibischer Verband", "personal": 2000,
     "gerät_real": ["leichte Infanterie, Gerät offen (Paket fuehrt nur Personal)"],
     "herkunft": "Muster: 91. Infanteriebrigade (amphibisch) der Indian Army (Guete C)"},
]

# ---------------------------------------------------------------- TAIWAN (KI A2), Lager TAIWAN
TWN = [
    {"id": "TWN-DDG-1", "typ": "DDG", "klasse": "Kee Lung (ex-US Kidd)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "USA (Ingalls), ROCN seit 2005", "werteblock": "Ex-US Kidd", "beleg": Z6ZI01,
     "bewaffnung_real": ["SM-2 Block IIIA", "Harpoon", "127 mm Mk45", "Phalanx"],
     "bordhubschrauber": {"klasse": "S-70C(M)", "anzahl": 1, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] Blatt: Hubschrauber nur auf der Kee Lung (Lesart: Typschiff)"},
     "rolle": "Flugabwehrschirm"},
    {"id": "TWN-DDG-2", "typ": "DDG", "klasse": "Kee Lung (ex-US Kidd)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie TWN-DDG-1", "werteblock": "Ex-US Kidd", "beleg": Z6ZI01, "bewaffnung_real": ["wie TWN-DDG-1"],
     "bordhubschrauber": {"klasse": None, "anzahl": 0, "werteblock": None, "marke": "[S] Lesart des Blatts »Kee Lung only«"},
     "rolle": "Flugabwehrschirm"},
    {"id": "TWN-FFG-1", "typ": "FFG", "klasse": "Cheng Kung (Kuang Hua I, Perry-Bau)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Taiwan, China Shipbuilding Corp.; seit 1993", "werteblock": "Kuang Hua I", "beleg": Z6ZI01,
     "bewaffnung_real": ["SM-1MR", "Hsiung Feng II", "76 mm", "Phalanx"],
     "bordhubschrauber": {"klasse": "S-70C", "anzahl": 1, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] laut Blatt"}, "rolle": "Seezielkampf"},
    {"id": "TWN-FFG-2", "typ": "FFG", "klasse": "Cheng Kung (Kuang Hua I, Perry-Bau)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie TWN-FFG-1", "werteblock": "Kuang Hua I", "beleg": Z6ZI01, "bewaffnung_real": ["wie TWN-FFG-1"],
     "bordhubschrauber": {"klasse": "S-70C", "anzahl": 1, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] laut Blatt"}, "rolle": "Seezielkampf"},
    {"id": "TWN-FF-1", "typ": "FF", "klasse": "Kang Ding (La Fayette)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Frankreich (DCN), ROCN seit 1996", "werteblock": "Kang Ding", "beleg": Z6ZI01,
     "bewaffnung_real": ["Hsiung Feng II", "Sea Chaparral", "76 mm", "Phalanx"],
     "bordhubschrauber": {"klasse": "S-70C(M)", "anzahl": 1, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] laut Blatt"}, "rolle": "U-Jagd/Seezielkampf"},
    {"id": "TWN-FF-2", "typ": "FF", "klasse": "Kang Ding (La Fayette)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie TWN-FF-1", "werteblock": "Kang Ding", "beleg": Z6ZI01, "bewaffnung_real": ["wie TWN-FF-1"],
     "bordhubschrauber": {"klasse": "S-70C(M)", "anzahl": 1, "werteblock": "S-70C(M) Sheng Ying", "marke": "[S] laut Blatt"}, "rolle": "U-Jagd/Seezielkampf"},
    {"id": "TWN-SS-1", "typ": "SS", "klasse": "Hai Kun (Narwhal)", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "Taiwan, CSBC; Erprobung ab 2025, Dienst bis 2031 angenommen (Guete C)", "werteblock": "Hai Kun", "beleg": Z6ZI01,
     "bewaffnung_real": ["Mk48 Mod 6AT", "UGM-84L Harpoon"], "rolle": "Sperre Strasse"},
    {"id": "TWN-SS-2", "typ": "SS", "klasse": "Hai Lung (Zwaardvis mod)", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "Niederlande (RDM), ROCN seit 1987", "werteblock": "Netherlands Mod Zwaardvis", "beleg": Z6ZI01,
     "bewaffnung_real": ["SUT"], "rolle": "Sperre Nord"},
]
TWN_LUFT = [
    {"id": "TWN-AIR-F16B70", "typ": "Mehrzweckkampfflugzeug", "klasse": "F-16 Block 70", "anzahl": 20, "lw01": "kampfflugzeug",
     "herkunft": "USA (Lockheed Martin), ROCAF", "werteblock": "F-16CM/DM (Block 70)", "beleg": Z6ZI01, "basis": "Hualien",
     "vorschlag": "Basis [S]"},
    {"id": "TWN-AIR-M2000", "typ": "Jaeger", "klasse": "Mirage 2000-5Ei/Di", "anzahl": 8, "lw01": "kampfflugzeug",
     "herkunft": "Frankreich (Dassault), ROCAF seit 1997", "werteblock": "Mirage 2000-5Ei/Di", "beleg": Z6ZI01, "basis": "Hsinchu"},
    {"id": "TWN-AIR-FCK1", "typ": "Jaeger", "klasse": "F-CK-1 Ching-Kuo", "anzahl": 8, "lw01": "kampfflugzeug",
     "herkunft": "Taiwan (AIDC)", "werteblock": "F-CK-1A/B Ching-Kuo", "beleg": Z6ZI01, "basis": "Taichung (Ching Chuan Kang)"},
    {"id": "TWN-HEL-AH64", "typ": "Kampfhubschrauber", "klasse": "AH-64E Sky Eagle", "anzahl": 8, "lw01": "kampfhubschrauber",
     "herkunft": "USA (Boeing), ROCA seit 2013", "werteblock": "AH-64E Sky Eagle", "beleg": Z6ZI01, "basis": "Raum Taoyuan (Heeresflieger)"},
    {"id": "TWN-AEW-E2K", "typ": "Fruehwarnflugzeug", "klasse": "E-2K Hawkeye", "anzahl": 1, "lw01": None,
     "herkunft": "USA (Northrop Grumman), ROCAF", "werteblock": "E-2T/K Hawkeye", "beleg": "Z6-ZI-01 Nr. 2 [S]", "basis": "Hualien",
     "vorschlag": "Ergaenzung [S] ausserhalb des LW-01-Pakets; Heimatbasis Pingtung liegt ausserhalb der Karte, Basis Hualien [S]"},
]
TWN_LAND = [
    {"id": "TWN-BDE-1", "typ": "Kuestenverteidigungsbrigade", "personal": 5000, "kampfpanzer": 40, "artillerie_raketen": 12,
     "gerät_real": ["M1A2T (Zulauf 2024-2026) — Typzuordnung Vorschlag [S]", "RT-2000 Thunderbolt"],
     "herkunft": "Muster: Kuestenverteidigung Nordtaiwan (6. Armeekorps), Guete C"},
]

NICHT_IM_PAKET = [
    "TWN Kuestenflugkoerperbatterien (Hsiung Feng II/III) — LW-01 fuehrt kein Feld; nur durch den Tisch (Werteblock nennt Saetze, Bodentruppen laufen ueber BD-01)",
    "TWN bodengebundene Flugabwehr (Tien Kung III) — wie oben",
    "Feste Sensoren beider Seiten (Kuestenradar, Fruehwarnradar Leshan, chinesische Kuestenradare) — keine LW-01-Einheit; Tischfrage",
    "Transportraum: CHN 10 000 Mann/150 SPz/36 Rohre passen nicht auf Type 075 + Type 071; IND 2 000 Mann ohne eigenes Landungsschiff — Tischfrage (Werteblock fuehrt ein Blatt Type 072A/B LST; ob LST ausserhalb a_Z mitfahren, entscheidet der Tisch)",
    "Tanker und Seeaufklaerer — nicht im Paket. (AEW und Bordhubschrauber: Z6-ZI-01 Nr. 2, als [S] ergaenzt)",
]
