"""Sorties à Paris depuis l'open data « Que faire à Paris ? » (licence ODbL).

Le bloc week-end va du vendredi 18 h au dimanche 23 h 59 ; le bloc semaine
contient le reste des 7 prochains jours.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, time
from html import unescape
from zoneinfo import ZoneInfo

import httpx

log = logging.getLogger(__name__)
API = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/que-faire-a-paris-/records"
PAR_PAGE = 100   # maximum accepté par l'API
DATES_PONCTUEL = 2  # au-delà de 2 dates en 7 jours, c'est une expo ou un spectacle à l'affiche
PAGES_MAX = 50   # garde-fou : 5 000 événements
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
        # L'open data écrit l'heure de Paris avec un décalage faux (« 10:15+02:00 » en décembre,
        # « +00:00 » dans date_start) : on garde l'heure écrite et on ignore le décalage.
        return datetime.fromisoformat(valeur).replace(tzinfo=tz)
    except ValueError:
        return None


def occurrences_a_venir(occurrences: str | None, apres: datetime, tz: ZoneInfo) -> list[tuple[datetime, datetime]]:
    """Les occurrences sont au format 'debut_fin;debut_fin;…'. Renvoie celles qui ne sont pas finies."""
    a_venir = []
    for bloc in (occurrences or "").split(";"):
        morceaux = bloc.split("_")
        if len(morceaux) != 2:
            continue
        d, f = _dt(morceaux[0], tz), _dt(morceaux[1], tz)
        if d and f and f >= apres:
            a_venir.append((d, f))
    return sorted(a_venir)


def _prix(r: dict) -> str:
    if (r.get("price_type") or "").strip().lower().startswith("gratuit"):
        return "Gratuit"
    return _court(r.get("price_detail")) or "Payant"


def _lien(r: dict) -> str:
    lien = r.get("url") or r.get("access_link") or ""
    return lien if lien.startswith("https://") else ""


def _texte_recherche(r: dict, titre: str) -> str:
    tags = r.get("qfap_tags") or r.get("tags") or ""
    if isinstance(tags, list):
        tags = " ".join(map(str, tags))
    return f"{titre} {tags} {r.get('lead_text') or ''}".lower()


def depuis_enregistrement(r: dict, maintenant: datetime) -> list[Sortie]:
    """Une sortie par date à venir : un concert mardi ET samedi compte pour la semaine et le week-end."""
    tz = maintenant.tzinfo
    titre = (r.get("title") or "").strip()
    dates = occurrences_a_venir(r.get("occurrences"), maintenant, tz)
    if not dates:
        debut, fin = _dt(r.get("date_start"), tz), _dt(r.get("date_end"), tz)
        dates = [(debut, fin)] if debut and fin and fin >= maintenant else []
    if not titre or not dates:
        return []
    lieu = (r.get("address_name") or "").strip()[:80]
    prix, lien, recherche = _prix(r), _lien(r), _texte_recherche(r, titre)
    sorties = []
    for debut, fin in dates:
        if fin - debut > timedelta(days=1):  # expo longue : on l'affiche à partir d'aujourd'hui
            debut = max(debut, maintenant)
        sorties.append(Sortie(titre[:140], debut, fin, lieu, prix, lien, recherche))
    return sorties


def _court(texte: str | None) -> str:
    t = unescape(re.sub(r"<[^>]+>", " ", texte or ""))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:40]


def _sans_doublons(sorties: list[Sortie]) -> list[Sortie]:
    """Garde la première date de chaque titre."""
    uniques: dict[str, Sortie] = {}
    for s in sorted(sorties, key=lambda s: s.debut):
        uniques.setdefault(s.titre.lower(), s)
    return list(uniques.values())


def _melanger(sorties: list[Sortie], ponctuel, score, maximum: int) -> list[Sortie]:
    """Réserve la moitié des places aux rendez-vous ponctuels, sinon les expos prennent tout."""
    triees = sorted(sorties, key=score)
    reserves = [s for s in triees if ponctuel(s)][: (maximum + 1) // 2]
    reste = [s for s in triees if s not in reserves and not ponctuel(s)]
    complement = [s for s in triees if s not in reserves and ponctuel(s)]
    return sorted((reserves + reste + complement)[:maximum], key=lambda s: s.debut)


def choisir(sorties: list[Sortie], maintenant: datetime, interets: str, maximum: int = 6) -> tuple[list[Sortie], list[Sortie]]:
    # Mots entiers (pluriel accepté) : « bar » ne doit pas faire remonter « Bartholdi ».
    mots = [re.compile(rf"\b{re.escape(m.strip().lower())}s?\b") for m in interets.split(",") if m.strip()]
    horizon = maintenant + timedelta(days=7)
    proches = [s for s in sorties if s.debut <= horizon and s.fin >= maintenant]
    nb_dates = Counter(s.titre.lower() for s in proches)

    def score(s: Sortie) -> tuple:
        return (-sum(1 for m in mots if m.search(s.texte_recherche)), s.debut)

    def ponctuel(s: Sortie) -> bool:
        return s.fin - s.debut <= timedelta(days=1) and nb_dates[s.titre.lower()] <= DATES_PONCTUEL

    we = _melanger(_sans_doublons([s for s in proches if dans_weekend(s, maintenant)]), ponctuel, score, maximum)
    deja_vues = {s.titre.lower() for s in we if not ponctuel(s)}  # une expo n'est pas répétée dans la semaine
    semaine = [s for s in proches if not dans_weekend(s, maintenant) and s.titre.lower() not in deja_vues]
    return we, _melanger(_sans_doublons(semaine), ponctuel, score, maximum)


def recuperer(maintenant: datetime, client: httpx.Client) -> list[Sortie]:
    """Lit toutes les pages : triées par date de début, les expos déjà ouvertes remplissent
    la première à elles seules, et les concerts du week-end sont sur les suivantes."""
    debut = maintenant.date().isoformat()
    fin = (maintenant + timedelta(days=7)).date().isoformat()
    params = {
        "where": f"date_end >= date'{debut}' and date_start <= date'{fin}'",
        "order_by": "date_start",
        "limit": PAR_PAGE,
    }
    resultats: list[dict] = []
    for page in range(PAGES_MAX):
        try:
            r = client.get(API, params={**params, "offset": page * PAR_PAGE})
            r.raise_for_status()
            lot = r.json().get("results", [])
        except Exception as exc:  # on garde les pages déjà lues
            log.warning("Open data Paris, page %d illisible : %s", page + 1, exc)
            break
        resultats.extend(lot)
        if len(lot) < PAR_PAGE:
            break
    return [s for x in resultats for s in depuis_enregistrement(x, maintenant)]
