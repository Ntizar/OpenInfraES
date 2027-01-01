"""Resolver mapas remotos desde el catálogo del visor, sin descargar sus teselas."""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path


def normalizar(s):
    texto = unicodedata.normalize("NFD", s.lower())
    return " ".join(re.findall("[a-z0-9]+", "".join(c for c in texto if not unicodedata.combining(c))))


@lru_cache(maxsize=1)
def mapas():
    html = (Path(__file__).resolve().parents[1] / "visor-inventario.js").read_text(encoding="utf-8")
    try:
        from catalogo_ia import _bloque_capas, _campo
    except ImportError:
        from scripts.catalogo_ia import _bloque_capas, _campo
    return {_campo(b, "id"): (_campo(b, "label"), _campo(b, "url"), _campo(b, "wmsCapa"))
            for b in _bloque_capas(html) if _campo(b, "tipo") == "wms"}


def buscar(texto):
    q = " " + normalizar(texto) + " "
    opciones = {normalizar(cid): cid for cid in mapas()}
    opciones.update({normalizar(v[0]): k for k,v in mapas().items()})
    opciones.update({"flujo preferente":"zona-flujo-preferente", "sigpac":"sigpac-recintos",
                     "cultivo declarado":"sigpac-cultivo-declarado", "mapa forestal":"mfe-usos",
                     "magna":"magna-50", "geode":"geode-50", "corine":"corine-2018",
                     "siose":"siose-2014", "usos del suelo":"usos-suelo",
                     "tipo de bosque":"mfe-tipo-bosque", "formaciones arboladas":"mfe-formaciones-arboladas"})
    for clave in sorted(opciones, key=len, reverse=True):
        if " "+clave+" " in q:
            cid = opciones[clave]
            if cid not in mapas() or cid.startswith("inundacion-"):
                continue
            if clave in ("siose","corine") and re.search(r"\b(?:19|20)\d\d\b", q):
                return None
            return cid, *mapas()[cid]
