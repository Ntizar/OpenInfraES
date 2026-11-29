# -*- coding: utf-8 -*-
"""Sincroniza datos/fuentes.json con los recibos: la ficha no puede contradecir al dato.

El caso que lo motivó: la capa de paradas se rehízo con el NAP (207.881 paradas oficiales) pero su
ficha seguía diciendo «OpenStreetMap · Overpass». Eso rompe la regla del visor (fuente oficial
primero) porque la ficha es lo que se lee para decidir.

Lo que hace, por cada capa del visor:
  - si el recibo del fichero dice fuente/editor/licencia, se copian a la ficha;
  - si la ficha no existe, se crea con esos datos;
  - si la ficha dice OSM y el recibo dice un organismo oficial, gana el recibo (y se avisa).

    python scripts/fuentes_recibos.py --probar
    python scripts/fuentes_recibos.py
"""
from __future__ import annotations

import json
import os
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")


def recibo(fichero):
    if not fichero:
        return {}
    p = os.path.join(RAIZ, fichero.replace(".geojson", "_recibo.json"))
    if not os.path.exists(p):
        return {}
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}


def main() -> int:
    probar = "--probar" in sys.argv
    fuentes = json.load(open(os.path.join(DATOS, "fuentes.json"), encoding="utf-8"))
    capas = json.load(open(os.path.join(DATOS, "capas.json"), encoding="utf-8"))["capas"]
    fichas = fuentes["capas"]
    nuevas, corregidas = [], []

    for c in capas:
        cid, fichero = c.get("id"), c.get("fichero")
        r = recibo(fichero)
        if not r:
            continue
        ficha = fichas.get(cid) or {}
        fuente = r.get("fuente") or r.get("origen")
        editor = r.get("editor") or r.get("organismo")
        licencia = r.get("licencia")
        objetos = r.get("objetos") or r.get("features")
        cambios = {}
        if fuente and fuente != ficha.get("fuente"):
            cambios["fuente"] = fuente
        if editor and editor != ficha.get("editor"):
            cambios["editor"] = editor
        if licencia and licencia != ficha.get("licencia"):
            cambios["licencia"] = licencia
        if objetos and int(objetos) != int(ficha.get("features") or 0):
            cambios["features"] = int(objetos)
        if r.get("endpoint") and not ficha.get("url"):
            cambios["url"] = r["endpoint"]
        if not cambios:
            continue
        base = {"capa": cid, "titulo": c.get("etiqueta") or (ficha.get("titulo") or cid)}
        base.update(ficha)
        base.update(cambios)
        base["actualizado"] = r.get("descargado") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        fichas[cid] = base
        (nuevas if not ficha else corregidas).append(cid)

    print(f"fichas nuevas: {len(nuevas)} {nuevas[:8]}")
    print(f"fichas corregidas: {len(corregidas)} {corregidas[:8]}")
    if probar:
        return 0
    fuentes["capas"] = fichas
    fuentes["total_capas"] = len(fichas)
    fuentes["generado"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(DATOS, "fuentes.json"), "w", encoding="utf-8") as fh:
        json.dump(fuentes, fh, ensure_ascii=False, indent=1)
    print("escrito datos/fuentes.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
