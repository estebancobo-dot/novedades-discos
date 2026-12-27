// De las opciones de data/recorrer.yaml a la lista de recorridos: todas las parejas y, además, mezclas al azar.
const { make } = require('covertable');

// Generador con semilla: la misma semilla da los mismos recorridos, para poder repetir un fallo
function azar(semilla) {
  let estado = (semilla % 2147483646) + 1;
  return tope => {
    estado = (estado * 48271) % 2147483647;
    return estado % tope;
  };
}

function alAzar(opciones, cuantos, semilla) {
  const elegir = azar(semilla);
  return Array.from({ length: cuantos }, () =>
    Object.fromEntries(Object.entries(opciones).map(([clave, valores]) => [clave, valores[elegir(valores.length)]])));
}

const recorridos = (opciones, { cuantosAzar, semilla }) =>
  [...make(opciones, { salt: semilla }), ...alAzar(opciones, cuantosAzar, semilla)].map((x, i) => ({ ...x, semilla: semilla * 1000 + i }));

// Una línea que se puede copiar para repetir ese recorrido: --uno "pantalla=artista,estilo=vinilo,…"
const aTexto = recorrido => Object.entries(recorrido).map(([clave, valor]) => `${clave}=${valor}`).join(',');
const deTexto = texto => {
  const x = Object.fromEntries(texto.split(',').map(par => par.split('=')));
  return { ...x, semilla: +x.semilla || 1 };
};

module.exports = { azar, recorridos, aTexto, deTexto };
