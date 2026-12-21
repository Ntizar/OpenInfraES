# -*- coding: utf-8 -*-
"""Red ferroviaria física de Adif: la vía, no el servicio.

Fuente F1 de la auditoría v2. El WFS de IDEADIF responde **403** (Akamai) y no se insiste. Lo que
sí responde es el FeatureServer de ArcGIS Online que pinta el mapa de PISERVI
(`Tramos_en_servicio_Adif_público`, su capa «Tramificación Común»): la misma red en servicio
(COD_ESTADO='EX'). Es la fuente que antes se copiaba a mano de `era-visor/data/adif-tramos.geojson`
(1.178 tramos, 604.913 vértices). El servicio está en EPSG:3857: se pide con `outSR=4326`.

Aquí se simplifica para el visor y se colorea por uso. Lo que aporta frente a lo que ya había:
el repo tenía ferrocarril **de servicio** (GTFS de Cercanías y Metro); esto es la **infraestructura**:
qué vía existe, de quién es el titular y para qué se usa.

    python scripts/adif.py               # descarga el FeatureServer, simplifica y escribe
    python scripts/adif.py --probar      # descarga y cuenta, sin escribir
    python scripts/adif.py --origen <ruta>/adif-tramos.geojson   # desde un GeoJSON local

La simplificación es Douglas-Peucker con tolerancia en grados (~0,0004 ≈ 40 m). No se usa shapely
porque no está instalado y para decimar líneas no hace falta.

Paginar: `returnIdsOnly` y luego `objectIds=...` en tandas de 200 (en ArcGIS Online con 300 da
404). `returnCountOnly` es el gate: si lo bajado no coincide, no se toca el fichero anterior.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")

SERVICIO = ("https://services7.arcgis.com/XTupIrLX53AjaJqO/ArcGIS/rest/services/"
            "Tramos_en_servicio_Adif_p%c3%bablico/FeatureServer/0")
PORTAL = "https://piservi.adif.es/piservi/map"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
LOTE = 200

# color por uso de la red: es lo que hace legible el mapa, no la longitud del tramo
COLOR = {
    "Uso principal Alta Vel.": ("#7c3aed", "Alta velocidad"),
    "Uso resto viaj. Interciud": ("#38bdf8", "Interciudad"),
    "N.Cercanías >= 80 cir/día": ("#22c55e", "Cercanías ≥80 cir/día"),
    "N.Cercanías < 80 cir/día": ("#86efac", "Cercanías <80 cir/día"),
    "Uso mercancías": ("#f59e0b", "Mercancías"),
    "Uso viaj. Interciud V>160": ("#fb7185", "Interciudad >160 km/h"),
    "Resto": ("#94a3b8", "Resto"),
    "Uso exclusivo Alta Vel.": ("#a78bfa", "Alta velocidad (exclusivo)"),
    "N.Cercanías": ("#4ade80", "Cercanías"),
    "Vía única": ("#94a3b8", "Vía única"),
}
OTRO = ("#64748b", "Otro uso")

# el FeatureServer trae los campos en MAYÚSCULAS; el visor y el recibo usan minúsculas
RENOM = (("CODTRAMO", "codtramo"), ("COD_EJE", "cod_eje"), ("COD_LINEA", "cod_linea"),
         ("PROVINCIA", "provincia"), ("COD_TIPO_R", "cod_tipo_r"), ("TIPO_RED", "tipo_red"),
         ("COD_TITULA", "cod_titula"), ("COD_NUCLEO", "cod_nucleo"))


def perp(p, a, b):
    """Distancia de p al segmento ab, en grados (aproximación plana)."""
    (x, y), (x1, y1), (x2, y2) = p, a, b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


def douglas(pts, tol):
    """Douglas-Peucker iterativo (una línea de 600.000 puntos desborda la recursión)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    pila = [(0, len(pts) - 1)]
    while pila:
        i, j = pila.pop()
        if j <= i + 1:
            continue
        mejor, idx = 0.0, i
        for k in range(i + 1, j):
            d = perp(pts[k], pts[i], pts[j])
            if d > mejor:
                mejor, idx = d, k
        if mejor > tol:
            keep[idx] = True
            pila.append((i, idx))
            pila.append((idx, j))
    return [p for p, k in zip(pts, keep) if k]


def limpia(props):
    """Solo lo que se va a mostrar o filtrar. Los campos vacíos no viajan."""
    salida = {}
    for k in ("codtramo", "cod_eje", "cod_linea", "provincia", "tipo_red",
              "cod_tipo_r", "cod_titula", "cod_nucleo"):
        v = props.get(k)
        if isinstance(v, str):
            v = v.strip()
        if v not in (None, "", "NULL"):
            salida[k] = v
    # nombre corto para la ficha y la leyenda
    if salida.get("tipo_red"):
        color, etiqueta = COLOR.get(salida["tipo_red"], OTRO)
        salida["color_uso"] = color
        salida["uso"] = etiqueta
    return salida


def pide(params):
    url = SERVICIO + "/query?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8"))


