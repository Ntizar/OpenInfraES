#!/usr/bin/env python3
"""Cantabria, la segunda CCAA (TERR-001).

Corta dos fuentes que ya viven en el repo — no descarga nada:

  - datos/municipios.geojson (padrón INE 2025, 8128 municipios) → los 102 de Cantabria,
    con sus indicadores tal cual (población, superficie, viviendas turísticas).
  - datos/gis-ccaa.geojson (Eurostat NUTS, 19 CCAA) → el polígono de Cantabria con sus
    indicadores CCAA (municipios, población 2023, farmacias, colegios).

Escribe datos/cantabria-municipios.geojson, datos/cantabria.geojson y
datos/cantabria_recibo.json. reproducible:

    python3 scripts/cantabria.py
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")


def escribir(nombre: str, objeto: dict) -> str:
    ruta = os.path.join(DATOS, nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(objeto, f, ensure_ascii=False)
    return ruta


def main() -> int:
    mun = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    cant = sorted((f for f in mun.get("features", [])
                   if str(f.get("properties", {}).get("provincia")) == "39"),
                  key=lambda f: f.get("properties", {}).get("nombre") or "")
    if not cant:
        print("corte vacío: municipios.geojson no trae provincia 39")
        return 1
    r_mun = escribir("cantabria-municipios.geojson",
                     {"type": "FeatureCollection", "features": cant})

    ccaa = json.load(open(os.path.join(DATOS, "gis-ccaa.geojson"), encoding="utf-8"))
    # Ojo: en gis-ccaa el código de CCAA es el INE de comunidad: Cantabria = "06"
    # (el "05" es CANARIAS: con `or codigo == "05"` se colaba Canarias en el fichero y el
    # polígono de Cantabria salía con bbox de país y 2 features). El 39 es de PROVINCIA.
    cantabria = [f for f in ccaa.get("features", [])
                 if (f.get("properties", {}).get("nombre") or "") == "Cantabria"]
    if len(cantabria) != 1:
        print(f"corte CCAA: esperaba 1 polígono de Cantabria y salen {len(cantabria)}")
        return 1
    r_ccaa = escribir("cantabria.geojson",
                      {"type": "FeatureCollection", "features": cantabria})

    poblacion = sum(f.get("properties", {}).get("poblacion") or 0 for f in cant)
    recibo = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "capa": "cantabria",
        "licencia": "Eurostat GISCO NUTS · CC BY 4.0 · https://ec.europa.eu/eurostat/understanding/europe-statistical-areas",
        "url": "https://gisco-services.ec.europa.eu/distribution/v2/nuts/",
        "ccaa": {"codigo": "39", "nombre": "Cantabria",
                 "poligono": cantabria[0].get("properties", {}) if cantabria else None},
        "municipios": {"n": len(cant), "poblacion_2025": poblacion,
                       "fuente": "INE · padrón 2025 (datos/municipios.geojson)"},
        "poligono_fuente": "Eurostat GISCO NUTS (datos/gis-ccaa.geojson)",
        "salidas": [os.path.basename(r_mun), os.path.basename(r_ccaa)],
    }
    with open(os.path.join(DATOS, "cantabria_recibo.json"), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)

    # Recibo propio del corte municipal: el validador exige procedencia por capa
    # (recibo junto al fichero, recibo de carpeta o entrada en fuentes.json).
    recibo_mun = {
        "fecha": recibo["fecha"],
        "capa": "cantabria-municipios",
        "fichero": "cantabria-municipios.geojson",
        "fuente": "INE · padrón 2025, vía datos/municipios.geojson (corte provincia 39)",
        "licencia": "INE · licencia de reutilización de datos oficiales (RPDC)",
        "url": "https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_P&cid=1254735576193",
        "features": len(cant),
        "poblacion": poblacion,
        "anio_poblacion": 2025,
    }
    with open(os.path.join(DATOS, "cantabria-municipios_recibo.json"), "w", encoding="utf-8") as f:
        json.dump(recibo_mun, f, ensure_ascii=False, indent=1)

    print(f"cantabria-municipios.geojson · {len(cant)} municipios · {poblacion:,.0f} hab. (INE 2025)")
    if cantabria:
        p = cantabria[0]["properties"]
        print(f"cantabria.geojson · 1 polígono · {p.get('nombre')} · {p.get('municipios')} municipios"
              f" · {p.get('poblacion_2023'):,} hab. (2023)" if p.get("poblacion_2023")
              else "cantabria.geojson · 1 polígono")
    print("cantabria_recibo.json escrito")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())