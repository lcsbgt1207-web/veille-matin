# Veille du matin

Chaque matin à 5 h, omen lit tes flux (RSS, Reddit, open data de Paris), une IA écrit un
résumé par thème, et une page légère t'attend sur ton téléphone. Une page par personne,
accessible seulement par Tailscale.

![Maquette](docs/maquette.png)

- Ce que fait (et ne fait pas) le projet : [SPEC.md](SPEC.md)
- Choix techniques : [DECISIONS.md](DECISIONS.md)

## Changer ses thèmes ou ses sources

Tout est dans [`config.yml`](config.yml) : une entrée par personne, chaque thème avec ses flux.
Après une modification fusionnée sur `main`, le déploiement automatique reconstruit le
générateur ; la page suivante en tient compte.

## Première installation sur omen (une seule fois)

En SSH sur omen, une seule commande (elle te demande ta clé Gemini sans l'afficher, construit,
lance, puis publie la page par Tailscale) :

```bash
curl -fsSL https://raw.githubusercontent.com/lcsbgt1207-web/veille-matin/main/install.sh | bash
```

Le script est dans [install.sh](install.sh) : relis-le avant de le lancer si tu veux. Il peut être
relancé sans risque (il garde ta clé et met le code à jour). À la main, c'est l'équivalent de :

```bash
git clone https://github.com/lcsbgt1207-web/veille-matin ~/veille-matin && cd ~/veille-matin
cp .env.example .env.docker && chmod 600 .env.docker && nano .env.docker   # ta clé Gemini
docker compose up -d --build
sudo tailscale serve --bg --https=8443 http://127.0.0.1:8095
```

Ouvre ensuite `https://omen.<ton-tailnet>.ts.net:8443/lucas/` sur ton téléphone et ajoute-la
à l'écran d'accueil. Alexis utilise `/alexis/`.
Déploiement automatique : voir [deploy/README.md](deploy/README.md).

## Commandes utiles

```bash
docker compose exec generateur python -m veille.main --une-fois   # régénérer maintenant
docker compose exec generateur python -m veille.stats             # ouvertures par semaine (objectif : 5)
docker compose logs --tail 50 generateur                          # voir ce qui s'est passé à 5 h
```

## Développer

```bash
python -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements-dev.lock
pytest -q
```

## Sécurité de l'IA

Les articles lus sont des données non fiables : un texte peut tenter de manipuler l'IA
(injection de prompt). Ici, l'IA n'a aucun outil, ne renvoie que du JSON (texte + numéro
d'article), et les liens affichés viennent toujours de nos flux. Le pire cas est un résumé
trompeur, d'où le lien vers la source sous chaque point.
