#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simplifica en streaming un GeoJSON FeatureCollection enorme (sin cargarlo entero).

Uso: simplificar_stream.py <entrada.geojson> <salida.geojson> <tolerancia> <base>
Lee feature a feature con raw_decode sobre un buffer deslizante, aplica Douglas-Peucker
(simplificar.py) y actualiza el recibo (<base>_recibo.json).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simplificar import simplificar_geom, contar_coords

entrada, salida, tol, base = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

dec = json.JSONDecoder()
CH = 32 * 1024 * 1024

def iter_features(path):
    f = open(path, encoding="utf-8")
    buf = f.read(CH)
    i = buf.find('"features"')
    i = buf.find("[", i) + 1
    while True:
        while i < len(buf) and buf[i] in " \n\r\t,":
            i += 1
        if i >= len(buf):
            more = f.read(CH)
            if not more:
                return
            buf, i = buf[i:] + more, 0
            continue
        try:
            obj, j = dec.raw_decode(buf, i)
        except json.JSONDecodeError:
            more = f.read(CH)
            if not more:
                return
            buf, i = buf[i:] + more, 0
            continue
        yield obj
        i = j

n = va = vd = 0
with open(salida, "w", encoding="utf-8") as g:
    g.write('{"type":"FeatureCollection","features":[')
    first = True
    for f in iter_features(entrada):
        geom = f.get("geometry")
        if geom:
            try:
                va += contar_coords(geom.get("coordinates"))
                f["geometry"] = simplificar_geom(geom, tol)
                vd += contar_coords(f["geometry"].get("coordinates"))
            except Exception:
                pass
        if not first:
            g.write(",")
        g.write(json.dumps(f, ensure_ascii=False, separators=(",", ":")))
        first = False
        n += 1
    g.write("]}")

mb = os.path.getsize(salida) / 1024 / 1024
print(f"{base}: {n} features | {va} -> {vd} vertices (-{100*(1-vd/va) if va else 0:.1f}%) | {mb:.1f} MB")
rp = os.path.join(DATOS, base + "_recibo.json")
if os.path.exists(rp):
    r = json.load(open(rp, encoding="utf-8"))
    r["features"] = n
    r["bytes"] = os.path.getsize(salida)
    r["nota"] = (r.get("nota") or "") + f" · geometría simplificada Douglas-Peucker tol={tol} ({va}->{vd} vértices)"
    json.dump(r, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)