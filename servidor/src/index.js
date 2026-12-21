// N9.485: la web pregunta y el servidor contesta solo lo pedido. GET /api/discos con los mismos filtros que `pasa` de site/js/06-busqueda-datos.js:
// q, familia, sub (varios con coma), sello, pais, medio, desde, hasta, nota_min, resenas=1, destacado=1, orden, salto y n. Devuelve {total, discos}.
const ORDEN = {
  fecha: "d.fecha desc, d.n", conocidos: "d.fama desc, d.fecha desc, d.n", mejor: "d.puntos desc, d.fecha desc, d.n", nota: "d.ponderada desc, d.fecha desc, d.n",
  resenas: "d.n_resenas desc, d.nota desc, d.fecha desc, d.n", artista: "d.orden_artista, d.fecha desc, d.n",
};
const norma = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const DIA = /^\d{4}-\d{2}-\d{2}$/;
class Mala extends Error {}

export function consulta(p, maximo = 100) {
  const donde = [], v = [], uno = k => (p.get(k) || "").trim();
  const filtro = (tipo, valores) => { donde.push(`d.n in (select n from filtro where tipo = ? and valor in (${valores.map(() => "?").join()}))`); v.push(tipo, ...valores); };
  const q = uno("q");
  if (q.length > 100) throw new Mala("q");
  // cada palabra, por su principio y en cualquier orden; entre comillas para que nada de lo escrito sea una orden del buscador
  const palabras = norma(q).match(/[\p{L}\p{N}]+/gu) || [];
  if (q && !palabras.length) donde.push("0");
  else if (q) { donde.push("d.n in (select rowid from busca where busca match ?)"); v.push(palabras.slice(0, 10).map(x => `"${x}"*`).join(" ")); }
  if (uno("familia")) filtro("f", [uno("familia")]);
  if (uno("sub")) { const s = uno("sub").split(","); if (s.length > 60) throw new Mala("sub"); filtro("s", s); }
  if (uno("medio")) filtro("m", [uno("medio")]);
  if (uno("sello")) filtro("l", [norma(uno("sello"))]);
  if (uno("pais")) { donde.push("d.pais = ?"); v.push(uno("pais")); }
  for (const [k, op] of [["desde", ">="], ["hasta", "<="]]) if (uno(k)) { if (!DIA.test(uno(k))) throw new Mala(k); donde.push(`d.fecha ${op} ?`); v.push(uno(k)); }
  if (uno("nota_min")) { const x = Number(uno("nota_min")); if (!Number.isFinite(x)) throw new Mala("nota_min"); donde.push("d.nota >= ?"); v.push(x); }
  if (uno("resenas") === "1") donde.push("d.n_resenas > 0");
  if (uno("destacado") === "1") donde.push("d.destacado = 1");
  const orden = uno("orden") || "fecha";
  if (!Object.hasOwn(ORDEN, orden)) throw new Mala("orden");
  const entero = (k, def, max) => { const x = uno(k) === "" ? def : Number(uno(k)); if (!Number.isInteger(x) || x < 0 || x > max) throw new Mala(k); return x; };
  const n = entero("n", 30, maximo), salto = entero("salto", 0, 100000);
  const w = donde.length ? " where " + donde.join(" and ") : "";
  return { total: [`select count(*) as c from discos d${w}`, v], filas: [`select d.tarjeta from discos d${w} order by ${ORDEN[orden]} limit ? offset ?`, [...v, n, salto]] };
}

export default {
  async fetch(pet, env, ctx) {
    const url = new URL(pet.url), origen = pet.headers.get("Origin") || "";
    const cab = { "Content-Type": "application/json; charset=utf-8", "X-Content-Type-Options": "nosniff", Vary: "Origin" };
    if (env.ORIGENES.split(",").includes(origen)) cab["Access-Control-Allow-Origin"] = origen;
    const decir = (cuerpo, estado = 200, extra = {}) => new Response(typeof cuerpo === "string" ? cuerpo : JSON.stringify(cuerpo), { status: estado, headers: { ...cab, "Cache-Control": "no-store", ...extra } });
    if (pet.method !== "GET") return decir({ error: "metodo" }, 405, { Allow: "GET" });
    if (url.pathname !== "/api/discos") return decir({ error: "ruta" }, 404);
    let c;
    try { c = consulta(url.searchParams, Number(env.MAX_DISCOS)); } catch (e) { if (e instanceof Mala) return decir({ error: "parametro", cual: e.message }, 400); throw e; }
    url.searchParams.sort();
    const clave = new Request(url.toString()), guardada = await caches.default.match(clave);
    if (guardada) return decir(await guardada.text(), 200, { "Cache-Control": `public, max-age=${env.CACHE_SEG}`, "X-Cache": "1" });
    try {
      const [t, f] = await env.DB.batch([env.DB.prepare(c.total[0]).bind(...c.total[1]), env.DB.prepare(c.filas[0]).bind(...c.filas[1])]);
      const cuerpo = `{"total":${t.results[0].c},"discos":[${f.results.map(x => x.tarjeta).join()}]}`;       // las tarjetas ya son JSON: no se leen y se vuelven a escribir
      ctx.waitUntil(caches.default.put(clave, new Response(cuerpo, { headers: { "Cache-Control": `public, max-age=${env.CACHE_SEG}` } })));
      return decir(cuerpo, 200, { "Cache-Control": `public, max-age=${env.CACHE_SEG}`, "X-Filas-Leidas": String((t.meta?.rows_read || 0) + (f.meta?.rows_read || 0)) });
    } catch (e) { console.error(e); return decir({ error: "base" }, 503); }        // sin base o sin cuota: la web sigue con sus ficheros
  },
};
