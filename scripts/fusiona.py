#!/usr/bin/env python3
"""fusiona.py — Fusión de capas duplicadas o con datos en el mismo punto.

Regla: si dos capas enseñan lo mismo en el mismo sitio (misma geometría, distinto atributo),
se queda una con todos los campos. Si los geometries difieren pero los objetos coinciden por
proximidad (<tam km), se une por cercanía.

Uso:
    python3 scripts/fusiona.py --par masas-subterraneas miteco-agua-masas-aguasub-2005
    python3 scripts/fusiona.py --auto   # detecta y fusiona automáticamente los duplicados exactos
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import OrderedDict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

def cargar(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def guardar(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

def feats(gj):
    return gj.get("features", [])

def fusion_por_posicion(a, b):
    """Une B en A posición a posición. Requiere mismo nº de features."""
    fa, fb = feats(a), feats(b)
    if len(fa) != len(fb):
        raise ValueError(f"Nº de features distinto: {len(fa)} vs {len(fb)}")
    for xa, xb in zip(fa, fb):
        pa = xa.get("properties") or {}
        pb = xb.get("properties") or {}
        # A gana en conflicto de clave
        for k, v in pb.items():
            if k not in pa:
                pa[k] = v
    return a

def fusion_por_proximidad(a, b, tam_km=0.5):
    """Une B en A por proximidad (<tam_km). Cada feature de A busca la más cercana en B."""
    fa, fb = feats(a), feats(b)
    # Índice de B por celda
    tam_deg = tam_km / 111.0  # ~111 km por grado
    idx_b = {}
    for i, xb in enumerate(fb):
        g = xb.get("geometry") or {}
        coords = extraer_coords(g)
        if not coords:
            continue
        cx = sum(p[0] for p in coords) / len(coords)
        cy = sum(p[1] for p in coords) / len(coords)
        celda = (round(cx / tam_deg), round(cy / tam_deg))
        idx_b.setdefault(celda, []).append(i)

    for xa in fa:
        g = xa.get("geometry") or {}
        coords = extraer_coords(g)
        if not coords:
            continue
        cx = sum(p[0] for p in coords) / len(coords)
        cy = sum(p[1] for p in coords) / len(coords)
        celda = (round(cx / tam_deg), round(cy / tam_deg))
        mejor = None
        mejor_d = 1e9
        for dc in [(0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
            for j in idx_b.get((celda[0]+dc[0], celda[1]+dc[1]), []):
                xb = fb[j]
                gb = xb.get("geometry") or {}
                cb = extraer_coords(gb)
                if not cb:
                    continue
                bx = sum(p[0] for p in cb) / len(cb)
                by = sum(p[1] for p in cb) / len(cb)
                d = ((cx-bx)**2 + (cy-by)**2)**0.5
                if d < mejor_d:
                    mejor_d = d
                    mejor = j
        if mejor is not None and mejor_d < tam_deg:
            pa = xa.get("properties") or {}
            pb = fb[mejor].get("properties") or {}
            for k, v in pb.items():
                if k not in pa:
                    pa[k] = v
    return a

def extraer_coords(g):
    coords = []
    def walk(c):
        if isinstance(c, list):
            if c and isinstance(c[0], (int, float)):
                coords.append(c)
            else:
                for x in c:
                    walk(x)
    walk(g.get("coordinates", []))
    return coords

def nombre_fichero(capa_id):
    """Devuelve el fichero GeoJSON de una capa desde capas.json."""
    cj = cargar(os.path.join(DATOS, "capas.json"))
    caps = cj["capas"] if isinstance(cj, dict) and "capas" in cj else cj
    for c in caps:
        if c.get("id") == capa_id:
            return os.path.join(RAIZ, c.get("fichero", ""))
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--par", nargs=2, metavar=("A", "B"), help="Fusiona B en A (A se queda)")
    ap.add_argument("--auto", action="store_true", help="Detecta duplicados exactos y los fusiona")
    ap.add_argument("--tam", type=float, default=0.5, help="Radio de proximidad en km")
    args = ap.parse_args()

    if args.par:
        a_id, b_id = args.par
        fa, fb = nombre_fichero(a_id), nombre_fichero(b_id)
        if not fa or not fb:
            print(f"Capa no encontrada: {a_id if not fa else b_id}")
            sys.exit(1)
        gj_a, gj_b = cargar(fa), cargar(fb)
        na, nb = len(feats(gj_a)), len(feats(gj_b))
        if na == nb:
            resultado = fusion_por_posicion(gj_a, gj_b)
            print(f"Fusión por posición: {a_id}({na}) + {b_id}({nb}) -> {a_id}")
        else:
            resultado = fusion_por_proximidad(gj_a, gj_b, args.tam)
            print(f"Fusión por proximidad: {a_id}({na}) + {b_id}({nb}) -> {a_id}")
        guardar(fa, resultado)
        print(f"Escrito: {fa}")
        print(f"Capa {b_id} queda absorbida. Hay que quitarla de index.html y fuentes_visor.py.")

    elif args.auto:
        # Detectar pares con mismo nº de features y bbox similar
        cj = cargar(os.path.join(DATOS, "capas.json"))
        caps = cj["capas"] if isinstance(cj, dict) and "capas" in cj else cj
        from collections import defaultdict
        por_conteo = defaultdict(list)
        for c in caps:
            f = c.get("fichero")
            if f and os.path.exists(os.path.join(RAIZ, f)):
                try:
                    gj = cargar(os.path.join(RAIZ, f))
                    n = len(feats(gj))
                    por_conteo[n].append(c)
                except Exception:
                    pass
        fusionados = 0
        for n, cs in por_conteo.items():
            if n < 2 or len(cs) < 2:
                continue
            # Dentro del mismo conteo, buscar pares con bbox similar
            for i in range(len(cs)):
                for j in range(i+1, len(cs)):
                    a, b = cs[i], cs[j]
                    fa_path = os.path.join(RAIZ, a["fichero"])
                    fb_path = os.path.join(RAIZ, b["fichero"])
                    try:
                        gj_a, gj_b = cargar(fa_path), cargar(fb_path)
                    except Exception:
                        continue
                    bba = bbox(gj_a)
                    bbb = bbox(gj_b)
                    if bba and bbb and all(abs(x-y) < 0.05 for x, y in zip(bba, bbb)):
                        # Misma geometría: fusionar
                        resultado = fusion_por_posicion(gj_a, gj_b)
                        guardar(fa_path, resultado)
                        print(f"FUSIONADO: {a['id']} + {b['id']} -> {a['id']} ({n} feats)")
                        fusionados += 1
        print(f"Total fusionados: {fusionados}")

def bbox(gj):
    xs, ys = [], []
    for f in feats(gj):
        g = f.get("geometry") or {}
        coords = extraer_coords(g)
        if coords:
            xs += [p[0] for p in coords]
            ys += [p[1] for p in coords]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None

if __name__ == "__main__":
    main()