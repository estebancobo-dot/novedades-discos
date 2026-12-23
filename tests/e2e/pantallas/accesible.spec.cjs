// N9.521/N9.553: contraste, tamaño de lo que se toca, nombres y foco de cada pantalla con axe-core, en oscuro (móvil), en claro (móvil estrecho) y en
// escritorio. Antes era una medida del 13-dic guardada en un fichero: un contraste roto hoy no la ponía en rojo.
const { test, expect, CASOS, preparar, abrir, abreBuscar } = require('./web.cjs');
const AXE = require.resolve('axe-core/axe.min.js'), NORMAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
test.beforeEach(({}, info) => test.skip(info.project.name === 'movil-en' || !!process.env.URL, 'el idioma no cambia los colores, y la publicada es la misma web'));

async function sinFallos(page, donde) {
  if (!await page.evaluate(() => !!window.axe)) await page.addScriptTag({ path: AXE });
  const mal = await page.evaluate(async normas => (await axe.run(document, { runOnly: normas, resultTypes: ['violations'] })).violations.map(v => `${v.id} ×${v.nodes.length}: ${v.nodes.slice(0, 3).map(n => n.target.join(' ') + ' — ' + (n.any[0]?.message || n.failureSummary || '').slice(0, 140)).join(' | ')}`), NORMAS);
  expect.soft(mal, donde).toEqual([]);
}
for (const caso of Object.keys(CASOS)) test(`${caso}: se lee y se toca bien (axe)`, async ({ page, datos }) => {
  const guardados = caso === 'mi_musica' ? Object.fromEntries(datos.top.slice(0, 3).map(d => [d.id, { a: d.artista, t: d.titulo, f: d.fecha, guardado: '2026-12-01', e: { luego: 1 } }])) : null;
  await preparar(page, { guardados }); await abrir(page, caso, datos); await sinFallos(page, caso);
});
test('la ficha, el buscador, los géneros y los filtros se leen y se tocan bien (axe)', async ({ page, datos }) => {
  await preparar(page);
  await page.goto('./#disco=' + datos.top[0].id); await page.locator('#ficha[open] .f-titulo').waitFor(); await sinFallos(page, 'ficha');
  await abrir(page, 'portada', datos); await abreBuscar(page); await page.locator('#q').fill('love'); await page.locator('#sugerencias [role=option]').first().waitFor(); await sinFallos(page, 'buscador');
  await abrir(page, 'portada', datos); await page.locator('#secExplorar').click(); await page.locator('.genero').first().waitFor(); await sinFallos(page, 'géneros');
});
test('con el teclado siempre se ve dónde se está', async ({ page, datos }) => {
  await preparar(page); await abrir(page, 'portada', datos);
  const mal = [];
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press('Tab');
    const x = await page.evaluate(() => {
      const e = document.activeElement; if (!e || e === document.body) return null; const r = e.getBoundingClientRect();
      const contorno = x => { const k = getComputedStyle(x); return k.outlineStyle !== 'none' && parseFloat(k.outlineWidth) >= 1; };
      const visto = contorno(e) || [...e.querySelectorAll('.portada')].some(contorno), arriba = r.width && document.elementFromPoint(Math.min(innerWidth - 1, r.left + r.width / 2), Math.min(innerHeight - 1, Math.max(0, r.top + r.height / 2)));
      return { q: `${e.tagName}.${e.className}`.slice(0, 60), visto, tapado: !!arriba && !e.contains(arriba) && !arriba.contains(e) };
    });
    if (x && (!x.visto || x.tapado)) mal.push(`${x.q}${x.visto ? '' : ' sin contorno'}${x.tapado ? ' tapado' : ''}`);
  }
  expect([...new Set(mal)]).toEqual([]);
});
