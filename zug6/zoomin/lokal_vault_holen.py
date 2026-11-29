#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lokal auf dem PC des Gastgebers: Harpoon-Werte für ZI-2031-01 aus der harpoon-vault holen.

Liest zug6/zoomin/vault_abfrage.txt, führt jede Zeile »$PY scripts/lookup.py …« bzw. »$PY scripts/export.py …« im
Vault-Ordner mit dessen venv-Python aus und legt Ausgaben und Protokoll in zug6/zoomin/vault/ ab (Repo Partie_1).
Rechnet nichts, ändert nichts an der Datenbank. Die Datenbank selbst kommt NIE ins Repo (gekaufte Bücher).

Aufruf (Windows, im Repo-Ordner Partie_1):
    python zug6/zoomin/lokal_vault_holen.py --vault "C:\\Users\\Tuziuzi\\Desktop\\Spiele\\Weltraum - Kopie (2) - Kopie\\Claude_TEST\\Harpoon_Daten\\harpoon-vault"
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True, help="Ordner der harpoon-vault (enthält scripts/ und out/harpoon.db)")
    ap.add_argument("--abfrage", default=os.path.join(HIER, "vault_abfrage.txt"))
    ap.add_argument("--ziel", default=os.path.join(HIER, "vault"))
    a = ap.parse_args()
    vault = os.path.abspath(a.vault)
    db = os.path.join(vault, "out", "harpoon.db")
    if not os.path.isfile(db):
        sys.exit(f"Keine Datenbank gefunden: {db}")
    py = os.path.join(vault, ".venv", "Scripts", "python.exe")
    if not os.path.isfile(py):
        py = os.path.join(vault, ".venv", "bin", "python")
    if not os.path.isfile(py):
        sys.exit("venv der Vault nicht gefunden (.venv\\Scripts\\python.exe)")
    os.makedirs(os.path.join(vault, "out", "zi2031"), exist_ok=True)
    os.makedirs(a.ziel, exist_ok=True)
    protokoll = []
    for zeile in open(a.abfrage, encoding="utf-8"):
        zeile = zeile.strip()
        if not zeile.startswith("$PY "):
            continue
        argv = shlex.split(zeile[4:], posix=True)
        r = subprocess.run([py] + argv, cwd=vault, capture_output=True, text=True, encoding="utf-8", errors="replace")
        protokoll.append({"befehl": zeile, "rc": r.returncode, "stdout": r.stdout[-4000:], "stderr": r.stderr[-1500:]})
        print(("OK  " if r.returncode == 0 else f"rc{r.returncode} ") + zeile[:110])
    for f in os.listdir(os.path.join(vault, "out", "zi2031")):
        shutil.copy(os.path.join(vault, "out", "zi2031", f), os.path.join(a.ziel, f))
    json.dump(protokoll, open(os.path.join(a.ziel, "protokoll.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fehl = sum(1 for p in protokoll if p["rc"] != 0)
    print(f"\n{len(protokoll)} Abfragen, {fehl} ohne Treffer (Vorschläge im Protokoll). Ablage: {a.ziel}")


if __name__ == "__main__":
    main()
