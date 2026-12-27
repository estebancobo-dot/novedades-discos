// N9.602 (mensajes 496, 498 y 511): cada pantalla se compara con su captura guardada, con datos quietos (fijos.json). Si algo se mueve, crece o cambia de color, falla
// y enseña la diferencia. Si el cambio es a propósito: --update-snapshots, y mirar las capturas nuevas antes de subirlas.
const { test, expect } = require('./web.cjs'), FIJOS = require('./fijos.json');
const GRIS = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNoaGgAAAMEAYFL09IQAAAAAElFTkSuQmCC', 'base64');
const PANTALLAS = { portada: './', mejor: './?orden=mejor&anio=2025', proximos: './?orden=calendario', filtrada: './?familia=rock', filtros: './', letra_doble: './', artista: './?artista=Turnstile', ficha: './?orden=mejor&anio=2025#disco=turnstile-never-enough', mi_musica: './?milista=1' };
test.skip(() => !!process.env.URL, 'con los datos quietos: solo con la web servida aquí');
for (const [nombre, url] of Object.entries(PANTALLAS))
  test(`aspecto de ${nombre}`, async ({ page }) => {
    await page.clock.setFixedTime(new Date(FIJOS.hoy + 'T10:00:00Z'));
    await page.route(/\/data\/.*\.json/, r => { const d = FIJOS[new URL(r.request().url()).pathname.split('/data/')[1]]; return d ? r.fulfill({ json: d }) : r.fulfill({ status: 404, body: '' }); });
    await page.route(u => /\.(webp|avif|jpe?g|png)$/.test(u.pathname), r => r.fulfill({ body: GRIS, contentType: 'image/png' }));
    await page.goto(url);
    await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('#esqueletoLista, .a-cargando, .previa, #ficha[aria-busy]') && document.querySelector('#contenido').children.length && !document.querySelector('#contenido[aria-busy=true]') && !necesitaCompleto());
    if (nombre === 'filtros') { await page.locator('#abrirFiltros').click(); await page.mouse.move(0, 0); }
    if (nombre === 'ficha') await expect(page.locator('#ficha')).toBeVisible();
    // la letra de prueba puede llegar después de centrar el género elegido (en un teléfono ya está puesta): se vuelve a centrar
    await page.evaluate(async () => { do { await document.fonts.ready; await new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok))); } while (document.fonts.status !== 'loaded'); const n = document.querySelector('#familias'), a = n.querySelector('[aria-selected="true"]'); n.scrollLeft = a ? a.offsetLeft - (n.clientWidth - a.offsetWidth) / 2 : 0; });
    if (nombre === 'letra_doble') await page.addStyleTag({ content: 'body{-webkit-text-size-adjust:200%;text-size-adjust:200%}' });
    // la estrella no está en la letra de prueba: cada máquina la saca de otra letra suya
    await page.evaluate(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) if (w.currentNode.data.includes('★')) w.currentNode.data = w.currentNode.data.replace(/★ ?/g, ''); });
    await expect(page).toHaveScreenshot(`${nombre}.png`);
  });
