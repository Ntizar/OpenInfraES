#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Catálogo de los mapas temáticos del Atlas Nacional de España (IGN · CNIG).

Lo que aporta: el atlas temático de España son ~2.500 mapas a 1:3.000.000 (población, energía,
transportes, clima, agua, historia…) publicados entre 2006 y 2026. Hasta ahora solo había cosas
sueltas del ANE (suelos, relieve); este fichero deja el catálogo entero navegable en `ane.html`:
título, tema y subtema, año, y los enlaces al JPG, a la descarga completa (ZIP con datos),
a la versión interactiva y a la ficha del geoportal.

Fuente: la API Semantic MediaWiki del geoportal del ANE (`atlasnacional.ign.es/api.php`),
`action=ask` sobre `Category:Mapas`. Es la única vía razonable: la ficha del CNIG lista
5.556 ficheros (cada mapa suele salir dos veces: paquete SHAPEFILE/PDF/JPG + PDF solo mapa),
pero su descarga pasa por reCAPTCHA y no se puede bajar en bloque. El geoportal sí da los
metadatos en JSON: 2.645 archivos en la categoría, de los que 2.512 tienen ficha completa
(los otros 132 son fotogramas sueltos de la COVID-19 sin propiedades). Se descartan.

Los enlaces de descarga son `centrodedescargas.cnig.es/.../busquedaRedirigida.do?ruta=...`:
abren en el navegador con su verificación normal (lo que no se puede es automatizar).

Licencia: **CC BY 4.0** (IGN-CNIG, «Mapas temáticos del ANE - 2006-2026»).

    python scripts/ane_mapas.py [--probar]
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "ane_mapas.json")
RECIBO = os.path.join(DATOS, "ane_mapas_recibo.json")

API = "https://atlasnacional.ign.es/api.php"
FICHA = "https://atlasnacional.ign.es/wane/ANE:Mapas"
CONSULTA = (
    "[[Category:Mapas]]"
    "|?Tiene título alternativo 1"
    "|?Pertenece a tema"
    "|?Pertenece a subtema"
    "|?Tiene JPG"
    "|?Tiene versión interactiva"
    "|?Tiene extensión temporal"
    "|?Tiene datos brutos publicados"
    "|?Tiene más información"
    "|limit=500"
)

MINIMO = 2000  # si el geoportal devuelve menos, no se pisa el fichero bueno


def pide(offset):
    """Una página de la consulta SMW. Reintenta tres veces con espera."""
    url = API + "?" + urllib.parse.urlencode(
        {"action": "ask", "query": CONSULTA + "|offset=%d" % offset, "format": "json"})
    req = urllib.request.Request(
        url, headers={"User-Agent": "OpenInfraES/1.0 (+ntizar.github.io)"})
    for intento in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001 - red, timeout o JSON roto
            if intento == 2:
                raise SystemExit("el geoportal del ANE no responde en offset %d: %s" % (offset, e))
            time.sleep(4 * (intento + 1))


def descargar():
    """Todas las fichas, paginando con `query-continue-offset`."""
    todo, off = {}, 0
    while True:
        d = pide(off)
        res = (d.get("query") or {}).get("results") or {}
        todo.update(res)
        nuevo = d.get("query-continue-offset")
        if nuevo is None or not res:
            break
        try:
            nuevo = int(nuevo)
        except ValueError:
            break
        if nuevo <= off:
            break
        off = nuevo
    return todo


def limpia_titulo(t):
    """«(21241) España. Geomorfología. Mapa» → «España. Geomorfología»."""
    t = re.sub(r"^\(\d+\)\s*", "", (t or "").strip())
    t = re.sub(r"\.\s*Mapa$", "", t)
    return t.strip(" .")


def enlace(valor):
    """El printout SMW es `[//host/ruta etiqueta]`; devuelve la URL con esquema."""
    for x in valor or []:
        m = re.search(r"\[(\S+)\s+[^\]]+\]", activo(x))
        if m:
            u = m.group(1)
            return "https:" + u if u.startswith("//") else u
    return None


def activo(v):
    """Los printout de texto pueden venir como str o como dict con 'fulltext'."""
    if isinstance(v, dict):
        return v.get("fulltext") or ""
    return v or ""


def primero(printouts, campo):
    """Primer valor no vacío de un printout (texto o página)."""
    for x in printouts.get(campo) or []:
        t = activo(x).strip()
        if t:
            return t
    return ""


def anio_de(texto):
    """Año final de la extensión temporal: «2007 - 2012» → 2012; «2026» → 2026."""
    anios = [int(x) for x in re.findall(r"\b(19\d\d|20\d\d)\b", texto or "")]
    return max(anios) if anios else None


