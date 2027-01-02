// Un recorrido: abrir una pantalla, bajar, subir, abrir un disco, ir a su artista y volver. Devuelve lo que no cumple.
const sonda = require('./sonda.cjs');
const { azar } = require('./opciones.cjs');

const e = encodeURIComponent;
const masDe = (discos, campo) => {
  const cuenta = new Map();
  for (const x of discos.flatMap(campo)) if (x) cuenta.set(x, (cuenta.get(x) || 0) + 1);
  return [...cuenta].sort((a, b) => b[1] - a[1])[0]?.[0] || '';
};

// Dirección de cada pantalla, con géneros, países y sellos de los datos que tenga la web
const PANTALLAS = {
  portada: () => '', todas: () => '?desde=', familia: d => '?familia=' + d.familia, genero: d => '?sub=' + d.genero, dos_generos: d => '?sub=' + d.generos.join(','),
  mejor: d => '?orden=mejor&anio=' + d.anio, mejor_mes: d => `?orden=mejor&anio=${d.anio}&periodo=mes`,
  listas: d => `?orden=mejor&periodo=listas&anio=${d.anio}`, una_lista: d => `?orden=mejor&periodo=listas&anio=${d.anio}&lista=suma`,
  proximos: () => '?orden=calendario', esperados: () => '?orden=calendario&prox=esperados', explorar: () => '?generos=1', sellos: () => '?generos=sellos',
  sello: d => '?sello=' + e(d.sello), buscar: () => '?q=love', por_nota: () => '?orden=nota', por_artista: () => '?orden=artista', pais: d => '?pais=' + d.pais,
  medio: d => '?medio=' + e(d.medio), nota_minima: () => '?nmin=8', con_criticas: () => '?resenas=1',
  mi_musica: () => '?milista=1', mi_musica_vacia: () => '?milista=1',
  un_anio: d => `?desde=${d.anio}-01-01&hasta=${d.anio}-12-31`, semana: d => `?desde=${d.semana}&hasta=${d.hoy}`, artista: d => '?artista=' + e(d.artista),
};

// Lo que ya tendría guardado en su móvil quien abre la pantalla: discos en los tres estados, artistas y sellos
const GUARDADO = {
  mi_musica: d => ({
    milista: Object.fromEntries(d.suyos.map((x, i) => [x.id, { a: x.artista, t: x.titulo, f: x.fecha, guardado: d.hoy, e: { [['luego', 'fav', 'escuchado'][i % 3]]: 1 } }])),
    siguiendo: Object.fromEntries(d.suyos.map(x => [x.artista.toLowerCase(), x.artista])), sellos: { [d.sello.toLowerCase()]: d.sello },
  }),
};

async function leerDatos(base, elegir) {
  const leer = async f => (await fetch(base + 'data/' + f)).json();
  const [inicio, general] = await Promise.all([leer('inicio.json'), leer('base.json')]);
  const uno = l => l[elegir(l.length)], hoy = new Date().toISOString().slice(0, 10), generos = Object.keys(general.caras || {});
  const conFicha = inicio.discos.filter(d => d.portada && d.n_resenas);
  return {
    hoy, semana: new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10), anio: 2025, familia: uno(Object.keys(general.familias)),
    genero: uno(generos), generos: [uno(generos), uno(generos)], sello: masDe(inicio.discos, d => d.sello), pais: masDe(inicio.discos, d => d.pais),
    medio: general.medios?.[0]?.id || '', artista: uno(conFicha).artista,
    suyos: conFicha.filter(d => /^[a-z ]+$/i.test(d.artista)).slice(0, 9),
  };
}

const LISTA_LISTA = `typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa, #esqueletoLista')
  && document.querySelector('#contenido').getAttribute('aria-busy') !== 'true' && document.querySelector('#contenido').children.length > 0`;

