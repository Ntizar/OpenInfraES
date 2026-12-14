# -*- coding: utf-8 -*-
"""Calidad del aire de la última hora, estación a estación (Índice Nacional, MITECO).

Lo que aporta: el visor tiene las **estaciones** de la red (dónde miden) pero no **cuánto marca
ahora mismo** cada una. Con esto se puede contestar «¿cómo está el aire en Madrid?» con el índice
de cada estación y el contaminante que lo provoca.

Fuente: `https://ica.miteco.es/datos/ica-ultima-hora.csv` — CSV público, sin clave, que el
MITECO reescribe cada hora. Datos **provisionales y no validados**: lo dice el propio editor y
se repite en la ficha.

Tres cosas que el CSV hace raras y hay que deshacer:

1. **Varias filas por estación y hora**: la primera viene con el índice vacío. Se queda la que
   tiene índice.
2. **El índice puede venir multiplicado por 10** (10, 20… 60) cuando se calculó con menos
   contaminantes de los que la estación puede medir. Se divide y se marca `parcial: true`:
   enseñar «60» como si fuera una categoría más sería mentir.
3. **El 0 no es «buena»**: significa que no han llegado datos de esa estación. Se descarta.

    python scripts/calidad_aire_vivo.py [--probar]
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import time
import urllib.request

if __package__:
    from .publicar_geojson import publicar
else:
    from publicar_geojson import publicar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "calidad_aire_vivo.geojson")
RECIBO = os.path.join(DATOS, "calidad_aire_vivo_recibo.json")

URL = "https://ica.miteco.es/datos/ica-ultima-hora.csv"
UA = "OpenInfraES/1.0 (+ntizar.github.io)"
CATEGORIA = {1: "Buena", 2: "Razonablemente buena", 3: "Regular", 4: "Desfavorable",
             5: "Muy desfavorable", 6: "Extremadamente desfavorable"}


def main() -> int:
    probar = "--probar" in sys.argv
    print("MITECO · ICA última hora")
    req = urllib.request.Request(URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        crudo = r.read().decode("utf-8", "replace")

    filas = list(csv.DictReader(io.StringIO(crudo)))
    print(f"  {len(filas)} filas en el CSV")

    por_estacion: dict[str, dict] = {}
    sin_dato = fuera = 0
    for f in filas:
        crudo_indice = (f.get("indice") or "").strip()
        if not crudo_indice:
            continue
        try:
            n = int(crudo_indice)
        except ValueError:
            continue
        if n == 0:
            sin_dato += 1
            continue
        if (f.get("activa") or "").strip().lower() == "false":
            fuera += 1
            continue
        try:
            lat, lon = float(f["latitud"]), float(f["longitud"])
        except (KeyError, ValueError):
            continue
        parcial = n >= 10
        cat = n // 10 if parcial else n
        if cat not in CATEGORIA:
            continue
        cid = (f.get("cod_estacion") or "").strip()
        previa = por_estacion.get(cid)
        # Si ya hay una fila con dato, se queda la más reciente.
        if previa and (previa["fecha"] or "") >= (f.get("fecha") or ""):
            continue
        por_estacion[cid] = {
            "lon": lon, "lat": lat, "fecha": (f.get("fecha") or "").strip(),
            "indice": cat, "parcial": parcial,
            "categoria": CATEGORIA[cat],
            "contaminante": (f.get("debido_a") or "").strip() or None,
            "nombre": (f.get("nombre") or "").strip() or None,
            "tipo": (f.get("tipo") or "").strip() or None,
            "codigo": cid,
        }

    feats = [{
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [round(v["lon"], 5), round(v["lat"], 5)]},
        "properties": {
            "id": f"ica-{v['codigo']}",
            "estacion": v["nombre"],
            "codigo": v["codigo"],
            "tipo_zona": v["tipo"],
            "indice": v["indice"],
            "categoria": v["categoria"],
            "contaminante": v["contaminante"],
            "fecha": v["fecha"],
            "parcial": v["parcial"],
        },
    } for v in por_estacion.values()]

    ahora = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    por_cat: dict[str, int] = {}
    for v in por_estacion.values():
        por_cat[v["categoria"]] = por_cat.get(v["categoria"], 0) + 1
    recibo = {
        "capa": "calidad-aire-vivo",
        "titulo": "Calidad del aire · Índice Nacional, última hora (MITECO)",
        "fuente": "MITECO",
        "editor": "Ministerio para la Transición Ecológica y el Reto Demográfico · ICA",
        "licencia": "Reutilización libre con atribución (© MITECO)",
        "url": URL,
        "crs": "EPSG:4326",
        "features": len(feats),
        "fecha_dato": max((v["fecha"] for v in por_estacion.values()), default=None),
        "descargado": ahora,
        "descartadas_sin_dato": sin_dato,
        "descartadas_inactivas": fuera,
        "parciales": sum(1 for v in por_estacion.values() if v["parcial"]),
        "por_categoria": por_cat,
        "metodo": "CSV nacional de la última hora → una fila por estación (la que trae índice) "
                  "→ índice≥10 se divide entre 10 y se marca parcial → se descarta el 0 (sin dato) "
                  "y las estaciones marcadas inactivas",
        "aviso": "Datos provisionales y no validados, y el índice es el peor de los contaminantes "
                 "de esa estación (PM10, PM2,5, O3, NO2, SO2). Una estación «parcial» midió menos "
                 "contaminantes de los que puede medir.",
        "ttl_horas": 1,
        "texto": f"{len(feats)} estaciones con índice de la última hora · "
                 + " · ".join(f"{k}: {v}" for k, v in sorted(por_cat.items())),
    }
    if probar:
        print(f"  → (probar) {len(feats)} estaciones · sin dato {sin_dato} · inactivas {fuera} · "
              f"parciales {recibo['parciales']}")
        print("  " + recibo["texto"])
        return 0 if feats else 1
    if not feats:
        print("  Sin estaciones válidas; se conserva el último dato bueno")
        return 1
    publicar(SALIDA, RECIBO, feats, recibo)
    print(f"  → {len(feats)} estaciones · {os.path.getsize(SALIDA) / 1024:.0f} kB")
    print("  " + recibo["texto"])
    return 0 if feats else 1


if __name__ == "__main__":
    sys.exit(main())
