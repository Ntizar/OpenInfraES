#!/usr/bin/env python3
"""Recibos de las 9 capas que salen al visor (VISOR-002).

El validador exige procedencia por capa: recibo junto al fichero, recibo de
carpeta o entrada en fuentes.json. Estas 9 capas ya tenían metadatos completos
en el catálogo (organismo, endpoint, licencia, fecha); aquí se traducen al
formato de recibo que espera validar.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

CAPAS = {
    "agua-conducciones": "datos/simplificado/agua-conducciones.geojson",
    "canales": "datos/simplificado/canales-miteco.geojson",
    "masas-agua-sub": "datos/simplificado/miteco-agua-estado-masas-aguasub-2027-global.geojson",
    "irewater-nuts2": "datos/simplificado/irewater_hib_nuts2.geojson",
    "pistas-aeropuerto": "datos/hermes/pistas-aeropuerto.geojson",
    "clima-provincias": "datos/clima_provincias.geojson",
    "generacion-electrica-provincia": "datos/simplificado/generacion-electrica-provincia.geojson",
    "gas-interconexiones": "datos/oficial/gas-interconexiones.geojson",
    "conducciones-combustible": "datos/simplificado/conducciones-combustible.geojson",
}

cat = json.load(open(os.path.join(DATOS, "catalogo.json"), encoding="utf-8"))["capas"]
hoy = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

escritos = []
for cid, fichero in CAPAS.items():
    c = cat.get(cid) or {}
    recibo = {
        "fecha": hoy,
        "capa": cid,
        "fichero": fichero,
        "titulo": c.get("titulo"),
        "fuente": c.get("organismo"),
        "url": c.get("endpoint"),
        "producto": c.get("producto"),
        "licencia": (c.get("licencia") or {}).get("nombre"),
        "features": c.get("features"),
        "bytes": c.get("bytes"),
        "fecha_dato": c.get("fecha_dato"),
        "nota": "VISOR-002: capa del catálogo que pasa al visor (16-dic-2026)",
    }
    ruta = os.path.join(DATOS, f"{cid}_recibo.json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    escritos.append(cid)

print(f"{len(escritos)} recibos: {', '.join(escritos)}")