def descarga():
    """Baja la tramificación común entera del FeatureServer (ArcGIS Online, en 4326)."""
    d = pide({"where": "1=1", "returnCountOnly": "true", "f": "json"})
    total = d.get("count")
    if not total:
        raise SystemExit("el FeatureServer no devolvió recuento: %s" % json.dumps(d)[:200])
    ids = pide({"where": "1=1", "returnIdsOnly": "true", "f": "json"}).get("objectIds") or []
    if len(ids) != total:
        raise SystemExit("ids (%d) != count (%d)" % (len(ids), total))
    campos = ",".join(k for k, _ in RENOM)
    feats = []
    for i in range(0, len(ids), LOTE):
        lote = ids[i:i + LOTE]
        d = pide({"where": "1=1", "objectIds": ",".join(str(x) for x in lote),
                  "outFields": campos, "returnGeometry": "true", "outSR": "4326",
                  "f": "geojson"})
        fs = d.get("features") or []
        if len(fs) != len(lote):
            raise SystemExit("lote con %d de %d objetos: no se toca el fichero anterior"
                             % (len(fs), len(lote)))
        for f in fs:
            p = f.get("properties") or {}
            f["properties"] = {destino: p.get(origen) for origen, destino in RENOM
                               if p.get(origen) not in (None, "")}
            feats.append(f)
        print("   ids %5d-%5d -> %d tramos" % (i, i + len(lote) - 1, len(fs)))
        time.sleep(0.3)
    if len(feats) != total:
        raise SystemExit("bajaron %d de %d tramos" % (len(feats), total))
    return feats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origen", help="GeoJSON de tramos de Adif (si no, se descarga)")
    ap.add_argument("--probar", action="store_true", help="cuenta y no escribe")
    ap.add_argument("--tol", type=float, default=0.0004, help="tolerancia en grados")
    a = ap.parse_args()

    if a.origen:
        feats = json.load(open(a.origen, encoding="utf-8")).get("features", [])
    else:
        feats = descarga()
    print("  origen: %d tramos" % len(feats))

    salida, viejos, nuevos = [], 0, 0
    for f in feats:
        g = f.get("geometry") or {}
        if g.get("type") not in ("LineString", "MultiLineString"):
            continue
        lineas = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
        partes = []
        for lin in lineas:
            viejos += len(lin)
            s = douglas([tuple(c[:2]) for c in lin], a.tol)
            nuevos += len(s)
            if len(s) >= 2:
                partes.append([[round(x, 5), round(y, 5)] for x, y in s])
        if not partes:
            continue
        salida.append({
            "type": "Feature",
            "geometry": ({"type": "LineString", "coordinates": partes[0]} if len(partes) == 1
                         else {"type": "MultiLineString", "coordinates": partes}),
            "properties": limpia(f.get("properties") or {}),
        })

    if a.probar:
        print("  %d tramos · %d -> %d vértices (sin escribir)" % (len(salida), viejos, nuevos))
        return

    destino = os.path.join(DATOS, "adif_tramos.geojson")
    texto = json.dumps({"type": "FeatureCollection", "features": salida},
                       ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    open(destino, "wb").write(texto)

    recibo = {"capa": "adif-tramos",
              "titulo": "Red ferroviaria (Adif)",
              "fuente": "Adif",
              "editor": "Adif · Tramificación Común (IDEADIF / PISERVI)",
              "url": PORTAL,
              "servicio": SERVICIO,
              "licencia": ("CC BY 4.0 según ficha de datos.gob.es (WFS Red de Transporte "
                           "Ferroviario de Adif)"),
              "crs": "EPSG:4326 (el FeatureServer está en 3857; outSR=4326)",
              "features": len(salida),
              "vertices": nuevos, "vertices_origen": viejos,
              "descargado": datetime.date.today().isoformat(),
              "tolerancia_grados": a.tol,
              "metodo": ("FeatureServer de ArcGIS Online Tramos_en_servicio_Adif_público "
                         "(tramificación común; returnIdsOnly + lotes de 200 objectIds, "
                         "f=geojson, outSR=4326) y Douglas-Peucker a ~40 m" if not a.origen
                         else "GeoJSON local simplificado con Douglas-Peucker"),
              "aviso": ("Solo red en servicio (COD_ESTADO='EX'). No dice tráfico ni titularidad "
                        "del servicio: eso va en nap-* (GTFS)."),
              "sha256": hashlib.sha256(texto).hexdigest(), "bytes": len(texto),
              "huella_de": "adif_tramos.geojson",
              "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(recibo, open(os.path.join(DATOS, "adif_tramos_recibo.json"), "w",
                           encoding="utf-8"), ensure_ascii=False, indent=1)

    mb = os.path.getsize(destino) / 1e6
    print("  %d tramos · %d -> %d vértices (%.0f%% menos)" % (
        len(salida), viejos, nuevos, 100 * (1 - nuevos / max(viejos, 1))))
    print("  %.2f MB -> datos/adif_tramos.geojson" % mb)

    usos = {}
    for f in salida:
        u = (f["properties"].get("uso") or "Otro uso")
        usos[u] = usos.get(u, 0) + 1
    for u, n in sorted(usos.items(), key=lambda x: -x[1]):
        print("   %-28s %4d" % (u, n))


if __name__ == "__main__":
    main()
