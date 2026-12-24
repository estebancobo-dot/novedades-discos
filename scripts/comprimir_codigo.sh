#!/usr/bin/env bash
# Quita comentarios y espacios del código de la web justo antes de publicarla (esbuild, herramienta ya hecha): 146 → 93 KB por la red (24-dic, N9.625).
# Los nombres que comparten los ficheros no cambian. Reescribe site/ en su sitio: solo en GitHub, nunca antes de un commit.
set -euo pipefail
cd "$(dirname "$0")/.."
npx --yes esbuild@0.28.2 site/js/*.js site/styles.css site/sw.js --minify --target=esnext --outdir=site --outbase=site --allow-overwrite --log-level=warning
