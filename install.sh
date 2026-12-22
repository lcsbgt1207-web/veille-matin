#!/usr/bin/env bash
# Installation de la Veille du matin sur omen, en une commande :
#   curl -fsSL https://raw.githubusercontent.com/lcsbgt1207-web/veille-matin/main/install.sh | bash
# ou, depuis un clone :  bash install.sh
# Sûr à relancer : met à jour le dépôt, garde ta clé, reconstruit et relance.
set -euo pipefail

DIR="${VEILLE_DIR:-$HOME/veille-matin}"
REPO="https://github.com/lcsbgt1207-web/veille-matin"
PORT_TAILSCALE="${VEILLE_PORT_TAILSCALE:-8443}"

say() { printf '\n==> %s\n' "$*"; }
need() {
  local outil="$1"
  command -v "$outil" >/dev/null 2>&1 || { echo "Il manque « $outil » sur omen." >&2; exit 1; }
}
need git; need docker

say "Récupération du code dans $DIR"
if [[ -d "$DIR/.git" ]]; then
  git -C "$DIR" pull --ff-only
else
  git clone "$REPO" "$DIR"
fi
cd "$DIR"

say "Clé Gemini"
# Une clé ne contient ni espace ni ponctuation de commande : on refuse le reste
# (par exemple la commande d'installation restée dans le presse-papiers).
FORMAT_CLE='^[A-Za-z0-9._-]{30,70}$'
if [[ -f .env.docker ]] && sed -n 's/^GEMINI_API_KEY=//p' .env.docker | grep -Eq "$FORMAT_CLE"; then
  echo "Clé déjà en place (.env.docker), je la garde."
else
  echo "Crée une clé sur https://aistudio.google.com/apikey (sans carte bancaire)."
  echo "Copie-la MAINTENANT, puis colle-la ci-dessous : elle ne s'affiche pas."
  echo "Entrée vide = titres seulement, sans résumé IA."
  while true; do
    # La saisie se fait sur le terminal même quand le script est lancé par « curl | bash ».
    read -rsp "Clé Gemini : " KEY < /dev/tty || KEY=""
    echo
    if [[ -z "$KEY" || "$KEY" =~ $FORMAT_CLE ]]; then break; fi
    echo "Ceci ne ressemble pas à une clé (${#KEY} caractères). Recopie la clé et recommence."
  done
  umask 077
  printf 'GEMINI_API_KEY=%s\n' "$KEY" > .env.docker
  unset KEY
fi
chmod 600 .env.docker

say "Construction et lancement"
docker compose up -d --build

say "Attente du site (30 s max)"
ok=0
for _ in $(seq 1 30); do
  if curl -fsS -o /dev/null http://127.0.0.1:8095/health; then ok=1; break; fi
  sleep 1
done
[[ "$ok" == "1" ]] || { echo "Le site ne répond pas. Regarde : docker compose logs --tail 50" >&2; exit 1; }
echo "Le site répond sur 127.0.0.1:8095."

say "Accès par Tailscale"
if command -v tailscale >/dev/null 2>&1; then
  if sudo -n true 2>/dev/null || [[ -t 0 || -r /dev/tty ]]; then
    sudo tailscale serve --bg --https="$PORT_TAILSCALE" http://127.0.0.1:8095 || \
      echo "Commande à lancer à la main : sudo tailscale serve --bg --https=$PORT_TAILSCALE http://127.0.0.1:8095"
  fi
  tailscale serve status 2>/dev/null || true
else
  echo "Tailscale n'est pas installé : le site reste accessible seulement sur omen (127.0.0.1:8095)."
fi

say "Terminé"
cat <<MSG
- Page de Lucas  : https://<nom-omen>.<ton-tailnet>.ts.net:$PORT_TAILSCALE/lucas/
- Page d'Alexis  : https://<nom-omen>.<ton-tailnet>.ts.net:$PORT_TAILSCALE/alexis/
- La première page se génère tout de suite (30 à 60 s), puis chaque jour à 5 h.
- Voir ce qui se passe : docker compose logs --tail 50 generateur
- Régénérer maintenant : docker compose exec generateur python -m veille.main --une-fois
MSG
