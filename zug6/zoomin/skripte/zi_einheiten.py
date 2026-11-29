# -*- coding: utf-8 -*-
"""ZI-2031-01 — Einheitenkatalog (Daten, keine Rechnung).

Herkunft der Mengen: stand/zug6/aufloesung/krieg/zoomin_anforderungspaket.json (kraefte_vorschlag.pakete),
von beiden Spielern bestaetigt (Journal Z6-063, Z6-064). Diese Datei ordnet die Mengen realen Klassen zu.

Regeln fuer jeden Eintrag (CLAUDE.md §3, Auftrag der Spielleitung 29.11.2026):
  * Harpoon-Spielwerte (Groessenklasse, DP, Fahrt, Sensoren, Waffenwerte, Reichweiten) fuehrt der Skill
    harpoon5-game-master NICHT (er enthaelt nur Regeln und Tafeln). Alle diese Werte stehen als "offen" und kommen
    aus der harpoon-vault (Schluessel `vault`, Befehle in vault_abfrage.txt).
  * `vault.query` ist der Name, unter dem die Vault die Klasse als Schluessel/Alias fuehren wuerde; `vault.book`
    das Buch, in dem sie nach Inventar steht (docs/sitrep_inventar.json, references/datenmodell.md des Repos
    Deepstatetech/schiffe) oder null, wenn kein Band sie fuehrt (dann bleibt die Klasse ohne Harpoon-Werte).
  * `bewaffnung_real` nennt nur Systembezeichnungen (oeffentlich, Guete C), keine Zahlen.
  * Jede Klassenwahl innerhalb der bestaetigten Menge ist ein VORSCHLAG der Spielleitung [S] (P4-121: der GM waehlt
    nicht); der Spieler bestaetigt oder aendert im Befehlsformular.
"""

OFFEN = "offen (Vault)"

