// Suma lo que ha usado cada máquina del código de la web y no deja publicar si baja del mínimo (`codigo_usado_min_pct` en data/recorrer.yaml).
//   node tests/e2e/recorrer/juntar.cjs <carpeta con los cobertura_web.json de cada máquina> <cuántos tiene que haber>
const fs = require('fs'), path = require('path');
const { RAIZ, leerYaml } = require('./comun.cjs');
const { Cobertura } = require('./cobertura.cjs');

const [, , carpeta, cuantos] = process.argv, minimo = leerYaml(path.join(RAIZ, 'data/recorrer.yaml')).codigo_usado_min_pct;
const ficheros = fs.readdirSync(carpeta, { recursive: true }).filter(f => path.basename(f) === 'cobertura_web.json'), suma = new Cobertura();
for (const f of ficheros) suma.unir(JSON.parse(fs.readFileSync(path.join(carpeta, f), 'utf8')).funciones);
const r = suma.resumen(), pct = r.total ? Math.floor(1000 * r.usadas / r.total) / 10 : 0;
console.log(`Código de la web usado por las pruebas que la usan como una persona: ${r.usadas} de ${r.total} funciones (${pct} %; mínimo ${minimo} %), entre ${ficheros.length} máquinas`);
if (r.sinUsar.length) console.log(`\nSin usar en ninguna:\n  ${r.sinUsar.join('\n  ')}`);
if (ficheros.length < +cuantos) { console.log(`\nNO CUMPLE: han llegado ${ficheros.length} de ${cuantos}`); process.exit(1); }
if (pct < minimo) { console.log('\nNO CUMPLE: se prueba menos código que antes'); process.exit(1); }
