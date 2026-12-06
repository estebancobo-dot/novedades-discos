#!/usr/bin/env bash
# N7.2: subir el trabajo SOLO si las pruebas pasan (para no subir pruebas rotas).
# Uso: scripts/subir.sh "mensaje del commit"     (sin mensaje: solo prueba y sube lo ya guardado)
# Con SALTAR_WEB=1 no ejecuta las pruebas del navegador (solo cuando el cambio no toca site/ ni tests/e2e/).
set -euo pipefail
RAMA="${RAMA:-claude/discografia-country-rock-web-a98s2b}"
cd "$(dirname "$0")/.."
# informes que se escriben solos: al día antes de probar y subir (N2.7)
python -m scraper.tareas >/dev/null
python -m scraper.auditoria >/dev/null
python -m pytest -q
TOCA_WEB="$(git status --porcelain site tests/e2e; git diff --name-only "origin/$RAMA" -- site tests/e2e 2>/dev/null || true)"
if [ "${SALTAR_WEB:-0}" != "1" ] && [ -n "$TOCA_WEB" ]; then
  node tests/e2e/web.mjs site
fi
if [ -n "${1:-}" ]; then git add -A && git commit -q -m "$1" || true; fi
git fetch -q origin "$RAMA"
git merge --no-edit FETCH_HEAD >/dev/null
git push -q origin HEAD:"$RAMA"
echo "Subido a $RAMA"
