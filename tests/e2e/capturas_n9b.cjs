// N9.15: captura y MIDE las partes de la web que no cubría capturas_n9.cjs.
// Uso: servir `site` (python3 -m http.server 8765 -d site) y  node tests/e2e/capturas_n9b.cjs [base] [salida]
// Salida: capturas .jpg (docs/capturas/n9b/, ignoradas por git) y medidas.json con estilos calculados.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  const base = process.argv[2] || 'http://localhost:8765/';
  const out = process.argv[3] || '/home/user/novedades-discos/docs/capturas/n9b/';
  fs.mkdirSync(out, { recursive: true });
  const disp = {
    movil: { viewport: { width: 412, height: 923 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
    escritorio: { viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 },
  };
  const medidas = {};
  // estilos calculados de una lista de selectores {nombre: selector}
  const estilos = (sel) => {
    const r = {};
    for (const [n, s] of Object.entries(sel)) {
      const e = document.querySelector(s);
      if (!e || !e.getBoundingClientRect().width) { r[n] = null; continue; }
      const c = getComputedStyle(e), g = e.getBoundingClientRect();
      r[n] = { texto: (e.textContent || '').trim().slice(0, 24), fuente: c.fontFamily.split(',')[0].replace(/"/g, ''), px: c.fontSize, peso: c.fontWeight, lh: c.lineHeight, color: c.color, fondo: c.backgroundColor, w: Math.round(g.width), h: Math.round(g.height), pad: c.padding, radio: c.borderRadius };
    }
    return r;
  };
  const controles = () => {
    const bs = [...document.querySelectorAll('button,a,input,select,summary,[role=tab]')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 0 && e.closest('dialog,#contenido,header,footer,#panel,body') );
    const alto = e => e.getBoundingClientRect();
    const m24 = bs.filter(e => alto(e).width < 24 || alto(e).height < 24);
    const m44 = bs.filter(e => alto(e).width < 44 || alto(e).height < 44);
    return { total: bs.length, menores24: m24.length, menores44: m44.length, ejemplos24: m24.slice(0, 6).map(e => (e.id || e.className || e.tagName) + ':' + Math.round(alto(e).width) + 'x' + Math.round(alto(e).height)), scrollW: document.documentElement.scrollWidth, anchoVent: innerWidth };
  };
  for (const [dn, o] of Object.entries(disp)) {
    const ctx = await b.newContext({ ...o, locale: 'es-ES', serviceWorkers: 'block' }); const p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(String(e)));
    const ir = async (q) => { await p.goto(base + q); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 }); await p.waitForTimeout(800); };
    const foto = async (n, el) => { const f = `${out}${n}-${dn}.jpg`; if (el) await p.locator(el).first().screenshot({ path: f, type: 'jpeg', quality: 70 }).catch(async () => p.screenshot({ path: f, type: 'jpeg', quality: 70 })); else await p.screenshot({ path: f, type: 'jpeg', quality: 70 }); };
    const M = (n, v) => { (medidas[n] = medidas[n] || {})[dn] = v; };

    // 1. sugerencias del buscador
    await ir(''); await p.fill('#q', 'wil'); await p.waitForTimeout(900);
    await foto('01-sugerencias');
    M('sugerencias', await p.evaluate(() => { const s = document.querySelector('#sugerencias'); const it = [...s.querySelectorAll('li,button,a,[role=option]')]; return { visible: !!(s && s.offsetParent), n: it.length, primero: it[0] ? { h: Math.round(it[0].getBoundingClientRect().height), px: getComputedStyle(it[0]).fontSize } : null, ancho: Math.round(s.getBoundingClientRect().width) }; }));

    // 2. vistas lista y tabla
    await ir('');
    for (const [v, id] of [['lista', '#vLista'], ['tabla', '#vTabla']]) {
      await p.click('#abrirFiltros'); await p.waitForTimeout(500); await p.click(id); await p.keyboard.press('Escape'); await p.waitForTimeout(800); await foto('02-vista-' + v);
      M('vista-' + v, await p.evaluate(() => { const c = document.querySelector('#contenido'); const f = c.querySelector('.tarjeta,tr,.fila,[data-id]'); return { filaH: f ? Math.round(f.getBoundingClientRect().height) : null, filas: c.querySelectorAll('.tarjeta,tr,.fila,[data-id]').length, desborde: document.documentElement.scrollWidth - innerWidth }; }));
    }
    await p.click('#abrirFiltros').catch(() => {}); await p.click('#vRejilla').catch(() => {}); await p.keyboard.press('Escape');

    // 3. ficha completa (todas las secciones)
    await ir('');
    await p.locator('#contenido .tarjeta, #contenido [data-id]').first().click(); await p.waitForTimeout(1800);
    await p.evaluate(() => { const f = document.querySelector('#ficha'); f.scrollTop = f.scrollHeight; });
    await p.waitForTimeout(500); await foto('03-ficha-abajo');
    M('ficha', await p.evaluate(() => { const f = document.querySelector('#ficha'); return { alto: f.scrollHeight, secciones: [...f.querySelectorAll('h2,h3,summary')].map(h => h.textContent.trim().slice(0, 36)), enlacesServicio: [...f.querySelectorAll('a[href]')].filter(a => /spotify|apple|tidal|deezer|bandcamp|youtube|qobuz/i.test(a.href)).map(a => Math.round(a.getBoundingClientRect().height)).slice(0, 12) }; }));
    medidas.ficha[dn].controles = await p.evaluate(controles);
    await p.keyboard.press('Escape'); await p.waitForTimeout(400);

    // 4. artista: discografía
    await ir('?artista=Current%20Joys'); await foto('04-artista');
    M('artista', await p.evaluate(controles));

    // 5. Mi música con discos guardados
    await ir('');
    await p.evaluate(() => { const l = {}; DATOS.discos.slice(0, 6).forEach((d, i) => { l[d.id] = { a: d.artista, t: d.titulo, f: d.fecha, guardado: d.fecha, e: { [['luego', 'fav', 'escuchado'][i % 3]]: d.fecha } }; }); localStorage.setItem('nd:milista', JSON.stringify(l)); });
    await ir('?milista=1'); await foto('05-mi-musica');
    M('mi-musica', await p.evaluate(controles));
    await p.evaluate(() => localStorage.removeItem('nd:milista'));

    // 6. leyenda (diálogo)
    await ir('');
    const ley = await p.locator('.abre-leyenda').first().click({ timeout: 4000 }).then(() => true).catch(() => false);
    if (ley) { await p.waitForTimeout(600); await foto('06-leyenda'); M('leyenda', await p.evaluate(() => ({ alto: document.querySelector('#leyenda').scrollHeight, h2: getComputedStyle(document.querySelector('#leyendaTitulo')).fontSize }))); await p.keyboard.press('Escape'); } else M('leyenda', { error: 'no se encontró el botón .abre-leyenda en la portada' });

    // 7. pie
    await ir(''); await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await p.waitForTimeout(500); await foto('07-pie');
    M('pie', await p.evaluate(estilos, { texto: 'footer.pie p', enlace: 'footer.pie a', boton: '#copiaGuardar' }));

    // 8. modo oscuro
    await ctx.close();
    const c2 = await b.newContext({ ...o, locale: 'es-ES', colorScheme: 'dark', serviceWorkers: 'block' }); const p2 = await c2.newPage();
    await p2.goto(base); await p2.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 }); await p2.waitForTimeout(800);
    await p2.screenshot({ path: `${out}08-oscuro-${dn}.jpg`, type: 'jpeg', quality: 70 });
    M('oscuro', await p2.evaluate(estilos, { body: 'body', tarjeta: '#contenido .tarjeta', titulo: '#contenido .tarjeta h3, #contenido .tarjeta .titulo', buscador: '#q' }));
    await p2.locator('#contenido .tarjeta, #contenido [data-id]').first().click(); await p2.waitForTimeout(1500);
    await p2.screenshot({ path: `${out}08-oscuro-ficha-${dn}.jpg`, type: 'jpeg', quality: 70 });
    await c2.close();

    // 9. inglés, sello, suscripción, calendario con día elegido
    const c3 = await b.newContext({ ...o, locale: 'en-US', serviceWorkers: 'block' }); const p3 = await c3.newPage();
    p3.on('pageerror', e => errs.push(String(e)));
    const ir3 = async (q) => { await p3.goto(base + q); await p3.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 }); await p3.waitForTimeout(800); };
    await ir3('?lang=en'); await p3.screenshot({ path: `${out}09-ingles-${dn}.jpg`, type: 'jpeg', quality: 70 });
    M('ingles', await p3.evaluate(controles));
    const sello = await p3.evaluate(() => { const c = {}; DATOS.discos.forEach(d => { if (d.sello && !/^\[/.test(d.sello)) c[d.sello] = (c[d.sello] || 0) + 1; }); return Object.entries(c).sort((a, b) => b[1] - a[1])[0]?.[0]; });
    await ir3('?sello=' + encodeURIComponent(sello || '')); await p3.screenshot({ path: `${out}10-sello-${dn}.jpg`, type: 'jpeg', quality: 70 });
    M('sello', { sello, ...(await p3.evaluate(controles)) });
    await ir3(''); await p3.click('#abrirFiltros'); await p3.waitForTimeout(700);
    await p3.evaluate(() => document.querySelector('#suscribir').scrollIntoView());
    await p3.waitForTimeout(400); await p3.screenshot({ path: `${out}11-suscripcion-${dn}.jpg`, type: 'jpeg', quality: 70 });
    M('suscripcion', await p3.evaluate(() => ({ enlaces: [...document.querySelectorAll('#suscribir a')].map(a => ({ t: a.textContent.trim().slice(0, 20), h: Math.round(a.getBoundingClientRect().height), w: Math.round(a.getBoundingClientRect().width) })) })));
    await p3.keyboard.press('Escape');
    await ir3('?orden=calendario'); await p3.waitForTimeout(500);
    const dia = p3.locator('button.cal-dia[data-dia]:not([disabled])').nth(10);
    if (await dia.count()) { await dia.click().catch(() => {}); await p3.waitForTimeout(700); }
    await p3.screenshot({ path: `${out}12-calendario-dia-${dn}.jpg`, type: 'jpeg', quality: 70 });
    M('calendario-dia', await p3.evaluate(() => { const d = [...document.querySelectorAll('.cal-dia')]; const r = d[0] ? d[0].getBoundingClientRect() : null; return { dias: d.length, celda: r ? Math.round(r.width) + 'x' + Math.round(r.height) : null, activo: !!document.querySelector('.cal-dia.activo'), desborde: document.documentElement.scrollWidth - innerWidth }; }));
    await c3.close();
    M('errores_js', errs);
  }
  fs.writeFileSync(out + 'medidas.json', JSON.stringify(medidas, null, 1));
  console.log(JSON.stringify(medidas, null, 1));
  await b.close();
})();
