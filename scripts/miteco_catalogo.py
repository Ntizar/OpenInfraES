# -*- coding: utf-8 -*-
"""miteco_catalogo.py — capas nuevas del GeoServidor OGC API del MITECO.

El GeoServidor de `gis.miteco.gob.es` expone 534 colecciones OGC API Features. Este script
descarga una seleccion curada (`scripts/miteco_seleccion.json`), la convierte a GeoJSON 2D,
la simplifica, y escribe por capa:

    datos/<id>.geojson          geometria + atributos
    datos/<id>_recibo.json      fuente, URL, fecha, licencia, conteo, bytes, bbox

y dos agregados para el visor:

    datos/capas_auto.json       definiciones para insertar en `const CAPAS`
    datos/fichas_auto.json      fichas de procedencia para `fuentes.json`

Reglas medidas en este servidor:
  * paginar con `startIndex` (no `offset`); exigir `numberMatched` y abortar la capa si no cuadra.
  * las geometrias vienen en 3D (lon, lat, cota): recortar a 2D antes de simplificar.
  * escribir pagina a pagina: la VM no tiene swap y una capa de 17k poligonos mata el proceso
    si se acumula en memoria. El pico es una pagina de 1.000 objetos, no la capa entera.
  * los poligonos del MITECO vienen muy densos (~55 KB por objeto): a partir de 5.000 objetos
    se simplifica a ~550 m y a partir de 10.000 a ~1,1 km. Declararlo en el recibo.
  * una capa que pase de 7 MB se descarta: el visor tiene presupuesto y el repo ya pesa.

    python3 scripts/miteco_catalogo.py                 # todas
    python3 scripts/miteco_catalogo.py --solo agua:DPH_Estimado
    python3 scripts/miteco_catalogo.py --tope 3        # prueba rapida
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime
import json
import os
import sys
import threading
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SELECCION = os.path.join(RAIZ, "scripts", "miteco_seleccion.json")
BASE = "https://gis.miteco.gob.es/geoserver/ogc/features/v1"
HOY = datetime.date.today().isoformat()
LIC = "Reutilización Ley 37/2007 con atribución"
LIC_URL = "https://www.miteco.gob.es/es/aviso-legal"
MAX_BYTES = 7_000_000
LOTE = 1000
HILOS = 1
CANDADO = threading.Lock()

ETQ = {
    "nombre": "Nombre", "name": "Nombre", "nom_masa": "Masa de agua", "nombre_masa": "Masa de agua",
    "titulo": "Título", "title": "Título", "denominacion": "Denominación", "denom": "Denominación",
    "cod_masa": "Código de masa", "cod_demarc": "Demarcación", "cod_ddhh": "Demarcación",
    "cod_estacion": "Estación", "cod_est": "Estación", "cod_punto": "Punto", "cod_pto": "Punto",
    "cod_zona": "Zona", "id_zona": "Zona", "zona": "Zona", "cod_arpsi": "ARPSI",
    "provincia": "Provincia", "ccaa": "Comunidad autónoma", "municipio": "Municipio",
    "anio": "Año", "fecha": "Fecha", "superficie": "Superficie", "longitud": "Longitud",
    "estado": "Estado", "tipo": "Tipo", "categoria": "Categoría", "valor": "Valor",
    "promediode": "Promedio", "valoracion": "Valoración", "tipo_zona": "Tipo de zona",
    "tipo_est": "Tipo de estación", "tipo_pto": "Tipo de punto", "nom_tipo_pto": "Tipo de punto",
    "descripcion": "Descripción", "description": "Descripción", "observaciones": "Observaciones",
    "codigo": "Código", "code": "Código", "cod": "Código", "id": "Identificador",
    "area": "Área", "length": "Longitud", "height": "Altura", "depth": "Profundidad",
    "riesgo": "Riesgo", "peligro": "Peligro", "exposicion": "Exposición", "dano": "Daño",
    "vulnerabilidad": "Vulnerabilidad", "escenario": "Escenario", "periodo": "Periodo",
    "demarcacion": "Demarcación", "cuenca": "Cuenca", "rio": "Río", "cauce": "Cauce",
    "uso": "Uso", "clase": "Clase", "grupo": "Grupo", "familia": "Familia",
}


def get(url: str, intentos: int = 3):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "OpenInfraES/1.0 (+https://ntizar.github.io/OpenInfraES/)",
                "Accept": "application/geo+json, application/json",
            })
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(2 * (i + 1))


def paginas(cid: str, limite: int = LOTE):
    total = None
    start = 0
    while True:
        u = (f"{BASE}/collections/{cid}/items?limit={limite}"
             f"&startIndex={start}&f=json")
        d = get(u)
        if total is None:
            total = d.get("numberMatched")
            if total is None:
                total = d.get("numberReturned", 0)
        lote = d.get("features", [])
        if not lote:
            break
        yield lote, int(total)
        start += len(lote)
        if start >= total:
            break
        if len(lote) < limite:
            break
    if total is not None and start != total:
        raise RuntimeError("DESCUADRE %s: %d de %d" % (cid, start, total))


def coord2d(c):
    if not c:
        return c
    if isinstance(c[0], (int, float)):
        return [round(float(c[0]), 5), round(float(c[1]), 5)]
    return [coord2d(x) for x in c]


def simplificar(coords, tol):
    if tol <= 0 or len(coords) <= 3:
        return coords
    out = [coords[0]]
    for p in coords[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= tol:
            out.append(p)
    out.append(coords[-1])
    return out


def geom2d(g, tol):
    if not g:
        return None
    t = g.get("type")
    c = g.get("coordinates")
    if t == "Point":
        return {"type": "Point", "coordinates": coord2d(c)}
    if t == "MultiPoint":
        return {"type": "MultiPoint", "coordinates": [coord2d(p) for p in c]}
    if t == "LineString":
        return {"type": "LineString", "coordinates": simplificar(coord2d(c), tol)}
    if t == "MultiLineString":
        return {"type": "MultiLineString", "coordinates": [simplificar(coord2d(l), tol) for l in c]}
    if t == "Polygon":
        anillos = []
        for a in c:
            s = simplificar(coord2d(a), tol)
            if len(s) < 4:
                s = coord2d(a)
            if s[0] != s[-1]:
                s.append(s[0])
            anillos.append(s)
        return {"type": "Polygon", "coordinates": anillos}
    if t == "MultiPolygon":
        polis = []
        for p in c:
            anillos = []
            for a in p:
                s = simplificar(coord2d(a), tol)
                if len(s) < 4:
                    s = coord2d(a)
                if s[0] != s[-1]:
                    s.append(s[0])
                anillos.append(s)
            polis.append(anillos)
        return {"type": "MultiPolygon", "coordinates": polis}
    return None


def limpiar_props(p):
    out = {}
    for k, v in (p or {}).items():
        if k.lower() in ("objectid", "gdb_geomattr_data", "shape", "the_geom", "geom"):
            continue
        if isinstance(v, str):
            v = v.strip()
            if len(v) > 300:
                v = v[:300]
        out[k] = v
    return out


def etiqueta(k):
    if k in ETQ:
        return ETQ[k]
    return k.replace("_", " ").strip().capitalize()


def campos_y_titulo(props):
    orden = []
    claves = list(props.keys())
    for k in claves:
        kl = k.lower()
        if any(x in kl for x in ("nombre", "name", "titulo", "title", "denominacion", "denom")):
            orden.append(k)
    for k in claves:
        kl = k.lower()
        if k not in orden and any(x in kl for x in ("cod_", "codigo", "code", "tipo", "estado",
                                                     "fecha", "anio", "provincia", "municipio",
                                                     "ccaa", "valor", "superficie", "longitud")):
            orden.append(k)
    for k in claves:
        if k not in orden:
            orden.append(k)
    elegidos = {k: k for k in orden[:8]}
    titulo = next((k for k in orden if any(x in k.lower() for x in
                                           ("nombre", "name", "titulo", "title", "denominacion", "denom"))), None)
    return elegidos, titulo


def tol_para(c, total):
    if c["tipo"] == "punto":
        return 0.0
    if total > 1500:
        return 0.02
    if total > 800:
        return 0.01
    if total > 300:
        return 0.005
    return 0.001


def procesar(c):
    cid = c["coleccion"]
    ruta = os.path.join(DATOS, c["id"] + ".geojson")
    ruta_rec = os.path.join(DATOS, c["id"] + "_recibo.json")
    if os.path.exists(ruta) and os.path.exists(ruta_rec):
        rec = json.load(open(ruta_rec, encoding="utf-8"))
        if rec.get("fecha") == HOY and rec.get("features", 0) > 0:
            return c, rec, "ya estaba", 0
    tmp = ruta + ".tmp"
    fh = open(tmp, "w", encoding="utf-8")
    fh.write('{"type":"FeatureCollection","features":[')
    n = 0
    primero = True
    total = None
    props0 = None
    xs, ys = [], []
    for lote, tot in paginas(cid):
        total = tot
        if props0 is None:
            props0 = limpiar_props(lote[0].get("properties", {}))
        tol = tol_para(c, total)
        for f in lote:
            g = geom2d(f.get("geometry"), tol)
            if not g:
                continue
            if not primero:
                fh.write(",")
            fh.write(json.dumps({"type": "Feature", "geometry": g,
                                 "properties": limpiar_props(f.get("properties"))},
                                ensure_ascii=False, separators=(",", ":")))
            primero = False
            n += 1
            try:
                def walk(z):
                    if isinstance(z, (int, float)):
                        return
                    if z and isinstance(z[0], (int, float)):
                        xs.append(z[0]); ys.append(z[1])
                    else:
                        for q in z:
                            walk(q)
                walk(g["coordinates"])
            except Exception:
                pass
    fh.write("]}")
    fh.close()
    if total is not None and n != total:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise RuntimeError("DESCUADRE %s: %d de %d" % (cid, n, total))
    if n == 0:
        os.unlink(tmp)
        raise RuntimeError("0 features con geometria")
    tam = os.path.getsize(tmp)
    if tam > MAX_BYTES:
        os.unlink(tmp)
        raise RuntimeError("demasiado grande: %.1f MB" % (tam / 1e6))
    os.replace(tmp, ruta)
    campos, titulo_campo = campos_y_titulo(props0 or {})
    tol = tol_para(c, total or n)
    rec = {
        "capa": c["id"], "titulo": c["label"], "fuente": "MITECO · GeoServidor OGC API",
        "organismo": "MITECO", "url": "%s/collections/%s" % (BASE, cid),
        "licencia": LIC, "licencia_url": LIC_URL, "fecha": HOY,
        "metodo": "OGC API Features (GeoJSON), paginado con startIndex",
        "features": n, "bytes": tam,
        "bbox": [round(min(xs), 4), round(min(ys), 4), round(max(xs), 4), round(max(ys), 4)] if xs else None,
        "simplificado": tol,
        "coleccion": cid, "estado": "ok",
        "popupTitulo": titulo_campo or "tituloFijo",
        "campos": campos, "etiquetas": {k: etiqueta(k) for k in campos},
    }
    with open(ruta_rec, "w", encoding="utf-8") as rh:
        json.dump(rec, rh, ensure_ascii=False, indent=1)
    return c, rec, "ok", tam


def capa_de(c, rec):
    capa = {
        "id": c["id"], "grupo": c["grupo"], **({"subgrupo": c["subgrupo"]} if c.get("subgrupo") else {}), "label": c["label"], "tipo": c["tipo"],
        "color": c["color"], "fichero": "datos/%s.geojson" % c["id"],
        "popupTitulo": rec.get("popupTitulo") or "tituloFijo", "tituloFijo": c["label"],
        "campos": rec.get("campos") or {}, "etiquetas": rec.get("etiquetas") or {},
        "zoomMin": c["zoomMin"], "on": False,
    }
    if c.get("zoomDetalle"):
        capa["zoomDetalle"] = c["zoomDetalle"]
    return capa


def ficha_de(c, rec):
    return {
        "capa": c["id"], "titulo": c["label"], "fuente": "MITECO · GeoServidor OGC API",
        "editor": "Ministerio para la Transición Ecológica y el Reto Demográfico",
        "organismo": "MITECO", "licencia": LIC, "licencia_url": LIC_URL,
        "url": rec.get("url"), "metodo": rec.get("metodo"), "origen": "api",
        "fecha": rec.get("fecha"), "features": rec.get("features"),
        "nota": "Colección %s del GeoServidor del MITECO. %d objetos." % (c["coleccion"], rec.get("features", 0)),
    }


def main():
    args = sys.argv[1:]
    solo = None
    tope = 0
    maxn = 0
    if "--solo" in args:
        solo = args[args.index("--solo") + 1]
    if "--tope" in args:
        tope = int(args[args.index("--tope") + 1])
    if "--max" in args:
        maxn = int(args[args.index("--max") + 1])
    sel = json.load(open(SELECCION, encoding="utf-8"))
    if solo:
        sel = [c for c in sel if c["coleccion"] == solo]
        if not sel:
            raise SystemExit("no encuentro %s en la seleccion" % solo)
    else:
        sel.sort(key=lambda c: (c.get("n") or 0, c["id"]))
    if tope:
        sel = sel[:tope]
    if maxn:
        sel = [c for c in sel if (c.get("n") or 0) <= maxn]

    capas, fichas = [], {}
    hechas = 0
    errores = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=HILOS) as ex:
        futuros = {ex.submit(procesar, c): c for c in sel}
        for fut in cf.as_completed(futuros):
            c = futuros[fut]
            try:
                c, rec, estado, tam = fut.result()
                capas.append(capa_de(c, rec))
                fichas[c["id"]] = ficha_de(c, rec)
                hechas += 1
                with CANDADO:
                    print("%3d/%d  %-48s %7d  %6.2f MB  %s" %
                          (hechas, len(sel), c["id"], rec.get("features", 0), tam / 1e6, estado), flush=True)
            except Exception as e:
                errores.append((c["id"], str(e)[:160]))
                with CANDADO:
                    print("ERROR %-48s %s" % (c["id"], str(e)[:120]), flush=True)

    with open(os.path.join(DATOS, "capas_auto.json"), "w", encoding="utf-8") as fh:
        json.dump(capas, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(DATOS, "fichas_auto.json"), "w", encoding="utf-8") as fh:
        json.dump(fichas, fh, ensure_ascii=False, indent=1)
    print("\nHechas %d de %d; errores %d; %.1f s" % (hechas, len(sel), len(errores), time.time() - t0))
    for cid, e in errores:
        print("  -", cid, e)


if __name__ == "__main__":
    main()
