// La web entera, usada sola como una persona (mensaje 699). Opciones y topes: data/recorrer.yaml.
//   node tests/e2e/recorrer.cjs [carpeta=site | https://…] [--azar n | --solo_azar n] [--semilla n] [--parte 1/3] [--a_la_vez n] [--json fichero]
//        --cobertura fichero: apunta qué funciones de la web se han usado y cuáles no ha tocado ningún recorrido
//   node tests/e2e/recorrer.cjs site --uno "pantalla=artista,estilo=vinilo,…"      repite un recorrido, tal como lo enseña un fallo
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), http = require('http'), path = require('path'), zlib = require('zlib');
const { recorridos, aTexto, deTexto } = require('./recorrer/opciones.cjs');
const { Recorrido } = require('./recorrer/recorrido.cjs');
const { Cobertura } = require('./recorrer/cobertura.cjs');
const { fotosLocales } = require('./fotos_locales.cjs');

const RAIZ = path.join(__dirname, '../..');
const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.avif': 'image/avif',
  '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json',
};
const opcion = (nombre, sino) => { const i = process.argv.indexOf('--' + nombre); return i > 0 ? process.argv[i + 1] : sino; };
const leerYaml = f => JSON.parse(execFileSync('python3', ['-c', 'import json,sys,yaml; print(json.dumps(yaml.safe_load(open(sys.argv[1], encoding="utf-8"))))', f]));

// Como GitHub Pages: comprimido y con diez minutos de caché
function servir(carpeta) {
  const comprimidos = new Map();
  const servidor = http.createServer((pide, responde) => {
    let f = path.join(carpeta, decodeURIComponent(new URL(pide.url, 'http://x').pathname));
    if (f.endsWith('/')) f += 'index.html';
    fs.readFile(f, (error, contenido) => {
      if (error) { responde.writeHead(404); responde.end(); return; }
      if (!comprimidos.has(f)) comprimidos.set(f, zlib.gzipSync(contenido));
      responde.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600', 'content-encoding': 'gzip' });
      responde.end(comprimidos.get(f));
    });
  });
  return new Promise(listo => servidor.listen(0, () => listo({ base: `http://localhost:${servidor.address().port}/`, cerrar: () => servidor.close() })));
}

function resumen(hechos, opciones) {
  const posibles = Object.values(opciones).reduce((n, l) => n * l.length, 1), distintas = new Set(hechos.map(h => Object.keys(opciones).map(k => h.recorrido[k]).join())).size;
  console.log(`\nProbadas ${distintas} mezclas distintas de ${posibles} posibles`);
  const deUnaVez = hechos.flatMap(h => (h.unaVez || []).map(f => `${f.que} (${f.valor}) ${f.detalle}\n    --uno "${aTexto(h.recorrido)}"`));
  if (deUnaVez.length) console.log(`\nPasó una vez y al repetirlo no (no cuenta como fallo): ${deUnaVez.length}\n  ${deUnaVez.join('\n  ')}`);
  const porQue = new Map();
  for (const { recorrido, fallos } of hechos) for (const f of fallos) porQue.set(f.que, [...(porQue.get(f.que) || []), { ...f, recorrido }]);
  for (const [que, l] of [...porQue].sort((a, b) => b[1].length - a[1].length)) {
    const peor = l.reduce((a, b) => (+b.valor > +a.valor ? b : a));
    console.log(`\n✗ ${que}: ${l.length} de ${hechos.length} recorridos · el peor, ${peor.valor} (tope ${peor.tope}) ${peor.detalle}\n    --uno "${aTexto(peor.recorrido)}"`);
  }
  console.log(`\nFotos miradas: ${hechos.reduce((n, h) => n + (h.medidas.fotos || 0), 0)}`);
  const sinDar = hechos.reduce((n, h) => n + (h.medidas.sin_dar || 0), 0);
  if (sinDar) console.log(`Fotos que su sitio no ha dado (rechazadas o con error): ${sinDar}`);
  const pequenas = [...new Set(hechos.flatMap(h => h.medidas.pequenas || []))];
  if (pequenas.length) console.log(`\nFotos de las que solo tenemos una pequeña (no es un fallo de la web; hay que buscarles otra): ${pequenas.length}\n  ${pequenas.join('\n  ')}`);
  for (const nombre of ['disco', 'artista']) {
    const l = hechos.map(h => h.medidas[nombre]).filter(Boolean);
    const de = (campo, parte) => l.map(x => x[campo]).sort((a, b) => a - b)[Math.min(l.length - 1, Math.floor(l.length * parte))];
    if (l.length) console.log(`\n${nombre} (${l.length} veces), lo normal y el peor: sale a los ${de('respuesta', .5)} y ${de('respuesta', 1)} ms · cambios a la vista ${de('cambios', .5)} y ${de('cambios', 1)} · sin su foto ${de('hueco', .5)} y ${de('hueco', 1)} ms`);
  }
}

