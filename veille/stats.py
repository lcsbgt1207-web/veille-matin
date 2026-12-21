"""Compte les ouvertures de page par personne et par semaine, depuis le journal nginx.

Métrique du SPEC : Lucas ouvre sa page au moins 5 jours par semaine.
Usage : python -m veille.stats [chemin du journal]
"""
from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from datetime import datetime

from .chemins import sur

# Format « combined » : 1.2.3.4 - - [21/Dec/2026:07:12:03 +0100] "GET /lucas/ HTTP/1.1" 200 ...
LIGNE = re.compile(r'\[(?P<date>[^\]]+)\] "GET /(?P<qui>[a-z0-9-]+)/(?:index\.html)?(?:\?[^ ]*)? HTTP/[\d.]+" (?P<code>\d{3})')


def compter(lignes) -> dict[str, dict[str, set]]:
    """{personne: {"2026-S52": {dates}}} : un jour compte une fois, même avec plusieurs ouvertures."""
    res: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for l in lignes:
        m = LIGNE.search(l)
        if not m or not m["code"].startswith(("2", "3")):
            continue
        d = datetime.strptime(m["date"], "%d/%b/%Y:%H:%M:%S %z").date()
        annee, semaine, _ = d.isocalendar()
        res[m["qui"]][f"{annee}-S{semaine:02d}"].add(d)
    return res


def main() -> None:
    chemin = sur(sys.argv[1] if len(sys.argv) > 1 else "/logs/access.log", ["/logs", os.getcwd()])
    with open(chemin, encoding="utf-8", errors="replace") as f:
        res = compter(f)
    if not res:
        print("Aucune ouverture enregistrée pour l'instant.")
    for qui, semaines in sorted(res.items()):
        for s, jours in sorted(semaines.items()):
            verdict = "objectif atteint" if len(jours) >= 5 else "sous l'objectif de 5"
            print(f"{qui:<10} {s}  {len(jours)} jour(s) sur 7  ({verdict})")


if __name__ == "__main__":
    main()