class Recorrido {
  constructor(navegador, base, config, opciones) {
    Object.assign(this, { navegador, base, config, opciones, fallos: [], medidas: {}, elegir: azar(opciones.semilla) });
  }

  falla(que, valor, tope, detalle = '') { this.fallos.push({ que, valor, tope, detalle }); }
  espera(ms) { return this.pagina.waitForTimeout(ms); }
  mira() { return this.espera(this.config.ritmos[this.opciones.ritmo]); }

  async preparar() {
    const { opciones: o, config } = this, [width, height, dedo] = config.tamanos[o.tamano];
    this.dedo = dedo;
    this.contexto = await this.navegador.newContext({
      viewport: { width, height }, deviceScaleFactor: dedo ? 2 : 1, isMobile: dedo, hasTouch: dedo, colorScheme: o.tema, locale: o.idioma === 'es' ? 'es-ES' : 'en-GB',
    });
    await this.contexto.addInitScript(guardado => {
      if (window !== top) return;
      for (const [clave, valor] of Object.entries(guardado)) if (!localStorage.getItem('nd:' + clave)) localStorage.setItem('nd:' + clave, JSON.stringify(valor));
    }, { vista: o.vista, estilo: o.estilo });
    await this.contexto.addInitScript(sonda);
    this.pagina = await this.contexto.newPage();
    this.pagina.on('requestfailed', x => { if (x.resourceType() === 'image' && !/ABORTED/.test(x.failure()?.errorText || '')) this.medidas.sin_dar = (this.medidas.sin_dar || 0) + 1; });
    this.pagina.on('pageerror', x => this.falla('error de la página', x.message.slice(0, 160), 0));
    const c = await this.contexto.newCDPSession(this.pagina), red = config.redes[o.red];
    await c.send('Network.enable');
    await c.send('Network.emulateNetworkConditions', { offline: false, latency: red.latencia, downloadThroughput: red.bajada, uploadThroughput: red.bajada / 4 });
    await c.send('Emulation.setCPUThrottlingRate', { rate: config.procesador_lento });
  }

  // Toca `sel` y mira cómo sale `lugar` durante segundo y medio
  async abrir(nombre, lugar, listo, tocar) {
    await this.pagina.evaluate(([l, x]) => __mirar(l, x), [lugar, listo]);
    await tocar();
    const salio = await this.pagina.waitForFunction(listo, null, { timeout: 10000 }).catch(() => null);
    if (!salio) return this.falla(`${nombre}: no se abre`, 'en 10 s', 0);
    await this.espera(1500);
    this.juzgar(nombre, await this.pagina.evaluate(() => __visto()));
  }

  juzgar(nombre, r) {
    const t = this.config.topes, diferencia = c => { const a = new Set(c.de.split('|')), n = c.a.split('|').filter(x => !a.has(x)); return `${c.t} ms: ${n.slice(0, 3).join(' · ').slice(0, 110)}`; };
    this.medidas[nombre] = { respuesta: r.respuesta, cambios: r.cambios.length, hueco: r.hueco, movimiento: r.movimiento, detalle: r.cambios.map(diferencia) };
    if (r.cambios.length > t.cambios) this.falla(`${nombre}: entra a trozos`, r.cambios.length, t.cambios, r.cambios.map(diferencia).join(' // '));
    if (r.hueco > t.hueco_foto_ms) this.falla(`${nombre}: sin su foto`, r.hueco, t.hueco_foto_ms, `la foto se ve a los ${r.conFoto ?? 'más de 1500'} ms`);
    if (r.respuesta > t.respuesta_ms) this.falla(`${nombre}: tarda en salir`, r.respuesta, t.respuesta_ms);
    if (r.movimiento > t.movimiento) this.falla(`${nombre}: se mueve solo`, r.movimiento, t.movimiento);
  }

