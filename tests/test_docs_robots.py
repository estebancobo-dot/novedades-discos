"""N9.106-A7: ninguna ficha dice que AOTY/Metacritic/AllMusic/RYM «bloquean a los robots» sin decir por qué (Cloudflare o `robots.txt`)."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
WEBS = re.compile(r"\b(aoty|album of the year|metacritic|allmusic|rym)\b", re.I)
VAGO = re.compile(r"bloque\w+ (?:a(?:l| los)? )?(?:robots?|navegadores? automáticos?)", re.I)


# web.md y requisitos.md corregidos el 20-dic: dicen «desafío anti-bots de Cloudflare (403)», no `robots.txt`.
DOCS_CORREGIDOS = ["arquitectura.md", "fuentes-y-generos.md", "web.md", "requisitos.md"]


def test_no_se_atribuye_el_bloqueo_a_robots_sin_evidencia():
    malas = []
    for p in (RAIZ / "docs" / n for n in DOCS_CORREGIDOS):
        for n, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if WEBS.search(linea) and VAGO.search(linea) and not re.search(r"cloudflare|robots\.txt|N9\.106-A7|just a moment", linea, re.I):
                malas.append(f"{p.name}:{n}: {linea[:120]}")
    assert not malas, "bloqueo sin motivo escrito:\n" + "\n".join(malas)


def test_existe_la_seccion_de_la_correccion():
    s = (RAIZ / "docs/arquitectura.md").read_text(encoding="utf-8")
    assert "## N9.106-A7" in s and ("no es `robots.txt`" in s or "no `robots.txt`" in s)
