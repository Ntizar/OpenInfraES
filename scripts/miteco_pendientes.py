# -*- coding: utf-8 -*-
"""miteco_pendientes.py — las capas que faltan del índice del MITECO.

`scripts/miteco_seleccion.json` es el índice curado de colecciones del GeoServidor del MITECO
(174). `miteco_catalogo.py` dejó 143 descargadas y 31 pendientes: las que no cabían en su
presupuesto (simplifica con un filtro de distancia y corta a 7 MB).

Esto baja las pendientes con Douglas-Peucker de verdad y una regla nueva: un anillo que
colapsa (menos de 3 vértices tras simplificar) se tira ENTERO en vez de dejar la geometría
entera como estaba — que era lo que hacía gordo el fichero y hacía que subir la tolerancia
empeorara el tamaño.

    python3 scripts/miteco_pendientes.py                 # todas las pendientes, de menor a mayor
    python3 scripts/miteco_pendientes.py --solo agua:zonas_vulnerables_2019
    python3 scripts/miteco_pendientes.py --tope 3        # prueba rápida
"""
from __future__ import annotations

import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import miteco_catalogo as MC  # noqa: E402  (paginas, limpiar_props, campos_y_titulo, ...)
from simplificar import dp  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SELECCION = os.path.join(RAIZ, "scripts", "miteco_seleccion.json")
BASE = "https://gis.miteco.gob.es/geoserver/ogc/features/v1"
HOY = datetime.date.today().isoformat()
MAX_BYTES = 7_000_000
TOPE_ESTIMADO = 4_000_000
TOLS = (0.0002, 0.0003, 0.0005, 0.0008, 0.001, 0.002, 0.003, 0.005, 0.01, 0.02)


def _ring(r, tol):
    """Anillo -> anillo simplificado (5 dec) o None si colapsa."""
    if len(r) < 4:
        return None
    cerrado = r[0][0] == r[-1][0] and r[0][1] == r[-1][1]
    abierto = r[:-1] if cerrado else r
    s = dp([[p[0], p[1]] for p in abierto], tol)
    if len(s) < 3:
        return None
    s = [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in s]
    if s[0] != s[-1]:
        s.append(s[0])
    return s


def _linea(l, tol):
    s = dp([[p[0], p[1]] for p in l], tol)
    if len(s) < 2:
        return None
    return [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in s]


def simplifica(g, tol):
    """Devuelve (geometria | None, poligonos_colapsados). None = se descarta el objeto."""
    t = g.get("type")
    c = g.get("coordinates")
    if not c:
        return None, 0
    if t == "Point":
        return {"type": "Point", "coordinates": [round(float(c[0]), 5), round(float(c[1]), 5)]}, 0
    if t == "MultiPoint":
        return {"type": "MultiPoint", "coordinates": [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in c]}, 0
    if t == "LineString":
        s = _linea(c, tol)
        return ({"type": t, "coordinates": s} if s else None), 0
    if t == "MultiLineString":
        ls = [x for x in (_linea(l, tol) for l in c) if x]
        return ({"type": t, "coordinates": ls} if ls else None), 0
    if t == "Polygon":
        ext = _ring(c[0], tol)
        if ext is None:
            return None, 1
        agujeros = [h for h in (_ring(r, tol) for r in c[1:]) if h]
        return {"type": "Polygon", "coordinates": [ext] + agujeros}, 0
    if t == "MultiPolygon":
        polys, colapsados = [], 0
        for poly in c:
            ext = _ring(poly[0], tol)
            if ext is None:
                colapsados += 1
                continue
            agujeros = [h for h in (_ring(r, tol) for r in poly[1:]) if h]
            polys.append([ext] + agujeros)
        if not polys:
            return None, colapsados
        return {"type": "MultiPolygon", "coordinates": polys}, colapsados
    return g, 0


