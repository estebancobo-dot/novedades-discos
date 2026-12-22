// N9.485: el servidor de consultas contesta lo mismo que la web con todos los discos en el navegador.
// Uso: node tests/e2e/servidor.mjs <web> <servidor>   (p. ej. http://localhost:8080/ http://localhost:8787)
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [WEB, API] = process.argv.slice(2);
const b = await chromium.launch(), p = await (await b.newContext({ serviceWorkers: 'block' })).newPage();
await p.goto(WEB); await p.waitForFunction(() => typeof DATOS !== 'undefined' && DATOS && !document.querySelector('.previa'), null, { timeout: 30000 });
await p.evaluate(() => cargarCompleto());
// consultas: las de siempre, las difíciles y una muestra de los propios datos
const casos = await p.evaluate(() => {
  const paso = Math.max(1, Math.floor(DATOS.discos.length / 40)), muestra = DATOS.discos.filter((d, i) => i % paso === 0);
  const sub = Object.entries(DATOS.discos.flatMap(d => d.subgeneros).reduce((o, s) => (o[s] = (o[s] || 0) + 1, o), {})).sort((a, b) => b[1] - a[1]).map(x => x[0]);
  const q = ['wilco', 'live', 'the cure', 'price margo', 'land', 'björk', 'motley crue', 'ac/dc', "guns n' roses", '¿?', 'a', '69', 'or', 'not near', 'zzzzqq', 'røry', ...muestra.map(d => d.artista), ...muestra.slice(0, 15).map(d => d.titulo)];
  // (buscar solo unas comillas no se compara: la web da los títulos con comillas y el servidor nada, a propósito)
  return [{}, ...q.map(q => ({ q })), ...sub.slice(0, 15).map(s => ({ sub: s })), { sub: sub.slice(0, 3).join() }, ...Object.keys(DATOS.familias).map(familia => ({ familia })), ...DATOS.medios.slice(0, 5).map(m => ({ medio: m.id })),
    ...muestra.filter(d => d.sello).slice(0, 10).map(d => ({ sello: d.sello })), { pais: 'US' }, { nota_min: '8' }, { resenas: '1' }, { destacado: '1' }, { desde: '2026-01-01', hasta: '2026-03-31' },
    { q: 'live', familia: 'metal', desde: '2025-01-01' }, { sub: sub[0], pais: 'GB', resenas: '1' }];
});
const enWeb = c => p.evaluate(c => {
  Object.assign(estado, sinFiltros(), { desde: c.desde || '2000-01-01', hasta: c.hasta || '', milista: false, orden: 'fecha', q: c.q || '', familia: c.familia || 'todas', subs: new Set(c.sub ? c.sub.split(',') : []),
    medio: c.medio || '', sello: c.sello || '', pais: c.pais || '', notaMin: Number(c.nota_min || 0), conResenas: !!c.resenas, destacados: !!c.destacado });
  return DATOS.discos.filter(d => pasa(d)).map(d => d.id).sort();
}, c);
const pedir = async o => { const r = await fetch(API + '/api/discos?' + new URLSearchParams(o)); return { estado: r.status, filas: Number(r.headers.get('x-filas-leidas') || 0), texto: await r.text() }; };
let mal = 0; const ms = [], kb = [], filas = [];
// la web se consulta de una en una (su estado es único); el servidor, varias a la vez. Se comparan todos los discos hasta 500 y, si hay más, el total y los 500 primeros
const deWeb = []; for (const c of casos) deWeb.push(await enWeb(c));
async function comparar(c, web) {
  const ids = [], r0 = await pedir({ ...c, n: 100 }); let total = 'error ' + r0.estado;
  if (r0.estado === 200) { const j = JSON.parse(r0.texto); total = j.total; ids.push(...j.discos.map(d => d.id)); }
  for (const r of await Promise.all([100, 200, 300, 400].filter(s => s < total).map(salto => pedir({ ...c, n: 100, salto })))) ids.push(...(r.estado === 200 ? JSON.parse(r.texto).discos.map(d => d.id) : []));
  const enW = new Set(web), igual = total === web.length && new Set(ids).size === Math.min(500, web.length) && ids.every(i => enW.has(i));
  if (!igual) { mal++; const s = new Set(ids), w = new Set(web); console.log('✗', JSON.stringify(c), 'web', web.length, 'servidor', total, 'faltan', web.filter(i => !s.has(i)).slice(0, 3), 'sobran', ids.filter(i => !w.has(i)).slice(0, 3)); }
}
for (let i = 0; i < casos.length; i += 6) await Promise.all(casos.slice(i, i + 6).map((c, k) => comparar(c, deWeb[i + k])));
for (const c of casos) { const t = performance.now(), r = await pedir({ ...c, orden: 'conocidos', n: 30 }); ms.push(performance.now() - t); kb.push(r.texto.length / 1024); filas.push(r.filas); }
const malas = await Promise.all([{ orden: 'x; drop table discos' }, { n: '1e9' }, { desde: 'ayer' }, { salto: '-1' }, { q: 'x'.repeat(200) }].map(pedir));
if (malas.some(r => r.estado !== 400)) { mal++; console.log('✗ parámetros malos', malas.map(r => r.estado)); }
const pct = (v, q) => [...v].sort((a, b) => a - b)[Math.floor(q * (v.length - 1))].toFixed(1);
console.log(`${casos.length} consultas, ${mal} distintas · servidor sin red: mediana ${pct(ms, .5)} ms, p95 ${pct(ms, .95)} ms · 30 discos sin comprimir ${pct(kb, .5)} KB · filas leídas: mediana ${pct(filas, .5)}, máx ${pct(filas, 1)}`);
await b.close(); process.exit(mal ? 1 : 0);
