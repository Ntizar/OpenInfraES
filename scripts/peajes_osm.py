# -*- coding: utf-8 -*-
"""Autopistas de peaje y sus cabinas, de OpenStreetMap.

Lo que aporta: el visor tiene la red de carreteras y las incidencias, pero no **qué es de pago**.
Con esto se puede contestar cuántos kilómetros de autopista de peaje hay, por qué autopista y en
manos de quién están las cabinas.

Dos salidas, porque son dos preguntas distintas:

  datos/peajes_tramos.geojson    los tramos con peaje (`highway=motorway|trunk` + `toll=yes`)
  datos/peajes_cabinas.geojson   las cabinas (`barrier=toll_booth`)

Fuente: OpenStreetMap vía Overpass API. Licencia **ODbL 1.0**: se puede usar y mezclar, pero una
base derivada tiene que compartirse igual. Se declara en el panel de fuentes.

Tres decisiones:

1. **La longitud se mide aquí**, no se copia: OSM no la da, y sumar segmentos con Haversine sobre
   los 62.000 puntos que descarga Overpass es exacto a escala de metro.
2. **Solo vías de peaje explícitas** (`toll=yes`). Las hay marcadas a nivel de relación
   (`type=route_motorway`) que no se cuentan: mejor quedarse corto que inventar kilómetros.
3. **Cabinas sin nombre no se tiran**, pero se marcan: 688 de 763 no lo traen, y una cabina sin
   nombre sigue estando donde está.

Se agrupan por `ref` (AP-7, R-5…) para que la tabla diga kilómetros por autopista, no por segmento.

    python scripts/peajes_osm.py [--probar]
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA_TRAMOS = os.path.join(DATOS, "peajes_tramos.geojson")
SALIDA_CABINAS = os.path.join(DATOS, "peajes_cabinas.geojson")
RECIBO = os.path.join(DATOS, "peajes_recibo.json")

# Overpass es un servicio comunitario con límite por IP: dos consultas grandes seguidas
# devuelven 502. Se prueban tres espejos con espera creciente antes de darse por vencido.
OVERPASS = "https://overpass-api.de/api/interpreter"
ESPEJOS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
UA = "OpenInfraES/1.0 (+ntizar.github.io; datos abiertos OSM)"

AREA = 'area["ISO3166-1"="ES"][admin_level=2]->.es;'
Q_TRAMOS = f"""[out:json][timeout:300];
{AREA}
way["toll"="yes"]["highway"~"^(motorway|trunk|motorway_link|trunk_link)$"](area.es);
out tags geom;"""
Q_CABINAS = f"""[out:json][timeout:240];
{AREA}
(node["barrier"="toll_booth"](area.es);
 way["barrier"="toll_booth"](area.es););
