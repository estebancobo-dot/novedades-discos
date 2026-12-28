// Inventario automático (mensajes 699 a 704): en cada pantalla apunta todo lo que se puede tocar, lo toca y comprueba que responde, que no se rompe nada y que se puede volver.
// Entra también en lo que se abre al tocar (filtros, disco, ajustes…). Al final dice «probado X de Y» y enseña lo que no ha tocado nadie.
//   node tests/e2e/inventario.cjs [carpeta=site | https://…] [--parte 1/3] [--pantalla portada] [--semilla n] [--a_la_vez n] [--json fichero] [--cobertura fichero]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const { RAIZ, opcion, leerYaml, servir } = require('./recorrer/comun.cjs');
const { GUARDADO, PANTALLAS, LISTA_LISTA, leerDatos } = require('./recorrer/recorrido.cjs');
const { azar } = require('./recorrer/opciones.cjs');
const { Cobertura } = require('./recorrer/cobertura.cjs');
const { fotosLocales } = require('./fotos_locales.cjs');
const tocables = require('./recorrer/tocables.cjs');

class Pantalla {
  constructor(navegador, base, config, nombre, semilla) {
    const [pantalla, tamano = 'movil'] = nombre.split('@');      // «portada@ordenador»
    Object.assign(this, { navegador, base, config, nombre, pantalla, tamano, semilla, vistas: new Map(), fallos: [], errores: [] });
  }

  async preparar() {
    const [width, height, dedo] = this.config.tamanos[this.tamano];
    this.contexto = await this.navegador.newContext({ viewport: { width, height }, isMobile: dedo, hasTouch: dedo, locale: 'es-ES' });
    const datos = await leerDatos(this.base, azar(this.semilla));
    await this.contexto.addInitScript(guardado => {
      if (window !== top) return;
      try {
        localStorage.clear(); sessionStorage.clear();
        for (const [clave, valor] of Object.entries(guardado)) localStorage.setItem('nd:' + clave, JSON.stringify(valor));
      } catch { /* sin permiso */ }
    }, GUARDADO[this.pantalla]?.(datos) || {});
    await this.contexto.addInitScript(tocables);
    this.pagina = await this.contexto.newPage();
    this.pagina.on('pageerror', x => this.errores.push(x.message.slice(0, 160)));
    this.direccion = this.base + PANTALLAS[this.pantalla](datos);
  }

  // La pantalla recién abierta y, dentro de ella, los toques que llevan hasta donde está lo que se prueba
  async llegar(camino) {
    await this.apuntarCodigo?.();
    await this.pagina.goto('about:blank');
    await this.pagina.goto(this.direccion, { waitUntil: 'commit' });
    await this.pagina.waitForFunction(LISTA_LISTA, null, { timeout: 20000 });
    await this.pagina.waitForTimeout(this.config.inventario.reposo_ms);
    for (const c of camino) { await this.tocar(c); await this.pagina.waitForTimeout(this.config.inventario.reposo_ms); }
  }

