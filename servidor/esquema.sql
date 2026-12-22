-- N9.485: base de datos de la web (Cloudflare D1 = SQLite). La escribe scraper/servidor.py; la lee servidor/src/index.js.
-- Cada índice cuenta como una fila escrita más (100.000 al día en el plan gratuito): solo están los que usa alguna consulta.
create table if not exists discos(n integer primary key, id text not null unique, fecha text not null, sello text, pais text, nota real, ponderada real,
  puntos real, fama integer, n_resenas integer, destacado integer, orden_artista text, huella text not null, tarjeta text not null) strict;
create index if not exists discos_fecha on discos(fecha);
-- tipo: f = familia, s = subgénero, m = medio que lo reseñó, l = sello
create table if not exists filtro(tipo text not null, valor text not null, n integer not null, primary key(tipo, valor, n)) strict, without rowid;
create virtual table if not exists busca using fts5(texto, content='', contentless_delete=1, tokenize='unicode61 remove_diacritics 2', prefix='2 3', detail=none);
