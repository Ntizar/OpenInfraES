# -*- coding: utf-8 -*-
"""Audita el catálogo del visor: qué datos hay y no se ven, y qué se ve dos veces.

Regla del proyecto: **todo lo que hay se puede ver, y nada se repite**. Cuando dos capas enseñan
lo mismo, se queda la de fuente oficial y más reciente y la otra se esconde (no se borra el dato).

    python scripts/auditar_capas.py
    python scripts/auditar_capas.py --json > /tmp/auditoria.json
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

BLOQUE = re.compile(r'\{\s*id:"([^"]+)"(.*?)\n\s*\},?\n', re.S)


def capas_del_visor():
    """El inventario sale de datos/capas.json (lo genera catalogo_ia.py desde index.html).

    Parsear el HTML a mano con regex falla: hay capas con funciones dentro (`filtro: f => {...}`)
    y los bloques anidados rompen cualquier conteo de llaves.
    """
    d = json.load(open(os.path.join(DATOS, "capas.json"), encoding="utf-8"))
    caps = d["capas"] if isinstance(d, dict) and "capas" in d else d
    return [{"id": c.get("id"), "label": c.get("etiqueta"), "grupo": c.get("grupo"),
             "tipo": c.get("tipo"), "fichero": c.get("fichero"),
             "on": bool(c.get("on")), "oficial": c.get("oficial"),
             "organismo": c.get("organismo")} for c in caps]


def ficheros_de_datos():
    fuera = []
    for raiz, _, nombres in os.walk(DATOS):
        for n in nombres:
            if not n.endswith(".geojson"):
                continue
            p = os.path.join(raiz, n)
            recibo = p.replace(".geojson", "_recibo.json")
            fuente = None
            if os.path.exists(recibo):
                try:
                    fuente = (json.load(open(recibo, encoding="utf-8")).get("fuente")
                              or json.load(open(recibo, encoding="utf-8")).get("origen"))
                except Exception:
                    pass
            fuera.append({
                "fichero": os.path.relpath(p, RAIZ).replace(os.sep, "/"),
                "mb": round(os.path.getsize(p) / 1048576, 2),
                "fuente": fuente,
            })
    return sorted(fuera, key=lambda x: -x["mb"])


def partes_del_visor():
    """Resuelve los índices declarados y rechaza rutas repetidas o ausentes."""
    if __package__:
        from .catalogo_ia import _parsea_visor
    else:
        from catalogo_ia import _parsea_visor
    archivos = {}
    for cid, capa in _parsea_visor().items():
        carpeta = capa.get("carpeta")
        if not carpeta:
            continue
        with open(os.path.join(RAIZ, carpeta, "index.json"), encoding="utf-8") as f:
            idx = json.load(f)
        if idx["capa"] != cid or sum(p["n"] for p in idx["partes"]) != idx["total"]:
            raise ValueError(f"{cid}: índice incoherente")
        slugs = set()
        for p in idx["partes"]:
            ruta = carpeta + "/" + p["fichero"]
            if ruta in archivos or p["slug"] in slugs:
                raise ValueError(f"{cid}: parte repetida {ruta}")
            if not os.path.isfile(os.path.join(RAIZ, ruta)):
                raise ValueError(f"{cid}: falta {ruta}")
            slugs.add(p["slug"])
            archivos[ruta] = cid
    return archivos


def main() -> int:
    capas = capas_del_visor()
    fich = ficheros_de_datos()
    por_fichero = defaultdict(list)
    for c in capas:
        if c["fichero"]:
            por_fichero[c["fichero"]].append(c)

    # 1) ficheros que existen y ninguna capa enseña
    partes = partes_del_visor()
    huerfanos = [f for f in fich if f["fichero"] and f["fichero"] not in por_fichero and f["fichero"] not in partes]
    # 2) un mismo fichero en dos capas = el mismo dato dos veces
    repetidos = {k: v for k, v in por_fichero.items() if len(v) > 1}
    # 3) capas que declaran un fichero que no existe
    rotas = [c for c in capas if c["fichero"] and not os.path.exists(os.path.join(RAIZ, c["fichero"]))]
    # 4) posible duplicado temático: mismo grupo y etiquetas que comparten 2 palabras fuertes
    tematicos = []
    por_grupo = defaultdict(list)
    for c in capas:
        por_grupo[c["grupo"]].append(c)
    for grupo, lista in por_grupo.items():
        for i in range(len(lista)):
            for j in range(i + 1, len(lista)):
                a = set(re.findall(r"[a-záéíóúñ]{4,}", (lista[i]["label"] or "").lower()))
                b = set(re.findall(r"[a-záéíóúñ]{4,}", (lista[j]["label"] or "").lower()))
                if len(a & b) >= 2:
                    tematicos.append({"grupo": grupo, "a": lista[i]["label"], "b": lista[j]["label"]})

    res = {
        "capas": len(capas),
        "ficheros": len(fich),
        "huerfanos": huerfanos, "partes": len(partes),
        "repetidos": [{"fichero": k, "capas": [x["id"] for x in v]} for k, v in repetidos.items()],
        "rotas": [c["id"] for c in rotas],
        "tematicos": tematicos,
    }
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0

    print(f"capas en el visor: {res['capas']} · ficheros de datos: {res['ficheros']}")
    print(f"\n== ARCHIVOS SIN REFERENCIA DIRECTA O POR PARTES ({len(huerfanos)})")
    for f in huerfanos:
        print(f"   {f['mb']:>7.2f} MB  {f['fichero']}   [{f['fuente'] or 'sin fuente en el recibo'}]")
    print(f"\n== EL MISMO FICHERO EN DOS CAPAS ({len(repetidos)})")
    for k, v in repetidos.items():
        print(f"   {k}: {[x['id'] for x in v]}")
    print(f"\n== CAPAS QUE APUNTAN A UN FICHERO QUE NO ESTÁ ({len(rotas)})")
    for c in rotas:
        print(f"   {c['id']} -> {c['fichero']}")
    print(f"\n== POSIBLES DUPLICADOS POR TEMA ({len(tematicos)})")
    for d in tematicos:
        print(f"   [{d['grupo']}] {d['a']}  <->  {d['b']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