# ---------------------------------------------------------------- CHINA (Spieler Andi), Lager ANGREIFER
CHN = [
    {"id": "CHN-DDG-1", "typ": "DDG", "klasse": "Type 055 [Renhai]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Jiangnan/Dalian; PLAN-Dienst seit 2020", "vault": {"kind": "ship", "query": "Type 055", "book": "chinas_navy"},
     "bewaffnung_real": ["HHQ-9B (VLS)", "YJ-18 (VLS)", "YJ-21 (VLS, Zuordnung offen)", "H/PJ-38 130 mm", "HHQ-10", "Type 346B Radar"],
     "rolle": "Flaggschiff Ueberwasserkampfgruppe (SAG)"},
    {"id": "CHN-DDG-2", "typ": "DDG", "klasse": "Type 052D [Luyang III]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Jiangnan/Dalian; seit 2014", "vault": {"kind": "ship", "query": "Type 052D", "book": "chinas_navy"},
     "bewaffnung_real": ["HHQ-9B (VLS)", "YJ-18 (VLS)", "H/PJ-45 130 mm", "HHQ-10", "Type 346A Radar"], "rolle": "SAG"},
    {"id": "CHN-DDG-3", "typ": "DDG", "klasse": "Type 052D [Luyang III]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie CHN-DDG-2", "vault": {"kind": "ship", "query": "Type 052D", "book": "chinas_navy"},
     "bewaffnung_real": ["wie CHN-DDG-2"], "rolle": "SAG"},
    {"id": "CHN-DDG-4", "typ": "DDG", "klasse": "Type 052D [Luyang III]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie CHN-DDG-2", "vault": {"kind": "ship", "query": "Type 052D", "book": "chinas_navy"},
     "bewaffnung_real": ["wie CHN-DDG-2"], "rolle": "Geleit Landungsgruppe"},
    {"id": "CHN-FFG-1", "typ": "FFG", "klasse": "Type 054A [Jiangkai II]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Hudong/Huangpu; seit 2008", "vault": {"kind": "ship", "query": "Type 054A", "book": "chinas_navy"},
     "bewaffnung_real": ["HHQ-16 (VLS)", "YJ-83", "76 mm", "Yu-8 (VLS)"], "rolle": "Geleit Landungsgruppe (U-Jagd)"},
    {"id": "CHN-FFG-2", "typ": "FFG", "klasse": "Type 054A [Jiangkai II]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie CHN-FFG-1", "vault": {"kind": "ship", "query": "Type 054A", "book": "chinas_navy"},
     "bewaffnung_real": ["wie CHN-FFG-1"], "rolle": "Geleit Landungsgruppe (U-Jagd)"},
    {"id": "CHN-LHD-1", "typ": "LHD", "klasse": "Type 075 [Yushen]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Hudong-Zhonghua; seit 2021", "vault": {"kind": "ship", "query": "Type 075", "book": "chinas_navy"},
     "bewaffnung_real": ["HHQ-10", "H/PJ-11 30 mm"], "rolle": "Landungsgruppe; traegt die 12 Kampfhubschrauber",
     "lesart": "amphibisches Grossschiff als 'grosskampfschiff' gezaehlt (LW-01 kennt keine eigene Klasse) [S]"},
    {"id": "CHN-LPD-1", "typ": "LPD", "klasse": "Type 071 [Yuzhao]", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "VR China, Hudong-Zhonghua; seit 2007", "vault": {"kind": "ship", "query": "Type 071", "book": "chinas_navy"},
     "bewaffnung_real": ["76 mm", "AK-630 30 mm"], "rolle": "Landungsgruppe",
     "lesart": "wie CHN-LHD-1 [S]"},
    {"id": "CHN-SS-1", "typ": "SSP", "klasse": "Type 039B [Yuan]", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "VR China, Wuchang/Jiangnan; AIP", "vault": {"kind": "ship", "query": "Yuan", "book": "chinas_navy"},
     "bewaffnung_real": ["Yu-6 533 mm", "YJ-82 (Rohrstart)"], "rolle": "Vorposten Strasse"},
    {"id": "CHN-SS-2", "typ": "SSP", "klasse": "Type 039B [Yuan]", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "wie CHN-SS-1", "vault": {"kind": "ship", "query": "Yuan", "book": "chinas_navy"},
     "bewaffnung_real": ["wie CHN-SS-1"], "rolle": "Vorposten Strasse"},
    {"id": "CHN-SS-3", "typ": "SSP", "klasse": "Type 039B [Yuan]", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "wie CHN-SS-1", "vault": {"kind": "ship", "query": "Yuan", "book": "chinas_navy"},
     "bewaffnung_real": ["wie CHN-SS-1"], "rolle": "Vorposten Strasse"},
]
CHN_LUFT = [
    {"id": "CHN-AIR-J16", "typ": "Mehrzweckkampfflugzeug", "klasse": "J-16", "anzahl": 24, "lw01": "kampfflugzeug",
     "herkunft": "VR China, Shenyang; PLAAF/PLANAF", "vault": {"kind": "aircraft", "query": "J-16", "book": "chinas_navy"},
     "basis": "Flugplaetze Fujian (Raum Fuzhou)", "vorschlag": "Typenmischung Vorschlag [S]"},
    {"id": "CHN-AIR-J10C", "typ": "Jaeger", "klasse": "J-10C", "anzahl": 12, "lw01": "kampfflugzeug",
     "herkunft": "VR China, Chengdu", "vault": {"kind": "aircraft", "query": "J-10C", "book": "chinas_navy"},
     "basis": "Flugplaetze Fujian (Raum Fuzhou)", "vorschlag": "Typenmischung Vorschlag [S]"},
    {"id": "CHN-AIR-J20", "typ": "Jaeger (Tarnkappe)", "klasse": "J-20A", "anzahl": 12, "lw01": "kampfflugzeug",
     "herkunft": "VR China, Chengdu", "vault": {"kind": "aircraft", "query": "J-20", "book": "chinas_navy"},
     "basis": "Flugplaetze Fujian (Raum Fuzhou)", "vorschlag": "Typenmischung Vorschlag [S]"},
    {"id": "CHN-UAV-GJ2", "typ": "Kampfdrohne MALE", "klasse": "GJ-2 (Wing Loong II)", "anzahl": 24, "lw01": "kampfdrohne",
     "herkunft": "VR China, AVIC Chengdu", "vault": {"kind": "aircraft", "query": "GJ-2", "book": "chinas_navy"},
     "basis": "Flugplaetze Fujian (Raum Fuzhou)", "vorschlag": "Typ Vorschlag [S]"},
    {"id": "CHN-HEL-Z10", "typ": "Kampfhubschrauber", "klasse": "Z-10", "anzahl": 12, "lw01": "kampfhubschrauber",
     "herkunft": "VR China, Changhe", "vault": {"kind": "aircraft", "query": "Z-10", "book": "chinas_navy"},
     "basis": "an Bord CHN-LHD-1", "vorschlag": "Typ Vorschlag [S]"},
]
CHN_LAND = [
    {"id": "CHN-BDE-1", "typ": "amphibische kombinierte Brigade", "personal": 5000, "schuetzenpanzer": 75,
     "artillerie_rohr": 18, "gerät_real": ["ZBD-05 (amphibischer SPz)", "122-mm-Sfl-Haubitze auf ZBD-05-Fahrgestell (Bezeichnung zu pruefen)"],
     "herkunft": "Muster: amphibische kombinierte Brigaden der PLA-Gruppenarmeen am Taiwan-Schauplatz (Guete C)"},
    {"id": "CHN-BDE-2", "typ": "amphibische kombinierte Brigade", "personal": 5000, "schuetzenpanzer": 75,
     "artillerie_rohr": 18, "gerät_real": ["wie CHN-BDE-1"], "herkunft": "wie CHN-BDE-1"},
]

