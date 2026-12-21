from pathlib import Path

import pytest

from veille.config import charger


def test_config_du_depot_valide():
    cfg = charger(Path(__file__).resolve().parents[1] / "config.yml")
    lucas = next(p for p in cfg.personnes if p.id == "lucas")
    assert len(lucas.themes) == 4
    assert all(t.sources for t in lucas.themes)


def test_couleur_invalide_refusee(tmp_path):
    f = tmp_path / "c.yml"
    f.write_text('personnes:\n  lucas:\n    themes:\n      ia:\n        couleur: "red;}"\n')
    with pytest.raises(ValueError):
        charger(f)
