# -*- coding: utf-8 -*-
"""Paradas y estaciones de autobús de España (OSM), con su municipio puesto.

Cómo se hace y por qué: primero se probó una consulta por ciudad (59 áreas). Overpass devolvía
502 cada dos por tres y una tanda de 59 consultas pequeñas es justo lo que tumba al servidor
comunitario. En **una** consulta nacional tardó 93 s y devolvió 87.401 paradas. El municipio no
viene en el dato: se pone aquí, con el polígono del INE (`municipios.geojson`), que además es lo
que permite contestar «¿cuántas paradas hay en Santander?» con el término municipal de verdad.

Dos ficheros:
  datos/paradas_autobus.geojson    `highway=bus_stop` en toda España
  datos/estaciones_autobus.geojson `amenity=bus_station` en toda España

    python scripts/paradas_autobus.py --probar
    python scripts/paradas_autobus.py            # usa la caché si existe
    python scripts/paradas_autobus.py --refrescar
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA_PARADAS = os.path.join(DATOS, "paradas_autobus.geojson")
SALIDA_ESTACIONES = os.path.join(DATOS, "estaciones_autobus.geojson")
RECIBO = os.path.join(DATOS, "paradas_autobus_recibo.json")
CACHE = "/tmp/oi_bus_cache"

UA = "OpenInfraES/1.0 (datos abiertos; davidantizar.com)"
ESPEJOS = ("https://overpass-api.de/api/interpreter",
           "https://overpass.private.coffee/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter")

LAT_MIN, LAT_MAX = 27.0, 44.5
LON_MIN, LON_MAX = -19.0, 4.7


def overpass(consulta: str) -> dict:
    """Con paciencia: es un servicio comunitario y cae por tandas (502/504)."""
    datos = urllib.parse.urlencode({"data": consulta}).encode()
    for ronda in range(5):
        for espejo in ESPEJOS:
            try:
                req = urllib.request.Request(espejo, data=datos, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=420) as r:
                    return json.loads(r.read().decode("utf-8"))
            except Exception as e:
                print(f"   {espejo.split('/')[2]}: {str(e)[:60]}", flush=True)
        espera = 45 + 30 * ronda
        print(f"   ronda {ronda + 1}/5 agotada: espero {espera}s", flush=True)
        time.sleep(espera)
    raise RuntimeError("Overpass no responde")


def baja_nacional(etiqueta: str, filtro: str) -> dict:
    """Una sola consulta para toda España, con caché en /tmp (el día que falle, no se repite)."""
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, etiqueta + ".json")
    if os.path.exists(ruta) and "--refrescar" not in sys.argv:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    cuerpo = (f'[out:json][timeout:300];area["ISO3166-1"="ES"][admin_level=2]->.es;'
              f'node[{filtro}](area.es);out body;')
    d = overpass(cuerpo)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(d, f)
    return d


# --------------------------------------------------------------- municipio por polígono
def _anillo(lon, lat, a) -> bool:
    dentro = False
    j = len(a) - 1
    for i in range(len(a)):
        xi, yi = a[i][0], a[i][1]
        xj, yj = a[j][0], a[j][1]
        if (yi > lat) != (yj > lat):
            if lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
                dentro = not dentro
        j = i
    return dentro


def dentro(lon, lat, geom) -> bool:
    t = (geom or {}).get("type")
    if t == "Polygon":
        polis = [geom["coordinates"]]
    elif t == "MultiPolygon":
        polis = geom["coordinates"]
    else:
        return False
    for anillos in polis:
        if anillos and _anillo(lon, lat, anillos[0]) and not any(_anillo(lon, lat, h) for h in anillos[1:]):
            return True
    return False


def indice_municipios() -> list[dict]:
    """Municipios con su caja, para no probar 8.128 polígonos por cada parada."""
    with open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8") as f:
        gj = json.load(f)
    out = []
    for feat in gj.get("features") or []:
        p = feat.get("properties") or {}
        g = feat.get("geometry")
        if not g:
            continue
        xs, ys = [], []
        for anillos in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            for pt in anillos[0]:
                xs.append(pt[0])
                ys.append(pt[1])
        if not xs:
            continue
        out.append({"nombre": p.get("nombre"), "cod_ine": str(p.get("cod_ine") or ""),
                    "provincia": p.get("provincia_nombre") or p.get("provincia"),
                    "poblacion": p.get("poblacion") or 0, "geom": g,
                    "caja": (min(xs), min(ys), max(xs), max(ys))})
    return out


def indice_rejilla(muns, paso=0.05):
    """Municipios indexados por rejilla de ~5 km.

    Buscar el municipio de un punto recorriendo los 8.128 municipios va a 1.700 millones de
    comprobaciones con 207.881 paradas: diez minutos de CPU para nada. Con la rejilla se mira la
    celda del punto y sus ocho vecinas, y cada candidato se resuelve por polígono.
    """
    import math
    rej = {}
    for m in muns:
        x0, y0, x1, y1 = m["caja"]
        ix0, iy0 = int(math.floor(x0 / paso)), int(math.floor(y0 / paso))
        ix1, iy1 = int(math.floor(x1 / paso)), int(math.floor(y1 / paso))
        if (ix1 - ix0 + 1) * (iy1 - iy0 + 1) > 40000:      # polígonos enormes: por caja y ya
            continue
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                rej.setdefault((ix, iy), []).append(m)
    return {"paso": paso, "celdas": rej}


def municipio_rejilla(lon, lat, rej) -> dict | None:
    import math
    ix, iy = int(math.floor(lon / rej["paso"])), int(math.floor(lat / rej["paso"]))
    for dx in (0, -1, 1):
        for dy in (0, -1, 1):
            for m in rej["celdas"].get((ix + dx, iy + dy), ()):
                if dentro(lon, lat, m["geom"]):
                    return m
    return None


def municipio_de(lon, lat, muns) -> dict | None:
    for m in muns:
        c = m["caja"]
        if lon < c[0] or lon > c[2] or lat < c[1] or lat > c[3]:
            continue
        if dentro(lon, lat, m["geom"]):
            return m
    return None


def main() -> int:
    probar = "--probar" in sys.argv
    print("Paradas y estaciones de autobús · OSM/Overpass (consulta nacional)")

    print("  bajando paradas (highway=bus_stop)…")
    d = baja_nacional("paradas", '"highway"="bus_stop"')
    paradas_crudas = d.get("elements") or []
    print(f"  {len(paradas_crudas)} paradas en el dato", flush=True)

    print("  bajando estaciones (amenity=bus_station)…")
    try:
        e = baja_nacional("estaciones", '"amenity"="bus_station"')
        estaciones_crudas = e.get("elements") or []
    except Exception as ex:
        print(f"  estaciones: FALLO {str(ex)[:60]}")
        estaciones_crudas = []
    print(f"  {len(estaciones_crudas)} estaciones")

    muns = indice_municipios()
    print(f"  {len(muns)} municipios para asignar", flush=True)

    def construye(crudas, con_municipio=True):
        feats, fuera = [], 0
        for el in crudas:
            lat, lon = el.get("lat"), el.get("lon")
            if lat is None or lon is None:
                continue
            if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
                fuera += 1
                continue
            t = el.get("tags") or {}
            props = {}
            if t.get("name"):
                props["nombre"] = t["name"]
            if con_municipio:
                m = municipio_de(lon, lat, muns)
                if m:
                    # Solo el nombre: `provincia` y `cod_ine` se deducen del municipio y, por
                    # 87.401 puntos, son 3 MB de fichero para nada.
                    props["municipio"] = m["nombre"]
            if t.get("ref"):
                props["codigo"] = t["ref"]
            if t.get("operator"):
                props["operador"] = t["operator"]
            props.setdefault("sin_nombre", not bool(t.get("name")))
            feats.append({"type": "Feature",
                          "geometry": {"type": "Point",
                                       "coordinates": [round(lon, 5), round(lat, 5)]},
                          "properties": props})
        return feats, fuera

    paradas, fuera_p = construye(paradas_crudas)
    estaciones, fuera_e = construye(estaciones_crudas)
    sin_muni = sum(1 for f in paradas if "municipio" not in f["properties"])
    print(f"  → {len(paradas)} paradas ({sin_muni} sin municipio, {fuera_p} fuera de España) · "
          f"{len(estaciones)} estaciones")

    from collections import Counter
    por_muni = Counter(f["properties"]["municipio"] for f in paradas
                       if f["properties"].get("municipio"))

    if probar:
        for nombre in ("Santander", "Madrid", "Barcelona", "Sevilla"):
            print(f"     {nombre}: {por_muni.get(nombre, 0)}")
        print(f"     municipios con paradas: {len(por_muni)}")
        return 0 if paradas else 1

    for ruta, feats in ((SALIDA_PARADAS, paradas), (SALIDA_ESTACIONES, estaciones)):
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False)

    recibo = {
        "capa": "paradas-autobus",
        "titulo": "Paradas y estaciones de autobús",
        "fuente": "OpenStreetMap · Overpass API",
        "editor": "OpenStreetMap contributors",
        "licencia": "ODbL 1.0",
        "url": ESPEJOS[0],
        "paradas": len(paradas),
        "paradas_con_nombre": sum(1 for f in paradas if f["properties"].get("nombre")),
        "estaciones": len(estaciones),
        "municipios_con_paradas": len(por_muni),
        "santander": por_muni.get("Santander", 0),
        "top_municipios": dict(por_muni.most_common(12)),
        "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "metodo": "Una consulta nacional a Overpass (`highway=bus_stop` y `amenity=bus_station` "
                  "en el área de España); el municipio se asigna por polígono del INE, no por radio",
        "aviso": "OSM no es un censo de operadores: es lo que está mapeado. Una parada puede "
                 "faltar, tener otro nombre o estar en desuso. El municipio se calcula por "
                 "polígono; una parada en el borde puede caer en el municipio vecino.",
        "ttl_horas": 8760,
        "texto": f"{len(paradas)} paradas en {len(por_muni)} municipios · {len(estaciones)} estaciones",
    }
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"  escrito {os.path.basename(SALIDA_PARADAS)} "
          f"({os.path.getsize(SALIDA_PARADAS) / 1024 / 1024:.1f} MB) y "
          f"{os.path.basename(SALIDA_ESTACIONES)} "
          f"({os.path.getsize(SALIDA_ESTACIONES) / 1024:.0f} kB)")
    return 0 if paradas else 1


if __name__ == "__main__":
    sys.exit(main())
