"""Lecture et validation de config.yml."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

NOM_VALIDE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
COULEUR_VALIDE = re.compile(r"^#[0-9a-fA-F]{6}$")
COULEURS = ["#ff8a5c", "#f2c46d", "#e8a0b4", "#ff9eb0", "#9fd3a8", "#8ec5ff", "#c9a7ff"]


@dataclass
class Theme:
    id: str
    nom: str
    sources: list[str]
    couleur: str


@dataclass
class Personne:
    id: str
    nom: str
    themes: list[Theme]
    sorties_paris: bool = False
    centres_interet_paris: str = ""


@dataclass
class Config:
    personnes: list[Personne]
    modele_gemini: str = "gemini-flash-latest"
    heure: int = 5
    fuseau: str = "Europe/Paris"
    jours_historique: int = 3
    extra: dict = field(default_factory=dict)


def _theme(i: int, tid: str, t: dict | None) -> Theme:
    if not NOM_VALIDE.match(tid):
        raise ValueError(f"Identifiant de thème invalide : {tid!r}")
    t = t or {}
    sources = [s for s in (t.get("sources") or []) if isinstance(s, str) and s.startswith("https://")]
    couleur = t.get("couleur", COULEURS[i % len(COULEURS)])
    if not COULEUR_VALIDE.match(str(couleur)):
        raise ValueError(f"Couleur invalide pour {tid!r} : {couleur!r} (format #rrggbb)")
    return Theme(tid, str(t.get("nom", tid)), sources, couleur)


def _personne(pid: str, p: dict | None) -> Personne:
    if not NOM_VALIDE.match(pid):
        raise ValueError(f"Identifiant de personne invalide : {pid!r} (minuscules, chiffres, tirets)")
    p = p or {}
    themes = [_theme(i, tid, t) for i, (tid, t) in enumerate((p.get("themes") or {}).items())]
    return Personne(
        id=pid,
        nom=p.get("nom", pid.capitalize()),
        themes=themes,
        sorties_paris=bool(p.get("sorties_paris", False)),
        centres_interet_paris=str(p.get("centres_interet_paris", "")),
    )


def charger(chemin: str | Path) -> Config:
    brut = yaml.safe_load(Path(chemin).read_text(encoding="utf-8")) or {}
    personnes = [_personne(pid, p) for pid, p in (brut.get("personnes") or {}).items()]
    g = brut.get("general") or {}
    return Config(
        personnes=personnes,
        modele_gemini=g.get("modele_gemini", "gemini-flash-latest"),
        heure=int(g.get("heure", 5)),
        fuseau=g.get("fuseau", "Europe/Paris"),
        jours_historique=int(g.get("jours_historique", 3)),
    )
