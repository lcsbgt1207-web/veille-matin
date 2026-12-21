import pytest

from veille.chemins import sur


def test_chemin_sous_la_racine_accepte(tmp_path):
    assert sur(tmp_path / "a" / "b.yml", [str(tmp_path)]) == tmp_path / "a" / "b.yml"


def test_remontee_refusee(tmp_path):
    with pytest.raises(ValueError):
        sur(tmp_path / ".." / "ailleurs", [str(tmp_path)])
