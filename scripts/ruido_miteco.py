# -*- coding: utf-8 -*-
"""Isófonas de los mapas estratégicos de ruido (MITECO), para Lden y Ln.

Lo que el MITECO publica en abierto son las **curvas isófonas** de cada aglomeración (ciudades
grandes), no un ráster de ruido ni el nivel de cada fachada. Se incluyen tal cual, diciendo lo que
son: el nivel a partir del cual estás dentro de esa curva. El mapa solo trae isófonas de 55 dB o
más (por debajo no se publica).

El WFS devuelve 13.950 curvas por capa y cada una puede traer miles de vértices: se piden por
páginas (`startIndex`) y se simplifican con Douglas-Peucker para que la capa quepa en unos MB.
El progreso se guarda página a página, así que si se corta se reanuda.

    python scripts/ruido_miteco.py --probar
    python scripts/ruido_miteco.py --tipo lden
    python scripts/ruido_miteco.py --tipo ln
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
BASE = ("https://gis.miteco.gob.es/geoserver/evaluacionambiental/ows?service=WFS&version=2.0.0"
        "&request=GetFeature&typeNames=evaluacionambiental:mer_aglomeracion_{tipo}"
        "&outputFormat=application/json&sortBy=localid")
PAGINA = 400
TOLERANCIA = 0.0018          # ~200 m: las isófonas son curvas suaves


def dp(puntos, tol):
    """Douglas-Peucker sobre una lista de [x, y]."""
    if len(puntos) < 3:
        return puntos
    (x1, y1), (x2, y2) = puntos[0], puntos[-1]
    dx, dy = x2 - x1, y2 - y1
    norma = math.hypot(dx, dy)
    peor, idx = -1.0, 0
    for i in range(1, len(puntos) - 1):
        x0, y0 = puntos[i]
        if norma == 0:
            d = math.hypot(x0 - x1, y0 - y1)
        else:
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / norma
        if d > peor:
            peor, idx = d, i
    if peor <= tol:
        return [puntos[0], puntos[-1]]
    izq = dp(puntos[:idx + 1], tol)
    der = dp(puntos[idx:], tol)
    return izq[:-1] + der


def simplifica(geom):
    if not geom:
        return None
    t = geom.get("type")
    c = geom.get("coordinates") or []
    if t == "LineString":
        if len(c) < 2:
            return None
        s = dp(c, TOLERANCIA)
        return {"type": "LineString", "coordinates": s} if len(s) >= 2 else None
    if t == "MultiLineString":
        salida = []
        for linea in c:
            if len(linea) < 2:
                continue
            s = dp(linea, TOLERANCIA)
            if len(s) >= 2:
                salida.append(s)
        if not salida:
            return None
        return {"type": "MultiLineString", "coordinates": salida}
    return None


def paginas(url, destino, probar):
    """Descarga página a página en destino.jsonl (reanudable) y devuelve el número de curvas."""
    hechas, total = 0, None
    if os.path.exists(destino):
        with open(destino, encoding="utf-8") as fh:
            hechas = sum(1 for _ in fh)
        print(f"  reanudando en {hechas} curvas ya bajadas", flush=True)
    with open(destino, "a", encoding="utf-8") as fh:
        while total is None or hechas < total:
            u = f"{url}&count={PAGINA}&startIndex={hechas}"
            for intento in range(3):
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "OpenInfraES"})
                    with urllib.request.urlopen(req, timeout=180) as r:
                        d = json.loads(r.read())
                    break
                except Exception as e:
                    if intento == 2:
                        raise
                    print(f"    reintento {intento + 1}: {type(e).__name__}", flush=True)
                    time.sleep(3 * (intento + 1))
            if total is None:
                total = int(d.get("totalFeatures") or 0)
                print(f"  total: {total} curvas", flush=True)
            feats = d.get("features") or []
            if not feats:
                break
            for f in feats:
                g = simplifica(f.get("geometry"))
                if not g:
                    continue
                p = f.get("properties") or {}
                fh.write(json.dumps({
                    "type": "Feature", "geometry": g,
                    "properties": {
                        "nivel": p.get("lden") if p.get("lden") is not None else p.get("ldn"),
                        "tipo_emision": (p.get("tipo_emiso") or "").strip() or None,
                        "aglomeracion": (p.get("zip_origen") or p.get("agl_aglomi") or "").strip() or None,
                        "fase": (p.get("fase_end") or "").strip() or None,
                    },
                }, ensure_ascii=False, separators=(",", ":")) + "\n")
            hechas += len(feats)
            if probar and hechas >= 800:
                break
            if hechas % 2000 < PAGINA:
                print(f"    {hechas}/{total}", flush=True)
    return hechas


def main() -> int:
    probar = "--probar" in sys.argv
    tipos = ["lden", "ln"] if "--tipo" not in sys.argv else [sys.argv[sys.argv.index("--tipo") + 1]]
    tmp = os.environ.get("TMPDIR") or "/tmp"
    for tipo in tipos:
        print(f"\n=== {tipo}")
        url = BASE.format(tipo=tipo)
        parcial = os.path.join(tmp, f"ruido_{tipo}.jsonl")
        t0 = time.time()
        n = paginas(url, parcial, probar)
        print(f"  {n} curvas en {time.time() - t0:.0f}s", flush=True)
        if probar:
            continue
        feats, niveles, agl = [], {}, set()
        with open(parcial, encoding="utf-8") as fh:
            for linea in fh:
                f = json.loads(linea)
                if f["properties"].get("nivel") is None:
                    continue
                feats.append(f)
                niveles[f["properties"]["nivel"]] = niveles.get(f["properties"]["nivel"], 0) + 1
                if f["properties"].get("aglomeracion"):
                    agl.add(f["properties"]["aglomeracion"])
        salida = os.path.join(DATOS, f"ruido_{tipo}.geojson")
        with open(salida, "w", encoding="utf-8") as fh:
            json.dump({"type": "FeatureCollection", "features": feats}, fh,
                      ensure_ascii=False, separators=(",", ":"))
        with open(salida.replace(".geojson", "_recibo.json"), "w", encoding="utf-8") as fh:
            json.dump({
                "capa": f"ruido_{tipo}",
                "fuente": f"MITECO · Mapas Estratégicos de Ruido, aglomeraciones ({tipo})",
                "endpoint": url,
                "licencia": "CC BY 4.0",
                "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "objetos": len(feats),
                "por_nivel": dict(sorted(niveles.items())),
                "aglomeraciones": len(agl),
                "simplificado": f"Douglas-Peucker {TOLERANCIA}° (~200 m)",
                "regla": ("curvas isófonas tal como las publica el MITECO: el nivel es el de la "
                          "curva, no el de cada edificio. Por debajo de 55 dB no hay curvas "
                          "publicadas, así que la ausencia de curva no significa silencio."),
            }, fh, ensure_ascii=False, indent=1)
        print(f"  escrito {os.path.relpath(salida, RAIZ)} "
              f"({os.path.getsize(salida) / 1048576:.1f} MB) · niveles {dict(sorted(niveles.items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
