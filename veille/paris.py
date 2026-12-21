"""Sorties à Paris depuis l'open data « Que faire à Paris ? » (licence ODbL).

Le bloc week-end va du vendredi 18 h au dimanche 23 h 59 ; le bloc semaine
contient le reste des 7 prochains jours.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

import httpx

log = logging.getLogger(__name__)
API = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/que-faire-a-paris-/records"
JOURS = ["Lun.", "Mar.", "Mer.", "Jeu.", "Ven.", "Sam.", "Dim."]


@dataclass
class Sortie:
    titre: str
    debut: datetime
    fin: datetime
    lieu: str
    prix: str
    lien: str
    texte_recherche: str = ""

    @property
    def quand(self) -> str:
        if self.fin - self.debut > timedelta(days=1):
            return f"Jusqu'au {self.fin.day}/{self.fin.month:02d}"
        h = f"{self.debut.hour} h" + (f" {self.debut.minute:02d}" if self.debut.minute else "")
        return f"{JOURS[self.debut.weekday()]} {h}"


def fenetre_weekend(maintenant: datetime) -> tuple[datetime, datetime]:
    """Le week-end en cours ou le prochain : vendredi 18 h → dimanche 23 h 59."""
    lundi = (maintenant - timedelta(days=maintenant.weekday())).date()
    vendredi = datetime.combine(lundi + timedelta(days=4), time(18), maintenant.tzinfo)
    dimanche = datetime.combine(lundi + timedelta(days=6), time(23, 59), maintenant.tzinfo)
    return vendredi, dimanche


def dans_weekend(s: Sortie, maintenant: datetime) -> bool:
    deb, fin = fenetre_weekend(maintenant)
    return s.debut <= fin and s.fin >= deb


def _dt(valeur: str | None, tz: ZoneInfo) -> datetime | None:
    if not valeur:
        return None
    try:
        d = datetime.fromisoformat(valeur.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.astimezone(tz) if d.tzinfo else d.replace(tzinfo=tz)


def prochaine_occurrence(occurrences: str | None, apres: datetime, tz: ZoneInfo) -> tuple[datetime, datetime] | None:
    """Les occurrences sont au format 'debut_fin;debut_fin;…'."""
    for bloc in (occurrences or "").split(";"):
        morceaux = bloc.split("_")
        if len(morceaux) != 2:
            continue
        d, f = _dt(morceaux[0], tz), _dt(morceaux[1], tz)
        if d and f and f >= apres:
            return d, f
    return None


def depuis_enregistrement(r: dict, maintenant: datetime) -> Sortie | None:
    tz = maintenant.tzinfo
    occ = prochaine_occurrence(r.get("occurrences"), maintenant, tz)
    debut, fin = occ if occ else (_dt(r.get("date_start"), tz), _dt(r.get("date_end"), tz))
    titre = (r.get("title") or "").strip()
    if not (titre and debut and fin) or fin < maintenant:
        return None
    if fin - debut > timedelta(days=1):  # expo longue : on l'affiche à partir d'aujourd'hui
        debut = max(debut, maintenant)
    prix_type = (r.get("price_type") or "").strip().lower()
    prix = "Gratuit" if prix_type.startswith("gratuit") else (_court(r.get("price_detail")) or "Payant")
    lien = r.get("url") or r.get("access_link") or ""
    if not lien.startswith("https://"):
        lien = ""
    tags = r.get("qfap_tags") or r.get("tags") or ""
    if isinstance(tags, list):
        tags = " ".join(map(str, tags))
    return Sortie(titre[:140], debut, fin, (r.get("address_name") or "").strip()[:80], prix, lien,
                  f"{titre} {tags} {r.get('lead_text') or ''}".lower())


def _court(texte: str | None) -> str:
    t = re.sub(r"<[^>]+>", " ", texte or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t[:40]


def choisir(sorties: list[Sortie], maintenant: datetime, interets: str, maximum: int = 6) -> tuple[list[Sortie], list[Sortie]]:
    mots = [m.strip().lower() for m in interets.split(",") if m.strip()]

    def score(s: Sortie) -> tuple:
        pertinence = sum(1 for m in mots if m in s.texte_recherche)
        ponctuel = s.fin - s.debut <= timedelta(days=1)
        return (-pertinence, not ponctuel, s.debut)

    horizon = maintenant + timedelta(days=7)
    proches = [s for s in sorties if s.debut <= horizon and s.fin >= maintenant]
    vus, uniques = set(), []
    for s in proches:
        if s.titre.lower() not in vus:
            vus.add(s.titre.lower())
            uniques.append(s)
    we = sorted([s for s in uniques if dans_weekend(s, maintenant)], key=score)[:maximum]
    semaine = sorted([s for s in uniques if s not in we and not dans_weekend(s, maintenant)], key=score)[:maximum]
    return sorted(we, key=lambda s: s.debut), sorted(semaine, key=lambda s: s.debut)


def recuperer(maintenant: datetime, client: httpx.Client, limite: int = 100) -> list[Sortie]:
    debut = maintenant.date().isoformat()
    fin = (maintenant + timedelta(days=7)).date().isoformat()
    params = {
        "where": f"date_end >= date'{debut}' and date_start <= date'{fin}'",
        "order_by": "date_start",
        "limit": limite,
    }
    try:
        r = client.get(API, params=params)
        r.raise_for_status()
        resultats = r.json().get("results", [])
    except Exception as exc:
        log.warning("Open data Paris indisponible : %s", exc)
        return []
    return [s for s in (depuis_enregistrement(x, maintenant) for x in resultats) if s]
