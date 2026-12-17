#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oleada agraria (17-dic-2026): seis capas del IDEM (Comunidad de Madrid).

Fuente única: WFS 2.0 del IDEM, workspace `UsoDelSuelo` (GeoServer).
  https://idem.comunidad.madrid/geoidem/UsoDelSuelo/ows

Cada capa se pide en JSON con srsName=EPSG:4326 (GeoServer devuelve lon/lat) y
se guarda solo con los campos que enseña el visor, redondeada a 5 decimales y
simplificada con Douglas-Peucker (tolerancia por capa, en grados).

La séptima capa de la oleada (Cultivos declarados PAC, 96.000 polígonos) va por
WMS del mismo servicio y no tiene fichero: se registra a mano en index.html.

Uso:  python3 scripts/oleada_agraria.py [--probar]
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
from simplificar import simplificar_geom, contar_coords  # noqa: E402

WFS = "https://idem.comunidad.madrid/geoidem/UsoDelSuelo/ows"
UA = "Mozilla/5.0 (OpenInfraES; +https://openinfraes.es)"
HOY = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
FECHA = time.strftime("%Y-%m-%d", time.gmtime())

LIC = "CC BY 4.0 · Comunidad de Madrid"
FUENTE = "Comunidad de Madrid · IDEM"
ATRIB = "© Comunidad de Madrid · IDEM (WFS UsoDelSuelo)"

CAPAS = [
    {
        "id": "ganado-pac-madrid",
        "tn": "UsoDelSuelo:IDEM_MA_IMIDRA_GANADERIA",
        "titulo": "Ganado declarado en la PAC · Madrid",
        "tol": 0.0002,
        "campos": ["CDID", "DS_MUNICIPIO", "CD_MUNICIPIO", "NM_BOVINO",
                   "NM_OVINO", "NM_CAPRINO", "NM_TOTAL_CABEZAS"],
        "nota": "Cabezas de ganado declaradas en la PAC (campaña 2022) por municipio."
                " Población: municipios con algún animal. Polígono = municipio.",
        "aviso": "La capa existe solo para la Comunidad de Madrid. La cifra es la que"
                 " declara la PAC: subestima el censo real (animales sin solicitud).",
    },
    {
        "id": "clases-agrologicas-madrid",
        "tn": "UsoDelSuelo:IDEM_CLASES_AGROLOGICAS",
        "titulo": "Clases agrológicas del suelo · Madrid",
        "tol": 0.0004,
        "campos": ["CD_CLASE", "DS_CLASE1", "DS_SUBCLASE1", "DS_SUBCLASE2",
                   "NM_AREA", "NM_LONGITUD"],
        "nota": "Clasificación agrológica de los suelos de la Comunidad de Madrid"
                " (capacidad agrológica): CD_CLASE es la clase y DS_CLASE1..2 la"
                " descripción. NM_AREA en m² y NM_LONGITUD en m.",
        "aviso": "Es una clasificación de capacidad del suelo (sistema USDA adaptado),"
                 " no un mapa de usos: dice para qué sirve el suelo, no qué se cultiva hoy.",
    },
    {
        "id": "vegetacion-madrid-1998",
        "tn": "UsoDelSuelo:IDEM_MA_VEGETACION_1998",
        "titulo": "Vegetación · Comunidad de Madrid (1998)",
        "tol": 0.0004,
        "campos": ["CD_NIVEL1", "CD_NIVEL2", "DS_DESCRIP", "DS_DESCRIP_1",
                   "NM_LONGITUD", "NM__AREA"],
        "nota": "Mapa de vegetación actual de la Comunidad de Madrid (1998)."
                " DS_DESCRIP_1 es el grupo (grandes tipos) y DS_DESCRIP la comunidad.",
        "aviso": "Foto de 1998: no refleja incendios ni repoblaciones posteriores.",
    },
    {
        "id": "calidad-paisaje-madrid",
        "tn": "UsoDelSuelo:IDEM_MA_CALIDAD_PAISAJE",
        "titulo": "Calidad del paisaje · Madrid",
        "tol": 0.0002,
        "campos": ["CD_UNIDAD", "DS_UNIDAD", "DS_CUENCA", "DS_SUBUNIDAD", "IT_CAL_TOTAL",
                   "IT_CAL_ALTITUD", "IT_CAL_AGUA", "IT_CAL_FISIO", "IT_CAL_VEGE",
                   "IT_CAL_VEGE_SU", "IT_CULTURAL", "IT_CAL_SIN_RA"],
        "nota": "Valoración cualitativa de la calidad del paisaje por unidad: total y"
                " por componentes (altitud, agua, fisiografía, vegetación…).",
        "aviso": "Valoración de expertos en escala nominal (Alta/Media-Baja/Baja),"
                 " no un índice numérico.",
    },
    {
        "id": "fragilidad-paisaje-madrid",
        "tn": "UsoDelSuelo:IDEM_MA_FRAGILIDAD_PAISAJE",
        "titulo": "Fragilidad del paisaje · Madrid",
        "tol": 0.0002,
        "campos": ["CD_UNIDAD", "DS_UNIDAD", "DS_CUENCA", "DS_SUBUNIDAD",
                   "IT_BIOFISICOS", "IT_FRAGILID", "IT_SOCIOCULT", "IT_VISIBILIDA"],
        "nota": "Fragilidad del paisaje por unidad: valor global y sus dos componentes"
                " (biofísicos/socioculturales) más la visibilidad.",
        "aviso": "Valoración cualitativa (Alta/Media/Baja), no un índice numérico.",
    },
    {
        "id": "parque-forestal-madrid",
        "tn": "UsoDelSuelo:IDEM_MA_PARQUE_FOREST_PERI",
        "titulo": "Parque forestal periurbano · Madrid",
        "tol": 0.0002,
        "campos": ["CD_CODIGO", "DS_NOMBRE", "NM_AREA_HA"],
        "nota": "Los cuatro parques forestales periurbanos de la Comunidad de Madrid"
                " (Valdebernardo, El Campillo…). NM_AREA_HA en hectáreas.",
        "aviso": "Solo los parques declarados como PFPM; no incluye el resto de"
                 " espacios forestales.",
    },
]


