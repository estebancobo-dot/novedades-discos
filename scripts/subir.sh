#!/usr/bin/env bash
# N7.2: subir el trabajo con sus informes al día. Las pruebas completas corren en GitHub al subir (regla 10 de CLAUDE.md); aquí, solo lo que tarda segundos.
# Uso: scripts/subir.sh "mensaje del commit"     (sin mensaje: solo comprueba y sube lo ya guardado)
set -euo pipefail
RAMA="${RAMA:-claude/discografia-country-rock-web-a98s2b}"
cd "$(dirname "$0")/.."
python -m scraper.tareas >/dev/null
python -m scraper.auditoria >/dev/null
for f in site/js/*.js site/sw.js; do [ ! -e "$f" ] || node --check "$f"; done
python -m pytest -q -n 4 $(python scripts/pruebas_de_lo_cambiado.py) tests/test_tareas.py tests/test_auditoria.py tests/test_docs.py tests/test_revision_ficheros.py tests/test_modelo.py tests/test_workflow.py tests/test_orden_interno.py tests/test_subir.py
if [ -n "${1:-}" ]; then git add -A; git diff --cached --quiet || git commit -q -m "$1"; fi
git fetch -q origin "$RAMA"
git merge --no-edit FETCH_HEAD >/dev/null
git push -q origin HEAD:"$RAMA"
echo "Subido a $RAMA"