  async tocar(clase) {
    const sitio = await this.pagina.evaluate(([c, n]) => __buscar(c, n), [clase, this.semilla]);
    if (!sitio) return { falta: true };
    if (sitio.tapado) return sitio;
    if (sitio.tipo === 'select') sitio.unica = !await this.pagina.evaluate(n => { const s = __tocado, otras = [...s.options].filter(o => !o.disabled && o.value !== s.value); if (!otras.length) return false; s.value = otras[n % otras.length].value; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); return true; }, this.semilla);
    else if (sitio.tipo === 'date') await this.pagina.evaluate(() => { __tocado.value = '2026-03-01'; __tocado.dispatchEvent(new Event('change', { bubbles: true })); });
    else if (['text', 'search'].includes(sitio.tipo)) { await this.pagina.mouse.click(sitio.x, sitio.y); await this.pagina.keyboard.type('ro', { delay: 30 }); }
    else await (this.tamano === 'movil' ? this.pagina.touchscreen.tap(sitio.x, sitio.y) : this.pagina.mouse.click(sitio.x, sitio.y));
    return sitio;
  }

  falla(clase, camino, que) { this.fallos.push({ pantalla: this.nombre, clase, camino, que }); }

  async probar({ clase, camino }) {
    const { respuesta_ms: tope } = this.config.topes, p = this.pagina;
    await this.llegar(camino);
    const antes = await p.evaluate(() => [__huella(), __estado()]); this.errores.length = 0;
    const sitio = await this.tocar(clase);
    if (sitio.falta) return null;
    if (sitio.tapado === 'nada') return p.evaluate(() => __tocables());      // se ha ido al acercarse: «Ver más», que añade solo lo siguiente
    if (sitio.tapado) { this.falla(clase, camino, `tapado por ${sitio.tapado}`); return null; }
    const t0 = Date.now(), cambia = await p.waitForFunction(h => __huella() !== h, antes[0], { timeout: tope + 1300, polling: 50 }).catch(() => null), ms = Date.now() - t0;
    if (!cambia && !sitio.elegido && !sitio.unica) this.falla(clase, camino, 'se toca y no pasa nada');
    if (cambia && ms > tope) this.falla(clase, camino, `tarda ${ms} ms en responder`);
    await p.waitForFunction(() => { const e = __estado(); return !e.vacia && !e.cargando; }, null, { timeout: 10000 }).catch(() => this.falla(clase, camino, 'la pantalla se queda vacía o cargando 10 s'));
    await p.waitForTimeout(this.config.inventario.reposo_ms);
    const luego = await p.evaluate(() => __estado()), nuevos = await p.evaluate(() => __tocables());
    if (luego.ancho > this.config.topes.fuera_px) this.falla(clase, camino, `se sale ${luego.ancho} px por un lado`);
    if (luego.paso > antes[1].paso) {
      await p.goBack();
      const vuelve = await p.waitForFunction(([u, c]) => { const e = __estado(); return e.url === u && e.capa === c && !e.vacia; }, [antes[1].url, antes[1].capa], { timeout: 5000 }).catch(() => null);
      if (!vuelve) this.falla(clase, camino, `«atrás» no vuelve: ${JSON.stringify(await p.evaluate(() => __estado())).slice(0, 160)}`);
    }
    const sinDatos = await p.evaluate(() => typeof FALLOS === 'undefined' ? '' : [...FALLOS].join(', '));
    if (sinDatos) this.falla(clase, camino, `la web da por fallidos estos datos: ${sinDatos}`);
    for (const x of new Set(this.errores)) this.falla(clase, camino, `error de la página: ${x}`);
    // sigue en la misma pantalla con algo más abierto: lo que haya dentro también se prueba
    return luego.url.split('?')[1] === antes[1].url.split('?')[1] || luego.capa !== 'pagina' ? nuevos : null;
  }

  apuntar(lista, camino, cola) {
    for (const x of lista) {
      const ya = this.vistas.get(x.clase);
      if (!ya) this.vistas.set(x.clase, { probado: false, texto: x.texto, fuera: x.fuera });
      const y = this.vistas.get(x.clase);
      if (x.mal) this.falla(x.clase, camino, `lleva a una dirección rara: ${x.mal}`);
      if (!x.visibles || y.probado || camino.length > this.config.inventario.hondo) continue;
      y.probado = true; y.texto ||= x.texto;
      if (!x.fuera) cola.push({ clase: x.clase, camino });      // a las webs de fuera no se entra: se mira que la dirección valga
    }
  }

  async correr(cobertura) {
    await this.preparar();
    this.apuntarCodigo = await cobertura?.seguir(this.pagina);
    const cola = []; await this.llegar([]); this.apuntar(await this.pagina.evaluate(() => __tocables()), [], cola);
    for (let x; (x = cola.shift());) {
      const nuevos = await this.probar(x).catch(e => { this.falla(x.clase, x.camino, `no termina: ${e.message.split('\n')[0].slice(0, 160)}`); return null; });
      if (nuevos) this.apuntar(nuevos, [...x.camino, x.clase], cola);
    }
    await this.apuntarCodigo?.();
    await this.contexto.close();
    return this;
  }
}

