# Spec : Veille du matin

## Le problème
S'informer via Twitter et TikTok, c'est subir l'algorithme : des sujets au hasard,
un fil sans fin, et rien sur ce qu'on a vraiment choisi de suivre.

## Pour qui
Lucas (et Alexis, même usage) : 5 à 10 minutes de lecture sur téléphone, dans les
transports, chaque matin de la semaine.

## Le parcours principal
1. À 5 h, omen collecte les articles des dernières 24 h pour chaque personne.
2. Une IA écrit un résumé par thème, chaque point avec le lien vers sa source.
3. Une page HTML légère est générée par personne (/lucas, /alexis).
4. Le matin, la personne ouvre sa page sur son téléphone via Tailscale.
5. Elle lit en 5 à 10 minutes et clique sur une source si un sujet l'intéresse.

## MVP : 5 fonctionnalités
1. **Collecte par personne.** Un fichier `config.yml` liste, par personne, ses thèmes
   et leurs sources (RSS, Reddit en `.rss`). Seuls les articles des dernières 24 h
   sont gardés, sans doublons.
   *Acceptation :* modifier `config.yml` change la page suivante, sans toucher au code.
2. **Un résumé par thème.** Gemini Flash (offre gratuite) écrit 3 à 5 points par
   thème, environ 1 minute de lecture, en français, chaque point lié à sa source.
   Si Gemini échoue, le thème affiche la liste des titres à la place.
   *Acceptation :* une page complète se lit en 10 minutes maximum ; une coupure de
   Gemini donne une page avec titres, jamais une page vide.
3. **Sorties à Paris.** Les événements de la semaine depuis l'open data « Que faire à
   Paris ? », avec un bloc mis en avant pour le week-end (vendredi soir compris),
   tous budgets, prix affiché.
   *Acceptation :* le bloc week-end n'affiche que des événements du vendredi 18 h au
   dimanche soir.
4. **Page mobile légère.** HTML statique, sans JavaScript obligatoire, mode sombre,
   lisible hors réseau une fois chargée, moins de 150 Ko. Historique des 3 derniers
   jours, le reste est effacé.
   *Acceptation :* la page s'affiche correctement sur un iPhone ; les liens vers
   J-1 et J-2 marchent ; J-3 n'existe plus.
5. **Automatique et mesuré.** Génération chaque jour à 5 h par un timer systemd ;
   les ouvertures sont comptées à partir des journaux nginx, par page et par semaine.
   *Acceptation :* la page du jour est là à 6 h sans action humaine ; une commande
   donne le nombre d'ouvertures de la semaine pour chaque personne.

## Ce qu'on ne fait PAS (V1)
- Pas de Twitter ni de TikTok (données fermées ou payantes).
- Pas de comptes, de mot de passe ni de page de réglages : l'accès passe par Tailscale,
  les réglages par `config.yml`.
- Pas d'appli mobile, pas de notifications.
- Pas d'accès public sur Internet.
- Pas d'IA locale sur omen (repoussée après le MVP).
- Pas de recherche, pas d'historique au-delà de 3 jours.

## Métrique de succès à 30 jours
Lucas ouvre sa page **au moins 5 fois par semaine**.

## Contraintes
- Budget : 0 €.
- Données perso : aucune (seulement de l'actu publique). Aucune donnée GRDF.
- Accès : réseau Tailscale de Lucas (Alexis y est déjà).
- Délai : V1 le plus vite possible (un week-end).
- Prérequis de Lucas : créer une clé API Gemini (compte Google, sans carte bancaire).

## Stack retenue
Voir [DECISIONS.md](DECISIONS.md).