def normaliza(clave, ficha):
    p = ficha.get("printouts") or {}
    titulo = limpia_titulo(primero(p, "Tiene título alternativo 1"))
    tema = primero(p, "Pertenece a tema")
    subtema = primero(p, "Pertenece a subtema")
    periodo = primero(p, "Tiene extensión temporal")
    jpg = enlace(p.get("Tiene JPG"))
    zip_ = enlace(p.get("Tiene más información"))
    interactivo = enlace(p.get("Tiene versión interactiva"))
    if not (titulo and tema and zip_):
        return None
    m = re.search(r"_mapa_(\d+)_", zip_ or jpg or "")
    return {
        "codigo": m.group(1) if m else None,
        "titulo": titulo,
        "tema": tema,
        "subtema": subtema,
        "periodo": periodo,
        "anio": anio_de(periodo),
        "datos": activo(primero(p, "Tiene datos brutos publicados")).lower() == "t",
        "jpg": jpg,
        "zip": zip_,
        "interactivo": interactivo,
        "ficha": ficha.get("fullurl") or ("https://atlasnacional.ign.es/wane/" + clave.replace(" ", "_")),
    }


def main():
    probar = "--probar" in sys.argv
    print("ANE · mapas temáticos · geoportal atlasnacional.ign.es")
    crudo = descargar()
    print("  archivos en Category:Mapas: %d" % len(crudo))

    mapas, sin_ficha = [], 0
    for clave, ficha in crudo.items():
        m = normaliza(clave, ficha)
        if not m:
            sin_ficha += 1
            continue
        mapas.append(m)

    if len(mapas) < MINIMO:
        raise SystemExit("solo %d mapas con ficha (mínimo %d): no se toca %s"
                         % (len(mapas), MINIMO, os.path.relpath(SALIDA, RAIZ)))

    temas = sorted({m["tema"] for m in mapas})
    anios = [m["anio"] for m in mapas if m["anio"]]
    mapas.sort(key=lambda m: (m["tema"], m["subtema"], -(m["anio"] or 0), m["titulo"]))

    print("  con ficha completa: %d · descartados sin ficha: %d" % (len(mapas), sin_ficha))
    print("  temas: %d · años: %s-%s · con datos: %d · con JPG: %d · interactivos: %d"
          % (len(temas), min(anios) if anios else "?",
             max(anios) if anios else "?",
             sum(m["datos"] for m in mapas),
             sum(1 for m in mapas if m["jpg"]),
             sum(1 for m in mapas if m["interactivo"])))

    if probar:
        print(json.dumps(mapas[:2], ensure_ascii=False, indent=1))
        return

    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = {
        "titulo": "Mapas temáticos del Atlas Nacional de España",
        "fuente": "IGN · Atlas Nacional de España (ANE)",
        "url": FICHA,
        "licencia": "CC BY 4.0",
        "descargado": ahora,
        "total": len(mapas),
        "temas": temas,
        "mapas": mapas,
    }
    texto = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    tmp = SALIDA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
    os.replace(tmp, SALIDA)

    rec = {
        "titulo": "Mapas temáticos del Atlas Nacional de España",
        "fuente": "IGN · Atlas Nacional de España (ANE)",
        "editor": "IGN-CNIG · Atlas Nacional de España",
        "producto": "Mapas temáticos 1:3.000.000 · catálogo (2.512 fichas)",
        "url": FICHA,
        "url_api": API + "?action=ask&query=[[Category:Mapas]]",
        "licencia": "CC BY 4.0",
        "registros": len(mapas),
        "descartados_sin_ficha": sin_ficha,
        "temas": len(temas),
        "anios": [min(anios), max(anios)] if anios else None,
        "con_datos_brutos": sum(m["datos"] for m in mapas),
        "con_jpg": sum(1 for m in mapas if m["jpg"]),
        "con_interactivo": sum(1 for m in mapas if m["interactivo"]),
        "descargado": ahora,
        "metodo": "API Semantic MediaWiki del geoportal (action=ask, Category:Mapas, limit 500, paginada)",
        "nota": "El CNIG lista 5.556 ficheros en la serie RTANE; cada mapa suele salir dos veces "
                "(paquete SHAPEFILE/PDF/JPG y PDF solo mapa). Su descarga pasa por reCAPTCHA: "
                "los enlaces del catálogo abren la ficha del CNIG, no se automatiza la descarga.",
        "fichero": "ane_mapas.json",
        "bytes": len(texto.encode("utf-8")),
        "sha256": hashlib.sha256(texto.encode("utf-8")).hexdigest(),
    }
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("  escrito %s (%.0f KB)" % (os.path.relpath(SALIDA, RAIZ), len(texto.encode()) / 1024))


if __name__ == "__main__":
    main()
