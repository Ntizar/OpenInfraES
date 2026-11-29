# -*- coding: utf-8 -*-
"""Focos de calor activos en España, de los satélites de la NASA (FIRMS).

Lo que aporta: `incendios-effis` es el **perímetro quemado histórico**. Esto es lo otro: lo
que está ardiendo ahora mismo. Cada punto es un píxel que el satélite ha visto con anomalía
térmica (MODIS, 1 km; VIIRS/NOAA-20, 375 m), con la potencia radiativa del fuego (FRP, MW)
como medida de intensidad.

Fuente: NASA FIRMS (Fire Information for Resource Management System). Los CSV por región y
24 h son públicos y **no piden clave**; se refrescan cada hora más o menos.

  https://firms.modaps.eosdis.nasa.gov/data/active_fire/modis-c6.1/csv/MODIS_C6_1_Europe_24h.csv
  https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Europe_24h.csv

Licencia: datos abiertos de la NASA (FIRMS), reutilización libre con atribución
(«NASA FIRMS», LANCE / EOSDIS). Sin garantía: es un producto de teledetección, no un parte
oficial de extinción.

Tres decisiones que se ven en el dato:

1. **No todos los focos son incendios forestales.** Un píxel caliente también puede ser una
   quema agrícola autorizada, una cementera o un horno. Se marca con FRP y con la confianza
   del sensor; el que lea la capa decide. La ficha lo dice, no lo esconde.
2. **Se agrupan los píxeles del mismo fuego.** Un incendio de 200 ha son 3-6 píxeles seguidos.
   A menos de 3 km se cuentan como un foco (`pixeles: n`, `frp_total`), que es lo que un
   humano llamaría «un incendio».
3. **El recorte geográfico es una caja, no un país.** El bbox peninsular incluye Portugal y el
   sur de Francia; en la raya pueden colarse focos del vecino. Distinguirlos exigiría un
   point-in-polygon contra la frontera que no compensa para 15 puntos, pero se dice.

    python scripts/incendios_activos.py [--probar]
"""
from __future__ import annotations

import csv
import datetime
import io
import json
import math
import os
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "incendios_activos.geojson")
RECIBO = os.path.join(DATOS, "incendios_activos_recibo.json")

UA = "OpenInfraES/1.0 (+ntizar.github.io)"
BASE = "https://firms.modaps.eosdis.nasa.gov/data/active_fire"

# satélite → (url, resolución del píxel en metros, campo de confianza)
SENSORES = {
    "MODIS (Aqua/Terra)": (f"{BASE}/modis-c6.1/csv/MODIS_C6_1_Europe_24h.csv", 1000, "numero"),
    "VIIRS (NOAA-20)": (f"{BASE}/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Europe_24h.csv", 375, "texto"),
}

# Cajas: península, Baleares, Canarias. La peninsular roza Portugal y Francia (ver nota 3).
CAJAS = [("península", -9.60, 35.80, 3.50, 43.90),
         ("Baleares", 1.00, 38.50, 4.50, 40.20),
         ("Canarias", -18.30, 27.50, -13.20, 29.60)]

CONF_MIN_MODIS = 50                 # 0-100; por debajo es ruido de suelo caliente
CONF_VIIRS_OK = {"nominal", "high"}  # VIIRS no da número: nominal / high / low / lownominal
AGRUPAR_KM = 3.0