  async mover(px) {
    const [ancho, alto] = this.config.tamanos[this.opciones.tamano];
    await this.pagina.mouse.move(ancho / 2, alto / 2);
    for (let i = 0; i < 6; i++) { await this.pagina.mouse.wheel(0, px / 6); await this.espera(40); }
    await this.espera(350);
  }

  // Las fotos que se ven, un segundo después de pararse
  async fotos(nombre) {
    await this.espera(650);
    const { vistas, malas, pequenas } = await this.pagina.evaluate(() => __fotos());
    this.medidas.fotos = (this.medidas.fotos || 0) + vistas;
    this.medidas.pequenas = [...(this.medidas.pequenas || []), ...pequenas];
    for (const tipo of new Set(malas.map(([que]) => que.replace(/ \(.*/, '')))) {
      const suyas = malas.filter(([que]) => que.startsWith(tipo));
      this.falla(`${nombre}: una foto ${tipo}`, suyas.length, this.config.topes.fotos_malas, `${suyas[0].join(' ')}`);
    }
  }

  async bajarYSubir(nombre, tope) {
    await this.fotos(nombre);
    await this.mover(1800);
    const { bajado, tapa, fuera } = await this.pagina.evaluate(() => ({ bajado: scrollY, tapa: __tapa(), fuera: __seSale() }));
    if (fuera > this.config.topes.fuera_px) this.falla(`${nombre}: se sale por un lado`, fuera, this.config.topes.fuera_px);
    await this.fotos(nombre);
    if (bajado < 600) return;      // una pantalla corta: no hay nada que tapar
    if (this.dedo && tapa > tope) this.falla(`${nombre}: algo fijo tapa la parte de arriba al bajar`, tapa, tope);
    await this.mover(-300);
    const sube = await this.pagina.evaluate(() => __tapa());
    if (this.dedo && sube < 40) this.falla(`${nombre}: al subir no vuelve la cabecera`, sube, 40);
  }

  async bajarDisco() {
    if (!this.dedo) return;      // en el ordenador el disco es una ventana y la barra va a un lado
    await this.mover(900);
    const { bajado, tapa } = await this.pagina.evaluate(() => ({ bajado: document.querySelector('#ficha').scrollTop, tapa: __tapa() }));
    const tope = this.config.topes.tapa_pagina_px;
    if (bajado > 300 && tapa > tope) this.falla('disco: algo fijo tapa la parte de arriba al bajar', tapa, tope);
    await this.mover(-1200);
  }

  // Un disco de los que se ven, tocado donde lo tocaría un dedo
  async unDisco() {
    const n = this.elegir(50);
    return this.pagina.evaluate(n => {
      const l = [...document.querySelectorAll('#contenido [data-id]')].flatMap(x => {
        const r = x.getBoundingClientRect(), p = [r.left + Math.min(r.width / 2, 80), r.top + Math.min(r.height / 2, 80)];
        const encima = r.width > 20 && r.top > 100 && p[1] < innerHeight - 90 && document.elementFromPoint(...p);
        return encima && x.contains(encima) ? [{ id: x.dataset.id, p }] : [];
      });
      return l[n % (l.length || 1)] || null;
    }, n);
  }
  toca([x, y]) { return this.dedo ? this.pagina.touchscreen.tap(x, y) : this.pagina.mouse.click(x, y); }

  async volver(nombre, antes) {
    await this.pagina.goBack();
    await this.espera(700);
    const ahora = await this.pagina.evaluate(() => __sitio());
    if (antes.donde !== ahora.donde) this.falla(`${nombre}: «atrás» lleva a otra pantalla`, ahora.donde, antes.donde);
    else if (antes.id !== ahora.id || Math.abs(antes.alto - ahora.alto) > this.config.topes.vuelta_px) {
      this.falla(`${nombre}: «atrás» no deja el mismo sitio`, `${ahora.id} a ${ahora.alto}`, `${antes.id} a ${antes.alto}`);
    }
  }

  async hacer(datos) {
    const { opciones: o, pagina: p, config } = this, direccion = this.base + PANTALLAS[o.pantalla](datos), esArtista = o.pantalla === 'artista';
    await p.goto(direccion, { waitUntil: 'commit' });
    await p.waitForFunction(LISTA_LISTA, null, { timeout: 20000 });
    if (o.visita === 'segunda') {
      await this.espera(2500);
      await this.apuntarCodigo?.();
      await p.goto(direccion, { waitUntil: 'commit' });
      await p.waitForFunction(LISTA_LISTA, null, { timeout: 20000 });
    }
    await this.mira();
    await this.bajarYSubir(esArtista ? 'artista' : 'lista', esArtista ? config.topes.tapa_pagina_px : config.topes.tapa_lista_px);
    const disco = await this.unDisco();
    if (!disco) return;      // una pantalla sin discos sueltos (géneros, sellos): lo suyo ya está mirado
    await this.mira();
    const sitio = await p.evaluate(() => __sitio());
    const fichaLista = `document.querySelector('#ficha[open]')?.dataset.id === ${JSON.stringify(disco.id)}`;
    await this.abrir('disco', 'disco', fichaLista, () => this.toca(disco.p));
    await this.fotos('disco');
    await this.bajarDisco();
    const boton = p.locator('#fichaArtista');
    if (await boton.isVisible().catch(() => false)) {
      if (o.ritmo === 'pausado') await this.mira();
      await this.abrir('artista', 'artista', `document.querySelector('.artista-cab') && !document.querySelector('#ficha[open]')`, () => this.dedo ? boton.tap() : boton.click());
      await this.bajarYSubir('artista', config.topes.tapa_pagina_px);
      // desde un disco de su propia página, su nombre devuelve a ella: ya se ha vuelto
      if (await p.evaluate(s => __sitio().donde === s, sitio.donde)) return;
      await p.goBack();
      await this.espera(700);
      if (!await p.evaluate(fichaLista)) this.falla('artista: «atrás» no vuelve al disco', 'otra cosa', disco.id);
    }
    await this.volver('disco', sitio);
  }

  // El 2-ene un recorrido se quedó colgado y se llevó los 15 minutos de su máquina sin decir cuál: con tope, falla y enseña en qué paso iba
  conTope(que, ms, paso) {
    let reloj;
    return Promise.race([que, new Promise((_, mal) => { reloj = setTimeout(() => mal(new Error(`colgado ${ms / 1000} s ${paso()}`)), ms); })]).finally(() => clearTimeout(reloj));
  }

  async correr({ cobertura = null } = {}) {
    try {
      await this.preparar();
      this.apuntarCodigo = await cobertura?.seguir(this.pagina);
      const haciendo = this.hacer(await leerDatos(this.base, this.elegir)); haciendo.catch(() => {});      // si se cuelga y luego falla al cerrarle la página, ya está contado
      await this.conTope(haciendo, this.config.recorrido_max_ms, () => `después de: ${Object.keys(this.medidas).join(', ') || 'abrir la pantalla'}`);
    } catch (x) { this.falla('el recorrido no termina', x.message.split('\n')[0].slice(0, 200), 0); }
    const sinDatos = await this.conTope(Promise.resolve(this.pagina?.evaluate(() => typeof FALLOS === 'undefined' ? [] : [...FALLOS])), 5000, () => 'al leer los fallos').catch(() => []) || [];
    if (sinDatos.length) this.falla(`la web da por fallidos estos datos: ${sinDatos.join(', ')}`, sinDatos.length, 0);
    await this.conTope(Promise.resolve(this.apuntarCodigo?.()), 10000, () => 'al apuntar el código').catch(() => 0);
    await this.contexto?.close();
    return { fallos: this.fallos, medidas: this.medidas };
  }
}

module.exports = { GUARDADO, Recorrido, PANTALLAS, LISTA_LISTA, leerDatos };