def pide(tn: str, count: int) -> dict:
    q = urllib.parse.urlencode({
        "service": "WFS", "version": "2.0.0", "request": "GetFeature",
        "typeNames": tn, "outputFormat": "application/json",
        "srsName": "EPSG:4326", "count": str(count),
    })
    url = WFS + "?" + q
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))


def redondea(c, d=5):
    if isinstance(c[0], (int, float)):
        return [round(c[0], d), round(c[1], d)]
    return [redondea(x, d) for x in c]


def main() -> int:
    probar = "--probar" in sys.argv
    resumen = []
    for C in CAPAS:
        t0 = time.time()
        d = pide(C["tn"], 200000)
        feats = d.get("features") or []
        matched = d.get("numberMatched")
        if not feats:
            print("  SIN DATOS %s" % C["id"])
            continue
        salida = []
        v_antes = v_despues = 0
        for f in feats:
            p = {k: f["properties"].get(k) for k in C["campos"]
                 if k in f["properties"]}
            g = f.get("geometry") or {}
            v_antes += contar_coords(g.get("coordinates"))
            g = simplificar_geom(g, C["tol"])
            g = {"type": g.get("type"), "coordinates": redondea(g.get("coordinates"))} if g else g
            v_despues += contar_coords((g or {}).get("coordinates"))
            salida.append({"type": "Feature", "properties": p, "geometry": g})
        ruta_rel = "datos/%s.geojson" % C["id"]
        ruta = os.path.join(RAIZ, ruta_rel)
        if not probar:
            json.dump({"type": "FeatureCollection", "features": salida},
                      open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
            recibo = {
                "fecha": HOY,
                "capa": C["id"],
                "fichero": ruta_rel,
                "titulo": C["titulo"],
                "fuente": FUENTE,
                "editor": "Comunidad de Madrid · IDEM (WFS UsoDelSuelo)",
                "url": "https://idem.comunidad.madrid/geoidem/UsoDelSuelo/ows",
                "licencia": LIC,
                "crs": "EPSG:4326 (lon/lat, srsName del WFS)",
                "features": len(salida),
                "descargado": FECHA,
                "metodo": "WFS 2.0 GetFeature %s (outputFormat=application/json, srsName=EPSG:4326)" % C["tn"],
                "servicio": WFS,
                "typename": C["tn"],
                "tolerancia_grados": C["tol"],
                "vertices_origen": v_antes,
                "vertices": v_despues,
                "nota": C["nota"],
                "aviso": C["aviso"],
                "atribucion": ATRIB,
            }
            json.dump(recibo, open(os.path.join(DATOS, "%s_recibo.json" % C["id"]), "w",
                                   encoding="utf-8"), ensure_ascii=False, indent=1)
        kb = os.path.getsize(ruta) / 1024 if os.path.exists(ruta) else 0
        resumen.append((C["id"], len(salida), matched, v_antes, v_despues, kb,
                        time.time() - t0))
        print("  %-28s %6d feats  v %7d -> %6d  %7.0f KB  %.1fs" %
              (C["id"], len(salida), v_antes, v_despues, kb, time.time() - t0))
    print("\n  TOTAL: %d capas" % len(resumen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