def pide(u, intentos=3):
    for i in range(intentos):
        try:
            req = urllib.request.Request(u, headers={
                "User-Agent": "OpenInfraES/1.0 (+https://ntizar.github.io/OpenInfraES/)",
                "Accept": "application/geo+json, application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(2 * (i + 1))


def muestra(cid, n=12):
    u = "%s/collections/%s/items?limit=%d&f=json" % (BASE, urllib.parse.quote(cid), n)
    return pide(u).get("features", [])


class NoEntra(RuntimeError):
    """La capa no cabe en el presupuesto ni con la tolerancia más gruesa: se mira y no se baja."""


def estimaciones(feats, total):
    """[(tol, bytes estimados)] de la muestra, de tolerancia fina a gruesa."""
    props = [MC.limpiar_props(f.get("properties", {})) for f in feats]
    pb = sum(len(json.dumps(p, ensure_ascii=False, separators=(",", ":"))) for p in props)
    escala = total / max(1, len(feats))
    out = []
    for tol in TOLS:
        gb = 0
        for f in feats:
            g = f.get("geometry")
            if not g:
                continue
            s, _ = simplifica(g, tol)
            if s:
                gb += len(json.dumps(s, separators=(",", ":")))
        out.append((tol, (pb + gb) * escala))
    return out


def elige_tol(feats, total):
    """La menor tol con la que la muestra estima por debajo del tope; si no, NoEntra."""
    ult = None
    for tol, est in estimaciones(feats, total):
        ult = est
        print("      tol %.4g -> ~%.1f MB" % (tol, est / 1e6), flush=True)
        if est <= TOPE_ESTIMADO:
            return tol
    raise NoEntra("no entra: ni con tol %.4g estima %.1f MB (tope %.0f MB)"
                  % (TOLS[-1], (ult or 0) / 1e6, TOPE_ESTIMADO / 1e6))


def procesar(c, tol_forzada=None):
    cid = c["coleccion"]
    clave = c["id"]
    ruta = os.path.join(DATOS, clave + ".geojson")
    rrec = os.path.join(DATOS, clave + "_recibo.json")
    if os.path.exists(ruta) and os.path.exists(rrec):
        return "ya estaba", 0
    print("== %s (%s)" % (clave, cid), flush=True)
    # 12 objetos de muestra: sirven para estimar la tolerancia y para el tamaño de página
    sm = muestra(cid)
    if not sm:
        raise RuntimeError("muestra vacia")
    avgb = sum(len(json.dumps(f)) for f in sm) / len(sm)
    if tol_forzada:
        tol = tol_forzada
        print("      tolerancia forzada: %.4g" % tol, flush=True)
    else:
        total0 = pide("%s/collections/%s/items?limit=1&f=json" % (BASE, urllib.parse.quote(cid))).get("numberMatched")
        if not total0:
            raise RuntimeError("sin numberMatched")
        tol = elige_tol(sm, int(total0))
        print("      tolerancia elegida: %.4g" % tol, flush=True)
    # Página de ~3 MB de JSON (entre 25 y 400 objetos): más y la VM sufre (sin swap);
    # menos y un geoservicio lento tarda una eternidad en 10.000 objetos.
    lpag = 25 if avgb >= 120_000 else max(25, min(400, int(3_000_000 / max(avgb, 1))))
    print("      pagina: %d objetos (~%.1f KB/objeto)" % (lpag, avgb / 1000), flush=True)

    tmp = ruta + ".tmp"
    fh = open(tmp, "w", encoding="utf-8")
    fh.write('{"type":"FeatureCollection","features":[')
    primero = True
    n = 0
    descartados = 0
    colapsados = 0
    total = None
    props0 = None
    # bbox en cuatro variables, no en listas: con 5 millones de vertices, dos listas de
    # floats se comen la RAM (la VM no tiene swap y el proceso muere a mitad de capa).
    bbox = [float("inf"), float("inf"), float("-inf"), float("-inf")]

    def walk(z):
        if isinstance(z, (int, float)):
            return
        if z and isinstance(z[0], (int, float)):
            x, y = z[0], z[1]
            if x < bbox[0]: bbox[0] = x
            if y < bbox[1]: bbox[1] = y
            if x > bbox[2]: bbox[2] = x
            if y > bbox[3]: bbox[3] = y
        else:
            for q in z:
                walk(q)

    # Lotes acotados por bytes (arriba): una página de 1.000 objetos de masas_aguasub_2027
    # son ~19 MB de JSON → >1,5 GB en objetos de Python → OOM (VM 3,9 GB sin swap).
    for lote, tot in MC.paginas(cid, limite=lpag):
        total = tot
        for f in lote:
            g = f.get("geometry")
            if not g:
                descartados += 1
                continue
            s, col = simplifica(g, tol)
            colapsados += col
            if not s:
                descartados += 1
                continue
            p = MC.limpiar_props(f.get("properties", {}))
            if props0 is None:
                props0 = p
            if not primero:
                fh.write(",")
            fh.write(json.dumps({"type": "Feature", "geometry": s, "properties": p},
                                ensure_ascii=False, separators=(",", ":")))
            primero = False
            n += 1
            try:
                walk(s["coordinates"])
            except Exception:
                pass
    fh.write("]}")
    fh.close()
    if total is not None and n + descartados != total:
        os.unlink(tmp)
        raise RuntimeError("DESCUADRE %s: %d de %d" % (cid, n + descartados, total))
    tam = os.path.getsize(tmp)
    if tam > MAX_BYTES:
        os.unlink(tmp)
        raise RuntimeError("demasiado grande: %.1f MB (tol %.4g)" % (tam / 1e6, tol))
    os.replace(tmp, ruta)
    campos, titulo_campo = MC.campos_y_titulo(props0 or {})
    rec = {
        "capa": clave, "titulo": c["label"], "fuente": "MITECO · GeoServidor OGC API",
        "organismo": "MITECO", "url": "%s/collections/%s" % (BASE, cid),
        "licencia": MC.LIC, "licencia_url": MC.LIC_URL, "fecha": HOY,
        "metodo": "OGC API Features (GeoJSON), paginado con startIndex + Douglas-Peucker",
        "features": n, "bytes": tam,
        "bbox": [round(bbox[0], 4), round(bbox[1], 4), round(bbox[2], 4), round(bbox[3], 4)]
        if bbox[0] != float("inf") else None,
        "simplificado": tol,
        "coleccion": cid, "estado": "ok",
        "popupTitulo": titulo_campo or "tituloFijo",
        "campos": campos, "etiquetas": {k: MC.etiqueta(k) for k in campos},
        "descartados_sin_geometria": descartados,
        "poligonos_colapsados": colapsados,
    }
    with open(rrec, "w", encoding="utf-8") as rh:
        json.dump(rec, rh, ensure_ascii=False, indent=1)
    print("   %d objetos · %.2f MB · tol %.4g · colapsados %d · descartados %d"
          % (n, tam / 1e6, tol, colapsados, descartados), flush=True)
    return "ok", tam


def mirar(pend):
    """Mira y no baja: estima con una muestra de 12 y la tol más gruesa. Si no entra, no se pide."""
    for c in pend:
        cid = c["coleccion"]
        try:
            sm = muestra(cid)
            if not sm:
                print("%-46s muestra vacia" % c["id"], flush=True)
                continue
            total = pide("%s/collections/%s/items?limit=1&f=json" % (BASE, urllib.parse.quote(cid))).get("numberMatched")
            ests = estimaciones(sm, int(total or 0))
            tol, est = next(((t, e) for t, e in ests if e <= TOPE_ESTIMADO), (None, ests[-1][1]))
            estado = ("entra (tol %.4g) ~%.1f MB" % (tol, est / 1e6)) if tol else ("NO ENTRA (~%.1f MB)" % (est / 1e6))
            print("%-46s n=%-6s %s" % (c["id"], total, estado), flush=True)
        except Exception as e:
            print("%-46s ERROR %s" % (c["id"], str(e)[:90]), flush=True)


def main():
    args = sys.argv[1:]
    solo = tope = tol = None
    mirar_solo = "--mirar" in args
    if "--solo" in args:
        solo = args[args.index("--solo") + 1]
    if "--tope" in args:
        tope = int(args[args.index("--tope") + 1])
    if "--tol" in args:
        tol = float(args[args.index("--tol") + 1])
    sel = json.load(open(SELECCION, encoding="utf-8"))
    cat = json.load(open(os.path.join(DATOS, "catalogo.json"), encoding="utf-8"))["capas"]
    pend = [c for c in sel if c["id"] not in cat or not os.path.exists(os.path.join(DATOS, c["id"] + ".geojson"))]
    if solo:
        pend = [c for c in pend if c["coleccion"] == solo or c["id"] == solo]
        if not pend:
            raise SystemExit("no encuentro pendiente %s" % solo)
    else:
        pend.sort(key=lambda c: (c.get("n") or 0, c["id"]))
    if tope:
        pend = pend[:tope]
    if mirar_solo:
        print("mirando %d pendientes (sin descargar)" % len(pend))
        mirar(pend)
        return
    print("pendientes: %d" % len(pend))
    ok, fallos = 0, []
    for c in pend:
        try:
            estado, tam = procesar(c, tol)
            ok += 1
        except NoEntra as e:
            fallos.append((c["id"], "NO ENTRA: " + str(e)[:110]))
            print("   NO ENTRA %s: %s" % (c["id"], str(e)[:150]), flush=True)
        except Exception as e:
            fallos.append((c["id"], str(e)[:120]))
            print("   ERROR %s: %s" % (c["id"], str(e)[:160]), flush=True)
    print("\nhechas %d / %d" % (ok, len(pend)))
    for cid, e in fallos:
        print("  -", cid, e)


if __name__ == "__main__":
    main()
