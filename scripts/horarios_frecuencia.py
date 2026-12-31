#!/usr/bin/env python3
"""Horarios de Metro de Madrid a partir de las FRECUENCIAS del GTFS oficial del CRTM.

Metro de Madrid no publica `stop_times` completos: publica `frequencies.txt` (una tabla de
«de 06:05 a 07:00, cada 540 s») y un viaje representativo por línea y sentido. Eso es lo que
hacía que el chat dijera «sin horarios»: buscaba paso a paso un dato que no existe, cuando el
horario sí está, en otra tabla.

Este script lo convierte en algo consultable al instante: por parada, por línea y por sentido,
el desfase del viaje representativo y las franjas de frecuencia del día.

Salida: datos/horarios/metro-madrid.json

    python3 scripts/horarios_frecuencia.py            # escribe
    python3 scripts/horarios_frecuencia.py --probar   # cuenta y no escribe
"""
from __future__ import annotations

import csv
import io
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "datos" / "horarios" / "metro-madrid.json"
CACHE = Path.home() / ".cache" / "openinfraes-crtm-metro.zip"
FUENTE = ("https://crtm.maps.arcgis.com/sharing/rest/content/items/"
          "5c7f2951962540d69ffe8f640d94c246/data")

DIAS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def descarga() -> Path:
    """Usar los dos accesos al mismo elemento de ArcGIS y validar antes de reemplazar."""
    import datetime
    import tempfile
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    necesarias = {"stops.txt", "routes.txt", "trips.txt", "calendar.txt",
                  "frequencies.txt", "stop_times.txt"}

    def comprobar(origen):
        with zipfile.ZipFile(origen) as z:
            if necesarias.difference(z.namelist()) or z.testzip():
                raise ValueError("GTFS incompleto o dañado")

    if CACHE.exists() and datetime.date.fromtimestamp(CACHE.stat().st_mtime) == datetime.date.today():
        try:
            comprobar(CACHE)
            return CACHE
        except (OSError, ValueError, zipfile.BadZipFile):
            pass
    fallos = []
    for url in (FUENTE, FUENTE.replace("crtm.maps.", "www.")):
        try:
            pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 OpenInfraES"})
            with urllib.request.urlopen(pet, timeout=60) as r:
                datos = r.read()
            comprobar(io.BytesIO(datos))
        except (OSError, ValueError, zipfile.BadZipFile, EOFError) as exc:
            fallos.append(str(exc))
            continue
        with tempfile.TemporaryDirectory(dir=CACHE.parent) as tmp:
            archivo = Path(tmp) / "metro.zip"
            archivo.write_bytes(datos)
            archivo.replace(CACHE)
        return CACHE
    motivo = " / ".join(fallos)
    if CACHE.exists():
        comprobar(CACHE)
        print(f"::warning::CRTM inaccesible ({motivo}). Se conserva el GTFS en caché.")
        return CACHE
    raise ConnectionError(motivo)


def tabla(z: zipfile.ZipFile, nombre: str) -> list[dict]:
    with z.open(nombre) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def seg(hhmmss: str) -> int:
    try:
        h, m, s = (int(x) for x in hhmmss.strip().split(":"))
        return h * 3600 + m * 60 + s
    except Exception:
        return -1


def tipo_dia(fila: dict) -> str:
    """Patrón de siete dígitos (lunes…domingo) tal cual. Guardar la etiqueta «LV» es perder el
    viernes: el feed trae un servicio propio para el viernes, y con etiquetas se confundía."""
    return "".join(fila.get(d, "0") for d in DIAS) or "0000000"


