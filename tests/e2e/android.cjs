// La web publicada en un Android de verdad: se abre, se baja deprisa con el dedo grabando la pantalla y se abren un disco y su artista. Mensaje 724: hasta ahora se probaba con un
// navegador de ordenador que imita el tamaño de un móvil. Los huecos se cuentan después en los píxeles del vídeo (android_huecos.py), no en lo que dice la página.
// Al lado, los mismos discos y las mismas fotos en una página sin nada de nuestro código: si los huecos salen en las dos, no los pone el código.
//   node tests/e2e/android.cjs <página> <carpeta de salida>
const { _android } = require('playwright'), { execFileSync, spawn } = require('child_process'), fs = require('fs'), http = require('http'), path = require('path');
const [, , PAGINA, SALIDA = '/tmp/android'] = process.argv, adb = (...a) => execFileSync('adb', a, { encoding: 'utf8' }), espera = ms => new Promise(r => setTimeout(r, ms));
const CASOS = [['web-country', '?familia=country', 'revista'], ['web-fanzine', '?familia=country', 'fanzine'], ['web-portada', '', 'fanzine'], ['sin-codigo', null, '']];
const sencilla = l => `<!doctype html><meta name=viewport content="width=device-width"><style>body{margin:0;font:14px sans-serif}#contenido{display:grid;grid-template-columns:1fr 1fr;gap:16px 12px;padding:16px}img{width:100%;aspect-ratio:1;display:block;background:#ffd400}p{height:56px;margin:6px 0 0;overflow:hidden}</style><div id=contenido>${
  l.map(x => `<div><img loading=lazy decoding=async src="${x.src}"${x.srcset ? ` srcset="${x.srcset}" sizes="46vw"` : ''}><p>${x.t}</p></div>`).join('')}</div>`;
(async () => {
  fs.mkdirSync(SALIDA, { recursive: true }); const [movil] = await _android.devices(); if (!movil) throw new Error('no hay ningún Android'); movil.setDefaultTimeout(60000);
  let pagina = ''; const servidor = http.createServer((q, r) => { r.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); r.end(pagina); }).listen(8123); adb('reverse', 'tcp:8123', 'tcp:8123');
  const c = await movil.launchBrowser(), p = await c.newPage(), cdp = await c.newCDPSession(p), todo = [];
  const t = (type, y, x = 200) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
  const dedo = async (de, a) => { await t('touchStart', de); for (let k = 1; k <= 7; k++) { await t('touchMove', de + (a - de) * k / 7); await espera(12); } await t('touchEnd'); };
  for (const [nombre, ruta, estilo] of CASOS) {
    const url = ruta === null ? 'http://localhost:8123/' : PAGINA + ruta;
    if (estilo) { await p.goto(PAGINA); await p.evaluate(e => localStorage.setItem('nd:estilo', JSON.stringify(e)), estilo); }
    await p.goto(url); await p.waitForSelector('#contenido img'); await espera(5000);
    if (nombre === 'web-country') pagina = sencilla(await p.evaluate(() => DATOS.discos.filter(d => pasa(d) && !esFuturo(d)).sort((a, b) => b.fecha.localeCompare(a.fecha)).map(d => { const x = document.createElement('template'); x.innerHTML = tarjeta(d); const i = x.content.querySelector('img'); return i && { src: i.src, srcset: i.getAttribute('srcset'), t: d.titulo.replace(/[<&]/g, '') }; }).filter(Boolean)));
    // lo que dice la página, para compararlo con el vídeo: fotos a la vista sin llegar y ritmo de dibujo
    await p.evaluate(() => { window.__m = { f: [], v: 0, n: 0, sigue: true }; let a = performance.now(); (function f() { const t = performance.now(); __m.f.push(t - a); a = t; for (const i of document.querySelectorAll('#contenido img')) { const r = i.getBoundingClientRect(); if (r.top > 2 * innerHeight) break; if (r.width < 60 || r.bottom < 60 || r.top > innerHeight - 60 || r.left > innerWidth) continue; __m.n++; if (!(i.complete && i.naturalWidth)) __m.v++; } if (__m.sigue) requestAnimationFrame(f); })(); });
    const graba = spawn('adb', ['shell', 'screenrecord', '--size', '540x1200', '--bit-rate', '8000000', '--time-limit', '60', `/sdcard/${nombre}.mp4`]), fin = new Promise(r => graba.on('exit', r)); await espera(1500);
    for (let i = 0; i < 22; i++) { await dedo(700, 110); await espera(230); } await espera(3000); const abajo = await p.evaluate(() => Math.round(scrollY));
    for (let i = 0; i < 12; i++) { await dedo(150, 740); await espera(230); } await espera(3000);
    adb('shell', 'pkill -INT screenrecord || true'); await fin; await espera(800); adb('pull', `/sdcard/${nombre}.mp4`, path.join(SALIDA, `${nombre}.mp4`));
    const x = await p.evaluate(() => { __m.sigue = false; __m.f.sort((a, b) => a - b); return { sin_llegar_pct: +(100 * __m.v / Math.max(1, __m.n)).toFixed(1), dibujo_ms: Math.round(__m.f[__m.f.length >> 1]), dibujo_peor: Math.round(__m.f[Math.floor(__m.f.length * .99)]), dpr: devicePixelRatio, ancho: innerWidth, elementos: document.querySelectorAll('*').length }; });
    const r = { nombre, bajo_px: abajo, ...x };
    if (estilo) {      // parar y tocar un disco; después, su artista
      const mira = async (tocar, caja) => { const xy = await p.evaluate(tocar); if (!xy) return null; await p.evaluate(caja => { window.__o = []; const t0 = performance.now(); let u = ''; (function f() { const d = document.querySelector(caja), v = d && [...d.querySelectorAll('img')].filter(i => { const r = i.getBoundingClientRect(); return r.width > 60 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth; }), s = !d ? 'nada' : `${Math.round(d.innerText.length / 50) * 50} letras, ${v.filter(i => i.complete && i.naturalWidth).length}/${v.length} fotos`; if (s !== u) { __o.push([Math.round(performance.now() - t0), s]); u = s; } if (performance.now() - t0 < 6000) requestAnimationFrame(f); })(); }, caja); await t('touchStart', xy[1], xy[0]); await espera(50); await t('touchEnd'); await espera(6300); return p.evaluate(() => __o); };
      r.disco = await mira(() => { const e = [...document.querySelectorAll('#contenido .tarjeta[data-id]')].find(x => { const r = x.getBoundingClientRect(); return r.top > 120 && r.top < innerHeight - 200; }), b = e?.getBoundingClientRect(); return b && [b.left + 50, b.top + 50]; }, '#ficha[open]');
      await p.screenshot({ path: path.join(SALIDA, `${nombre}-disco.png`) }).catch(() => 0);
      r.artista = await mira(() => { const e = document.querySelector('#fichaArtista'); if (!e) return null; e.scrollIntoView({ block: 'center' }); const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; }, '#contenido');
      await p.screenshot({ path: path.join(SALIDA, `${nombre}-artista.png`) }).catch(() => 0);
    }
    todo.push(r); console.log(JSON.stringify(r));
  }
  fs.writeFileSync(path.join(SALIDA, 'medidas.json'), JSON.stringify(todo, null, 1)); servidor.close(); await c.close(); await movil.close(); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
