// Prueba de la web PUBLICADA (no la copia local), en un navegador real y en español e inglés.
// Uso: node tests/e2e/vivo.mjs [URL]   (por defecto, la variable URL_WEB)
// La ejecuta la Action justo después de publicar: si algo falla, la ejecución sale en rojo.
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium, devices } = require('playwright');
const { medirEnPagina, borrosas } = require('./fluidez_imagenes.cjs');
const BORROSAS_MAX = 0.25;        // parte de las fotos de la portada: algunos sellos solo publican originales de 250 px (22-dic: 3 de 36)

const B = (process.argv[2] || process.env.URL_WEB || '').replace(/\/?$/, '/');
if (!B.startsWith('http')) { console.log('Falta la dirección de la web (URL_WEB)'); process.exit(2); }
const navegador = await chromium.launch();
let fallos = 0;
const comprobar = (ok, texto) => { console.log(`${ok ? '✓' : '✗'} ${texto}`); if (!ok) fallos++; };
for (const [idioma, locale] of [['es', 'es-ES'], ['en', 'en-US']]) {
  const ctx = await navegador.newContext({ ...devices['iPhone 13'], locale, serviceWorkers: 'block' });
  const p = await ctx.newPage();
  const errores = [];
  p.on('pageerror', e => errores.push(e.message));
  await p.goto(B + '?v=' + Date.now(), { waitUntil: 'networkidle' });
  const portada = await p.evaluate(() => ({ lang: document.documentElement.lang, tarjetas: document.querySelectorAll('.tarjeta').length,
    semana: !!document.querySelector('[data-seccion="semana"]'), datos: document.querySelector('#actualizado')?.textContent || '' }));
  comprobar(portada.lang === idioma && portada.semana && portada.tarjetas >= 12,
    `[${idioma}] portada en su idioma con "Esta semana" y ${portada.tarjetas} tarjetas (${portada.datos})`);
  for (let i = 0; i < 3; i++) { await p.mouse.wheel(0, 600); await p.waitForTimeout(700); }
  const fotos = await p.evaluate(medirEnPagina, '.tarjeta img'), malas = borrosas(fotos);
  comprobar(fotos.length >= 8 && malas.length <= BORROSAS_MAX * fotos.length, `[${idioma}] ${malas.length} fotos borrosas de ${fotos.length}${malas.length ? `: ${malas.slice(0, 3).map(m => `${m.natural} de ${m.necesita} px ${m.src.slice(-30)}`).join(', ')}` : ''}`);
  // la ficha más completa (con reseñas) desde su página propia
  const id = await p.evaluate(async () => { const x = await (await fetch('data/inicio.json', { cache: 'no-cache' })).json();
    return ([...x.discos].sort((a, b) => (b.n_resenas || 0) - (a.n_resenas || 0))[0] || {}).id; });
  await p.goto(B + 'd/' + encodeURIComponent(id) + '.html', { waitUntil: 'networkidle' });
  await p.locator('dialog#ficha[open] .resena-tarjeta').first().waitFor({ timeout: 15000 }).catch(() => {});
  const ficha = await p.evaluate(() => ({ abierta: !!document.querySelector('dialog#ficha[open]'),
    resenas: document.querySelectorAll('.resena-tarjeta').length, palabra: !!document.querySelector('.f-palabra') }));
  comprobar(ficha.abierta && ficha.resenas > 0 && ficha.palabra, `[${idioma}] la página propia de "${id}" abre su ficha (${ficha.resenas} reseñas)`);
  await p.goto(B + '?orden=mejor&v=' + Date.now(), { waitUntil: 'networkidle' });
  const filas = await p.locator('.ranking-disco').count();
  comprobar(filas >= 10, `[${idioma}] "Lo mejor" con su lista numerada (${filas})`);
  comprobar(errores.length === 0, `[${idioma}] sin errores de JavaScript${errores.length ? ': ' + errores.slice(0, 2).join(' | ') : ''}`);
  await ctx.close();
}
await navegador.close();
console.log(fallos ? `${fallos} comprobaciones fallidas en la web publicada` : 'La web publicada funciona');
process.exit(fallos ? 1 : 0);
