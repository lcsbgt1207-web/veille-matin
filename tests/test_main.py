import httpx
import pytest
from datetime import datetime, timezone

from veille import collect, main


def test_toutes_les_sources_en_panne_est_signale():
    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(503)))
    with pytest.raises(collect.SourcesInjoignables):
        collect.collecter(["https://ex.fr/a", "https://ex.fr/b"], datetime.now(timezone.utc), client)


def test_coupure_reseau_on_reessaie(monkeypatch, tmp_path):
    essais, pauses = [], []

    def generer(config, sortie):
        essais.append(1)
        if len(essais) < 3:
            raise collect.SourcesInjoignables("coupure")

    monkeypatch.setattr(main, "generer", generer)
    monkeypatch.setattr("time.sleep", pauses.append)
    main._essayer(tmp_path, tmp_path)
    assert len(essais) == 3
    assert pauses == [600, 600]
