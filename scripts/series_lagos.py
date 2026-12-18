#!/usr/bin/env python3
"""Regenera las dos series históricas de revisión a partir de snapshots MITECO."""
import json
import math
import hashlib
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ANIOS = (2020, 2021, 2022, 2024)
FAMILIAS = ("fosforo-total", "grado-trofico")

def leer(p):
    return json.loads(p.read_text(encoding="utf-8"))

def generar(familia):
    grupos = defaultdict(lambda: defaultdict(list))
    urls, entradas = {}, {}
    for y in ANIOS:
        base = RAIZ / "datos" / f"miteco-agua-iasup-{familia}-{y}"
        raw = base.with_suffix(".geojson").read_bytes()
        recibo = leer(base.with_name(base.name + "_recibo.json"))
        fs = json.loads(raw)["features"]
        if (recibo["sha256"] != hashlib.sha256(raw).hexdigest()
                or recibo["features"] != len(fs) or recibo["organismo"] != "MITECO"
                or recibo["licencia"] != "Reutilización Ley 37/2007 con atribución"
                or not recibo["url"].startswith("https://gis.miteco.gob.es/")):
            raise ValueError(f"Revisar procedencia de {base}")
        urls[y] = recibo["url"]
        entradas[y] = len(fs)
        for f in fs:
            p, g = f.get("properties") or {}, f.get("geometry") or {}
            v = p.get("promediode")
            if not all(p.get(k) for k in ("cod_estacion", "cod_parame", "unidades")):
                continue
            if type(v) not in (int, float) or not math.isfinite(v) or g.get("type") != "Point":
                continue
            grupos[tuple(str(p[k]) for k in ("cod_estacion", "cod_parame", "unidades"))][y].append(f)
    salida = []
    for (estacion, parametro, unidad), m in grupos.items():
        if len(m) < 2 or any(len(a) != 1 for a in m.values()):
            continue
        ys = sorted(m)
        ultimo = m[ys[-1]][0]
        x, y = ultimo["geometry"]["coordinates"][:2]
        if any(math.hypot((a[0]["geometry"]["coordinates"][0]-x)*math.cos(math.radians(y)),
                          a[0]["geometry"]["coordinates"][1]-y)*111195 > 100 for a in m.values()):
            continue
        p = {"nombre": estacion+" · "+parametro, "cod_estacion": estacion,
             "cod_parame": parametro, "unidades": unidad,
             "anios_disponibles": ", ".join(map(str, ys)), "n_observaciones": len(ys)}
        for anio in ys:
            a = m[anio][0]["properties"]
            p[f"valor_{anio}"] = a["promediode"]
            if a.get("valoracion") is not None:
                p[f"valoracion_{anio}"] = a["valoracion"]
            p[f"url_fuente_{anio}"] = urls[anio]
        p["variacion_ultimo_primero"] = p[f"valor_{ys[-1]}"]-p[f"valor_{ys[0]}"]
        p["periodo_variacion"] = f"{ys[0]}–{ys[-1]}"
        salida.append({"type": "Feature", "geometry": ultimo["geometry"], "properties": p})
    salida.sort(key=lambda f: f["properties"]["nombre"])
    return {"type": "FeatureCollection", "features": salida}, {
        "titulo": "Serie histórica "+familia, "editor": "MITECO",
        "fuente": "MITECO · derivación OpenInfraES",
        "licencia": "Reutilización Ley 37/2007 con atribución",
        "fuentes": urls, "objetos": len(salida), "entradas": entradas,
        "metodo": "Cruce exacto estación, parámetro, unidad; mínimo dos años, sin duplicados por año y distancia a última coordenada <=100 m. Sin interpolación.",
        "estado": "derivación de las capas anuales"}

def indice(familia):
    geo, meta = generar(familia)
    filas = []
    for f in geo["features"]:
        p = f["properties"]
        filas.append([p["cod_estacion"], p["cod_parame"], p["unidades"],
                      [p.get(f"valor_{a}") for a in ANIOS]])
    return dict(meta, anios=ANIOS, columnas=["estacion", "parametro", "unidad", "valores"], series=filas)


if __name__ == "__main__":
    for familia in FAMILIAS:
        destino = RAIZ / "indicadores" / f"series-{familia}.json"
        data = indice(familia)
        print(familia, data["objetos"])
        raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        if "--check" in sys.argv:
            if destino.read_text(encoding="utf-8") != raw:
                raise SystemExit(f"Regenerar {destino}")
        else:
            with tempfile.NamedTemporaryFile(dir=destino.parent, delete=False) as t:
                t.write(raw.encode())
            Path(t.name).replace(destino)
