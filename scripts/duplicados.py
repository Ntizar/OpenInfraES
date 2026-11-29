# -*- coding: utf-8 -*-
"""Detecta capas que enseñan lo mismo y dice con qué quedarse.

Regla: **acceso a todo, nada repetido**. Cuando dos capas son el mismo dato, se queda la de
fuente oficial y más reciente; la otra se retira del visor (el fichero no se borra).

    python scripts/duplicados.py
    python scripts/duplicados.py --json
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

# palabras que no distinguen un dato de otro
VACIAS = {"de", "del", "la", "el", "los", "las", "y", "en", "por", "para", "con", "sin",
          "nacional", "espana", "espana", "datos", "capa", "red", "mapa", "ign", "nap",
          "miteco", "mitma", "osm", "openstreetmap", "oficial", "fuente", "nuevo", "nueva"}


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "")
                   if unicodedata.category(c) != "Mn").lower()


def palabras(texto):
    return {p for p in re.findall(r"[a-z0-9]{3,}", sin_tildes(texto)) if p not in VACIAS}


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
    caps = json.load(open(os.path.join(DATOS, "capas.json"), encoding="utf-8"))["capas"]
    for c in caps:
        r = recibo(c.get("fichero"))
        c["_fuente"] = r.get("fuente") or r.get("origen")
        c["_fecha"] = r.get("descargado") or r.get("generado")
        c["_objetos"] = r.get("objetos") or r.get("features")
        c["_oficial"] = ("no" if "openstreetmap" in sin_tildes(str(c.get("organismo") or ""))
                        else "sí")

    pares = []
    for i in range(len(caps)):
        for j in range(i + 1, len(caps)):
            a, b = caps[i], caps[j]
            pa = palabras(a.get("etiqueta"))
            pb = palabras(b.get("etiqueta"))
            if not pa or not pb:
                continue
            comunes = pa & pb
            # dos palabras fuertes en común, o una si el resto coincide en el fichero/nombre
            if len(comunes) >= 2 or (len(comunes) == 1 and len(pa) <= 2 and len(pb) <= 2):
                pares.append((a, b, sorted(comunes)))

    if "--json" in sys.argv:
        print(json.dumps([{
            "a": {"id": a["id"], "etiqueta": a["etiqueta"], "organismo": a.get("organismo"),
                  "objetos": a["_objetos"], "fecha": a["_fecha"], "fichero": a.get("fichero")},
            "b": {"id": b["id"], "etiqueta": b["etiqueta"], "organismo": b.get("organismo"),
                  "objetos": b["_objetos"], "fecha": b["_fecha"], "fichero": b.get("fichero")},
            "comunes": com,
        } for a, b, com in pares], ensure_ascii=False, indent=1))
        return 0

    print(f"capas: {len(caps)} · parejas sospechosas: {len(pares)}\n")
    for a, b, com in pares:
        print(f"[{a.get('grupo')}] {a['etiqueta']}")
        print(f"    A: {a['id']:24s} {str(a.get('organismo'))[:28]:28s} "
              f"{str(a['_objetos'] or '?'):>9} obj  {str(a['_fecha'] or '?')[:10]}  {a.get('fichero')}")
        print(f"    B: {b['id']:24s} {str(b.get('organismo'))[:28]:28s} "
              f"{str(b['_objetos'] or '?'):>9} obj  {str(b['_fecha'] or '?')[:10]}  {b.get('fichero')}")
        print(f"    comparten: {', '.join(com)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
