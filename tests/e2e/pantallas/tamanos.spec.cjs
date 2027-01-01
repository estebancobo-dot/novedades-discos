// 28-dic: el recorrido nocturno vio en una tableta fotos de 788 px hechas con una copia de 400 habiendo otra de 800: el ancho que declara cada foto (`sizes`) estaba escrito a ojo.
// Y al revés: Explorar en una tableta y todo el estilo «escenario» pedían el doble, y con conexión normal las fotos a la vista esperaban a las otras.
// Se mira en todas las pantallas, formas de ver, estilos y anchos, sin bajar ninguna foto: lo que ocupa cada foto y lo que pide se parecen.
const { test, expect, preparar } = require('./web.cjs'), fs = require('fs'), path = require('path');
const ANCHOS = [360, 412, 600, 820, 1024, 1440], VISTAS = ['rejilla', 'lista', 'tabla', 'grande'], FALTA = 1.25, SOBRA = 1.6;      // las filas cambian de número a ciertos anchos y entre uno y otro nunca coincide del todo
const PANTALLAS = ['', '?familia=metal', '?orden=mejor&anio=2025', '?orden=mejor&periodo=listas&anio=2025', '?orden=calendario', '?generos=1', '?generos=sellos', '?sello=Nuclear+Blast', '?artista=Turnstile', '?q=nashville'];
for (const estilo of ['revista', 'vinilo', 'escenario', 'fanzine']) test(`cada foto pide lo que ocupa (${estilo})`, async ({ browser, baseURL }, info) => {
  test.skip(info.project.name !== 'movil-es', 'los anchos los pone la prueba'); test.setTimeout(180000);
  const malas = new Map(), miradas = new Set();
  await Promise.all(VISTAS.map(async vista => {
    const c = await browser.newContext({ baseURL, viewport: { width: 412, height: 900 }, serviceWorkers: 'block' }), p = await c.newPage(); await c.route(/\.avif|\.webp|dzcdn|coverartarchive|bcbits/, r => r.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000"/>' }));
    await p.addInitScript(([v, e]) => { localStorage.setItem('nd:vista', JSON.stringify(v)); localStorage.setItem('nd:estilo', JSON.stringify(e)); }, [vista, estilo]);
    for (const q of PANTALLAS) {
      await p.goto('./' + q); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido img')); await p.waitForTimeout(500);
      for (const width of ANCHOS) {
        await p.setViewportSize({ width, height: 900 });
        for (const [x, n] of await p.evaluate(([falta, sobra]) => {
          const m = new Map(); let n = 0;
          for (const i of document.querySelectorAll('#contenido img[sizes]')) {
            const ocupa = i.getBoundingClientRect().width; if (!ocupa) continue; n++;
            const s = i.sizes.split(',').map(x => x.trim()).find(x => !x.startsWith('(') || matchMedia(/^\([^)]*\)/.exec(x)[0]).matches).replace(/^\([^)]*\)\s*/, ''), pide = parseFloat(s) * (s.endsWith('vw') ? innerWidth / 100 : 1);
            const foto = Math.max(ocupa, i.getBoundingClientRect().height);      // recortada, cuenta su lado mayor
            if (!(ocupa <= pide * falta && pide <= foto * sobra)) m.set(`${i.closest('[data-seccion]')?.dataset.seccion || i.closest('[class]').className}: ${Math.round(ocupa)} px y pide ${Math.round(pide)}`, 1);
          }
          return [...m, ['', n]];
        }, [FALTA, SOBRA])) if (x) malas.set(`${q || 'portada'} · ${vista} · ${width} · ${x}`, 1); else if (n) miradas.add(q + vista + width);
      }
    }
    await c.close();
  }));
  expect(miradas.size, 'pantallas con fotos').toBeGreaterThan(200); expect([...malas.keys()]).toEqual([]);
});
test('en «portadas grandes» la primera fila está completa', async ({ page }, info) => {      // en tableta y ordenador, el primer disco se quedaba solo con un hueco al lado
  test.skip(info.project.name !== 'movil-es', 'el ancho lo pone la prueba');
  await page.addInitScript(() => localStorage.setItem('nd:vista', '"grande"'));
  for (const [width, porFila] of [[820, 2], [1440, 3]]) for (const q of ['', '?orden=calendario&prox=esperados', '?familia=metal']) {
    await page.setViewportSize({ width, height: 1000 }); await page.goto('./' + q); await page.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido .tarjeta img'));
    const enFila = await page.evaluate(() => { const t = [...document.querySelectorAll('#contenido .tarjeta')].map(e => Math.round(e.getBoundingClientRect().top)); return t.filter(x => x === t[0]).length; });
    expect(enFila, `${width} px ${q || 'portada'}`).toBe(porFila);
  }
});
