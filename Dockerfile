# Service web : nginx sans droits root qui sert les pages générées (volume « site »).
FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
USER root
# Dossiers des volumes, créés avec le bon propriétaire (copié à la création du volume).
RUN mkdir -p /logs /usr/share/nginx/html && rm -f /usr/share/nginx/html/*.html \
 && chown 101:101 /logs
USER 101

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:8080/health || exit 1
