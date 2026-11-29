# -*- coding: utf-8 -*-
"""Perfil socioeconómico de los 8.131 municipios (MITECO · retodemográfico 2023).

El WFS sirve una capa de municipios con 36 campos por municipio: población, densidad, edad media,
renta neta media, cobertura de 100 Mbps, **farmacias**, colegios de primaria, paro por mil
habitantes, población extranjera, estudios superiores, hospital y aeropuerto más cercanos,
explotaciones agrícolas y ganaderas.

El GeoJSON con polígonos pesa cientos de MB. Se pide **CSV** (una línea por municipio, con la
geometría al final) y se corta esa columna: el punto sale del centroide del polígono del INE que
ya tiene el visor, uniendo por `codmun_ine`. Resultado: ~3 MB en vez de 700.

    python scripts/perfil_municipal.py --probar
    python scripts/perfil_municipal.py
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
URL = ("https://gis.miteco.gob.es/geoserver/retodemografico/ows?service=WFS&version=2.0.0"
       "&request=GetFeature&typeNames=retodemografico:id_municipios_23_farma&outputFormat=csv")

# nombre en el CSV -> nombre en el visor. Los `tipo_...` son kilómetros al servicio más cercano,
# no un tipo: en el CSV vienen como 12.931 (km), así que se renombran.
CAMPOS = {
    "pob_23": "poblacion_2023",
    "pob_14_23": "variacion_pob_14_23",
    "dens_pob": "densidad_hab_km2",
    "edad_media": "edad_media",
    "rta_nt_med": "renta_neta_media",
    "cobert_100": "cobertura_100mbps",
    "farmacias": "farmacias",
    "centr_ed_pr": "colegios_primaria",
    "porc_pob65": "porc_mayores_65",
    "porc_pob_ex": "porc_extranjeros",
    "afi_1000": "afiliados_por_mil",
    "paro_1000": "paro_por_mil",
    "pob_esup16": "porc_estudios_superiores",
    "n_exp_agr": "explotaciones_agricolas",
    "n_exp_gan": "explotaciones_ganaderas",
    "nom_atp_at": "aeropuerto_cercano",
    "tipo_atp_at": "km_aeropuerto",
    "nom_hosp": "hospital_cercano",
    "tipo_hosp": "km_hospital",
}


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return round(f, 2) if f != int(f) else int(f)


def centroides() -> dict:
    """cod_ine -> (lon, lat) aproximados del polígono municipal del INE."""
    gj = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    out = {}
    for f in gj.get("features") or []:
        cod = str((f.get("properties") or {}).get("cod_ine") or "")
        g = f.get("geometry") or {}
        coords = g.get("coordinates") or []
        if not cod or not coords:
            continue
        # el anillo exterior del polígono mayor: media de sus vértices basta para un punto
        if g.get("type") == "Polygon":
            anillo = max(coords, key=len)
        elif g.get("type") == "MultiPolygon":
            anillo = max((max(p, key=len) for p in coords), key=len)
        else:
            continue
        xs = [c[0] for c in anillo]
        ys = [c[1] for c in anillo]
        out[cod] = (round(sum(xs) / len(xs), 5), round(sum(ys) / len(ys), 5))
    return out


def main() -> int:
    probar = "--probar" in sys.argv
    # la columna de geometría de cada municipio pasa de 128 kB: hay que subir el tope del csv
    csv.field_size_limit(1 << 30)
    cache = os.path.join(os.environ.get("TMPDIR") or "/tmp", "perfil_municipal.csv")
    if os.path.exists(cache) and not probar:
        crudo = open(cache, "rb").read()
        print(f"  CSV en caché ({len(crudo) / 1048576:.0f} MB)", flush=True)
    else:
        print("  bajando CSV del MITECO (una vez, ~150 MB)…", flush=True)
        t0 = time.time()
        req = urllib.request.Request(URL, headers={"User-Agent": "OpenInfraES"})
        with urllib.request.urlopen(req, timeout=600) as r:
            crudo = r.read()
        try:
            open(cache, "wb").write(crudo)
        except OSError:
            pass
        print(f"  {len(crudo) / 1048576:.0f} MB en {time.time() - t0:.0f}s", flush=True)

    cen = centroides()
    print(f"  centroides INE: {len(cen)}")

    texto = io.StringIO(crudo.decode("utf-8", "replace"))
    lector = csv.DictReader(texto)
    feats, sin_punto, con_farmacias = [], 0, 0
    for fila in lector:
        cod = str(fila.get("codmun_ine") or "").zfill(5)
        p = cen.get(cod)
        if not p:
            sin_punto += 1
            continue
        props = {"cod_ine": cod, "municipio": fila.get("nombre"),
                 "provincia": fila.get("provincia"), "ccaa": fila.get("ccaa")}
        for origen, destino in CAMPOS.items():
            v = fila.get(origen)
            if v in (None, ""):
                props[destino] = None
            elif origen.startswith("nom_"):     # nombres propios: texto tal cual
                props[destino] = v
            else:
                props[destino] = _num(v)
        if isinstance(props.get("farmacias"), int) and props["farmacias"] > 0:
            con_farmacias += 1
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": list(p)},
                      "properties": props})

    print(f"  {len(feats)} municipios con punto · {sin_punto} sin centroide · "
          f"{con_farmacias} con farmacias")
    if probar:
        ej = max(feats, key=lambda f: f["properties"].get("farmacias") or 0)
        print("  más farmacias:", ej["properties"]["municipio"], ej["properties"]["farmacias"])
        return 0

    salida = os.path.join(DATOS, "perfil_municipal.geojson")
    with open(salida, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    with open(salida.replace(".geojson", "_recibo.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "capa": "perfil_municipal",
            "fuente": "MITECO · Sistema de Información de Reto Demográfico (datos 2023)",
            "endpoint": URL.replace("&outputFormat=csv", ""),
            "licencia": "CC BY 4.0",
            "descargado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "objetos": len(feats),
            "regla": ("un punto por municipio: centroide del polígono del INE, unido por cod_ine. "
                      "Los campos socioeconómicos son del CSV del MITECO, sin tocar. "
                      "`km_aeropuerto` y `km_hospital` salen de `tipo_atp_at`/`tipo_hosp`, que son "
                      "kilómetros al servicio más cercano."),
            "sin_centroide": sin_punto,
        }, fh, ensure_ascii=False, indent=1)
    print(f"  escrito {os.path.relpath(salida, RAIZ)} "
          f"({os.path.getsize(salida) / 1048576:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
