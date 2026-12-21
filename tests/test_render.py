from datetime import date

from veille.config import Personne, Theme
from veille.render import ecrire_page
from veille.summarize import Point, Resume

P = Personne("lucas", "Lucas", [])
T = Theme("ia", "IA", [], "#f2c46d")


def blocs(texte="Une info"):
    return [{"theme": T, "resume": Resume([Point(texte, "https://ex.fr/1", "Ex")], True)}]


def test_historique_de_3_jours_et_liens(tmp_path):
    for j in (18, 19, 20, 21):
        ecrire_page(tmp_path, P, date(2026, 12, j), blocs(), None, "05 h 00", 3)
    fichiers = sorted(f.name for f in (tmp_path / "lucas").iterdir())
    assert fichiers == ["2026-12-19.html", "2026-12-20.html", "2026-12-21.html", "index.html"]
    index = (tmp_path / "lucas" / "index.html").read_text()
    assert 'href="2026-12-20.html"' in index
    assert 'href="2026-12-19.html"' in index
    assert "2026-12-18" not in index


def test_page_archivee_ne_pointe_que_vers_aujourdhui(tmp_path):
    ecrire_page(tmp_path, P, date(2026, 12, 20), blocs(), None, "05 h 00", 3)
    ecrire_page(tmp_path, P, date(2026, 12, 21), blocs(), None, "05 h 00", 3)
    archive = (tmp_path / "lucas" / "2026-12-20.html").read_text()
    assert 'href="index.html"' in archive
    assert "2026-12-19" not in archive


def test_texte_de_l_ia_echappe_et_page_legere(tmp_path):
    ecrire_page(tmp_path, P, date(2026, 12, 21), blocs("<script>alert(1)</script>"), None, "05 h 00", 3)
    html = (tmp_path / "lucas" / "index.html").read_text()
    assert "<script>alert(1)" not in html
    assert "&lt;script&gt;" in html
    assert len(html.encode()) < 150_000
