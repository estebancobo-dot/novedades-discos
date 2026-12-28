// Qué funciones de la web ha usado alguien en alguno de los recorridos, y cuáles no ha tocado ninguno.
class Cobertura {
  constructor() { this.funciones = new Map(); this.fuentes = new Map(); }

  // Devuelve cómo apuntar lo usado hasta ahora. Hay que llamarlo también antes de salir de cada página: al irse, el navegador lo olvida (hasta el 28-dic se perdía casi todo)
  async seguir(pagina) {
    const cdp = await pagina.context().newCDPSession(pagina);
    await cdp.send('Profiler.enable');
    await cdp.send('Profiler.startPreciseCoverage', { callCount: false, detailed: false });
    return async () => this.sumar((await cdp.send('Profiler.takePreciseCoverage').catch(() => ({ result: [] }))).result);
  }

  async sumar(ficheros) {
    for (const { url, functions } of ficheros) {
      const fichero = /\/js\/([\w-]+\.js)/.exec(url)?.[1];
      if (!fichero || fichero.includes('tanstack')) continue;
      if (!this.fuentes.has(url)) this.fuentes.set(url, fetch(url).then(r => r.text()));
      const source = await this.fuentes.get(url);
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
