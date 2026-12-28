// Mensaje 693 (27-dic): cada clase de enlace de cada pantalla, tocada con el dedo como una persona. Cuánto tardan en estar el texto y las fotos que se ven del destino.
//   --explica: de cada foto que no estaba al salir el texto, si se había preparado
// Uso: node tests/e2e/enlaces.cjs URL [--solo disco-artista,…] [--json fichero] [--tope ms] [--veces n] [--deezer ms]
//   --tope: falla si las fotos tardan más (mediana). --deezer: cuánto tarda de más cada foto de Deezer (para ver que no arrastra a las nuestras)
const { chromium } = require('playwright'), fs = require('fs');
const arg = (k, x) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : x; };
const URL_BASE = process.argv[2], VECES = +arg('veces', 3), TOPE = +arg('tope', 0), DEEZER = +arg('deezer', 0), SOLO = arg('solo', '').split(',').filter(Boolean);
// [nombre, pantalla de salida (dirección), preparar (en la página; opcional), qué se toca]
const unDisco = 'await abrirFicha(DATOS.discos.filter(d => d.portada && d.sello && d.subgeneros.length && d.n_resenas)[4 + N].id)', unArtista = 'irArtista(["Metallica", "Wilco", "Opeth"][N % 3])';
const CASOS = [
  ['portada-disco', '', '', '#contenido .tarjeta[data-id]'], ['portada-género', '', '', '#familias button:nth-of-type(3)'], ['portada-ver todo', '', '', '#contenido .ver-todo[data-ver]'],
  ['portada-sello', '', '', '#contenido .sellos-carril [data-ir-sello]'], ['lista-disco', '?familia=metal', '', '#contenido .tarjeta[data-id]'], ['lista-otro género', '?familia=metal', '', '#familias button:nth-of-type(4)'],
  ['tabla-disco', '?familia=metal', 'ponerVista("tabla")', '#contenido .abre-ficha'],
  ['disco-artista', '', unDisco, '#fichaArtista'], ['disco-sello', '', unDisco, '#fichaSello'], ['disco-subgénero', '', unDisco, '#ficha [data-filtro-sub]'], ['disco-relacionado', '', unDisco, '#ficha [data-abrir]'],
  ['disco-siguiente', '', 'await abrirFicha(idsLista()[1 + N])', '#fSiguiente'], ['disco-lista del año', '', 'await abrirFicha(DATOS.discos.filter(d => d.portada && d.listas?.length)[N].id)', '#ficha [data-ir-lista]'],
  ['artista-disco', '', unArtista, '#contenido .tarjeta[data-id]'], ['artista-parecido', '', unArtista, '#contenido [data-ir-artista]'], ['artista-sello', '', unArtista, '#contenido [data-ir-sello]'], ['artista-subgénero', '', unArtista, '#contenido [data-filtro-sub]'],
  ['menú-lo mejor', '', '', '#secMejor'], ['menú-próximos', '', '', '#secProximos'], ['menú-explorar', '', '', '#secExplorar'], ['menú-novedades', '?orden=mejor', '', '#secNovedades'],
  ['lo mejor-disco', '', 'irSeccion("mejor")', '#contenido [data-id]'], ['lo mejor-listas', '', 'irSeccion("mejor")', '[data-periodo=listas]'], ['listas-una', '', 'irSeccion("mejor", { periodo: "listas" })', '#contenido [data-ir-lista]'],
  ['explorar-género', '', 'irSeccion("explorar")', '#contenido [data-sub]'], ['explorar-sellos', '', 'irSeccion("explorar")', '[data-indice=sellos]'], ['sellos-uno', '', 'irSeccion("explorar"); irIndice("sellos")', '#sellosLista [data-ir-sello]'],
  ['próximos-disco', '', 'irSeccion("proximos")', '#contenido [data-id]'], ['próximos-día', '', 'irSeccion("proximos")', '#contenido .cal-dia[data-dia]:not(.activo)'],
  ['buscar-artista', '', 'BUSCA', '#sugerencias [data-artista]'], ['buscar-sello', '', 'BUSCA:nuclear blast', '#sugerencias [data-sello]'], ['buscar-disco', '', 'BUSCA:the circus', '#sugerencias [data-id]'],
].filter(c => !SOLO.length || SOLO.includes(c[0]));
const mediana = l => { const s = l.filter(x => x != null).sort((a, b) => a - b); return s.length ? s[s.length >> 1] : null; };
async function uno(b, [nombre, ruta, preparar, sel], n) {
  const ctx = await b.newContext({ ignoreHTTPSErrors: true, viewport: { width: 412, height: 839 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2.625, locale: 'es-ES' });
  try {
    const p = await ctx.newPage(), s = await ctx.newCDPSession(p);
    if (DEEZER) await ctx.route(/dzcdn\.net/, async r => { await new Promise(ok => setTimeout(ok, DEEZER)); await r.continue().catch(() => {}); });
    await s.send('Network.enable'); await s.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 1.1e6, uploadThroughput: 5e5 }); await s.send('Emulation.setCPUThrottlingRate', { rate: 3 });
    await p.goto(URL_BASE + ruta, { waitUntil: 'commit' });
    await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa') && document.querySelector('#contenido [data-id]'), null, { timeout: 20000 });
    await p.waitForTimeout(1500);
    if (preparar.startsWith('BUSCA')) { await p.click('#abrirBuscar'); await p.fill('#q', preparar.split(':')[1] || ['metallica', 'wilco', 'opeth'][n % 3]); await p.waitForSelector(sel, { timeout: 6000 }).catch(() => {}); }
    else if (preparar) await p.evaluate(`(async N => { ${preparar} })(${n})`);
    await p.waitForSelector(sel, { timeout: 8000 }).catch(() => {}); await p.waitForTimeout(1500);      // lo que se tarda, como poco, en mirar y decidir
    const punto = await p.evaluate(sel => { const e = [...document.querySelectorAll(sel)].filter(x => x.getClientRects().length && !x.disabled)[0]; if (!e) return null; e.scrollIntoView({ block: 'center', inline: 'center' }); return true; }, sel);
    if (!punto) return { falta: true };
    await p.waitForTimeout(700);
    const r = await p.evaluate(sel => { const e = [...document.querySelectorAll(sel)].filter(x => x.getClientRects().length && !x.disabled)[0], q = e.getBoundingClientRect(), x = q.x + Math.min(q.width / 2, 60), y = q.y + Math.min(q.height / 2, 60), a = document.elementFromPoint(x, y);
      window.__antes = location.href; window.__m = null;
      addEventListener('click', () => { const t0 = performance.now(), o = { texto: null, fotos: null }, firma = document.querySelector('#contenido').firstElementChild; window.__m = o;
        const mira = () => { const t = Math.round(performance.now() - t0), f = document.querySelector('#ficha'), caja = f.open ? f : document.querySelector('#contenido');
          const va = (location.href !== window.__antes || document.querySelector('#contenido').firstElementChild !== firma) && caja.getAttribute('aria-busy') !== 'true' && !document.querySelector('#esqueletoLista') && caja.innerText.trim().length > 40;
          if (va) { o.texto ??= t; const im = [...caja.querySelectorAll('img')].filter(i => { const r = i.getBoundingClientRect(); return r.width > 20 && r.top < innerHeight - 70 && r.bottom > 60 && r.left < innerWidth - 10 && r.right > 10; }); o.n = im.length;
            o.tarde ??= im.filter(i => !i.complete && !i.naturalWidth).map(i => { const k = i.srcset ? i.srcset + '|' + i.sizes : i.src, igual = typeof FOTOS === 'undefined' ? null : FOTOS.listas.get(k); return (igual ? igual.complete ? 'preparada' : 'pedida' : [...FOTOS?.listas?.values?.() || []].some(x => x.currentSrc && x.currentSrc === i.currentSrc) ? 'otra medida' : 'SIN PEDIR') + ' ' + (i.currentSrc || i.src).replace(/^https?:..([^/]+).*[/]([^/]+[/][^/]+)$/, '$1 $2') + ' ' + Math.round(i.getBoundingClientRect().width); });
            if (caja.querySelector('.a-foto-espera')) o.n = 0; else if (im.every(i => i.complete || i.naturalWidth)) { o.fotos = t; o.hecho = true; return; } }
          if (t > 8000) { o.hecho = true; return; } requestAnimationFrame(mira); }; requestAnimationFrame(mira); }, { capture: true, once: true });
      return { x, y, encima: a ? a.outerHTML.slice(0, 160) : 'nada', bien: !!a && (e.contains(a) || a.contains(e)) }; }, sel);
    if (!r.bien) return { falta: true, tapado: r.encima };
    await s.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: r.x, y: r.y }] }); await p.waitForTimeout(90); await s.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await p.waitForFunction(() => window.__m?.hecho, null, { timeout: 10000 }); return await p.evaluate(() => window.__m);
  } catch (e) { return { error: e.message.split('\n')[0].slice(0, 90) }; } finally { await ctx.close(); }
}
(async () => {
  const b = await chromium.launch(), cola = CASOS.flatMap(c => Array.from({ length: VECES }, (_, n) => [c, n])), res = Object.fromEntries(CASOS.map(c => [c[0], []]));
  await Promise.all(Array.from({ length: +arg('a_la_vez', 3) }, async () => { for (let x; (x = cola.shift());) res[x[0][0]].push(await uno(b, ...x)); }));
  await b.close(); let mal = 0; const fuera = {};
  for (const [k, l] of Object.entries(res)) {
    const texto = mediana(l.map(x => x.texto)), fotos = mediana(l.map(x => x.fotos)), nada = l.every(x => x.falta || x.error), pasa = !nada && !l.some(x => x.error) && fotos != null && (!TOPE || fotos <= TOPE); if (!pasa) mal++;
    fuera[k] = { texto, fotos, todos: l.map(x => x.fotos ?? (x.error || (x.tapado ? `lo tapa ${x.tapado}` : x.falta ? 'no hay' : 'no llegan'))) };
    console.log(`${pasa ? '  bien ' : '✗ FALLA'} ${k.padEnd(22)} texto ${String(texto ?? '–').padStart(5)} ms · fotos ${String(fotos ?? '–').padStart(5)} ms   (${fuera[k].todos.join(' · ')})`);
  }
  if (process.argv.includes('--explica')) for (const [k, l] of Object.entries(res)) console.log(k, JSON.stringify(l[0].tarde));
  if (arg('json')) fs.writeFileSync(arg('json'), JSON.stringify(fuera)); console.log(mal ? `${mal} no cumplen` : 'Todo bien'); process.exit(mal ? 1 : 0);
})();