def pide(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8", "replace")


def caja(lon: float, lat: float) -> str | None:
    for nombre, lon0, lat0, lon1, lat1 in CAJAS:
        if lon0 <= lon <= lon1 and lat0 <= lat <= lat1:
            return nombre
    return None


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distancia en km entre dos (lon, lat). Haversine, suficiente a escala de píxel."""
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h))


def confianza_vale(valor: str, tipo: str) -> bool:
    if tipo == "numero":
        try:
            return int(float(valor)) >= CONF_MIN_MODIS
        except (TypeError, ValueError):
            return False
    return (valor or "").strip().lower() in CONF_VIIRS_OK


def lee(sensor: str, url: str, tipo: str, descartes: dict) -> list[dict]:
    crudo = pide(url)
    lector = csv.DictReader(io.StringIO(crudo))
    fuera = []
    for fila in lector:
        try:
            lon, lat = float(fila["longitude"]), float(fila["latitude"])
        except (KeyError, ValueError):
            descartes["sin_coordenada"] += 1
            continue
        zona = caja(lon, lat)
        if not zona:
            descartes["fuera_de_la_caja"] += 1
            continue
        if not confianza_vale(fila.get("confidence", ""), tipo):
            descartes["confianza_baja"] += 1
            continue
        try:
            frp = float(fila.get("frp") or 0)
        except ValueError:
            frp = 0.0
        hora = (fila.get("acq_time") or "").zfill(4)
        fuera.append({
            "lon": round(lon, 5), "lat": round(lat, 5),
            "zona": zona, "sensor": sensor,
            "fecha": fila.get("acq_date"),
            "hora": f"{hora[:2]}:{hora[2:]}" if len(hora) >= 4 else None,
            "frp": round(frp, 1),
            "dia_noche": fila.get("daynight") or "",
        })
    return fuera


def agrupa(focos: list[dict]) -> list[dict]:
    """Junta píxeles a menos de 3 km: un incendio son varios píxeles, no varios incendios."""
    grupos: list[dict] = []
    for f in sorted(focos, key=lambda x: -x["frp"]):
        for g in grupos:
            if km((f["lon"], f["lat"]), (g["lon"], g["lat"])) <= AGRUPAR_KM:
                g["pixeles"].append(f)
                break
        else:
            grupos.append({"lon": f["lon"], "lat": f["lat"], "pixeles": [f]})
    salida = []
    for g in grupos:
        px = g["pixeles"]
        mejor = max(px, key=lambda x: x["frp"])
        salida.append({
            "lon": g["lon"], "lat": g["lat"],
            "frp_max": mejor["frp"],
            "frp_total": round(sum(x["frp"] for x in px), 1),
            "pixeles": len(px),
            "sensores": sorted({x["sensor"] for x in px}),
            "fecha": max((x["fecha"] or "") for x in px),
            "hora": max((x["hora"] or "") for x in px),
            "zona": mejor["zona"],
            "dia_noche": mejor["dia_noche"],
        })
    salida.sort(key=lambda x: -x["frp_total"])
    return salida


def main() -> int:
    probar = "--probar" in sys.argv
    print("FIRMS · focos de calor activos (24 h)")
    descartes = {"fuera_de_la_caja": 0, "confianza_baja": 0, "sin_coordenada": 0}
    focos, fallos = [], []
    for sensor, (url, resol, tipo) in SENSORES.items():
        try:
            trozo = lee(sensor, url, tipo, descartes)
            focos += trozo
            print(f"  {sensor:22s} {len(trozo):3d} píxeles ({resol} m)")
        except Exception as e:  # noqa: BLE001 — si un sensor cae, queda el otro
            fallos.append(f"{sensor}: {e}")
            print(f"  {sensor:22s} FALLO {e}")
    if fallos and not focos:
        print("FALLO: ningún sensor respondió; no se toca el dato publicado")
        return 1

    grupos = agrupa(focos)
    feats = [{
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [g["lon"], g["lat"]]},
        "properties": {
            "id": f"foco-{i + 1}",
            "frp_mw": g["frp_max"],
            "frp_total_mw": g["frp_total"],
            "pixeles": g["pixeles"],
            "sensores": ", ".join(g["sensores"]),
            "fecha": g["fecha"],
            "hora": g["hora"],
            "zona": g["zona"],
            "dia_noche": g["dia_noche"],
        },
    } for i, g in enumerate(grupos)]

    ahora = datetime.datetime.now(datetime.timezone.utc)
    recibo = {
        "capa": "incendios-activos",
        "titulo": "Focos de calor activos (NASA FIRMS)",
        "fuente": "NASA FIRMS",
        "editor": "NASA LANCE / EOSDIS · MODIS C6.1 y VIIRS NOAA-20",
        "producto": "Anomalías térmicas de las últimas 24 h (píxel de 1 km MODIS, 375 m VIIRS)",
        "url": " · ".join(u for u, _, _ in SENSORES.values()),
        "licencia": "Datos abiertos NASA (FIRMS/LANCE), reutilización libre con atribución «NASA FIRMS»",
        "crs": "EPSG:4326",
        "features": len(feats),
        "pixeles": len(focos),
        "descartados": descartes,
        "confianza_minima_modis": CONF_MIN_MODIS,
        "confianza_viirs": sorted(CONF_VIIRS_OK),
        "agrupacion_km": AGRUPAR_KM,
        "cajas": [{"nombre": n, "bbox": [a, b, c, d]} for n, a, b, c, d in CAJAS],
        "frp_total_mw": round(sum(g["frp_total"] for g in grupos), 1),
        "sondas_fallidas": fallos,
        "descargado": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ttl_horas": 3,
        "metodo": "CSV público por región (sin clave) → recorte por caja → filtro de confianza → "
                  "agrupación greedy a 3 km → punto por foco con FRP máximo y total",
        "aviso": "Teledetección, no parte oficial: una quema agrícola o una industria también "
                 "sale como píxel caliente. La caja peninsular puede incluir focos de Portugal "
                 "o del sur de Francia en la raya.",
        "fichero": os.path.basename(SALIDA),
    }
    if probar:
        print(f"  → (probar) {len(feats)} focos de {len(focos)} píxeles · "
              f"{recibo['frp_total_mw']} MW · descartados {descartes}")
        return 0
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False)
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    kb = os.path.getsize(SALIDA) / 1024
    print(f"  → {len(feats)} focos · {len(focos)} píxeles · {recibo['frp_total_mw']} MW · {kb:.1f} kB")
    print(f"  descartados: {descartes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
