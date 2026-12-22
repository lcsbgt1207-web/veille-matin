from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from veille.paris import Sortie, choisir, dans_weekend, depuis_enregistrement, recuperer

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
    [x] = depuis_enregistrement(r, LUNDI)
    assert x.debut == datetime(2026, 12, 25, 20, 0, tzinfo=TZ)
    assert x.prix == "15 €"
    assert x.quand == "Ven. 20 h"


def test_expo_longue_et_lien_non_https_ignore():
    r = {"title": "Grande expo", "price_type": "gratuit", "date_start": "2026-10-01T10:00:00+02:00",
         "date_end": "2027-01-04T18:00:00+01:00", "url": "javascript:x"}
    [x] = depuis_enregistrement(r, LUNDI)
    assert x.prix == "Gratuit"
    assert x.lien == ""
    assert x.quand == "Jusqu'au 4/01"


def test_evenement_passe_ignore():
    r = {"title": "Hier", "date_start": "2026-12-20T10:00:00+01:00", "date_end": "2026-12-20T12:00:00+01:00"}
    assert depuis_enregistrement(r, LUNDI) == []


def test_concert_mardi_et_samedi_present_dans_les_deux_blocs():
    r = {"title": "Jazz", "occurrences": "2026-12-26T20:00:00+01:00_2026-12-26T23:00:00+01:00;"
                                         "2026-12-22T20:00:00+01:00_2026-12-22T23:00:00+01:00"}
    we, sem = choisir(depuis_enregistrement(r, LUNDI), LUNDI, "")
    assert [x.quand for x in we] == ["Sam. 20 h"]
    assert [x.quand for x in sem] == ["Mar. 20 h"]


def _api_paris(evenements, panne_a_partir_de=None):
    def handler(req):
        debut, n = int(req.url.params.get("offset", 0)), int(req.url.params["limit"])
        if panne_a_partir_de is not None and debut >= panne_a_partir_de:
            return httpx.Response(500)
        return httpx.Response(200, json={"results": evenements[debut:debut + n]})
    return httpx.Client(transport=httpx.MockTransport(handler))


EXPOS = [{"title": f"Expo {i}", "date_start": "2026-09-01T10:00:00+02:00", "date_end": "2027-02-01T10:00:00+01:00"}
         for i in range(150)]
CONCERT = {"title": "Concert", "date_start": "2026-12-26T20:00:00+01:00", "date_end": "2026-12-26T23:00:00+01:00"}


def test_les_expos_en_cours_ne_cachent_pas_le_concert_du_samedi():
    sorties = recuperer(LUNDI, _api_paris([*EXPOS, CONCERT]))
    assert len(sorties) == 151
    assert "Concert" in [x.titre for x in choisir(sorties, LUNDI, "concert")[0]]


def test_une_page_en_panne_garde_les_precedentes():
    assert len(recuperer(LUNDI, _api_paris(EXPOS, panne_a_partir_de=100))) == 100


def test_heure_ecrite_gardee_malgre_un_decalage_faux():
    # Cas réel du 22/12/2026 : la fiche annonce « 10h15 à 12h15 ».
    r = {"title": "Stage", "occurrences": "2026-12-22T10:15:00+02:00_2026-12-22T12:15:00+02:00"}
    [x] = depuis_enregistrement(r, LUNDI)
    assert x.quand == "Mar. 10 h 15"


def test_expos_quotidiennes_ne_prennent_ni_toutes_les_places_ni_les_deux_blocs():
    expos = [s(f"Expo exposition musée {i}", datetime(2026, 12, j, 10, tzinfo=TZ), datetime(2026, 12, j, 18, tzinfo=TZ))
             for i in range(8) for j in range(21, 28)]
    sam = datetime(2026, 12, 26, 20, 0, tzinfo=TZ)
    we, sem = choisir([*expos, s("Concert", sam, sam.replace(hour=23))], LUNDI, "expo, exposition, musée, concert")
    assert "Concert" in [x.titre for x in we]
    assert not {x.titre for x in we} & {x.titre for x in sem}


def test_interet_en_mot_entier():
    mar = datetime(2026, 12, 22, 9, 0, tzinfo=TZ)
    soir = mar.replace(hour=20)
    sorties = [s("Bartholdi", mar, mar.replace(hour=11)), s("Soirée bars", soir, soir.replace(hour=23))]
    assert [x.titre for x in choisir(sorties, LUNDI, "bar", maximum=1)[1]] == ["Soirée bars"]