# ---------------------------------------------------------------- INDIEN (Spieler Jakob), Lager ANGREIFER
IND = [
    {"id": "IND-CV-1", "typ": "CV", "klasse": "Vikrant (IAC-1, Indigenous Aircraft Carrier)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Indien, Cochin Shipyard; Dienst seit 2022", "vault": {"kind": "ship", "query": "Vikrant", "book": None},
     "bewaffnung_real": ["Barak-8 (MRSAM)", "AK-630 30 mm", "OTO 76 mm"], "rolle": "Traeger der 16 Kampfflugzeuge",
     "warnung": "Vault-Treffer 'Vikrant' in sitrep_66 ist die ALTE Vikrant (Ex-UK Majestic CV, 1961-1997) — NICHT verwenden",
     "lesart": "Traeger zaehlt als einer der 3 grosskampfschiffe (LW-01 kennt keine Traegerklasse; ein 4. Rumpf ergaebe a_Z see 0,1129 > a 0,1)"},
    {"id": "IND-DDG-1", "typ": "DDG", "klasse": "Visakhapatnam (Project 15B)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Indien, Mazagon Dock; seit 2021", "vault": {"kind": "ship", "query": "Visakhapatnam", "book": None},
     "bewaffnung_real": ["BrahMos (VLS)", "Barak-8 (VLS)", "OTO 127 mm", "AK-630"], "rolle": "Geleit Traegergruppe"},
    {"id": "IND-FFG-1", "typ": "FFG", "klasse": "Nilgiri (Project 17A)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Indien, Mazagon Dock/GRSE; seit 2025", "vault": {"kind": "ship", "query": "Project 17A", "book": None},
     "bewaffnung_real": ["BrahMos (VLS)", "Barak-8 (VLS)", "76 mm"], "rolle": "Geleit Traegergruppe (U-Jagd)",
     "warnung": "Vault-Treffer 'Nilgiri' in sitrep_66 ist die ALTE Nilgiri-Klasse (UK Leander Broad Beam) — NICHT verwenden"},
    {"id": "IND-SS-1", "typ": "SS", "klasse": "Kalvari (Scorpene, Project 75)", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "Indien/Frankreich, Mazagon Dock (Naval Group); seit 2017", "vault": {"kind": "ship", "query": "Scorpene", "book": None},
     "bewaffnung_real": ["SM39 Exocet", "Varunastra/SUT-Nachfolger 533 mm (Bestueckung offen)"], "rolle": "Vorposten"},
]
IND_LUFT = [
    {"id": "IND-AIR-MIG29K", "typ": "Traegerkampfflugzeug", "klasse": "MiG-29K", "anzahl": 16, "lw01": "kampfflugzeug",
     "herkunft": "Russland (MiG), Indian Navy seit 2010", "vault": {"kind": "aircraft", "query": "MiG-29K", "book": "russias_aircraft"},
     "basis": "an Deck IND-CV-1",
     "vorschlag": "Typ Vorschlag [S]; Alternative Rafale M (Vault: 'Rafale M', Buch offen) — Indien bestellte 26 Rafale M 2025, Zulauf vor 2031 moeglich, nicht belegt"},
]
IND_LAND = [
    {"id": "IND-AMPH-1", "typ": "amphibischer Verband", "personal": 2000,
     "gerät_real": ["leichte Infanterie, Gerät offen (Paket fuehrt nur Personal)"],
     "herkunft": "Muster: 91. Infanteriebrigade (amphibisch) der Indian Army (Guete C)"},
]

