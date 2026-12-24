"use strict";
// N9.118 + N9.106-C11: avisos locales (sin cuenta, todo en este navegador) y lista de artistas pegada desde texto.
//  · Aviso «Datos del <fecha>» cuando los datos tienen más de `aviso_datos_dias` días (data/config.yaml → web; llega en datos.aviso_datos_dias; sin el valor no hay aviso).
//  · «N discos nuevos de tus artistas desde tu última visita»: la fecha de datos de la visita anterior se guarda en localStorage (nd:visita).
//  · Importar artistas: un nombre por línea (o separados por comas / punto y coma) → «artistas que sigues».
// Los avisos van en una capa fija (position: fixed): no desplazan el contenido ni suman CLS.
// Script clásico: comparte el ámbito con los demás de site/js/; se carga después de 08-arranque.js, que lo llama cuando ya hay datos.

const AVISOS = { clave: "visita" };

// Fecha de datos de la visita anterior (se conserva durante toda la sesión: recargar no la borra) y se guarda la de esta.
function visitaAnterior() {
  let previa = null;
  try { previa = sessionStorage.getItem("nd:visita_previa"); } catch (e) { /* sin sessionStorage */ }
  if (previa === null) {
    previa = local.get(AVISOS.clave, null);                // fecha de datos de la última visita de otra sesión
    try { sessionStorage.setItem("nd:visita_previa", previa || ""); } catch (e) { /* ok */ }
  } else previa = previa || null;
  try { localStorage.setItem("nd:" + AVISOS.clave, JSON.stringify(FECHA_DATOS)); } catch (e) { /* modo privado */ }   // directo: local.set invalidaría las vistas guardadas
  return previa;
}

// Discos de tus artistas con fecha posterior a la visita anterior y no posterior a los datos de hoy.
function novedadesDeMisArtistas(desde) {
  if (!desde || desde >= HOY || !sigoAlgo()) return [];
  return (DATOS.discos || []).filter(d => d.fecha > desde && d.fecha <= HOY && esMio(d));
}

