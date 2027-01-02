// Cuánto cuesta cada pieza con la que se puede abrir una ficha, medida sobre la web actual de verdad (su portada entera debajo), con el procesador frenado.
// No es la web nueva: sirve para elegir con qué se hace. Cada pieza se abre y se cierra varias veces y se da la mediana, desde el toque hasta que el navegador ha pintado.
//   NODE_PATH=$(npm root -g) node web2/fichas/piezas.cjs [carpeta=site] [--cpu 4] [--veces 7] [--disco bon-iver-sable-fable]
const { chromium } = require('playwright');
const { opcion, servir } = require('../../tests/e2e/recorrer/comun.cjs');
const { fotosLocales } = require('../../tests/e2e/fotos_locales.cjs');
const CPU = +opcion('cpu', 4), VECES = +opcion('veces', 7), DISCO = opcion('disco', 'bon-iver-sable-fable');

(async () => {
  const web = await servir(process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : 'site'), fotos = await fotosLocales({ espera: 20 });
  const b = await chromium.launch(fotos.navegador);
  try {
    const c = await b.newContext({ viewport: { width: 412, height: 923 }, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, locale: 'es-ES', serviceWorkers: 'block' }), p = await c.newPage();
    await p.goto(web.base); await p.waitForFunction(() => document.querySelectorAll('#contenido [data-id]').length > 8 && !document.querySelector('.previa'));
    for (let i = 0; i < 4; i++) { await p.mouse.wheel(0, 1500); await p.waitForTimeout(500); }      // la portada, con sus filas ya puestas
    await p.waitForTimeout(1500);
    // la ficha de la web actual, entera, para tener el mismo contenido en todas las piezas
    await p.evaluate(id => abrirFicha(id), DISCO); await p.waitForSelector('#ficha[open] .f-cuerpo:not([aria-busy])'); await p.waitForTimeout(1200);
    const html = await p.evaluate(() => document.querySelector('#ficha').innerHTML);
    await p.goBack(); await p.waitForFunction(() => !document.querySelector('#ficha[open]')); await p.waitForTimeout(800);
    const QUITAR = +opcion('quitar', 0);      // qué parte de la lista se quita antes, para ver cuánto pesa lo que queda debajo (0 a 1)
    if (QUITAR) await p.evaluate(q => { const l = [...document.querySelectorAll('#contenido [data-id]')]; l.slice(Math.round(l.length * (1 - q))).forEach(e => e.remove()); }, QUITAR);
    const REPETIR = +opcion('repetir', 0);      // y cuántas veces se repite, para una lista larga
    if (REPETIR) await p.evaluate(n => { const c = document.querySelector('#contenido'), x = [...c.children]; for (let i = 0; i < n; i++) c.append(...x.map(e => e.cloneNode(true))); }, REPETIR);
    await (await c.newCDPSession(p)).send('Emulation.setCPUThrottlingRate', { rate: CPU });
    const r = await p.evaluate(async ({ html, VECES }) => {
      const pintado = () => new Promise(r => requestAnimationFrame(() => { const m = new MessageChannel(); m.port1.onmessage = r; m.port2.postMessage(0); }));
      const pausa = ms => new Promise(r => setTimeout(r, ms));
      const resto = () => [...document.body.children].filter(e => !e.matches('.prueba, script, dialog'));
      const estilo = document.createElement('style');
      estilo.textContent = `.prueba { position: fixed; inset: 0; margin: 0; border: 0; padding: 0; width: 100vw; height: 100dvh; max-width: none; max-height: none; overflow-y: auto; background: var(--fondo); color: var(--tinta); z-index: 90 }
        .prueba:is(section):not(.ve) { display: none } .prueba.lista.lista { display: block; visibility: hidden; } .prueba.lista.lista.ve { visibility: visible } .p-oculta { visibility: hidden !important } .p-guardada { content-visibility: hidden }`;
      document.head.append(estilo);
      const nueva = (t, h) => { const e = document.createElement(t); e.className = 'prueba'; if (h) e.innerHTML = h; document.body.append(e); return e; };
      // otro disco en la misma plantilla: cambian los textos, no los nodos
      const rellena = e => e.querySelectorAll('h1, .f-datos dd, .f-cuerpo p, .f-cuerpo li').forEach(x => { const t = [...x.childNodes].find(y => y.nodeType === 3 && y.data.trim()); if (t) t.data = t.data.slice(0, -1) + (rellena.k = (rellena.k || 0) + 1) % 10; });
      const debajo = f => resto().forEach(f), soltar = e => { e.classList.remove('ve'); debajo(x => { x.inert = false; x.classList.remove('p-oculta', 'p-guardada'); }); };
      const PIEZAS = {
        'dialog modal vacío': () => { const e = nueva('dialog'); return [() => e.showModal(), () => e.close(), e]; },
        'dialog modal, ya escrito': () => { const e = nueva('dialog', html); return [() => e.showModal(), () => e.close(), e]; },
        'dialog modal y escribirlo entero': () => { const e = nueva('dialog'); return [() => { e.innerHTML = html; e.showModal(); }, () => e.close(), e]; },
        'dialog NO modal (show), ya escrito': () => { const e = nueva('dialog', html); return [() => e.show(), () => e.close(), e]; },
        'sección encima, escribiéndola entera': () => { const e = nueva('section'); return [() => { e.innerHTML = html; e.classList.add('ve'); }, () => soltar(e), e]; },
        'sección encima, ya escrita pero sin colocar (display)': () => { const e = nueva('section', html); return [() => e.classList.add('ve'), () => soltar(e), e]; },
        'plantilla fija ya colocada: cambiar textos y enseñarla': () => { const e = nueva('section', html); e.classList.add('lista'); return [() => { rellena(e); e.classList.add('ve');  }, () => soltar(e), e]; },
        '  y la lista inerte (inert), a la vez': () => { const e = nueva('section', html); e.classList.add('lista'); return [() => { rellena(e); e.classList.add('ve'); debajo(x => { x.inert = true; }); }, () => soltar(e), e]; },
        '  y la lista inerte (inert), tras pintarla': () => { const e = nueva('section', html); e.classList.add('lista'); return [() => { rellena(e); e.classList.add('ve'); pintado().then(() => debajo(x => { x.inert = true; })); }, () => soltar(e), e]; },
        '  y la lista con visibility:hidden, tras pintarla': () => { const e = nueva('section', html); e.classList.add('lista'); return [() => { rellena(e); e.classList.add('ve'); pintado().then(() => debajo(x => { x.classList.add('p-oculta'); })); }, () => soltar(e), e]; },
        '  y la lista con content-visibility:hidden, tras pintarla': () => { const e = nueva('section', html); e.classList.add('lista'); return [() => { rellena(e); e.classList.add('ve'); pintado().then(() => debajo(x => { x.style.containIntrinsicSize = `${x.offsetWidth}px ${x.offsetHeight}px`; x.classList.add('p-guardada'); })); }, () => soltar(e), e]; },
      };
      const sale = {};
      for (let v = 0; v < VECES; v++) for (const [k, hacer] of Object.entries(PIEZAS)) {
        const [abre, cierra, e] = hacer(); await pausa(250); await pintado();
        let t = performance.now(); abre(); const js = performance.now() - t; await pintado(); const todo = performance.now() - t; let peor = 0, u = performance.now(); const fin = u + 250; while (u < fin) { await new Promise(requestAnimationFrame); const n = performance.now(); peor = Math.max(peor, n - u); u = n; }
        t = performance.now(); cierra(); await pintado(); const cerrar = performance.now() - t; e.remove(); (sale[k] ||= []).push([js, todo, peor, cerrar]);
      }
      const med = l => l.sort((a, b) => a - b)[l.length >> 1];
      return { nodos: document.querySelectorAll('*').length, letras: html.length, piezas: Object.fromEntries(Object.entries(sale).map(([k, l]) => [k, [0, 1, 2, 3].map(i => Math.round(med(l.map(x => x[i]))))])) };
    }, { html, VECES });
    console.log(`procesador ${CPU} veces más lento · ${r.nodos} elementos en la página · ficha de ${r.letras} letras de HTML · mediana de ${VECES}`);
    console.log('ms: código · hasta pintado · peor fotograma después · cerrar y pintar'); for (const [k, v] of Object.entries(r.piezas)) console.log(v.map(x => String(x).padStart(5)).join(''), ' ', k);
  } finally { await b.close(); fotos.cerrar(); web.cerrar(); }
})().catch(e => { console.error(e); process.exit(1); });
