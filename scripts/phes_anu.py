#!/usr/bin/env python3
"""Genera la capa de sitios PHES de España a partir del Atlas Global de ANU RE100.

Qué hace
--------
1. Descarga (o lee de caché) los 10 workspaces del WFS del atlas, todos los
   escenarios de tamaño, filtrando `country='Spain'`.
2. Normaliza los registros, calcula el FOM con la misma fórmula que el atlas y
   marca los pares únicos.
3. Enriquece la lista corta (AAA/AA/A, 15/50/150/500 GWh) con capas de
   OpenInfraES: provincia, espacio protegido, distancia a desaladora,
   subestación y embalse.
4. Escribe GeoJSON para el visor, CSV completo y un recibo con recuentos.

Uso
---
    python3 scripts/phes_anu.py --cache datos/raw --openinfra /ruta/OpenInfraES

Sin `--openinfra` solo genera el dataset base (sin cruces).
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

WFS = "https://re100.anu.edu.au/geoserver/{ws}/wfs"
WORKSPACES = [
    "global_greenfield", "global_greenfield_protected",
    "global_bluefield", "global_bluefield_protected",
    "global_brownfield", "global_brownfield_protected",
    "global_ocean", "global_ocean_protected",
    "global_turkey", "global_turkey_protected",
]
LAYERS = ["2gwh_6h", "5gwh_18h", "15gwh_18h", "50gwh_18h",
          "150gwh_50h", "500gwh_50h", "1500gwh_60h", "5000gwh_200h"]
HOURS = {"2gwh_6h": 6, "5gwh_18h": 18, "15gwh_18h": 18, "50gwh_18h": 18,
         "150gwh_50h": 50, "500gwh_50h": 50, "1500gwh_60h": 60, "5000gwh_200h": 200}
COLORES = {"greenfield": "#34d399", "bluefield": "#60a5fa", "ocean": "#22d3ee",
           "turkey": "#f59e0b", "brownfield": "#f472b6"}
CAMPOS = ["atlas", "protected", "layer", "pair_id", "cls", "cls_num", "head",
          "sep", "slope", "vol_gl", "wr", "energy_gwh", "hours", "hdr",
          "damvol_gl", "area_ha", "ecost", "pcost", "lat", "lon", "fom"]


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def descarga_ws(ws: str, cache: str) -> dict:
    """Descarga un workspace completo (todos los escenarios) o lo lee de caché."""
    os.makedirs(cache, exist_ok=True)
    ruta = os.path.join(cache, ws + ".json")
    if os.path.exists(ruta) and os.path.getsize(ruta) > 1000:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    ls = LAYERS if "brownfield" not in ws else LAYERS[:-1]
    tn = ",".join(f"{ws}:{l}" for l in ls)
    q = urllib.parse.urlencode({
        "service": "WFS", "version": "2.0.0", "request": "GetFeature",
        "typeNames": tn, "outputFormat": "application/json",
        "CQL_FILTER": "country='Spain'",
    })
    url = WFS.format(ws=ws) + "?" + q
    for intento in range(3):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                data = json.loads(r.read().decode("utf-8"))
            with open(ruta, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False)
            log(f"  {ws}: {len(data['features'])} registros")
            return data
        except Exception as e:  # noqa: BLE001
            if intento == 2:
                raise
            log(f"  {ws}: reintento {intento + 1} ({e})")
            time.sleep(2 + intento * 3)
    raise RuntimeError(ws)


def normaliza(data: dict, ws: str) -> list[dict]:
    prot = int(ws.endswith("_protected"))
    atlas = ws.replace("_protected", "").replace("global_", "")
    filas = []
    for ft in data.get("features", []):
        p = ft.get("properties") or {}
        layer = (ft.get("id") or "").split(".")[0]
        lat = lon = None
        g = ft.get("geometry")
        if g and g.get("coordinates"):
            lon, lat = g["coordinates"][0], g["coordinates"][1]
        elif ft.get("bbox"):
            # WFS 2.0 devuelve el bbox en orden lat,lon para EPSG:4326.
            lat, lon = ft["bbox"][0], ft["bbox"][1]
        if lat is None or lon is None:
            continue
        def num(k):
            v = p.get(k)
            try:
                return float(v) if v not in (None, "") else None
            except (TypeError, ValueError):
                return None
        filas.append({
            "atlas": atlas, "protected": prot, "layer": layer,
            "pair_id": p.get("name"), "cls": p.get("class"),
            "cls_num": num("class_numeric"), "head": num("head"),
            "sep": num("separation"), "slope": num("average_slope"),
            "vol_gl": num("volume"), "wr": num("water_rock_ratio"),
            "energy_gwh": num("energy"), "hours": HOURS.get(layer),
            "hdr": num("head_distance_ratio"), "damvol_gl": num("dam_volume"),
            "area_ha": num("reservoir_area"), "ecost": num("energy_cost"),
            "pcost": num("power_cost"), "lat": lat, "lon": lon,
            "fom": None,
        })
    return filas


def calcula_fom(r: dict) -> float | None:
    """FOM del atlas: power_cost ($/kW) + energy_cost ($/kWh) * horas."""
    try:
        h, s, e, t, wr = r["head"], r["sep"], r["energy_gwh"], r["hours"], r["wr"]
        if not all(v and v > 0 for v in (h, e, t, wr)):
            return None
        s = s or 0.0
        p = 1000.0 * e / t                      # MW
        ec = 168.0 / (wr * 0.9 * 0.85 * 1000 * 9.8 * h) * 3.6e6  # $/kWh
        if h > 800:                              # dos etapas
            ph = 2 * 63.5e6 * (p / 2) ** 0.75 / (h / 2) ** 0.5
            tu = 2 * ((1280 * (p / 2) + 208500) * (h / 2) ** -0.54 * (s / 2) * 1000
                      + 66429 * (p / 2) + 17e6)
        else:
            ph = 63.5e6 * p ** 0.75 / h ** 0.5
            tu = (1280 * p + 208500) * h ** -0.54 * s * 1000 + 66429 * p + 17e6
        pc = 0.001 * (ph + tu) / p               # $/kW
        return pc + ec * t
    except (TypeError, ZeroDivisionError):
        return None


# ---------- geometría ligera, sin dependencias ----------

def _anillos(geom: dict) -> list[list]:
    if not geom:
        return []
    if geom.get("type") == "Polygon":
        return [geom["coordinates"][0]]
    if geom.get("type") == "MultiPolygon":
        return [p[0] for p in geom["coordinates"]]
    return []


def _bbox(ring: list) -> tuple:
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def _dentro(lon: float, lat: float, ring: list, bb: tuple) -> bool:
    if lon < bb[0] or lon > bb[2] or lat < bb[1] or lat > bb[3]:
        return False
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        j = i
    return inside


def _haversine(a, b, c, d) -> float:
    r = 6371.0088
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))


def _puntos(path: str, campo_lat="lat", campo_lon="lon") -> list[tuple]:
    d = json.load(open(path, encoding="utf-8"))
    out = []
    for ft in d.get("features", []):
        g = ft.get("geometry")
        if not g:
            continue
        if g["type"] == "Point":
            lon, lat = g["coordinates"][:2]
        elif g["type"] in ("Polygon", "MultiPolygon"):
            ring = _anillos(g)[0]
            lon = sum(p[0] for p in ring) / len(ring)
            lat = sum(p[1] for p in ring) / len(ring)
        else:
            continue
        out.append((lat, lon, (ft.get("properties") or {}).get("nombre")))
    return out


def enriquece(filas: list[dict], openinfra: str) -> None:
    """Añade provincia, protección y distancias solo a la lista corta."""
    import glob
    def capa(*nombres):
        for n in nombres:
            p = os.path.join(openinfra, "datos", n)
            if os.path.exists(p):
                return p
        return None

    prov_path = capa("nuts3_es.geojson")
    provincias = []
    if prov_path:
        for ft in json.load(open(prov_path, encoding="utf-8"))["features"]:
            for rg in _anillos(ft.get("geometry")):
                provincias.append((_bbox(rg), rg, ft["properties"].get("nombre", "")))

    protegidas = []
    for nombre in ("espacios_protegidos.geojson", "red_natura.geojson"):
        p = capa(nombre)
        if p:
            for ft in json.load(open(p, encoding="utf-8"))["features"]:
                for rg in _anillos(ft.get("geometry")):
                    protegidas.append((_bbox(rg), rg,
                                       (ft.get("properties") or {}).get("nombre", ""),
                                       (ft.get("properties") or {}).get("categoria", "")))

    desal = _puntos(capa("oficial/desaladoras.geojson") or "")
    subs = _puntos(capa("simplificado/red-electrica.geojson") or "")
    embalses = _puntos(capa("simplificado/agua-embalsada.geojson") or "")

    for r in filas:
        lon, lat = r["lon"], r["lat"]
        r["provincia"] = ""
        for bb, rg, nom in provincias:
            if _dentro(lon, lat, rg, bb):
                r["provincia"] = nom
                break
        r["en_protegido"] = 0
        r["tipo_proteccion"] = ""
        r["nombre_proteccion"] = ""
        for bb, rg, nom, cat in protegidas:
            if _dentro(lon, lat, rg, bb):
                r["en_protegido"] = 1
                r["tipo_proteccion"] = cat or ""
                r["nombre_proteccion"] = nom or ""
                break
        r["d_desal_km"] = round(min((_haversine(lat, lon, a, b) for a, b, _ in desal), default=9999), 1)
        r["d_sub_km"] = round(min((_haversine(lat, lon, a, b) for a, b, _ in subs), default=9999), 1)
        r["d_embalse_km"] = round(min((_haversine(lat, lon, a, b) for a, b, _ in embalses), default=9999), 1)


def nombre(r: dict) -> str:
    prov = r.get("provincia") or "costa"
    return f"{(r.get('energy_gwh') or 0):.0f} GWh · {(r.get('head') or 0):.0f} m · {prov}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="datos/raw", help="carpeta de caché WFS")
    ap.add_argument("--out", default="datos", help="carpeta de salida")
    ap.add_argument("--openinfra", default="", help="ruta al repo OpenInfraES")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    filas = []
    for ws in WORKSPACES:
        log(f"Leyendo {ws}...")
        filas += normaliza(descarga_ws(ws, args.cache), ws)
    for r in filas:
        r["fom"] = calcula_fom(r)
    log(f"Total: {len(filas)} registros")

    # CSV completo (sin cruces, que se hacen solo a la lista corta)
    csv_path = os.path.join(args.out, "phes_anu_espana_full.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS)
        w.writeheader()
        for r in filas:
            w.writerow({k: r.get(k) for k in CAMPOS})
    log(f"CSV: {csv_path} ({os.path.getsize(csv_path) / 1e6:.1f} MB)")

    # Lista corta: AAA/AA/A, tamaños utility-scale, atlas no protegido
    corta = [r for r in filas if r["protected"] == 0
             and r["cls"] in ("AAA", "AA", "A")
             and r["layer"] in ("15gwh_18h", "50gwh_18h", "150gwh_50h", "500gwh_50h")]
    corta.sort(key=lambda r: r["fom"] if r["fom"] is not None else 1e18)
    log(f"Lista corta: {len(corta)} sitios")

    if args.openinfra:
        log("Enriqueciendo con capas de OpenInfraES...")
        enriquece(corta, args.openinfra)

    for r in corta:
        r["nombre"] = nombre(r)
        r["color_atlas"] = COLORES.get(r["atlas"], "#94a3b8")
        r["id"] = f"phes-{r['atlas']}-{r['layer']}-{r['pair_id']}"

    gj = {
        "type": "FeatureCollection",
        "name": "phes_anu_espana",
        "features": [{
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
            "properties": {
                k: r.get(k) for k in (
                    "id", "nombre", "atlas", "layer", "cls", "energy_gwh", "hours",
                    "head", "sep", "vol_gl", "wr", "fom", "ecost", "pcost",
                    "provincia", "en_protegido", "tipo_proteccion", "nombre_proteccion",
                    "d_desal_km", "d_sub_km", "d_embalse_km", "lat", "lon",
                    "color_atlas", "pair_id")
            } | {"fuente": "ANU RE100 · Global PHES Atlas (WFS)"}
        } for r in corta],
    }
    geo_path = os.path.join(args.out, "phes_anu_espana.geojson")
    with open(geo_path, "w", encoding="utf-8") as fh:
        json.dump(gj, fh, ensure_ascii=False)
    log(f"GeoJSON: {geo_path} ({os.path.getsize(geo_path) / 1024:.0f} KB)")

    # Recibo
    def cuenta(campo, subset=None):
        return dict(collections.Counter(r[campo] for r in (subset if subset is not None else filas)))
    recibo = {
        "capa": "phes_anu_espana",
        "titulo": "PHES · potencial hidroeléctrico de bombeo (ANU RE100)",
        "generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "fuente": "ANU RE100",
        "editor": "Australian National University (RE100)",
        "licencia": "Pendiente de confirmar con ANU; el código PHES_Searching es GPL-3.0",
        "url": "https://re100.eng.anu.edu.au/pumped_hydro_atlas/",
        "metodo": "WFS GetFeature country='Spain'; normalización, FOM propio y cruces con capas de OpenInfraES",
        "descargado": dt.date.today().isoformat(),
        "features": len(corta),
        "registros": len(filas),
        "detalle_fuente": {
            "nombre": "ANU RE100 · Global Atlas of Pumped Hydro Energy Storage",
            "url": "https://re100.eng.anu.edu.au/pumped_hydro_atlas/",
            "wfs": "https://re100.anu.edu.au/geoserver/{workspace}/wfs",
            "metodo": "PHES_Searching (Stocks et al.) · FABDEM v1.2 · WDPA · HydroLAKES",
        },
        "por_workspace": cuenta("atlas"),
        "por_tamano": cuenta("layer"),
        "por_clase": cuenta("cls"),
        "lista_corta": len(corta),
        "lista_corta_por_atlas": cuenta("atlas", corta),
        "lista_corta_en_protegido": sum(1 for r in corta if r.get("en_protegido")),
        "fecha_datos": "2026-06 (WFS en vivo)",
    }
    rec_path = os.path.join(args.out, "phes_anu_espana_recibo.json")
    with open(rec_path, "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    log(f"Recibo: {rec_path}")
    print(json.dumps(recibo, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
