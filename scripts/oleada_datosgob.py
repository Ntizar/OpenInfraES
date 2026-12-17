#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oleada datos.gob.es (17-dic-2026): cuatro capas de cuatro fuentes del catálogo.

Sondeo del catálogo por formato (apidata, format/GeoJSON, 1.617 conjuntos) y se
quedan cuatro con interés, licencia abierta y descarga directa:

  - Mapa de Fosas (MPTMD)                        -> fosas-guerra-civil (6.317 puntos)
  - Bombardeos de la Guerra Civil (Euskadi)      -> bombardeos-euskadi (197 puntos)
  - Cofradías de pescadores de Canarias (2022-09)-> cofradias-pescadores-canarias (25)
  - Comarcas de cultivo de la viña de Tenerife   -> comarcas-vina-tenerife (17 polígonos)

Cada capa se baja del GeoJSON oficial, se recortan los campos que enseña el visor,
se redondea a 5 decimales y se simplifica con Douglas-Peucker donde toca. Escribe
`datos/<id>.geojson` y `datos/<id>_recibo.json`.

Uso:  python3 scripts/oleada_datosgob.py [--probar]
"""
import json
import os
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
from simplificar import simplificar_geom, contar_coords  # noqa: E402

UA = "Mozilla/5.0 (OpenInfraES; +https://openinfraes.es)"
HOY = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
FECHA = time.strftime("%Y-%m-%d", time.gmtime())

CAPAS = [
    {
        "id": "fosas-guerra-civil",
        "titulo": "Fosas y enterramientos de la Guerra Civil",
        "url": "https://mptmd.render.es/mapaFosas/datos-abiertos/fosas.geojson",
        "fuente": "Ministerio de Política Territorial y Memoria Democrática",
        "editor": "MPTMD · Mapa de Fosas",
        "licencia": "Reutilización Ley 37/2007 · MPTMD",
        "atribucion": "© Ministerio de Política Territorial y Memoria Democrática · Mapa de Fosas",
        "metodo": "Descarga directa del GeoJSON de datos abiertos del Mapa de Fosas",
        "campos": ["id", "codigo", "titulo", "estado", "tipo_yacimiento", "contexto_defuncion",
                   "fecha_suceso", "comunidad_autonoma", "provincia", "municipio", "localidad",
                   "senalizada", "dignificada", "num_intervenciones", "num_victimas",
                   "contexto_historico", "fuentes", "url"],
        "recortes": {"contexto_historico": 600, "fuentes": 300},
        "tol": 0.0,
        "nota": "Fosas y lugares de enterramiento de la Guerra Civil y la represión posterior: "
                "estado, tipo de yacimiento, nº de víctimas e intervenciones, con enlace a la ficha oficial.",
        "aviso": "Los datos son los declarados por comunidades, ayuntamientos y asociaciones; "
                 "num_victimas es lo que consta en la ficha, no un recuento cerrado. Se omite 1 ficha "
                 "sin coordenadas y los textos largos se recortan (ficha completa en url).",
    },
    {
        "id": "bombardeos-euskadi",
        "titulo": "Bombardeos de la Guerra Civil en Euskadi",
        "url": "https://opendata.euskadi.eus/contenidos/ds_localizaciones/bombardeos_guerra_civil/"
               "opendata/bombardeos-guerra-civil.geojson",
        "fuente": "Gobierno Vasco · Open Data Euskadi",
        "editor": "Gobierno Vasco · Open Data Euskadi",
        "licencia": "CC BY 4.0 · Gobierno Vasco",
        "atribucion": "© Gobierno Vasco · Open Data Euskadi",
        "metodo": "Descarga directa del GeoJSON de Open Data Euskadi (respuesta JSONP)",
        "campos": ["localidad", "numero de bombardeos", "fechas", "bando", "descripción", "fuente"],
        "renombrar": {"numero de bombardeos": "n_bombardeos", "descripción": "descripcion"},
        "bando_fix": {"Franuqista": "Franquista", "Franuiqsta": "Franquista"},
        "tol": 0.0,
        "nota": "Localidades vascas bombardeadas durante la Guerra Civil: fechas, bando, "
                "número de bombardeos y descripción del suceso.",
        "aviso": "Listado divulgativo de Open Data Euskadi; la cifra de bombardeos es la del registro "
                 "y puede ser parcial. Se corrigen dos erratas del original en «bando» (Franuqista/Franuiqsta).",
    },
    {
        "id": "cofradias-pescadores-canarias",
        "titulo": "Cofradías de pescadores · Canarias (sep 2022)",
        "url": "https://datos.canarias.es/catalogos/general/dataset/ea8e016d-13dc-4ffa-95e3-1170758a58c8/"
               "resource/31f06a37-ac9c-4d65-aef5-ec11c03c5be9/download/"
               "cofradias_pescadores_canarias_202209.geojson",
        "fuente": "Gobierno de Canarias · Datos Abiertos",
        "editor": "Gobierno de Canarias · Datos Abiertos",
        "licencia": "CC BY 4.0 · Gobierno de Canarias",
        "atribucion": "© Gobierno de Canarias · Datos Abiertos",
        "metodo": "Descarga directa del GeoJSON de datos.canarias.es (edición septiembre 2022)",
        "campos": ["cofradia_pescadores_id", "cofradia_pescadores_nombre", "cif", "patron_mayor",
                   "direccion_isla_nombre", "direccion_municipio_nombre", "direccion_nombre_via",
                   "direccion_numero", "direccion_codigo_postal", "telefono_1", "email",
                   "pagina_web", "ambito_territorial_nombre", "puntos_desembarque",
                   "travelift", "diesel", "grua", "pescaderia"],
        "tol": 0.0,
        "fecha_dato": "2022-09-30",
        "nota": "Las 25 cofradías de pescadores de Canarias (edición de septiembre de 2022): "
                "dirección, contacto, patrón mayor, servicios (travelift, diésel, grúa, pescadería) "
                "y puntos de desembarque.",
        "aviso": "Edición de 2022: la dirección o el contacto pueden haber cambiado. La fuente usa "
                 "«_U» para «sin dato».",
    },
    {
        "id": "comarcas-vina-tenerife",
        "titulo": "Comarcas de cultivo de la viña · Tenerife",
        "url": "https://datos.tenerife.es/ckan/dataset/cf6935e2-9c5c-42b8-bb6c-651c20463a26/resource/"
               "546a0f68-81e3-49fb-8fd4-33e4a4f73b00/download/comarcas-de-cultivos-de-la-vina.geojson",
        "fuente": "Cabildo de Tenerife · datos.tenerife.es",
        "editor": "Cabildo de Tenerife · datos.tenerife.es",
        "licencia": "CC0 1.0 · Cabildo de Tenerife",
        "atribucion": "© Cabildo de Tenerife · datos.tenerife.es",
        "metodo": "Descarga directa del GeoJSON de datos.tenerife.es + Douglas-Peucker 0,0002°",
        "campos": ["comarca_zona_id", "comarca_nombre", "zona"],
        "renombrar": {"zona": "zona_cultivo"},
        "tol": 0.0002,
        "nota": "Zonas de cultivo de la viña de Tenerife: 17 zonas (baja, media y alta) en 6 comarcas.",
        "aviso": "Delimitación de zonas de cultivo (denominaciones), no parcelas catastrales ni viñedos reales.",
    },
]


def baja(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read().decode("utf-8")


def json_de(texto: str):
    """El GeoJSON de Euskadi llega envuelto en jsonCallback(...)."""
    s = texto.lstrip()
    if "jsonCallback(" in s[:80]:
        s = s[s.index("(") + 1:s.rindex(")")]
    return json.loads(s)


def redondea(c, d=5):
    if isinstance(c[0], (int, float)):
        return [round(c[0], d), round(c[1], d)]
    return [redondea(x, d) for x in c]


def recorta(v, n):
    if isinstance(v, str) and len(v) > n:
        return v[:n].rstrip() + "…"
    return v


def main() -> int:
    probar = "--probar" in sys.argv
    for C in CAPAS:
        t0 = time.time()
        d = json_de(baja(C["url"]))
        feats = d.get("features") or []
        salida = []
        omitidos = 0
        v_antes = v_despues = 0
        for f in feats:
            g = f.get("geometry") or {}
            if not g.get("coordinates"):
                omitidos += 1
                continue
            p0 = f.get("properties") or {}
            p = {}
            for k in C["campos"]:
                if k not in p0:
                    continue
                dest = C.get("renombrar", {}).get(k, k)
                v = p0.get(k)
                if k in C.get("bando_fix", {}):
                    v = C["bando_fix"][k].get(v, v)
                v = recorta(v, C.get("recortes", {}).get(k, 10 ** 9))
                p[dest] = v
            v_antes += contar_coords(g.get("coordinates"))
            g = simplificar_geom(g, C["tol"])
            g = {"type": g.get("type"), "coordinates": redondea(g.get("coordinates"))}
            v_despues += contar_coords(g["coordinates"])
            salida.append({"type": "Feature", "properties": p, "geometry": g})

        ruta_rel = "datos/%s.geojson" % C["id"]
        ruta = os.path.join(RAIZ, ruta_rel)
        if not probar:
            with open(ruta, "w", encoding="utf-8") as fh:
                json.dump({"type": "FeatureCollection", "features": salida}, fh,
                          ensure_ascii=False, separators=(",", ":"))
            recibo = {
                "fecha": HOY,
                "capa": C["id"],
                "fichero": ruta_rel,
                "titulo": C["titulo"],
                "fuente": C["fuente"],
                "editor": C["editor"],
                "url": C["url"],
                "licencia": C["licencia"],
                "crs": "EPSG:4326",
                "features": len(salida),
                "descargado": FECHA,
                "metodo": C["metodo"],
                "tolerancia_grados": C["tol"],
                "vertices_origen": v_antes,
                "vertices": v_despues,
                "nota": C["nota"],
                "aviso": C["aviso"],
                "atribucion": C["atribucion"],
            }
            if omitidos:
                recibo["omitidos"] = omitidos
            if C.get("fecha_dato"):
                recibo["fecha_dato"] = C["fecha_dato"]
            with open(os.path.join(DATOS, "%s_recibo.json" % C["id"]), "w", encoding="utf-8") as fh:
                json.dump(recibo, fh, ensure_ascii=False, indent=1)
        kb = os.path.getsize(ruta) / 1024 if os.path.exists(ruta) else 0
        print("  %-30s %6d feats  v %7d -> %6d  %7.0f KB  %.1fs" %
              (C["id"], len(salida), v_antes, v_despues, kb, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
