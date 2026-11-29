# -*- coding: utf-8 -*-
"""Buscador del catálogo de datos.gob.es: qué hay, en qué formato y si sirve para el visor.

Por qué existe: datos.gob.es es un **catálogo de catálogos**. Casi ningún conjunto trae la capa
lista; trae un `accessURL` que apunta al portal de una comunidad, a un WFS, a un PDF o a un ZIP de
shapefiles. Sin mirar el formato se pierde la tarde. Esto lo dice en un segundo.

La API buena es por ruta y no admite `?q=`: `/catalog/dataset/title/{texto}.json`. Con `?q=`
responde 400 «unrecognised short name or literal: q».

    python scripts/datosgob.py humedales
    python scripts/datosgob.py "aguas de baño" "vertederos" residuos
    python scripts/datosgob.py --temas          # la lista corta que interesa al visor
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://datos.gob.es/apidata/catalog/dataset/title/"
UA = "Mozilla/5.0 (compatible; OpenInfraES)"

# Lo que el visor puede consumir de verdad, por orden de comodidad.
UTIL = ("wfs", "geojson", "csv", "gml", "kml", "shp", "gpkg", "zip", "wms", "api")
TEMAS = ["humedales", "aguas de baño", "vertederos", "vias pecuarias", "farmacias",
         "poligonos industriales", "ocupacion del suelo", "embalses", "sismos",
         "espacios naturales", "aforos", "calidad del aire"]


def busca(texto: str, n: int = 6) -> dict:
    url = BASE + urllib.parse.quote(texto) + ".json?_pageSize=%d" % n
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def texto_de(x) -> str:
    if isinstance(x, list):
        x = x[0] if x else ""
    if isinstance(x, dict):
        return str(x.get("_value") or x.get("_about") or "")
    return str(x or "")


def distribuciones(item: dict) -> list[dict]:
    salida = []
    for d in (item.get("distribution") or []):
        if isinstance(d, str):
            salida.append({"formato": "", "url": d, "titulo": ""})
            continue
        # El formato llega como URI de publications.europa.eu (`…/file-type/csv`): el último
        # segmento es lo único que se puede comparar.
        fmt = texto_de(d.get("format")).rstrip("/").split("/")[-1].lower()
        if fmt in ("", "format", "file-type"):
            fmt = ""
        salida.append({"formato": fmt, "url": texto_de(d.get("accessURL")),
                       "titulo": texto_de(d.get("title"))})
    return salida


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--temas" in sys.argv or not args:
        args = TEMAS
    for tema in args:
        try:
            d = busca(tema)
        except Exception as e:
            print(f"\n== {tema}: sin respuesta ({e})")
            continue
        items = ((d.get("result") or {}).get("items") or [])
        print(f"\n== {tema} · {len(items)} conjuntos")
        for it in items[:5]:
            titulo = texto_de(it.get("title"))
            ds = distribuciones(it)
            utiles = [x for x in ds if any(u in x["formato"] for u in UTIL)]
            marca = "◆" if any(x["formato"] in ("wfs", "geojson", "csv", "gml") for x in utiles) else "·"
            print(f"  {marca} {titulo[:74]}")
            if utiles:
                for x in utiles[:3]:
                    print(f"      [{x['formato'] or '?':7s}] {x['url'][:92]}")
            else:
                vistos = sorted({x["formato"] or "?" for x in ds})[:6]
                print(f"      (sin formato útil: {', '.join(vistos)})")
        time.sleep(0.4)
    return 0


if __name__ == "__main__":
    sys.exit(main())
