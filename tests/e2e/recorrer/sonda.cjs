// Se ejecuta DENTRO de la página: apunta, fotograma a fotograma, lo que ve la persona.
module.exports = function sonda() {
  if (window !== top) return;
  const JUNTOS_MS = 60;            // dos cambios más seguidos que esto se ven como uno
  const BORDE = 24;                // lo que asoma menos de esto no se nota
  const NO_CUENTAN = '.secciones, .avisos-locales, .f-nav, [role=status], #panel, .mas, .cab';

  let movimiento = 0;
  new PerformanceObserver(lista => {
    for (const e of lista.getEntries()) if (!e.hadRecentInput) movimiento += e.value;
  }).observe({ type: 'layout-shift', buffered: true });

  const seVe = (rect, alto = innerHeight, ancho = innerWidth) =>
    rect.width > 2 && rect.height > 2 && rect.top < alto - BORDE && rect.bottom > BORDE && rect.left < ancho - BORDE && rect.right > BORDE;
  const opacidad = (nodo, hasta) => {
    let total = 1;
    for (let e = nodo; e && e !== hasta; e = e.parentElement) total *= +getComputedStyle(e).opacity;
    return total;
  };
  const pintada = img => img.complete && img.naturalWidth > 0;

  const LUGARES = {
    pantalla: () => document.querySelector('#contenido'),
    disco: () => document.querySelector('#ficha[open]'),
    artista: () => document.querySelector('.artista-cab') && document.querySelector('#contenido'),
  };
  // La foto principal de lo que se abre: con una de sus capas ya pintada, la foto se ve
  const FOTO = { disco: '.f-portada', artista: '.a-foto, .a-foto-espera, .artista-cab img' };

  // Lo que hay a la vista: cada texto con su sitio y cada marco de foto con si tiene foto o no
  function loQueSeVe(caja) {
    const partes = [];
    const textos = document.createTreeWalker(caja, NodeFilter.SHOW_TEXT);
    const rango = document.createRange();
    for (let t; (t = textos.nextNode());) {
      if (!t.data.trim() || t.parentElement.closest(NO_CUENTAN)) continue;
      rango.selectNodeContents(t);
      const r = rango.getBoundingClientRect();
      if (seVe(r)) partes.push(`${t.data.trim()}@${Math.round(r.top / 4)},${Math.round(r.left / 4)}`);
    }
    return partes.join('|');
  }

  function fotoPrincipal(lugar, caja) {
    const marco = FOTO[lugar] && caja.querySelector(FOTO[lugar]);
    if (!marco || !seVe(marco.getBoundingClientRect())) return null;
    if (marco.matches('.sin') || marco.querySelector('.vacia:not(.tono)')) return null;       // un disco del que no hay foto en ninguna fuente
    const fotos = marco.matches('img') ? [marco] : [...marco.querySelectorAll('img')];
    return fotos.some(i => pintada(i) && opacidad(i, marco.parentElement) > .5);
  }

  let mirando = null;
  // Empieza a mirar `lugar`. `listo` dice (dentro de la página) si ya se está allí
  window.__mirar = (lugar, listo) => {
    const estoy = new Function(`return (${listo})`), inicio = performance.now(), movidoAntes = movimiento;
    const apuntes = { respuesta: null, cambios: [], hueco: 0, conFoto: null, movimiento: 0 };
    let antes = null, fotogramaAntes = inicio;
    mirando = apuntes;
    requestAnimationFrame(function mira(ahora) {
      if (mirando !== apuntes) return;
      const caja = LUGARES[lugar](), t = Math.round(performance.now() - inicio);
      if (caja && estoy()) {
        const visto = loQueSeVe(caja), foto = fotoPrincipal(lugar, caja);
        if (apuntes.respuesta === null && visto) apuntes.respuesta = t;
        if (antes !== null && visto !== antes) {
          const ultimo = apuntes.cambios.at(-1);
          if (!ultimo || t - ultimo.t > JUNTOS_MS) apuntes.cambios.push({ t, de: antes, a: visto });
          else Object.assign(ultimo, { t, a: visto });
        }
        antes = visto;
        if (foto === false) apuntes.hueco += Math.round(ahora - fotogramaAntes);
        if (foto) apuntes.conFoto ??= t;
      }
      fotogramaAntes = ahora;
      apuntes.movimiento = +(movimiento - movidoAntes).toFixed(4);
      requestAnimationFrame(mira);
    });
  };
  window.__visto = () => { const r = mirando; mirando = null; return r; };

  // Lo que tapa la parte de arriba con la página ya bajada, en px
  window.__tapa = () => {
    let abajo = 0;
    for (const e of (document.querySelector('#ficha[open]') || document.body).querySelectorAll('*')) {
      if (!/^(fixed|sticky)$/.test(getComputedStyle(e).position)) continue;
      const r = e.getBoundingClientRect();
      if (r.height && r.width > innerWidth / 2 && r.top <= abajo + 1 && r.bottom < innerHeight / 2) abajo = Math.max(abajo, Math.round(r.bottom));
    }
    return abajo;
  };
  // Los puntos que de verdad tiene una foto: con `srcset`, naturalWidth dice lo que ocupa
  const puntos = async cual => {
    const real = new Image();
    real.src = cual;
    await real.decode().catch(() => {});
    return real.naturalWidth;
  };
  // Todas las fotos a la vista: la que no ha llegado, la que da error y la que se ve borrosa (tiene menos de la mitad de los puntos que ocupa en la pantalla y había otra mayor).
  // Si la mayor que tenemos ya es pequeña, no es un fallo de la web: va en `pequenas`, para buscarle otra
  window.__fotos = async () => {
    const caja = document.querySelector('#ficha[open]') || document.querySelector('#contenido'), malas = [], pequenas = [];
    const vistas = [...caja.querySelectorAll('img')].filter(i => seVe(i.getBoundingClientRect()) && i.clientWidth >= 40 && opacidad(i, caja) > .5);
    await Promise.all(vistas.map(async i => {
      const cual = i.currentSrc || i.src;
      if (!i.complete) {      // ¿tarde o nunca? No es lo mismo un servidor lento que una foto que nadie pide
        const desde = performance.now(), pedida = performance.getEntriesByName(cual).length || i.loading !== 'lazy' ? '' : ', sin pedir';
        while (!i.complete && performance.now() - desde < 8000) await new Promise(r => setTimeout(r, 50));
        return malas.push([`no ha llegado (${i.complete ? `${Math.round(performance.now() - desde)} ms más tarde` : 'ni en 8 s'}${pedida})`, cual]);
      }
      if (!i.naturalWidth) return malas.push(['da error', cual]);
      if (cual.endsWith('.svg') || i.closest('.f-portada, .con-grande')?.querySelector('img.grande.lista')) return null;      // debajo hay una nítida
      const tiene = await puntos(cual);
      if (!tiene || tiene / (i.clientWidth * Math.min(devicePixelRatio, 2)) >= .5) return null;
      const otras = i.srcset.split(',').map(x => x.trim().split(/\s+/)).filter(([u]) => u).sort((a, b) => parseInt(b[1]) - parseInt(a[1]));
      const mayor = otras.length ? await puntos(new URL(otras[0][0], location.href).href) : tiene;
      return mayor > tiene ? malas.push([`borrosa (${tiene} px en ${i.clientWidth}; hay otra de ${mayor})`, cual]) : pequenas.push(`${tiene} px en ${i.clientWidth}: ${cual}`);
    }));
    return { vistas: vistas.length, malas, pequenas };
  };
  window.__seSale = () => Math.max(0, document.documentElement.scrollWidth - innerWidth);
  // El primer disco a la vista y a qué altura está: para comprobar que «atrás» deja lo mismo
  window.__sitio = () => {
    const l = [...document.querySelectorAll('#contenido [data-id]')].map(e => [e.dataset.id, e.getBoundingClientRect()]);
    const [id, r] = l.find(([, x]) => x.width && x.top > 100) || [];
    return { donde: location.search, id, alto: r ? Math.round(r.top) : 0 };
  };
};
