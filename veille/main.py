"""Point d'entrée : génère les pages une fois (--une-fois) ou chaque jour à l'heure prévue."""
from __future__ import annotations

import argparse
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import collect, paris, render, summarize
from .chemins import sur
from .config import charger

log = logging.getLogger("veille")
ATTENTE_RESEAU = 600  # secondes avant de réessayer quand les sources ne répondent pas


def generer(config_path: Path, sortie: Path, maintenant: datetime | None = None) -> None:
    cfg = charger(config_path)
    tz = ZoneInfo(cfg.fuseau)
    maintenant = maintenant or datetime.now(tz)
    cle = os.environ.get("GEMINI_API_KEY") or None
    if not cle:
        log.warning("GEMINI_API_KEY absente : les thèmes afficheront les titres")
    sortie.mkdir(parents=True, exist_ok=True)
    with collect.client_http() as client:
        sorties_brutes = None
        for p in cfg.personnes:
            blocs = []
            for t in p.themes:
                articles = collect.collecter(t.sources, maintenant.astimezone(timezone.utc), client)
                blocs.append({"theme": t, "resume": summarize.resumer(t.nom, articles, cle, cfg.modele_gemini, client)})
            sorties = None
            if p.sorties_paris:
                if sorties_brutes is None:
                    sorties_brutes = paris.recuperer(maintenant, client)
                we, semaine = paris.choisir(sorties_brutes, maintenant, p.centres_interet_paris)
                sorties = {"weekend": we, "semaine": semaine}
            chemin = render.ecrire_page(sortie, p, maintenant.date(), blocs, sorties,
                                        maintenant.strftime("%H h %M"), cfg.jours_historique)
            log.info("Page écrite : %s", chemin)
    render.ecrire_accueil(sortie, cfg.personnes)


def prochaine_execution(maintenant: datetime, heure: int) -> datetime:
    cible = maintenant.replace(hour=heure, minute=0, second=0, microsecond=0)
    return cible if cible > maintenant else cible + timedelta(days=1)


def boucle(config_path: Path, sortie: Path) -> None:
    cfg = charger(config_path)
    tz = ZoneInfo(cfg.fuseau)
    # Au démarrage, génère tout de suite si la page du jour manque (premier lancement, redémarrage).
    if not (sortie / cfg.personnes[0].id / f"{datetime.now(tz).date().isoformat()}.html").exists():
        _essayer(config_path, sortie)
    while True:
        cible = prochaine_execution(datetime.now(tz), charger(config_path).heure)
        log.info("Prochaine génération : %s", cible.isoformat())
        while (reste := (cible - datetime.now(tz)).total_seconds()) > 0:
            time.sleep(min(reste, 300))
        _essayer(config_path, sortie)


def _essayer(config_path: Path, sortie: Path) -> None:
    """Génère ; tant que le réseau manque, réessaie au lieu d'écrire une page vide."""
    try:
        while True:
            try:
                generer(config_path, sortie)
                return
            except collect.SourcesInjoignables as exc:
                log.warning("Génération reportée (%s), nouvel essai dans %d min", exc, ATTENTE_RESEAU // 60)
                time.sleep(ATTENTE_RESEAU)
    except Exception:
        log.exception("Génération échouée, nouvel essai à la prochaine échéance")


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description="Veille du matin")
    ap.add_argument("--config", default=os.environ.get("VEILLE_CONFIG", "config.yml"), type=Path)
    ap.add_argument("--sortie", default=os.environ.get("VEILLE_SORTIE", "site"), type=Path)
    ap.add_argument("--une-fois", action="store_true", help="génère maintenant puis s'arrête")
    a = ap.parse_args()
    racines = [os.getcwd(), "/app", "/site"]
    a.config, a.sortie = sur(a.config, racines), sur(a.sortie, racines)
    if a.une_fois:
        generer(a.config, a.sortie)
    else:
        boucle(a.config, a.sortie)


if __name__ == "__main__":
    run()
