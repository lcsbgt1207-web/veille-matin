# Décisions : Veille du matin

## 2026-12-21 · Stack de la V1
- **Python 3.12** pour la génération : `feedparser` (RSS), `httpx` (open data Paris),
  `google-genai` (Gemini), `Jinja2` (HTML), `PyYAML` (config).
- **Page statique servie par nginx**, dans Docker, à partir de `template-projet`
  (piles python + static). Pas de base de données : les pages des 3 derniers jours
  sont des fichiers.
- **Lancement** : timer systemd à 5 h sur omen qui exécute le conteneur de génération.
- **Accès** : nginx écoute uniquement sur l'adresse Tailscale d'omen.
- **IA** : Gemini Flash en offre gratuite ; repli sur la liste des titres en cas d'échec.
  - Option premium écartée pour l'instant : Claude Haiku (environ 3 à 5 €/mois, estimation).
  - IA locale (Ollama, modèle 3-4B) écartée de la V1 : 8 Go de RAM partagés sur omen.
- **Clé API** dans un fichier `.env` sur omen, jamais dans le dépôt.
- Pourquoi : la stack la plus courte qui tient à 0 €, sans compte ni base, et qui
  réutilise le déploiement automatique déjà en place sur omen.

## 2026-12-21 · Ajustements pendant la construction
- **Deux conteneurs** : `veille-matin` (nginx, sert les pages et répond sur `/health`) et
  `generateur` (Python, se réveille chaque jour à 5 h). Le planning est dans le conteneur,
  pas dans un timer systemd : rien à installer de plus sur omen, et le déploiement
  automatique existant suffit.
- **Gemini appelé en HTTP direct** (httpx) plutôt qu'avec le SDK Google : une dépendance en moins.
- **Python 3.13** pour le générateur (verrou des dépendances calculé en 3.13).
- **Design** : glassmorphisme sombre et chaleureux, une carte et une couleur par thème,
  animations CSS (pas de JavaScript obligatoire), validé par Lucas (maquette `docs/maquette.png`,
  [Figma](https://www.figma.com/design/ybAV8Q8Fp0X08bhoZolUYn?node-id=1-52)).
  Compatible avec un iOS pas à jour : pas de `light-dark()` ni de `color-mix()`.
- **Sécurité** : l'IA ne renvoie que du JSON (texte + numéro d'article) ; les liens viennent de
  nos flux, jamais de l'IA ; tout est échappé (Jinja2) ; CSP stricte côté nginx.
