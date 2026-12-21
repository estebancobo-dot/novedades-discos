// N9.328: comprobador de tamaño de las portadas (usado por fluidez.cjs). Compara el ancho REAL de cada imagen (naturalWidth) con el que
// necesita la pantalla (clientWidth × dpr): ratio > 2 = sobredimensionada (se baja de más), ratio < 0,9 = borrosa (se estira).
// Solo sirve con imágenes propias (img/…): las externas se sustituyen en la prueba por una imagen mínima y su naturalWidth no vale.
// Los umbrales son parámetros (no hay datos en el código): fluidez.cjs los lee de data/presupuesto_rendimiento.yaml si existen.

// Se ejecuta DENTRO de la página (page.evaluate). Debe ser autocontenida: no usa nada de fuera.
function medirEnPagina(opt) {
  const dpr = window.devicePixelRatio || 1, salida = [];
  for (const im of document.querySelectorAll(opt.selector)) {
    if (!im.complete || !im.naturalWidth || !im.clientWidth) continue;
    const src = im.currentSrc || im.src || '';
    if (opt.solo_propias && !/\/img\//.test(src)) continue;
    const tarjeta = im.closest('.tarjeta') ? 'tarjeta' : im.closest('#ficha') ? 'ficha' : im.closest('.artista-cab, .artista') ? 'artista' : 'otro';
    salida.push({ src: src.slice(-48), contenedor: tarjeta, natural: im.naturalWidth, necesita: Math.round(im.clientWidth * dpr), dpr });
  }
  return salida;
}

// Pura (se prueba sin navegador): clasifica las medidas.
function resumir(medidas, { alto = 2, bajo = 0.9 } = {}) {
  alto = alto ?? 2; bajo = bajo ?? 0.9;
  const r = { total: medidas.length, sobredimensionadas: 0, borrosas: 0, peor_ratio: 0, por_contenedor: {}, ejemplos: [] };
  for (const m of medidas) {
    const ratio = m.necesita > 0 ? m.natural / m.necesita : 1;
    const c = (r.por_contenedor[m.contenedor] ||= { total: 0, sobredimensionadas: 0, borrosas: 0 });
    c.total++;
    if (ratio > alto) { r.sobredimensionadas++; c.sobredimensionadas++; }
    else if (ratio < bajo) { r.borrosas++; c.borrosas++; }
    else continue;
    r.peor_ratio = Math.max(r.peor_ratio, ratio > 1 ? ratio : 1 / ratio);
    if (r.ejemplos.length < 8) r.ejemplos.push({ ...m, ratio: +ratio.toFixed(2) });
  }
  r.peor_ratio = +r.peor_ratio.toFixed(2);
  return r;
}

// Un navegador que no está instalado no es un fallo de la web: se avisa y se salta (CI sin WebKit).
async function lanzarMotor(playwright, motor) {
  const tipo = playwright[motor];
  if (!tipo) return { aviso: `AVISO motor desconocido «${motor}» (valen chromium y webkit); se salta` };
  try { return { b: await tipo.launch() }; }
  catch (e) { return { aviso: `AVISO ${motor} no está disponible aquí (${String(e.message).split('\n')[0].slice(0, 120)}); se salta la medida. Para activarla: npx playwright install ${motor}` }; }
}

module.exports = { medirEnPagina, resumir, lanzarMotor };
