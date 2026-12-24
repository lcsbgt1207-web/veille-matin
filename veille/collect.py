"""Collecte des articles des flux RSS/Atom des dernières 24 h, sans doublons."""
from __future__ import annotations

import calendar
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from html import unescape
from itertools import zip_longest

import feedparser
import httpx

log = logging.getLogger(__name__)
UA = "veille-matin/1.0 (lecteur RSS personnel)"
BALISES = re.compile(r"<[^>]+>")


@dataclass
class Article:
    titre: str
    lien: str
    source: str
    date: datetime
    extrait: str = ""


def _nettoyer(texte: str, limite: int = 400) -> str:
    t = re.sub(r"\s+", " ", unescape(BALISES.sub(" ", texte or ""))).strip()
    return couper(t, limite)


def couper(t: str, limite: int) -> str:
    """Raccourcit à la fin d'un mot : un mot tronqué peut se retrouver tel quel dans le résumé."""
    if len(t) <= limite:
        return t
    debut = t[: limite - 1]
    if not t[limite - 1].isspace() and " " in debut:
        debut = debut.rsplit(" ", 1)[0]
    return debut.rstrip() + "…"


def _cle(a: Article) -> str:
    return re.sub(r"\W+", "", a.titre.lower())


def _date(entree) -> datetime | None:
    for champ in ("published_parsed", "updated_parsed"):
        t = entree.get(champ)
        if t:
            return datetime.fromtimestamp(calendar.timegm(t), tz=timezone.utc)
    return None


def lire_flux(contenu: bytes, url: str) -> list[Article]:
    flux = feedparser.parse(contenu)
    nom = _nettoyer(flux.feed.get("title", "") if flux.get("feed") else "", 60) or httpx.URL(url).host
    articles = []
    for e in flux.entries:
        d = _date(e)
        lien = e.get("link", "")
        if not d or not lien.startswith(("https://", "http://")):
            continue
        articles.append(
            Article(_nettoyer(e.get("title", ""), 200), lien, nom, d, _nettoyer(e.get("summary", "")))
        )
    return articles


def _repartir(articles: list[Article], maximum: int) -> list[Article]:
    """Limite à `maximum` en servant les sources à tour de rôle, la plus fraîche d'abord.

    Sans ce partage, une source bavarde (Reddit) prend toutes les places et une
    alerte du CERT-FR publiée la veille au soir disparaît.
    """
    files: dict[str, list[Article]] = {}
    for a in articles:
        files.setdefault(a.source, []).append(a)
    tours = zip_longest(*files.values())
    choisis = [a for tour in tours for a in tour if a is not None][:maximum]
    return sorted(choisis, key=lambda a: a.date, reverse=True)


def filtrer(articles: list[Article], maintenant: datetime, heures: int = 24, maximum: int = 25) -> list[Article]:
    """Garde les articles récents, sans doublons (même titre), du plus récent au plus ancien."""
    limite = maintenant - timedelta(hours=heures)
    vus, garde = set(), []
    for a in sorted(articles, key=lambda a: a.date, reverse=True):
        if not (limite <= a.date <= maintenant + timedelta(minutes=10)) or not a.titre:
            continue
        cle = _cle(a)
        if cle in vus:
            continue
        vus.add(cle)
        garde.append(a)
    return _repartir(garde, maximum)


class SourcesInjoignables(Exception):
    """Aucune source d'un thème n'a répondu : sans doute une coupure réseau."""


def collecter(sources: list[str], maintenant: datetime, client: httpx.Client) -> list[Article]:
    tous: list[Article] = []
    pannes = 0
    for url in sources:
        try:
            r = client.get(url)
            r.raise_for_status()
            tous.extend(lire_flux(r.content, url))
        except Exception as exc:  # une source en panne ne doit pas bloquer les autres
            log.warning("Source ignorée %s : %s", url, exc)
            pannes += 1
    if sources and pannes == len(sources):
        raise SourcesInjoignables(f"aucune des {pannes} sources ne répond")
    return filtrer(tous, maintenant)


def client_http() -> httpx.Client:
    return httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": UA})
