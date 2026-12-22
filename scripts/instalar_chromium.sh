#!/usr/bin/env bash
# Chromium para las pruebas en GitHub, sin pasar por los paquetes de Ubuntu. El 22-dic-2026 `playwright install --with-deps` se colgó tres veces
# (hasta 17 minutos) y se llevó por delante unas Pruebas y una publicación que estaban bien: lo lento era el servidor de Ubuntu, del que
# solo bajaba letras de otros alfabetos, porque las máquinas de GitHub ya traen lo que Chromium necesita.
# Se baja solo el navegador, con tope y reintento, y se arranca para comprobarlo. Los paquetes de Ubuntu, solo si no arranca.
set -u
arranca() { node -e "require('playwright').chromium.launch().then(b => b.close()).catch(e => { console.error(e.message); process.exit(1) })"; }
for intento in 1 2 3; do
  timeout --kill-after=10 "${TOPE_CHROMIUM:-90}" npx playwright install chromium && break
  echo "::warning::La descarga de Chromium no terminó (intento $intento de 3)"
done
arranca && exit 0
echo "::warning::Chromium no arranca con lo que trae la máquina: se instalan los paquetes de Ubuntu"
npx playwright install --with-deps chromium && arranca
