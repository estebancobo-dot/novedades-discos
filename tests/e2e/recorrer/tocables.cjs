// Se ejecuta DENTRO de la página: qué se puede tocar en lo que está abierto, y una huella de lo que ve la persona para saber si algo ha respondido.
module.exports = function tocables() {
  if (window !== top) return;
  const SE_TOCAN = 'button, a[href], select, input, summary, [role=button], .amplificable';
  const ESTADOS = ['aria-pressed', 'aria-expanded', 'aria-checked', 'aria-current', 'aria-selected', 'open', 'hidden'];

  // Lo que está delante: una ventana abierta, el panel de filtros o la página
  const delante = () => [...document.querySelectorAll('#ficha[open], dialog[open]')].pop() || document.querySelector('#panel:not([hidden])') || document.body;
  const seVe = e => getComputedStyle(e).pointerEvents !== 'none' && e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 1 && !e.closest('[inert]');

  // Qué clase de cosa es: su id o, si no tiene, sus data-*, su clase y dónde está. Dos discos de una lista son la misma clase
  function clase(e) {
    if (e.id) return `${e.localName}#${e.id}`;
    if (e.localName === 'summary') return `summary ${e.parentElement.id || e.parentElement.dataset.linea || e.parentElement.className || e.innerText.trim().slice(0, 25)}`;
    const datos = [...e.attributes].map(a => a.name).filter(n => n.startsWith('data-') && !/^data-(i18n|nota|portada|n$|enlace)/.test(n)).sort().map(n => `[${n}]`).join('');
    const sitio = e.parentElement.closest('[id]:not(#contenido):not(#ficha):not(#panel)');
    return `${sitio ? '#' + sitio.id + ' ' : ''}${e.localName}${datos}${!datos && e.classList[0] ? '.' + e.classList[0] : ''}`;
  }

  const fuera = e => e.localName === 'a' && (e.target === '_blank' || new URL(e.href, location.href).origin !== location.origin);
  window.__tocables = () => {
    const vistos = new Map(), caja = delante();
    for (const e of document.querySelectorAll(SE_TOCAN)) {
      const c = clase(e), x = vistos.get(c) || { clase: c, texto: '', visibles: 0, fuera: true, mal: '' };
      if (caja.contains(e) && seVe(e) && !e.disabled) { x.visibles++; x.texto ||= (e.innerText || e.getAttribute('aria-label') || e.name || '').trim().replace(/\s+/g, ' ').slice(0, 30); }
      x.fuera &&= fuera(e);
      if (fuera(e) && (!/^[a-z][a-z.+-]*:./.test(e.href) || /^javascript:|undefined|null|NaN|\[object/.test(e.href))) x.mal = e.href.slice(0, 80);
      vistos.set(c, x);
    }
    return [...vistos.values()];
  };

  // El número `n` de esa clase, a la vista; con lo que hay encima si algo lo tapa
  window.__buscar = async (c, n) => {
    const caja = delante(), todos = [...caja.querySelectorAll(SE_TOCAN)].filter(e => clase(e) === c && seVe(e) && !e.disabled), e = todos[n % todos.length];
    if (!e) return null;
    e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
    await new Promise(r => setTimeout(r, 120));
    if (e.getBoundingClientRect().bottom < 0) { e.focus(); await new Promise(r => setTimeout(r, 300)); }      // el que solo sale con el teclado («Saltar al contenido»)
    const r = [...e.getClientRects()].find(x => x.width > 1) || e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, encima = document.elementFromPoint(x, y);
    window.__tocado = e;
    const elegido = e.matches('[aria-pressed=true], [aria-current]:not([aria-current=false]), [aria-selected=true], .on, .activo, .activa');
    return { x, y, elegido, tipo: e.localName === 'select' ? 'select' : e.localName === 'input' ? e.type : 'boton',
      tapado: encima && (e.contains(encima) || encima.contains(e) || encima.closest('label')?.control === e) ? '' : encima?.outerHTML.slice(0, 140) || 'nada' };
  };

  let avisos = 0;
  for (const [objeto, metodo] of [[navigator, 'share'], [navigator.clipboard || {}, 'writeText'], [window, 'print'], [HTMLMediaElement.prototype, 'play']]) {
    try { Object.defineProperty(objeto, metodo, { configurable: true, value: () => { avisos++; return Promise.resolve(); } }); } catch { /* este navegador no lo tiene */ }
  }
  window.open = () => { avisos++; return null; };
  document.addEventListener('click', e => { const a = e.target.closest?.('a[href]'); if (a && (fuera(a) || a.download)) { avisos++; e.preventDefault(); } }, true);

  window.__huella = () => {
    const caja = delante();
    return JSON.stringify([location.href, document.documentElement.className, [...document.documentElement.attributes].map(a => a.value).join(), caja.id, Math.round(scrollY / 20), Math.round(caja.scrollTop / 20), avisos,
      document.querySelectorAll('#ficha[open], dialog[open]').length, caja.innerText.length, caja.innerText.slice(0, 1500), document.activeElement?.id, [...document.querySelectorAll('[role=status], .toast')].map(x => x.innerText).join(),
      [...caja.querySelectorAll('button, summary, details, select, input')].slice(0, 400).map(e => ESTADOS.map(a => e.getAttribute(a) ?? '').join('') + (e.checked || '') + (e.localName === 'select' ? e.value : '')).join('|'),
      [...caja.querySelectorAll('[style]')].slice(0, 60).map(e => e.scrollLeft).join()]);
  };
  window.__estado = () => ({ vacia: !document.querySelector('#contenido')?.children.length || !delante().innerText.trim(), cargando: document.querySelector('#contenido')?.getAttribute('aria-busy') === 'true', url: location.href, paso: history.length,
    capa: delante().id || 'pagina', ancho: document.documentElement.scrollWidth - innerWidth });
};
