// N9.328: tamaño de las fotos en pantalla (vivo.mjs, con la web publicada) y arranque del motor pedido (fluidez.cjs).

// Se ejecuta DENTRO de la página (page.evaluate). El ancho se mide cargando el fichero aparte: el `naturalWidth` de una imagen con `srcset` viene
// corregido por la densidad de la pantalla y todas parecían borrosas (22-dic).
async function medirEnPagina(selector) {
  const vistas = [...document.querySelectorAll(selector)].filter(i => i.complete && i.naturalWidth && i.clientWidth);
  return Promise.all(vistas.map(im => new Promise(listo => {
    const src = im.currentSrc || im.src, copia = new Image(), necesita = Math.round(im.clientWidth * devicePixelRatio);
    copia.onload = () => listo({ src, natural: copia.naturalWidth, necesita });
    copia.onerror = () => listo({ src, natural: 0, necesita });
    copia.src = src;
  })));
}

// Borrosa = el fichero tiene menos de `bajo` veces los puntos que ocupa en la pantalla.
const borrosas = (medidas, bajo = 0.6) => medidas.filter(m => m.natural < bajo * m.necesita);

// Un navegador que no está instalado no es un fallo de la web: se avisa y se salta (CI sin WebKit).
async function lanzarMotor(playwright, motor) {
  const tipo = playwright[motor];
  if (!tipo) return { aviso: `AVISO motor desconocido «${motor}» (valen chromium y webkit); se salta` };
  try { return { b: await tipo.launch() }; }
  catch (e) { return { aviso: `AVISO ${motor} no está disponible aquí (${String(e.message).split('\n')[0].slice(0, 120)}); se salta la medida. Para activarla: npx playwright install ${motor}` }; }
}

// Bajar `dy` píxeles: en el iPhone simulado (WebKit de móvil) no hay rueda de ratón y Playwright da error, así que se mueve la página
async function bajar(p, motor, dy) {
  if (motor === 'webkit') return p.evaluate(y => scrollBy({ top: y, behavior: 'instant' }), dy);
  return p.mouse.wheel(0, dy);
}

module.exports = { medirEnPagina, borrosas, lanzarMotor, bajar };
