#!/usr/bin/env bash
# N9.466: cada carga guarda una copia entera de sus páginas y lecturas (~0,8 GB) y la siguiente solo lee la última. Conserva las más nuevas
# (data/config.yaml → vigilante.copias_conservar) y borra el resto. Necesita GH_TOKEN con `actions: write` y REPO.
set -euo pipefail
f=$(mktemp)
gh api "repos/$REPO/actions/caches?key=cache-datos-&per_page=100" --jq '.actions_caches' > "$f"
python -m scraper.vigilante --sobrantes "$f" | while read -r id clave mb; do
  gh api -X DELETE "repos/$REPO/actions/caches/$id" > /dev/null
  echo "Borrada $clave ($mb MB)"
done
echo "Quedan: $(gh api "repos/$REPO/actions/caches?key=cache-datos-&per_page=100" --jq '[.actions_caches[].key] | join(", ")')"
