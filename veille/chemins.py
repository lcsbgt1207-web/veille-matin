"""Garde-fou pour les chemins passés en ligne de commande."""
from __future__ import annotations

import os
from pathlib import Path


def sur(chemin: str | os.PathLike, racines: list[str]) -> Path:
    """Renvoie le chemin réel s'il est sous l'une des racines autorisées, sinon lève ValueError."""
    reel = os.path.realpath(chemin)
    for r in racines:
        racine = os.path.realpath(r)
        if reel == racine or reel.startswith(racine + os.sep):
            return Path(reel)
    raise ValueError(f"Chemin refusé (hors de {', '.join(racines)}) : {chemin}")
