# -*- coding: utf-8 -*-
"""Humedales de España (Inventario Español de Zonas Húmedas) por WFS del IDeE.

Lo que aporta: el visor tiene ríos, embalses, canales y masas subterráneas, pero no las zonas
húmedas, que son la pieza que falta entre el agua y el suelo. 1.211 humedales con nombre, código
oficial y geometría.

La fuente no da GeoJSON: el WFS del IDeE solo sirve GML 3.2 (`outputFormat=application/json`
responde 400). Se pide en EPSG:4326 paginado y se parsea aquí, incluido el `MultiSurface` que
usan algunos polígonos.

`localType` viene como código numérico (20001…) sin diccionario publicado: se conserva crudo y se
declara en `datos/vocabulario.json` como «código de la fuente». No se inventa su significado.

    python scripts/humedales.py --probar
    python scripts/humedales.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "humedales.geojson")
RECIBO = os.path.join(DATOS, "humedales_recibo.json")

WFS = "https://servicios.idee.es/wfs-inspire/hidrografia"
# El IDeE cierra la conexión a quien no se presenta como navegador.
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
PAGINA = 500
NS = {
    "wfs": "http://www.opengis.net/wfs/2.0",
    "gml": "http://www.opengis.net/gml/3.2",
    "hy-p": "http://inspire.ec.europa.eu/schemas/hy-p/4.0",
    "gn": "http://inspire.ec.europa.eu/schemas/gn/4.0",
}


def pide(start: int) -> bytes:
    params = {
        "service": "WFS", "version": "2.0.0", "request": "GetFeature",
        "typeNames": "hy-p:Wetland", "srsName": "EPSG:4326",
        "count": str(PAGINA), "startIndex": str(start),
    }
    url = WFS + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def hits() -> int:
    params = {"service": "WFS", "version": "2.0.0", "request": "GetFeature",
              "typeNames": "hy-p:Wetland", "resultType": "hits"}
    req = urllib.request.Request(WFS + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        raiz = ET.fromstring(r.read())
    return int(raiz.get("numberMatched") or 0)


def anillo(nodo) -> list[list[float]]:
    """Saca el `posList` de un LinearRing como lista de [lon, lat]."""
    ps = nodo.find(".//gml:posList", NS)
    if ps is None or not (ps.text or "").strip():
        return []
    nums = [float(x) for x in ps.text.split()]
    return [[round(nums[i], 6), round(nums[i + 1], 6)] for i in range(0, len(nums) - 1, 2)]


def geometria(wet) -> dict | None:
    """Polygon suelto o MultiSurface con PolygonPatch: el IDeE usa los dos."""
    g = wet.find("hy-p:geometry", NS)
    if g is None:
        return None
    poligonos = []
    for poly in list(g):
        tag = poly.tag.split("}")[-1]
        if tag == "Polygon":
            anillos = []
            for i, ring in enumerate(poly.findall("gml:exterior", NS) + poly.findall("gml:interior", NS)):
                a = anillo(ring)
                if len(a) >= 4:
                    anillos.append(a)
            if anillos:
                poligonos.append(anillos)
        elif tag in ("MultiSurface", "MultiPolygon"):
            for patch in poly.iter():
                if patch.tag.split("}")[-1] not in ("PolygonPatch", "Polygon"):
                    continue
                anillos = []
                for ring in (patch.findall("gml:exterior", NS) + patch.findall("gml:interior", NS)):
                    a = anillo(ring)
                    if len(a) >= 4:
                        anillos.append(a)
                if anillos:
                    poligonos.append(anillos)
    if not poligonos:
        return None
    if len(poligonos) == 1:
        return {"type": "Polygon", "coordinates": poligonos[0]}
    return {"type": "MultiPolygon", "coordinates": poligonos}


def area_ha(geom: dict) -> float:
    """Área aproximada en hectáreas con la fórmula esférica (radio medio 6371,0088 km).

    Se mide aquí en vez de pedirla a la fuente porque el WFS no la trae, y sirve para ordenar y
    sumar. Es aproximada: no sustituye a la superficie oficial del inventario."""
    R = 6371008.8

    def anillo_esferico(coords):
        if len(coords) < 3:
            return 0.0
        s = 0.0
        for i in range(len(coords) - 1):
            lon1, lat1 = math.radians(coords[i][0]), math.radians(coords[i][1])
            lon2, lat2 = math.radians(coords[i + 1][0]), math.radians(coords[i + 1][1])
            s += (lon2 - lon1) * (2 + math.sin(lat1) + math.sin(lat2))
        return abs(s * R * R / 2.0)

    def de_poligono(polys):
        total = 0.0
        for anillos in polys:
            total += anillo_esferico(anillos[0])
            for hueco in anillos[1:]:
                total -= anillo_esferico(hueco)
        return total

    if geom["type"] == "Polygon":
        m2 = de_poligono([geom["coordinates"]])
    else:
        m2 = de_poligono(geom["coordinates"])
    return round(m2 / 10000.0, 2)


def _motivo(ex) -> str:
    """Motivo corto del fallo de red para el recibo heredado."""
    if isinstance(ex, urllib.error.HTTPError):
        return "HTTP %s" % ex.code
    if isinstance(ex, urllib.error.URLError):
        return "red (%s)" % (getattr(ex, "reason", ex) or ex)
    return type(ex).__name__


def heredar(motivo: str) -> int:
    """Fuente caída = dato heredado, no rojo: se conserva el GeoJSON anterior y el
    recibo lo declara. El semanal ya sabe contar los `estado: heredado`."""
    try:
        with open(RECIBO, encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, json.JSONDecodeError):
        print(f"  x humedales: {motivo} y sin recibo previo que heredar")
        return 1
    r["estado"] = "heredado"
    r["heredado_motivo"] = motivo
    r["heredado_en"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(f"  aviso: IDeE {motivo} · se conservan los {r.get('features')} humedales anteriores")
    return 0


def main() -> int:
    probar = "--probar" in sys.argv
    print("IDeE · Inventario Español de Zonas Húmedas (WFS hidrografía)")
    feats: list[dict] = []
    try:
        total = hits()
    except (urllib.error.URLError, ET.ParseError, OSError) as ex:
        return heredar(_motivo(ex))
    print(f"  la fuente declara {total} humedales")
    start = 0
    while True:
        try:
            crudo = pide(start)
        except (urllib.error.URLError, ET.ParseError, OSError) as ex:
            # Las páginas ya bajadas no se publican a medias: mejor el dato entero anterior.
            return heredar(_motivo(ex))
        raiz = ET.fromstring(crudo)
        miembros = raiz.findall("wfs:member", NS)
        if not miembros:
            break
        for m in miembros:
            wet = list(m)[0]
            g = geometria(wet)
            if not g:
                continue
            nombre = wet.find(".//gn:text", NS)
            hid = wet.find(".//hy-p:hydroId/*", NS)
            ins = wet.find(".//hy-p:inspireId/*", NS)
            tipo = wet.find("hy-p:localType/*", NS)
            mareal = wet.find("hy-p:tidal", NS)
            feats.append({
                "type": "Feature",
                "geometry": g,
                "properties": {
                    "id": (wet.get("{http://www.opengis.net/gml/3.2}id") or ""),
                    "nombre": (nombre.text or "").strip() if nombre is not None else None,
                    "codigo": (hid.get("localId") if hid is not None else None),
                    "id_inspire": (ins.get("localId") if ins is not None else None),
                    "tipo_codigo": (tipo.text or "").strip() if tipo is not None else None,
                    "mareal": (mareal.text or "").strip().lower() == "true" if mareal is not None else None,
                    "area_ha": area_ha(g),
                },
            })
        start += len(miembros)
        print(f"  … {start}/{total}")
        # Con `count`, el WFS devuelve `numberMatched` de la página, no del conjunto: se sigue
        # hasta que una página venga incompleta.
        if len(miembros) < PAGINA:
            break
        time.sleep(1)

    con_nombre = sum(1 for f in feats if f["properties"]["nombre"])
    area = sum(f["properties"]["area_ha"] or 0 for f in feats)
    print(f"  → {len(feats)} humedales · {con_nombre} con nombre · {area:,.0f} ha medidas" .replace(",", "."))
    if probar:
        for f in feats[:3]:
            print("   ", f["properties"]["nombre"], "|", f["properties"]["tipo_codigo"],
                  "|", f["properties"]["area_ha"], "ha")
        return 0 if feats else 1

    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False)
    recibo = {
        "capa": "humedales",
        "titulo": "Humedales · Inventario Español de Zonas Húmedas",
        "fuente": "IGDE / IGN · WFS INSPIRE de hidrografía",
        "editor": "Instituto Geográfico Nacional · IDeE",
        "licencia": "© IGN · IDeE · CC BY 4.0",
        "url": WFS,
        "crs": "EPSG:4326",
        "features": len(feats),
        "con_nombre": con_nombre,
        "area_total_ha": round(area, 1),
        "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "metodo": "WFS 2.0 `hy-p:Wetland` paginado en EPSG:4326, GML 3.2 parseado aquí "
                  "(Polygon y MultiSurface); el área se mide por fórmula esférica",
        "aviso": "El WFS solo sirve GML: no hay GeoJSON. `tipo_codigo` es un código del "
                 "inventario sin diccionario publicado y el área es medida, no la oficial.",
        "ttl_horas": 8760,
        "texto": f"{len(feats)} humedales · {con_nombre} con nombre · {area:,.0f} ha".replace(",", "."),
    }
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"  escrito {SALIDA} ({os.path.getsize(SALIDA) / 1024:.0f} kB)")
    return 0 if feats else 1


if __name__ == "__main__":
    sys.exit(main())
