# -*- coding: utf-8 -*-
"""fusion.py — familias de capas, procedencia y solapes.

El visor tiene capas de fuentes distintas que describen el mismo objeto (la misma masa de agua,
el mismo tramo de costa, la misma red de estaciones) con atributos distintos. Este script no
borra ninguna: las agrupa en familias y deja escrito, para cada capa, de que fuente viene, de
que fecha es y con que licencia se publica.

Salida: datos/fusion.json

    {
      "fecha": "...",
      "total_capas": 257,
      "total_familias": 40,
      "capas_en_familia": 120,
      "duplicados_exactos": [...],
      "familias": [
        {"id":"f001", "entidad":"...", "capas":[
           {"id":"...", "label":"...", "n":6256, "fuente":"...", "fecha":"...",
            "licencia":"...", "url":"...", "tipo":"poligono"}
        ]}
      ]
    }

Criterio de familia:
  * misma geometria: mismo numero de objetos (±2%) y misma bbox (±0,05°).
  * mismo tema: las 3 primeras palabras significativas del titulo.
Los duplicados exactos (misma geometria y mismo titulo) se marcan aparte: el validador avisa.

    python3 scripts/fusion.py
"""
from __future__ import annotations

import datetime
import json
import os
import re
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
INDEX = os.path.join(RAIZ, "index.html")
HOY = datetime.date.today().isoformat()

STOP = {"de", "la", "las", "el", "los", "a", "en", "por", "para", "con", "y", "del", "al",
        "una", "un", "sobre", "segun", "que", "i", "z", "los", "las"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"q?20\d\d", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def sig(s, n=3):
    return " ".join([w for w in norm(s).split() if w not in STOP][:n])


def leer_capas():
    html = open(INDEX, encoding="utf-8").read()
    ini = html.index("const CAPAS = [")
    fin = html.index("\n];", ini)
    bloque = html[ini:fin]
    salida = []
    for m in re.finditer(r'id:"([a-z0-9\-_]+)"', bloque):
        trozo = bloque[m.end():m.end() + 700]
        lab = re.search(r'label:"([^"]+)"', trozo)
        gru = re.search(r'grupo:"([^"]+)"', trozo)
        tip = re.search(r'tipo:"([^"]+)"', trozo)
        salida.append({"id": m.group(1), "label": lab.group(1) if lab else m.group(1),
                       "grupo": gru.group(1) if gru else "", "tipo": tip.group(1) if tip else ""})
    return salida


def datos_de(c):
    ruta = os.path.join(DATOS, c["id"] + "_recibo.json")
    d = {}
    if os.path.exists(ruta):
        try:
            d = json.load(open(ruta, encoding="utf-8"))
        except Exception:
            d = {}
    if not d:
        # sin recibo: al menos el conteo y el titulo, para no romper la familia
        return {"n": None, "bbox": None, "fuente": "sin recibo", "fecha": "", "licencia": "", "url": ""}
    return {
        "n": d.get("features"),
        "bbox": d.get("bbox"),
        "fuente": d.get("fuente") or d.get("organismo") or "",
        "fecha": d.get("fecha") or "",
        "licencia": d.get("licencia") or "",
        "url": d.get("url") or "",
    }


def mismo_geo(a, b):
    if not a["n"] or not b["n"]:
        return False
    if abs(a["n"] - b["n"]) > max(2, 0.02 * max(a["n"], b["n"])):
        return False
    ba, bb = a["bbox"], b["bbox"]
    if not ba or not bb or len(ba) != 4 or len(bb) != 4:
        return False
    return all(abs(x - y) <= 0.05 for x, y in zip(ba, bb))


def main():
    capas = leer_capas()
    for c in capas:
        c.update(datos_de(c))
    n = len(capas)
    padre = list(range(n))

    def find(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            padre[rb] = ra

    for i in range(n):
        for j in range(i + 1, n):
            if mismo_geo(capas[i], capas[j]) or (sig(capas[i]["label"]) == sig(capas[j]["label"]) and sig(capas[i]["label"])):
                union(i, j)

    grupos = {}
    for i in range(n):
        grupos.setdefault(find(i), []).append(capas[i])

    familias = []
    duplicados = []
    for k, g in grupos.items():
        if len(g) < 2:
            continue
        g.sort(key=lambda x: (x["n"] or 0), reverse=True)
        entidad = min((x["label"] for x in g), key=len)
        familias.append({
            "id": "f%03d" % (len(familias) + 1),
            "entidad": entidad,
            "capas": [{
                "id": x["id"], "label": x["label"], "grupo": x["grupo"], "tipo": x["tipo"],
                "n": x["n"], "fuente": x["fuente"], "fecha": x["fecha"],
                "licencia": x["licencia"], "url": x["url"],
            } for x in g],
        })
        # duplicado exacto: misma geometria y mismo titulo normalizado (4 palabras)
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                if (mismo_geo(g[i], g[j]) and sig(g[i]["label"], 4) == sig(g[j]["label"], 4)
                        and set(re.findall(r"\d+", g[i]["label"])) == set(re.findall(r"\d+", g[j]["label"]))):
                    duplicados.append({"a": g[i]["id"], "b": g[j]["id"],
                                       "n": g[i]["n"], "entidad": g[i]["label"]})

    familias.sort(key=lambda f: -len(f["capas"]))
    salida = {
        "fecha": HOY,
        "total_capas": n,
        "total_familias": len(familias),
        "capas_en_familia": sum(len(f["capas"]) for f in familias),
        "duplicados_exactos": duplicados,
        "familias": familias,
    }
    with open(os.path.join(DATOS, "fusion.json"), "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=False, indent=1)
    print("capas %d; familias %d; capas agrupadas %d; duplicados exactos %d" %
          (n, len(familias), salida["capas_en_familia"], len(duplicados)))
    for f in familias[:8]:
        print("  ", f["entidad"], "->", len(f["capas"]), "capas")


if __name__ == "__main__":
    main()
