// N9.49: auditoría visual de TODAS las pantallas (móvil y escritorio, claro y oscuro) con datos reales.
// Uso: servir `site` (python3 -m http.server 8765 -d site) y  node tests/e2e/auditoria_visual.cjs [base] [salida]
// Salida: capturas (docs/capturas/n9c/, ignoradas por git) y auditoria.json con los defectos medidos por pantalla.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const base = process.argv[2] || 'http://localhost:8765/';
  const out = process.argv[3] || '/home/user/novedades-discos/docs/capturas/n9c/';
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const disp = { movil: { viewport: { width: 412, height: 923 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true }, escritorio: { viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 } };
  const auditar = () => {
    const raiz = document.querySelector('dialog[open]') || document.body;
    const rgb = s => { const m = (s.match(/[\d.]+/g) || [0, 0, 0]).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
    const lum = ({ r, g, b }) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
    const fondo = e => { let n = e; while (n) { const c = rgb(getComputedStyle(n).backgroundColor); if (c.a > .9) return c; if (c.a > 0.01 && n.tagName !== 'HTML') return null; n = n.parentElement; } return { r: 255, g: 255, b: 255, a: 1 }; };
    const vis = e => e.offsetParent !== null || e.tagName === 'BODY';
    const nom = e => e.tagName.toLowerCase() + '.' + (String(e.className).split(' ')[0] || '');
    const conTexto = [...raiz.querySelectorAll('*')].filter(e => vis(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && !e.closest('[aria-hidden="true"]'));
    const unicos = a => [...new Set(a)].slice(0, 12);
    const tiny = unicos(conTexto.filter(e => parseFloat(getComputedStyle(e).fontSize) < 13).map(e => nom(e) + ':' + getComputedStyle(e).fontSize + ' «' + e.textContent.trim().slice(0, 16) + '»'));
    const cv = document.createElement('canvas').getContext('2d');
    const partidas = unicos(conTexto.filter(e => { const k = getComputedStyle(e); if (k.whiteSpace === 'nowrap') return false; cv.font = `${k.fontWeight} ${k.fontSize} ${k.fontFamily}`;
      const palabras = (e.textContent || '').trim().split(/\s+/).filter(w => w.length > 3 && !/https?:|@/.test(w)); const w = e.clientWidth; if (!w) return false;
      const pad = parseFloat(k.paddingLeft) + parseFloat(k.paddingRight); return palabras.some(p => cv.measureText(p).width > w - pad + 1 && k.display !== 'inline'); }).map(e => nom(e) + ' «' + e.textContent.trim().slice(0, 18) + '» ' + e.clientWidth + 'px'));
    const dianas = [...raiz.querySelectorAll('button,a,input,select,summary,[role=tab],[role=button]')].filter(e => vis(e) && e.getBoundingClientRect().width > 0 && getComputedStyle(e).display !== 'inline');
    const m24 = dianas.filter(e => { const r = e.getBoundingClientRect(); return r.width < 24 || r.height < 24; });
    const m44 = dianas.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; });
    const contraste = unicos(conTexto.map(e => { const g = fondo(e); if (!g) return null; const k = getComputedStyle(e), f = rgb(k.color); const L1 = lum(f), L2 = lum(g); const cr = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
      const grande = parseFloat(k.fontSize) >= 24 || (parseFloat(k.fontSize) >= 18.66 && +k.fontWeight >= 700); return cr < (grande ? 3 : 4.5) ? nom(e) + ' ' + cr.toFixed(2) + ' «' + e.textContent.trim().slice(0, 14) + '»' : null; }).filter(Boolean));
    const sinNombre = unicos(dianas.filter(e => !(e.getAttribute('aria-label') || e.textContent.trim() || e.title || e.getAttribute('aria-labelledby') || (e.labels && e.labels.length) || e.placeholder)).map(nom));
    const sinAlt = unicos([...raiz.querySelectorAll('img')].filter(i => vis(i) && !i.hasAttribute('alt')).map(i => i.src.slice(-30)));
    const t = raiz.querySelectorAll('h1,h2,h3,h4');
    return { fuentePx: unicos(conTexto.map(e => parseFloat(getComputedStyle(e).fontSize))).sort((a, b) => a - b).slice(0, 4), cuerpoPx: getComputedStyle(document.body).fontSize,
      tiny, partidas, dianas: dianas.length, menores24: m24.length, menores44: m44.length, ej24: unicos(m24.map(e => nom(e) + ':' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height))),
      contraste, sinNombre, sinAlt, desborda: document.documentElement.scrollWidth - innerWidth, alto: document.documentElement.scrollHeight, titulos: t.length };
  };
  const foco = async (p) => { const r = { paradas: 0, sinFoco: [] }; await p.evaluate(() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }); await p.waitForTimeout(300);
    for (let i = 0; i < 24; i++) { await p.keyboard.press('Tab'); const x = await p.evaluate(() => { const e = document.activeElement; if (!e || e === document.body) return null; const k = getComputedStyle(e);
        const hijo = e.querySelector('.portada'), kh = hijo ? getComputedStyle(hijo) : null; /* la tarjeta dibuja el contorno en su portada */ const ok = (e.type === 'date' && !e.matches(':focus-visible')) /* 4.ª parada de un campo de fecha: el botón nativo del calendario, que dibuja su propio foco */ || (kh && parseFloat(kh.outlineWidth) > 0 && kh.outlineStyle !== 'none') || (parseFloat(k.outlineWidth) > 0 && k.outlineStyle !== 'none') || (k.boxShadow && k.boxShadow !== 'none') || k.textDecorationLine.includes('underline') && false; return { n: e.tagName.toLowerCase() + '.' + (String(e.className).split(' ')[0] || e.id), ok: !!ok, enCaja: !!e.closest('dialog'), tapado: (() => { e.scrollIntoView({ block: 'nearest' }); const r = e.getBoundingClientRect(); if (!r.width) return false; const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!t && !e.contains(t) && !t.contains(e); })() }; });
      if (x) { r.paradas++; if (!x.ok) r.sinFoco.push(x.n); if (x.tapado) (r.tapados = r.tapados || []).push(x.n); } }
    r.sinFoco = [...new Set(r.sinFoco)].slice(0, 8); if (r.tapados) r.tapados = [...new Set(r.tapados)].slice(0, 8); return r; };
  // N9.24: axe-core (si está instalado: npm i axe-core en cualquier sitio resoluble) para 1.4.3 y cálculo propio para 1.4.11 (bordes de campos y casillas)
  let AXE = null; for (const q of ['axe-core', '/home/user/novedades-discos/node_modules/axe-core']) { try { AXE = require.resolve(q + '/axe.min.js'); break; } catch (e) {} }
  const axe = async p => { if (!AXE) return null; try { await p.addScriptTag({ path: AXE }); return await p.evaluate(async () => { const r = await window.axe.run(document, { runOnly: ['color-contrast'], resultTypes: ['violations'] });
    const n = []; for (const v of r.violations) for (const x of v.nodes) n.push((x.any[0] ? x.any[0].message : '').replace(/Element has insufficient color contrast of /, '').slice(0, 70) + ' ' + x.target.join(' ').slice(0, 50)); return { fallan: n.length, ejemplos: [...new Set(n)].slice(0, 6) }; }); } catch (e) { return { error: String(e).slice(0, 80) }; } };
  const controles3 = () => { const rgb = s => { const m = (s.match(/[\d.]+/g) || [0, 0, 0]).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
    const lum = ({ r, g, b }) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
    const cr = (a, b) => (Math.max(lum(a), lum(b)) + .05) / (Math.min(lum(a), lum(b)) + .05);
    const fondo = e => { let n = e.parentElement; while (n) { const c = rgb(getComputedStyle(n).backgroundColor); if (c.a > .9) return c; n = n.parentElement; } return { r: 255, g: 255, b: 255, a: 1 }; };
    const raiz = document.querySelector('dialog[open]') || document.body; const mal = [];
    for (const e of raiz.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea')) { if (e.offsetParent === null) continue; const k = getComputedStyle(e), g = fondo(e); const b = rgb(k.borderTopColor), tieneB = parseFloat(k.borderTopWidth) > 0 && b.a > .1; const f = rgb(k.backgroundColor);
      const ok = (tieneB && cr(b, g) >= 3) || (f.a > .9 && cr(f, g) >= 3); if (!ok) mal.push(e.tagName.toLowerCase() + '#' + (e.id || e.type) + ' borde ' + (tieneB ? cr(b, g).toFixed(2) : 'sin')); }
    return [...new Set(mal)].slice(0, 8); };
  const res = {};
  for (const esquema of ['light', 'dark']) for (const [dn, o] of Object.entries(disp)) {
    const ctx = await b.newContext({ ...o, locale: 'es-ES', colorScheme: esquema, serviceWorkers: 'block' }); const p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(String(e)));
    const ir = async (q) => { await p.goto(base + q); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 60000 }); await p.waitForTimeout(900); };
    const nombreArtista = async () => p.evaluate(() => { const c = {}; DATOS.discos.forEach(d => c[d.artista] = (c[d.artista] || 0) + 1); return Object.entries(c).filter(([n, k]) => k >= 3 && k < 30).sort((a, b) => b[1] - a[1])[1][0]; });
    const pantallas = {
      'novedades-tarjetas': async () => { await ir(''); },
      'novedades-lista': async () => { await ir(''); await p.click('#abrirFiltros'); await p.waitForTimeout(400); await p.click('#vLista'); await p.keyboard.press('Escape'); await p.waitForTimeout(800); },
      'novedades-tabla': async () => { await ir(''); await p.click('#abrirFiltros'); await p.waitForTimeout(400); await p.click('#vTabla'); await p.keyboard.press('Escape'); await p.waitForTimeout(800); },
      'lo-mejor': async () => { await ir('?orden=mejor'); },
      'proximos-calendario': async () => { await ir('?orden=calendario'); },
      'proximos-esperados': async () => { await ir('?orden=calendario'); await p.click('[data-vista-prox="esperados"]').catch(() => {}); await p.waitForTimeout(700); },
      'mi-musica': async () => { await ir(''); await p.evaluate(() => { const l = {}; DATOS.discos.slice(0, 6).forEach((d, i) => { l[d.id] = { a: d.artista, t: d.titulo, f: d.fecha, guardado: d.fecha, e: { [['luego', 'fav', 'escuchado'][i % 3]]: d.fecha } }; }); localStorage.setItem('nd:milista', JSON.stringify(l)); }); await ir('?milista=1'); },
      'artista': async () => { await ir('?artista=' + encodeURIComponent(await nombreArtista())); },
      'buscador-sugerencias': async () => { await ir(''); await p.fill('#q', 'wil'); await p.waitForTimeout(900); },
      'buscador-sin-resultados': async () => { await ir('?q=zzzqqqxx'); },
      'filtros': async () => { await ir(''); await p.click('#abrirFiltros'); await p.waitForTimeout(700); },
      'generos': async () => { await ir('?generos=1'); },
      'leyenda': async () => { await ir(''); await p.locator('.abre-leyenda').first().click({ timeout: 4000 }).catch(() => {}); await p.waitForTimeout(600); },
      'ficha': async () => { await ir(''); await p.locator('#contenido .tarjeta').first().click(); await p.waitForTimeout(2200); },
      'pie': async () => { await ir(''); await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await p.waitForTimeout(500); },
    };
    for (const [pn, f] of Object.entries(pantallas)) {
      try { await p.goto(base); await p.evaluate(() => localStorage.clear()); await f(); const a = await p.evaluate(auditar); a.axe = await axe(p); a.controles3 = await p.evaluate(controles3); a.foco = esquema === 'light' ? await foco(p) : undefined; a.errores = errs.slice(-2);
        (res[pn] = res[pn] || {})[dn + '-' + esquema] = a;
        if (esquema === 'light') await p.screenshot({ path: `${out}${pn}-${dn}.png` });
      } catch (e) { (res[pn] = res[pn] || {})[dn + '-' + esquema] = { error: String(e).slice(0, 120) }; }
    }
    await ctx.close();
  }
  fs.writeFileSync(out + 'auditoria.json', JSON.stringify(res, null, 1));
  await b.close();
  console.log('hecho', Object.keys(res).length, 'pantallas');
})();