out center tags;"""


CACHE = "/tmp/oi_peajes_cache"


TIPO_VIA = {"motorway": "autopista", "trunk": "autovía",
            "motorway_link": "enlace de autopista", "trunk_link": "enlace de autovía"}


def overpass(q: str, etiqueta: str, cache: bool) -> list[dict]:
    """Descarga de Overpass, con caché opcional en /tmp para no castigar el servicio al depurar."""
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, etiqueta + ".json")
    if cache and os.path.exists(ruta) and os.path.getsize(ruta) > 1000:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f).get("elements", [])
    datos = urllib.parse.urlencode({"data": q}).encode()
    ultimo = None
    for intento, url in enumerate(ESPEJOS * 2):
        try:
            req = urllib.request.Request(url, data=datos, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=400) as r:
                crudo = r.read().decode("utf-8", "replace")
            if cache:
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write(crudo)
            return json.loads(crudo).get("elements", [])
        except Exception as e:  # noqa: BLE001 — 429/502/504 son normales aquí
            ultimo = e
            print(f"    {url.split('/')[2]}: {e} — espera {8 * (intento + 1)}s")
            time.sleep(8 * (intento + 1))
    raise RuntimeError(f"Overpass no responde: {ultimo}")


def simplifica(pts: list[list[float]], tol: float = 6e-5) -> list[list[float]]:
    """Douglas-Peucker sobre [lon, lat] con tolerancia en grados (~7 m).

    Un tramo de autopista llega con un punto cada 5-10 m: 62.571 puntos para 3.271 km. Para
    pintar una línea de 3 px sobra la mitad, y el navegador nota cada MB.
    """
    if len(pts) < 3:
        return pts
    ini, fin = pts[0], pts[-1]
    dx, dy = fin[0] - ini[0], fin[1] - ini[1]
    norma = math.hypot(dx, dy) or 1e-12
    idx, dmax = 0, 0.0
    for i in range(1, len(pts) - 1):
        px, py = pts[i][0] - ini[0], pts[i][1] - ini[1]
        d = abs(px * dy - py * dx) / norma
        if d > dmax:
            idx, dmax = i, d
    if dmax <= tol:
        return [ini, fin]
    izq = simplifica(pts[:idx + 1], tol)
    der = simplifica(pts[idx:], tol)
    return izq[:-1] + der


def km(a: dict, b: dict) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (a["lon"], a["lat"], b["lon"], b["lat"]))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h))


def main() -> int:
    probar = "--probar" in sys.argv
    print("OSM · autopistas de peaje")
    t0 = time.time()

    usar_cache = "--cache" in sys.argv
    tramos = overpass(Q_TRAMOS, "tramos", usar_cache)
    print(f"  tramos: {len(tramos)} vías")
    cabinas = overpass(Q_CABINAS, "cabinas", usar_cache)
    print(f"  cabinas: {len(cabinas)} elementos")

    feats, por_ref = [], defaultdict(lambda: {"km": 0.0, "tramos": 0, "nombre": None})
    sin_geom = 0
    for e in tramos:
        g = e.get("geometry") or []
        if len(g) < 2:
            sin_geom += 1
            continue
        largo = sum(km(g[i], g[i + 1]) for i in range(len(g) - 1))
        t = e.get("tags") or {}
        ref = (t.get("ref") or "").strip() or None
        operador = (t.get("operator") or "").strip() or None
        if ref:
            por_ref[ref]["km"] += largo
            por_ref[ref]["tramos"] += 1
            por_ref[ref]["nombre"] = por_ref[ref]["nombre"] or t.get("name")
        coords = simplifica([[p["lon"], p["lat"]] for p in g])
        feats.append({
            "type": "Feature",
            "geometry": {"type": "LineString",
                         "coordinates": [[round(x, 5), round(y, 5)] for x, y in coords]},
            "properties": {
                "id": f"tramo-{len(feats) + 1}",
                "autopista": ref,
                "nombre": t.get("name"),
                "operador": operador,
                "tipo_via": TIPO_VIA.get(t.get("highway") or "", t.get("highway")),
                "longitud_km": round(largo, 3),
                "puntos": len(g),
                "puntos_simplificado": len(coords),
            },
        })

    cab_feats, dupes = [], 0
    vistos = []
    for e in cabinas:
        c = e.get("center") or ({"lon": e.get("lon"), "lat": e.get("lat")} if "lon" in e else None)
        if not c or c.get("lon") is None:
            continue
        t = e.get("tags") or {}
        nombre = (t.get("name") or "").strip() or None
        # El mismo peaje llega como nodo y como área: a menos de 150 m es el mismo.
        if any(km({"lon": c["lon"], "lat": c["lat"]}, v) < 0.15 for v in vistos):
            dupes += 1
            continue
        vistos.append({"lon": c["lon"], "lat": c["lat"]})
        cab_feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(c["lon"], 5), round(c["lat"], 5)]},
            "properties": {
                "id": f"cabina-{len(cab_feats) + 1}",
                "nombre": nombre,
                "operador": (t.get("operator") or "").strip() or None,
                "autopista": (t.get("ref") or "").strip() or None,
                "sin_nombre": nombre is None,
            },
        })

    total_km = round(sum(f["properties"]["longitud_km"] for f in feats), 1)
    top = sorted(por_ref.items(), key=lambda kv: -kv[1]["km"])[:15]
    recibo = {
        "capa": "peajes",
        "titulo": "Autopistas de peaje y cabinas (OSM)",
        "fuente": "OpenStreetMap (red)",
        "editor": "Colaboradores de OpenStreetMap · Overpass API",
        "licencia": "ODbL 1.0 · comparte igual en bases derivadas",
        "url": OVERPASS,
        "crs": "EPSG:4326",
        "fecha_dato": time.strftime("%Y-%m-%d", time.gmtime()),
        "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tramos": len(feats),
        "cabinas": len(cab_feats),
        "cabinas_sin_nombre": sum(1 for f in cab_feats if f["properties"]["sin_nombre"]),
        "duplicados_descartados": dupes,
        "tramos_sin_geometria": sin_geom,
        "longitud_km": total_km,
        "autopistas": [{"ref": r, "km": round(v["km"], 1), "tramos": v["tramos"]}
                       for r, v in top],
        "metodo": "Overpass: way[toll=yes][highway~motorway|trunk] y barrier=toll_booth en el área "
                  "ISO3166-1=ES; longitud por Haversine sobre la geometría; cabinas a menos de "
                  "150 m agrupadas como la misma",
        "aviso": "OSM es colaborativo: una vía sin toll=yes no cuenta, y el peaje de una autopista "
                 "liberada puede seguir marcado hasta que alguien lo cambie. La longitud es la de "
                 "los tramos con peaje, no la de toda la autopista.",
        "ttl_horas": 720,
        "texto": f"{total_km} km de autopista de peaje en {len(por_ref)} autopistas y "
                 f"{len(cab_feats)} cabinas",
    }
    if probar:
        print(f"  → (probar) {len(feats)} tramos · {total_km} km · {len(cab_feats)} cabinas "
              f"({dupes} duplicados) · {time.time() - t0:.0f}s")
        print("  top:", ", ".join(f"{r} {round(v['km'])} km" for r, v in top[:6]))
        return 0

    for ruta, fs in ((SALIDA_TRAMOS, feats), (SALIDA_CABINAS, cab_feats)):
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": fs}, f, ensure_ascii=False)
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"  → {len(feats)} tramos · {total_km} km · {len(cab_feats)} cabinas · "
          f"{os.path.getsize(SALIDA_TRAMOS) / 1024:.0f} kB + "
          f"{os.path.getsize(SALIDA_CABINAS) / 1024:.0f} kB · {time.time() - t0:.0f}s")
    print("  top:", ", ".join(f"{r} {round(v['km'])} km" for r, v in top[:6]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
