"""Génération des pages HTML statiques et purge de l'historique."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
FICHIER_JOUR = re.compile(r"^(\d{4}-\d{2}-\d{2})\.html$")

env = Environment(loader=PackageLoader("veille", "templates"), autoescape=select_autoescape(["html", "j2"]))


def date_longue(d: date) -> str:
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"


def minutes_lecture(textes: list[str]) -> int:
    mots = sum(len(t.split()) for t in textes)
    return max(1, round(mots / 200))


def ecrire_page(dossier: Path, personne, jour: date, blocs: list[dict], sorties: dict | None, genere_a: str, jours: int) -> Path:
    d = dossier / personne.id
    d.mkdir(parents=True, exist_ok=True)
    textes = [p.texte for b in blocs for p in b["resume"].points]
    if sorties:
        textes += [s.titre for s in sorties["weekend"] + sorties["semaine"]]
    precedents = sorted({m.group(1) for f in d.iterdir() if (m := FICHIER_JOUR.match(f.name))} - {jour.isoformat()},
                        reverse=True)[: jours - 1]
    contexte = dict(personne=personne, jour=jour, date_longue=date_longue(jour), blocs=blocs, sorties=sorties,
                    minutes=minutes_lecture(textes), genere_a=genere_a)
    page = env.get_template("page.html.j2")
    # La page du jour liste les jours précédents ; une page archivée ne renvoie qu'à aujourd'hui,
    # pour ne jamais pointer vers un jour déjà effacé.
    onglets = [("Aujourd'hui", "index.html", True)] + [
        (date_longue(date.fromisoformat(p)).split()[0], f"{p}.html", False) for p in precedents]
    (d / "index.html").write_text(page.render(onglets=onglets, **contexte), encoding="utf-8")
    archive = [("Aujourd'hui", "index.html", False), (date_longue(jour).split()[0], f"{jour.isoformat()}.html", True)]
    (d / f"{jour.isoformat()}.html").write_text(page.render(onglets=archive, **contexte), encoding="utf-8")
    purger(d, jour, jours)
    return d / "index.html"


def purger(d: Path, jour: date, jours: int) -> None:
    """Garde les `jours` derniers jours (aujourd'hui compris), efface le reste."""
    for f in d.iterdir():
        m = FICHIER_JOUR.match(f.name)
        if m and (jour - date.fromisoformat(m.group(1))).days >= jours:
            f.unlink()


def ecrire_accueil(dossier: Path, personnes) -> None:
    (dossier / "index.html").write_text(env.get_template("accueil.html.j2").render(personnes=personnes), encoding="utf-8")
