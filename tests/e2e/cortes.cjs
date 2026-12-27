// Qué enseña cada pantalla cuando algo de lo que pide no llega (mensajes 701 y 702). Mira qué ficheros pide de verdad cada una, los corta de uno en uno y compara con la pantalla
// normal: o sale igual, o avisa y «Reintentar» la completa. Ni en blanco, ni cargando para siempre, ni a medias sin decirlo. Con todo lento, acaba igual y nunca dice «no hay discos».
//   node tests/e2e/cortes.cjs [carpeta=site] [--parte 1/3] [--pantalla portada] [--a_la_vez n]
const { chromium } = require('playwright');
const path = require('path');
const { RAIZ, opcion, leerYaml, servir } = require('./recorrer/comun.cjs');
const { GUARDADO, PANTALLAS, leerDatos } = require('./recorrer/recorrido.cjs');
const { azar } = require('./recorrer/opciones.cjs');

const REINTENTAR = '[data-reintentar-carga], [data-reintentar-sellos], [data-reintentar-ficha], [data-reintentar-disco], #reintentar';
const estado = reintentar => {
  const c = document.querySelector('#contenido'), boton = [...document.querySelectorAll(reintentar)].find(e => e.checkVisibility());
  return {
    lista: !!c.children.length && !document.querySelector('.previa, #esqueletoLista, .a-cargando') && c.getAttribute('aria-busy') !== 'true',
    vacia: !c.innerText.trim(), sin_discos: !!c.querySelector('.vacio-caja:not([data-seccion="fallo-carga"])'), avisa: !!boton,
    texto: c.innerText.replace(/\s+/g, ' ').trim(),
  };
};
const diferencia = (a, b) => { let i = 0; while (i < a.length && a[i] === b[i]) i++; return `«…${a.slice(Math.max(0, i - 20), i + 50)}» y sale «…${b.slice(Math.max(0, i - 20), i + 50)}»`; };

// Sale lo mismo que en la normal, o más: sin el fichero corto, la web baja el año entero y enseña de una vez lo que iba detrás de «Ver más»
const MAS = / ?Ver más$/;
const iguales = (e, normal) => {
  const [x, y] = [e?.texto || '', normal.texto];
  return x.startsWith(y.replace(MAS, '')) || MAS.test(x) && y.startsWith(x.replace(MAS, ''));
};

class Cortes {
  constructor(navegador, base, config, nombre, datos) { Object.assign(this, { navegador, base, config, nombre, datos, fallos: [], probados: 0 }); }
  falla(que) { this.fallos.push(que); }

  // Abre la pantalla con una avería y devuelve cómo queda; `hacer` es lo que se quiere mirar antes de cerrarla
  async abrir({ corta, tarda }, hacer) {
    const [width, height, dedo] = this.config.tamanos.movil;
    const contexto = await this.navegador.newContext({ viewport: { width, height }, isMobile: dedo, hasTouch: dedo, locale: 'es-ES', serviceWorkers: 'block' });
    try {
      await contexto.addInitScript(g => { if (window === top) for (const [k, v] of Object.entries(g)) localStorage.setItem('nd:' + k, JSON.stringify(v)); }, GUARDADO[this.nombre]?.(this.datos) || {});
      const pagina = await contexto.newPage(), pedidos = new Set(), errores = [], averia = { corta };
      pagina.on('pageerror', x => errores.push(x.message.slice(0, 160)));
      await pagina.route(() => true, async r => {
        const u = new URL(r.request().url()), f = u.pathname.slice(1);
        if (!u.href.startsWith(this.base)) return r.abort();
        if (/^(data|i18n)\/.*\.json$/.test(f)) { pedidos.add(f); if (tarda) await new Promise(x => setTimeout(x, tarda)); }
        return (f === averia.corta ? r.abort() : r.continue()).catch(() => {});
      });
      await pagina.goto(this.base + PANTALLAS[this.nombre](this.datos), { waitUntil: 'commit' });
      return await hacer(pagina, { pedidos, errores, averia });
    } finally { await contexto.close(); }
  }

