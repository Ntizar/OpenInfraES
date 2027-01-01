# -*- coding: utf-8 -*-
"""insertar_capas.py — mete las capas de `datos/capas_auto.json` en `const CAPAS`.

El visor y los validadores (`esquema_campos.py`, `validar.py`, `fuentes_visor.py`) leen el array
literal de `visor-inventario.js`. Por eso las capas nuevas se insertan ahi, con claves sin comillas como
el resto, y no en un JSON cargado por fetch.

    python3 scripts/insertar_capas.py            # inserta las que falten
    python3 scripts/insertar_capas.py --probar    # dice cuantas entrarian, sin escribir
"""
from __future__ import annotations

import json
import os
import sys

if __package__:
    from .lectura_capas import leer_inventario, insertar
else:
    from lectura_capas import leer_inventario, insertar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "visor-inventario.js")
AUTO = os.path.join(RAIZ, "datos", "capas_auto.json")


def js(v):
    return json.dumps(v, ensure_ascii=False)


def objeto(c):
    partes = []
    for k, v in c.items():
        if k in ("campos", "etiquetas") and isinstance(v, dict):
            dentro = ",".join("%s:%s" % (kk, js(vv)) for kk, vv in v.items())
            partes.append("%s:{%s}" % (k, dentro))
        else:
            partes.append("%s:%s" % (k, js(v)))
    return "{" + ",".join(partes) + "}"


def main():
    probar = "--probar" in sys.argv
    auto = json.load(open(AUTO, encoding="utf-8"))
    html = open(INDEX, encoding="utf-8").read()
    inventario = leer_inventario(html)
    existentes = {c["id"] for c in inventario.filas}
    # Fuentes conservadas como archivo, pero redundantes con las capas publicadas.
    retiradas = {
        "miteco-agua-canales", "miteco-agua-estado-masas-aguasub-2027-global",
        "miteco-agua-estado-masas-aguasub-2027-qui", "miteco-agua-estado-quim-masas-aguasub-2021",
        "miteco-agua-estado-quim-masas-aguaspf-2021-a",
    }
    nuevas = [c for c in auto if c["id"] not in existentes and c["id"] not in retiradas]
    print("auto: %d; ya en el visor: %d; nuevas: %d" % (len(auto), len(auto) - len(nuevas), len(nuevas)))
    if probar or not nuevas:
        for c in nuevas[:5]:
            print("  +", c["id"], "|", c["grupo"], "|", c["label"])
        return
    trozos = [objeto(c) for c in nuevas]
    html = insertar(html, inventario, trozos)
    with open(INDEX, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("insertadas %d; CAPAS ahora %d" % (len(nuevas), len(existentes) + len(nuevas)))


if __name__ == "__main__":
    main()