function capaAvisos() {
  let c = document.getElementById("avisosLocales");
  if (!c) {
    c = document.createElement("div"); c.id = "avisosLocales"; c.className = "avisos-locales";
    c.setAttribute("role", "status"); c.setAttribute("aria-live", "polite");
    document.body.appendChild(c);
  }
  return c;
}
const fechaAvisoLarga = iso => comoFecha(iso).toLocaleDateString(LANG, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

function avisoDatosAntiguos() {
  const n = Number(DATOS.aviso_datos_dias);
  if (!(n > 0) || !FECHA_DATOS) return null;
  const edad = Math.floor((Date.now() - comoFecha(FECHA_DATOS).getTime()) / 864e5);
  return edad > n ? edad : null;
}

function pintarAvisos() {
  const c = capaAvisos(); c.innerHTML = "";
  const hecho = k => { try { return sessionStorage.getItem("nd:aviso_" + k) === "1"; } catch (e) { return false; } };
  const cerrar = (k) => { try { sessionStorage.setItem("nd:aviso_" + k, "1"); } catch (e) { /* ok */ } pintarAvisos(); };
  const fila = (k, html, extra = "") => {
    const p = document.createElement("p"); p.className = "aviso-local aviso-" + k;
    p.innerHTML = `${html}${extra}<button type="button" class="aviso-cerrar" aria-label="${esc(t("aviso.cerrar"))}">×</button>`;
    p.querySelector(".aviso-cerrar").onclick = () => cerrar(k);
    c.appendChild(p); return p;
  };
  if (VERSION_WEB.hay && !hecho("version"))
    fila("version", `<span>${esc(t("version.hay"))}</span>`, ` <button type="button" data-version-nueva>${esc(t("version.actualizar"))}</button>`).querySelector("[data-version-nueva]").onclick = ponerVersionNueva;
  if (AVISO_FALLO.hay && AVISO_FALLO.cerrado !== FALLOS.size) {      // N9.533
    const p = fila("fallo", `<span>${esc(t("aviso.fallo"))}</span>`, ` <button type="button" data-reintentar-carga>${esc(t("estado.reintentar"))}</button>`);
    p.querySelector(".aviso-cerrar").onclick = () => { AVISO_FALLO.cerrado = FALLOS.size; pintarAvisos(); };
  }
  if (!hecho("datos") && avisoDatosAntiguos() !== null)
    fila("datos", `<span>${esc(t("aviso.datos", { fecha: fechaAvisoLarga(FECHA_DATOS) }))}</span>`);
  if (!hecho("nuevos") && AVISOS.nuevos?.length) {
    const p = fila("nuevos", `<span>${esc(t("aviso.nuevos_artistas", { n: AVISOS.nuevos.length, fecha: fechaAvisoLarga(AVISOS.desde) }))}</span>`,
      ` <button type="button" class="aviso-ver">${esc(t("aviso.ver"))}</button>`);
    p.querySelector(".aviso-ver").onclick = () => {
      nuevoPaso();
      Object.assign(estado, { misArtistas: true, desde: AVISOS.desde, hasta: "", orden: "fecha", tandas: 1, destacados: false, q: "", artista: "" });
      cerrar("nuevos"); irSeccion("novedades");
    };
  }
  c.hidden = !c.childElementCount;
}

// ---- importar artistas desde texto pegado
function artistasDeTexto(texto, max = 2000) {
  const vistos = new Set(), out = [];
  for (let l of String(texto || "").split(/[\n\r;,\t]+/)) {
    l = l.replace(/^\s*(?:\d{1,4}[.)]|[-*•·])\s+/, "").replace(/\s+/g, " ").trim();
    if (l.length < 1 || l.length > 120 || vistos.has(norm(l))) continue;
    vistos.add(norm(l)); out.push(l);
    if (out.length >= max) break;
  }
  return out;
}
function importarArtistas(texto) {
  const lista = artistasDeTexto(texto); let nuevos = 0;
  for (const a of lista) if (!sigue(a)) { SIGUIENDO[norm(a)] = a; nuevos++; }
  if (nuevos) { local.set("siguiendo", SIGUIENDO); MIS_ARTISTAS = null; }
  return { leidos: lista.length, nuevos, total: Object.keys(SIGUIENDO).length };
}
function iniciarImportar() {
  const copia = document.querySelector(".mi-copia");
  if (!copia || document.getElementById("importarArtistas")) return;
  const d = document.createElement("details"); d.id = "importarArtistas"; d.className = "mi-importar";
  d.innerHTML = `<summary data-i18n="importar.titulo"></summary>
    <p class="ayuda" data-i18n="importar.ayuda"></p>
    <textarea id="importarTexto" rows="5" maxlength="60000" spellcheck="false" aria-labelledby="importarEtiqueta"></textarea>
    <p><button type="button" id="importarBoton" data-i18n="importar.boton"></button> <span id="importarEstado" role="status"></span></p>`;
  d.querySelector("textarea").setAttribute("aria-label", t("importar.titulo"));
  copia.insertAdjacentElement("afterend", d);
  d.querySelectorAll("[data-i18n]").forEach(e => { e.textContent = t(e.dataset.i18n); });      // (solo este trozo: aplicarTextos() pisaba el título de la pestaña)
  $("#importarBoton").onclick = () => {
    const r = importarArtistas($("#importarTexto").value);
    $("#importarEstado").textContent = r.leidos ? t("importar.hecho", { n: r.nuevos, total: r.total }) : t("importar.vacio");
    if (r.nuevos) { $("#importarTexto").value = ""; novedadesYAvisos(true); actualizar(); }
  };
}
function novedadesYAvisos(recalcular) {
  if (INICIO_PENDIENTE && AVISOS.desde && sigoAlgo()) cargarInicio().then(() => novedadesYAvisos(false));      // N9.570: entrando por Mi música los discos nuevos aún no están
  AVISOS.nuevos = novedadesDeMisArtistas(AVISOS.desde);
  if (recalcular) try { sessionStorage.removeItem("nd:aviso_nuevos"); } catch (e) { /* ok */ }
  pintarAvisos();
}
function iniciarNovedadesArtistas() {
  AVISOS.desde = visitaAnterior();
  iniciarImportar();
  novedadesYAvisos(false);
}
// Si este fichero llega después de los datos, 08-arranque.js ya ha terminado sin él: se empieza aquí
if (DATOS) iniciarNovedadesArtistas();