(async () => {
  const donde = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(RAIZ, 'site');
  const web = /^https?:/.test(donde) ? { base: donde.replace(/\/*$/, '/'), cerrar() {} } : await servir(path.resolve(donde));
  const config = leerYaml(path.join(RAIZ, 'data/recorrer.yaml')), semilla = +opcion('semilla', 1), [parte, partes] = opcion('parte', '1/1').split('/').map(Number);
  const cuantosAzar = +opcion('solo_azar', opcion('azar', 0));
  const mezclas = recorridos(config.opciones, { semilla, cuantosAzar }).slice(opcion('solo_azar') ? -cuantosAzar : 0);
  const todos = opcion('uno') ? [deTexto(opcion('uno'))] : mezclas.filter((_, i) => i % partes === parte - 1);
  console.log(`${todos.length} recorridos (parte ${parte} de ${partes}, semilla ${semilla})`);
  // antes de publicar, las fotos las da esta máquina: el resultado no depende de que conteste un sitio de fuera. Ya publicada, las de verdad
  const fotos = /^https?:/.test(donde) ? null : await fotosLocales({ espera: config.espera_foto_ms });
  const navegador = await chromium.launch(fotos?.navegador), cola = [...todos], hechos = [], cobertura = opcion('cobertura') ? new Cobertura() : null;
  const hacer = recorrido => new Recorrido(navegador, web.base, config, recorrido).correr({ cobertura });
  const trabajar = async () => {
    for (let recorrido; (recorrido = cola.shift());) {
      let r = await hacer(recorrido);
      if (r.fallos.length) {      // un tropiezo de la máquina no se repite: cuenta lo que falla las dos veces, y lo de una sola se enseña aparte
        const otra = await hacer(recorrido), veces = new Set(otra.fallos.map(f => f.que));
        r = { fallos: r.fallos.filter(f => veces.has(f.que)), unaVez: r.fallos.filter(f => !veces.has(f.que)), medidas: r.medidas };
      }
      hechos.push({ recorrido, ...r });
      console.log(`${String(hechos.length).padStart(4)}/${todos.length} ${r.fallos.length ? '✗ ' + r.fallos.map(f => `${f.que} (${f.valor})`).join(' · ') : 'bien'}   ${aTexto(recorrido)}`);
      if (opcion('uno')) console.log(JSON.stringify(r, null, 1));
    }
  };
  await Promise.all(Array.from({ length: +opcion('a_la_vez', 2) }, trabajar));
  await navegador.close(); web.cerrar(); fotos?.cerrar();
  resumen(hechos, config.opciones);
  if (cobertura) {
    const r = cobertura.resumen();
    fs.writeFileSync(opcion('cobertura'), JSON.stringify(r, null, 1));
    console.log(`\nCódigo de la web usado: ${r.usadas} de ${r.total} funciones (${Math.round(100 * r.usadas / r.total)} %)`);
  }
  if (opcion('json')) fs.writeFileSync(opcion('json'), JSON.stringify(hechos, null, 1));
  const mal = hechos.filter(h => h.fallos.length).length;
  console.log(mal ? `\nNO CUMPLE: ${mal} de ${hechos.length} recorridos` : `\nTodo bien: ${hechos.length} recorridos`);
  process.exit(mal ? 1 : 0);
})().catch(x => { console.error(x); process.exit(2); });
