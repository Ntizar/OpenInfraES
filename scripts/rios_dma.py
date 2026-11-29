# -*- coding: utf-8 -*-
"""Ríos principales de España según la DMA (MITECO), sin pasar por OpenStreetMap.

Fuente: GeoServer del MITECO, capa `agua:rios_princ` — «Ríos principales del territorio definidos
en el artículo 3 de la DMA». 359 ríos con código oficial (`cod_rio`), demarcación y longitud.
Se pide directamente en GeoJSON, así que no hay que parsear GML.

Viene sin simplificar (11,3 MB para 359 líneas): aquí se aplica Douglas-Peucker propio, sin
dependencias, y se escribe en `datos/simplificado/rios.geojson` con **el mismo esquema** que la
versión de OSM, para no tocar el visor. El punto de aforo (para el caudal de GloFAS) se calcula
en el centro del tramo más largo.

    python scripts/rios_dma.py --probar
    python scripts/rios_dma.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "datos", "simplificado", "rios.geojson")
RECIBO = os.path.join(RAIZ, "datos", "rios_recibo.json")
WFS = "https://gis.miteco.gob.es/geoserver/agua/ows"
CAPA = "agua:rios_princ"
UA = "OpenInfraES/1.0 (datos abiertos; davidantizar.com)"
TOL = 0.0008          # ~80 m: el río se sigue reconociendo y el fichero baja a la mitad

MINUSCULAS = {"de", "del", "la", "las", "el", "los", "y", "a", "en"}


def descarga() -> dict:
    q = urllib.parse.urlencode({"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                                "typeNames": CAPA, "outputFormat": "application/json",
                                "count": 200000})
    req = urllib.request.Request(f"{WFS}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))


def bonito(nombre: str) -> str:
    """CAÑADA DE LA YIEDRA -> Cañada de la Yiedra."""
    palabras = (nombre or "").strip().lower().split()
    salida = []
    for i, w in enumerate(palabras):
        salida.append(w if (i and w in MINUSCULAS) else w[:1].upper() + w[1:])
    return " ".join(salida)


def _dist_punto_segmento(p, a, b) -> float:
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def simplifica(puntos, tol):
    """Douglas-Peucker iterativo: una línea del Tajo tiene miles de vértices y la recursión
    normal se queda sin pila."""
    if len(puntos) < 3:
        return puntos
    keep = [False] * len(puntos)
    keep[0] = keep[-1] = True
    pila = [(0, len(puntos) - 1)]
    while pila:
        i, j = pila.pop()
        if j <= i + 1:
            continue
        peor, idx = 0.0, -1
        for k in range(i + 1, j):
            d = _dist_punto_segmento(puntos[k], puntos[i], puntos[j])
            if d > peor:
                peor, idx = d, k
        if peor > tol and idx > 0:
            keep[idx] = True
            pila.append((i, idx))
            pila.append((idx, j))
    return [p for p, k in zip(puntos, keep) if k]


def main() -> int:
    probar = "--probar" in sys.argv
    print("Ríos principales · DMA · WFS del MITECO")
    d = descarga()
    feats = d.get("features") or []
    print(f"  {len(feats)} ríos en el dato")

    salida, sin_nombre = [], 0
    for f in feats:
        g = f.get("geometry") or {}
        p = f.get("properties") or {}
        lineas = ([g["coordinates"]] if g.get("type") == "LineString"
                  else g.get("coordinates") or [])
        if not lineas:
            continue
        nombre = bonito(p.get("nom_rio") or "")
        if not nombre:
            sin_nombre += 1
            continue
        # el tramo más largo manda: es donde tiene sentido pedir el caudal
        largo, mejor = -1.0, lineas[0]
        for lin in lineas:
            lon0, lat0 = lin[0]
            lon1, lat1 = lin[-1]
            d_ = math.hypot(lon1 - lon0, lat1 - lat0)
            if d_ > largo:
                largo, mejor = d_, lin
        medio = mejor[len(mejor) // 2]
        simpl = [simplifica(lin, TOL) for lin in lineas]
        simpl = [lin for lin in simpl if len(lin) >= 2]
        if not simpl:
            continue
        salida.append({
            "type": "Feature",
            "geometry": ({"type": "LineString", "coordinates": simpl[0]} if len(simpl) == 1
                         else {"type": "MultiLineString", "coordinates": simpl}),
            "properties": {
                "nombre": nombre,
                "name": nombre,
                "longitud_km": round(float(p.get("long_rio") or 0), 1),
                "codigo": p.get("cod_rio"),
                "demarcacion": p.get("cod_demar"),
                "tramos": len(lineas),
                "punto_aforo": [round(medio[0], 4), round(medio[1], 4)],
                "caudal_api": "Open-Meteo Flood (GloFAS)",
            },
        })

    print(f"  → {len(salida)} ríos · {sin_nombre} sin nombre descartados")
    if probar:
        for f in salida[:3]:
            print(f"     {f['properties']['nombre']}: {f['properties']['longitud_km']} km")
        return 0 if salida else 1

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": salida}, fh, ensure_ascii=False)

    total_km = sum(f["properties"]["longitud_km"] for f in salida)
    with open(RECIBO, "w", encoding="utf-8") as fh:
        json.dump({
            "capa": "rios",
            "titulo": "Ríos principales de España (DMA)",
            "fuente": "MITECO · Ríos principales del artículo 3 de la DMA",
            "editor": "Ministerio para la Transición Ecológica y el Reto Demográfico",
            "licencia": "Datos abiertos del MITECO",
            "url": WFS,
            "rios": len(salida),
            "km": round(total_km, 0),
            "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "metodo": f"WFS GeoJSON de agua:rios_princ · simplificado Douglas-Peucker {TOL}°",
            "aviso": "Son los ríos del artículo 3 de la DMA (los principales a efectos de "
                     "planificación), no todos los cursos de agua: los arroyos no están.",
            "ttl_horas": 8760,
            "texto": f"{len(salida)} ríos principales · {round(total_km):,} km".replace(",", "."),
        }, fh, ensure_ascii=False, indent=1)
    print(f"  escrito {os.path.relpath(SALIDA, RAIZ)} "
          f"({os.path.getsize(SALIDA) / 1048576:.1f} MB) · {len(salida)} ríos · "
          f"{round(total_km):,} km".replace(",", "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
