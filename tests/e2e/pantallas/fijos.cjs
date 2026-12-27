// Datos quietos para comparar capturas (N9.602): un trozo pequeño de los de verdad, siempre el mismo. Rehacer: node tests/e2e/pantallas/fijos.cjs
// (y después las capturas: npx playwright test -c tests/e2e/pantallas aspecto --update-snapshots, y mirarlas antes de subir).
const fs = require('fs'), path = require('path'), leer = f => JSON.parse(fs.readFileSync(path.join(__dirname, '../../../site/data', f), 'utf8'));
const inicio = leer('inicio.json'), hoy = inicio.actualizado, conFoto = inicio.discos.filter(d => d.portada);
const antes = conFoto.filter(d => d.fecha <= hoy).sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, 24), despues = conFoto.filter(d => d.fecha > hoy).sort((a, b) => a.fecha.localeCompare(b.fecha)).slice(0, 24);
fs.writeFileSync(path.join(__dirname, 'fijos.json'), JSON.stringify({ hoy, 'inicio.json': { ...inicio, discos: [...antes, ...despues], radar_discos: [] }, ...Object.fromEntries(Object.keys(inicio.anios).map(a => [`genero/f-rock-${a}.json`, []])), 'inicio_resto.json': { esquema: inicio.esquema, discos: [] }, 'base.json': leer('base.json'),
  'top/2025-todas.json': leer('top/2025-todas.json').slice(0, 24), 'artistas/turnstile.json': leer('artistas/turnstile.json'), 'd/turnstile-never-enough.json': leer('d/turnstile-never-enough.json') }) + '\n');