def norm(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", (s or "").strip().upper())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def guardar(salida, nuevo):
    """El instante solo cambia cuando se publica un horario distinto."""
    if not nuevo.get("paradas") or not nuevo["_meta"].get("franjas"):
        raise ValueError("CRTM sin paradas o franjas, se conserva la última versión")
    if salida.exists():
        anterior = json.loads(salida.read_text(encoding="utf-8"))
        def comparable(d):
            return {**d, "_meta": {k: v for k, v in d["_meta"].items() if k != "generado"}}
        if comparable(anterior) == comparable(nuevo):
            return False
    salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = salida.with_suffix(".tmp")
    temporal.write_text(json.dumps(nuevo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporal.replace(salida)
    return True


def main() -> int:
    probar = "--probar" in sys.argv
    t0 = time.time()
    try:
        archivo = descarga()
    except ConnectionError as exc:
        if SALIDA.exists() and not probar:
            previo = json.loads(SALIDA.read_text(encoding="utf-8"))
            if previo.get("paradas") and previo.get("_meta", {}).get("franjas"):
                print(f"::warning::CRTM inaccesible ({exc}). Se conserva el horario anterior sin cambiar su fecha.")
                return 0
        raise SystemExit(f"CRTM sin horario recuperable: {exc}") from exc
    z = zipfile.ZipFile(archivo)
    stops = {s["stop_id"]: s for s in tabla(z, "stops.txt")}
    rutas = {r["route_id"]: r for r in tabla(z, "routes.txt")}
    trips = {t["trip_id"]: t for t in tabla(z, "trips.txt")}
    cal = {c["service_id"]: c for c in tabla(z, "calendar.txt")}
    freqs = tabla(z, "frequencies.txt")

    # Desfase de cada parada dentro de su viaje representativo: el viaje sale a las 01:00 del
    # primer andén y llega a Sol a las 01:07; ese desfase es lo que se suma a cada salida.
    desfase: dict[str, dict[str, int]] = {}
    for f in tabla(z, "stop_times.txt"):
        desfase.setdefault(f["trip_id"], {})[f["stop_id"]] = seg(f["departure_time"])

    paradas: dict[str, dict[str, dict]] = {}
    franjas = 0
    for f in freqs:
        trip = trips.get(f["trip_id"])
        if not trip:
            continue
        des = seg(f["start_time"])
        fin = seg(f["end_time"])
        cada = int(f["headway_secs"] or 0)
        if des < 0 or fin <= des or cada <= 0:
            continue
        ruta = rutas.get(trip["route_id"]) or {}
        linea = (ruta.get("route_short_name") or "").strip()
        sentido = (trip.get("trip_headsign") or "").strip()
        dia = tipo_dia(cal.get(trip["service_id"], {}))
        base = desfase.get(f["trip_id"]) or {}
        for sid, off in base.items():
            if off < 0:
                continue
            # Se agrupa por NOMBRE de estación, no por id: en el feed oficial cada andén es un
            # stop_id distinto, así que Sol (L1, L2 y L3) salía solo con la línea del andén que
            # el viaje representativo tocaba.
            nombre = norm(stops.get(sid, {}).get("stop_name") or "")
            if not nombre:
                continue
            p = paradas.setdefault(nombre, {}).setdefault(f"{linea}|{sentido}|{dia}", {
                "linea": linea, "sentido": sentido, "dia": dia, "offset": off - des,
                "franjas": [],
            })
            p["franjas"].append([des, fin, cada])
            franjas += 1

    for p in paradas.values():
        for v in p.values():
            v["franjas"].sort()

    fuera = {
        "_meta": {
            "fuente": "CRTM · datos.crtm.es (GTFS Red de Metro)",
            "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "nota": "Metro de Madrid publica frecuencias, no paso a paso: cada franja da un "
                    "intervalo. El próximo tren se calcula, no se consulta.",
            "paradas": len(paradas), "franjas": franjas,
        },
        "paradas": paradas,
    }
    texto = json.dumps(fuera, ensure_ascii=False, separators=(",", ":"))
    print(f"paradas: {len(paradas)} · franjas: {franjas} · {len(texto)/1024:.0f} KB · "
          f"{time.time()-t0:.1f}s")
    if probar:
        muestra = "SOL"
        print("prueba", muestra, "->", json.dumps(paradas.get(muestra, {}), ensure_ascii=False)[:400])
        return 0
    print(f"escrito {SALIDA}" if guardar(SALIDA, fuera) else "horarios sin cambios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
