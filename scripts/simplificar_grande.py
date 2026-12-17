#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simplifica un GeoJSON enorme en streaming (una feature por línea de un JSONL).

Uso: simplificar_grande.py <jsonl> <salida.geojson> <tolerancia> <base>
Reescribe el GeoJSON final simplificado y actualiza el recibo (<base>_recibo.json).
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from simplificar import simplificar_geom, contar_coords

jsonl, salida, tol, base = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

n = 0
va = vd = 0
with open(salida, "w", encoding="utf-8") as g:
    g.write('{"type":"FeatureCollection","features":[')
    first = True
    for line in open(jsonl, encoding="utf-8"):
        if not line.strip():
            continue
        f = json.loads(line)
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