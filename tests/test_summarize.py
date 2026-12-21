import json
from datetime import datetime, timezone

import httpx

from veille.collect import Article
from veille.summarize import resumer

ARTS = [Article(f"Titre {i}", f"https://ex.fr/{i}", "Ex", datetime(2026, 12, 21, tzinfo=timezone.utc)) for i in range(3)]


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_repli_sur_les_titres_si_gemini_echoue():
    r = resumer("IA", ARTS, "cle", "m", client(lambda req: httpx.Response(503)))
    assert not r.par_ia
    assert [p.texte for p in r.points] == ["Titre 0", "Titre 1", "Titre 2"]


def test_repli_si_pas_de_cle():
    r = resumer("IA", ARTS, None, "m", client(lambda req: httpx.Response(500)))
    assert not r.par_ia
    assert len(r.points) == 3


def test_liens_toujours_issus_de_nos_articles():
    texte = json.dumps({"points": [
        {"texte": "Résumé un", "article": 1},
        {"texte": "Lien inventé", "article": 99},
        {"texte": "", "article": 0},
    ]})
    rep = {"candidates": [{"content": {"parts": [{"text": texte}]}}]}

    def handler(req):
        assert req.headers["x-goog-api-key"] == "cle"
        return httpx.Response(200, json=rep)

    r = resumer("IA", ARTS, "cle", "m", client(handler))
    assert r.par_ia
    assert len(r.points) == 1
    assert r.points[0].texte == "Résumé un"
    assert r.points[0].lien == "https://ex.fr/1"


def test_reponse_illisible_donne_le_repli():
    rep = {"candidates": [{"content": {"parts": [{"text": "pas du json"}]}}]}
    r = resumer("IA", ARTS, "cle", "m", client(lambda req: httpx.Response(200, json=rep)))
    assert not r.par_ia


def test_theme_vide():
    r = resumer("IA", [], "cle", "m", client(lambda req: httpx.Response(500)))
    assert r.points == []
