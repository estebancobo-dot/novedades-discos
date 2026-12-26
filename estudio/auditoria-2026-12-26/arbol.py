"""Árbol oficial de MusicBrainz y lectura de un disco con él. Sin alias a mano: nombre o alias de MusicBrainz, escrito igual salvo guiones, espacios y acentos."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/053082893942/scratchpad/aud616/g/scripts')
from base import *
import functools
M=mb(); G=set(M['gen'].values()); P=defaultdict(set); H=defaultdict(set); INF=defaultdict(set)
for t,a,b in M['rel']:
    if t=='subgenre': P[b].add(a); H[a].add(b)
for t,a,b in M['rel']:
    if t=='fusion of' and not any(tt=='subgenre' and bb==a for tt,_,bb in M['rel']): P[a].add(b); H[b].add(a)   # mezcla sin padre: cuelga de los géneros de los que es mezcla
    if t=='influenced by': INF[a].add(b)
V={}
for g in sorted(G): V.setdefault(pega(g),g)
for g,a,l in sorted(M['alias']): V.setdefault(pega(a),g)
V.pop('',None)                       # alias en japonés, árabe…: quedan vacíos al normalizar
def gen(e):
    """etiqueta -> géneros de MusicBrainz (entera; si no, por trozos; se quita «music» del final)"""
    k=pega(e)
    if k in V: return [V[k]]
    if k.endswith('music') and k[:-5] in V: return [V[k[:-5]]]
    r=[]
    for p in TROC.split(e):
        k=pega(p)
        if k in V: r.append(V[k])
        elif k.endswith('music') and k[:-5] in V: r.append(V[k[:-5]])
    return r
@functools.lru_cache(None)
def anc(g):
    s=set(); q=[g]
    while q:
        for p in P[q.pop()]:
            if p not in s: s.add(p); q.append(p)
    return frozenset(s)
@functools.lru_cache(None)
def desc(g):
    s=set(); q=[g]
    while q:
        for h in H[q.pop()]:
            if h not in s: s.add(h); q.append(h)
    return frozenset(s)
W={'fuente':3,'discogs':3,'bandcamp':2,'musicbrainz_top':2,'musicbrainz':1,'descripcion':2,'categoria':1,'wikidata':2,'deezer':2,'theaudiodb':1}
