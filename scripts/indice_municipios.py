# -*- coding: utf-8 -*-
"""Índice «cuántas cosas de cada capa hay en cada municipio».

Sin esto, un informe municipal obliga a abrir 113 ficheros (221 MB) por pregunta. Con esto es un
diccionario: `municipios["Santander"]["paradas-autobus"] == 606`.

Solo entran las capas que llevan el campo `municipio` en sus propiedades (el que se asigna por
polígono del INE al construir la capa). Las demás no se cuentan por municipio y el asistente lo
dice, en vez de devolver un cero que no es verdad.

    python scripts/indice_municipios.py --probar
    python scripts/indice_municipios.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "indice_municipios.json")
MAX_MB = 12          # por encima, o hay trozos por provincia o no se cuenta


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower().strip()
    return " ".join(t.split())


def capas() -> dict:
    d = json.load(open(os.path.join(DATOS, "capas.json"), encoding="utf-8"))
    if isinstance(d, dict):
        d = d.get("capas") or list(d.values())
    return {c["id"]: c for c in d}


def features(c: dict, cid: str = ""):
    """Trozos por provincia si la capa los tiene; si no, el fichero entero si no es enorme."""
    fichero = os.path.join(RAIZ, str(c.get("fichero") or ""))
    if not os.path.exists(fichero):
        return []
    carpeta = c.get("carpeta")
    dir_carpeta = os.path.join(os.path.dirname(fichero), carpeta) if carpeta else None
    # capas.json no guarda `carpeta`: si el fichero es enorme y hay una carpeta partida a su lado
    # (datos/paradas-autobus/), se usan los trozos en vez de cargar 44 MB
    if not dir_carpeta and cid:
        cand = os.path.join(os.path.dirname(fichero), cid)
        if os.path.isdir(cand) and any(x.endswith(".geojson") for x in os.listdir(cand)):
            dir_carpeta = cand
    if dir_carpeta and os.path.isdir(dir_carpeta):
        out = []
        for f in sorted(os.listdir(dir_carpeta)):
            if not f.endswith(".geojson"):
                continue
            try:
                with open(os.path.join(dir_carpeta, f), encoding="utf-8") as fh:
                    out.extend(json.load(fh).get("features") or [])
            except Exception:
                continue
        if out:
            return out
    if os.path.getsize(fichero) > MAX_MB * 1024 * 1024:
        return []
    with open(fichero, encoding="utf-8") as fh:
        return json.load(fh).get("features") or []


def main() -> int:
    probar = "--probar" in sys.argv
    municipios: dict[str, dict[str, int]] = {}
    incluidas, saltadas = [], []
    for cid, c in capas().items():
        if c.get("tipo") == "wms" or not c.get("fichero"):
            continue
        feats = features(c, cid)
        if not feats:
            continue
        # el campo puede faltar en el primer punto (un emisario en el mar) y estar en el resto
        if not any("municipio" in (f.get("properties") or {}) for f in feats[:300]):
            saltadas.append(cid)
            continue
        n = 0
        for f in feats:
            m = (f.get("properties") or {}).get("municipio")
            if not m:
                continue
            clave = _norm(m)
            municipios.setdefault(clave, {})
            municipios[clave][cid] = municipios[clave].get(cid, 0) + 1
            n += 1
        if n:
            incluidas.append((cid, n))
    print(f"  {len(incluidas)} capas con municipio · {len(municipios)} municipios · "
          f"{len(saltadas)} capas sin campo municipio")
    print("  top:", sorted(incluidas, key=lambda x: -x[1])[:4])
    if probar:
        print("  Santander:", municipios.get("santander"))
        return 0
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump({"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "regla": "una entrada por municipio normalizado (sin tildes, minúsculas) y "
                            "capas que llevan el campo `municipio` en sus propiedades; las demás "
                            "no se cuentan aquí",
                   "capas": [x[0] for x in incluidas],
                   "municipios": municipios}, fh, ensure_ascii=False)
    print(f"  escrito {os.path.relpath(SALIDA, RAIZ)} "
          f"({os.path.getsize(SALIDA) / 1024:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