  // Espera a que la pantalla cumpla `vale` y a que no cambie en un segundo
  async asentada(pagina, vale, ms) {
    const fin = Date.now() + ms; let antes, igual = 0, e;
    while (Date.now() < fin) {
      e = await pagina.evaluate(estado, REINTENTAR).catch(() => null);
      igual = e && e.texto === antes ? igual + 1 : 0; antes = e?.texto;
      if (e && igual >= 4 && vale(e)) return e;
      await pagina.waitForTimeout(250);
    }
    if (!e) throw new Error(`la página no contesta en ${ms} ms`);
    return e;
  }

  async correr() {
    const { espera_ms: espera, tarda_ms: tarda } = this.config.cortes;
    const normal = await this.abrir({}, async (p, { pedidos, errores }) => { const e = await this.asentada(p, x => x.lista, espera); return { ...e, pedidos: [...pedidos], errores }; });
    if (!normal.lista || normal.errores.length) { this.falla(`sin averías no sale bien: ${normal.errores[0] || 'no termina'}`); return this; }
    for (const corta of normal.pedidos) {
      this.probados++;
      await this.abrir({ corta }, async (p, { errores, averia }) => {
        const e = await this.asentada(p, x => x.avisa || x.lista, espera);
        if (errores.length) this.falla(`sin ${corta}: error de la página: ${errores[0]}`);
        if (iguales(e, normal)) return;
        if (!e.avisa) { this.falla(`sin ${corta}: ${e.vacia ? 'en blanco' : !e.lista ? 'se queda cargando' : 'le falta algo'} y no avisa: tenía que salir ${diferencia(normal.texto, e.texto)}`); return; }
        averia.corta = null;
        await p.evaluate(s => [...document.querySelectorAll(s)].find(x => x.checkVisibility()).click(), REINTENTAR);
        const luego = await this.asentada(p, x => x.lista && iguales(x, normal), espera);
        if (!iguales(luego, normal)) this.falla(`sin ${corta}: «Reintentar» no la completa: tenía que salir ${diferencia(normal.texto, luego.texto)}`);
      }).catch(x => this.falla(`sin ${corta}: no termina: ${x.message.split('\n')[0]}`));
    }
    await this.abrir({ tarda }, async (p, { errores }) => {
      this.probados++; let miente = false; const fin = Date.now() + tarda * 5 + espera; let e;
      do { e = await p.evaluate(estado, REINTENTAR).catch(() => null); miente ||= !!e?.sin_discos && !normal.sin_discos; await p.waitForTimeout(100); } while (Date.now() < fin && !iguales(e, normal));
      if (miente) this.falla('con todo lento dice que no hay discos antes de tenerlos');
      if (!iguales(e, normal)) this.falla(`con todo lento no acaba igual: tenía que salir ${diferencia(normal.texto, e?.texto || '')}`);
      if (errores.length) this.falla(`con todo lento: error de la página: ${errores[0]}`);
    });
    return this;
  }
}

(async () => {
  const web = await servir(path.resolve(process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(RAIZ, 'site')));
  const config = leerYaml(path.join(RAIZ, 'data/recorrer.yaml')), [parte, partes] = opcion('parte', '1/1').split('/').map(Number), datos = await leerDatos(web.base, azar(1));
  const nombres = opcion('pantalla') ? opcion('pantalla').split(',') : [...config.opciones.pantalla, 'mi_musica'].filter((_, i) => i % partes === parte - 1);
  const navegador = await chromium.launch(), cola = [...nombres], hechas = [];
  await Promise.all(Array.from({ length: +opcion('a_la_vez', 3) }, async () => {
    for (let n; (n = cola.shift());) {
      const c = await new Cortes(navegador, web.base, config, n, datos).correr(); hechas.push(c);
      console.log(`${c.fallos.length ? '✗' : 'bien'}  ${n.padEnd(14)} ${c.probados} averías${c.fallos.map(f => '\n      ' + f).join('')}`);
    }
  }));
  await navegador.close(); web.cerrar();
  const fallos = hechas.flatMap(h => h.fallos);
  console.log(`\nProbadas ${hechas.reduce((a, h) => a + h.probados, 0)} averías en ${hechas.length} pantallas. ${fallos.length ? `NO CUMPLE: ${fallos.length} fallos` : 'Todo bien'}`);
  process.exit(fallos.length ? 1 : 0);
})().catch(x => { console.error(x); process.exit(2); });
