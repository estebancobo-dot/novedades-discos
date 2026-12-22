#!/usr/bin/env bash
# Chromium para las pruebas, con tope y reintento. El 22-dic-2026 la descarga se quedó parada dos veces en GitHub (9 y 17 minutos) y se llevó por
# delante unas Pruebas y una publicación que estaban bien: lo normal son 30-60 s, así que a los 3 minutos se corta y se vuelve a pedir.
set -u
for intento in 1 2 3; do
  timeout --kill-after=10 "${TOPE_CHROMIUM:-180}" npx playwright install --with-deps chromium && exit 0
  echo "::warning::La descarga de Chromium no terminó (intento $intento de 3)"
done
exit 1