(async () => {
  const donde = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(RAIZ, 'site'), fuera = /^https?:/.test(donde);
  const web = fuera ? { base: donde.replace(/\/*$/, '/'), cerrar() {} } : await servir(path.resolve(donde));
  const config = leerYaml(path.join(RAIZ, 'data/recorrer.yaml')), [parte, partes] = opcion('parte', '1/1').split('/').map(Number), semilla = +opcion('semilla', 1);
  const nombres = opcion('pantalla') ? opcion('pantalla').split(',') : [...config.opciones.pantalla, ...config.inventario.tambien].filter((_, i) => i % partes === parte - 1);
  const fotos = fuera ? null : await fotosLocales({ espera: config.espera_foto_ms }), navegador = await chromium.launch(fotos?.navegador), cola = [...nombres], hechas = [];
  const cobertura = opcion('cobertura') ? new Cobertura() : null;
  await Promise.all(Array.from({ length: +opcion('a_la_vez', 3) }, async () => {
    for (let n; (n = cola.shift());) {
      const t0 = Date.now(), r = await new Pantalla(navegador, web.base, config, n, semilla).correr(cobertura), v = [...r.vistas.values()];
      hechas.push(r); console.log(`${r.fallos.length ? '✗' : 'bien'}  ${n.padEnd(14)} ${v.filter(x => x.probado).length} de ${v.length} · ${Math.round((Date.now() - t0) / 1000)} s`); for (const f of r.fallos) console.log(`      ${f.clase} · ${f.que}`);
    }
  }));
  await navegador.close(); web.cerrar(); fotos?.cerrar();
  const fallos = hechas.flatMap(h => h.fallos), porQue = new Map(), todo = new Map();
  for (const f of fallos) { const k = `${f.clase} · ${f.que}`; porQue.set(k, [...(porQue.get(k) || []), f]); }
  for (const [k, l] of [...porQue].sort((a, b) => b[1].length - a[1].length)) console.log(`\n✗ ${k}\n    en ${[...new Set(l.map(f => f.pantalla))].join(', ')}${l[0].camino.length ? ' · tras tocar ' + l[0].camino.join(' → ') : ''}`);
  for (const h of hechas) for (const [c, x] of h.vistas) todo.set(c, todo.get(c) || x.probado);
  const n = f => hechas.reduce((a, h) => a + [...h.vistas.values()].filter(f).length, 0), sin = [...todo].filter(([, p]) => !p).map(([c]) => c).sort();
  console.log(`\nProbado ${n(x => x.probado)} de ${n(() => true)} (cada cosa que se toca, en cada pantalla). Clases distintas: ${todo.size - sin.length} de ${todo.size}`);
  if (sin.length) console.log(`Sin tocar en ninguna pantalla: ${sin.length}\n  ${sin.join('\n  ')}`);
  if (cobertura) { const r = cobertura.resumen(); fs.writeFileSync(opcion('cobertura'), JSON.stringify(r, null, 1)); console.log(`\nCódigo de la web usado: ${r.usadas} de ${r.total} funciones (${Math.round(100 * r.usadas / r.total)} %)`); }
  if (opcion('json')) fs.writeFileSync(opcion('json'), JSON.stringify({ sin, fallos }, null, 1));
  console.log(fallos.length ? `\nNO CUMPLE: ${fallos.length} fallos` : '\nTodo bien');
  process.exit(fallos.length ? 1 : 0);
})().catch(x => { console.error(x); process.exit(2); });
