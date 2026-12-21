from datetime import datetime
from zoneinfo import ZoneInfo

from veille.paris import Sortie, choisir, dans_weekend, depuis_enregistrement

TZ = ZoneInfo("Europe/Paris")
LUNDI = datetime(2026, 12, 21, 5, 0, tzinfo=TZ)


def s(titre, debut, fin):
    return Sortie(titre, debut, fin, "", "Gratuit", "", titre.lower())


def test_vendredi_20h_dans_le_weekend_vendredi_14h_non():
    ven20 = datetime(2026, 12, 25, 20, 0, tzinfo=TZ)
    ven14 = datetime(2026, 12, 25, 14, 0, tzinfo=TZ)
    assert dans_weekend(s("a", ven20, ven20.replace(hour=23)), LUNDI)
    assert not dans_weekend(s("b", ven14, ven14.replace(hour=16)), LUNDI)


def test_dimanche_soir_dans_le_weekend_lundi_suivant_non():
    dim = datetime(2026, 12, 27, 21, 0, tzinfo=TZ)
    lun = datetime(2026, 12, 28, 10, 0, tzinfo=TZ)
    assert dans_weekend(s("a", dim, dim.replace(hour=23)), LUNDI)
    assert not dans_weekend(s("b", lun, lun.replace(hour=12)), LUNDI)


def test_choisir_separe_weekend_et_semaine_et_priorise_les_interets():
    mar = datetime(2026, 12, 22, 19, 0, tzinfo=TZ)
    sam = datetime(2026, 12, 26, 15, 0, tzinfo=TZ)
    sorties = [s("Atelier tricot", mar, mar.replace(hour=21)), s("Concert jazz", mar, mar.replace(hour=22)),
               s("Expo photo", sam, sam.replace(hour=18))]
    we, sem = choisir(sorties, LUNDI, "jazz", maximum=1)
    assert [x.titre for x in we] == ["Expo photo"]
    assert [x.titre for x in sem] == ["Concert jazz"]


def test_enregistrement_avec_occurrences_et_prix():
    r = {"title": "Concert", "price_type": "payant", "price_detail": "<p>15 €</p>", "address_name": "Salle X",
         "url": "https://quefaire.paris.fr/1",
         "occurrences": "2026-12-19T20:00:00+01:00_2026-12-19T23:00:00+01:00;2026-12-25T20:00:00+01:00_2026-12-25T23:00:00+01:00"}
    x = depuis_enregistrement(r, LUNDI)
    assert x.debut == datetime(2026, 12, 25, 20, 0, tzinfo=TZ)
    assert x.prix == "15 €"
    assert x.quand == "Ven. 20 h"


def test_expo_longue_et_lien_non_https_ignore():
    r = {"title": "Grande expo", "price_type": "gratuit", "date_start": "2026-10-01T10:00:00+02:00",
         "date_end": "2027-01-04T18:00:00+01:00", "url": "javascript:x"}
    x = depuis_enregistrement(r, LUNDI)
    assert x.prix == "Gratuit"
    assert x.lien == ""
    assert x.quand == "Jusqu'au 4/01"


def test_evenement_passe_ignore():
    r = {"title": "Hier", "date_start": "2026-12-20T10:00:00+01:00", "date_end": "2026-12-20T12:00:00+01:00"}
    assert depuis_enregistrement(r, LUNDI) is None