# ---------------------------------------------------------------- TAIWAN (KI A2), Lager TAIWAN
TWN = [
    {"id": "TWN-DDG-1", "typ": "DDG", "klasse": "Kee Lung (ex-US Kidd)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "USA (Ingalls), ROCN seit 2005", "vault": {"kind": "ship", "query": "Ex-US Kidd DDG (Kee Lung)", "book": "sitrep_68"},
     "bewaffnung_real": ["SM-2 Block IIIA", "Harpoon", "127 mm Mk45", "Phalanx"], "rolle": "Flugabwehrschirm"},
    {"id": "TWN-DDG-2", "typ": "DDG", "klasse": "Kee Lung (ex-US Kidd)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie TWN-DDG-1", "vault": {"kind": "ship", "query": "Ex-US Kidd DDG (Kee Lung)", "book": "sitrep_68"},
     "bewaffnung_real": ["wie TWN-DDG-1"], "rolle": "Flugabwehrschirm"},
    {"id": "TWN-FFG-1", "typ": "FFG", "klasse": "Cheng Kung (Kuang Hua I, Perry-Bau)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Taiwan, China Shipbuilding Corp.; seit 1993", "vault": {"kind": "ship", "query": "Kuang Hua I FFG (Cheng Kung)", "book": "sitrep_68"},
     "bewaffnung_real": ["SM-1MR", "Hsiung Feng II", "Hsiung Feng III", "76 mm", "Phalanx"], "rolle": "Seezielkampf"},
    {"id": "TWN-FFG-2", "typ": "FFG", "klasse": "Cheng Kung (Kuang Hua I, Perry-Bau)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie TWN-FFG-1", "vault": {"kind": "ship", "query": "Kuang Hua I FFG (Cheng Kung)", "book": "sitrep_68"},
     "bewaffnung_real": ["wie TWN-FFG-1"], "rolle": "Seezielkampf"},
    {"id": "TWN-FF-1", "typ": "FF", "klasse": "Kang Ding (La Fayette)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "Frankreich (DCN), ROCN seit 1996", "vault": {"kind": "ship", "query": "Kang Ding FF", "book": "sitrep_68"},
     "bewaffnung_real": ["Hsiung Feng II", "Sea Chaparral bzw. Nachfolger (Stand offen)", "76 mm", "Phalanx"], "rolle": "U-Jagd/Seezielkampf"},
    {"id": "TWN-FF-2", "typ": "FF", "klasse": "Kang Ding (La Fayette)", "anzahl": 1, "lw01": "grosskampfschiff",
     "herkunft": "wie TWN-FF-1", "vault": {"kind": "ship", "query": "Kang Ding FF", "book": "sitrep_68"},
     "bewaffnung_real": ["wie TWN-FF-1"], "rolle": "U-Jagd/Seezielkampf"},
    {"id": "TWN-SS-1", "typ": "SS", "klasse": "Hai Kun (Narwhal)", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "Taiwan, CSBC; Erprobung ab 2025, Dienst bis 2031 angenommen (Guete C)", "vault": {"kind": "ship", "query": "Hai Kun SS", "book": "sitrep_68"},
     "bewaffnung_real": ["Mk48 Mod 6AT"], "rolle": "Sperre Strasse"},
    {"id": "TWN-SS-2", "typ": "SS", "klasse": "Hai Lung (Zwaardvis-Bau)", "anzahl": 1, "lw01": "u_boot",
     "herkunft": "Niederlande (RDM), ROCN seit 1987", "vault": {"kind": "ship", "query": "Netherlands Mod Zwaardvis SS (Hai Lung)", "book": "sitrep_68"},
     "bewaffnung_real": ["SUT Mod 2", "UGM-84L Harpoon (Stand offen)"], "rolle": "Sperre Nord"},
]
TWN_LUFT = [
    {"id": "TWN-AIR-F16V", "typ": "Mehrzweckkampfflugzeug", "klasse": "F-16V (F-16A/B Block 20, Kampfwertsteigerung)", "anzahl": 16,
     "lw01": "kampfflugzeug", "herkunft": "USA (Lockheed Martin), Kampfwertsteigerung ROCAF",
     "vault": {"kind": "aircraft", "query": "F-16A/B Fighting Falcon Block 20", "book": "sitrep_68"}, "basis": "Hualien",
     "vorschlag": "Mischung proportional QT-3 (140:54:127) [S]"},
    {"id": "TWN-AIR-M2000", "typ": "Jaeger", "klasse": "Mirage 2000-5Ei/Di", "anzahl": 6, "lw01": "kampfflugzeug",
     "herkunft": "Frankreich (Dassault), ROCAF seit 1997", "vault": {"kind": "aircraft", "query": "Mirage 2000-5Ei/Di", "book": "sitrep_68"},
     "basis": "Hsinchu", "vorschlag": "wie oben [S]"},
    {"id": "TWN-AIR-FCK1", "typ": "Jaeger", "klasse": "F-CK-1C/D Ching-Kuo", "anzahl": 14, "lw01": "kampfflugzeug",
     "herkunft": "Taiwan (AIDC)", "vault": {"kind": "aircraft", "query": "F-CK-1A/B Ching-Kuo", "book": "sitrep_68"},
     "basis": "Taichung (Ching Chuan Kang)", "vorschlag": "wie oben [S]"},
    {"id": "TWN-HEL-AH64", "typ": "Kampfhubschrauber", "klasse": "AH-64E Sky Eagle", "anzahl": 8, "lw01": "kampfhubschrauber",
     "herkunft": "USA (Boeing), ROCA seit 2013 (QT-6)", "vault": {"kind": "aircraft", "query": "AH-64E Sky Eagle", "book": "sitrep_68"},
     "basis": "Raum Taoyuan (Heeresflieger)"},
]
TWN_LAND = [
    {"id": "TWN-BDE-1", "typ": "Kuestenverteidigungsbrigade", "personal": 5000, "kampfpanzer": 40, "artillerie_raketen": 12,
     "gerät_real": ["M1A2T (Zulauf 2024-2026) — Typzuordnung Vorschlag [S]", "RT-2000 Thunderbolt (QT-5)"],
     "herkunft": "Muster: Kuestenverteidigung Nordtaiwan (6. Armeekorps), Guete C"},
]

NICHT_IM_PAKET = [
    "TWN Kuestenflugkoerperbatterien (Hsiung Feng II/III, Harpoon HCDS; Vault sitrep_68 Annex D1a) — LW-01 fuehrt kein Feld; nur durch den Tisch",
    "TWN bodengebundene Flugabwehr (Tien Kung I-IV) — wie oben",
    "Feste Sensoren beider Seiten (Kuestenradar, Fruehwarnradar Leshan 'SRP', chinesische Kuestenradare) — keine LW-01-Einheit; Tischfrage",
    "Bordhubschrauber (z. B. MH-60R, S-70C, Z-9/Ka-28) — LW-01 zaehlt sie nicht; Tischfrage, ob sie als Teil des Schiffs mitfahren",
    "Transportraum: CHN 10 000 Mann/150 SPz/36 Rohre passen nicht auf Type 075 + Type 071; IND 2 000 Mann ohne eigenes Landungsschiff (Jalashwa waere 4. Rumpf) — Tischfrage (Ro-Ro-Faehren/Type 072A ausserhalb a_Z?)",
    "Tanker, AEW (KJ-500, E-2T/K, Ka-31), Seeaufklaerer — nicht im Paket",
]
