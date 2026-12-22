from datetime import datetime, timedelta, timezone

from veille.collect import Article, filtrer, lire_flux

MAINTENANT = datetime(2026, 12, 21, 5, 0, tzinfo=timezone.utc)


def art(titre, heures, lien="https://ex.fr/a"):
    return Article(titre, lien, "Ex", MAINTENANT - timedelta(hours=heures))


def test_ecarte_les_articles_de_plus_de_24h():
    garde = filtrer([art("Récent", 2), art("Vieux", 30)], MAINTENANT)
    assert [a.titre for a in garde] == ["Récent"]


def test_ecarte_les_doublons_meme_titre():
    garde = filtrer([art("Faille critique !", 1), art("faille   critique", 3, "https://autre.fr")], MAINTENANT)
    assert len(garde) == 1
    assert garde[0].lien == "https://ex.fr/a"


def test_trie_du_plus_recent_au_plus_ancien():
    garde = filtrer([art("B", 5), art("A", 1)], MAINTENANT)
    assert [a.titre for a in garde] == ["A", "B"]


def test_lit_un_flux_rss():
    rss = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Mon flux</title>
    <item><title>Titre &amp; test</title><link>https://ex.fr/1</link>
    <pubDate>Mon, 21 Dec 2026 04:00:00 GMT</pubDate><description>&lt;p&gt;Extrait&lt;/p&gt;</description></item>
    <item><title>Sans date</title><link>https://ex.fr/2</link></item>
    <item><title>Lien bizarre</title><link>javascript:alert(1)</link><pubDate>Mon, 21 Dec 2026 04:00:00 GMT</pubDate></item>
    </channel></rss>"""
    arts = lire_flux(rss, "https://ex.fr/rss")
    assert len(arts) == 1
    assert arts[0].titre == "Titre & test"
    assert arts[0].source == "Mon flux"
    assert arts[0].extrait == "Extrait"


def test_une_source_bavarde_ne_cache_pas_une_alerte_plus_ancienne():
    bavarde = [Article(f"Post {i}", f"https://r.fr/{i}", "Reddit", MAINTENANT - timedelta(minutes=i)) for i in range(40)]
    alerte = Article("Alerte CERT-FR", "https://c.fr/1", "CERT-FR", MAINTENANT - timedelta(hours=14))
    garde = filtrer([*bavarde, alerte], MAINTENANT)
    assert len(garde) == 25
    assert alerte in garde
