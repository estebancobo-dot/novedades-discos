// Qué funciones de la web ha usado alguien en alguno de los recorridos, y cuáles no ha tocado ninguno.
class Cobertura {
  constructor() { this.funciones = new Map(); }

  sumar(ficheros) {
    for (const { url, source, functions } of ficheros) {
      const fichero = /\/js\/([\w-]+\.js)/.exec(url)?.[1];
      if (!fichero || fichero.includes('tanstack')) continue;
      for (const { functionName, ranges: [entera] } of functions) {
        if (!functionName) continue;      // las sueltas («x => …») se ven dentro de la que las llama
        const clave = `${fichero}:${source.slice(0, entera.startOffset).split('\n').length} ${functionName}`;
        this.funciones.set(clave, this.funciones.get(clave) || entera.count > 0);
      }
    }
  }

  // Lo de otras máquinas: basta con que una la haya usado
  unir(funciones) { for (const [clave, usada] of Object.entries(funciones)) this.funciones.set(clave, this.funciones.get(clave) || usada); }

  resumen() {
    const todas = [...this.funciones], sinUsar = todas.filter(([, usada]) => !usada).map(([clave]) => clave).sort();
    return { total: todas.length, usadas: todas.length - sinUsar.length, sinUsar, funciones: Object.fromEntries(todas) };
  }
}

module.exports = { Cobertura };
